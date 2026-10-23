# Reproduction Report — CEEM-ML (Santhiya S. et al., ICICACS 2026)

All numbers below are produced by the code in this repository and can be traced to a file: run-level records in
`results/raw/runs.csv`, tables in `results/tables/`, figures (with their data) in `results/figures/`.
The paper's numbers are quoted only as reference claims. IDs A-xx / D-xx refer to
[`assumptions_and_deviations.md`](assumptions_and_deviations.md).

## 1. Original paper and research objective

The paper proposes CEEM-ML, a carbon-aware cloud scheduler: an LSTM forecasts workload (Eq. 1), Gradient Boosting
forecasts grid carbon intensity (Eq. 2), and an adaptive scheduler places VMs, consolidates under-used hosts and sets
DVFS levels to minimise `F = α(t)E + β(t)CO2 + γ(t)SLA + λE_migration` (Eq. 5) with weights adapted by feedback
(Eq. 8). It reports, against "traditional heuristic-based scheduling" in CloudSim 5.0 with 100 hosts: −27.9 % energy,
−30.6 % carbon, +21.4 % utilisation, −17.2 % SLA violations, 95.6 % prediction accuracy, −18.3 % RMSE, p < 0.01.
The paper gives no hyper-parameters, seeds, data subsets or numerical tables, and seven of its twelve figures show
content unrelated to their captions (Phase 0 audit: [`paper_specification_and_gaps.md`](paper_specification_and_gaps.md) §5).
The objective here is therefore to rebuild the method faithfully, run the experiments the paper describes, and
compare the outcome with its claims.

## 2. Reproduced architecture

```text
Google 2011 trace + Electricity Maps (5 zones)  --ml/prepare_data.py-->  tasks, usage, carbon, 10,000 ML samples
   --ml/train_lstm.py, ml/train_gbr.py-->  LSTM (Eq. 1), GBR (Eq. 2)  --ml/predict.py-->  one-step forecasts (CSV)
   --experiments/run_experiments.py-->  CloudSim 5.0 simulator (Java): CeemDatacenter + 100 DvfsPowerHosts +
        CEEM-ML | EAH | SVC | RLS policy  -->  per-run summary/tasks/intervals  -->  evaluate_results.py, make_figures.py
```

The Python ⇄ Java hand-off is CSV only (README "Data formats"). Every value is set in `configs/*.yaml`.

## 3. Software environment and versions

| Component | Version |
|---|---|
| OS / hardware | Windows 11 Pro 10.0.26100; AMD Ryzen 7 7840HS (8 cores / 16 threads), 15.2 GB RAM (GPU not used) |
| Java / build | OpenJDK 17.0.20.1 (Temurin), Maven 3.9.16 |
| Simulator | CloudSim **5.0** = GitHub tag `5.0`, commit `6790fecd4b390af92891b1917c3b7f158ee917c2`, built from source (D-01); commons-math3 3.4.1; JUnit 5.11.4 |
| Python | 3.13.3; numpy 2.5.4, pandas 3.1.0, pyarrow 26.0.0, scikit-learn 1.9.1, scipy 1.18.1, torch 2.14.1+cpu, matplotlib 3.11.2, PyYAML 6.0.3, pytest 9.1.1 (all pinned in `requirements.txt`) |

Wall-clock on this machine: data preparation ≈ 2 min (task_events 60 s, task_usage 64 s), predictor training ≈ 25 s,
RLS training 93 s, 400-run matrix ≈ 6 min and 195 sensitivity runs ≈ 3 min with 6 parallel JVMs (5.2 s per run),
test suites ≈ 1.5 min.

## 4. Datasets and preprocessing

Details and statistics: [`dataset_report.md`](dataset_report.md) (generated).

