# Experiment Protocol

Fixed before the experiment matrix was run (see the development note in
[`assumptions_and_deviations.md`](assumptions_and_deviations.md)). Every value below is read from `configs/`.

## 1. Questions

1. Does CEEM-ML reduce total energy and carbon emissions relative to EAH, SVC and RLS on identical inputs, and by how
   much (paper: −27.9 % energy, −30.6 % carbon)?
2. What happens to SLA violations (paper: −17.2 %) and server utilisation (paper: +21.4 %)?
3. Are the differences statistically significant at p < 0.01 (paper's claim)?
4. Supplementary: how sensitive are the results to arrival intensity, thresholds, DVFS levels and rule, carbon
   variation, objective weights and the deadline factor?

## 2. Fixed-configuration replication (config id `main`)

| Factor | Levels | Notes |
|---|---|---|
| Algorithm | CEEM-ML, EAH, SVC, RLS | A-60 … A-63 |
| Workload source | Google trace (2011), synthetic Poisson | kept separate in every table (R6, R7) |
| Tasks N | 100, 250, 500, 750, 1000 | grid inside the paper's 100–1000 range (A-41) |
| Seed / repetition | 0 … 9 | seed k → test window starting at dataset hour 558 + 12k (A-42) |

**Runs:** 2 × 5 × 10 × 4 = **400**, one raw record each in `results/raw/runs.csv`.

**Pairing.** For a given (source, N, seed) all four algorithms see the same tasks (same arrivals, durations, VM sizes,
utilisation traces and forecasts), the same host layout (seeded shuffle of 100 hosts over 5 zones), the same carbon
series and the same constraints. Differences are therefore paired by seed.

**Scenario construction.**
* Google: the window's 1,500-task pool is a seeded permutation of all eligible tasks scheduled in that hour; a
  scenario with N tasks takes the first N, so larger N strictly adds tasks. Arrival offsets are the trace's.
* Synthetic: per seed one 1,000-task realisation (Poisson arrivals conditioned on the count, i.e. i.i.d. uniform
  offsets over the 1 h window; truncated-exponential durations; AR(1) utilisation); N takes the first N tasks.
* Each test window starts inside the 20 % test period, so all LSTM and GBR forecasts used by CEEM-ML are out of
  sample. RLS is trained only on 40 training-period windows (A-62) before any evaluation run.

**Simulation.** CloudSim 5.0 (tag `5.0`), 100 hosts (5 zones × 7 S + 7 M + 6 L), 300 s decision ticks aligned to the
trace grid, exact completion events, run until every task has finished (cap 24 h; no evaluation run reached it is
checked via the `capped` and `tasks_unfinished` fields).

## 3. Metrics (one value per run)

| Metric | Definition | Unit |
|---|---|---|
| `energy_kwh` | Σ over hosts ∫ P(t) dt; P from SPECpower idle/max, DVFS-scaled dynamic part, 0 W asleep | kWh |
| `carbon_kg` | Σ over hosts ∫ P(t) · CI_zone(t) dt with observed hourly intensity of the host's zone | kgCO2eq |
| `sla_violation_rate` / `_pct` | N_delay / N_total, a task violates if it finishes after arrival + 1.25 × trace duration (Eq. 9) | fraction / % |
| `avg_util_active` | time-weighted mean CPU utilisation of powered-on hosts, relative to max-frequency capacity | fraction |
| `avg_active_hosts` | powered-on host-seconds / makespan | hosts |
| `migrations`, `migration_time_s`, `migration_energy_est_kwh` | live migrations started, their total duration, CloudSim-model energy overhead | count, s, kWh |
| `wh_per_task`, `gco2_per_task` | energy / carbon per completed task (alternative to PUE, D-10) | Wh, g |
| `mean_freq_ratio_active` | time-weighted mean f/f_max of powered-on hosts | ratio |
| `wl_forecast_mae/rmse`, `ci_forecast_mae` | forecast errors over the run's tasks / zones-hours | util., gCO2/kWh |

Energy and carbon are accounted from 0 until the scenario's latest task deadline (or the last completion, if later), a
point that depends only on the scenario, so every algorithm is measured over the same interval; after the last
completion all hosts are asleep (0 W by default, A-26).

## 4. Improvement formulas

* Lower-is-better metrics: `improvement % = (mean_baseline − mean_CEEM) / mean_baseline × 100` per (source, N).
* Utilisation: relative `(mean_CEEM − mean_baseline) / mean_baseline × 100` **and** percentage points
  `(mean_CEEM − mean_baseline) × 100`.
* Headline per baseline = mean of the 10 per-condition improvements. EAH is the "traditional heuristic" comparator for
  the paper's numbers; SVC and RLS are always reported too.

## 5. Statistical analysis

* Unit of analysis: the seed-paired difference d = baseline − CEEM-ML (utilisation: CEEM-ML − baseline); positive means
  CEEM-ML is better.
* Per condition (n = 10 pairs): one-sample (paired) t-test, Shapiro–Wilk on d, Wilcoxon signed-rank, Cohen's
  d_z = mean/sd, 95 % t-interval.
* Pooled per baseline × metric (n = 100 pairs): the same tests on relative differences (% of baseline); SLA uses
  percentage points because baseline rates can be 0.
* Multiple comparisons: Holm correction separately over the 120 per-condition and the 12 pooled tests. A result is
  called significant only if both the Holm-adjusted t-test and the Holm-adjusted Wilcoxon test give p < 0.01.

## 6. Supplementary sensitivity studies (config ids `sens_*`)

Google trace unless stated, N = 500, seeds 0–4, one factor varied, everything else at the fixed configuration.

| Study | Values | Algorithms |
|---|---|---|
| arrival_intensity (synthetic) | arrival window 0.5, 1, 2, 4 h (rate 1000 … 125 tasks/h) | CEEM-ML, EAH |
| thresholds | (U_min, U_max) = (0.1, 0.7), (0.2, 0.8), (0.3, 0.9) | CEEM-ML, EAH |
| dvfs_levels | none, two-level, full P-state table | CEEM-ML |
| dvfs_rule | objective (final), threshold (first design) | CEEM-ML |
| carbon_variation | 5 zones, single zone DE | CEEM-ML, EAH |
| weights | (α0, β0, γ0, adaptive) = (0.4, 0.4, 0.2, yes), (0.4, 0.4, 0.2, no), (0.8, 0, 0.2, no), (0.1, 0.7, 0.2, no) | CEEM-ML |
| deadline_factor | ρ = 1.1, 1.25, 1.5 | CEEM-ML, EAH |
| sleep_power | 0, 5, 15 W per sleeping host (assumption bracket; no verified S3 measurement) | CEEM-ML, EAH |

These are reported separately from the fixed-configuration replication and never used for the paper-claim comparison.

## 7. Failure handling

Every run writes `summary.json` with `status`; failures keep the exception and the JVM's stderr. Completed runs are
skipped on re-invocation; `--rerun-failed` retries failures. The evaluation reports how many runs of the planned
matrix succeeded.

## 8. Commands

```powershell
.\.venv\Scripts\python.exe experiments\run_experiments.py --plan all      # RLS training (if needed), main, sensitivity
.\.venv\Scripts\python.exe experiments\evaluate_results.py
.\.venv\Scripts\python.exe experiments\make_figures.py
```
