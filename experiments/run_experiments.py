"""Phase 8 experiment runner: builds scenarios, writes one run.properties per run, runs the CloudSim simulator.

Plans
  train-rls    Q-learning on 40 training-period Google windows -> models/rls_qtable.csv (A-62)
  main         fixed-configuration replication: sources x N x seeds x {CEEM_ML, EAH, SVC, RLS} (A-41..A-43)
  sensitivity  supplementary one-factor studies from configs/replication.yaml:sensitivity
  demo         Google, N=100, seed 0, all algorithms, with decisions.log (readable scheduling logs)
  smoke        tiny end-to-end check: N=100, seed 0, both sources, all algorithms
  google2019   main matrix on the 2019-calibrated workload (ml/google2019.py; supplementary, A-64..A-67)
  all          train-rls (if needed) + main + sensitivity

Every run writes results/raw/runs/<run_id>/{run.properties, summary.json, tasks.csv, intervals.csv}; afterwards
results/raw/runs.csv is rebuilt from all summary.json files (one row per run, nothing averaged). Completed runs are
skipped; failed runs keep their error and are retried with --rerun-failed.

Usage: python experiments/run_experiments.py --plan main [--workers 6] [--rerun-failed]
"""
import argparse
import json
import platform
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ml"))
from common import ROOT, load_config, path, test_windows, train_windows  # noqa: E402

CFG = load_config()
E = CFG["replication"]["experiment"]
RUNS = path(CFG, "results") / "raw" / "runs"
SCEN = path(CFG, "processed") / "scenarios"
JAR = ROOT / CFG["replication"]["paths"]["simulator_jar"]
QTABLE = path(CFG, "models") / "rls_qtable.csv"
PREFIX = {"synthetic": "syn", "google2019": "g19"}   # task_id prefix of the per-seed Poisson sources


# ---------------------------------------------------------------- scenarios
_cache = {}


def _load(name):
    if name not in _cache:
        if name == "forecasts":
            p = path(CFG, "predictions")
            f = pd.concat([pd.read_csv(x) for x in (p / "usage_forecasts.csv", p / "google2019_forecasts.csv") if x.exists()])
            _cache[name] = {k: (g.u.to_numpy(), g.u_hat.to_numpy()) for k, g in f.groupby("task_id", sort=False)}
        else:
            _cache[name] = pd.read_csv(path(CFG, "processed") / f"{name}.csv")
    return _cache[name]


def scenario(source, n, window, seed, t_arr_h=1.0):
    """Scenario CSV for the simulator; Google: first n ranks of the window's pool (real offsets), synthetic: first n
    tasks of the seed's Poisson realisation with arrivals spread over t_arr_h hours (A-41, A-45)."""
    step = CFG["workload"]["rightsize_ram_gb"] if source == "google" else 0
    name = f"{source}_w{window}_N{n}" + (f"_s{seed}_T{t_arr_h:g}" if source in PREFIX else "") + (f"_fit{step:g}" if step else "")
    f = SCEN / f"{name}.csv"
    if f.exists():
        return f
    if source == "google":
        t = _load("google_tasks")
        t = t[(t.window == window) & (t["rank"] < n)].copy()
        t["rel"] = t.arrival_s - window * 3600
        if step:
            t["ram_mb"] = rightsized(t, step)
    else:
        t = _load(f"{source}_tasks")
        t = t[(t.task_id.str.startswith(f"{PREFIX[source]}{seed}-")) & (t["rank"] < n)].copy()
        assert (t.window == window).all(), f"{source} seed/window mismatch"
        t["rel"] = t.arrival_frac * t_arr_h * 3600
    assert len(t) == n, f"{name}: only {len(t)} tasks available"
    t["flex"] = flexible(t)
    fc = _load("forecasts")
    j = lambda a: ";".join(f"{x:.6g}" for x in a)
    rows = [f"{r.task_id},{r.rel:.6f},{r.duration_s:.6f},{r.vcpus},{r.ram_mb},{j(fc[r.task_id][0])},{j(fc[r.task_id][1])},{r.flex}"
            for r in t.sort_values("rel").itertuples()]
    SCEN.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text("task_id,arrival_s,duration_s,vcpus,ram_mb,u,u_hat,flex\n" + "\n".join(rows) + "\n")
    tmp.replace(f)
    return f