* **Workload:** Google `clusterdata-2011-2` `task_events` and `task_usage` (500 parts each). All 1,000 supplied files
  match Google's official SHA-256 sums. 144.6 M task events were scanned; tasks are kept if they were scheduled exactly
  once, never evicted/failed/killed/lost, finished inside the trace and ran 5 min–6 h (565,204 tasks in the 50 arrival
  windows used). A seeded 1,500-task pool per window (75,000 tasks) received per-window CPU utilisation from
  `task_usage` (986,793 rows matched; 0.44 % of task-windows gap-filled). Requests map to the smallest of four VM
  types (1–8 vCPU, 2–16 GB), scaling normalised units to a 16-core / 64 GB machine (A-04).
* **Carbon:** five user-supplied hourly Electricity Maps series (DE, FR, IN-SO, PL, SE), 2026-09-05 03:00 → 2026-10-04
  02:00 UTC, 696 h each, no gaps or duplicates; means from 24 (SE) to 640 (PL) gCO2eq/kWh. Trace second 0 is aligned
  with the first carbon hour (A-02, D-05).
* **Synthetic:** per seed 1,000 tasks with Poisson arrivals, truncated-exponential durations (mean 40 min) and AR(1)
  utilisation (A-45).
* **Split:** chronological at 80 % of the 696 h axis (hour 556.8). Training-period windows feed predictor training and
  RLS training; all evaluation runs use test-period windows.
* **ML dataset (R10):** 10,000 workload samples (8,000 train / 2,000 test) with the carbon intensity of every zone at
  each sample's hour; carbon forecasting uses all 3,480 hourly observations (D-06). Tests assert that no training
  sample lies at or after the split and that every feature window contains only earlier values.

## 5. LSTM and GBR implementation

* **LSTM (Eq. 1):** forecasts a VM's CPU utilisation in the next 300 s window from its previous 12 windows (A-10);
  1 layer, 32 hidden units, Adam (lr 1e-3), batch 64, early stopping on the chronologically last 10 % of the training
  split (stopped at epoch 15), input scaler stored inside the model (A-11). VMs without history use the training-period
  mean utilisation 0.248 (A-14).
* **GBR (Eq. 2):** forecasts the next hour's intensity from `C(h), C(h−1), C(h−2), C(h−23)`, renewable share
  `G(h), G(h−1)`, hour of day and zone (A-15). `E(t)` is undefined in the paper and absent from the data (D-07).
  Feature importance is dominated by `C(h)` (97 %).

## 6. Training and evaluation methodology

Both models are fitted only on the training split; 5-fold expanding-window cross-validation runs inside the training
split; the test split is scored once. Baselines on identical inputs: persistence and ordinary linear regression
("standalone regression", A-17). Accuracy is defined as `100·(1 − Σ|e|/Σ|y|)` because the paper gives no formula (A-16).

| Target | Model | Test RMSE | Test MAE | Accuracy % | R² | RMSE vs. linear | RMSE vs. persistence | 5-fold CV RMSE |
|---|---|---|---|---|---|---|---|---|
| VM utilisation | **LSTM** | 0.138 | 0.086 | 70.6 | 0.586 | −0.5 % | +6.8 % | 0.172 ± 0.015 |
| | Persistence | 0.148 | 0.076 | 73.9 | 0.524 | | | |
| | Linear regression | 0.138 | 0.087 | 70.4 | 0.590 | | | |
| Carbon intensity (gCO2eq/kWh) | **GBR** | 16.3 | 11.4 | 96.7 | 0.997 | −2.7 % | +45.1 % | 20.0 ± 5.7 |
| | Persistence | 29.6 | 17.3 | 95.0 | 0.989 | | | |
| | Linear regression | 15.9 | 10.9 | 96.8 | 0.997 | | | |

The LSTM beats persistence in RMSE but ties linear regression, and it systematically under-predicts high
utilisation (forecasts plateau near 0.75–0.8 when the VM runs at ~1.0; `results/figures/fig05_workload_prediction.png`).
The GBR tracks all five zones closely (fig06) but is not better than a linear autoregression on the same inputs.

## 7. CloudSim environment and assumptions

* CloudSim 5.0 engine, `PowerDatacenter`, `PowerHost`, `PowerVm`, `CloudletSchedulerDynamicWorkload`,
  `VmSchedulerTimeSharedOverSubscription` and its migration model are used unmodified; extensions are subclasses (D-03).
