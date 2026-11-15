"""Phase 9: metrics, improvements against every baseline, paired statistics, and the paper-claims comparison.

Reads results/raw/runs.csv (one row per run) and results/tables/predictor_metrics.csv. Writes:
  results/tables/main_summary.csv          mean / std / n per (source, N, algorithm) for every metric
  results/tables/improvements.csv          CEEM-ML vs. each baseline per (source, N) and pooled (A-50)
  results/tables/statistics.csv            paired tests per condition + pooled tests, Holm-corrected (A-51)
  results/tables/claims_comparison.csv/.md the paper's reported claims vs. what this reproduction measured
  results/tables/sensitivity.csv           supplementary studies, mean / std per study, value, algorithm
  results/tables/summary.md                generated report of all tables above
  results/processed/paired_differences.csv every seed-paired difference used by the tests and figures

Improvement (A-50): lower-is-better metrics  (baseline - CEEM-ML) / baseline * 100 on condition means;
utilisation  (CEEM-ML - baseline) / baseline * 100 (relative) and (CEEM-ML - baseline) * 100 (percentage points).
Headline value = mean of the 10 per-condition (source x N) improvements.
Usage: python experiments/evaluate_results.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ml"))
from common import load_config, md_table, path  # noqa: E402

CFG = load_config()
RES = path(CFG, "results")
BASELINES = [a for a in CFG["replication"]["experiment"]["algorithms"] if a != "CEEM_ML"]
# metric: (label, unit, better)
METRICS = {"energy_kwh": ("Total energy", "kWh", "lower"), "carbon_kg": ("Carbon emissions", "kgCO2", "lower"),
           "sla_violation_pct": ("SLA violation rate", "%", "lower"),
           "avg_util_active": ("Average server utilisation", "fraction", "higher")}
EXTRA = ["avg_active_hosts", "migrations", "migrations_cross_zone", "migration_time_s", "wh_per_task", "gco2_per_task", "mean_response_s",
         "mean_slowdown", "mean_queue_delay_s", "mean_freq_ratio_active", "makespan_s", "wakeups", "runtime_s",
         "wl_forecast_mae", "ci_forecast_mae", "tasks_deferred", "mean_deferral_s", "decision_ms_mean", "decision_ms_max"]
ALPHA = 0.01                                   # the paper's p < 0.01, applied after Holm correction


def holm(p):
    """Holm-Bonferroni adjusted p-values (NaN-safe)."""
    p = np.asarray(p, float)
    out = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    order = np.argsort(p[ok])
    adj = np.minimum(1, np.maximum.accumulate(p[ok][order] * (ok.sum() - np.arange(ok.sum()))))
    out[np.flatnonzero(ok)[order]] = adj
    return out


def paired_test(d):
    """One-sample tests on paired differences d (positive = CEEM-ML better)."""
    d = np.asarray(d, float)
    n, mean, sd = len(d), d.mean(), d.std(ddof=1)
    half = stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n) if n > 1 else np.nan
    r = {"n": n, "mean_diff": mean, "sd_diff": sd, "ci95_low": mean - half, "ci95_high": mean + half,
         "t": np.nan, "p_t": np.nan, "shapiro_p": np.nan, "wilcoxon_W": np.nan, "p_wilcoxon": np.nan,
         "cohens_dz": mean / sd if sd > 0 else np.nan}
    if sd > 0:
        t = stats.ttest_1samp(d, 0.0)
        r |= {"t": t.statistic, "p_t": t.pvalue}
        if n >= 3:
            r["shapiro_p"] = stats.shapiro(d).pvalue
    if np.any(d != 0):
        w = stats.wilcoxon(d)
        r |= {"wilcoxon_W": w.statistic, "p_wilcoxon": w.pvalue}
    return r


def improvement(metric, b, c):
    if METRICS[metric][2] == "lower":
        return 100 * (b - c) / b if b else np.nan
    return 100 * (c - b) / b if b else np.nan


def main():
    runs = pd.read_csv(RES / "raw" / "runs.csv")
    tables, proc = RES / "tables", RES / "processed"
    tables.mkdir(parents=True, exist_ok=True)
    proc.mkdir(parents=True, exist_ok=True)
    ok = runs[runs.status == "ok"]
    main_runs = ok[ok.config_id == "main"]
    e = CFG["replication"]["experiment"]
    expected = len(e["sources"]) * len(e["task_counts"]) * len(e["seeds"]) * len(e["algorithms"])
    failed = runs[(runs.status != "ok") & (runs.config_id == "main")]

    # ---- summary per condition
    cols = list(METRICS) + [c for c in EXTRA if c in main_runs]
    summary = main_runs.groupby(["source", "n_tasks", "algorithm"])[cols].agg(["mean", "std", "count"])
    summary.columns = [f"{m}_{s}" for m, s in summary.columns]
    summary.reset_index().to_csv(tables / "main_summary.csv", index=False)

    # ---- paired differences (pairs = same source, N, seed)
    ceem = main_runs[main_runs.algorithm == "CEEM_ML"].set_index(["source", "n_tasks", "seed"])
    pairs = []
    for b in BASELINES:
        base = main_runs[main_runs.algorithm == b].set_index(["source", "n_tasks", "seed"])
        j = base[list(METRICS)].join(ceem[list(METRICS)], how="inner", suffixes=("_b", "_c"))
        for m in METRICS:
            bv, cv = j[f"{m}_b"], j[f"{m}_c"]
            d = (bv - cv) if METRICS[m][2] == "lower" else (cv - bv)
            rel = np.where(bv != 0, 100 * d / bv, np.nan)
            pairs.append(pd.DataFrame({"baseline": b, "metric": m, "baseline_value": bv, "ceem_value": cv,
                                       "diff": d, "rel_diff_pct": rel}).reset_index())
    pairs = pd.concat(pairs, ignore_index=True)
    pairs.to_csv(proc / "paired_differences.csv", index=False)

    # ---- improvements on condition means
    means = main_runs.groupby(["source", "n_tasks", "algorithm"])[list(METRICS)].mean()
    imp = []
    for (src, n), g in means.groupby(level=[0, 1]):
        g = g.droplevel([0, 1])
        for b in BASELINES:
            for m in METRICS:
                row = {"source": src, "n_tasks": n, "baseline": b, "metric": m, "baseline_mean": g.loc[b, m],
                       "ceem_mean": g.loc["CEEM_ML", m], "improvement_pct": improvement(m, g.loc[b, m], g.loc["CEEM_ML", m])}
                if m == "avg_util_active":
                    row["improvement_pp"] = 100 * (g.loc["CEEM_ML", m] - g.loc[b, m])
                imp.append(row)
    imp = pd.DataFrame(imp)
    pooled = imp.groupby(["baseline", "metric"]).agg(improvement_pct=("improvement_pct", "mean"),
                                                     improvement_pp=("improvement_pp", "mean")).reset_index()
    pooled_src = imp.groupby(["source", "baseline", "metric"]).agg(improvement_pct=("improvement_pct", "mean"),
                                                                   improvement_pp=("improvement_pp", "mean")).reset_index()
    pd.concat([imp, pooled_src.assign(n_tasks="all"), pooled.assign(source="all", n_tasks="all")]).to_csv(
        tables / "improvements.csv", index=False)

    # ---- statistics: per condition (n = 10 seeds) and pooled over all 100 pairs per baseline
    st = []
    for (b, m, src, n), g in pairs.groupby(["baseline", "metric", "source", "n_tasks"]):
        st.append({"scope": "condition", "baseline": b, "metric": m, "source": src, "n_tasks": n,
                   "diff_unit": METRICS[m][1], **paired_test(g["diff"])})
    for (b, m), g in pairs.groupby(["baseline", "metric"]):
        # pooled across sizes: relative differences (%), except SLA where baselines can be 0 -> percentage points
        d = g["diff"] if m == "sla_violation_pct" else g.rel_diff_pct
        st.append({"scope": "pooled", "baseline": b, "metric": m, "source": "all", "n_tasks": "all",
                   "diff_unit": "pp" if m == "sla_violation_pct" else "% of baseline", **paired_test(d.dropna())})
    st = pd.DataFrame(st)
    for scope in ("condition", "pooled"):
        idx = st.scope == scope
        st.loc[idx, "p_holm"] = holm(st.loc[idx, "p_t"])
        st.loc[idx, "p_wilcoxon_holm"] = holm(st.loc[idx, "p_wilcoxon"])
    st["sig_t_holm_0.01"] = st.p_holm < ALPHA
    st["sig_wilcoxon_holm_0.01"] = st.p_wilcoxon_holm < ALPHA
    st["significant_holm_0.01"] = st["sig_t_holm_0.01"] & st["sig_wilcoxon_holm_0.01"]     # pre-registered criterion
    st["direction"] = np.where(st.mean_diff > 0, "CEEM-ML better", np.where(st.mean_diff < 0, "CEEM-ML worse", "equal"))
    st.to_csv(tables / "statistics.csv", index=False)

    # ---- claims
    pm = pd.read_csv(tables / "predictor_metrics.csv")
    acc = pm[pm.model.isin(["LSTM", "GBR"])].set_index("model")
    red = pm[pm.model.isin(["LSTM", "GBR"])].set_index("model").rmse_reduction_vs_linear_pct
    claims = []
    paper = {"energy_kwh": 27.9, "carbon_kg": 30.6, "avg_util_active": 21.4, "sla_violation_pct": 17.2}
    for m, claim in paper.items():
        for b in BASELINES:
            v = pooled[(pooled.baseline == b) & (pooled.metric == m)].improvement_pct.iloc[0]
            s = st[(st.scope == "pooled") & (st.baseline == b) & (st.metric == m)].iloc[0]
            status = ("reproduced (within 5 pp)" if np.sign(v) == np.sign(claim) and abs(v - claim) <= 5 else
                      "same direction, different magnitude" if np.sign(v) == np.sign(claim) else "not reproduced (opposite direction)")
            claims.append({"claim": f"{METRICS[m][0]} {'reduction' if METRICS[m][2] == 'lower' else 'improvement'} (%)",
                           "paper": claim, "comparison": f"CEEM-ML vs {b}" + (" (primary)" if b == "EAH" else ""),
                           "reproduced": round(v, 2), "status": status,
                           "pooled_test": f"{s.direction}; Holm p={s.p_holm:.2g}, Wilcoxon-Holm p={s.p_wilcoxon_holm:.2g}, dz={s.cohens_dz:.2f}"})
    claims += [
        {"claim": "Prediction accuracy (%)", "paper": 95.6, "comparison": "LSTM workload / GBR carbon / mean (our WAPE-based definition, A-16)",
         "reproduced": f"{acc.loc['LSTM', 'accuracy_pct']:.1f} / {acc.loc['GBR', 'accuracy_pct']:.1f} / {acc.accuracy_pct.mean():.1f}",
         "status": "not comparable (paper defines no formula); not reproduced under our definition", "pooled_test": ""},
        {"claim": "RMSE reduction vs. standalone regression (%)", "paper": 18.3, "comparison": "LSTM vs linear / GBR vs linear (same inputs)",
         "reproduced": f"{red['LSTM']:.1f} / {red['GBR']:.1f}", "status": "not reproduced (no RMSE reduction)", "pooled_test": ""}]
    sig = st[(st.scope == "pooled") & (st.baseline == "EAH")].set_index("metric")
    ok_ec = all(sig.loc[m, "significant_holm_0.01"] and sig.loc[m, "mean_diff"] > 0 for m in ("energy_kwh", "carbon_kg"))
    worse = [METRICS[m][0] for m in sig.index if sig.loc[m, "significant_holm_0.01"] and sig.loc[m, "mean_diff"] < 0]
    claims.append({"claim": "Statistical significance p < 0.01 (energy and carbon vs. baseline)", "paper": "p < 0.01",
                   "comparison": "pooled paired tests vs EAH, Holm-corrected (t and Wilcoxon)",
                   "reproduced": "; ".join(f"{METRICS[m][0]}: p={r.p_holm:.2g} ({r.direction})" for m, r in sig.iterrows()),
                   "status": ("energy and carbon improvements significant at p < 0.01" if ok_ec else "energy/carbon not both significant")
                   + (f"; significantly worse: {', '.join(worse)}" if worse else ""), "pooled_test": ""})
    claims = pd.DataFrame(claims)
    claims.to_csv(tables / "claims_comparison.csv", index=False)
    (tables / "claims_comparison.md").write_text("# Paper claims vs. this reproduction\n\n" + md_table(claims) + "\n", encoding="utf-8")

    # ---- sensitivity
    sens = ok[ok.config_id.str.startswith("sens_")]
    sens_tab = pd.DataFrame()
    if len(sens):
        sens_tab = sens.groupby(["study", "value", "algorithm"])[list(METRICS) + ["avg_active_hosts", "migrations", "mean_freq_ratio_active"]] \
            .agg(["mean", "std", "count"])
        sens_tab.columns = [f"{m}_{s}" for m, s in sens_tab.columns]
        sens_tab = sens_tab.reset_index()
        sens_tab.to_csv(tables / "sensitivity.csv", index=False)

    # ---- generated report
    show = summary.reset_index()[["source", "n_tasks", "algorithm"] + [f"{m}_mean" for m in METRICS] + ["avg_active_hosts_mean", "migrations_mean"]]
    piv = pooled.pivot(index="metric", columns="baseline", values="improvement_pct").round(2)
    stp = st[st.scope == "pooled"][["baseline", "metric", "n", "mean_diff", "ci95_low", "ci95_high", "t", "p_holm",
                                    "shapiro_p", "p_wilcoxon_holm", "cohens_dz", "significant_holm_0.01"]]
    lines = ["# Results summary (generated by experiments/evaluate_results.py)", "",
             f"Main matrix: {len(main_runs)} successful runs of {expected} planned; {len(failed)} failed.",
             f"Sensitivity runs: {len(sens)} successful.", "",
             "## Condition means (main matrix)", "", md_table(show.round(4)), "",
             f"## Improvement of CEEM-ML over each baseline, mean of the {len(means.groupby(level=[0, 1]))} per-condition values (%)", "",
             "Positive = CEEM-ML better. Utilisation: relative improvement; percentage-point change in improvements.csv.", "",
             md_table(piv.reset_index()), "",
             f"## Pooled paired tests ({int(stp.n.max())} seed-paired runs per baseline; relative differences, SLA in pp)", "",
             md_table(stp.round(4)), "",
             f"Per-condition tests (n = 10 pairs each, {int((st.scope == 'condition').sum())} tests): "
             f"{int(st[st.scope == 'condition']['significant_holm_0.01'].sum())} meet the pre-registered criterion "
             f"(both Holm-adjusted t and Wilcoxon p < 0.01); {int(st[st.scope == 'condition']['sig_t_holm_0.01'].sum())} "
             "are significant by the Holm-adjusted t-test alone. With 10 pairs the smallest attainable two-sided exact "
             "Wilcoxon p is 2/2^10 = 0.00195, so after Holm adjustment over this family no per-condition Wilcoxon test can "
             "reach 0.01; per-condition evidence therefore rests on the t-tests, and the pooled tests above (n = 100).", "",
             "## Paper claims", "", md_table(claims), ""]
    if len(sens_tab):
        lines += ["## Sensitivity studies (supplementary; Google unless noted, N = 500, 5 seeds)", "",
                  md_table(sens_tab[["study", "value", "algorithm"] + [f"{m}_mean" for m in METRICS] + ["avg_active_hosts_mean", "mean_freq_ratio_active_mean"]].round(4)), ""]
    (tables / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:4]))
    print(piv.to_string())
    print(stp[["baseline", "metric", "mean_diff", "p_holm", "cohens_dz", "significant_holm_0.01"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
