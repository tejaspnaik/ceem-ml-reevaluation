"""Phase 3 data pipeline: Google cluster trace 2011 + Electricity Maps carbon data -> clean simulator / ML inputs.
With CEEM_PROFILE=google2019 the events/usage steps read the 2019 per-task BigQuery exports instead (A-68).

Steps (default: all except `checksums`):
  events     two passes over task_events -> eligible tasks scheduled inside the arrival windows (A-03)
  usage      task_usage rows of a seeded per-window task pool -> google_tasks.csv, usage.csv (A-05, A-28, A-41)
  carbon     validate and align the zone files -> carbon_hourly.csv (A-06)
  synthetic  Poisson workload -> synthetic_tasks.csv, synthetic_usage.csv (A-45)
  samples    10,000-sample LSTM dataset -> ml_workload_samples.csv (A-12, D-06)
  report     docs/dataset_report.md
  checksums  verify the raw Google parts against the official SHA256SUM (reads all 42 GB)

Usage: python ml/prepare_data.py [--steps events,usage,carbon,synthetic,samples,report]
"""
import argparse
import gzip
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv

from common import ROOT, history_window, load_config, path, split_hour, test_windows, train_windows, vm_sizes

SCHEDULE, FINISH, BAD = 1, 4, (2, 3, 5, 6)   # task_events types; EVICT, FAIL, KILL, LOST end a run abnormally
KEY = 1_000_000                               # task key = job * KEY + task index
AFTER_TRACE = 2**63                           # the 2011 trace stamps post-trace events with 2^64 - 1
CFG = load_config()
WIN_US = int(CFG["replication"]["time"]["window_s"] * 1e6)   # trace window (300 s) in microseconds
SEQ = CFG["predictors"]["lstm"]["seq_len"]
SEED = CFG["replication"]["seed"]
G = CFG["workload"]["google"]
T_ARR_H = CFG["replication"]["experiment"]["arrival_window_h"]
STATS_FILE = path(CFG, "interim") / "stats.json"
TRACE = CFG["replication"]["trace"]
G19 = CFG["workload"]["google2019"]
# 2019 trace time (µs, from 600 s before the trace start) of axis second 0 (A-64, A-68)
OFF_2019 = 600_000_000 + (pd.Timestamp(G19["axis_origin_utc"]) - pd.Timestamp(G19["trace_start_utc"])) // pd.Timedelta(microseconds=1)


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def update_stats(section, values):
    stats = json.loads(STATS_FILE.read_text()) if STATS_FILE.exists() else {}
    stats[section] = values
    STATS_FILE.write_text(json.dumps(stats, indent=2, default=float))


def read_part(f, cols, threads=True):
    """Selected columns {index: arrow type} of a headerless trace part, as pandas (columns named f<index>)."""
    names = {f"f{i}": t for i, t in cols.items()}
    tbl = pacsv.read_csv(f, read_options=pacsv.ReadOptions(autogenerate_column_names=True, use_threads=threads),
                         convert_options=pacsv.ConvertOptions(include_columns=list(names), column_types=names))
    return tbl.to_pandas()


def windows():
    return np.array(sorted(train_windows(CFG) + test_windows(CFG)), dtype=float)


def window_of(hours):
    """Start hour of the arrival window containing each time (NaN outside every window)."""
    w = windows()
    idx = np.searchsorted(w, hours, side="right") - 1
    ok = (idx >= 0) & (hours < w[np.clip(idx, 0, None)] + T_ARR_H)
    return np.where(ok, w[np.clip(idx, 0, None)], np.nan)


