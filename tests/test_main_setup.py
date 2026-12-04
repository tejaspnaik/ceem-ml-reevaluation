"""Main setup (profile `main`, A-73..A-77): profile overlay of other config files, job flexibility labels,
k-hour-ahead carbon features, the zone carbon data, and the greedy-vs-MILP check."""
import numpy as np
import pandas as pd
from conftest import need

import common


def test_main_profile_overlays_hosts_workload_scheduling(monkeypatch):
    base = common.load_config()
    monkeypatch.setenv("CEEM_PROFILE", "main")
    over = common.load_config()
    assert over["hosts"]["zones"] == over["workload"]["carbon"]["zones"] != base["hosts"]["zones"]
    assert over["hosts"]["types"] == base["hosts"]["types"]                       # other keys untouched
    assert over["scheduling"]["ceem_ml"]["temporal_shift"] and not base["scheduling"]["ceem_ml"]["temporal_shift"]
    assert over["scheduling"]["ceem_ml"]["alpha0"] == base["scheduling"]["ceem_ml"]["alpha0"]
    assert over["predictors"]["gbr"]["horizons"] == 24 and base["predictors"]["gbr"]["horizons"] == 1
    assert "hosts" not in over["replication"] and over["replication"]["paths"]["results"] == "results/main"


def test_flexibility_label(monkeypatch):
    import run_experiments as rx
    t = pd.DataFrame({"priority": [0, 115, 115, 116, 200], "sched_class": [0, 1, 2, 0, 0]})
    monkeypatch.setitem(rx.CFG["replication"], "trace", 2019)
    assert list(rx.flexible(t)) == [1, 1, 0, 0, 0]
    monkeypatch.setitem(rx.CFG["replication"], "trace", 2011)                     # 2011 priorities are another scale
    assert list(rx.flexible(t)) == [0] * 5
    assert list(rx.flexible(t.drop(columns="priority"))) == [0] * 5            # synthetic tasks: no tier


def test_rightsized_vm_memory_covers_the_request_and_never_grows():
    import run_experiments as rx
    gb = np.array([0.02, 0.4, 1.0, 1.01, 3.2, 5.0])                                # requests, as a share of 64 GB
    t = pd.DataFrame({"mem_req": gb / 64, "ram_mb": [2048, 2048, 2048, 2048, 4096, 8192]})
    r = rx.rightsized(t, 1)
    assert list(r) == [1024, 1024, 1024, 2048, 4096, 5120]
    assert (r >= gb * 1024).all() and (r <= t.ram_mb).all()


def test_rightsized_profile_is_main_with_smaller_vms(monkeypatch):
    monkeypatch.setenv("CEEM_PROFILE", "main")
    main = common.load_config()
    monkeypatch.setenv("CEEM_PROFILE", "rightsized")
    fit = common.load_config()
    assert main["workload"].pop("rightsize_ram_gb") == 0 and fit["workload"].pop("rightsize_ram_gb") == 1
    assert all(main[k] == fit[k] for k in ("hosts", "workload", "scheduling", "predictors"))
    assert fit["replication"]["paths"]["results"] == "results/rightsized"          # main's stored runs stay untouched


def test_k_hour_features_use_only_the_past():
    from train_gbr import features
    hours = np.arange(72)
    c = pd.DataFrame({"hour": hours, "zone": "Z", "ci": 100.0 + hours, "renewable_pct": 50.0,
                      "timestamp_utc": pd.date_range("2019-05-02T03:00Z", periods=72, freq="h").strftime("%Y-%m-%dT%H:%M:%SZ")})
    g = common.load_config()["predictors"]["gbr"]
    for k in (1, 6, 24):
        f = features(c, g, k).dropna()
        assert (f.target == 100 + f.hour + k).all() and (f.ci_lag0 == 100 + f.hour).all()
        hod = (3 + f.hour + k) % 24
        assert np.allclose(f.hod_sin, np.sin(2 * np.pi * hod / 24))
        same = features(c, g, 1).dropna().drop(columns=["target", "hod_sin", "hod_cos"])
        assert f.drop(columns=["target", "hod_sin", "hod_cos"]).reset_index(drop=True).equals(
            same[same.hour.isin(f.hour)].reset_index(drop=True))                # only target and its hour of day move


def test_main_zone_data_is_measured_and_complete(monkeypatch):
    monkeypatch.setenv("CEEM_PROFILE", "main")
    cfg = common.load_config()
    for z in cfg["hosts"]["zones"]:
        (f,) = need(f"{cfg['replication']['paths']['raw_carbon']}/{z}.csv")
        d = pd.read_csv(f)
        assert len(d) == cfg["replication"]["time"]["hours_total"] and d.carbon_intensity.notna().all()
        assert d.is_estimated.mean() <= 0.05, z                                   # A-73: measured zones only
        assert pd.Timestamp(d.timestamp.iloc[0]) == pd.Timestamp(cfg["replication"]["carbon_origin_utc"])


def test_milp_never_worse_than_greedy_on_a_small_instance():
    import milp_check as mc
    H = mc.hosts_frame().iloc[[0, 2, 4, 6, 8, 12]].reset_index(drop=True)      # 6 hosts, several zones and types
    ci = np.array([30.0, 30.0, 200.0, 200.0, 300.0, 450.0])
    V = pd.DataFrame({"vcpus": [1, 2, 1, 4, 1, 2, 1], "ram": [2048, 4096, 2048, 8192, 16384, 4096, 8192],
                      "d": [100.0, 300.0, 50.0, 800.0, 200.0, 150.0, 90.0]})     # loads far below U_min: risk = 0, cuts exact
    p = mc.params()
    g = mc.greedy(V, H, ci, p)
    m, res, _ = mc.solve_milp(V, H, ci, p, 30)
    fg, fm = mc.objective(g, V, H, ci, p), mc.objective(m, V, H, ci, p)
    assert fm <= fg + 1e-9 and abs(fm - res.fun) < 1e-6
    for a in (g, m):                                                           # both feasible
        ram = np.bincount(a, weights=V.ram, minlength=len(H))
        assert (ram <= H.ram.to_numpy()).all()
