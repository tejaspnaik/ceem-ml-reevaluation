# Gap closure register

One row per gap ID in the master prompt's Appendix A. **Status** is closed, partial or open. *Closed* means the
current code and docs already do what the master prompt asks. *Partial* means it is addressed but not to the
prompt's standard. *Open* means nothing addresses it yet. **Evidence** points at the code or docs that justify the
status. A-xx and D-xx refer to [docs/assumptions_and_deviations.md](docs/assumptions_and_deviations.md).
**Fix** names the master-prompt phase that will close the gap.

Phase 0 baseline, 2026-10-31: 18 closed, 40 partial, 16 open, 74 in total.
After the main-setup round (same day: 2019 + 2019 carbon, Eastern-time zones, temporal shifting, MILP check, four
baselines): **25 closed, 36 partial, 13 open**. Evidence for the main setup is under `results/main/`.

## E: reported evidence

| ID | Status | Evidence | Fix |
|---|---|---|---|
| E1 | partial | Carbon figure regenerated from run data: [make_figures.py:289](experiments/make_figures.py#L289) (fig02), paired fig08. No energy/intensity split shown. | P8: emissions per method + decomposition panel |
| E2 | partial | PUE not computed, stated in fig10 caption [make_figures.py:295](experiments/make_figures.py#L295), D-10. No PUE model. | P3 fixed PUE; P8 drop the PUE figure or show sensitivity only |
| E3 | partial | Statistics are real (paired t, Wilcoxon, Holm, d_z): [evaluate_results.py:51-66](experiments/evaluate_results.py#L51-L66). fig08 shows the paired improvements. No per-day strip plot with adjusted p. | P7/P8 |
| E4 | closed | SLA comes from our runs only (fig03, fig08). The README reports CEEM-ML as *worse* on SLA vs EAH/RLS. | none |
| E5 | closed | Energy vs each named baseline (EAH, SVC, RLS), fig01 + fig08; A-50. | P8 adds 95 % CIs per method |
| E6 | partial | Utilisation vs task count for all 4 methods (fig04). Not plotted against load as such; utilisation is of active hosts. | P8 |
| E7 | partial | Forecast plots with units on held-out data (fig05, fig06). One-step only, no intervals. | P2 |
| E8 | open | README has an ASCII pipeline diagram; no Fig. 1 replacement; MAIZX cited only in the spec audit, not in any write-up. | P8, P9 |
| E9 | open | No Algorithm 1 / pseudocode of the control loop (only the class Javadoc, [CeemMlPolicy.java:18-35](simulator/src/main/java/org/ceemml/sim/policy/CeemMlPolicy.java#L18-L35)). | P4 |
| E10 | closed | Absolute results per method: [results/tables/main_summary.csv](results/tables/main_summary.csv); `results/paper_faithful/` (this phase). | P6 adds the full Table I columns |
| E11 | partial | Headlines state "vs EAH/SVC/RLS" and mean of 10 per-condition values (README, A-50). No CIs on the headline numbers. | P6/P9 |
| E12 | open | Figs. 4/5 not redrawn. | P8 |

## P: prediction (Eqs. 1–2)

| ID | Status | Evidence | Fix |
|---|---|---|---|
| P1 | closed | G(t) = renewable %, lags 0 and 1; E(t) dropped (D-07): [train_gbr.py:30-31](ml/train_gbr.py#L30-L31), [predictors.yaml](configs/predictors.yaml). | none |
| P2 | partial | Treated as two separate models (LSTM workload, GBR carbon), documented. No hybrid combination exists. | P2: residual stacking as an option; current pair kept as `paper_faithful` |
| P3 | closed | Chronological split at hour 556.8; expanding `TimeSeriesSplit`; scaler from training data only ([train_lstm.py:111](ml/train_lstm.py#L111), [train_lstm.py:155](ml/train_lstm.py#L155)); leakage assert [prepare_data.py:360](ml/prepare_data.py#L360); tests `test_ml_samples_split_and_no_leakage`, `test_usage_forecasts_use_only_past_values`, `test_carbon_forecasts_aligned_and_causal`. | none (P2 rechecks if the split moves to days) |
| P4 | partial | W = per-VM CPU utilisation, 300 s (A-10). No per-host or cluster-level forecast target. | P2 |
| P5 | partial | Hyperparameters fixed and tabulated (A-11, A-15); none tuned; no equal tuning budget. | P2 |
| P6 | partial | RMSE, MAE, R², accuracy = 100·(1−Σ\|e\|/Σ\|y\|) defined: [evaluate_predictors.py:22-26](ml/evaluate_predictors.py#L22-L26). No MAPE/sMAPE/MASE; no per-zone breakdown. | P2 |
| P7 | partial | Carbon: persistence, seasonal naive (24 h) and linear regression at 1 h; persistence and seasonal naive per horizon 1–24 h ([evaluate_predictors.py](ml/evaluate_predictors.py), `results/main/tables/carbon_horizons.csv`). Workload: no seasonal naive. | P2 (workload side) |
| P8 | closed | Direct GBR per horizon 1–24 h (A-76): [train_gbr.py](ml/train_gbr.py), `ci_hat_h1..h24` in `carbon_forecasts.csv`, used through [CarbonSeries.java](simulator/src/main/java/org/ceemml/sim/CarbonSeries.java) `forecastAt`. Finding: GBR beats persistence at 1–12 h, but from about 4 h on, seasonal naive is as good or better (MAE at 6 h: 13.1 vs 14.7 g/kWh). | none |
| P9 | open | No prediction intervals; no oracle / persistence-forecast simulation runs. σ of LSTM error is used only as a risk input (A-36). | P2, P5 bounds |
| P10 | closed | 10,000 samples = 8,000 training-period + 2,000 test-period (task, 300 s step) windows (A-12, D-06). | none |

## M: energy and carbon (Eqs. 3, 4, 6)

| ID | Status | Evidence | Fix |
|---|---|---|---|
| M1 | closed | Frequency term in power: `P_idle + (P_max−P_idle)·(V/V0)²·min(f, U)`: [DvfsPowerHost.java:126-128](simulator/src/main/java/org/ceemml/sim/DvfsPowerHost.java#L126-L128); test `dvfsPowerLevelsAndStateTransitions`. | none |
| M2 | partial | Sleep state and P_sleep (0/5/15 W sensitivity): [DvfsPowerHost.java:103-123](simulator/src/main/java/org/ceemml/sim/DvfsPowerHost.java#L103-L123); test `sleepPowerIsAccountedUntilTheLatestDeadline`. Wake-up is instant and free (A-26). | P3: wake latency + energy as parameters |
| M3 | closed | Accounting uses observed intensity: [CeemDatacenter.java:297](simulator/src/main/java/org/ceemml/sim/CeemDatacenter.java#L297) → `CarbonSeries.integral` (D-08). Test `emissionsFollowObservedIntensityNotForecasts`. | none |
| M4 | partial | V²f with a published V/f table (A-24, A-25), so κ ≈ 3; CPU capacity scales with f, so work slows. No fixed-voltage (κ = 1) run. | P3 |
| M5 | closed | Per host, per event, split at hour boundaries: [CeemDatacenter.java:290-309](simulator/src/main/java/org/ceemml/sim/CeemDatacenter.java#L290-L309). | none |
| M6 | partial | PUE not modelled, and the claim is not made (D-10). | P3: fixed PUE per DC + 1.1–1.6 sensitivity |
| M7 | closed | SPECpower-sourced P_idle/P_max per host class: [hosts.yaml](configs/hosts.yaml); DVFS table sourced (A-25, Pentium M: weak but cited). | P3 may replace the V/f table if a Xeon source is found |
| M8 | partial | kWh, kgCO2, gCO2eq/kWh used throughout; lifecycle factors stated (A-06). Average-vs-marginal not stated anywhere. | P9 |
| M9 | partial | Migration CPU overhead simulated, energy estimate reported separately (`migration_energy_est_kwh`, A-35). Network/memory/storage and embodied scope not stated. | P3/P9 |

## O: optimisation and scheduling (Eqs. 5, 7, 8)

| ID | Status | Evidence | Fix |
|---|---|---|---|
| O1 | partial | Implicit variables: VM→host, host sleep, P-state ([CeemMlPolicy.java:99-190](simulator/src/main/java/org/ceemml/sim/policy/CeemMlPolicy.java#L99-L190)). Not written as a formulation; no start-time or region-of-job variables. | P4 |
| O2 | closed | Greedy ΔF ranking; per-tick decision time in every run (`decision_ms_mean/max`; CEEM-ML 4.0 ms mean). Checked against an exact MILP ([milp_check.py](experiments/milp_check.py), A-77): gap 0 % at 20 VMs, ≤ 0.06 % at 40, **20.6 % mean at 60 VMs** (`results/main/tables/milp_check.md`). | improving the heuristic is not in scope |
| O3 | partial | Dimensionless terms (A-33), weights 0.4/0.4/0.2, λ = 0.1. References are P_ref/C_ref, not baseline values; weights not chosen on validation days. | P4 |
| O4 | partial | Explicit rule (A-34): [CeemMlPolicy.java:279-300](simulator/src/main/java/org/ceemml/sim/policy/CeemMlPolicy.java#L279-L300); weights logged per tick in `intervals.csv`; adaptive vs fixed in sensitivity `weights`. No weights-over-time plot. | P4/P8 |
| O5 | partial | U_min is a trigger, not a constraint; RAM, vCPU ratio, U_max enforced ([BasePolicy.java:117-124](simulator/src/main/java/org/ceemml/sim/policy/BasePolicy.java#L117-L124)). Deadlines are not constraints. | P4 |
| O6 | closed | Eq. 7 replaced by a capacity-aware carbon term in F; Eq. 7 kept as baseline `GREEDY_MIN_CI` ([GreedyMinCiPolicy.java](simulator/src/main/java/org/ceemml/sim/policy/GreedyMinCiPolicy.java)); tests `carbonAwarePlacementFallsBackWhenCleanHostIsFull`, `greedyMinCiUsesTheCleanestZone`. | none |
| O7 | closed | Main setup: 5 measured zones in cell a's time zone, 20 hosts each (A-73); single-region configuration US-MIDA-PJM in the `carbon_variation` and `temporal_shift` studies. | none |
| O8 | partial | Flexibility label from tier and class (A-74, `flexible()` in [run_experiments.py](experiments/run_experiments.py)); temporal shifting in `CeemMlPolicy.releaseTime`; test `temporalShiftDefersOnlyFlexibleTasksToACleanerHour`. Main matrix (windows at 09/21 UTC, ρ = 1.25): no task deferred. Study `shift_time_of_day` (A-78, ρ = 2, carbon replayed 0–9 h later): deferrals only with all zones at 12/00 and 15/03 UTC starts (mean 16 of 500 tasks over all start times); carbon −1.2 % (n = 20 paired, Wilcoxon p = 0.29), SLA violations +0.42 pp; PJM alone never defers. | real windows at other hours need a BigQuery export |
| O9 | partial | Forecast-based overload, MMT selection, placement by F, CloudSim migration model; LR detection now compared (LR-MMT baseline). No hysteresis. | P4 |
| O10 | partial | Task = one VM = one cloudlet (A-29); decision timing in README. No written hierarchy. | P4 |
| O11 | closed | Per-host, per-tick governor from forecast demand with throttle-risk constraint (A-36, [CeemMlPolicy.java:200-226](simulator/src/main/java/org/ceemml/sim/policy/CeemMlPolicy.java#L200-L226)); compared with threshold rule and no DVFS (sensitivity). | P5 adds DVFS-only baseline |

## X: experimental setup and baselines

| ID | Status | Evidence | Fix |
|---|---|---|---|
| X1 | closed | EAH, SVC, RLS run on every scenario, in every comparison table and figure. | none |
| X2 | partial | Designs stated (A-60…A-62); RLS trained on 40 training windows. No equal tuning budget across methods. | P5 |
| X3 | partial | Added NPA, DVFS-only, LR-MMT, greedy_min_ci (A-75) to every run and comparison. Still missing: carbon-agnostic CEEM-ML in the main matrix (β = 0 is a sensitivity point only), oracle and persistence-forecast bounds. | out of the agreed scope |
| X4 | closed | 100–1,000 tasks, one grid for all results ([replication.yaml:25](configs/replication.yaml#L25)). | none |
| X5 | partial | Every parameter is in `configs/*.yaml`. No single simulation-parameter table. | P6 Table III |
| X6 | partial | 2019 cell a, filters and queries in [scripts/bigquery/](scripts/bigquery/1_window_instances.sql) and A-68. KILL-ended tasks dropped ([1_window_instances.sql:15](scripts/bigquery/1_window_instances.sql#L15)); kept because a re-export needs BigQuery billing. | blocked on BigQuery |
| X7 | closed | Poisson generator fully specified (A-45), labelled `synthetic` everywhere. | none |
| X8 | partial | Deadline = arrival + 1.25 × duration ([scheduling.yaml:10](configs/scheduling.yaml#L10)), 1.1/1.25/1.5 sensitivity. No SLATAH, PDM, SLAV, ESV. | P1 (k default), P5 metrics |
| X9 | closed | CloudSim tag 5.0 at commit 6790fec, own DVFS extension (D-01, D-02). | none |

## S: evaluation and statistics

| ID | Status | Evidence | Fix |
|---|---|---|---|
| S1 | closed | Paired t + Shapiro + Wilcoxon, Holm, d_z, 95 % CI, unit = seed (= window): [evaluate_results.py:40-66](experiments/evaluate_results.py#L40-L66), [:141-145](experiments/evaluate_results.py#L141-L145). | P7 moves the unit to evaluation days and adds bootstrap CIs |
| S2 | partial | 10 seeds per condition, each a different 1 h test window; CIs in `statistics.csv`. One cell only, not days. | P6 |
| S3 | partial | Some ablations as sensitivity studies (DVFS none, β = 0, single zone), on 5 seeds. No forecasting / consolidation ablation. | P6 |
| S4 | open | No energy vs intensity decomposition. | P6 (effective intensity already added to `results/paper_faithful/`) |
| S5 | partial | Sensitivity: arrival rate, thresholds, DVFS levels and rule, zones, weights, deadline factor, sleep power ([replication.yaml:39-66](configs/replication.yaml#L39-L66)). Missing: PUE, wake latency, forecast noise, emission-factor type. | P6 |
| S6 | open | fig09 shows per-condition trade-off points, not a weight sweep / Pareto front. | P6 |
| S7 | partial | Per-tick decision time per run (`decision_ms_mean/max`) and greedy vs MILP solve times. No runs above 100 hosts, no ML energy. | P6 |
| S8 | partial | Migrations, wakeups, active hosts, mean response and slowdown reported. No delay percentiles, no explicit state-transition count. | P6 |

## L: literature and writing

| ID | Status | Evidence | Fix |
|---|---|---|---|
| L1 | open | No revised paper text in the repo. | P9 |
| L2 | open | Same. | P9 |
| L3 | open | Same (repo uses "CEEM-ML" consistently). | P9 |
| L4 | open | Same. | P9 |
| L5 | open | Same. | P9 |
| L6 | open | No licence or attribution statement for either dataset anywhere in the repo. | P1 (DATA.md), P9 |

## D: data substitution

| ID | Status | Evidence | Fix |
|---|---|---|---|
| D1 | closed | Main setup (profile `main`) pairs May 2019 tasks with **co-temporal May 2019** carbon data (A-73), so no year mapping is needed. The 2011 legacy setup keeps its offset alignment (D-05). | none |
| D2 | closed | UTC axis; 2019 trace offset from Google's convention ([prepare_data.py:42](ml/prepare_data.py#L42)); zones in cell a's time zone (A-73); tests `test_cell_series_aligned_to_axis_hour_zero`, `test_main_zone_data_is_measured_and_complete` (first timestamp = axis origin). | none |
| D3 | closed | Each hourly value is held constant over its hour: [CarbonSeries.java:55-57](simulator/src/main/java/org/ceemml/sim/CarbonSeries.java#L55-L57), [:68-78](simulator/src/main/java/org/ceemml/sim/CarbonSeries.java#L68-L78); test `carbonIntegralUsesEachHoursIntensity`. | P1 adds a known-timestamp test |
| D4 | partial | NCU/NMU 1.0 = 16 cores / 64 GB (A-04, A-69, [workload.yaml:6](configs/workload.yaml#L6)). No per-host-class mapping; GCU vs MIPS not discussed. | P1 |
| D5 | partial | Cell a only, 1,500-task pools per 1 h window, N ≤ 1,000; a second cell or full days need new BigQuery exports (no billing). No check that the sample keeps the cell's load shape. | load-shape check possible from existing data |
| D6 | partial | Filters documented (A-68); alloc-set instances excluded; KILL/EVICT/FAIL/LOST dropped; only average usage kept. Kept as is: changing it needs a new BigQuery export, and billing is not enabled (your decision). | blocked on BigQuery |
| D7 | closed | Zones CA-ON, US-NE-ISNE, US-CAR-DUK, US-MIDA-PJM, US-SE-SOCO, all in America/New_York time; estimated hours 4.7 / 0.3 / 0 / 0 / 0 %; lifecycle factors; NYIS and CA-QC rejected as 100 % estimated (A-73); test checks ≤ 5 %. | none |
| D8 | closed | G = renewable % with lags 0, 1 only; E dropped (A-15, D-07). | none |
| D9 | open | No CC-BY attribution for the trace, no Electricity Maps terms note. | P1 DATA.md |
