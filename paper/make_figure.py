"""Fig. 1 of the paper: where CEEM-ML's savings over EAH come from (main profile sensitivity runs, N = 500, 5 seeds).

Each bar is the mean seed-paired reduction of CEEM-ML vs. EAH under one configuration; CEEM-only variants are paired
with EAH at the default configuration. Writes paper/fig_decomposition.pdf and paper/fig_decomposition.csv.

Usage: python paper/make_figure.py
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
r = pd.read_csv(ROOT / "results/main/raw/runs.csv")
r = r[r.status == "ok"].astype({"seed": int})


def runs(study, value, alg):
    g = r[(r.study == study) & (r.value.astype(str) == value) & (r.algorithm == alg)]
    assert len(g) == 5, (study, value, alg, len(g))
    return g.set_index("seed")


EAH0 = runs("sleep_power", "0.0", "EAH")      # default configuration (sleep 0 W, 5 zones)
# label, CEEM-ML runs, EAH runs it is paired with
CASES = [
    ("Default configuration", runs("sleep_power", "0.0", "CEEM_ML"), EAH0),
    ("No DVFS", runs("dvfs_levels", "none", "CEEM_ML"), EAH0),
    ("Carbon weight $\\beta$ = 0", runs("weights", "0.8-0.0-0.2-False", "CEEM_ML"), EAH0),
    ("Single zone (PJM)", runs("carbon_variation", "US-MIDA-PJM", "CEEM_ML"),
     runs("carbon_variation", "US-MIDA-PJM", "EAH")),
    ("Sleeping host draws 5 W", runs("sleep_power", "5.0", "CEEM_ML"), runs("sleep_power", "5.0", "EAH")),
    ("Sleeping host draws 15 W", runs("sleep_power", "15.0", "CEEM_ML"), runs("sleep_power", "15.0", "EAH")),
]
rows = []
for label, c, e in CASES:
    for m in ("energy_kwh", "carbon_kg"):
        d = 100 * (e[m] - c[m]) / e[m]
        rows.append({"case": label, "metric": m, "mean_pct": d.mean(), "sd_pct": d.std(ddof=1), "n": len(d)})
df = pd.DataFrame(rows)
df.to_csv(ROOT / "paper/fig_decomposition.csv", index=False)

INK, MUTED, GRID = "#1f2937", "#9ca3af", "#e5e7eb"
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.linewidth": 0.6,
                     "pdf.fonttype": 42})   # TrueType: IEEE PDF eXpress rejects matplotlib's default Type 3 fonts
fig, axes = plt.subplots(1, 2, figsize=(7.0, 1.85), sharey=True)
labels = [c[0] for c in CASES]
y = np.arange(len(labels))[::-1]
for ax, (m, title) in zip(axes, [("energy_kwh", "(a) Energy reduction vs. EAH (%)"),
                                 ("carbon_kg", "(b) Carbon reduction vs. EAH (%)")]):
    s = df[df.metric == m].set_index("case").loc[labels]
    colors = [INK] + [MUTED] * (len(labels) - 1)
    ax.barh(y, s.mean_pct, height=0.62, color=colors, xerr=s.sd_pct, error_kw={"elinewidth": 0.6, "capsize": 1.5})
    for yi, v, sd in zip(y, s.mean_pct, s.sd_pct):
        ax.text(max(v, 0) + sd + (3 if m == "carbon_kg" else 1), yi, f"{v:.1f}", va="center", fontsize=7, color=INK)
    ax.axvline(0, color=INK, lw=0.6)
    ax.set_title(title, fontsize=8, loc="left")
    ax.set_xlim(min(-6, (s.mean_pct - s.sd_pct).min() - 1), 118 if m == "carbon_kg" else 30)
    ax.grid(axis="x", color=GRID, lw=0.5)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axes[0].set_yticks(y, labels)
fig.tight_layout(pad=0.3, w_pad=1.0)
fig.savefig(ROOT / "paper/fig_decomposition.pdf", bbox_inches="tight", pad_inches=0.02)
print(df.round(2).to_string(index=False))
