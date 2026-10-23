# CEEM-ML Replication

Reproduction of the methodology and experiments of *"A Machine Learning–Based Approach for Carbon Efficiency and
Energy Minimization in Green Cloud Computing"* (Santhiya S. et al., ICICACS 2026): LSTM workload forecasting and
Gradient-Boosting carbon-intensity forecasting driving carbon-aware VM placement, consolidation and DVFS in
**CloudSim 5.0**, compared with EAH, SVC and RLS baselines on the Google 2011 cluster trace and a Poisson workload.

This reproduces the *method and evaluation*, not the paper's numbers, which are treated as reference claims only.

## Results at a glance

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

No API keys are used or stored. Electricity Maps history for several zones needs a paid or trial key, so the carbon
files are a manual-placement input (see the dataset report).

## Running

| Step | Command | Output |
|---|---|---|
| Data pipeline (Phase 3) | `.\scripts\prepare_data.ps1` | `data/processed/`, `docs/dataset_report.md` |
| **Train** LSTM + GBR, evaluate, forecast (Phase 4) | `.\scripts\train_models.ps1` | `models/lstm.pt`, `models/gbr.joblib`, `results/tables/predictor_metrics.*`, `data/predictions/` |
| **Run CloudSim** experiments (Phase 8) | `.\scripts\run_simulations.ps1` (`-Plan main`, `sensitivity`, `demo`, `smoke`, `train-rls`) | `results/raw/runs/*/`, `results/raw/runs.csv`, `models/rls_qtable.csv` |
| Statistics and figures (Phases 9–10) | `.\scripts\evaluate_results.ps1` | `results/tables/`, `results/figures/` |
| Tests (Phase 11) | `.\.venv\Scripts\python.exe -m pytest tests` and `mvn -f simulator\pom.xml test` | 18 Python + 11 Java tests |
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
