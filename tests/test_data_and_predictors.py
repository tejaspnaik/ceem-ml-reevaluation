"""Phase 3/4 checks: schemas, missing values, chronological split, no future leakage, scaler consistency,
predictor output shapes, reproducible training, hand-checkable metric/helper cases."""
import numpy as np
import pandas as pd
import pytest
import torch
from conftest import need

import common
from common import history_window, load_config, split_hour, train_windows, vm_sizes

CFG = load_config()
SPLIT_S = split_hour(CFG) * 3600


def test_vm_sizes_hand_cases():
    vcpus, ram = vm_sizes([0.4, 0.4, 3.0, 9.0], [1.6, 3.0, 1.0, 1.0], CFG["workload"]["vm_types"])
    assert vcpus.tolist() == [1, 2, 4, 0] and ram.tolist() == [2048, 4096, 8192, 0]


def test_history_window_pads_and_never_looks_ahead():
    u = np.array([0.1, 0.2, 0.3, 0.4])
    assert history_window(u, 2, 3).tolist() == [0.1, 0.1, 0.2]
    assert history_window(u, 4, 3).tolist() == [0.2, 0.3, 0.4]
    changed = u.copy()
    changed[2:] = 9.0                         # future values must not change the window for r = 2
    assert history_window(changed, 2, 3).tolist() == history_window(u, 2, 3).tolist()


def test_accuracy_and_error_metrics_hand_example():
    from evaluate_predictors import scores
    s = scores(np.array([1.0, 2.0, 3.0, 4.0]), np.array([1.0, 2.0, 3.0, 6.0]))
    assert s["rmse"] == pytest.approx(1.0) and s["mae"] == pytest.approx(0.5)
    assert s["accuracy_pct"] == pytest.approx(80.0)        # 100 * (1 - 2/10)


def test_fetch_carbon_rows_to_pipeline_format():
    from fetch_carbon import to_frame
    ci = [{"zone": "DE", "datetime": "2019-05-02T04:00:00.000Z", "carbonIntensity": 300, "isEstimated": False, "emissionFactorType": "lifecycle"},
          {"zone": "DE", "datetime": "2019-05-02T03:00:00.000Z", "carbonIntensity": 365, "isEstimated": True, "emissionFactorType": "lifecycle"}]
    df = to_frame(ci, [{"datetime": "2019-05-02T03:00:00.000Z", "renewablePercentage": 50}])
    assert list(df.columns[:3]) == ["timestamp", "carbon_intensity", "renewable_pct"]      # what step_carbon reads
    assert df.carbon_intensity.tolist() == [365, 300] and df.renewable_pct.iloc[0] == 50 and np.isnan(df.renewable_pct.iloc[1])


def test_carbon_schema_and_alignment():
    (f,) = need("data/processed/carbon_hourly.csv")
    c = pd.read_csv(f)
    hours, zones = CFG["replication"]["time"]["hours_total"], CFG["workload"]["carbon"]["zones"]
    assert len(c) == hours * len(zones) and not c.isna().any().any() and (c.ci > 0).all()
    for _, g in c.groupby("zone"):
        assert g.hour.tolist() == list(range(hours))
        ts = pd.to_datetime(g.timestamp_utc)
        assert (ts.diff().dropna() == pd.Timedelta(hours=1)).all()
    assert c.timestamp_utc.iloc[0] == "2026-09-05T03:00:00Z"


def test_google_pool_schema_and_usage_consistency():
    tf, uf = need("data/processed/google_tasks.csv", "data/processed/usage.csv")
    t, u = pd.read_csv(tf), pd.read_csv(uf)
    g = CFG["workload"]["google"]
    assert t.duration_s.between(g["min_duration_s"], g["max_duration_s"]).all()
    assert set(t.vcpus) <= {v["vcpus"] for v in CFG["workload"]["vm_types"]}
    assert set(t.window) == set(common.test_windows(CFG) + train_windows(CFG))
    for w, grp in t.groupby("window"):
        assert sorted(grp["rank"]) == list(range(g["pool_tasks_per_window"]))
        assert ((grp.arrival_s >= w * 3600) & (grp.arrival_s < (w + 1) * 3600)).all()
    assert not u.isna().any().any() and u.u.between(CFG["workload"]["util_floor"], 1).all()
    steps = u.groupby("task_id").r.agg(["count", "max"])
    merged = t.set_index("task_id").join(steps)
    assert (merged["count"] == merged.n_steps).all() and (merged["max"] == merged.n_steps - 1).all()