# ---------------------------------------------------------------- events
def events_2019():
    """Tasks selected in BigQuery with the filters of step_events (scripts/bigquery 1-2), shifted onto the axis."""
    t = pd.read_csv(path(CFG, "raw_task_events"))
    assert t.instance_index.max() < KEY, "task index too large for the key encoding"
    t.index = pd.Index(t.collection_id * KEY + t.instance_index, name="key")
    t = t.rename(columns={"collection_id": "job", "instance_index": "task", "priority": "prio", "sched_class": "sclass"})
    t["sched_ts"], t["fin_ts"] = t.sched_time - OFF_2019, t.fin_time - OFF_2019
    t["arrival_s"], t["duration_s"] = t.sched_ts / 1e6, (t.fin_ts - t.sched_ts) / 1e6
    t["window"] = window_of(t.arrival_s.to_numpy() / 3600)
    assert (t.window == t.win).all(), "axis offset disagrees with the BigQuery window selection"
    t["window"] = t.window.astype(int)
    out = path(CFG, "interim") / "window_tasks.parquet"
    t[["job", "task", "sched_ts", "fin_ts", "cpu_req", "mem_req", "prio", "sclass", "arrival_s", "duration_s", "window"]].to_parquet(out)
    update_stats("events", pd.read_csv(path(CFG, "raw_task_events").parent / "funnel_2019.csv").iloc[0].to_dict())
    log(f"events (2019): {len(t):,} tasks in {t.window.nunique()} windows -> {out}")


def step_events():
    if TRACE == 2019:
        return events_2019()
    parts = sorted(path(CFG, "raw_task_events").glob("part-*.csv.gz"))
    assert len(parts) == 500, f"expected 500 task_events parts, found {len(parts)}"
    cols = {0: pa.uint64(), 2: pa.int64(), 3: pa.int64(), 5: pa.int8(), 7: pa.int8(), 8: pa.int8(),
            9: pa.float32(), 10: pa.float32()}
    # pass 1: tasks with a SCHEDULE event inside an arrival window
    cand, max_task, n_rows = [], 0, 0
    for i, f in enumerate(parts):
        df = read_part(f, {0: pa.uint64(), 2: pa.int64(), 3: pa.int64(), 5: pa.int8()})
        n_rows += len(df)
        max_task = max(max_task, int(df.f3.max()))
        s = df[(df.f5 == SCHEDULE) & (df.f0 < AFTER_TRACE)]
        s = s[~np.isnan(window_of(s.f0.to_numpy(float) / 3.6e9))]
        cand.append((s.f2.to_numpy() * KEY + s.f3.to_numpy()))
        if i % 100 == 99:
            log(f"events pass 1: {i + 1}/500 parts")
    assert max_task < KEY, "task index too large for the key encoding"
    cand = pd.Index(np.unique(np.concatenate(cand)))
    log(f"events pass 1: {n_rows:,} rows, {len(cand):,} tasks scheduled inside windows")
    # pass 2: complete event history of those tasks
    rows = []
    for i, f in enumerate(parts):
        df = read_part(f, cols)
        k = df.f2.to_numpy() * KEY + df.f3.to_numpy()
        df = df[cand.get_indexer(k) >= 0]
        df.insert(0, "key", df.f2 * KEY + df.f3)
        rows.append(df)
        if i % 100 == 99:
            log(f"events pass 2: {i + 1}/500 parts")
    ev = pd.concat(rows, ignore_index=True).rename(columns={
        "f0": "ts", "f2": "job", "f3": "task", "f5": "etype", "f7": "sclass", "f8": "prio", "f9": "cpu_req",
        "f10": "mem_req"})
    ev["is_sched"], ev["is_fin"], ev["is_bad"] = ev.etype == SCHEDULE, ev.etype == FINISH, ev.etype.isin(BAD)
    ev["sched_ts"] = np.where(ev.is_sched, ev.ts, np.uint64(AFTER_TRACE))
    ev["fin_ts"] = np.where(ev.is_fin, ev.ts, np.uint64(0))
    t = ev.groupby("key").agg(job=("job", "first"), task=("task", "first"), n_sched=("is_sched", "sum"),
                              n_fin=("is_fin", "sum"), bad=("is_bad", "any"), sched_ts=("sched_ts", "min"),
                              fin_ts=("fin_ts", "max"), cpu_req=("cpu_req", "last"), mem_req=("mem_req", "last"),
                              prio=("prio", "last"), sclass=("sclass", "last"))
    counts = {"task_events_rows": n_rows, "tasks_scheduled_in_windows": len(t)}
    keep = (t.n_sched == 1) & ~t.bad
    counts["after_single_schedule_no_evict_fail_kill_lost"] = int(keep.sum())
    keep &= (t.n_fin == 1) & (t.fin_ts < AFTER_TRACE) & (t.fin_ts > t.sched_ts)
    counts["after_finished_inside_trace"] = int(keep.sum())
    dur = (t.fin_ts.astype(float) - t.sched_ts.astype(float)) / 1e6
    keep &= dur.between(G["min_duration_s"], G["max_duration_s"])
    counts["after_duration_filter"] = int(keep.sum())
    keep &= t.cpu_req.notna() & t.mem_req.notna()
    counts["after_requests_present"] = int(keep.sum())
    t = t[keep].assign(arrival_s=lambda d: d.sched_ts.astype(float) / 1e6, duration_s=dur[keep])
    t["window"] = window_of(t.arrival_s.to_numpy() / 3600).astype(int)
    out = path(CFG, "interim") / "window_tasks.parquet"
    t.drop(columns=["n_sched", "n_fin", "bad"]).to_parquet(out)
    update_stats("events", counts)
    log(f"events: {len(t):,} eligible tasks -> {out}")


