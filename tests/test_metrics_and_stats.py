"""Phase 9/11 checks: statistics and improvement formulas on hand-checkable inputs, result completeness, and that the
simulator is deterministic for a given run configuration."""
import json
import subprocess

import numpy as np
import pandas as pd
import pytest
from conftest import ROOT, need
from scipy import stats

from evaluate_results import holm, improvement, paired_test


def test_holm_hand_example():
    # sorted p 0.01, 0.03, 0.04 times 3, 2, 1 = 0.03, 0.06, 0.04 -> running max 0.03, 0.06, 0.06
    assert np.allclose(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    assert np.isnan(holm([0.2, np.nan])[1]) and holm([0.2, np.nan])[0] == pytest.approx(0.2)


def test_paired_test_hand_example():
    r = paired_test([1, 2, 3, 4])
    sd = np.std([1, 2, 3, 4], ddof=1)
    assert r["mean_diff"] == 2.5 and r["sd_diff"] == pytest.approx(sd)
    assert r["t"] == pytest.approx(2.5 / (sd / 2))
    assert r["p_t"] == pytest.approx(2 * stats.t.sf(2.5 / (sd / 2), 3))
    half = stats.t.ppf(0.975, 3) * sd / 2
    assert (r["ci95_low"], r["ci95_high"]) == pytest.approx((2.5 - half, 2.5 + half))
    assert r["cohens_dz"] == pytest.approx(2.5 / sd)
    assert r["p_wilcoxon"] == pytest.approx(0.125)          # exact: all 4 differences positive -> 2/16
    zero = paired_test([0, 0, 0])
    assert np.isnan(zero["p_t"]) and np.isnan(zero["p_wilcoxon"])


def test_improvement_formulas():
    assert improvement("energy_kwh", 10, 7) == pytest.approx(30)          # (10 - 7) / 10
    assert improvement("sla_violation_pct", 4, 5) == pytest.approx(-25)   # worse -> negative
    assert improvement("avg_util_active", 0.4, 0.5) == pytest.approx(25)  # relative, not percentage points


def test_main_matrix_complete_and_consistent():
    (f,) = need("results/raw/runs.csv")
    runs = pd.read_csv(f)
    main = runs[runs.config_id == "main"]
    if main.empty:
        pytest.skip("main matrix not run yet")
    assert len(main) == 400 and (main.status == "ok").all()
    assert (main.tasks_unfinished == 0).all() and not main.capped.any()
    assert (main.energy_kwh > 0).all() and (main.carbon_kg > 0).all()
    assert main.sla_violation_rate.between(0, 1).all() and main.avg_util_active.between(0, 1).all()
    assert main.groupby(["source", "n_tasks", "seed"]).algorithm.nunique().eq(4).all()   # every pair complete
    # energy is the sum of the per-zone energies
    zones = [c for c in main if c.startswith("energy_kwh_")]
    assert np.allclose(main[zones].sum(axis=1), main.energy_kwh, rtol=1e-6)


@pytest.mark.parametrize("run_id", ["main__google__N1000__s9__RLS", "main__google__N1000__s9__CEEM_ML"])
def test_simulator_is_deterministic(tmp_path, run_id):
    """Heavy runs with several overloaded hosts per tick and RL draws: two fresh JVMs and the stored result agree."""
    (props,) = need(f"results/raw/runs/{run_id}/run.properties")
    stored = json.loads((props.parent / "summary.json").read_text())
    out = []
    for k in range(2):
        d = tmp_path / f"r{k}"
        p = tmp_path / f"r{k}.properties"
        p.write_text("\n".join(l for l in props.read_text().splitlines() if not l.startswith("output_dir="))
                     + f"\noutput_dir={d.as_posix()}\n")
        subprocess.run(["java", "-jar", str(ROOT / "simulator/target/ceem-sim.jar"), str(p)], check=True, capture_output=True)
        out.append(json.loads((d / "summary.json").read_text()))
    for key in ("energy_kwh", "carbon_kg", "sla_violations", "migrations", "avg_util_active"):
        assert out[0][key] == out[1][key] == stored[key], key
