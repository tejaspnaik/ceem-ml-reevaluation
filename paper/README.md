# Paper: "Where Do the Savings Come From?"

IEEE conference paper (IEEEtran `conference` class, no target venue fixed) built from this repository's `main` setup:
Google 2019 cell a per-task data, co-temporal May 2019 Electricity Maps intensities for five North-American zones,
8 algorithms. `main.pdf` is the compiled paper (5 pages including references).

## Build

```powershell
.\.venv\Scripts\python.exe paper\forecast_ablation.py   # 100 CEEM-ML runs, persistence / perfect forecasts (~2 min)
.\.venv\Scripts\python.exe paper\make_figure.py          # fig_decomposition.pdf (+ .csv with the plotted values)
cd paper; latexmk -pdf main.tex                          # TeX Live 2026: pdflatex + bibtex, IEEEtran.bst
```

Inputs it needs: `results/main/raw/runs.csv`, `data/main/predictions/` (made by `scripts\run_main.ps1`).

## Contribution

The paper is a controlled re-evaluation of CEEM-ML (Santhiya S. et al., ICICACS 2026), not a new scheduler. It asks
which part of the scheduler produces its savings. What the reproduction adds is the ablation evidence:

- energy saving vs EAH (12.9 %) comes from DVFS; without DVFS CEEM-ML ≈ EAH;
- carbon saving (88.9 %) comes from placing load in the cleanest zone; a greedy cleanest-zone rule gets 86.5 %;
- LSTM/GBR vs persistence: +1.9 % energy, +3.1 % carbon; perfect forecasts cut SLA violations 0.51 % → 0.08 %;
- carbon reduction falls to 12.7–32.1 % with 5–15 W sleep power, ~20 % with one zone.

## Where each number comes from

| Paper item | Source |
|---|---|
| Table I, §V-A | `results/main/tables/main_summary.csv`, `statistics.csv` (pooled rows), `runs.csv` (zone energy shares) |
| Table II | `results/main/tables/predictor_metrics.csv` |
| Table III | `results/main/forecast_ablation/summary.csv`, `paired_vs_lstm_gbr.csv` |
| Fig. 1 | `paper/fig_decomposition.csv` (from `results/main/raw/runs.csv`, sensitivity rows) |
| MILP check | `results/main/tables/milp_check.md` |
| 2011 robustness | `docs/reproduction_report.md` §13 |
| Greedy vs EAH carbon 86.5 ± 3.7 %, LSTM bias −0.19 at u > 0.5 | computed from `runs.csv` and `results/main/processed/pred_lstm_test.csv` |

## Reference verification (2026-11-01)

All DOIs in `refs.bib` were checked against Crossref (title, authors, venue, volume, pages, year), including the
target paper (10.1109/ICICACS68679.2026.11578879). Not in Crossref: Holm 1979 (details confirmed from secondary
listings and its JSTOR record 4615733), Electricity Maps and SPECpower (web sources). The finding attributed to
Sukprasert et al. was checked against their abstract. The other papers are cited only for what their title and
abstract state.

## Checklist

- Compiles with pdflatex + bibtex, no errors, no overfull boxes, no undefined citations; all fonts embedded, none Type 3
  (figure uses TrueType). Not yet run through IEEE PDF eXpress.
- 5 pages including references (limit 6), template margins and fonts unchanged.
- 20 references, all cited, IEEE order of first citation (IEEEtran.bst).
- Still to fill in: the author's affiliation (title block says "Department, Institution (to be completed)"), the
  target venue's own template and rules, any venue-specific copyright notice.
- Uses the uncommitted `main` profile results; commit them with the code before submitting.
