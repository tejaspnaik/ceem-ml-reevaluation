# CEEM-ML: Paper Specification, Equation Inventory and Gap Audit (Phase 0)

**Source paper.** Santhiya S., P. Kulanthaisamy, Mahesh S., V. S. Prakash, Sutha Merlin J., R. Naveenkumar,
"A Machine Learning–Based Approach for Carbon Efficiency and Energy Minimization in Green Cloud Computing,"
*2026 4th International Conference on Integrated Circuits and Communication Systems (ICICACS)*, IEEE,
979-8-3315-8019-3/26. Local copy: `AMachineLearningBasedApproachforCarbon.pdf` (6 pages, 12 figures, 9 equations, 19 references).

This document was written **before any implementation code**. It records what the paper states (with
page/section references), what it does not state, and what is internally inconsistent. Every gap is resolved by an
assumption (A-xx) or deviation (D-xx) in [`assumptions_and_deviations.md`](assumptions_and_deviations.md).

---

## 1. Technical summary of the method (as described by the paper)

CEEM-ML is a closed control loop over a virtualised data centre (paper §III, Figs. 1–5):

1. **Workload forecasting (LSTM, Eq. 1).** A Long Short-Term Memory network maps the recent history of the workload
   signal `W(t), W(t-1), …, W(t-n)` to a one-step-ahead forecast `Ŵ(t+1)`.
2. **Carbon-intensity forecasting (GBR, Eq. 2).** A Gradient Boosting Regressor maps `C(t), E(t), G(t)` to `Ĉ(t+1)`.
   `C` is grid carbon intensity; `E` and `G` are not defined in the paper.
3. **Power/energy model (Eq. 3).** Linear server power `P_idle + U·(P_max − P_idle)` multiplied by execution time,
   summed over servers.
4. **Carbon accounting (Eq. 4).** Emissions = energy × (predicted) carbon intensity.
5. **Multi-objective optimisation (Eq. 5).** Minimise `F = α(t)E_total + β(t)CO2 + γ(t)SLA_viol + λE_migration`
   subject to `U_min ≤ U_i ≤ U_max` and `SLA_viol ≤ δ`.
6. **Adaptive VM consolidation + DVFS (§III-E, Eq. 6).** Hosts that are under-utilised according to *expected*
   (predicted) workload are evacuated by VM migration and put to sleep; DVFS lowers frequency/voltage
   (`P ∝ V²f`).
7. **Carbon-aware allocation (§III-G, Eq. 7).** Workloads go to the node with the minimum predicted carbon intensity;
   in CloudSim each host is mapped to a carbon emission factor (§IV, p. 5).
8. **Monitoring and feedback (§III-H, Eq. 8).** Energy, carbon and SLA metrics are monitored; SLA violations trigger a
   re-weighting of `α(t), β(t), γ(t)` according to workload intensity, carbon level and SLA risk.

Interaction (Fig. 3 text, p. 3): *monitor workload/resources → ML prediction → optimisation decision → allocate VMs to
hosts and set DVFS levels that meet SLAs → repeat (dynamic loop)*. The predictions are the only "proactive" element;
everything else is a placement/consolidation heuristic driven by the objective `F`.

---

## 2. Explicitly reported settings (the replication target)

