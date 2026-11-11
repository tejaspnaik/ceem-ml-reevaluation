"""Google 2019 study: axis alignment of the cell series, the per-VM utilisation generator (A-64, A-66) and the
google2019 profile that reruns the whole pipeline on 2019 per-task data (A-68)."""
import numpy as np
from conftest import need

import common
import google2019


def test_profile_overlays_only_its_keys(monkeypatch):
    base = common.load_config()["replication"]
    monkeypatch.setenv("CEEM_PROFILE", "google2019")
    over = common.load_config()["replication"]
    assert base["trace"] == 2011 and over["trace"] == 2019
    assert over["paths"]["results"] == "results/2019" and over["paths"]["raw_carbon"] == base["paths"]["raw_carbon"]
    assert over["experiment"]["sources"] == ["google"] and over["experiment"]["seeds"] == base["experiment"]["seeds"]


def test_cell_series_aligned_to_axis_hour_zero():
    need("data/raw/google2019/2019.csv")
    c = google2019.cell_series()
    assert len(c) == 696 and ((c > 0) & (c < 1)).all()
    assert abs(c[0] - 0.45660591699393743) < 1e-12        # row 2019-05-02 03:00 UTC = axis hour 0 (03:00 UTC)


def test_vm_series_tracks_cell_level_and_keeps_vm_rank():
    s, rng = google2019.CFG["workload"]["synthetic"], np.random.default_rng(0)
    level = np.r_[np.full(12, 0.4), np.full(12, 0.7)]       # cell level steps up after one hour
    u = np.array([google2019.vm_series(level, rng, s, 0.005) for _ in range(4000)])
    assert u.min() >= 0.005 and u.max() <= 1.0
    assert abs(u[:, :12].mean() - 0.4) < 0.015 and abs(u[:, 12:].mean() - 0.7) < 0.015
    assert np.corrcoef(u[:, :12].mean(1), u[:, 12:].mean(1))[0, 1] > 0.8   # a busy VM stays busy
