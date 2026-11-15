"""Prediction output module: one-step-ahead forecasts for the simulator (CSV hand-off; README "Data formats").

  data/predictions/usage_forecasts.csv   task_id, r, u, u_hat — u_hat[r] uses u[0..r-1] only; r = 0 -> prior
  data/predictions/carbon_forecasts.csv  hour, zone, ci_obs, ci_hat_next, split, fallback
                                         ci_hat_next = forecast of hour h+1 made at hour h with data up to h
                                         (+ ci_hat_h1 .. ci_hat_hH: hour h+k, when gbr.horizons = H > 1, A-76)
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


def usage_forecasts(lstm, seq, usage, prior, floor):
    """Rows (task_id, r, u) grouped by task in first-seen order, with u_hat[r] from u[0..r-1] only and u_hat[0] = prior."""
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
    return usage[["task_id", "r", "u", "u_hat"]]


def residual_quantiles(usage, train_ids, proc, levels=2001, edges=(0.1, 0.25, 0.5, 0.65, 0.8, np.inf)):
    """Mondrian split-conformal calibration set (A-79): quantiles of u - u_hat over training-period tasks, minus the
    rows the LSTM was fitted on. Column `prior` = windows r = 0 (forecast = prior); a numeric column e = windows r >= 1
    whose LSTM forecast lies in [previous edge, e), since the error spread grows with the forecast."""
    fitted = pd.read_csv(proc / "ml_workload_samples.csv").query("split == 'train'")[["task_id", "r"]]
    cal = usage[usage.task_id.isin(train_ids)].merge(fitted.assign(fit=1), on=["task_id", "r"], how="left")
    cal = cal[cal.fit.isna()]                    # fitted rows outside train_ids are not in the pool to begin with
    e = cal.u - cal.u_hat
    q = np.linspace(0, 1, levels)
    out = {"q": q, "prior": np.quantile(e[cal.r == 0], q)}
    lo = -np.inf
    for hi in edges:
        b = (cal.r > 0) & (cal.u_hat >= lo) & (cal.u_hat < hi)
        if b.sum() < 100:                        # sparse bin (e.g. smoke-test LSTM): pooled residuals of all forecasts
            b = cal.r > 0
        out[str(hi)] = np.quantile(e[b], q)
        lo = hi
    return pd.DataFrame(out).round(6)


def main():
    cfg = load_config()
    proc, out, models = path(cfg, "processed"), path(cfg, "predictions"), path(cfg, "models")
    out.mkdir(parents=True, exist_ok=True)

    lstm, seq = load_lstm(models)
    tasks = pd.read_csv(proc / "google_tasks.csv")
    usage = pd.concat([pd.read_csv(proc / "usage.csv"), pd.read_csv(proc / "synthetic_usage.csv")], ignore_index=True)
    train_ids = set(tasks[tasks.window.isin(train_windows(cfg))].task_id)
    train_u = usage[usage.task_id.isin(train_ids)].u
    prior, prior_std = float(train_u.mean()), float(train_u.std())
    usage = usage_forecasts(lstm, seq, usage, prior, cfg["workload"]["util_floor"])
    usage.round(6).to_csv(out / "usage_forecasts.csv", index=False)
    residual_quantiles(usage, train_ids, proc).to_csv(out / "residual_quantiles.csv", index=False)

    g = joblib.load(models / "gbr.joblib")
    cf = features(pd.read_csv(proc / "carbon_hourly.csv"), cfg["predictors"]["gbr"])
    ok = cf[g["features"]].notna().all(axis=1)
    cf["ci_hat_next"] = cf.ci_lag0                      # first 23 h lack the 24 h lag: persistence fallback
    cf.loc[ok, "ci_hat_next"] = g["model"].predict(cf.loc[ok, g["features"]])
    cf["split"] = np.where(cf.hour + 1 < split_hour(cfg), "train", "test")
    cf["fallback"] = (~ok).astype(int)
    ahead = [f"ci_hat_h{k}" for k in g["ahead"]] if len(g.get("ahead", {})) > 1 else []
    for k in range(1, len(ahead) + 1):
        fk = features(pd.read_csv(proc / "carbon_hourly.csv"), cfg["predictors"]["gbr"], k)   # same rows; hour of day differs
        cf[f"ci_hat_h{k}"] = cf.ci_lag0                  # persistence where lags are missing, as for ci_hat_next
        cf.loc[ok, f"ci_hat_h{k}"] = g["ahead"][k].predict(fk.loc[ok, g["features"]])
    cf.rename(columns={"ci_lag0": "ci_obs"})[["hour", "zone", "ci_obs", "ci_hat_next", "split", "fallback", *ahead]].round(3) \
        .to_csv(out / "carbon_forecasts.csv", index=False)
    (out / "prior.json").write_text(json.dumps({"u_prior": prior, "u_prior_std": prior_std,
                                                "source": "mean / std of u over training-window Google tasks"}, indent=2))
    print(f"usage forecasts: {len(usage):,} rows for {usage.task_id.nunique():,} tasks; carbon forecasts: {len(cf):,} rows; prior u = {prior:.4f}")


if __name__ == "__main__":
    main()