| # | Parameter | Value stated in the paper | Where |
|---|---|---|---|
| R1 | Simulator | CloudSim 5.0 | §IV p.4 |
| R2 | Physical hosts | 100 heterogeneous hosts | §IV p.4 |
| R3 | Host CPU | 8–16 cores | §IV p.4 |
| R4 | Host memory | 32–64 GB RAM | §IV p.4 |
| R5 | Power management | DVFS support on hosts | §IV p.4 |
| R6 | Workload (real) | Google Cluster Trace ("CPU utilization and task execution patterns") | §IV Dataset Description |
| R7 | Workload (synthetic) | Poisson-distributed generation for different load conditions | §IV Dataset Description |
| R8 | Carbon data | Public data, e.g. Electricity Maps; "real-time carbon intensity variations" | §IV Dataset Description, Fig. 1 |
| R9 | Load range | 100–1000 tasks, heterogeneous resource demands | §IV p.4 |
| R10 | ML dataset | 10,000 workload samples + corresponding carbon-intensity values | §IV p.5 |
| R11 | Split | 80 % train / 20 % test | §IV p.5 |
| R12 | Validation | 5-fold cross-validation | §IV p.5 |
| R13 | Predictors | LSTM (workload), GBR (carbon intensity), called a "hybrid" model | Abstract, Eqs. 1–2 |
| R14 | Prediction metrics | RMSE, MAE, Prediction Accuracy (%) | §IV p.5 |
| R15 | Baselines | EAH (threshold-based VM consolidation + static power management); SVC (allocation without dynamic adaptation); RLS (Q-learning, ε-greedy) | §IV pp.4–5 |
| R16 | Fairness | "All baseline methods are implemented in CloudSim using consistent system configurations" | §IV p.5 |
| R17 | Carbon mapping | Each host node mapped to a carbon emission factor; predicted intensity prioritises low-emission nodes | §IV p.5 |
| R18 | SLA metric | `SLA_viol = N_delay / N_total`; a task violates if execution exceeds a deadline from the workload configuration | Eq. 9 |
| R19 | Operational metrics | energy, carbon emissions, SLA violation rate, server utilisation, "overall efficiency", PUE | §IV |
| R20 | Statistical test | t-test, boxplot; "p < 0.01" | §IV p.5, Fig. 12 text |
| R21 | Reported results | −27.9 % energy, −30.6 % carbon, +21.4 % utilisation, −17.2 % SLA violations, 95.6 % prediction accuracy, −18.3 % RMSE vs. "standalone regression methods"; conclusion: −27 %…−30 % energy, ">30 %" carbon | Abstract, §IV, §V |

---

## 3. Equation inventory

| Eq. | Paper form | Defined symbols | Missing / ambiguous | Implementation (see §7) |
|---|---|---|---|---|
| 1 | `Ŵ(t+1) = f_LSTM(W(t), …, W(t−n))` | W = workload | What W measures (CPU? tasks? per VM/host/cluster?), n, time step, architecture | Per-VM CPU-utilisation series at the 300 s trace resolution, n = 12 (A-10…A-14) |
| 2 | `Ĉ(t+1) = f_GBR(C(t), E(t), G(t))` | C = carbon intensity | **E(t) and G(t) undefined**; horizon of "t+1"; lags | G = renewable share (%) from the carbon data; E(t) unavailable (D-07); 1-hour horizon; C lags (A-15) |
| 3 | `E_total = Σ_{i=1..N} (P_idle + U_i(P_max − P_idle))·T` | U_i, P_idle, P_max, T | Constant U over T; no idle/sleep state; no DVFS term; N = hosts or tasks? | Event-wise integral of host power with sleep state and DVFS scaling (A-20…A-24) |
| 4 | `CO2 = E_total × Ĉ(t)` | – | Uses *predicted* intensity for accounting; single time point; units | Accounting uses **observed** hourly intensity integrated over time per host zone; predictions only drive decisions (D-08) |
| 5 | `F = α(t)E_total + β(t)CO2 + γ(t)SLA_viol + λE_migration`, s.t. `U_min ≤ U_i ≤ U_max`, `SLA_viol ≤ δ` | α, β, γ "weighting coefficients" | λ, U_min, U_max, δ values; term normalisation (units differ: kWh, kg, ratio) | Normalised incremental objective evaluated per placement (A-30…A-35) |
| 6 | `P(f) ∝ V²f` | V, f | Voltage/frequency levels; "decreases by a factor of 2× in response to every frequency reduction" is not a defined rule | Published P-state V/f pairs; dynamic power scales by (V/V₀)²(f/f₀) (A-24, A-25) |
| 7 | `Alloc(i) = 1 if C_i = min(C), else 0` | C_i | Ignores capacity; would put all work on one node | Carbon term inside F with capacity and SLA constraints (A-33) |
| 8 | `α(t), β(t), γ(t)` | – | **No update rule** | Documented multiplicative rule driven by load, carbon level, SLA risk (A-34) |
| 9 | `SLA_viol = N_delay / N_total` | N_delay, N_total | Deadline value ("maximum allowable response time") not given | deadline = arrival + ρ·nominal duration, ρ = 1.25 (A-40) |

### Metric inventory