def test_ml_samples_split_and_no_leakage():
    sf, uf = need("data/processed/ml_workload_samples.csv", "data/processed/usage.csv")
    s, u = pd.read_csv(sf), pd.read_csv(uf)
    d = CFG["predictors"]["dataset"]
    assert len(s) == d["total_samples"]
    assert (s.split == "train").sum() == d["train_samples"] and (s.split == "test").sum() == d["test_samples"]
    assert (s[s.split == "train"].t_s < SPLIT_S).all() and (s[s.split == "test"].t_s >= SPLIT_S).all()
    seq = CFG["predictors"]["lstm"]["seq_len"]
    series = {k: v.u.to_numpy() for k, v in u[u.task_id.isin(s.task_id.sample(200, random_state=0))].groupby("task_id")}
    for row in s[s.task_id.isin(series)].itertuples():
        x = np.array([getattr(row, f"x{j}") for j in range(seq)])
        assert np.allclose(x, history_window(series[row.task_id], row.r, seq), atol=1e-6)
        assert row.y == pytest.approx(series[row.task_id][row.r], abs=1e-6)


def test_lstm_scaler_saved_and_output_shape():
    need("models/lstm.pt", "models/lstm_meta.json", "data/processed/ml_workload_samples.csv")
    import json
    from common import ROOT
    from evaluate_predictors import load_lstm
    from train_lstm import predict
    model, seq = load_lstm(ROOT / "models")
    meta = json.loads((ROOT / "models/lstm_meta.json").read_text())
    s = pd.read_csv(ROOT / "data/processed/ml_workload_samples.csv")
    train = s[s.split == "train"].sort_values("t_s", kind="stable")
    x = train[[f"x{j}" for j in range(seq)]].to_numpy()
    fit_part = x[: len(x) - int(len(x) * CFG["predictors"]["lstm"]["val_fraction"])]
    assert float(model.mu) == pytest.approx(fit_part.mean(), rel=1e-5) == pytest.approx(meta["scaler"]["mu"], rel=1e-6)
    assert float(model.sd) == pytest.approx(fit_part.std(ddof=1), rel=1e-4)
    assert predict(model, x[:37]).shape == (37,)


def test_lstm_training_is_reproducible():
    from train_lstm import fit, predict
    rng = np.random.default_rng(0)
    x = rng.random((300, 12))
    y = x[:, -1] * 0.5 + 0.1
    p = dict(CFG["predictors"]["lstm"], max_epochs=3)
    a, _ = fit(x, y, p, seed=7)
    b, _ = fit(x, y, p, seed=7)
    assert np.array_equal(predict(a, x), predict(b, x))


def test_usage_forecasts_use_only_past_values():
    ff, mf = need("data/predictions/usage_forecasts.csv", "models/lstm.pt")
    from common import ROOT
    from evaluate_predictors import load_lstm
    from train_lstm import predict
    import json
    f = pd.read_csv(ff)
    model, seq = load_lstm(ROOT / "models")
    prior = json.loads((ROOT / "data/predictions/prior.json").read_text())["u_prior"]
    assert (f[f.r == 0].u_hat.round(6) == round(prior, 6)).all()
    tid = f[f.r >= 5].task_id.iloc[0]
    u = f[f.task_id == tid].sort_values("r")
    series = u.u.to_numpy()
    for r in range(1, len(series)):
        truncated = series[:r]                   # forecast recomputed without any value at or after r
        expected = predict(model, history_window(truncated, r, seq)[None, :]).clip(CFG["workload"]["util_floor"], 1)[0]
        assert u.u_hat.iloc[r] == pytest.approx(expected, abs=2e-6)


def test_carbon_forecasts_aligned_and_causal():
    ff, cf = need("data/predictions/carbon_forecasts.csv", "data/processed/carbon_hourly.csv")
    from train_gbr import features
    f, c = pd.read_csv(ff), pd.read_csv(cf)
    m = f.merge(c, on=["hour", "zone"])
    assert np.allclose(m.ci_obs, m.ci)
    assert ((f.split == "test") == (f.hour + 1 >= split_hour(CFG))).all()
    perturbed = c.copy()
    perturbed.loc[perturbed.hour == 600, "ci"] += 500     # changing hour 600 may not alter any feature at hour 599
    a = features(c, CFG["predictors"]["gbr"]).drop(columns="target")
    b = features(perturbed, CFG["predictors"]["gbr"]).drop(columns="target")
    assert a[a.hour <= 599].equals(b[b.hour <= 599])


def test_synthetic_workload_bounds():
    tf, uf = need("data/processed/synthetic_tasks.csv", "data/processed/synthetic_usage.csv")
    t, u = pd.read_csv(tf), pd.read_csv(uf)
    s = CFG["workload"]["synthetic"]
    assert len(t) == s["tasks_per_seed"] * len(CFG["replication"]["experiment"]["seeds"])
    assert t.duration_s.between(s["min_duration_s"], s["max_duration_s"]).all()
    assert ((t.arrival_s >= t.window * 3600) & (t.arrival_s < (t.window + 1) * 3600)).all()
    assert u.u.between(CFG["workload"]["util_floor"], 1).all()
