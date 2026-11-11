"""Held-out evaluation of both predictors (R14) against standalone baselines (A-16, A-17).

Each target is scored on its 20 % test split with models fitted only on the training split:
  workload  (10,000-sample set): LSTM vs. persistence (last value) vs. linear regression on the same 12 lags
  carbon    (hourly, 5 zones):   GBR  vs. persistence (C(h)) vs. seasonal naive (C(h-23), same hour yesterday)
                                 vs. linear regression on the same features
  carbon, horizons 1..H (if gbr.horizons > 1, A-76): GBR vs. persistence vs. seasonal naive C(h+k-24)
                                 -> results/tables/carbon_horizons.csv
Accuracy (%) = 100 * (1 - sum|y - y_hat| / sum|y|)  — our definition; the paper gives none (A-16).

Outputs: results/tables/predictor_metrics.csv + .md, results/processed/pred_{lstm,gbr}_test.csv
Usage: python ml/evaluate_predictors.py
"""
import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LinearRegression

from common import load_config, md_table, path, split_hour
from train_gbr import feature_cols, features
from train_lstm import WorkloadLSTM, predict


def scores(y, p):
    e = p - y
    return {"n": len(y), "rmse": float(np.sqrt(np.mean(e ** 2))), "mae": float(np.mean(np.abs(e))),
            "accuracy_pct": float(100 * (1 - np.abs(e).sum() / np.abs(y).sum())),
            "r2": float(1 - np.sum(e ** 2) / np.sum((y - y.mean()) ** 2))}


def load_lstm(models):
    ck = torch.load(models / "lstm.pt", weights_only=True)
    m = WorkloadLSTM(ck["hidden"], ck["layers"])
    m.load_state_dict(ck["state_dict"])
    return m.eval(), ck["seq_len"]


def horizons(cfg, g, res):
    """Held-out error of the direct k-hour-ahead models (target hour >= split) against persistence and C(h+k-24)."""
    if len(g.get("ahead", {})) <= 1:
        return
    carbon = pd.read_csv(path(cfg, "processed") / "carbon_hourly.csv")
    ci = carbon.pivot(index="hour", columns="zone", values="ci")
    rows = []
    for k, m in g["ahead"].items():
        cf = features(carbon, cfg["predictors"]["gbr"], k).dropna()
        cte = cf[cf.hour + k >= split_hour(cfg)]
        snaive = np.array([ci.at[h + k - 24, z] for h, z in zip(cte.hour, cte.zone)])
        for name, p in {"GBR": m.predict(cte[g["features"]]), "Persistence": cte.ci_lag0.to_numpy(),
                        "Seasonal naive (24 h)": snaive}.items():
            rows.append({"horizon_h": k, "model": name, **scores(cte.target.to_numpy(), p)})
    pd.DataFrame(rows).round(4).to_csv(res / "tables" / "carbon_horizons.csv", index=False)


def main():
    cfg = load_config()
    models, res = path(cfg, "models"), path(cfg, "results")
    (res / "tables").mkdir(parents=True, exist_ok=True)
    rows = []

    # workload: LSTM on the 2,000 test samples
    lstm, seq = load_lstm(models)
    df = pd.read_csv(path(cfg, "processed") / "ml_workload_samples.csv")
    xcols = [f"x{j}" for j in range(seq)]
    tr, te = df[df.split == "train"], df[df.split == "test"]
    preds = {"LSTM": predict(lstm, te[xcols].to_numpy()), "Persistence": te[f"x{seq - 1}"].to_numpy(),
             "Linear regression": LinearRegression().fit(tr[xcols], tr.y).predict(te[xcols])}
    for name, p in preds.items():
        rows.append({"target": "workload (VM CPU utilisation)", "model": name, **scores(te.y.to_numpy(), p)})
    pd.DataFrame({"sample_id": te.sample_id, "t_s": te.t_s, "task_id": te.task_id, "y": te.y,
                  **{k.lower().replace(" ", "_"): v for k, v in preds.items()}}).to_csv(res / "processed" / "pred_lstm_test.csv", index=False)

    # carbon: GBR on test hours
    g = joblib.load(models / "gbr.joblib")
    cf = features(pd.read_csv(path(cfg, "processed") / "carbon_hourly.csv"), cfg["predictors"]["gbr"]).dropna()
    cols = feature_cols(cf)
    assert cols == g["features"], "feature mismatch between training and evaluation"
    ctr, cte = cf[cf.hour + 1 < split_hour(cfg)], cf[cf.hour + 1 >= split_hour(cfg)]
    preds = {"GBR": g["model"].predict(cte[cols]), "Persistence": cte.ci_lag0.to_numpy(),
             "Seasonal naive (24 h)": cte.ci_lag23.to_numpy(),
             "Linear regression": LinearRegression().fit(ctr[cols], ctr.target).predict(cte[cols])}
    for name, p in preds.items():
        rows.append({"target": "carbon intensity (gCO2/kWh)", "model": name, **scores(cte.target.to_numpy(), p)})
    pd.DataFrame({"hour": cte.hour + 1, "zone": cte.zone, "y": cte.target,
                  **{k.lower().replace(" ", "_"): v for k, v in preds.items()}}).to_csv(res / "processed" / "pred_gbr_test.csv", index=False)

    horizons(cfg, g, res)

    t = pd.DataFrame(rows)
    for target, grp in t.groupby("target"):
        ref = grp.set_index("model").rmse
        t.loc[grp.index, "rmse_reduction_vs_linear_pct"] = 100 * (1 - grp.rmse / ref["Linear regression"])
        t.loc[grp.index, "rmse_reduction_vs_persistence_pct"] = 100 * (1 - grp.rmse / ref["Persistence"])
    cv = pd.concat([pd.read_csv(res / "processed" / f) for f in ("cv_lstm.csv", "cv_gbr.csv")])
    cvs = cv.groupby("model").agg(cv_rmse_mean=("rmse", "mean"), cv_rmse_std=("rmse", "std"),
                                  cv_mae_mean=("mae", "mean"), cv_mae_std=("mae", "std"))
    t = t.join(cvs, on="model")
    t.round(4).to_csv(res / "tables" / "predictor_metrics.csv", index=False)
    main_models = t[t.model.isin(["LSTM", "GBR"])]
    md = ["# Predictor metrics (held-out 20 % test splits)", "",
          "Accuracy = 100·(1 − Σ|e|/Σ|y|) (our definition, A-16). RMSE reductions are relative to the named baseline on the same test rows.", "",
          md_table(t.round(4)), "",
          f"Hybrid summary (mean over the two targets of the paper's model pair LSTM + GBR): accuracy {main_models.accuracy_pct.mean():.2f} %, "
          f"RMSE reduction vs. linear regression {main_models.rmse_reduction_vs_linear_pct.mean():.2f} % "
          f"(paper claims 95.6 % and 18.3 %)."]
    (res / "tables" / "predictor_metrics.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(t[["target", "model", "rmse", "mae", "accuracy_pct", "rmse_reduction_vs_linear_pct", "rmse_reduction_vs_persistence_pct"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