| Metric | Paper definition | Status | Our definition |
|---|---|---|---|
| Total energy | Eq. 3 (kWh in Fig. 6 axis) | Partially defined | ∫ Σ_h P_h(t) dt over the run, kWh |
| Carbon emissions | Eq. 4 | Units missing | Σ_h ∫ P_h(t)·CI_zone(h)(t) dt, kgCO2 (CI in gCO2/kWh) |
| SLA violation rate | Eq. 9 | Deadline missing | fraction and % of tasks with finish > deadline |
| Server utilisation | "average server utilization" | Undefined | time-weighted mean CPU utilisation of powered-on hosts, relative to nominal (max-frequency) capacity |
| "Overall efficiency" | not defined | Undefined | not reported as a single number (D-11) |
| PUE | Fig. 10 title only | Undefined, no facility model | **Not computable** (IT-only model); alternative: Wh and gCO2 per completed task (D-10) |
| RMSE, MAE | standard | Defined by name | standard formulas on the held-out 20 % |
| Prediction accuracy (%) | not defined | **Undefined** | reported as 100·(1 − WAPE) and labelled as *our* definition (A-16) |
| RMSE reduction 18.3 % | "over standalone regression methods" | Comparator unnamed | vs. linear regression on identical inputs (and vs. persistence) (A-17) |
| Improvement % | not defined | Baseline unnamed | (baseline − CEEM)/baseline ×100 against each baseline; EAH = primary "traditional heuristic" (A-50) |

---

## 4. Missing or ambiguous implementation details

| Area | What the paper omits | Resolution |
|---|---|---|
| LSTM | layers, hidden units, sequence length, optimiser, learning rate, batch size, epochs, stopping, normalisation, target variable | A-10…A-14 (`configs/predictors.yaml`) |
| GBR | features (E, G undefined), lags, n_estimators, learning rate, depth, loss | A-15, D-07 |
| Data | Google trace version, trace subset, field mapping, time step | clusterdata-2011-2 (`task_events`, `task_usage`) as supplied in `data/raw` (A-01…A-05) |
| Carbon data | zones, period, resolution, lifecycle vs. direct factors, time alignment with the 2011 trace | 5 user-supplied Electricity Maps zone files, hourly, 2026-09-05…2026-10-04 (A-06…A-08, D-05) |
| Hosts | power values, DVFS levels, sleep power, core speed, network/storage | SPECpower_ssj2008 measurements of 2012 Xeon E5 servers (A-20…A-26) |
| VMs / tasks | VM sizes, task length, deadlines, mapping task→VM | one VM per task, catalog sized from requests (A-27…A-29, A-40) |
| Scheduling | interval, migration overhead, thresholds U_min/U_max, δ, weights, update rule | A-30…A-36 |
| Baselines | algorithms, thresholds, RL state/action/reward/hyper-parameters | A-60…A-63 |
| Experiments | grid of task counts, repetitions, seeds, simulated horizon, which baseline the % refer to | A-41…A-45, A-50 |
| Statistics | test type, pairing, n, multiple comparisons, effect size | A-51 |

---

## 5. Inconsistencies found in the paper

