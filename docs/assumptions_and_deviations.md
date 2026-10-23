# Assumptions and Deviations Register

Every value the paper does not specify is listed here as an **assumption (A-xx)**; every place where this
reproduction knowingly departs from the paper's text is a **deviation (D-xx)**. Values live in `configs/*.yaml`
(column *Config*), so they can be changed without editing code. This file is updated whenever an implementation
choice changes; the reproduction report cites these IDs.

## A. Assumptions

### Data (Phase 3)
| ID | Item | Value | Rationale / source | Config |
|---|---|---|---|---|
| A-01 | Google trace version | `clusterdata-2011-2`: `task_events` (500 parts) and `task_usage` (500 parts) as supplied in `data/raw/` | Only release present; schema from Google's 2011 trace format document (13 / 20 columns) | `workload.yaml: google` |
| A-02 | Time alignment | trace second 0 ↔ carbon-data hour 0 (2026-09-05 03:00 UTC); both span 29 days (2,506,200 s vs. 696 h) | The two datasets come from different years; any alignment is a simulation construct (see D-05) | `workload.yaml: google.time_origin` |
| A-03 | Task eligibility | exactly one SCHEDULE, one FINISH, no EVICT/FAIL/KILL/LOST, finish inside the trace, duration 300 s–21,600 s; arrival = SCHEDULE time | Clean, completed tasks with ≥ 1 usage window; 6 h cap keeps each run inside the carbon data | `workload.yaml: google.filters` |
| A-04 | Resource normalisation | normalised CPU 1.0 = 16 cores, memory 1.0 = 64 GB (largest simulated host, R3/R4) | The trace normalises by the largest Google machine | `workload.yaml: google.scale` |
| A-05 | Usage trace | per task, duration-weighted mean `cpu_rate` per 300 s trace window; missing windows forward-filled; VM utilisation `u = min(1, rate·16/vCPU)` | 300 s is the native `task_usage` window | `workload.yaml` |
| A-06 | Carbon data | 5 user-supplied hourly Electricity Maps zone files (DE, FR, IN-SO, PL, SE), gCO2eq/kWh + renewable %, 696 h each, no gaps; treated as historical measurements | Retrieval method/emission-factor type (lifecycle vs. direct) not recorded with the files | `workload.yaml: carbon` |
| A-07 | Regions | each zone = one simulated region of 20 hosts; host IDs shuffled per seed (types balanced per zone) | Real geographic differences only; shuffling removes host-order bias for carbon-agnostic policies | `hosts.yaml` |
| A-08 | Real-time intensity | the current hour's intensity is observable at decision time; accounting uses observed hourly values | Electricity Maps publishes current-hour estimates | – |

### Prediction (Phase 4)
| ID | Item | Value | Rationale | Config |
|---|---|---|---|---|
| A-10 | LSTM target | per-VM CPU utilisation of the next 300 s window from the previous 12 windows (1 h), left-padded with the first observed value | Paper's `W(t)` undefined; per-VM forecasts let the scheduler anticipate host load ("expected workload thresholds", §III-E) | `predictors.yaml: lstm` |
| A-11 | LSTM model | 1 layer, 32 hidden units, linear head; MSE; Adam lr 1e-3; batch 64; ≤ 60 epochs; early stop (patience 8) on the last 10 % (chronological) of the training split; inputs standardised with training mean/std; seed 42; CPU | Small model for 8,000 training samples | `predictors.yaml: lstm` |
| A-12 | 10,000-sample set | 8,000 (task, step) windows from training-period tasks + 2,000 from test-period tasks; split at 80 % of the time axis (hour 556.8) | R10/R11 with a chronological split | `predictors.yaml: dataset` |
| A-13 | 5-fold CV | expanding-window `TimeSeriesSplit(5)` inside the training split; test split untouched until final evaluation | R12 without temporal leakage | `predictors.yaml` |
| A-14 | Prior utilisation | mean training utilisation (0.248; std 0.253), used for a VM with no history (all policies) | No information exists before a task runs | `data/predictions/prior.json` |
| A-15 | GBR model | target `C(h+1)`; features `C(h), C(h−1), C(h−2), C(h−23), G(h), G(h−1)`, sin/cos hour of `h+1`, zone one-hot; `GradientBoostingRegressor(n_estimators=300, learning_rate=0.05, max_depth=3, subsample=0.8, loss='squared_error', random_state=42)`; pooled over zones | `G` = renewable share (closest available reading of Eq. 2) | `predictors.yaml: gbr` |
| A-16 | "Prediction accuracy" | `100·(1 − Σ|y−ŷ| / Σ|y|)` (WAPE-based), labelled as *our* definition | Paper gives none; MAPE is unstable for utilisation near 0 | – |
| A-17 | "Standalone regression" | ordinary least-squares linear regression on identical inputs; persistence also reported | Comparator for the 18.3 % claim is unnamed | – |

