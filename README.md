# CEEM-ML Replication

Reproduction of the methodology and experiments of *"A Machine Learning–Based Approach for Carbon Efficiency and
Energy Minimization in Green Cloud Computing"* (Santhiya S. et al., ICICACS 2026): LSTM workload forecasting and
Gradient-Boosting carbon-intensity forecasting driving carbon-aware VM placement, consolidation and DVFS in
**CloudSim 5.0**, compared with EAH, SVC and RLS baselines on the Google 2011 cluster trace and a Poisson workload.

This reproduces the *method and evaluation*, not the paper's numbers, which are treated as reference claims only.

## Main setup (profile `main`): Google 2019 + May 2019 carbon

The main study uses Google 2019 cell a tasks with co-temporal May 2019 Electricity Maps data, for five zones in the
cell's time zone: CA-ON, US-NE-ISNE, US-CAR-DUK, US-MIDA-PJM and US-SE-SOCO. It compares 8 algorithms: CEEM-ML,
EAH, SVC and RLS, plus NPA, DVFS-only, LR-MMT and greedy_min_ci (Eq. 7). Choices: A-73…A-77 in
[docs/assumptions_and_deviations.md](docs/assumptions_and_deviations.md). Gap status: [GAP_CLOSURE.md](GAP_CLOSURE.md).
Run it with `.\scripts\run_main.ps1`; outputs go to `results/main/`.

The matrix has 400 runs (8 algorithms × 5 task counts × 10 seeds), all successful. The table gives totals over the
50 runs of each method. Effective intensity = carbon ÷ energy.

| Method | Energy (kWh) | Carbon (kg CO2e) | Eff. intensity (g/kWh) | SLA violations (% mean) | Migrations (mean) |
|---|---|---|---|---|---|
| CEEM-ML | 33.0 | 1.30 | 39 | 0.52 | 205 |
| greedy_min_ci | 39.8 | 1.68 | 42 | 0.04 | 175 |
| EAH | 37.4 | 11.2 | 301 | 0.04 | 157 |
| LR-MMT | 37.3 | 11.2 | 301 | 0.11 | 157 |
| RLS | 38.8 | 9.8 | 253 | 0.04 | 192 |
| SVC | 65.3 | 21.1 | 323 | 1.15 | 0 |
| DVFS-only | 1,102 | 344 | 313 | 1.40 | 0 |
| NPA | 1,108 | 346 | 313 | 1.15 | 0 |

* **The fair carbon-aware comparison is greedy_min_ci.** Against it, CEEM-ML cuts carbon by 22.5 % and energy by
  17.0 % (both Holm p < 0.01). About 73 % of that carbon cut comes from using less energy.
* Against the carbon-agnostic EAH, CEEM-ML cuts carbon by 88 %, but only 6 % of that comes from energy. The rest is
  load moved to CA-ON (27 g/kWh).
* CEEM-ML misses more deadlines: 0.52 % against 0.04 % for EAH and greedy_min_ci.
* **Temporal shifting barely helps.** In the main matrix it deferred no task: the windows start only at 09:00 and
  21:00 UTC, when the forecasts show no cleaner hour ahead, and at ρ = 1.25 only 1 % of tasks have an hour boundary
  inside their slack. Study `shift_time_of_day` replays the same tasks against carbon data 0–9 h later, at ρ = 2
  (fig14; not co-temporal, A-78). There, shifting acts only with all five zones and windows starting at 12/00 or
  15/03 UTC. Carbon falls 1.2 % on average (not significant, n = 20 pairs) and SLA violations rise 0.42 pp. With PJM
  alone it never defers.
* **Exact optimiser check.** Greedy placement matches the MILP optimum at 20 VMs and is within 0.06 % at 40 VMs, but
  it is 20.6 % worse at 60 VMs (`results/main/tables/milp_check.md`).
* **SLA fix (A-79, paper Table IV).** The DVFS rule caps throttle risk on the host average, so one heavy VM forecast too
  low gets slowed. Capping each VM's risk lowers SLA violations from 0.51 % to 0.36 % (+0.8 % energy); Mondrian conformal
  error calibration adds no significant gain (0.30 %). With the 10 test windows as units (`paper/window_stats.py`),
  none of these SLA changes is significant. Run with `python paper/forecast_ablation.py`.