### 5.1 Naming
* The framework appears under four names: **CEEM-ML** (abstract, §III, §IV), **CEEM-LC** ("Proactive and Cost-Efficient
  Green Cloud Computing using CEEM-ML (CEEM-LC)", §II p.2), **CEEM-MC** (§V), and two different expansions of CEEM-ML
  ("Carbon-Efficiency and Energy Minimization using Machine Learning", abstract; "Carbon-Efficient Energy Management with
  Machine Learning", §IV p.4). **Normalisation: this project uses `CEEM-ML` everywhere** (code: `CEEM_ML`).
* Fig. 1 is labelled "Overall Architecture of the Proposed CEEM-ML Framework" but its central box is "**MAIZX Core**",
  the name of a different, previously published carbon-aware ranking framework.

### 5.2 Figures whose content does not match their captions (inspected individually)
| Fig. | Caption | What the figure actually shows | Consequence |
|---|---|---|---|
| 1 | CEEM-ML architecture | "Agents in Cloud Zones → MAIZX Core → Hypervisor / Electricity Maps API → Zone X"; no LSTM, GBR, DVFS or feedback | Not used as a design source beyond "Electricity Maps zones" |
| 3 | CEEM-ML scheduling flowchart | HDFS-style flow: "DataNode State Configuration", "Block Storage Structure Reconfiguration", "Switch DataNode in Sleep-Zone to Sleep Mode" | Only the generic "low workload → sleep" idea is transferable |
| 6 | Energy comparison among scheduling approaches | Two series "Scenario" vs "Conventional" over "Balanced Approach / Energy-Efficient Focus / Performance-Driven Strategy / Carbon-Neutral Objective"; **no EAH, SVC, RLS or CEEM-ML labels**; implied reductions ≈ 15–38 %, none equal to 27.9 % | Cannot be recreated as a comparison of the stated algorithms |
| 7 | Carbon reduction achieved by CEEM-ML | Bars "Digital technology 3.7 %, Aviation, Shipping, Rice cultivation, Tobacco & Food Processing" — sector shares of global emissions, **not scheduling results** | Not evidence for the 30.6 % claim |
| 8 | SLA violation comparison | Round Robin 8.9, Min-Min 7.4, Max-Min 6.8, PSO 5.3, ACO 4.6, CEEM-ML 2.1 % — **baselines differ from EAH/SVC/RLS**; CEEM-ML vs. best baseline is a 54 % relative (2.5 pp) reduction, **not 17.2 %** | Numerical claim and figure disagree |
| 9 | Average server utilisation across models | Series FP/CP/MP/AP at 3000–18000 tasks — **labels match none of the algorithms, task counts exceed the stated 100–1000 range** | Not usable |
| 10 | PUE improvement analysis | Stacked bars "Categories of cloud computing studies" vs "Number of published papers" 2009–2016 — a **bibliometric chart, not PUE** | PUE results are unsupported |
| 11 | Workload *and* carbon-intensity prediction accuracy | A single unlabelled "Prediction vs Actual" series (values 660–820, x = 0–175); the prediction is smooth and systematically 50–80 units below the actual for most of the window | Which target is plotted is unknown; the visible bias is hard to reconcile with 95.6 % accuracy |
| 12 | Statistical validation of performance improvements | "Heart weight / Tibia length (mg/mm)" for groups Y, Y-IP, Y-HP, O-HP, O-IP, O (n = 4–12) with "P<0.05" / "P=ns" — a **biomedical figure**; the text claims "boxplot and t-test" and p < 0.01 | The significance claim has no supporting evidence in the paper |

Figs. 2, 4 and 5 are generic diagrams (VM consolidation; geo-distributed global scheduler with local queues; feedback
loop) and are consistent with the text.

### 5.3 Other textual/numeric inconsistencies
* §IV says experiments use "real-world carbon intensity datasets and **synthetic workload traces**", while the dataset
  description says Google Cluster Trace **plus** synthetic Poisson workloads.
* "Results showed the following: 372The proposed model …" — stray text; no result list follows.
* Energy reduction is 27.9 % (abstract) but "27 %–30 %" (conclusion); carbon is 30.6 % (abstract) but "over 30 %"
  (conclusion).
* The comparison baseline for every percentage is unnamed ("traditional heuristic-based scheduling methods").
* Eq. 4 computes accounted emissions with *predicted* carbon intensity Ĉ(t), which conflates decision and accounting.
* §III-E: "Dynamic power decreases by a factor of 2 x in response to every frequency reduction" contradicts Eq. 6
  (with V ∝ f, halving f reduces dynamic power ≈ 8×; with constant V, 2×; "every reduction" has no step size).
* §III-E: "High-efficiency nodes migrate VMs" — direction of migration is ambiguous.
* The 19 references concern smart/net-zero **buildings**, HVAC and smart grids; none is a cloud-scheduling, CloudSim,
  LSTM-workload or carbon-aware-scheduling reference, although they are cited for those claims.
* "Superior … in all evaluation metrics" is asserted, but no table of numerical results is given for any baseline.

---

## 6. What can and cannot be reproduced

* **Can be reproduced (methodology):** LSTM workload forecasting, GBR carbon forecasting, 80/20 split, 5-fold CV,
  RMSE/MAE, CloudSim-5.0 simulation with 100 heterogeneous hosts, linear power model, carbon accounting, DVFS,
  consolidation, the objective F with adaptive weights, the three baselines, 100–1000 tasks, Google + Poisson workloads,
  paired statistical tests.
* **Cannot be reproduced exactly:** any reported number (no seeds, data subsets, parameters, or raw results are given);
  PUE (no facility model); "overall efficiency" (undefined); the accuracy definition behind 95.6 %; the comparator
  behind 18.3 %; the figures, which mostly show unrelated content (§5.2).
* The paper's percentages are therefore treated only as **reference claims** to compare against, never as targets.

---

## 7. Replication plan: paper element → implementation component → evidence

| Paper element | Component (file) | Evidence produced |
|---|---|---|
| Google trace workload (R6) | `ml/prepare_data.py` (task_events + task_usage extraction) | `data/processed/google_tasks.csv`, `data/processed/usage.csv`, `docs/dataset_report.md` |
| Poisson workload (R7) | `ml/prepare_data.py --synthetic` | `data/processed/synthetic_*.csv` |
| Carbon data (R8) | `ml/prepare_data.py` (carbon alignment) | `data/processed/carbon_hourly.csv` |
| 10,000-sample ML set, 80/20, 5-fold CV (R10–R12) | `ml/prepare_data.py`, `ml/train_lstm.py`, `ml/train_gbr.py` | `data/processed/ml_workload_samples.csv`, `models/*`, `results/processed/cv_*.csv` |
| LSTM / Eq. 1 | `ml/train_lstm.py` | `models/lstm.pt`, training history |
| GBR / Eq. 2 | `ml/train_gbr.py` | `models/gbr.joblib` |
| RMSE, MAE, accuracy, 18.3 % comparator (R14) | `ml/evaluate_predictors.py` | `results/tables/predictor_metrics.csv` |
| Forecast handoff | `ml/predict.py` | `data/predictions/usage_forecasts.csv`, `data/predictions/carbon_forecasts.csv` |
| CloudSim 5.0, 100 hosts, 8–16 cores, 32–64 GB (R1–R4) | `simulator/` on CloudSim tag `5.0` | build log, `configs/hosts.yaml` |
| Eq. 3, 4 energy/carbon | `DvfsPowerHost`, `CeemDatacenter` accounting | per-run `energy_kwh`, `carbon_kg`; unit tests |
| Eq. 6 DVFS (R5) | `DvfsPowerHost`, `CeemMlPolicy` | DVFS level traces; unit tests |
| Eq. 5, 7, 8 objective, carbon allocation, feedback | `CeemMlPolicy` | decision logs, weight traces |
| Eq. 9 SLA | `TaskSpec` (deadline), `CeemDatacenter` (completion times) | per-task records, `sla_violation_rate` |
| EAH, SVC, RLS (R15) | `EahPolicy`, `SvcPolicy`, `RlsPolicy` | runs with identical inputs |
| 100–1000 tasks (R9), repetitions | `experiments/run_experiments.py` | `results/raw/runs.csv` (one row per run) |
| Figs. 6–12 equivalents | `experiments/make_figures.py` | `results/figures/*.png` + `results/figures/data/*.csv` |
| Claims R21, p < 0.01 (R20) | `experiments/evaluate_results.py` | `results/tables/claims_comparison.csv`, `results/tables/statistics.csv` |
| Report | `docs/reproduction_report.md`, `docs/professor_brief.md` | — |

### Platform facts verified before design (2026-10-22)
* "CloudSim 5.0" is the GitHub **pre-release tag `5.0`** of `Cloudslab/cloudsim` (commit
  `6790fecd4b390af92891b1917c3b7f158ee917c2`, 2019-06-05, release dated 7 June). Its POMs still declare version
  string `4.0` and Java source/target 1.8. It builds with OpenJDK 17.0.20.1 + Maven 3.9.16 using
  `-DskipTests -Dmaven.javadoc.skip=true`.
* CloudSim 5.0 has **no frequency/voltage DVFS model**: its `dvfs` example is `PowerVmAllocationPolicySimple` without
  migrations (power follows utilisation). Real DVFS levels must be added as an extension (D-02).
* CloudSim's `PowerHost.getEnergyLinearInterpolation` returns 0 for a host at 0 % utilisation (idle hosts are treated as
  switched off), and `HostDynamicWorkload.getCompletedVms` removes any VM whose requested MIPS is 0. Both behaviours are
  accounted for in the design (D-03, A-29).