### Infrastructure and power (Phase 5)
| ID | Item | Value | Source | Config |
|---|---|---|---|---|
| A-20 | Host types | **S**: 8 cores, 32 GB, 1×Xeon E5-2470 2.3 GHz, P_idle 58.2 W, P_max 171 W; **M**: 12 cores, 48 GB, 2×E5-2630 2.3 GHz, 56.2 W / 205 W; **L**: 16 cores, 64 GB, 2×E5-2660 2.2 GHz, 52.3 W / 240 W | SPECpower_ssj2008 results (active idle / 100 % load): [00515](https://www.spec.org/power_ssj2008/results/res2012q3/power_ssj2008-20120724-00515.html), [00497](https://www.spec.org/power_ssj2008/results/res2012q2/power_ssj2008-20120612-00497.html), [00448](https://www.spec.org/power_ssj2008/results/res2012q2/power_ssj2008-20120321-00448.html). Tested with 16/32/48 GB; RAM differences not modelled | `hosts.yaml` |
| A-21 | Host mix | per zone 7 S + 7 M + 6 L; 100 hosts, 1,180 cores, 4,720 GB | Balanced heterogeneity across 8–16 cores / 32–64 GB | `hosts.yaml` |
| A-22 | CPU speed | core MIPS = clock MHz (2300 / 2300 / 2200); VM vCPU = 2200 MIPS | CloudSim convention (MIPS ≈ MHz) | `hosts.yaml`, `workload.yaml` |
| A-23 | Power at f_max | `P = P_idle + (P_max − P_idle)·U` (Eq. 3), `U` relative to nominal capacity | Paper Eq. 3 | – |
| A-24 | Power under DVFS | `P = P_idle + (P_max − P_idle)·(V_l/V_0)²·(f_l/f_0)·U_l`, `U_l` = utilisation of the scaled capacity; idle power not scaled | Eq. 6 (`P_dyn ∝ V²f`) | – |
| A-25 | DVFS levels | ratios from the Intel Pentium M 1.6 GHz SpeedStep table: (f, V) = (1.6 GHz, 1.484 V), (1.4, 1.420), (1.2, 1.276), (1.0, 1.164), (0.8, 1.036), (0.6, 0.956), applied as f/f₀ and V/V₀ to each host | Only published V/f pairs found ([SpeedStep](https://en.wikipedia.org/wiki/SpeedStep), [hardwaresecrets](https://hardwaresecrets.com/inside-pentium-m-architecture/7/)); Xeon E5 per-P-state voltages are not published | `hosts.yaml: dvfs` |
| A-26 | Sleep | a host with no VMs sleeps at P_sleep = 0 W; wake-up instantaneous and free; energy is accounted until the scenario's latest deadline so all algorithms share one interval. Sensitivity study `sleep_power` brackets 0 / 5 / 15 W (no verified server S3 measurement was found; one unverifiable lab report claims < 1 W) | CloudSim convention (idle host = switched off) | `hosts.yaml: sleep_power_w` |
| A-27 | Network / migration | host BW 1 Gbit/s, VM BW reservation 10 Mbit/s (so bandwidth never limits packing; 100 Mbit/s would cap a host at 10 VMs), storage 1 TB, image 2.5 GB; migration time `RAM/(BW/2)` (2 GB → 33 s); 10 % CPU overhead on target and 10 % slowdown on source during migration | CloudSim `PowerDatacenter` / `VmSchedulerTimeShared` | `hosts.yaml` |
| A-28 | VM catalog | (1 vCPU, 2 GB), (2, 4 GB), (4, 8 GB), (8, 16 GB); a task gets the smallest type covering both requests | Request quantiles: median 0.4 cores / 1.6 GB, p99 2.1 cores / 8 GB | `workload.yaml: vm_types` |
| A-29 | Task → CloudSim | one VM + one cloudlet per task; cloudlet length = planned work `Σ_k u_k·MIPS_vm·overlap_k`; utilisation floor 0.005 | Un-throttled tasks finish exactly at their trace duration; CloudSim deletes a VM whose requested MIPS is 0 | `workload.yaml` |
| A-30 | Allocation ratios | vCPU:core ≤ 4.0, RAM ≤ 1.0, for every policy | OpenStack Nova defaults `initial_cpu_allocation_ratio = 4.0`, `initial_ram_allocation_ratio = 1.0` ([sample config](https://docs.openstack.org/nova/2025.1/configuration/sample-config.html)) | `scheduling.yaml` |

### Scheduling (Phases 6–7)
| ID | Item | Value | Rationale | Config |
|---|---|---|---|---|
| A-31 | Interval | 300 s ticks aligned to the trace grid; arrivals placed immediately; unplaceable tasks wait and are retried at every tick | Trace resolution; CloudSim power examples use 300 s | `scheduling.yaml` |
| A-32 | Thresholds | U_min = 0.2, U_max = 0.8 (predicted for CEEM-ML; last-window measured for EAH/RLS) | Beloglazov & Buyya static threshold 0.8; double-threshold lower bound 0.2 | `scheduling.yaml` |
| A-33 | Objective normalisation | per placement: `ΔE_n = ΔP/P_ref` (P_ref = 240 W); `ΔCO2_n = ΔP·Ĉ_z/(P_ref·C_ref)` (C_ref = max predicted zone intensity); `risk_n = clip((Û'−U_min)/(U_max−U_min),0,1)²`; `E_mig,n = E_mig/(P_ref·300 s)`; hard constraints RAM, vCPU ratio, `Û' ≤ U_max` | Terms are made dimensionless so no unit dominates | `scheduling.yaml: ceem_ml` |
| A-34 | Weight feedback | `α'=α0(1+L̂)`, `β'=β0·c(t)`, `γ'=γ0(1+s(t)/δ)`, renormalised to sum 1; `L̂` predicted cluster load, `c(t)` mean predicted CI ÷ mean observed CI of the last 24 h, `s(t)` online SLA risk; α0, β0, γ0 = 0.4, 0.4, 0.2; λ = 0.1; δ = 0.05 | Eq. 8 names the drivers but gives no rule | `scheduling.yaml: ceem_ml` |
| A-35 | Migration energy | `E_mig = t_mig·0.1·d_v/C_target·(P_max−P_idle)_target` | Same overhead CloudSim simulates | – |
| A-36 | DVFS choice | **objective rule (final):** a P-state l is admissible only if the expected fraction of the host's VMs throttled at l is ≤ δ (Eq. 5's `SLA_viol ≤ δ`; or ≤ the full-frequency risk if that is higher); among admissible levels CEEM-ML takes the one minimising `α·ΔE + β·ΔCO2 + γ·ΔRisk` vs. full frequency. Throttle risk = P(host demand > f_l·capacity) + mean_v P(VM per-vCPU demand > f_l·core), Gaussian forecast error with σ = LSTM validation RMSE (0.142) for observed VMs and σ = population std of utilisation (0.253, `prior.json`) for VMs not yet observed. **threshold rule (sensitivity):** lowest level with expected host and per-vCPU utilisation ≤ U_max at f_l. Placement scores use the threshold-rule level as a fast estimate of post-placement power | Paper ties DVFS to SLA compliance and to the weight feedback (§III-E, Fig. 3, Fig. 5); see development note below | `scheduling.yaml: ceem_ml.dvfs_rule` |

### Experiments and evaluation (Phases 8–9)
| ID | Item | Value | Rationale | Config |
|---|---|---|---|---|
| A-40 | Deadline | `arrival + ρ·nominal duration`, ρ = 1.25 | "maximum allowable response time" unspecified | `scheduling.yaml: sla` |
| A-41 | Scenario | N tasks whose start times fall in a 1 h arrival window (Google: real offsets; nested subsets, first N of one seeded permutation); N ∈ {100, 250, 500, 750, 1000} | Gives light → moderate load on 100 hosts (mean task ≈ 0.7 h) | `replication.yaml` |
| A-42 | Windows | test windows start at hours 558 + 12k (k = 0…9) inside the 20 % test period; seed k → window k; RLS training uses 40 windows at 6 + 12k (k = 0…39) inside the training period | Out-of-sample forecasts in every evaluated run; mix of day/night carbon conditions | `replication.yaml` |
| A-43 | Repetitions | 10 seeds per (source, N); a seed fixes tasks, host layout and window for all four algorithms (paired design) | Paper gives no repetition count | `replication.yaml` |
| A-44 | Run cap | 24 h after window start; unfinished tasks count as SLA violations and are flagged | Bounded runtime | `replication.yaml` |
| A-45 | Synthetic workload | homogeneous Poisson arrivals on the 1 h window with rate N/h (conditioned on N arrivals, nested by thinning a 1000-task realisation); VM types with probabilities (0.6, 0.25, 0.1, 0.05); duration ~ Exp(mean 40 min) truncated to [5 min, 6 h]; utilisation AR(1) with mean m ~ Beta(2,5), φ = 0.8, σ = 0.05, clipped to [0.005, 1] | Paper only says "Poisson distribution" | `workload.yaml: synthetic` |
| A-50 | Improvement | `(baseline − CEEM-ML)/baseline·100` on run means, against **each** baseline; EAH is the "traditional heuristic" comparator for the paper's claims; utilisation reported as relative % **and** percentage points | Paper names no baseline | – |
| A-51 | Statistics | paired t-test (pairs = seeds) per (source, N) and on pooled relative differences; Shapiro–Wilk on differences; Wilcoxon signed-rank as non-parametric check; Holm correction across all tests; Cohen's d_z; 95 % CI | Paper: "t-test", "p < 0.01", no details | – |

### Baselines (Phase 7)
| ID | Algorithm | Definition | Source |
|---|---|---|---|
| A-60 | **EAH** | every tick: hosts with measured U > 0.8 shed VMs in minimum-migration-time order (smallest RAM); hosts with U < 0.2 are evacuated if all their VMs fit elsewhere; placement = power-aware best fit (minimum power increase, including waking a sleeping host); no DVFS; empty hosts sleep; carbon-agnostic | Beloglazov & Buyya (CCGrid 2010 double thresholds; CCPE 2012 THR-MMT/PABFD) |
| A-61 | **SVC** | online first-fit on reserved resources (RAM, vCPU ratio) in host order; no migration, no utilisation input, no DVFS; empty hosts sleep; carbon-agnostic | "allocates workloads without dynamic adaptation" |
| A-62 | **RLS** | tabular Q-learning; state = cluster load bucket {<0.3, 0.3–0.6, ≥0.6} × VM size {1 vCPU, ≥2 vCPU} × decision type {arrival, migration} (12 states); actions = {PABFD, CLEAN (lowest current-intensity zone, best fit), SPREAD (least loaded), PACK (most loaded)}; reward = −(0.4·ΔE_n + 0.4·ΔCO2_n + 0.2·risk_n) with measured utilisation and observed current intensity; α_lr = 0.1, γ_d = 0.9; ε linear 1.0 → 0.05 over 40 training episodes on training windows; evaluation ε = 0.05, Q-table reloaded for every run; migration triggers as EAH | Paper: "Q-learning with ε-greedy policy" |
| A-63 | Information access | SVC: requests only. EAH: measured utilisation. RLS: measured utilisation + observed current intensity. CEEM-ML: LSTM/GBR forecasts (trained on the training period only). All: same hosts, tasks, carbon series, constraints and metrics | Fairness requirement (R16) |

## D. Deviations

| ID | Paper | This reproduction | Why |
|---|---|---|---|
| D-01 | "CloudSim 5.0" | GitHub tag `5.0` (commit 6790fec, POM version string `4.0`), built from source and installed locally as `org.cloudbus.cloudsim:cloudsim:5.0`; no CloudSim source file is modified | That tag is the official 5.0 pre-release; the version string inside it was never bumped |
| D-02 | DVFS "support" | DVFS levels added in `DvfsPowerHost` (PE MIPS and dynamic power scaled per level) | CloudSim 5.0 has no frequency/voltage model |
| D-03 | CloudSim accounting and two CloudSim 5.0 defects | `CeemDatacenter` integrates power exactly between events (piecewise-constant allocation), with explicit sleep state, DVFS and per-zone carbon; task arrivals create VM + cloudlet in one event; completions get their own events. Two workarounds, both outside CloudSim's source and covered by unit tests: (1) a VM migrating in is advanced only by its source host (CloudSim advances it from whichever host has the lower id, sometimes at the 10 % target share); (2) the source host's "migrating-out" mark is cleared when a migration completes (CloudSim never clears it, so a VM migrating back to a former host received 90 % instead of 10 % and the PE provisioning overflowed with `NoSuchElementException`) | CloudSim counts 0 J for 0 % utilisation, uses a trapezoid between events, and its broker only submits VMs at time 0 |
| D-04 | – | Reactive policies observe the **previous** window's utilisation | CloudSim exposes the current window's demand at its start, which would be an oracle unavailable to a real monitor |
| D-05 | Real-time pairing of workload and carbon | 2011 trace aligned to 2026 carbon data by offset (A-02) | No co-temporal public pair exists |
| D-06 | 10,000 samples of workload **and** carbon | 10,000 workload windows; carbon has 3,480 hourly observations (696 h × 5 zones), all used; intensity values attached to the workload samples for traceability only | Up-sampling hourly carbon to 5-min rows would duplicate observations |
| D-07 | `E(t)` in Eq. 2 | omitted | Undefined in the paper; no grid-demand series in the carbon files |
| D-08 | Eq. 4 uses predicted `Ĉ(t)` | accounting uses observed intensity; predictions only drive decisions | Predicted values cannot measure real emissions |
| D-09 | EAH/SVC/RLS internals | implemented as A-60…A-62 | Not specified |
| D-10 | PUE (Fig. 10) | not computed; Wh and gCO2 per completed task reported instead | Only IT energy is modelled |
| D-11 | "overall efficiency" | not reported | Undefined |
| D-12 | Figures 6–12 | regenerated only from our own run data with the stated algorithm labels | Original figures show unrelated content (spec §5.2) |

## Development protocol (how design choices were frozen)

* All design iteration used **training-period** windows only (dev windows at hours 270 and 366; outputs kept in
  `results/raw/dev_probes/`, never used in any table or figure).
* One exception is disclosed: the very first smoke probe of the finished simulator used test window 0 (hour 558,
  Google, N = 1000, seed 0). With the first DVFS rule (threshold on point forecasts, 20 % headroom) CEEM-ML showed
  7.4 % SLA violations vs. 0.8 % for EAH, with mean CPU frequency 0.55 at peak. Diagnosis on the dev windows showed
  that this rule ignored both the SLA term of Eq. 5 and the feedback loop the paper attaches to DVFS, and that a VM
  without observations was treated as precisely forecast. A-36 was therefore changed to the objective rule above, and
  A-14 gained the prior's spread. The threshold rule is kept and reported as sensitivity study `dvfs_rule`.
* The same dev probes exposed the CloudSim defect in D-03 (2), which crashed EAH; it was fixed at its root and a
  regression test was added that fails without the fix.
* On the dev windows the final rule still has more SLA violations than EAH (13.7 % vs. 9.5 % and 10.8 % vs. 8.3 %),
  while saving energy relative to CEEM-ML without DVFS. **No further changes were made to improve CEEM-ML's numbers;**
  the configuration in `configs/` was frozen before the experiment matrix (Phase 8) was run.
* After the first complete matrix, a re-run check found that runs with several overloaded hosts in one tick were not
  bit-reproducible: EAH, RLS and CEEM-ML iterated a `HashSet` of hosts, whose order depends on per-JVM identity hash
  codes. The set now keeps host order (`LinkedHashSet`). Accounting was also extended to the latest deadline (A-26),
  which leaves 0 W results unchanged. The RLS Q-table, all 400 main runs, all sensitivity runs and the demo runs were
  regenerated with the fixed build; no configuration value changed. A test now reruns two heavy runs in fresh JVMs
  and requires identical results.