* **Clean-zone capacity (A-80).** With CA-ON cut from 20 to 3 hosts, CEEM-ML still emits 76 % less carbon than EAH.
* **Carbon forecasts.** The GBR beats persistence at every horizon from 1 to 12 h. From about 4 h ahead, "same hour
  yesterday" is as good or better.

The sections below describe the legacy setup (Google 2011 + 2026 carbon), which is the Phase 0 baseline.

## Results at a glance (legacy 2011 setup)

400 paired runs (4 algorithms × 2 workloads × 5 task counts × 10 seeds, all successful); mean of the per-condition
improvements of CEEM-ML (positive = better). Details: [`docs/reproduction_report.md`](docs/reproduction_report.md).

| | Paper | vs EAH | vs SVC | vs RLS |
|---|---|---|---|---|
| Energy reduction | 27.9 % | 4.6 % | 30.6 % | 11.8 % |
| Carbon reduction | 30.6 % | 85.9 % | 90.0 % | 83.0 % |
| Utilisation improvement | 21.4 % | −10.4 % | +18.7 % | −10.6 % |
| SLA-violation reduction | 17.2 % | −112.8 % | −28.2 % | −125.5 % |

* Carbon savings come mainly from moving load to low-intensity zones (SE, FR); with all hosts in one zone they drop to
  11.0 % against EAH, and with 15 W per sleeping host instead of 0 W they fall to 28.4 %.
* CEEM-ML's DVFS saves energy but roughly doubles deadline misses on the Google trace (none on the synthetic workload).
* The predictors do not reproduce 95.6 % accuracy or an 18.3 % RMSE gain: LSTM and GBR tie a linear regression.
* Supplementary Google 2019 study (report §20). Hourly cell aggregate: next-hour cell utilisation is predicted with
  95.8 % accuracy, but persistence scores the same. Real 2019 tasks (BigQuery export, whole pipeline rerun): smaller
  and lighter than 2011's (mean VM utilisation 0.10 vs 0.28); CEEM-ML saves 14.8 % energy and 91 % carbon against EAH
  with 0.5 % vs 0.04 % deadline misses; the LSTM still does not beat linear regression. With co-temporal May 2019
  carbon data (Electricity Maps API) the carbon saving rises to 94.6 %; nothing else changes.
* Energy and carbon improvements are significant at Holm-adjusted p < 0.01 against every baseline; SLA and
  utilisation are significantly *worse* against EAH and RLS.

## Documents

| Document | Content |
|---|---|
| [docs/paper_specification_and_gaps.md](docs/paper_specification_and_gaps.md) | Phase 0 audit: reported settings, equations, gaps, figure audit, replication plan |
| [docs/assumptions_and_deviations.md](docs/assumptions_and_deviations.md) | Every assumption (A-xx) and deviation (D-xx), with source and config key; development protocol |
| [docs/dataset_report.md](docs/dataset_report.md) | Data sources, download/placement, field mapping, statistics, integrity (generated) |
| [docs/experiment_protocol.md](docs/experiment_protocol.md) | Experiment matrix, pairing, metrics, statistics plan |
| [docs/reproduction_report.md](docs/reproduction_report.md) | Final results vs. the paper's claims |
| [docs/professor_brief.md](docs/professor_brief.md) | Plain-language walkthrough and viva questions |
| [results/tables/summary.md](results/tables/summary.md) | All result tables (generated) |

## Setup (Windows PowerShell, no WSL)