# ---------------------------------------------------------------- usage
_POOL_KEYS = None


def _init_usage(keys):
    global _POOL_KEYS
    _POOL_KEYS = pd.Index(keys)


def _usage_part(f):
    df = read_part(f, {0: pa.int64(), 1: pa.int64(), 2: pa.int64(), 3: pa.int64(), 5: pa.float64()}, threads=False)
    k = df.f2.to_numpy() * KEY + df.f3.to_numpy()
    m = _POOL_KEYS.get_indexer(k) >= 0
    return pd.DataFrame({"key": k[m], "start": df.f0.to_numpy()[m], "end": df.f1.to_numpy()[m],
                         "rate": df.f5.to_numpy()[m]})


def part_start_hours(parts):
    out = []
    for f in parts:
        with gzip.open(f, "rt") as fh:
            out.append(int(fh.readline().split(",", 1)[0]) / 3.6e9)
    return np.array(out)


def read_usage_2011(pool):
    parts = sorted(path(CFG, "raw_task_usage").glob("part-*.csv.gz"))
    assert len(parts) == 500, f"expected 500 task_usage parts, found {len(parts)}"
    starts = part_start_hours(parts)
    ends = np.append(starts[1:], np.inf)
    lo, hi = pool.arrival_s.min() / 3600, (pool.arrival_s + pool.duration_s).max() / 3600
    need = [p for p, a, b in zip(parts, starts, ends)
            if any(a < x + T_ARR_H + G["max_duration_s"] / 3600 and b > x for x in windows()) and b > lo and a < hi]
    log(f"usage: {len(pool):,} pool candidates, reading {len(need)}/500 task_usage parts")
    with ProcessPoolExecutor(G["usage_workers"], initializer=_init_usage, initargs=(pool.index.to_numpy(),)) as ex:
        return pd.concat(list(ex.map(_usage_part, need, chunksize=4)), ignore_index=True), len(need)


def read_usage_2019(pool):
    """BigQuery export in parts (scripts/bigquery step 6); refuses an incomplete or duplicated download. Parts of
    several exports (profile main20: the original + the extra-window export) are checked per export (= total_rows)."""
    files = sorted(path(CFG, "raw_task_usage").glob("usage_2019_part*.csv"))
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True) if files else pd.DataFrame({"total_rows": []})
    per_export = df.groupby("total_rows").size()
    assert len(df) and (per_export.index == per_export.to_numpy()).all(), (
        f"usage export incomplete: {len(df):,} rows in {len(files)} part files, expected {df.total_rows.max()} "
        "(scripts/bigquery/README.md, step 6)")
    k = df.collection_id.to_numpy() * KEY + df.instance_index.to_numpy()
    m = pool.index.get_indexer(k) >= 0
    log(f"usage (2019): {len(df):,} rows in {len(files)} parts, {m.sum():,} for pool tasks")
    return pd.DataFrame({"key": k[m], "start": df.start_time.to_numpy()[m] - OFF_2019,
                         "end": df.end_time.to_numpy()[m] - OFF_2019, "rate": df.cpu_rate.to_numpy()[m]}), len(files)


