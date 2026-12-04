"""Phase 10: every figure is regenerated from saved results; each PNG has its data in results/figures/data/<name>.csv.

Inputs: results/raw/runs.csv, results/processed/{paired_differences,pred_lstm_test,pred_gbr_test}.csv,
results/tables/{improvements,predictor_metrics}.csv, data/predictions/usage_forecasts.csv,
results/raw/rls_training/training_curve.csv.
Palette: validated categorical slots (dataviz reference palette), colour fixed per algorithm in every figure;
predictor charts use emphasis (the paper's model in blue, comparators in gray).
Usage: python experiments/make_figures.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ml"))
from common import load_config, path, test_windows  # noqa: E402

CFG = load_config()
RES = path(CFG, "results")
FIG, DATA = RES / "figures", RES / "figures" / "data"
SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
ALGS = CFG["replication"]["experiment"]["algorithms"]
BASELINES = [a for a in ALGS if a != "CEEM_ML"]
SOURCES = CFG["replication"]["experiment"]["sources"]
# fixed slot per algorithm (validated 8-slot categorical palette, light surface)
COLOR = {"CEEM_ML": "#2a78d6", "EAH": "#eb6834", "SVC": "#1baf7a", "RLS": "#eda100", "NPA": "#e87ba4",
         "DVFS_ONLY": "#008300", "LR_MMT": "#6250d6", "GREEDY_MIN_CI": "#e34948",
         "GREEDY_DVFS": "#7f4f24", "GREEDY_V2": "#0b0b0b"}    # 9th, 10th series (A-81, A-87): apart from the 8 slots
LABEL = {"CEEM_ML": "CEEM-ML", "EAH": "EAH", "SVC": "SVC", "RLS": "RLS", "NPA": "NPA", "DVFS_ONLY": "DVFS-only",
         "LR_MMT": "LR-MMT", "GREEDY_MIN_CI": "greedy min-CI", "GREEDY_DVFS": "greedy + DVFS",
         "GREEDY_V2": "greedy v2"}
SOURCE = {"google": f"Google Cluster Trace {CFG['replication']['trace']}", "synthetic": "Synthetic Poisson workload"}
METRIC = {"energy_kwh": ("Total energy (kWh)", 1), "carbon_kg": ("Carbon emissions (kgCO2)", 1),
          "sla_violation_pct": ("SLA violation rate (% of tasks)", 1), "avg_util_active": ("Average utilisation of powered-on hosts (%)", 100),
          "wh_per_task": ("Energy per completed task (Wh)", 1)}

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 9, "axes.facecolor": SURFACE, "figure.facecolor": SURFACE,
    "savefig.facecolor": SURFACE, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.labelcolor": INK2,
    "axes.titlecolor": INK, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "grid.linestyle": "-", "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2,
    "ytick.labelcolor": INK2, "legend.frameon": False, "legend.fontsize": 8.5, "lines.linewidth": 1.8,
    "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round"})


def save(fig, name, data, caption):
    FIG.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    fig.text(0.01, 0.005, caption, color=MUTED, fontsize=7.5, ha="left", va="bottom", wrap=True)
    fig.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    data.to_csv(DATA / f"{name}.csv", index=False)
    print(f"{name}.png  ({len(data)} data rows)")


def ci(x):
    x = np.asarray(x, float)
    half = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else 0
    return x.mean(), x.mean() - half, x.mean() + half


def end_labels(ax, ends):
    """Direct labels at line ends (text in ink, identity from the end dot); skipped when they would collide."""
    ys = sorted(y for _, y in ends)
    lo, hi = ax.get_ylim()
    if len(ys) > 1 and min(np.diff(ys)) < 0.07 * (hi - lo):
        return
    for text, y in ends:
        ax.annotate(text, (1, y), xycoords=("axes fraction", "data"), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=8, color=INK2)


def lines_vs_tasks(main, metric, name, caption):
    label, scale = METRIC[metric]
    rows = []
    fig, axes = plt.subplots(1, len(SOURCES), figsize=(5 * len(SOURCES), 3.6), sharey=False, squeeze=False)
    axes = axes[0]
    for ax, src in zip(axes, SOURCES):
        ends = []
        for alg in ALGS:
            g = main[(main.source == src) & (main.algorithm == alg)].groupby("n_tasks")[metric]
            st = pd.DataFrame([(n, *ci(v * scale), len(v)) for n, v in g], columns=["n_tasks", "mean", "ci_low", "ci_high", "n"])
            rows.append(st.assign(source=src, algorithm=alg))
            ax.plot(st.n_tasks, st["mean"], color=COLOR[alg], label=LABEL[alg])
            ax.plot(st.n_tasks.iloc[-1], st["mean"].iloc[-1], "o", ms=5, color=COLOR[alg], mec=SURFACE, mew=1.5)
            ends.append((LABEL[alg], st["mean"].iloc[-1]))
        ax.set_title(SOURCE[src], loc="left")
        ax.set_xlabel("Tasks in the 1-hour arrival window")
        ax.set_ylabel(label)
        ax.set_xticks(CFG["replication"]["experiment"]["task_counts"])
        means = pd.concat(rows[-len(ALGS):])["mean"]
        if means.min() > 0 and means.max() / means.min() > 20:   # always-on baselines would flatten the others
            ax.set_yscale("log")
            ax.set_ylabel(f"{label}, log scale")
        else:
            ax.set_ylim(bottom=0)
        if all(abs(y) < 1e-12 for _, y in ends) and main[main.source == src][metric].abs().max() == 0:
            ax.set_ylim(0, 1)
            ax.text(0.5, 0.5, "0 in every run, all algorithms", transform=ax.transAxes, ha="center", va="center", color=INK2)
        if len(ends) <= 4:                       # more series: legend only
            end_labels(ax, ends)
    if len(ALGS) > 4:                            # many series: legend beside the last panel, clear of the lines
        axes[-1].legend(loc="upper left", bbox_to_anchor=(1.02, 1))
        fig.set_size_inches(fig.get_size_inches()[0] + 1.6, fig.get_size_inches()[1])
    else:
        axes[0].legend(loc="upper left")
    fig.tight_layout(rect=(0, 0.05, 0.96, 1), w_pad=5)
    save(fig, name, pd.concat(rows)[["source", "algorithm", "n_tasks", "mean", "ci_low", "ci_high", "n"]], caption)


def fig_predictions():
    t = pd.read_csv(RES / "processed" / "pred_lstm_test.csv")
    g = pd.read_csv(RES / "processed" / "pred_gbr_test.csv")
    # workload: predicted vs actual on all 2,000 test samples + two example VM traces from test-period tasks
    fc = pd.read_csv(path(CFG, "predictions") / "usage_forecasts.csv")
    tasks = pd.read_csv(path(CFG, "processed") / "google_tasks.csv")
    test_ids = tasks[tasks.window.isin(test_windows(CFG))].sort_values("n_steps", ascending=False).task_id
    lens = fc[fc.task_id.isin(test_ids.head(400))].groupby("task_id").u.agg(["std", "size"])
    pick = lens[lens["size"] >= 24].sort_values("std", ascending=False).index[:2]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4), gridspec_kw={"width_ratios": [1, 1.4, 1.4]})
    ax = axes[0]
    ax.plot([0, 1], [0, 1], color=AXIS, lw=0.8)
    ax.scatter(t.y, t.lstm, s=6, color=COLOR["CEEM_ML"], alpha=0.35, lw=0)
    ax.set(xlim=(0, 1.02), ylim=(0, 1.02), xlabel="Actual VM utilisation", ylabel="LSTM forecast")
    ax.set_title("Held-out test samples (n = 2,000)", loc="left")
    traces = []
    for ax, tid in zip(axes[1:], pick):
        s = fc[fc.task_id == tid].sort_values("r")
        ax.plot(s.r * 5, s.u, color=INK2, lw=1.4, label="Actual")
        ax.plot(s.r[1:] * 5, s.u_hat[1:], color=COLOR["CEEM_ML"], label="LSTM one-step forecast")
        ax.set(xlabel="Minutes since the task started", ylabel="VM CPU utilisation", ylim=(0, 1.05))
        ax.set_title(f"Test-period task {tid}", loc="left")
        traces.append(s.assign(kind="trace"))
    axes[1].legend(loc="upper right")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, "fig05_workload_prediction", pd.concat([t.assign(kind="test_sample"), *traces], ignore_index=True),
         "Workload predictor (Eq. 1): per-VM next-window CPU utilisation; forecasts use only earlier windows. "
         "Example tasks: the two most variable long test-period tasks.")

    fig, axes = plt.subplots(1, 5, figsize=(14, 3.0), sharex=True)
    for ax, (z, s) in zip(axes, g.groupby("zone")):
        s = s.sort_values("hour")
        ax.plot(s.hour, s.y, color=INK2, lw=1.2, label="Observed")
        ax.plot(s.hour, s.gbr, color=COLOR["CEEM_ML"], lw=1.4, label="GBR 1-hour forecast")
        ax.set_title(z, loc="left")
        ax.set_xlabel("Dataset hour (test period)")
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("Carbon intensity (gCO2eq/kWh)")
    axes[0].legend(loc="lower left")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, "fig06_carbon_prediction", g, "Carbon-intensity predictor (Eq. 2) on the 20 % test period (hours 557-695), "
         "one panel per Electricity Maps zone; each forecast uses data up to the previous hour.")

    pm = pd.read_csv(RES / "tables" / "predictor_metrics.csv")
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.0))
    for ax, (target, metric) in zip(axes, [(t_, m) for t_ in pm.target.unique() for m in ("rmse", "mae")]):
        s = pm[pm.target == target]
        colors = [COLOR["CEEM_ML"] if m in ("LSTM", "GBR") else (MUTED if m == "Persistence" else AXIS) for m in s.model]
        x = np.arange(len(s))
        ax.bar(x, s[metric], width=0.55, color=colors)
        for xi, v in zip(x, s[metric]):
            ax.annotate(f"{v:.3g}", (xi, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8, color=INK2)
        ax.set_xticks(x, s.model.str.replace("Linear regression", "Linear\nregression"))
        ax.set_title(f"{target.split(' (')[0].capitalize()}: {metric.upper()}", loc="left", fontsize=9)
        ax.grid(axis="x", visible=False)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, "fig07_predictor_errors", pm, "Held-out RMSE and MAE: the paper's predictors (blue) against persistence and a "
         "linear regression on identical inputs (gray). Workload in utilisation units, carbon in gCO2eq/kWh.")


def fig_paired(pairs):
    fig, axes = plt.subplots(1, 4, figsize=(13 + 1.2 * (len(BASELINES) - 3), 3.6))
    rows = []
    for ax, m in zip(axes, ["energy_kwh", "carbon_kg", "sla_violation_pct", "avg_util_active"]):
        for i, b in enumerate(BASELINES):
            d = pairs[(pairs.metric == m) & (pairs.baseline == b)]
            col = "diff" if m == "sla_violation_pct" else "rel_diff_pct"
            v = d[col].dropna().to_numpy()
            bp = ax.boxplot(v, positions=[i], widths=0.45, patch_artist=True, showfliers=True,
                            medianprops={"color": INK, "lw": 1.2}, whiskerprops={"color": MUTED},
                            capprops={"color": MUTED}, flierprops={"marker": "o", "ms": 2.5, "mfc": MUTED, "mec": "none"})
            bp["boxes"][0].set(facecolor=COLOR[b], alpha=0.35, edgecolor="none")
            w = d.groupby("seed")[col].mean().dropna()     # a seed is one test window: its task counts are not independent
            mean, lo, hi = ci(w)
            ax.errorbar(i + 0.32, mean, yerr=[[mean - lo], [hi - mean]], fmt="o", ms=4.5, color=COLOR[b], ecolor=INK2,
                        elinewidth=1, capsize=2, mec=SURFACE, mew=1)
            rows.append({"metric": m, "baseline": b, "n": len(v), "windows": len(w), "mean": mean, "ci_low": lo, "ci_high": hi,
                         "median": np.median(v), "q1": np.percentile(v, 25), "q3": np.percentile(v, 75)})
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_xticks(range(len(BASELINES)), [f"vs {LABEL[b]}" for b in BASELINES], rotation=30 if len(BASELINES) > 3 else 0)
        ax.grid(axis="x", visible=False)
        unit = "percentage points" if m == "sla_violation_pct" else "% of baseline"
        ax.set_ylabel(f"CEEM-ML improvement ({unit})")
        ax.set_title(METRIC[m][0].split(" (")[0], loc="left")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, "fig08_paired_improvements", pd.DataFrame(rows),
         f"Seed-paired improvements of CEEM-ML (positive = better) over all {rows[0]['n']} pairs per baseline (sources x "
         f"sizes x seeds): box = quartiles; dot and bar = mean with 95 % CI over the {rows[0]['windows']} test windows (= seeds).")


def fig_tradeoff(imp):
    imp = imp[(imp.source != "all") & (imp.n_tasks != "all")].copy()
    imp["n_tasks"] = imp.n_tasks.astype(int)
    wide = imp.pivot_table(index=["source", "n_tasks", "baseline"], columns="metric", values="improvement_pct").reset_index()
    sla = imp[imp.metric == "sla_violation_pct"].set_index(["source", "n_tasks", "baseline"])
    wide = wide.join(sla[["baseline_mean", "ceem_mean"]].rename(columns={"baseline_mean": "sla_baseline_pct", "ceem_mean": "sla_ceem_pct"}),
                     on=["source", "n_tasks", "baseline"])
    wide["sla_change_pp"] = wide.sla_ceem_pct - wide.sla_baseline_pct
    fig, axes = plt.subplots(2, len(BASELINES), figsize=(4 * len(BASELINES), 6.4), sharex="col", squeeze=False)
    marker = {"google": "o", "synthetic": "^"}
    for j, b in enumerate(BASELINES):
        for src in SOURCES:
            s = wide[(wide.baseline == b) & (wide.source == src)]
            for i, (ycol, ylabel) in enumerate([("carbon_kg", "Carbon reduction (%)"), ("sla_change_pp", "SLA violation change (pp, + = worse)")]):
                ax = axes[i, j]
                ax.scatter(s.energy_kwh, s[ycol], marker=marker[src], s=34 + s.n_tasks / 25, color=COLOR["CEEM_ML"],
                           alpha=0.85, edgecolors=SURFACE, linewidths=1, label=SOURCE[src])
                ax.set_ylabel(ylabel)
        for i in range(2):
            axes[i, j].axhline(0, color=INK2, lw=0.8)
            axes[i, j].axvline(0, color=INK2, lw=0.8)
        axes[0, j].set_title(f"CEEM-ML vs {LABEL[b]}", loc="left")
        axes[1, j].set_xlabel("Energy reduction (%)")
    axes[0, 0].legend(loc="lower left", title="Marker = workload, size = tasks", title_fontsize=8)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "fig09_tradeoff", wide, "Multi-objective trade-off per condition (one point per source x task count, mean "
         "of 10 seeds): energy and carbon reductions together with the change in SLA violations.")


def fig_zone_energy(main):
    zone_ci = pd.read_csv(path(CFG, "processed") / "carbon_hourly.csv").groupby("zone").ci.mean()
    zones = sorted(CFG["hosts"]["zones"], key=zone_ci.get)
    ramp = ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#0d366b"]       # ordinal blue: cleaner -> dirtier zone
    n_max = max(CFG["replication"]["experiment"]["task_counts"])
    s = main[(main.source == "google") & (main.n_tasks == n_max)].groupby("algorithm")[[f"energy_kwh_{z}" for z in zones]].mean().loc[ALGS]
    fig, ax = plt.subplots(figsize=(8, 1.2 + 0.4 * len(s)))
    left = np.zeros(len(s))
    for z, c in zip(zones, ramp):
        v = s[f"energy_kwh_{z}"].to_numpy()
        ax.barh(range(len(s)), v, left=left, height=0.5, color=c, label=z, edgecolor=SURFACE, linewidth=1.5)
        left += v
    ax.set_yticks(range(len(s)), [LABEL[a] for a in s.index])
    ax.invert_yaxis()
    ax.set_xlabel(f"Mean energy per run (kWh), Google trace, {n_max} tasks")
    ax.grid(axis="y", visible=False)
    ax.legend(ncol=5, loc="lower center", bbox_to_anchor=(0.5, 1.0), title="Zone (ordered by mean carbon intensity, cleanest first)", title_fontsize=8)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, "fig13_energy_by_zone", s.reset_index(), "Where the energy was consumed: carbon-aware placement moves load to "
         f"the low-intensity zones ({', '.join(zones[:2])}) rather than reducing energy itself.")


def label_of(v):
    """Same value label as experiments/run_experiments.py:plan_sensitivity."""
    return "-".join(map(str, v)) if isinstance(v, list) else str(v)


def fig_sensitivity(runs):
    sens = runs[(runs.status == "ok") & runs.config_id.str.startswith("sens_")
                & ~runs.study.isin(["temporal_shift", "shift_time_of_day"])]   # two-factor: fig14 / sensitivity.csv
    studies = CFG["replication"]["sensitivity"]["studies"]
    for study, s in sens.groupby("study"):
        values = [label_of(v) for v in studies[study]["values"]]          # configured (natural) order
        s = s.assign(value=s.config_id.str.removeprefix(f"sens_{study}_"))
        fig, axes = plt.subplots(1, 3, figsize=(11, 3.2))
        rows = []
        for ax, m in zip(axes, ["energy_kwh", "carbon_kg", "sla_violation_pct"]):
            for alg in [a for a in ALGS if a in set(s.algorithm)]:
                st = [(v, *ci(s[(s.value == v) & (s.algorithm == alg)][m])) for v in values]
                st = pd.DataFrame(st, columns=["value", "mean", "ci_low", "ci_high"])
                ax.plot(np.arange(len(values)), st["mean"], color=COLOR[alg], marker="o", ms=5, mec=SURFACE, mew=1.2,
                        label=LABEL[alg])
                rows.append(st.assign(metric=m, algorithm=alg, study=study))
            ax.set_xticks(range(len(values)), values, rotation=15 if max(map(len, values)) > 8 else 0)
            ax.set_title(METRIC[m][0], loc="left", fontsize=9)
            ax.set_ylim(bottom=0)
        if s.algorithm.nunique() > 1:                                       # one series: the title names it
            axes[0].legend(loc="best")
        src = "synthetic Poisson" if (s.source == "synthetic").all() else "Google trace"
        who = " / ".join(LABEL[a] for a in ALGS if a in set(s.algorithm))
        fig.suptitle(f"Sensitivity: {study.replace('_', ' ')} ({who})", x=0.01, ha="left", color=INK, fontsize=10, fontweight="bold")
        fig.tight_layout(rect=(0, 0.06, 1, 0.95))
        save(fig, f"fig11_sensitivity_{study}", pd.concat(rows), f"Supplementary one-factor study ({src}, N = 500): mean of "
             "the same 5 seeds for every value, so differences between values are paired; spread and CIs in the data file.")


def fig_shift_time_of_day(runs):
    """Seed-paired effect of temporal shifting (on - off) per window start time of day, one series per zone set."""
    s = runs[(runs.status == "ok") & (runs.study == "shift_time_of_day")].copy()
    s["shift"] = s.value.str.contains("True")
    s["zones"] = np.where(s.value.str.contains("all"), "all zones", s.value.str.split("-").str[2:-1].str.join("-"))
    s["offset"] = s.value.str.split("-").str[-1].astype(int)
    k = ["zones", "offset", "seed"]
    j = s[s["shift"]].merge(s[~s["shift"]], on=k, suffixes=("", "_off")).set_index(k)
    j["carbon_pct"] = 100 * (j.carbon_kg / j.carbon_kg_off - 1)
    j["sla_pp"] = j.sla_violation_pct - j.sla_violation_pct_off
    starts = {o: "/".join(f"{(3 + w + o) % 24:02d}" for w in sorted({test_windows(CFG)[0] % 24, test_windows(CFG)[1] % 24}))
              for o in sorted(j.index.get_level_values("offset").unique())}
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    rows = []
    for ax, (m, ylabel) in zip(axes, [("carbon_pct", "Carbon change, shifting on vs off (%)"),
                                      ("sla_pp", "SLA violation change (pp, + = worse)")]):
        for i, (z, g) in enumerate(j.groupby(level="zones")):
            st = pd.DataFrame([(o, *ci(v[m])) for o, v in g.groupby(level="offset")], columns=["offset", "mean", "ci_low", "ci_high"])
            x = np.arange(len(st)) + (i - 0.5) * 0.3
            c = COLOR["CEEM_ML"] if z == "all zones" else COLOR["EAH"]
            ax.bar(x, st["mean"], width=0.28, color=c, label=z, edgecolor=SURFACE, linewidth=1)
            ax.errorbar(x, st["mean"], yerr=[st["mean"] - st.ci_low, st.ci_high - st["mean"]], fmt="none", ecolor=INK2, elinewidth=1, capsize=2)
            rows.append(st.assign(metric=m, zones=z, start_utc=st.offset.map(starts)))
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_xticks(range(len(starts)), [f"{v} UTC" for v in starts.values()])
        ax.set(xlabel="Window start, hour of day (same tasks, carbon replayed later)", ylabel=ylabel)
        ax.grid(axis="x", visible=False)
    axes[0].legend(loc="lower left")
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, "fig14_shift_time_of_day", pd.concat(rows), "Temporal shifting by time of day (CEEM-ML, deadline 2 x runtime, "
         "N = 500): mean of 5 seed-paired differences with 95 % CI. Each start time pairs two window hours; the carbon "
         "series is replayed 0-9 h later than the tasks, so these runs are not co-temporal (A-78). Bars at 0: no task deferred.")


def fig_rls(curve_file):
    c = pd.read_csv(curve_file)
    fig, ax = plt.subplots(figsize=(7, 2.8))
    ax.plot(c.episode, c.mean_reward, color=COLOR["RLS"], marker="o", ms=4, mec=SURFACE, mew=1)
    ax.set(xlabel=f"Training episode (epsilon {c.epsilon.iloc[0]:.2f} -> {c.epsilon.iloc[-1]:.2f}; workloads differ per episode)",
           ylabel="Mean reward per decision")
    ax.set_title("RLS Q-learning on 40 training-period windows", loc="left")
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, "fig12_rls_training", c, "Each episode is a different training-period window and task count, so the reward "
         "level varies with the workload as well as with learning.")


def main():
    runs = pd.read_csv(RES / "raw" / "runs.csv")
    main_runs = runs[(runs.status == "ok") & (runs.config_id == "main")]
    lines_vs_tasks(main_runs, "energy_kwh", "fig01_energy", "Total IT energy per run, mean of 10 seeds. Seeds are different workload windows, so their spread "
                   "reflects workload, not the paired comparison (see fig08). Per-seed values: results/raw/runs.csv.")
    lines_vs_tasks(main_runs, "carbon_kg", "fig02_carbon", "Operational carbon per run: host energy x observed hourly "
                   "intensity of the host's zone (mean of 10 seeds; paired comparison in fig08).")
    lines_vs_tasks(main_runs, "sla_violation_pct", "fig03_sla", "Share of tasks finishing after arrival + 1.25 x their "
                   "trace duration (Eq. 9; mean of 10 seeds; paired comparison in fig08).")
    lines_vs_tasks(main_runs, "avg_util_active", "fig04_utilization", "Time-weighted CPU utilisation of powered-on hosts, "
                   "relative to maximum-frequency capacity (mean of 10 seeds; paired comparison in fig08).")
    lines_vs_tasks(main_runs, "wh_per_task", "fig10_energy_per_task", "PUE cannot be computed: only IT energy is modelled "
                   "(no facility model, D-10). Shown instead: IT energy per completed task (mean of 10 seeds).")
    fig_predictions()
    fig_paired(pd.read_csv(RES / "processed" / "paired_differences.csv"))
    fig_tradeoff(pd.read_csv(RES / "tables" / "improvements.csv"))
    fig_zone_energy(main_runs)
    fig_sensitivity(runs)
    if (runs.study == "shift_time_of_day").any():
        fig_shift_time_of_day(runs)
    curve = RES / "raw" / "rls_training" / "training_curve.csv"
    if curve.exists():
        fig_rls(curve)


if __name__ == "__main__":
    main()