* 100 hosts: per zone 7 × S (8 cores, 32 GB), 7 × M (12 cores, 48 GB), 6 × L (16 cores, 64 GB); idle/max power from
  SPECpower_ssj2008 results of 2012 Xeon E5 servers (58.2/171 W, 56.2/205 W, 52.3/240 W; A-20). Host order is shuffled
  per seed so carbon-agnostic policies are not biased towards a zone.
* One VM + one cloudlet per task; the cloudlet's demand follows the task's trace window by window and its length is
  the trace's work, so an unthrottled task finishes exactly at its trace duration (A-29). Allocation limits for every
  policy: RAM 1:1, vCPU:core ≤ 4 (OpenStack defaults, A-30). Decisions every 300 s on the trace grid; arrivals are
  placed immediately; completions get exact events (no rounding to ticks).
* Two CloudSim 5.0 defects were found and worked around without editing CloudSim (D-03): a migrating VM could be
  advanced at the 10 % share reserved on its target, and a VM migrating back to a former host received 90 % instead of
  10 % because the source's "migrating-out" mark is never cleared, which crashed EAH runs (`NoSuchElementException`).
  Both have regression tests.

## 8. Energy and carbon models

* Power (Eq. 3 + Eq. 6): `P = P_idle + (P_max − P_idle)·(V_l/V_0)²·min(f_l/f_0, U_nominal)` for a powered-on host;
  0 W when asleep (CloudSim convention, A-26). DVFS P-states use the published Pentium-M SpeedStep V/f ratios
  (6 levels down to f = 0.375, A-25).
* Energy: power is constant between simulation events, so `E = Σ_hosts Σ_intervals P·Δt` is exact.
* Carbon (Eq. 4): `CO2 = Σ_hosts ∫ P(t)·CI_zone(t) dt` with the **observed** hourly intensity of the host's zone, split
  exactly at hour boundaries (D-08: the paper multiplies by the predicted value, which cannot measure emissions).
* Checked by hand-computed unit tests: e.g. 2 hosts, one 2-vCPU task at 50 % for 600 s → 125 W × 600 s =
  0.0208333 kWh; 12.5 g on PL vs. 0.4167 g on SE (`java -jar simulator/target/ceem-sim.jar --selftest`).

## 9. CEEM-ML scheduling procedure