def rightsized(t, step):
    """VM memory = the job's own request rounded up to a multiple of `step` GB, never above its catalog VM (A-88)."""
    need = np.ceil(t.mem_req * CFG["workload"]["google"]["scale"]["mem_gb"] / step - 1e-9).clip(lower=1) * step * 1024
    return np.minimum(t.ram_mb, need).astype(int)


def flexible(t):
    """1 = delay-tolerant (free / best-effort-batch tier, low scheduling class), else 0; tasks without a tier
    (synthetic) and 2011 tasks (other priority scale) are latency-sensitive (A-74)."""
    r = CFG["workload"]["flexibility"]
    if "priority" not in t or CFG["replication"]["trace"] != 2019:
        return np.zeros(len(t), int)
    return ((t.priority <= r["max_priority"]) & (t.sched_class <= r["max_sched_class"])).astype(int).to_numpy()


# ---------------------------------------------------------------- run configuration
def base_properties():
    h, s, w = CFG["hosts"], CFG["scheduling"], CFG["workload"]
    totals = {t: c * len(h["zones"]) for t, c in h["hosts_per_zone"].items()}
    tasks = _load("google_tasks")
    p = {
        "interval_s": s["interval_s"], "run_cap_s": E["run_cap_h"] * 3600, "vm_mips": w["vm_mips_per_vcpu"],
        "vm_bw": h["vm_bw_mbps"] * 1000, "vm_size_mb": h["vm_image_gb"] * 1000,
        "prior_u": json.loads((path(CFG, "predictions") / "prior.json").read_text())["u_prior"],
        "prior_duration_s": float(tasks.duration_s[tasks.window.isin(train_windows(CFG))].mean()),     # CAPS (A-87)
        "deadline_factor": s["sla"]["deadline_factor"], "sla_delta": s["sla"]["delta"],
        "zones": ",".join(h["zones"]), "host_types": ",".join(h["types"]), "host_bw": h["bw_mbps"] * 1000,
        "host_storage_mb": h["storage_gb"] * 1000, "p_sleep": h["sleep_power_w"], "sleep_empty": "true",
        "u_min": s["u_min"], "u_max": s["u_max"], "cpu_ratio": s["cpu_allocation_ratio"], "ram_ratio": s["ram_allocation_ratio"],
        "p_ref": s["ceem_ml"]["p_ref_w"], "ceem.alpha0": s["ceem_ml"]["alpha0"], "ceem.beta0": s["ceem_ml"]["beta0"],
        "ceem.gamma0": s["ceem_ml"]["gamma0"], "ceem.lambda": s["ceem_ml"]["lambda"],
        "ceem.adaptive": str(s["ceem_ml"]["adaptive_weights"]).lower(), "ceem.dvfs_rule": s["ceem_ml"]["dvfs_rule"],
        "ceem.temporal_shift": str(s["ceem_ml"]["temporal_shift"]).lower(), "ceem.shift_min_gain": s["ceem_ml"]["shift_min_gain"],
        "caps.energy_weight": s["caps"]["energy_weight"], "caps.slack_share": s["caps"]["slack_share"],
        "lr.window": s["lr"]["window"], "lr.safety": s["lr"]["safety"],
        "ceem.sigma_u": float(np.sqrt(json.loads((path(CFG, "models") / "lstm_meta.json").read_text())["best_val_mse"])),
        "ceem.sigma_prior": json.loads((path(CFG, "predictions") / "prior.json").read_text())["u_prior_std"],
        "ceem.risk_model": s["ceem_ml"]["risk_model"],
        "ceem.residual_file": (path(CFG, "predictions") / "residual_quantiles.csv").as_posix(),
        "rls.lr": s["rls"]["learning_rate"], "rls.discount": s["rls"]["discount"], "rls.epsilon": s["rls"]["epsilon_eval"],
        "rls.epsilon_start": s["rls"]["epsilon_start"], "rls.epsilon_end": s["rls"]["epsilon_end"],
        "rls.w_energy": s["rls"]["reward_weights"][0], "rls.w_carbon": s["rls"]["reward_weights"][1],
        "rls.w_risk": s["rls"]["reward_weights"][2],
        "carbon_file": (path(CFG, "predictions") / "carbon_forecasts.csv").as_posix(), "qtable_in": QTABLE.as_posix(),
    }
    for t, spec in h["types"].items():
        p |= {f"host.{t}.cores": spec["cores"], f"host.{t}.mips": spec["mips_per_core"], f"host.{t}.ram_mb": spec["ram_gb"] * 1024,
              f"host.{t}.p_idle": spec["p_idle_w"], f"host.{t}.p_max": spec["p_max_w"], f"host.{t}.per_zone": totals[t] // len(h["zones"])}
    p |= dvfs(s["dvfs_levels"])
    return p, totals


def dvfs(key):
    levels = CFG["hosts"]["dvfs"][key]
    return {"dvfs_f": ",".join(str(f) for f, _ in levels), "dvfs_v": ",".join(str(v) for _, v in levels)}


def zones_override(zones, totals):
    """Same 100 hosts spread evenly over another zone list (carbon-variation study)."""
    out = {"zones": ",".join(zones)}
    for t, c in totals.items():
        assert c % len(zones) == 0, "host counts must divide evenly over zones"
        out[f"host.{t}.per_zone"] = c // len(zones)
    return out


def make_run(config_id, source, n, seed, alg, window, t_arr=1.0, overrides=None, study=None, value=None, log=False):
    run_id = f"{config_id}__{source}__N{n}__s{seed}__{alg}"
    return {"run_id": run_id, "config_id": config_id, "source": source, "n_tasks": n, "seed": seed, "algorithm": alg,
            "window": window, "t_arr": t_arr, "overrides": overrides or {}, "study": study or "", "value": value,
            "log": log}


# ---------------------------------------------------------------- plans
def plan_main():
    return [make_run("main", src, n, seed, alg, test_windows(CFG)[seed])
            for src in E["sources"] for n in E["task_counts"] for seed in E["seeds"] for alg in E["algorithms"]]


def plan_sensitivity():
    sens = CFG["replication"]["sensitivity"]
    _, totals = base_properties()
    n, runs = sens["task_count"], []
    for study, spec in sens["studies"].items():
        for value in spec["values"]:
            t_arr, ov, src = 1.0, {}, spec.get("source", "google")
            if study == "arrival_intensity":
                t_arr = value
            elif study == "thresholds":
                ov = {"u_min": value[0], "u_max": value[1]}
            elif study == "dvfs_levels":
                ov = dvfs(value)
            elif study == "dvfs_rule":
                ov = {"ceem.dvfs_rule": value}
            elif study == "carbon_variation":
                ov = zones_override(value, totals)
            elif study == "weights":
                ov = {"ceem.alpha0": value[0], "ceem.beta0": value[1], "ceem.gamma0": value[2], "ceem.adaptive": str(value[3]).lower()}
            elif study == "deadline_factor":
                ov = {"deadline_factor": value}
            elif study == "sleep_power":
                ov = {"p_sleep": value}
            elif study == "clean_capacity":                            # [zone, share of its hosts kept] (A-80)
                ov = {f"host.{t}.per_zone.{value[0]}": round(c // len(CFG["hosts"]["zones"]) * value[1]) for t, c in totals.items()}
            elif study in ("temporal_shift", "shift_time_of_day"):     # [rho, shift, zones(, carbon offset h)]
                ov = {"deadline_factor": value[0], "ceem.temporal_shift": str(value[1]).lower()}
                ov |= zones_override([value[2]], totals) if value[2] != "all" else {}
                ov |= {"carbon_offset_h": value[3]} if len(value) > 3 else {}
            label = "-".join(map(str, value)) if isinstance(value, list) else str(value)
            for seed in sens["seeds"]:
                for alg in spec["algorithms"]:
                    runs.append(make_run(f"sens_{study}_{label}", src, n, seed, alg, test_windows(CFG)[seed], t_arr, ov,
                                         study, label))
    return runs


def plan_google2019():
    """Main matrix on the 2019-calibrated workload; new VMs get the 2019 training-period prior (A-67)."""
    prior = json.loads((path(CFG, "predictions") / "google2019_prior.json").read_text())["u_prior"]
    return [make_run("g2019", "google2019", n, seed, alg, test_windows(CFG)[seed], overrides={"prior_u": prior})
            for n in E["task_counts"] for seed in E["seeds"] for alg in E["algorithms"]]


def plan_small(log):
    return [make_run("demo" if log else "smoke", src, 100, 0, alg, test_windows(CFG)[0], log=log)
            for src in (["google"] if log else E["sources"]) for alg in E["algorithms"]]


# ---------------------------------------------------------------- execution
def run_one(run, base):
    out = RUNS / run["run_id"]
    out.mkdir(parents=True, exist_ok=True)
    scen = scenario(run["source"], run["n_tasks"], run["window"], run["seed"], run["t_arr"])
    hour = run["window"] + run["overrides"].get("carbon_offset_h", 0)    # carbon replayed from a later hour (A-78)
    props = base | run["overrides"] | {
        "run_id": run["run_id"], "config_id": run["config_id"], "algorithm": run["algorithm"], "source": run["source"],
        "n_tasks": run["n_tasks"], "seed": run["seed"], "window_start_hour": hour,
        "scenario_file": scen.as_posix(), "output_dir": out.as_posix(), "decision_log": str(run["log"]).lower()}
    (out / "run.properties").write_text("\n".join(f"{k}={v}" for k, v in props.items()) + "\n")
    (out / "run_meta.json").write_text(json.dumps({**{k: run[k] for k in ("study", "value", "t_arr")}, "window": hour,
                                                   "scenario": scen.name, "zones": props["zones"]}))
    t0 = time.time()
    proc = subprocess.run(["java", "-Xmx1g", "-jar", str(JAR), str(out / "run.properties")], capture_output=True, text=True)
    if proc.returncode != 0:
        summary = out / "summary.json"
        s = json.loads(summary.read_text()) if summary.exists() else {"run_id": run["run_id"], "status": "error"}
        s["error"] = (s.get("error") or "") + " | " + proc.stderr.strip()[-2000:]
        s["status"] = "error"
        summary.write_text(json.dumps(s, indent=2))
    return run["run_id"], proc.returncode, time.time() - t0


def done(run_id):
    f = RUNS / run_id / "summary.json"
    return f.exists() and json.loads(f.read_text()).get("status") == "ok"


def execute(runs, workers, rerun_failed):
    base, _ = base_properties()
    todo = [r for r in runs if not done(r["run_id"]) and (rerun_failed or not (RUNS / r["run_id"] / "summary.json").exists())]
    print(f"{len(runs)} runs planned, {len(runs) - len(todo)} already complete, {len(todo)} to run", flush=True)
    for r in todo:                     # build scenario files once, sequentially (shared cache, no write races)
        scenario(r["source"], r["n_tasks"], r["window"], r["seed"], r["t_arr"])
    failures = 0
    with ThreadPoolExecutor(workers) as ex:
        for i, (rid, code, secs) in enumerate(ex.map(lambda r: run_one(r, base), todo), 1):
            failures += code != 0
            if code != 0 or i % 25 == 0 or i == len(todo):
                print(f"[{i}/{len(todo)}] {rid} {'FAILED' if code else 'ok'} ({secs:.1f} s)", flush=True)
    return failures


def train_rls(force):
    if QTABLE.exists() and not force:
        print(f"Q-table exists: {QTABLE}")
        return
    base, _ = base_properties()
    eps, avail = [], _load("google_tasks").groupby("window").size()
    for k, window in enumerate(train_windows(CFG)):
        n = min(E["task_counts"][k % len(E["task_counts"])], int(avail[window]))   # some 2019 windows hold < 1000 (A-70)
        eps.append(f"{scenario('google', n, window, k).as_posix()}|{window}")
    out = RUNS.parent / "rls_training"
    out.mkdir(parents=True, exist_ok=True)
    props = base | {"mode": "train_rls", "algorithm": "RLS", "seed": 0, "train_scenarios": ";".join(eps),
                    "qtable_out": QTABLE.as_posix(), "training_log": (out / "training_curve.csv").as_posix()}
    (out / "train.properties").write_text("\n".join(f"{k}={v}" for k, v in props.items()) + "\n")
    QTABLE.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    subprocess.run(["java", "-Xmx2g", "-jar", str(JAR), str(out / "train.properties")], check=True)
    print(f"RLS trained in {time.time() - t0:.0f} s -> {QTABLE}")


# ---------------------------------------------------------------- collection
def forecast_metrics(row, meta):
    """Forecast errors the run's scheduler faced: VM utilisation (steps >= 1) and next-hour carbon in the run window."""
    key = ("wl", meta["scenario"])
    if key not in _cache:
        s = pd.read_csv(SCEN / meta["scenario"])
        u = np.concatenate([np.array(x.split(";"), float)[1:] for x in s.u])
        uh = np.concatenate([np.array(x.split(";"), float)[1:] for x in s.u_hat])
        _cache[key] = (float(np.mean(np.abs(u - uh))), float(np.sqrt(np.mean((u - uh) ** 2)))) if len(u) else (np.nan, np.nan)
    c = _cache["carbon_hourly_fc"]
    last = int(meta["window"] + np.ceil(max(row.get("makespan_s") or 0, 1) / 3600))
    sel = c[c.hour.between(int(meta["window"]), last) & c.zone.isin(meta["zones"].split(","))]
    return {"wl_forecast_mae": _cache[key][0], "wl_forecast_rmse": _cache[key][1],
            "ci_forecast_mae": float(np.mean(np.abs(sel.err))) if len(sel) else np.nan}


def collect():
    if "carbon_hourly_fc" not in _cache:
        c = pd.read_csv(path(CFG, "predictions") / "carbon_forecasts.csv").sort_values(["zone", "hour"])
        c["err"] = c.groupby("zone").ci_hat_next.shift(1) - c.ci_obs     # forecast issued at h-1 vs observed h
        _cache["carbon_hourly_fc"] = c.dropna(subset=["err"])
    rows = []
    for d in sorted(RUNS.iterdir()):
        f = d / "summary.json"
        if not f.exists():
            continue
        s = json.loads(f.read_text())
        meta = json.loads((d / "run_meta.json").read_text()) if (d / "run_meta.json").exists() else {}
        s |= {"study": meta.get("study", ""), "value": meta.get("value"), "t_arr_h": meta.get("t_arr")}
        if s.get("status") == "ok" and "scenario" in meta:
            s |= forecast_metrics(s, meta)
        rows.append(s)
    df = pd.DataFrame(rows)
    df.to_csv(RUNS.parent / "runs.csv", index=False)
    print(f"collected {len(df)} runs -> {RUNS.parent / 'runs.csv'} ({(df.status != 'ok').sum() if len(df) else 0} not ok)")
    return df


def snapshot():
    meta = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"), "python": sys.version, "platform": platform.platform(),
            "java": subprocess.run(["java", "-version"], capture_output=True, text=True).stderr.splitlines()[0],
            "configs": CFG}
    (RUNS.parent / "config_snapshot.json").write_text(json.dumps(meta, indent=2, default=str))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True, choices=["train-rls", "main", "sensitivity", "demo", "smoke", "google2019", "all"])
    ap.add_argument("--workers", type=int, default=E["parallel_runs"])
    ap.add_argument("--rerun-failed", action="store_true")
    ap.add_argument("--retrain-rls", action="store_true")
    a = ap.parse_args()
    if not JAR.exists():
        sys.exit(f"simulator jar missing: run scripts/build_simulator.ps1 ({JAR})")
    RUNS.mkdir(parents=True, exist_ok=True)
    snapshot()
    failures = 0
    if a.plan in ("train-rls", "all", "main", "smoke", "demo", "google2019"):
        train_rls(a.retrain_rls and a.plan in ("train-rls", "all"))
    if a.plan in ("main", "all"):
        failures += execute(plan_main(), a.workers, a.rerun_failed)
    if a.plan in ("sensitivity", "all"):
        failures += execute(plan_sensitivity(), a.workers, a.rerun_failed)
    if a.plan == "google2019":
        failures += execute(plan_google2019(), a.workers, a.rerun_failed)
    if a.plan in ("demo", "smoke"):
        failures += execute(plan_small(a.plan == "demo"), a.workers, a.rerun_failed)
    collect()
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