Requirements: JDK 17+, Maven 3.9+, Python 3.13, Git, ~45 GB free disk for the trace.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt   # pinned; CPU build of PyTorch
.\scripts\build_simulator.ps1          # clones CloudSim tag 5.0, checks commit 6790fec, builds, runs Java tests
.\scripts\download_google_trace.ps1    # Google clusterdata-2011-2 task_events + task_usage (public, 42 GB)
# carbon: put DE.csv, FR.csv, IN-SO.csv, PL.csv, SE.csv (timestamp, carbon_intensity, renewable_pct) in data\raw\carbon\
.\scripts\verify_environment.ps1       # versions, imports, tiny model fits, simulator self-test, raw data present
```

No API key is needed for the main results: the carbon files are a manual-placement input (see the dataset report).
With Electricity Maps API access, `python ml\fetch_carbon.py --start <UTC> --out data\raw\<dir>` downloads the same
format; it reads `EM_API_KEY` from the environment or the git-ignored `.env` and never writes the key anywhere.

## Running

| Step | Command | Output |
|---|---|---|
| Data pipeline (Phase 3) | `.\scripts\prepare_data.ps1` | `data/processed/`, `docs/dataset_report.md` |
| **Train** LSTM + GBR, evaluate, forecast (Phase 4) | `.\scripts\train_models.ps1` | `models/lstm.pt`, `models/gbr.joblib`, `results/tables/predictor_metrics.*`, `data/predictions/` |
| **Run CloudSim** experiments (Phase 8) | `.\scripts\run_simulations.ps1` (`-Plan main`, `sensitivity`, `demo`, `smoke`, `train-rls`) | `results/raw/runs/*/`, `results/raw/runs.csv`, `models/rls_qtable.csv` |
| Statistics and figures (Phases 9–10) | `.\scripts\evaluate_results.ps1` | `results/tables/`, `results/figures/` |
| Google 2019 study (optional, report §20) | `python ml\google2019.py`, `python experiments\run_experiments.py --plan google2019`, `python ml\google2019.py --steps compare` | `results/tables/google2019_*.{csv,md}` |
| Same pipeline on 2019 per-task data (optional) | export with `scripts\bigquery\README.md`, then `.\scripts\run_google2019.ps1` | `data/2019/`, `models/2019/`, `results/2019/`, comparison in `results/tables/google2019_comparison.md` |
| Main setup statistics | `python paper/window_stats.py`, `python paper/forecast_ablation.py` (after `run_main.ps1`) | `results/main/tables/window_stats.md`, `results/main/forecast_ablation/` |
| Follow-ups: Greedy+DVFS, zones whose cleanest zone changes (profile `swing`), inter-zone costs, 20 test windows (profile `main20`, needs the extra BigQuery export) | `python paper/followup.py --study all` (or `greedy_dvfs`, `swing`, `netcost`, `windows20`, `report`) | `results/main/followup/`, `results/swing/followup/`, `results/main/tables/followup.md` (A-81…A-84) |
| Tests (Phase 11) | `.\.venv\Scripts\python.exe -m pytest tests` and `mvn -f simulator\pom.xml test` | 27 Python + 20 Java tests |
| Everything | `.\experiments\run_all.ps1` | all of the above (~25 min) |

A single simulation: `java -jar simulator\target\ceem-sim.jar results\raw\runs\<run_id>\run.properties`;
`java -jar simulator\target\ceem-sim.jar --selftest` runs a hand-checkable two-host scenario.

## Architecture

```text
 data/raw: Google 2011 task_events (1.6 GB) + task_usage (40 GB); Electricity Maps hourly CI (5 zones)
        │  ml/prepare_data.py: clean, select, align, Poisson generator, 10,000-sample ML set
        ▼
 data/processed: google_tasks.csv  usage.csv  carbon_hourly.csv  synthetic_*.csv  ml_workload_samples.csv
        │  ml/train_lstm.py (Eq. 1)   ml/train_gbr.py (Eq. 2)   ml/evaluate_predictors.py
        ▼  ml/predict.py: one-step forecasts from past data only
 data/predictions: usage_forecasts.csv  carbon_forecasts.csv  prior.json          ── CSV hand-off ──┐
                                                                                                   ▼
 experiments/run_experiments.py ─ scenarios/*.csv + run.properties ─► java -jar simulator/target/ceem-sim.jar
   CloudSim 5.0: CeemDatacenter (PowerDatacenter) schedules task arrivals, 300 s ticks, completions, migrations;
   100 × DvfsPowerHost (5 zones, SPECpower power, P-states, sleep); policy = CeemMlPolicy | EahPolicy | SvcPolicy | RlsPolicy
        ▼
 results/raw/runs/<run_id>/{summary.json, tasks.csv, intervals.csv, decisions.log} → results/raw/runs.csv
        │  experiments/evaluate_results.py, experiments/make_figures.py
        ▼
 results/tables/*.csv|md   results/figures/*.png (+ data/*.csv)
```

| Paper element | Implementation |
|---|---|
| Eq. 1 LSTM workload forecast | `ml/train_lstm.py` |
| Eq. 2 GBR carbon forecast | `ml/train_gbr.py` |
| Eq. 3 energy, Eq. 6 DVFS | `simulator/src/main/java/org/ceemml/sim/DvfsPowerHost.java`, accounting in `CeemDatacenter.java` |
| Eq. 4 carbon | `CeemDatacenter.java` + `CarbonSeries.java` (observed hourly intensity of each host's zone) |
| Eq. 5, 7, 8 objective, carbon-aware allocation, adaptive weights | `simulator/.../policy/CeemMlPolicy.java` |
| Eq. 9 SLA | `TaskSpec.java` (deadline), `CeemDatacenter.java` (completion) |
| EAH / SVC / RLS | `policy/EahPolicy.java`, `policy/SvcPolicy.java`, `policy/RlsPolicy.java` |
| Experiment matrix, statistics, figures | `experiments/run_experiments.py`, `evaluate_results.py`, `make_figures.py` |

## Project layout

```text
configs/        replication.yaml hosts.yaml workload.yaml predictors.yaml scheduling.yaml
data/           raw/ (inputs, git-ignored)  interim/  processed/  predictions/
docs/           specification, assumptions, dataset report, protocol, reproduction report, professor brief
experiments/    run_experiments.py  evaluate_results.py  make_figures.py  run_all.ps1
ml/             common.py  prepare_data.py  train_lstm.py  train_gbr.py  evaluate_predictors.py  predict.py
                google2019.py (supplementary 2019 study)
models/         lstm.pt  gbr.joblib  rls_qtable.csv  (+ training metadata)
results/        raw/  processed/  tables/  figures/
scripts/        verify_environment  download_google_trace  prepare_data  train_models  build_simulator
                run_simulations  evaluate_results (.ps1)
simulator/      Maven project (Java 17) on CloudSim 5.0: src/main/java/org/ceemml/sim/**, src/test/java/**
tests/          pytest suite incl. end-to-end smoke test
```

## Data formats (Python ⇄ Java contract)

All times are seconds; `hour` indexes the 696-hour carbon axis (hour 0 = 2026-09-05 03:00 UTC = trace second 0).

| File | Columns |
|---|---|
| `data/processed/google_tasks.csv` | `task_id, window, rank, arrival_s, duration_s, cpu_req, mem_req, vcpus, ram_mb, priority, sched_class, n_steps` (a scenario with N tasks takes `rank < N` of its window) |
| `data/processed/usage.csv` | `task_id, r, cpu_rate, u` — `r` = 300 s window since the task's first window; `u` = VM utilisation in [0.005, 1] |
| `data/processed/carbon_hourly.csv` | `hour, timestamp_utc, zone, ci, renewable_pct` (gCO2eq/kWh, %) |
| `data/processed/synthetic_tasks.csv`, `synthetic_usage.csv` | as the Google files, plus `arrival_frac` |
| `data/processed/ml_workload_samples.csv` | `sample_id, task_id, r, t_s, split, x0..x11, y, ci_<zone>…` (10,000 rows) |
| `data/predictions/usage_forecasts.csv` | `task_id, r, u, u_hat` — `u_hat[r]` uses only `u[0..r-1]` (`r = 0` → prior) |
| `data/predictions/carbon_forecasts.csv` | `hour, zone, ci_obs, ci_hat_next, split, fallback` — forecast of hour h+1 made at hour h |
| `data/processed/scenarios/<id>.csv` | `task_id, arrival_s, duration_s, vcpus, ram_mb, u, u_hat` (`;`-joined series) |
| `results/raw/runs.csv` | one row per run: ids, energy, carbon, utilisation, SLA, migrations, DVFS, forecast errors, status, runtime |

## Configuration

Every tunable value is in `configs/*.yaml` (`replication`: paths, seeds, split, matrix, RLS training, sensitivity
studies; `hosts`: zones, host types and power, DVFS tables; `workload`: trace filters, Poisson generator, VM catalog;
`predictors`: dataset split, LSTM/GBR; `scheduling`: thresholds, allocation ratios, SLA, CEEM-ML weights, RLS).
The runner flattens them into one `run.properties` per run, so the simulator needs no YAML library.
