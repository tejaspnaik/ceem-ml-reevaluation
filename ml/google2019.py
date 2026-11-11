"""Supplementary study: the Google 2019 cluster trace (one cell, hourly aggregate) in place of the 2011 trace (A-64..A-67).

The supplied file has one row per hour for one cell: mean CPU and memory utilisation, mean active instances. It has no
per-task arrivals, durations, requests or usage, so it cannot replace the per-task 2011 trace one-to-one. Steps:
  forecast  next-hour cell CPU utilisation on the real 2019 series: LSTM (Eq. 1 architecture and hyperparameters) vs.
            persistence vs. linear regression, 12-hour history, the same chronological 80/20 split
            -> results/tables/google2019_predictors.csv
  workload  2019-calibrated workload: the synthetic tasks (same arrivals, durations, VM types per seed) with per-VM
            utilisation following the cell's hourly CPU level; forecasts from the deployed 2011-trained LSTM
            -> data/processed/google2019_{tasks,usage}.csv, data/predictions/google2019_{forecasts.csv,prior.json}
  compare   after `run_experiments.py --plan google2019`: CEEM-ML vs. baselines on 2011 / synthetic / 2019-calibrated,
            plus real 2019 per-task data when scripts/run_google2019.ps1 has run (profile google2019, A-68)
            -> results/tables/google2019_comparison.{csv,md}

Usage: python ml/google2019.py [--steps forecast,workload,compare]
"""
import argparse
import json
import sys

import numpy as np
import pandas as pd
import torch
from scipy import stats
from sklearn.linear_model import LinearRegression

from common import ROOT, load_config, md_table, path, split_hour, test_windows
from evaluate_predictors import load_lstm, scores
from predict import usage_forecasts
from train_lstm import fit, predict

CFG = load_config()
SEED = CFG["replication"]["seed"]
LABEL = {"google": "2011 per task", "google2019_tasks": "2019 per task", "google2019_carbon2019": "2019 per task, 2019 carbon",
         "google2019": "2019 calibrated", "synthetic": "synthetic"}


def cell_series():
    """Hourly cell CPU utilisation on the 696-hour axis; axis hour 0 = `axis_origin_utc` (A-64)."""
    g = CFG["workload"]["google2019"]
    df = pd.read_csv(path(CFG, "raw_google2019"))
    df = df[df.cell == g["cell"]]
    df.index = pd.to_datetime(df.timestamp, format="%Y-%m-%d %H:%M:%S UTC", utc=True)
    axis = pd.date_range(pd.Timestamp(g["axis_origin_utc"]), periods=CFG["replication"]["time"]["hours_total"], freq="h")
    assert axis[0].hour == pd.Timestamp(CFG["workload"]["google"]["time_origin_utc"]).hour, "UTC hour of day misaligned"
    s = df.reindex(axis)
    assert s.cpu_utilization_avg.notna().all() and (s.observed_5m_windows == 12).all(), "incomplete hours in the 2019 series"
    return s.cpu_utilization_avg.to_numpy()


def vm_series(level, rng, s, floor):
    """One VM's utilisation per 300 s step: a per-VM quantile of Beta(mean = cell level, a + b = κ), kept for the VM's
    life, plus the synthetic generator's AR(1) noise (A-66). `level` = cell CPU utilisation at each step's hour."""
    kappa = sum(s["util_beta"])
    mean = stats.beta.ppf(rng.random(), level * kappa, (1 - level) * kappa)
    e = np.empty(len(level))
    e[0] = rng.normal(0, s["ar_sigma"])
    for k in range(1, len(level)):
        e[k] = s["ar_phi"] * e[k - 1] + rng.normal(0, s["ar_sigma"])
    return np.clip(mean + e, floor, 1.0)


def step_forecast():
    torch.use_deterministic_algorithms(True)
    c, p = cell_series(), CFG["predictors"]["lstm"]
    seq = p["seq_len"]
    t = np.arange(seq, len(c))                       # target hours; inputs are the `seq` hours before each target
    x, y = np.array([c[h - seq:h] for h in t]), c[t]
    tr = t < split_hour(CFG)
    model, hist = fit(x[tr], y[tr], p, p["seed"])
    preds = {"LSTM": predict(model, x[~tr]), "Persistence": x[~tr, -1],
             "Linear regression": LinearRegression().fit(x[tr], y[tr]).predict(x[~tr])}
    new = pd.DataFrame([{"data": "Google 2019, cell a (hourly aggregate)", "target": "cell CPU utilisation, next hour",
                         "model": k, **scores(y[~tr], v)} for k, v in preds.items()])
    old = pd.read_csv(path(CFG, "results") / "tables" / "predictor_metrics.csv")
    old = old[old.target.str.startswith("workload")][["model", "n", "rmse", "mae", "accuracy_pct", "r2"]]
    old.insert(0, "target", "VM CPU utilisation, next 300 s")
    old.insert(0, "data", "Google 2011 (per task)")
    out = pd.concat([old, new], ignore_index=True)
    for d, g in out.groupby("data"):
        out.loc[g.index, "rmse_reduction_vs_linear_pct"] = 100 * (1 - g.rmse / g.set_index("model").rmse["Linear regression"])
    out["lstm_epochs"] = np.where((out.data == new.data[0]) & (out.model == "LSTM"), len(hist), np.nan)
    out.round(4).to_csv(path(CFG, "results") / "tables" / "google2019_predictors.csv", index=False)
    print(out.round(4).to_string(index=False))
    print(f"2019 train {tr.sum()} / test {(~tr).sum()} samples; mean level train {y[tr].mean():.3f}, test {y[~tr].mean():.3f}")


