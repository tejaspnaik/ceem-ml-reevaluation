"""End-to-end smoke test: prepared data -> LSTM/GBR training -> forecasts -> RLS training -> CloudSim runs of all four
algorithms on both workload sources -> statistics -> figures. Runs in a temporary copy of the configuration whose
outputs (models, forecasts, scenarios, results) all live in tmp_path, so the real results are never touched.
Takes about two minutes."""
import os
import shutil
import subprocess
import sys

import pandas as pd
import yaml
from conftest import ROOT, need

PROCESSED = ["google_tasks.csv", "usage.csv", "carbon_hourly.csv", "synthetic_tasks.csv", "synthetic_usage.csv",
             "ml_workload_samples.csv"]


def test_pipeline_end_to_end(tmp_path):
    need("simulator/target/ceem-sim.jar", *[f"data/processed/{f}" for f in PROCESSED])
    cfg_dir = tmp_path / "configs"
    shutil.copytree(ROOT / "configs", cfg_dir)
    (tmp_path / "processed").mkdir()
    for f in PROCESSED:
        shutil.copy(ROOT / "data/processed" / f, tmp_path / "processed" / f)
    rep = yaml.safe_load((cfg_dir / "replication.yaml").read_text())
    for key in ("interim", "processed", "predictions", "models", "results"):
        rep["paths"][key] = (tmp_path / key).as_posix()
    rep["paths"]["simulator_jar"] = (ROOT / "simulator/target/ceem-sim.jar").as_posix()
    rep["experiment"] |= {"task_counts": [100], "seeds": [0, 1], "parallel_runs": 4}
    rep["rls_training"]["episodes"] = 2
    (cfg_dir / "replication.yaml").write_text(yaml.safe_dump(rep))
    pred = yaml.safe_load((cfg_dir / "predictors.yaml").read_text())
    pred["gbr"]["n_estimators"] = 30
    (cfg_dir / "predictors.yaml").write_text(yaml.safe_dump(pred))

    env = os.environ | {"CEEM_CONFIG_DIR": str(cfg_dir)}
    steps = [["ml/train_lstm.py", "--epochs", "2"], ["ml/train_gbr.py"], ["ml/evaluate_predictors.py"], ["ml/predict.py"],
             ["experiments/run_experiments.py", "--plan", "main"], ["experiments/evaluate_results.py"],
             ["experiments/make_figures.py"]]
    for step in steps:
        r = subprocess.run([sys.executable, str(ROOT / step[0]), *step[1:]], env=env, capture_output=True, text=True, cwd=ROOT)
        assert r.returncode == 0, f"{step} failed:\n{r.stdout[-2000:]}\n{r.stderr[-3000:]}"

    for f in ("models/lstm.pt", "models/gbr.joblib", "models/rls_qtable.csv", "predictions/usage_forecasts.csv",
              "predictions/carbon_forecasts.csv", "results/tables/statistics.csv", "results/tables/claims_comparison.md",
              "results/figures/fig01_energy.png", "results/figures/data/fig01_energy.csv", "results/figures/fig08_paired_improvements.png"):
        assert (tmp_path / f).exists(), f
    runs = pd.read_csv(tmp_path / "results/raw/runs.csv")
    assert len(runs) == 16 and (runs.status == "ok").all()                 # 2 sources x 1 size x 2 seeds x 4 algorithms
    assert set(runs.algorithm) == {"CEEM_ML", "EAH", "SVC", "RLS"} and (runs.energy_kwh > 0).all()
    assert (tmp_path / "processed/scenarios").exists()                       # scenarios went to the temp copy
