"""Prediction output module: one-step-ahead forecasts for the simulator (CSV hand-off; README "Data formats").

  data/predictions/usage_forecasts.csv   task_id, r, u, u_hat — u_hat[r] uses u[0..r-1] only; r = 0 -> prior
  data/predictions/carbon_forecasts.csv  hour, zone, ci_obs, ci_hat_next, split, fallback
                                         ci_hat_next = forecast of hour h+1 made at hour h with data up to h
  data/predictions/prior.json            mean (and std) of training-period utilisation, for VMs without history (A-14)

Forecasts are produced for every task and hour, but the simulator only consumes test-period ones for evaluation
runs; hours whose target lies before the split are marked split=train (in-sample).
Usage: python ml/predict.py
"""
import json

import joblib
import numpy as np
import pandas as pd

from common import history_window, load_config, path, split_hour, train_windows
from evaluate_predictors import load_lstm
from train_gbr import features
from train_lstm import predict


def main():
    cfg = load_config()
    proc, out, models = path(cfg, "processed"), path(cfg, "predictions"), path(cfg, "models")
    out.mkdir(parents=True, exist_ok=True)
    floor = cfg["workload"]["util_floor"]

    lstm, seq = load_lstm(models)
    tasks = pd.read_csv(proc / "google_tasks.csv")
    usage = pd.concat([pd.read_csv(proc / "usage.csv"), pd.read_csv(proc / "synthetic_usage.csv")], ignore_index=True)
    train_ids = set(tasks[tasks.window.isin(train_windows(cfg))].task_id)
    train_u = usage[usage.task_id.isin(train_ids)].u
    prior, prior_std = float(train_u.mean()), float(train_u.std())
    series = [(tid, g.u.to_numpy()) for tid, g in usage.groupby("task_id", sort=False)]
    x = np.array([history_window(u, r, seq) for _, u in series for r in range(1, len(u))])
    p = predict(lstm, x).clip(floor, 1.0)
    u_hat, i = [], 0
    for _, u in series:
        u_hat.append([prior, *p[i:i + len(u) - 1]])
        i += len(u) - 1
    assert i == len(p)
    usage = usage.set_index("task_id").loc[[tid for tid, _ in series]].reset_index()
    usage["u_hat"] = np.concatenate(u_hat)
    usage[["task_id", "r", "u", "u_hat"]].round(6).to_csv(out / "usage_forecasts.csv", index=False)

    g = joblib.load(models / "gbr.joblib")
    cf = features(pd.read_csv(proc / "carbon_hourly.csv"), cfg["predictors"]["gbr"])
    ok = cf[g["features"]].notna().all(axis=1)
    cf["ci_hat_next"] = cf.ci_lag0                      # first 23 h lack the 24 h lag: persistence fallback
    cf.loc[ok, "ci_hat_next"] = g["model"].predict(cf.loc[ok, g["features"]])
    cf["split"] = np.where(cf.hour + 1 < split_hour(cfg), "train", "test")
    cf["fallback"] = (~ok).astype(int)
    cf.rename(columns={"ci_lag0": "ci_obs"})[["hour", "zone", "ci_obs", "ci_hat_next", "split", "fallback"]].round(3) \
        .to_csv(out / "carbon_forecasts.csv", index=False)
    (out / "prior.json").write_text(json.dumps({"u_prior": prior, "u_prior_std": prior_std,
                                                "source": "mean / std of u over training-window Google tasks"}, indent=2))
    print(f"usage forecasts: {len(usage):,} rows for {len(series):,} tasks; carbon forecasts: {len(cf):,} rows; prior u = {prior:.4f}")


if __name__ == "__main__":
    main()