def step_usage():
    w = CFG["workload"]
    t = pd.read_parquet(path(CFG, "interim") / "window_tasks.parquet")
    t["vcpus"], t["ram_mb"] = vm_sizes(t.cpu_req * G["scale"]["cpu_cores"], t.mem_req * G["scale"]["mem_gb"],
                                       w["vm_types"])
    n_unsized = int((t.vcpus == 0).sum())
    t = t[t.vcpus > 0]
    # seeded permutation per window; keep a 10 % reserve for tasks that turn out to have no usage rows
    m = G["pool_tasks_per_window"]
    t["perm"] = 0
    for win, idx in t.groupby("window").groups.items():
        t.loc[idx, "perm"] = np.random.default_rng([SEED, int(win)]).permutation(len(idx))
    pool = t[t.perm < int(m * 1.1)].copy()
    use, n_parts = (read_usage_2019 if TRACE == 2019 else read_usage_2011)(pool)
    log(f"usage: {len(use):,} usage rows for pool tasks")
    n_nan = int(use.rate.isna().sum())
    use = use.dropna(subset=["rate"])
    use["w"] = use.start // WIN_US
    use["dur"] = (use.end - use.start).clip(lower=1)
    use["rd"] = use.rate * use.dur
    agg = use.groupby(["key", "w"])[["rd", "dur"]].sum()
    agg = (agg.rd / agg.dur).rename("cpu_rate").reset_index()
    # full window range of every pool task; gaps forward/back-filled within the task
    pool["w_first"] = (pool.arrival_s * 1e6 // WIN_US).astype(np.int64)
    pool["w_last"] = (((pool.arrival_s + pool.duration_s) * 1e6 - 1) // WIN_US).astype(np.int64)
    n_steps = (pool.w_last - pool.w_first + 1).to_numpy()
    grid = pd.DataFrame({"key": np.repeat(pool.index.to_numpy(), n_steps),
                         "w": np.repeat(pool.w_first.to_numpy(), n_steps) + np.concatenate([np.arange(n) for n in n_steps])})
    grid = grid.merge(agg, on=["key", "w"], how="left")
    observed = grid.groupby("key").cpu_rate.count()
    grid["cpu_rate"] = grid.groupby("key").cpu_rate.ffill()
    grid["cpu_rate"] = grid.groupby("key").cpu_rate.bfill()
    has_usage = observed[observed > 0].index
    n_no_usage = len(pool) - len(has_usage)
    pool = pool.loc[has_usage]
    grid = grid[grid.key.isin(has_usage)]
    # final ranks: permutation order among tasks with usage, first `m` per window
    pool["rank"] = pool.groupby("window").perm.rank(method="first").astype(int) - 1
    pool = pool[pool["rank"] < m]
    grid = grid[grid.key.isin(pool.index)]
    pool["task_id"] = pool.job.astype(str) + "-" + pool.task.astype(str)
    pool["n_steps"] = pool.w_last - pool.w_first + 1
    grid = grid.join(pool[["task_id", "w_first", "vcpus"]], on="key")
    grid["r"] = grid.w - grid.w_first
    grid["u"] = (grid.cpu_rate * G["scale"]["cpu_cores"] / grid.vcpus).clip(w["util_floor"], 1.0)
    out = path(CFG, "processed")
    out.mkdir(parents=True, exist_ok=True)
    pool.rename(columns={"prio": "priority", "sclass": "sched_class"}).sort_values(["window", "rank"])[
        ["task_id", "window", "rank", "arrival_s", "duration_s", "cpu_req", "mem_req", "vcpus", "ram_mb",
         "priority", "sched_class", "n_steps"]].to_csv(out / "google_tasks.csv", index=False)
    grid[["task_id", "r", "cpu_rate", "u"]].round(6).to_csv(out / "usage.csv", index=False)
    per_win = pool.groupby("window").size()
    update_stats("usage", {
        "unsized_tasks_dropped": n_unsized, "pool_candidates": int(len(observed)), "usage_parts_read": n_parts,
        "usage_rows_matched": int(len(use) + n_nan), "usage_rows_nan_rate": n_nan,
        "pool_tasks_without_usage_dropped": n_no_usage, "windows_filled_ratio": float(1 - observed.loc[pool.index].sum() / pool.n_steps.sum()),
        "pool_tasks": int(len(pool)), "min_tasks_per_window": int(per_win.min()), "windows": int(len(per_win)),
        "usage_rows_out": int(len(grid))})
    log(f"usage: {len(pool):,} pool tasks in {len(per_win)} windows (min {per_win.min()} per window)")


# ---------------------------------------------------------------- carbon
def step_carbon():
    zones, hours = CFG["workload"]["carbon"]["zones"], CFG["replication"]["time"]["hours_total"]
    origin = CFG["replication"].get("carbon_origin_utc", G["time_origin_utc"])   # profile google2019_carbon2019: May 2019
    full = pd.date_range(pd.Timestamp(origin), periods=hours, freq="h")
    frames, stats = [], {}
    for z in zones:
        raw = pd.read_csv(path(CFG, "raw_carbon") / f"{z}.csv")
        raw["timestamp"] = pd.to_datetime(raw.timestamp, utc=True)
        dup = int(raw.timestamp.duplicated().sum())
        df = raw.drop_duplicates("timestamp").set_index("timestamp")[["carbon_intensity", "renewable_pct"]].reindex(full)
        invalid = int((df.carbon_intensity <= 0).sum() + (~df.renewable_pct.between(0, 100) & df.renewable_pct.notna()).sum())
        df.loc[df.carbon_intensity <= 0, "carbon_intensity"] = np.nan
        df.loc[~df.renewable_pct.between(0, 100), "renewable_pct"] = np.nan
        missing = int(df.carbon_intensity.isna().sum())
        df = df.interpolate(method="time", limit_direction="both")
        stats[z] = {"rows_raw": len(raw), "duplicates": dup, "invalid": invalid, "missing_filled": missing,
                    "outside_axis": int((~raw.timestamp.isin(full)).sum()), "mean": float(df.carbon_intensity.mean()),
                    "std": float(df.carbon_intensity.std()), "min": float(df.carbon_intensity.min()),
                    "max": float(df.carbon_intensity.max()), "renewable_mean": float(df.renewable_pct.mean())}
        frames.append(pd.DataFrame({"hour": np.arange(hours), "timestamp_utc": full.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                    "zone": z, "ci": df.carbon_intensity.to_numpy(),
                                    "renewable_pct": df.renewable_pct.to_numpy()}))
    out = path(CFG, "processed") / "carbon_hourly.csv"
    pd.concat(frames).to_csv(out, index=False)
    update_stats("carbon", stats)
    log(f"carbon: {len(zones)} zones x {hours} h -> {out}")


# ---------------------------------------------------------------- synthetic
def truncated_exp(rng, mean, lo, hi, n):
    out = rng.exponential(mean, n)
    while bad := ((out < lo) | (out > hi)).sum():
        out[(out < lo) | (out > hi)] = rng.exponential(mean, bad)
    return out


def step_synthetic():
    s, w = CFG["workload"]["synthetic"], CFG["workload"]
    tasks, usage = [], []
    for seed, win in zip(CFG["replication"]["experiment"]["seeds"], test_windows(CFG)):
        rng = np.random.default_rng([SEED, 7, seed])
        n = s["tasks_per_seed"]
        # i.i.d. uniform arrival offsets = Poisson process conditioned on n events; first N ranks thin it to rate N/h
        frac = rng.random(n)
        types = rng.choice(len(w["vm_types"]), n, p=s["vm_type_probs"])
        dur = truncated_exp(rng, s["mean_duration_min"] * 60, s["min_duration_s"], s["max_duration_s"], n)
        mean_u = rng.beta(*s["util_beta"], n)
        for i in range(n):
            steps = int(np.ceil(dur[i] / 300)) + 1        # covers any grid offset of the arrival
            u = np.empty(steps)
            u[0] = mean_u[i] + rng.normal(0, s["ar_sigma"])
            for k in range(1, steps):
                u[k] = mean_u[i] + s["ar_phi"] * (u[k - 1] - mean_u[i]) + rng.normal(0, s["ar_sigma"])
            u = np.clip(u, w["util_floor"], 1.0)
            tid = f"syn{seed}-{i}"
            vt = w["vm_types"][types[i]]
            usage.append(pd.DataFrame({"task_id": tid, "r": np.arange(steps),
                                       "cpu_rate": u * vt["vcpus"] / G["scale"]["cpu_cores"], "u": u}))
            tasks.append((tid, win, i, frac[i], win * 3600 + frac[i] * T_ARR_H * 3600, dur[i], vt["vcpus"],
                          vt["ram_mb"], steps))
    out = path(CFG, "processed")
    t = pd.DataFrame(tasks, columns=["task_id", "window", "rank", "arrival_frac", "arrival_s", "duration_s", "vcpus",
                                     "ram_mb", "n_steps"])
    t.to_csv(out / "synthetic_tasks.csv", index=False)
    pd.concat(usage).round(6).to_csv(out / "synthetic_usage.csv", index=False)
    update_stats("synthetic", {"tasks": len(t), "mean_duration_s": float(t.duration_s.mean()),
                               "vcpu_counts": t.vcpus.value_counts().sort_index().to_dict()})
    log(f"synthetic: {len(t):,} tasks for {t.window.nunique()} seeds")


# ---------------------------------------------------------------- samples
def step_samples():
    p = CFG["predictors"]["dataset"]
    out = path(CFG, "processed")
    tasks = pd.read_csv(out / "google_tasks.csv")
    usage = pd.read_csv(out / "usage.csv")
    carbon = pd.read_csv(out / "carbon_hourly.csv").pivot(index="hour", columns="zone", values="ci")
    series = {k: g.u.to_numpy() for k, g in usage.groupby("task_id")}
    tasks["w_first"] = (tasks.arrival_s // 300).astype(int)
    split_s = split_hour(CFG) * 3600
    rng = np.random.default_rng([SEED, 10_000])
    frames = []
    for split, wins, n in (("train", train_windows(CFG), p["train_samples"]), ("test", test_windows(CFG), p["test_samples"])):
        sel = tasks[tasks.window.isin(wins)]
        pairs = [(tid, r) for tid in sel.task_id for r in range(1, len(series[tid]))]
        pick = rng.choice(len(pairs), n, replace=False)
        rows = []
        for i in pick:
            tid, r = pairs[i]
            rows.append((tid, r, *history_window(series[tid], r, SEQ), series[tid][r]))
        df = pd.DataFrame(rows, columns=["task_id", "r", *[f"x{j}" for j in range(SEQ)], "y"])
        df = df.join(sel.set_index("task_id").w_first, on="task_id")
        df["t_s"] = (df.w_first + df.r) * 300
        df["split"] = split
        assert (df.t_s < split_s).all() if split == "train" else (df.t_s >= split_s).all(), "split leakage"
        frames.append(df)
    df = pd.concat(frames).sort_values("t_s", kind="stable").reset_index(drop=True)
    df.insert(0, "sample_id", np.arange(len(df)))
    hours = (df.t_s // 3600).astype(int)
    for z in carbon.columns:   # carbon intensity at each sample's hour, for traceability only (D-06)
        df[f"ci_{z}"] = carbon[z].reindex(hours).to_numpy()
    cols = ["sample_id", "task_id", "r", "t_s", "split", *[f"x{j}" for j in range(SEQ)], "y", *[f"ci_{z}" for z in carbon.columns]]
    df[cols].round(6).to_csv(out / "ml_workload_samples.csv", index=False)
    update_stats("samples", {"total": len(df), "train": int((df.split == "train").sum()),
                             "test": int((df.split == "test").sum()), "train_tasks": int(df[df.split == "train"].task_id.nunique()),
                             "test_tasks": int(df[df.split == "test"].task_id.nunique()), "y_mean": float(df.y.mean())})
    log(f"samples: {len(df):,} rows -> {out / 'ml_workload_samples.csv'}")


# ---------------------------------------------------------------- checksums
def _sha(f):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        while chunk := fh.read(1 << 22):
            h.update(chunk)
    return h.hexdigest()


def step_checksums():
    sums = {}
    for line in (path(CFG, "raw_task_events").parents[1] / "google_SHA256SUM").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        sums[name.lstrip("*")] = digest
    files = {f"task_events/{f.name}": f for f in path(CFG, "raw_task_events").glob("part-*.csv.gz")}
    files |= {f"task_usage/{f.name}": f for f in path(CFG, "raw_task_usage").glob("part-*.csv.gz")}
    with ProcessPoolExecutor(G["usage_workers"]) as ex:
        digests = dict(zip(files, ex.map(_sha, files.values(), chunksize=8)))
    bad = [n for n, d in digests.items() if sums.get(n) != d]
    update_stats("checksums", {"files_checked": len(digests), "mismatches": bad})
    log(f"checksums: {len(digests)} files, {len(bad)} mismatches")


# ---------------------------------------------------------------- report
def step_report():
    assert TRACE == 2011, "docs/dataset_report.md describes the 2011 trace; the 2019 funnel is in interim/stats.json"
    st = json.loads(STATS_FILE.read_text())
    out = path(CFG, "processed")
    tasks, usage = pd.read_csv(out / "google_tasks.csv"), pd.read_csv(out / "usage.csv")
    syn = pd.read_csv(out / "synthetic_tasks.csv")
    q = lambda s: ", ".join(f"p{int(k * 100)}={v:.3g}" for k, v in s.quantile([0.1, 0.5, 0.9, 0.99]).items())
    ev, us = st["events"], st["usage"]
    lines = [
        "# Dataset Report (generated by `ml/prepare_data.py --steps report`)", "",
        "## Sources", "",
        "| Dataset | Location | Provenance |", "|---|---|---|",
        "| Google cluster trace `clusterdata-2011-2`, `task_events` (500 parts) | `data/raw/google_task_events/task_events/` | `https://storage.googleapis.com/clusterdata-2011-2/task_events/part-NNNNN-of-00500.csv.gz` (public, no credentials); download with `scripts/download_google_trace.ps1` |",
        "| Same trace, `task_usage` (500 parts, 40 GB) | `data/raw/google_trace/` | `.../clusterdata-2011-2/task_usage/...` |",
        "| Hourly carbon intensity, zones " + ", ".join(CFG["workload"]["carbon"]["zones"]) + " | `data/raw/carbon/<ZONE>.csv` | Supplied by the user (Electricity Maps; files dated 2026-10-04). Columns `timestamp` (UTC), `carbon_intensity` (gCO2eq/kWh), `renewable_pct` (%). Historical values, not forecasts. Multi-zone history requires a paid/trial Electricity Maps API key (`/v3/carbon-intensity/past-range`, header `auth-token`; free tier = last 24 h of one zone, non-commercial), so the files are a **manual-placement input**: put one CSV per zone in the format above. Checked on 2026-10-23 against the API (`ml/fetch_carbon.py`, academic key): lifecycle emission factors, flow-traced; 88 % of zone-hours identical, mean absolute difference ≤ 0.2 % per zone (later revisions). Not redistributed (git-ignored). |",
        "",
        f"Integrity: {('all ' + str(st['checksums']['files_checked']) + ' raw Google parts match the official SHA256SUM') if 'checksums' in st and not st['checksums']['mismatches'] else 'see checksums section' if 'checksums' in st else 'not yet verified (run --steps checksums)'}.",
        "",
        "## Field mapping (trace → simulator)", "",
        "| Simulator field | Trace source | Note |", "|---|---|---|",
        "| arrival time | `task_events` SCHEDULE timestamp (µs → s) | trace second 0 = carbon hour 0 (A-02) |",
        "| nominal duration | FINISH − SCHEDULE | measured |",
        "| VM size (vCPU, RAM) | CPU / memory request × (16 cores, 64 GB) → smallest VM type covering both | **derived** (A-04, A-28) |",
        "| CPU utilisation per 300 s window | `task_usage` mean CPU rate, duration-weighted per window, ÷ VM vCPUs | measured; gaps filled (A-05) |",
        "| deadline | arrival + ρ × duration | **synthesised** (A-40) — not in the trace |",
        "| cloudlet length (MI) | Σ u × VM MIPS × time in window | **derived** (A-29) |",
        "",
        "## Google task selection", "",
        "| Stage | Tasks |", "|---|---|",
        f"| `task_events` rows read | {ev['task_events_rows']:,} |",
        f"| tasks with a SCHEDULE inside the 50 arrival windows | {ev['tasks_scheduled_in_windows']:,} |",
        f"| exactly one SCHEDULE, never EVICT/FAIL/KILL/LOST | {ev['after_single_schedule_no_evict_fail_kill_lost']:,} |",
        f"| FINISH inside the trace | {ev['after_finished_inside_trace']:,} |",
        f"| duration {G['min_duration_s']}–{G['max_duration_s']} s | {ev['after_duration_filter']:,} |",
        f"| CPU and memory request present | {ev['after_requests_present']:,} |",
        f"| fits the VM catalog (dropped {us['unsized_tasks_dropped']:,}) | — |",
        f"| pool candidates (seeded 110 % prefix per window) | {us['pool_candidates']:,} |",
        f"| dropped: no usage rows | {us['pool_tasks_without_usage_dropped']:,} |",
        f"| **final pool** ({us['windows']} windows, ≥ {us['min_tasks_per_window']} per window) | **{us['pool_tasks']:,}** |",
        "",
        f"`task_usage`: {us['usage_parts_read']} of 500 parts overlap the windows and were read; {us['usage_rows_matched']:,} rows matched pool tasks "
        f"({us['usage_rows_nan_rate']:,} with empty CPU rate dropped); {us['windows_filled_ratio'] * 100:.2f} % of task-windows had no usage row and were forward/back-filled.",
        "",
        "## Workload statistics (final Google pool)", "",
        f"* duration (s): {q(tasks.duration_s)}",
        f"* CPU request (cores): {q(tasks.cpu_req * 16)}; memory request (GB): {q(tasks.mem_req * 64)}",
        f"* VM types (vCPU: count): {tasks.vcpus.value_counts().sort_index().to_dict()}",
        f"* VM utilisation u per window: {q(usage.u)}; mean {usage.u.mean():.3f}",
        f"* priority: {tasks.priority.value_counts().sort_index().to_dict()}",
        "",
        "## Synthetic Poisson workload (A-45)", "",
        f"* {len(syn):,} tasks ({syn.window.nunique()} seeds × {CFG['workload']['synthetic']['tasks_per_seed']}); duration (s): {q(syn.duration_s)}",
        f"* VM types (vCPU: count): {syn.vcpus.value_counts().sort_index().to_dict()}",
        "",
        "## Carbon intensity (gCO2eq/kWh), 2026-09-05 03:00 → 2026-10-04 02:00 UTC, hourly", "",
        "| Zone | rows | duplicates | invalid | missing filled | mean | std | min | max | renewable % |", "|---|---|---|---|---|---|---|---|---|---|",
        *[f"| {z} | {v['rows_raw']} | {v['duplicates']} | {v['invalid']} | {v['missing_filled']} | {v['mean']:.1f} | {v['std']:.1f} | {v['min']:.0f} | {v['max']:.0f} | {v['renewable_mean']:.1f} |"
          for z, v in st["carbon"].items()],
        "",
        "## ML dataset (R10–R12)", "",
        f"* `ml_workload_samples.csv`: {st['samples']['total']:,} samples = {st['samples']['train']:,} train (from {st['samples']['train_tasks']:,} training-period tasks) + "
        f"{st['samples']['test']:,} test (from {st['samples']['test_tasks']:,} test-period tasks); chronological split at hour {split_hour(CFG):.1f}; asserted no train sample at or after the split.",
        f"* Carbon: {len(CFG['workload']['carbon']['zones'])} zones × {CFG['replication']['time']['hours_total']} hourly observations (D-06).",
        "",
        "## Reproducing", "",
        "```powershell", ".\\scripts\\prepare_data.ps1           # all steps", ".\\.venv\\Scripts\\python.exe ml\\prepare_data.py --steps checksums   # optional integrity check", "```",
    ]
    (ROOT / "docs" / "dataset_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log("report: docs/dataset_report.md")


STEPS = {"events": step_events, "usage": step_usage, "carbon": step_carbon, "synthetic": step_synthetic,
         "samples": step_samples, "report": step_report, "checksums": step_checksums}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--steps", default="events,usage,carbon,synthetic,samples,report")
    args = ap.parse_args()
    path(CFG, "interim").mkdir(parents=True, exist_ok=True)
    path(CFG, "processed").mkdir(parents=True, exist_ok=True)
    for name in args.steps.split(","):
        t0 = time.time()
        STEPS[name]()
        log(f"step {name} done in {time.time() - t0:.0f} s")
