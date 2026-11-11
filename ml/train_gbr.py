"""Eq. 2 — Gradient Boosting carbon-intensity forecaster: C(h+1) from C(h) lags, renewable share G(h) and hour of
day, pooled over zones (A-15). E(t) of Eq. 2 is not used: undefined in the paper, no grid-demand data (D-07).

Training rows: target hour h+1 < split hour (556.8); later rows are left for evaluate_predictors.py.
With predictors.yaml gbr.horizons = H > 1, one direct model per horizon k = 1..H predicts C(h+k) from the same
inputs (hour-of-day of h+k), trained on rows with h+k < split (A-76); k = 1 is the model above.
Outputs: results/processed/cv_gbr.csv (5-fold expanding-window CV over hours, k = 1), models/gbr.joblib, models/gbr_meta.json
Usage: python ml/train_gbr.py
"""
import json
import time

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import TimeSeriesSplit

from common import load_config, path, split_hour


def features(carbon, g, k=1):
    """One row per (zone, hour h) with inputs known at h and target C(h+k); NaN where lags/target don't exist."""
    zones = sorted(carbon.zone.unique())
    frames = []
    for z in zones:
        d = carbon[carbon.zone == z].sort_values("hour")
        f = pd.DataFrame({"hour": d.hour.to_numpy(), "zone": z})
        for lag in g["lags"]:
            f[f"ci_lag{lag}"] = d.ci.shift(lag).to_numpy()
        for lag in g["renewable_lags"]:
            f[f"ren_lag{lag}"] = d.renewable_pct.shift(lag).to_numpy()
        hod = (pd.to_datetime(d.timestamp_utc).dt.hour.to_numpy() + k) % 24     # hour of day of the target hour
        f["hod_sin"], f["hod_cos"] = np.sin(2 * np.pi * hod / 24), np.cos(2 * np.pi * hod / 24)
        for zz in zones:
            f[f"zone_{zz}"] = float(z == zz)
        f["target"] = d.ci.shift(-k).to_numpy()
        frames.append(f)
    return pd.concat(frames, ignore_index=True)


def feature_cols(df):
    return [c for c in df.columns if c not in ("hour", "zone", "target")]


def train_rows(cfg, k=1):
    g = cfg["predictors"]["gbr"]
    df = features(pd.read_csv(path(cfg, "processed") / "carbon_hourly.csv"), g, k).dropna()
    return df[df.hour + k < split_hour(cfg)].sort_values(["hour", "zone"]), g


def make_model(g):
    return GradientBoostingRegressor(n_estimators=g["n_estimators"], learning_rate=g["learning_rate"],
                                     max_depth=g["max_depth"], subsample=g["subsample"], loss=g["loss"],
                                     random_state=g["seed"])


def main():
    cfg = load_config()
    train, g = train_rows(cfg)
    cols = feature_cols(train)
    hours = np.sort(train.hour.unique())
    cv = []
    for fold, (tr, va) in enumerate(TimeSeriesSplit(cfg["predictors"]["dataset"]["cv_folds"]).split(hours)):
        a, b = train[train.hour.isin(hours[tr])], train[train.hour.isin(hours[va])]
        e = make_model(g).fit(a[cols], a.target).predict(b[cols]) - b.target
        cv.append({"model": "GBR", "fold": fold + 1, "n_train": len(a), "n_val": len(b),
                   "rmse": float(np.sqrt(np.mean(e ** 2))), "mae": float(np.mean(np.abs(e)))})
        print(f"fold {fold + 1}: rmse={cv[-1]['rmse']:.2f} mae={cv[-1]['mae']:.2f}", flush=True)
    out = path(cfg, "results") / "processed"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(cv).to_csv(out / "cv_gbr.csv", index=False)

    t0 = time.time()
    model = make_model(g).fit(train[cols], train.target)
    ahead = {1: model}
    for k in range(2, g["horizons"] + 1):
        tk, _ = train_rows(cfg, k)
        ahead[k] = make_model(g).fit(tk[cols], tk.target)
    models = path(cfg, "models")
    models.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": cols, "ahead": ahead}, models / "gbr.joblib")
    (models / "gbr_meta.json").write_text(json.dumps({
        "config": g, "features": cols, "n_train": len(train), "train_hours": [int(hours[0]), int(hours[-1])],
        "train_seconds": time.time() - t0, "sklearn": sklearn.__version__,
        "feature_importance": dict(zip(cols, map(float, model.feature_importances_)))}, indent=2))
    print(f"saved {models / 'gbr.joblib'} ({len(train)} training rows, hours {hours[0]}-{hours[-1]})")


if __name__ == "__main__":
    main()
