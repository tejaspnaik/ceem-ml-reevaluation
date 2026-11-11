# Phase 0 audit

Phase 0 of the master prompt in *CEEM-ML Paper — Gap Analysis & Master Prompt.md*. It changes no code. It
records what the repository does today, sets the status of every gap ID ([GAP_CLOSURE.md](GAP_CLOSURE.md)) and
reruns the current pipeline into [results/paper_faithful/](results/paper_faithful/).

## 1. Repository map

| Layer | What exists | Where |
|---|---|---|
| Languages | Java 17 (simulator), Python 3.13 (data, ML, experiments, statistics), PowerShell (drivers) | `simulator/`, `ml/`, `experiments/`, `scripts/` |
| Simulator | **Java CloudSim 5.0**: GitHub tag `5.0`, commit 6790fec, unmodified. The repo adds its own DVFS extension (`DvfsPowerHost`: P-states, V²f power, sleep state) and an exact event-wise accounting datacenter (`CeemDatacenter`). Not CloudSim Plus, not a Python simulator. | `simulator/src/main/java/org/ceemml/sim/` |
| Policies | CEEM-ML (`CeemMlPolicy`), EAH (THR-MMT + PABFD), SVC (static first fit), RLS (tabular Q-learning over 4 placement heuristics) | `simulator/.../policy/` |
| Data pipeline | Google 2011 trace (main study) or 2019 cell-a BigQuery export (profiles `google2019`, `google2019_carbon2019`); Electricity Maps hourly CSVs (5 zones); Poisson synthetic workload; 10,000-sample LSTM set | `ml/prepare_data.py`, `scripts/bigquery/`, `ml/fetch_carbon.py` |
| Forecasters | LSTM (per-VM CPU, 12 × 300 s → next 300 s) and GBR (zone carbon intensity, next hour); evaluated against persistence and linear regression | `ml/train_lstm.py`, `ml/train_gbr.py`, `ml/evaluate_predictors.py`, `ml/predict.py` |
| Experiments | 4 algorithms × 2 sources × 5 task counts × 10 seeds (400 runs); 14 sensitivity studies; 200-run matrices for each 2019 profile | `experiments/run_experiments.py`, `configs/replication.yaml` |
| Statistics, figures | Paired t, Shapiro–Wilk, Wilcoxon, Holm, Cohen's d_z; 13 figures with their data CSVs | `experiments/evaluate_results.py`, `experiments/make_figures.py` |
| Tests | 21 pytest tests (`tests/`), 11 JUnit tests (`simulator/src/test/`) | |
| Existing decision register | Every open choice already has an A-xx / D-xx ID with its config key | [docs/assumptions_and_deviations.md](docs/assumptions_and_deviations.md) |

## 2. How the repository differs from the master prompt's premise

The master prompt assumes the setup is "Google 2019 trace + Electricity Maps, everything else as published". The
repository is further along than that, and set up differently:

1. **The main study uses the Google 2011 trace**, paired with Electricity Maps data from Sep–Oct 2026 by a fixed
   offset (A-02, D-05). The 2019 trace is a supplementary profile.
2. **D1 does not apply to the 2019 profile.** Your Electricity Maps API key returned co-temporal May 2019 history
   (`data/raw/carbon2019/`). The `google2019_carbon2019` profile replays 2019 tasks against the same real hours. No
   month/weekday/hour mapping is needed for that profile.
3. **Many "paper" gaps are already closed in code.** Emissions use observed intensity (M3). Power has a frequency
   term (M1) and a sleep state (M2). The objective is normalised (O3), and the weight rule is explicit (O4). The
   split is chronological with expanding-window CV (P3). The statistics are paired and Holm-corrected (S1).
4. **The zone set is not tied to the trace location.** The zones are DE, FR, IN-SO, PL and SE; cell a is
   America/New_York. In May 2019, all 696 IN-SO hours are Electricity Maps estimates; the other four zones are
   fully measured.
5. **KILL-ended tasks are excluded.** The eligibility filter keeps only tasks with exactly one SCHEDULE and one
   FINISH (A-03, A-68). The master prompt's default is to keep them, because they carry most of the CPU usage.

## 3. Gap status

The full register is in [GAP_CLOSURE.md](GAP_CLOSURE.md). Totals: **18 closed, 40 partial, 16 open**.

| Group | Closed | Partial | Open | Largest remaining items |
|---|---|---|---|---|
| E (evidence) | 3 | 6 | 3 | Algorithm 1 (E9), redrawn architecture/controller figures (E8, E12) |
| P (prediction) | 3 | 5 | 2 | multi-hour carbon horizon (P8), intervals + oracle/no-forecast runs (P9), seasonal-naive baselines (P7) |
| M (energy/carbon) | 4 | 5 | 0 | wake latency/energy (M2), PUE factor (M6), κ = 1 run (M4) |
| O (optimisation) | 1 | 9 | 1 | temporal shifting + flexibility labels (O8), written formulation (O1), MILP check (O2) |
| X (setup) | 4 | 4 | 1 | missing baselines: NPA, DVFS-only, LR-MMT, greedy_min_ci, bounds (X3); SLATAH/PDM/SLAV/ESV (X8) |
| S (statistics) | 1 | 5 | 2 | energy/intensity decomposition (S4), Pareto front (S6), day-level unit (S2) |
| L (writing) | 0 | 0 | 6 | no revised paper text exists yet |
| D (data) | 2 | 6 | 1 | zone set (D7), KILL filter (D6), licences (D9) |

