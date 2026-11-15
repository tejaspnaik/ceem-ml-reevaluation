"""Forecast ablation for the paper: CEEM-ML with the LSTM/GBR forecasts replaced by persistence or by perfect (oracle)
forecasts, everything else identical (main profile, main-matrix task counts, seeds and test windows).

Reuses experiments/run_experiments.py unchanged: only the forecast inputs, the scenario directory and the run directory
differ. The LSTM/GBR variant is the CEEM_ML half of the main matrix (results/main/raw/runs.csv).

Usage: python paper/forecast_ablation.py [--workers 6]   ->  results/main/forecast_ablation/{runs/, runs.csv, summary.csv}
"""
import argparse
import os
import sys
from pathlib import Path

os.environ["CEEM_PROFILE"] = "main"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import run_experiments as rx  # noqa: E402
from common import path  # noqa: E402

OUT = path(rx.CFG, "results") / "forecast_ablation"


def usage_forecasts(variant):
    """u_hat per task: persistence = previous window (prior at r = 0, as the LSTM), oracle = the true value."""
    f = pd.read_csv(path(rx.CFG, "predictions") / "usage_forecasts.csv").sort_values(["task_id", "r"])
    if variant == "persistence":
        f["u_hat"] = f.groupby("task_id").u.shift(1).fillna(f.u_hat.where(f.r == 0))
        assert f.u_hat.notna().all()
    else:
        f["u_hat"] = f.u
    return {k: (g.u.to_numpy(), g.u_hat.to_numpy()) for k, g in f.groupby("task_id", sort=False)}


def carbon_forecasts(variant):
    """Same file layout as the GBR forecasts; persistence = C(h) for every horizon, oracle = observed C(h + k)."""
    c = pd.read_csv(path(rx.CFG, "predictions") / "carbon_forecasts.csv").sort_values(["zone", "hour"])
    cols = ["ci_hat_next"] + [x for x in c.columns if x.startswith("ci_hat_h")]
    for col in cols:
        k = 1 if col == "ci_hat_next" else int(col[len("ci_hat_h"):])
        c[col] = c.ci_obs if variant == "persistence" else c.groupby("zone").ci_obs.shift(-k).fillna(c.ci_obs)
    f = OUT / f"carbon_{variant}.csv"
    c.to_csv(f, index=False)
    return f.as_posix()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    failures, dfs = 0, []
    for variant in ("persistence", "oracle", "conformal", "pervm", "pervm_conformal", "pervm_conformal_d01"):
        # own run and scenario dirs per variant: collect() caches scenario statistics by file name
        rx.RUNS, rx.SCEN = OUT / variant / "runs", OUT / variant / "scenarios"
        rx.RUNS.mkdir(parents=True, exist_ok=True)
        rx._cache.clear()
        if "conformal" in variant or variant == "pervm":   # LSTM/GBR forecasts kept; only the DVFS risk changes (A-79)
            ov = {"ceem.risk_model": "conformal" if "conformal" in variant else "gaussian",
                  "ceem.risk_per_vm": str(variant.startswith("pervm")).lower()}
            ov |= {"sla_delta": 0.01} if variant.endswith("_d01") else {}    # delta also scales the SLA-weight feedback
        else:
            rx._cache["forecasts"] = usage_forecasts(variant)
            ov = {"carbon_file": carbon_forecasts(variant)}
        runs = [rx.make_run(f"fc_{variant}", "google", n, seed, "CEEM_ML", rx.test_windows(rx.CFG)[seed], overrides=ov,
                            study="forecaster", value=variant)
                for n in rx.E["task_counts"] for seed in rx.E["seeds"]]
        failures += rx.execute(runs, a.workers, False)
        dfs.append(rx.collect())
    df = pd.concat(dfs, ignore_index=True)
    df.to_csv(OUT / "runs.csv", index=False)
    lstm = pd.read_csv(path(rx.CFG, "results") / "raw" / "runs.csv")
    lstm = lstm[(lstm.config_id == "main") & lstm.algorithm.isin(["CEEM_ML", "EAH"])].assign(
        value=lambda d: np.where(d.algorithm == "EAH", "EAH", "lstm_gbr"))
    allr = pd.concat([lstm, df], ignore_index=True)
    allr = allr[allr.status == "ok"].astype({"n_tasks": int, "seed": int})
    cols = ["energy_kwh", "carbon_kg", "sla_violation_pct", "avg_util_active", "wl_forecast_mae"]
    allr.groupby("value")[cols].agg(["mean", "std", "count"]).to_csv(OUT / "summary.csv")
    # seed-paired relative difference vs the LSTM/GBR variant (positive = variant uses less)
    ref = allr[allr.value == "lstm_gbr"].set_index(["n_tasks", "seed"])
    rows = []
    for v, g in allr[allr.value != "lstm_gbr"].groupby("value"):
        g = g.set_index(["n_tasks", "seed"])
        for m in ("energy_kwh", "carbon_kg"):
            d = 100 * (ref[m] - g[m]) / ref[m]
            rows.append({"variant": v, "metric": m, "n": d.count(), "mean_pct": d.mean(),
                         "ci95": 1.96 * d.std(ddof=1) / np.sqrt(d.count())})
        d = ref["sla_violation_pct"] - g["sla_violation_pct"]
        rows.append({"variant": v, "metric": "sla_violation_pp", "n": d.count(), "mean_pct": d.mean(),
                     "ci95": 1.96 * d.std(ddof=1) / np.sqrt(d.count())})
    pd.DataFrame(rows).to_csv(OUT / "paired_vs_lstm_gbr.csv", index=False)
    print(pd.read_csv(OUT / "summary.csv", header=[0, 1], index_col=0).round(4).to_string())
    print(pd.DataFrame(rows).round(3).to_string())
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
