"""Eq. 1 — LSTM workload forecaster: next-window VM CPU utilisation from the previous 12 windows (A-10, A-11).

Trains only on the 8,000 `train` rows of data/processed/ml_workload_samples.csv:
  * 5-fold expanding-window cross-validation (A-13)  -> results/processed/cv_lstm.csv
  * final model on the whole training split           -> models/lstm.pt, models/lstm_history.csv, models/lstm_meta.json
The 2,000 `test` rows are not touched here (see evaluate_predictors.py).

Usage: python ml/train_lstm.py [--epochs N]   (--epochs overrides predictors.yaml, for smoke tests)
"""
import argparse
import json
import time

import numpy as np
import pandas as pd
import torch
from sklearn.model_selection import TimeSeriesSplit

from common import load_config, path


class WorkloadLSTM(torch.nn.Module):
    def __init__(self, hidden, layers, mu=0.0, sd=1.0):
        super().__init__()
        self.lstm = torch.nn.LSTM(1, hidden, layers, batch_first=True)
        self.head = torch.nn.Linear(hidden, 1)
        self.register_buffer("mu", torch.tensor(mu))     # scaler is part of the saved model, so prediction
        self.register_buffer("sd", torch.tensor(sd))     # always uses the training statistics

    def forward(self, x):
        """x: (batch, seq) raw utilisation -> (batch,) raw utilisation forecast."""
        z = (x - self.mu) / self.sd
        return self.head(self.lstm(z.unsqueeze(-1))[0][:, -1]).squeeze(-1) * self.sd + self.mu


def fit(x, y, p, seed, epochs=None):
    """Adam/MSE training with early stopping on the chronologically last `val_fraction` of (x, y)."""
    torch.manual_seed(seed)
    n_val = max(1, int(len(x) * p["val_fraction"]))
    xt, yt, xv, yv = (torch.tensor(a, dtype=torch.float32) for a in (x[:-n_val], y[:-n_val], x[-n_val:], y[-n_val:]))
    model = WorkloadLSTM(p["hidden"], p["layers"], float(xt.mean()), float(xt.std()))
    opt = torch.optim.Adam(model.parameters(), lr=p["lr"])
    gen = torch.Generator().manual_seed(seed)
    best, best_state, wait, hist = np.inf, None, 0, []
    for epoch in range(epochs or p["max_epochs"]):
        model.train()
        for idx in torch.randperm(len(xt), generator=gen).split(p["batch_size"]):
            opt.zero_grad()
            loss = torch.mean((model(xt[idx]) - yt[idx]) ** 2)
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            tr = float(torch.mean((model(xt) - yt) ** 2))
            va = float(torch.mean((model(xv) - yv) ** 2))
        hist.append({"epoch": epoch + 1, "train_mse": tr, "val_mse": va})
        if va < best - 1e-9:
            best, best_state, wait = va, {k: v.clone() for k, v in model.state_dict().items()}, 0
        else:
            wait += 1
            if wait >= p["patience"]:
                break
    model.load_state_dict(best_state)
    model.eval()
    return model, pd.DataFrame(hist)


def predict(model, x):
    with torch.no_grad():
        return np.concatenate([model(torch.tensor(b, dtype=torch.float32)).numpy() for b in np.array_split(x, max(1, len(x) // 4096))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int)
    args = ap.parse_args()
    cfg = load_config()
    p, seq = cfg["predictors"]["lstm"], cfg["predictors"]["lstm"]["seq_len"]
    torch.use_deterministic_algorithms(True)
    df = pd.read_csv(path(cfg, "processed") / "ml_workload_samples.csv")
    train = df[df.split == "train"].sort_values("t_s", kind="stable")
    x, y = train[[f"x{j}" for j in range(seq)]].to_numpy(), train.y.to_numpy()

    cv = []
    for fold, (tr, va) in enumerate(TimeSeriesSplit(cfg["predictors"]["dataset"]["cv_folds"]).split(x)):
        model, hist = fit(x[tr], y[tr], p, p["seed"] + fold, args.epochs)
        e = predict(model, x[va]) - y[va]
        cv.append({"model": "LSTM", "fold": fold + 1, "n_train": len(tr), "n_val": len(va),
                   "rmse": float(np.sqrt(np.mean(e ** 2))), "mae": float(np.mean(np.abs(e))), "epochs": len(hist)})
        print(f"fold {fold + 1}: rmse={cv[-1]['rmse']:.4f} mae={cv[-1]['mae']:.4f} epochs={len(hist)}", flush=True)
    out = path(cfg, "results") / "processed"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(cv).to_csv(out / "cv_lstm.csv", index=False)

    t0 = time.time()
    model, hist = fit(x, y, p, p["seed"], args.epochs)
    models = path(cfg, "models")
    models.mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": model.state_dict(), "hidden": p["hidden"], "layers": p["layers"], "seq_len": seq},
               models / "lstm.pt")
    hist.to_csv(models / "lstm_history.csv", index=False)
    (models / "lstm_meta.json").write_text(json.dumps({
        "config": p, "epochs_override": args.epochs, "epochs_run": len(hist), "best_val_mse": float(hist.val_mse.min()),
        "n_train": len(x), "scaler": {"mu": float(model.mu), "sd": float(model.sd)}, "train_seconds": time.time() - t0,
        "torch": torch.__version__, "seed": p["seed"]}, indent=2))
    print(f"saved {models / 'lstm.pt'} after {len(hist)} epochs (best val MSE {hist.val_mse.min():.5f})")


if __name__ == "__main__":
    main()