## 4. Rerun of the current pipeline (`paper_faithful`)

The `main` plan was rerun for all three existing setups into [results/paper_faithful/](results/paper_faithful/README.md):
800 runs, all `ok`. The rerun is **bit-identical** to the committed `runs.csv` files (max absolute difference 0.0
on energy, carbon, SLA, utilisation and migrations). Tests: 22/22 pytest and 11/11 JUnit pass.

Totals over the 50 runs per method (Google source). Effective intensity = total carbon ÷ total energy.

| Setup | Method | Energy (kWh) | Carbon (kg CO2e) | Eff. intensity (g/kWh) | SLA viol. (% mean) | Util. active (mean) | Migrations (mean) |
|---|---|---|---|---|---|---|---|
| 2011 | CEEM-ML | 189.4 | 10.3 | 54 | 8.73 | 0.398 | 139.7 |
| 2011 | EAH | 191.5 | 61.6 | 321 | 4.27 | 0.442 | 224.4 |
| 2011 | RLS | 204.3 | 52.6 | 258 | 4.28 | 0.443 | 245.0 |
| 2011 | SVC | 247.0 | 81.7 | 331 | 7.41 | 0.380 | 0 |
| 2019 + 2019 carbon | CEEM-ML | 31.7 | 0.73 | 23 | 0.53 | 0.143 | 191.8 |
| 2019 + 2019 carbon | EAH | 37.4 | 13.4 | 358 | 0.04 | 0.139 | 156.9 |
| 2019 + 2019 carbon | RLS | 38.7 | 11.5 | 297 | 0.04 | 0.144 | 191.3 |
| 2019 + 2019 carbon | SVC | 65.3 | 23.1 | 355 | 1.15 | 0.103 | 0 |

All setups and the synthetic source are in `summary_by_method.csv`.

**What the absolute numbers show.** The master prompt's S4 log split, applied to these totals, gives a result
opposite to the paper's. Almost all of CEEM-ML's carbon cut comes from a lower effective intensity, not from using
less energy. Against EAH, the energy term explains 1 % of the log carbon ratio for 2011 and 6 % for
2019 + 2019 carbon. Against SVC it explains 13–25 %. CEEM-ML's effective intensity of 23–54 g/kWh means it runs
almost everything in SE and FR. The carbon-agnostic baselines spread load over all five zones, including PL and
IN-SO.

The carbon result is therefore almost entirely spatial shifting between Europe and India. That makes the zone-set
decision (§5, item 2) and the missing latency and data-residency limits (O7, O8) central to the study, not details.
These figures use pooled totals. The README's headline numbers are means of per-condition improvements, so the two
will not match exactly.

## 5. Decisions needed from you before Phase 1

The master prompt's ground rule 7 says to ask before changing the research question or the set of regions, or
before requesting data. Each item below does at least one of those:

1. **Main setup.** Should the main study become 2019 cell a + co-temporal 2019 carbon (`google2019_carbon2019`),
   with 2011 kept as a secondary run? Recommended: yes. It matches the setup you describe and removes D-05.
2. **Zone set (D7, O7).** Should the zones follow the master prompt's default and match the cell time zones
   (US-NY-NYIS or US-MIDA-PJM for cell a, plus FI, BE and SG for spread)? The alternative is to keep
   DE/FR/IN-SO/PL/SE and either drop IN-SO or flag it as fully estimated. A new zone set means new API pulls with
   your key.
3. **KILL-ended tasks and a second cell (D5, D6, S2).** Both need new BigQuery exports. The current queries are a
   single scan of cell a, so a second cell doubles the BigQuery cost. Full-day evaluation also needs per-task usage
   for whole days, not 1 h arrival windows.
4. **Scope of Phases 4, 5 and 9.** Temporal shifting (O8), a MILP optimality check (O2), four new baselines (X3) and
   a full paper rewrite (L1–L6) are each substantial. Confirm that you want all of them, or name the subset.

### Your answers (2026-10-31) and what was done

1. **Main setup:** 2019 workload + 2019 carbon. This is the new profile `main` (A-73). The 2011 setup remains the
   default and the Phase 0 baseline.
2. **Regions:** zones in the cell's time zone. CA-ON, US-NE-ISNE, US-CAR-DUK, US-MIDA-PJM and US-SE-SOCO, all
   measured (≤ 5 % estimated hours). NYIS and CA-QC were rejected because all their May 2019 hours are estimates.
3. **BigQuery:** no billing, so no new exports. KILL-ended tasks, a second cell and full days stay out (D5, D6, X6).
4. **Scope:** temporal shifting (A-74, A-76), the exact optimiser check (A-77) and four baselines (A-75) are done.
   The paper rewrite (L1–L6) comes later.

## 6. Notes

* No `DECISIONS.md` was created. The existing [assumptions register](docs/assumptions_and_deviations.md) already
  records every open choice with its config key. Phase 1 will add a gap-ID → A-xx index to it rather than
  duplicate it.
* `.env` holds the Electricity Maps key and is git-ignored. The key was not read during this audit.