Every 300 s (`CeemMlPolicy.onTick`): (1) read LSTM forecasts of every running VM and GBR forecasts of every zone;
(2) update α, β, γ from expected load, carbon level relative to the last 24 h, and online SLA risk (A-34);
(3) hosts whose expected utilisation exceeds U_max = 0.8 shed VMs (smallest RAM first) to the host with the lowest
ΔF; (4) hosts below U_min = 0.2 are evacuated and put to sleep only if the total ΔF of moving all their VMs and
sleeping the host is negative; (5) each host gets the P-state that minimises the objective among levels whose expected
throttled-VM fraction is ≤ δ = 0.05 (A-36). New tasks are placed immediately on the feasible host with the lowest ΔF
(RAM, vCPU ratio, expected utilisation ≤ U_max). ΔF combines normalised power, carbon (power × forecast intensity of
the host's zone), an SLA-risk proxy and migration energy (A-33), so a cleaner zone wins only when the whole objective
improves (Eq. 7 under capacity constraints). Every decision and its reason are logged
(`results/raw/runs/demo__google__N100__s0__CEEM_ML/decisions.log`), e.g.
`PLACE task … -> host 2 (SE/L, C^=27) dF=0.00466 [dE 0.0101 dC 0.0006 dR 0.0000]; next best host 7 …` and
`KEEP host 9 (SE, expected U 0.05): evacuation would not lower F (dF=0.01497)`.

## 10. EAH, SVC and RLS implementations

| | Uses | Placement | Consolidation | DVFS |
|---|---|---|---|---|
| **EAH** (A-60) | measured utilisation of the last window | power-aware best fit (min ΔP incl. wake-up) | static 0.2/0.8 thresholds, minimum-migration-time selection | none |
| **SVC** (A-61) | reservations only | first fit in host order | none | none |
| **RLS** (A-62) | measured utilisation + observed current intensity | Q-learning (12 states × 4 heuristics: PABFD, CLEAN, SPREAD, PACK), ε-greedy | EAH's triggers | none |
| **CEEM-ML** | LSTM + GBR forecasts | min ΔF of Eq. 5 | forecast-based thresholds + objective test | objective rule with SLA constraint |

RLS was trained on 40 training-period windows (ε 1.0 → 0.05, 93 s) and evaluated with ε = 0.05 from the saved
Q-table (`models/rls_qtable.csv`). Its reward uses the same weighted terms as CEEM-ML, so RLS is a carbon-aware
learned baseline rather than a straw man; the learned table prefers different actions in different states
(fig12, `rls_qtable.csv`).

## 11. Experiment matrix and repetitions

Fixed configuration ([`experiment_protocol.md`](experiment_protocol.md)): 4 algorithms × 2 workload sources × N ∈
{100, 250, 500, 750, 1000} × 10 seeds = **400 runs, all successful** (0 failed, 0 hit the 24 h cap, 0 unfinished tasks).
A seed fixes the task sample, test window (hours 558 + 12k), host layout and RL exploration, identically for all
algorithms (paired design). 195 supplementary sensitivity runs (N = 500, 5 seeds) and 4 logged demo runs were also
run. Design iteration used training-period windows only; one early probe on a test window is disclosed in the
development note of the assumptions register.

## 12. Performance metrics and formulas

Energy (kWh), carbon (kgCO2eq), SLA violation rate `N_delay/N_total` with deadline `arrival + 1.25 × duration`
(Eq. 9), time-weighted utilisation of powered-on hosts relative to full-frequency capacity, active hosts, migrations,
energy per task. Improvement: `(baseline − CEEM)/baseline × 100` per (source, N) on means, averaged over the 10
conditions; utilisation as relative % and percentage points. **PUE is not reported:** only IT energy is modelled, and
the paper's "PUE" figure is a bibliometric chart (D-10); energy per completed task is shown instead (fig10).

## 13. Quantitative comparison with the paper's reference claims

Condition means for the smallest and largest load (all conditions: `results/tables/main_summary.csv`):

| Source, N | Algorithm | Energy kWh | CO2 kg | SLA viol. % | Utilisation | Active hosts | Migrations |
|---|---|---|---|---|---|---|---|
| Google, 100 | CEEM-ML | 0.703 | 0.021 | 4.40 | 0.343 | 1.9 | 19 |
| | EAH | 0.807 | 0.271 | 1.70 | 0.354 | 1.9 | 24 |
| | SVC | 0.991 | 0.313 | 2.50 | 0.323 | 2.7 | 0 |
| | RLS | 0.855 | 0.212 | 1.30 | 0.379 | 2.0 | 28 |
| Google, 1000 | CEEM-ML | 7.590 | 0.569 | 10.64 | 0.419 | 18.0 | 287 |
| | EAH | 7.374 | 2.296 | 5.84 | 0.476 | 13.5 | 469 |
| | SVC | 9.393 | 3.129 | 10.07 | 0.421 | 20.2 | 0 |
| | RLS | 7.767 | 2.014 | 5.55 | 0.473 | 15.0 | 488 |
| Synthetic, 1000 | CEEM-ML | 8.042 | 0.693 | 0.00 | 0.367 | 15.4 | 229 |
| | EAH | 7.924 | 2.569 | 0.00 | 0.422 | 11.5 | 212 |
| | SVC | 11.863 | 3.888 | 0.00 | 0.263 | 23.8 | 0 |
| | RLS | 8.571 | 2.012 | 0.00 | 0.406 | 13.3 | 251 |

Improvement of CEEM-ML (mean of the 10 per-condition values; positive = CEEM-ML better):

| Metric | Paper | vs EAH (primary) | vs SVC | vs RLS |
|---|---|---|---|---|
| Energy reduction | 27.9 % | **4.6 %** | **30.6 %** | **11.8 %** |
| Carbon reduction | 30.6 % | **85.9 %** | **90.0 %** | **83.0 %** |
| Utilisation improvement | 21.4 % | **−10.4 %** (−4.4 pp) | **+18.7 %** (+5.1 pp) | **−10.6 %** (−4.4 pp) |
| SLA violation reduction | 17.2 % | **−112.8 %** (≈ 2× more) | **−28.2 %** | **−125.5 %** |
| Prediction accuracy | 95.6 % | LSTM 70.6 %, GBR 96.7 % (our definition) | | |
| RMSE reduction vs. regression | 18.3 % | LSTM −0.5 %, GBR −2.7 % | | |

Reading the results:
* **Carbon:** far larger than the paper's 30.6 %, and the mechanism is spatial. CEEM-ML runs almost all its load in
  the SE and FR zones (fig13) whose mean intensity is about 15–25× lower than PL or IN-SO. With all hosts in one zone
  (DE) the reduction against EAH falls to **11.0 %** (sensitivity `carbon_variation`), close to the 12.5 % energy
  difference in that setting. Removing the carbon weight (β = 0) shrinks it to about 14 % (1.03 kgCO2 vs. 1.21 for EAH,
  against 0.12 with the default weights).
* **Energy:** CEEM-ML uses 30.6 % less energy than static consolidation (SVC) — numerically close to the paper's
  27.9 % — and 11.8 % less than RLS. Against EAH the gain is 4.6 % on average and shrinks with load (Google: 12.9 % at
  N = 100, −2.9 % at N = 1000). DVFS is the main source of savings (no-DVFS variant: +15 % energy).
* **Utilisation:** CEEM-ML keeps more hosts awake than EAH (concentration in 40 clean-zone hosts, a risk term that
  discourages tight packing, and evacuations only when the objective improves) and runs them at lower frequency, so
  utilisation relative to full-frequency capacity is 4.4 pp lower than EAH and 5.1 pp higher than SVC.
* **SLA:** on the Google trace CEEM-ML violates deadlines about twice as often as EAH and RLS (e.g. 10.6 % vs. 5.8 % at
  N = 1000); on the smooth synthetic workload no algorithm violates any deadline. For the baselines, violations are
  concentrated in a few jobs whose tasks arrive together with correlated high CPU use (Google, N = 1000: the three most
  affected jobs account for 94–98 % of EAH/SVC/RLS violations, ≈ 3.5–3.8 of 57 jobs per run). CEEM-ML's violations spread
  over 8.3 jobs on average (top three: 83 %), consistent with additional DVFS throttling: forecasts under-predict high
  utilisation, and the full P-state table raises violations from 5.2 % to 8.7 % while saving 13 % energy (sensitivity
  `dvfs_levels`). The excess consists of moderate slowdowns: with deadline factor 1.5 instead of 1.25 the rates
  converge (3.5 % vs. 3.0 %).
* **Sleep power:** with 0 W sleeping hosts (CloudSim's convention) the carbon reduction against EAH in the N = 500 study is 89.7 %; at 5 W per sleeping host it is 54.0 % and at 15 W 28.4 % (energy: 7.3 %, 5.0 %, 3.1 %), because idle hosts in high-intensity zones keep emitting whichever scheduler runs. The size of the carbon result therefore depends strongly on an assumption the paper does not state (sensitivity `sleep_power`; no verified server S3 measurement was found).
* **Predictors:** neither the 95.6 % accuracy nor the 18.3 % RMSE reduction is reproduced.

## 14. Statistical evaluation

Pooled seed-paired tests (n = 100 pairs per baseline; relative differences, SLA in percentage points; Holm over 12
tests; `results/tables/statistics.csv`):

| Comparison | Mean improvement (95 % CI) | Holm p (t) | Holm p (Wilcoxon) | d_z | Significant at 0.01 |
|---|---|---|---|---|---|
| Energy vs EAH | +4.1 % (2.7 … 5.5) | 2.8e-07 | 2.7e-06 | 0.57 | yes, CEEM-ML better |
| Energy vs SVC | +29.9 % (28.2 … 31.5) | < 1e-50 | < 1e-16 | 3.59 | yes, better |
| Energy vs RLS | +11.4 % (10.0 … 12.9) | < 1e-27 | < 1e-15 | 1.58 | yes, better |
| Carbon vs EAH / SVC / RLS | +83.9 / +89.1 / +80.2 % | < 1e-80 | < 1e-16 | 8.7 / 15.8 / 7.0 | yes, better |
| Utilisation vs EAH / RLS | −10.3 / −10.7 % | < 1e-28 | < 1e-15 | −1.7 | yes, **worse** |
| Utilisation vs SVC | +20.1 % (16.4 … 23.8) | 1.3e-17 | 2.0e-12 | 1.07 | yes, better |
| SLA vs EAH / RLS | −2.2 / −2.2 pp | ~2.5e-08 | ~1e-08 | −0.64 | yes, **worse** |
| SLA vs SVC | −0.66 pp (−1.66 … +0.34) | 0.20 | 0.04 | −0.13 | no |

Normality of the differences is rejected for several comparisons (Shapiro–Wilk), which is why the Wilcoxon test is
required alongside the t-test. Per condition (n = 10) 37 of 120 t-tests are significant after Holm correction, but the
pre-registered criterion (t **and** Wilcoxon) is met by none: with 10 pairs the smallest exact Wilcoxon p is 0.00195,
which cannot survive a 120-test Holm adjustment at 0.01. **The paper's p < 0.01 is reproduced for energy and carbon
reductions against every baseline, but the same tests show significantly worse SLA and utilisation against EAH and RLS.**

## 15. Figures and tables

| File | Content |
|---|---|
| `fig01_energy`, `fig02_carbon`, `fig03_sla`, `fig04_utilization` | Means vs. task count per algorithm, Google and synthetic panels (paper Figs. 6–9 equivalents) |
| `fig05_workload_prediction`, `fig06_carbon_prediction`, `fig07_predictor_errors` | Predictor quality (paper Fig. 11 equivalent) |
| `fig08_paired_improvements` | Paired differences with 95 % CIs (statistical validation; paper Fig. 12 equivalent) |
| `fig09_tradeoff` | Energy vs. carbon reductions together with SLA change per condition |
| `fig10_energy_per_task` | Energy per completed task (PUE not computable) |
| `fig11_sensitivity_*` | Seven supplementary studies |
| `fig12_rls_training`, `fig13_energy_by_zone` | RL training curve; where the energy was consumed |
| `results/tables/summary.md`, `claims_comparison.md`, `statistics.csv`, `improvements.csv`, `sensitivity.csv`, `predictor_metrics.md` | Tables |

Every figure has its plotted data in `results/figures/data/<name>.csv` and is regenerated by
`experiments/make_figures.py`. None of the paper's figures were re-drawn: they show unrelated content (§1).

## 16. Limitations and discrepancies

* Simulation only: CloudSim abstracts CPU contention, networking and migration; inter-zone migrations cost the same as
  intra-zone ones; hosts wake instantly and sleep at 0 W (A-26), which favours aggressive consolidation and spatial
  carbon shifting (at 15 W per sleeping host the carbon reduction against EAH falls from 89.7 % to 28.4 %).
* The 2011 workload and the 2026 carbon data are aligned artificially (D-05); temporal carbon effects are therefore
  illustrative.
* Each scenario is a 1-hour arrival window of 100–1000 Google tasks (mean duration ≈ 0.7 h); short tasks make
  deadline-based SLA very sensitive to brief slowdowns, and Google jobs arrive as correlated bursts that every policy
  must place on prior estimates.
* Hardware power values come from SPECpower tests with less RAM than simulated; DVFS uses voltage ratios from a laptop
  CPU table because Xeon E5 per-P-state voltages are not published (A-25).
* The throttle-risk model assumes Gaussian forecast errors; actual errors are heavy-tailed and biased at high
  utilisation, which is part of why CEEM-ML's DVFS costs SLA.
* Unspecified elements (weights, update rule, thresholds, deadlines, baseline internals, RL design) are our documented
  choices; different defensible choices would change the magnitudes (see sensitivity studies).
* Electricity Maps provenance (API plan, lifecycle vs. direct factors) of the supplied carbon files is not recorded.
* The 10,000-sample requirement could be met only for workload samples (D-06).

## 17. Deviations from the original paper

D-01 CloudSim 5.0 taken from its GitHub tag (POM still says 4.0) · D-02 DVFS levels added as an extension · D-03 own
energy/carbon accounting, dynamic arrivals and two CloudSim bug workarounds · D-04 reactive policies see the previous
window · D-05 artificial trace–carbon alignment · D-06 10,000 samples for workload only · D-07 `E(t)` omitted ·
D-08 observed (not predicted) intensity for carbon accounting · D-09 baseline internals specified by us · D-10 no PUE
· D-11 no "overall efficiency" · D-12 figures regenerated from our data. Full table with reasons:
[`assumptions_and_deviations.md`](assumptions_and_deviations.md).

### Paper specification and claims vs. this reproduction

| Paper specification or claim | Reproduced implementation | Evidence | Status |
|---|---|---|---|
| CloudSim 5.0 | Tag `5.0` (6790fec) built from source, extended by subclasses | `scripts/build_simulator.ps1`, `simulator/pom.xml` | Matched (D-01, D-03) |
| 100 heterogeneous hosts, 8–16 cores, 32–64 GB | 35 × 8c/32 GB, 35 × 12c/48 GB, 30 × 16c/64 GB over 5 zones | `configs/hosts.yaml`, `Simulation.buildHosts` | Matched |
| DVFS support | 6 P-states, V²f power scaling, capacity scaling | `DvfsPowerHost`, `SimulatorTest.dvfs*` | Partially matched (extension; V/f table assumed) |
| Google Cluster Trace workload | clusterdata-2011-2, checksums verified, 75,000-task pool | `ml/prepare_data.py`, `docs/dataset_report.md` | Matched |
| Poisson synthetic workload | Poisson arrivals, synthetic durations/utilisation | `prepare_data.py` (synthetic step) | Matched (generator details assumed) |
| Electricity Maps carbon data | 5 zones, hourly, 696 h | `data/processed/carbon_hourly.csv` | Matched (provenance partly unrecorded) |
| 100–1000 tasks | N ∈ {100, 250, 500, 750, 1000} | `configs/replication.yaml` | Matched (grid assumed) |
| 10,000 samples, 80/20 split | 10,000 workload samples 8,000/2,000 chronological; 3,480 carbon hours | `ml_workload_samples.csv`, tests | Partially matched (D-06) |
| 5-fold cross-validation | Expanding-window 5-fold CV in the training split | `results/processed/cv_*.csv` | Matched |
| LSTM workload predictor | 1×32 LSTM on per-VM utilisation | `ml/train_lstm.py`, `models/lstm.pt` | Matched (architecture assumed) |
| GBR carbon predictor `f(C, E, G)` | GBR on C lags, renewable share G, hour, zone | `ml/train_gbr.py` | Partially matched (`E` omitted, D-07) |
| RMSE, MAE, accuracy | Reported; accuracy formula ours | `results/tables/predictor_metrics.csv` | Partially matched (A-16) |
| Energy model (Eq. 3) | Exact event-wise integration, sleep and DVFS | `CeemDatacenter`, self-test | Matched (extended) |
| Carbon model (Eq. 4) | Observed hourly intensity per host zone | `CeemDatacenter`, `CarbonSeries` tests | Deviated (D-08, deliberate) |
| Multi-objective F (Eq. 5) with constraints | Normalised ΔF per decision; U_max constraint; SLA ≤ δ on DVFS | `CeemMlPolicy` | Partially matched (normalisation/constraint handling ours) |
| Carbon-aware allocation (Eq. 7) | Carbon term in ΔF, capacity-feasible hosts only | `CeemMlPolicy`, `carbonAwarePlacementFallsBack…` test | Matched (as constrained objective) |
| Adaptive weights (Eq. 8), feedback | Weights from load, carbon level, SLA risk every tick | `CeemMlPolicy.updateWeights`, `intervals.csv` | Partially matched (rule ours, A-34) |
| SLA metric (Eq. 9) | Deadline = arrival + 1.25 × duration | `TaskSpec`, `capacityIsRespected…` test | Matched (deadline assumed) |
| EAH, SVC, RLS baselines | A-60 … A-62, same inputs and constraints | policy classes, unit tests | Partially matched (internals assumed) |
| PUE | Not computed (IT-only model) | — | Deviated (D-10) |
| −27.9 % energy | +4.6 % vs EAH, +30.6 % vs SVC, +11.8 % vs RLS | `claims_comparison.csv` | Partially matched (vs SVC only) |
| −30.6 % carbon | +85.9 % / +90.0 % / +83.0 % (11.0 % in a single zone; 28.4 % with 15 W sleep power) | `claims_comparison.csv`, `sensitivity.csv` | Deviated (much larger under 0 W sleep; spatial shifting) |
| +21.4 % utilisation | −10.4 % vs EAH, +18.7 % vs SVC, −10.6 % vs RLS | `claims_comparison.csv` | Not reproduced vs EAH/RLS; close vs SVC |
| −17.2 % SLA violations | about twice as many violations as EAH/RLS (Google); none on synthetic | `claims_comparison.csv`, fig03 | Not reproduced (opposite direction) |
| 95.6 % prediction accuracy | 70.6 % (workload), 96.7 % (carbon) under our definition | `predictor_metrics.csv` | Unresolved (no definition in paper) |
| −18.3 % RMSE vs. standalone regression | −0.5 % (LSTM), −2.7 % (GBR) | `predictor_metrics.csv` | Not reproduced |
| p < 0.01 | Energy and carbon improvements p < 0.01 vs every baseline; SLA and utilisation significantly worse vs EAH/RLS | `statistics.csv` | Partially matched |
| Figures 6–12 | Regenerated from our data with correct labels | `results/figures/` | Deviated (originals show unrelated content, D-12) |

## 18. How to reproduce all results

```powershell
python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\scripts\download_google_trace.ps1          # skip if data\raw\google_* already exist (42 GB)
# place the five carbon CSVs in data\raw\carbon\<ZONE>.csv (format in docs\dataset_report.md)
.\experiments\run_all.ps1                     # build, verify, data, training, 595 runs, statistics, figures, tests
```

or step by step: `scripts\build_simulator.ps1`, `scripts\verify_environment.ps1`, `scripts\prepare_data.ps1`,
`scripts\train_models.ps1`, `scripts\run_simulations.ps1`, `scripts\evaluate_results.ps1`,
`.venv\Scripts\python.exe -m pytest tests`. All seeds are fixed; the simulator is deterministic for a given
`run.properties` (a test reruns two heavy runs in fresh JVMs against the stored results), so rerunning reproduces
`runs.csv` exactly.

## 19. Potential follow-up experiments

1. A forecast-aware DVFS controller with quantile (not Gaussian) error models, or an LSTM trained with a
   high-utilisation-weighted or quantile loss, to test whether the SLA cost of DVFS can be removed.
2. Inter-zone network cost and latency limits on placement and migration, which would temper spatial carbon shifting.
3. Measured S3 sleep power and wake-up latency of real servers, replacing the 0 / 5 / 15 W bracket of the
   `sleep_power` study.
4. Temporal shifting (deferring flexible batch tasks to low-carbon hours), which the paper's notation allows but does
   not describe.
5. Longer co-temporal workload and carbon data (e.g. Google 2019 trace with matching-year intensity) and per-region
   data-centre models.
6. A richer RL baseline (function approximation, delayed rewards) and an ablation of each CEEM-ML component
   (forecasts, carbon term, DVFS, feedback) on the full matrix.
