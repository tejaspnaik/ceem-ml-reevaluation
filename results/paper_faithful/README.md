# paper_faithful: the current pipeline, rerun on 2026-10-31

This is the Phase 0 baseline: the code and configuration as committed, before any gap fix. Later phases compare
against these numbers.

| File | Content |
|---|---|
| `<setup>/raw/runs/<run_id>/` | per run: `run.properties`, `summary.json`, `tasks.csv`, `intervals.csv` |
| `<setup>/raw/runs.csv` | one row per run (all absolute outputs) |
| `summary_by_method.csv` | per setup × source × algorithm: mean energy (kWh), carbon (kg CO2e), SLA violations (%), utilisation of active hosts, migrations; totals; effective intensity = carbon ÷ energy (g CO2e/kWh) |
| `reproducibility_check.csv` | rerun vs the committed `runs.csv`: all 800 runs matched, max absolute difference 0.0 |

Setups (each one is the `main` plan: 4 algorithms × task counts 100–1,000 × 10 seeds):

| Setup | Workload | Carbon data | Profile |
|---|---|---|---|
| `2011` | Google 2011 trace + Poisson synthetic | Electricity Maps, Sep–Oct 2026, offset-aligned | (default) |
| `2019` | Google 2019 cell a, per task | same 2026 carbon data | `google2019` |
| `2019_carbon2019` | Google 2019 cell a, per task | Electricity Maps, May 2019, co-temporal | `google2019_carbon2019` |

To regenerate: copy `configs/*.yaml` to a temporary directory and set `paths.results` (and
`profiles.<p>.paths.results`) to `results/paper_faithful/<setup>`. Then run, with `CEEM_CONFIG_DIR` pointing at
that directory:

```
python experiments/run_experiments.py --plan main --workers 6                               # 2011
CEEM_PROFILE=google2019 python experiments/run_experiments.py --plan main --workers 6
CEEM_PROFILE=google2019_carbon2019 python experiments/run_experiments.py --plan main --workers 6
```

Data, forecasts, models and the simulator jar are read from their usual locations and are not modified.