def step_workload():
    c, s, w = cell_series(), CFG["workload"]["synthetic"], CFG["workload"]
    proc, pred = path(CFG, "processed"), path(CFG, "predictions")
    tasks = pd.read_csv(proc / "synthetic_tasks.csv")
    assert set(tasks.window) == set(test_windows(CFG)), "synthetic tasks must cover exactly the test windows"
    tasks["task_id"] = tasks.task_id.str.replace("syn", "g19", n=1, regex=False)
    rng = np.random.default_rng([SEED, 2019])
    usage = []
    for t in tasks.itertuples():
        hour = (int(t.arrival_s // 300) + np.arange(t.n_steps)) * 300 // 3600     # simulator's 300 s grid (TaskSpec)
        u = vm_series(c[hour], rng, s, w["util_floor"])
        usage.append(pd.DataFrame({"task_id": t.task_id, "r": np.arange(t.n_steps),
                                   "cpu_rate": u * t.vcpus / w["google"]["scale"]["cpu_cores"], "u": u}))
    usage = pd.concat(usage, ignore_index=True)
    tasks.to_csv(proc / "google2019_tasks.csv", index=False)
    usage.round(6).to_csv(proc / "google2019_usage.csv", index=False)
    prior = float(c[np.arange(len(c)) < split_hour(CFG)].mean())     # A-14 analogue: training-period mean (A-67)
    lstm, seq = load_lstm(path(CFG, "models"))
    usage_forecasts(lstm, seq, usage, prior, w["util_floor"]).round(6).to_csv(pred / "google2019_forecasts.csv", index=False)
    (pred / "google2019_prior.json").write_text(json.dumps({"u_prior": prior, "source": "mean 2019 cell CPU utilisation, training hours"}, indent=2))
    print(f"google2019: {len(tasks):,} tasks, {len(usage):,} steps, mean u {usage.u.mean():.3f}, prior {prior:.4f}")


def step_compare():
    sys.path.insert(0, str(ROOT / "experiments"))
    from evaluate_results import BASELINES, METRICS, holm, improvement, paired_test
    res = path(CFG, "results")
    runs = pd.read_csv(res / "raw" / "runs.csv")
    runs = runs[(runs.status == "ok") & runs.config_id.isin(["main", "g2019"])]
    assert (runs.config_id == "g2019").sum() == 200, "run `run_experiments.py --plan google2019` first"
    trees = {src: {k: ROOT / v for k, v in CFG["replication"]["profiles"][prof]["paths"].items()}   # per-task 2019 runs
             for src, prof in (("google2019_tasks", "google2019"), ("google2019_carbon2019", "google2019_carbon2019"))}
    trees = {s: t for s, t in trees.items() if (t["results"] / "raw" / "runs.csv").exists()}
    for s, t in trees.items():
        r = pd.read_csv(t["results"] / "raw" / "runs.csv")
        runs = pd.concat([runs, r[(r.status == "ok") & (r.config_id == "main")].assign(source=s)])
    has19, t19 = "google2019_tasks" in trees, trees.get("google2019_tasks")   # same tasks and LSTM in both 2019 trees
    srcs = [s for s in LABEL if s in trees or not s.startswith("google2019_")]
    means = runs.groupby(["source", "n_tasks", "algorithm"])[list(METRICS)].mean()
    imp = pd.DataFrame([{"source": src, "n_tasks": n, "baseline": b, "metric": m,
                         "improvement_pct": improvement(m, g.loc[(src, n, b), m], g.loc[(src, n, "CEEM_ML"), m]),
                         "pp": g.loc[(src, n, b), m] - g.loc[(src, n, "CEEM_ML"), m]}
                        for (src, n), g in means.groupby(level=[0, 1]) for b in BASELINES for m in METRICS])
    sla = imp.metric == "sla_violation_pct"           # in pp: EAH/RLS have 0 % violations on the Poisson-based sources
    imp.loc[sla, "improvement_pct"], imp.loc[sla, "metric"] = imp[sla].pp, "sla_violation_pp"
    imp_tab = imp.groupby(["metric", "baseline", "source"]).improvement_pct.mean().unstack("source")[srcs].rename(columns=LABEL)
    # pooled paired tests on the 2019 source, as evaluate_results.py does for the main matrix (relative %, SLA in pp)
    g19 = runs[runs.source == "google2019"].set_index(["n_tasks", "seed", "algorithm"])
    ceem, st = g19.xs("CEEM_ML", level="algorithm"), []
    for b in BASELINES:
        base = g19.xs(b, level="algorithm")
        for m in METRICS:
            d = (base[m] - ceem[m]) if METRICS[m][2] == "lower" else (ceem[m] - base[m])
            st.append({"baseline": b, "metric": m, **paired_test(d if m == "sla_violation_pct" else 100 * d / base[m])})
    st = pd.DataFrame(st)
    st["p_holm"], st["p_wilcoxon_holm"] = holm(st.p_t), holm(st.p_wilcoxon)
    st["significant_holm_0.01"] = (st.p_holm < 0.01) & (st.p_wilcoxon_holm < 0.01)
    lvl_cols = ["avg_util_active", "sla_violation_pct", "energy_kwh", "carbon_kg", "avg_active_hosts", "mean_freq_ratio_active", "wl_forecast_mae"]
    lvl = runs.groupby(["source", "algorithm"])[lvl_cols].mean().reset_index()
    lvl["source"] = lvl.source.map(LABEL)
    pdir = path(CFG, "predictions")
    fc = pd.concat([pd.read_csv(pdir / f) for f in ("usage_forecasts.csv", "google2019_forecasts.csv")], ignore_index=True)
    google = pd.read_csv(path(CFG, "processed") / "google_tasks.csv")
    test_ids = set(google[google.window.isin(test_windows(CFG))].task_id)
    fc["source"] = np.select([fc.task_id.isin(test_ids), fc.task_id.str.startswith("syn"), fc.task_id.str.startswith("g19")],
                             ["google", "synthetic", "google2019"], "")
    fc = fc[fc.source != ""]
    if has19:
        g19t = pd.read_csv(t19["processed"] / "google_tasks.csv")
        f19 = pd.read_csv(t19["predictions"] / "usage_forecasts.csv")
        fc = pd.concat([fc, f19[f19.task_id.isin(set(g19t[g19t.window.isin(test_windows(CFG))].task_id))].assign(source="google2019_tasks")])
    fc = fc.assign(err=lambda d: np.where(d.r > 0, d.u_hat - d.u, np.nan))
    wl = fc.groupby("source").agg(mean_u=("u", "mean"), lstm_bias=("err", "mean"),
                                  lstm_mae=("err", lambda e: e.abs().mean())).reindex(srcs).dropna(how="all").rename(index=LABEL)
    imp_tab.reset_index().to_csv(res / "tables" / "google2019_comparison.csv", index=False)
    pred = pd.read_csv(res / "tables" / "google2019_predictors.csv")
    if has19:
        p19 = pd.read_csv(t19["results"] / "tables" / "predictor_metrics.csv")
        p19 = p19[p19.target.str.startswith("workload")].assign(data="Google 2019 (per task)", target="VM CPU utilisation, next 300 s")
        pred = pd.concat([pred, p19.reindex(columns=pred.columns)], ignore_index=True)
    lines = ["# Google 2019 vs. 2011 (generated by `ml/google2019.py --steps compare`)", "",
             "## Workload and the LSTM each run used (2011-trained; '2019 per task': 2019-trained), test-window VMs "
             "(forecast error = u_hat - u, steps r >= 1)", "",
             md_table(wl.round(4).reset_index()), "",
             "## Forecasting (held-out 20 %)", "", md_table(pred.drop(columns="lstm_epochs").round(4)), "",
             "## Improvement of CEEM-ML per source, mean of the 5 per-N values (%; positive = CEEM-ML better)", "",
             md_table(imp_tab.round(2).reset_index()), "",
             "## Pooled paired tests on the 2019-calibrated source (50 pairs per baseline; relative %, SLA in pp; Holm over 12)", "",
             md_table(st[["baseline", "metric", "n", "mean_diff", "ci95_low", "ci95_high", "p_holm", "p_wilcoxon_holm",
                          "cohens_dz", "significant_holm_0.01"]].round(4)), "",
             "## Levels per source and algorithm (mean over N and seeds)", "", md_table(lvl.round(4)), ""]
    (res / "tables" / "google2019_comparison.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


STEPS = {"forecast": step_forecast, "workload": step_workload, "compare": step_compare}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--steps", default="forecast,workload")
    for name in ap.parse_args().steps.split(","):
        STEPS[name]()
