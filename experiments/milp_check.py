"""Optimality check of CEEM-ML's greedy placement against an exact MILP on small instances (O2, A-77).

Instance: 20 hosts (per zone 2 S + 1 M + 1 L, all asleep), n VMs of real test-window tasks (vCPU, RAM, demand =
trace-mean utilisation x vCPUs x VM MIPS), the observed intensity of each zone at a random test hour.
Objective (Eq. 5 at one decision point, fixed weights alpha0/beta0/gamma0 renormalised, full frequency, no migration):
  F = sum over powered-on hosts h of  alpha*P_h/P_ref + beta*P_h*C_h/(P_ref*C_ref) + gamma*risk(U_h)
  P_h = P_idle + (P_max - P_idle)*U_h,  risk(u) = clip((u - U_min)/(U_max - U_min), 0, 1)^2  (A-33)
Constraints: each VM on one host; RAM; vCPU <= cpu_ratio x cores; U_h <= U_max; VMs only on powered-on hosts.
Greedy  = CEEM-ML's rule: VMs in arrival order, each to the feasible host with the smallest increase of F (ties: id).
MILP    = scipy.optimize.milp (HiGHS); risk enters as tangent cuts (a lower bound), and the MILP placement is then
          scored with the exact F. gap = (F_greedy - F_milp) / F_milp.
Outputs: results/tables/milp_check.csv and milp_check.md (profile-aware).
Usage: python experiments/milp_check.py [--instances 20]
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ml"))
from common import load_config, md_table, path, test_windows  # noqa: E402

CFG = load_config()
PER_ZONE = {"S": 2, "M": 1, "L": 1}
SIZES = [20, 40, 60]
CUTS = 12                                    # tangent points of the risk curve on [U_min, U_max]


def hosts_frame():
    h, rows = CFG["hosts"], []
    for z in h["zones"]:
        for t, k in PER_ZONE.items():
            spec = h["types"][t]
            rows += [{"zone": z, "type": t, "cap": spec["cores"] * spec["mips_per_core"], "cores": spec["cores"],
                      "ram": spec["ram_gb"] * 1024, "p_idle": spec["p_idle_w"], "p_max": spec["p_max_w"]}] * k
    return pd.DataFrame(rows)


def params():
    s = CFG["scheduling"]
    w = np.array([s["ceem_ml"][k] for k in ("alpha0", "beta0", "gamma0")], float)
    return {"w": w / w.sum(), "u_min": s["u_min"], "u_max": s["u_max"], "ratio": s["cpu_allocation_ratio"],
            "p_ref": s["ceem_ml"]["p_ref_w"]}


def host_cost(load, H, ci, p, i):
    """F contribution of host i serving `load` MIPS (0 if empty, i.e. asleep at 0 W)."""
    if load <= 0:
        return 0.0
    u = load / H.cap[i]
    power = H.p_idle[i] + (H.p_max[i] - H.p_idle[i]) * u
    risk = np.clip((u - p["u_min"]) / (p["u_max"] - p["u_min"]), 0, 1) ** 2
    a, b, g = p["w"]
    return a * power / p["p_ref"] + b * power * ci[i] / (p["p_ref"] * ci.max()) + g * risk


def objective(assign, V, H, ci, p):
    load = np.bincount(assign, weights=V.d.to_numpy(), minlength=len(H))
    return sum(host_cost(load[i], H, ci, p, i) for i in range(len(H)))


def greedy(V, H, ci, p):
    n = len(H)
    load, ram, vcpu = np.zeros(n), np.zeros(n), np.zeros(n)
    out = []
    for v in V.itertuples():
        best, best_df = None, np.inf
        for i in range(n):
            if (ram[i] + v.ram > H.ram[i] or vcpu[i] + v.vcpus > p["ratio"] * H.cores[i]
                    or load[i] + v.d > p["u_max"] * H.cap[i]):
                continue
            df = host_cost(load[i] + v.d, H, ci, p, i) - host_cost(load[i], H, ci, p, i)
            if df < best_df - 1e-12:
                best, best_df = i, df
        assert best is not None, "instance infeasible for greedy"
        load[best] += v.d
        ram[best] += v.ram
        vcpu[best] += v.vcpus
        out.append(best)
    return np.array(out)


def solve_milp(V, H, ci, p, time_limit):
    """Variables: x[v,h] (binary), s[h] (binary), r[h] >= 0 (risk epigraph)."""
    nv, nh = len(V), len(H)
    nx = nv * nh
    X = lambda v, h: v * nh + h
    S = lambda h: nx + h
    R = lambda h: nx + nh + h
    nvar = nx + 2 * nh
    a, b, g = p["w"]
    c = np.zeros(nvar)
    for h in range(nh):
        k = 1 / p["p_ref"] * (a + b * ci[h] / ci.max())             # cost per watt
        c[S(h)] = k * H.p_idle[h]
        for v in range(nv):
            c[X(v, h)] = k * (H.p_max[h] - H.p_idle[h]) * V.d.iloc[v] / H.cap[h]
        c[R(h)] = g
    rows, lo, hi = [], [], []

    def add(coef, l, u):
        row = np.zeros(nvar)
        for j, val in coef:
            row[j] += val
        rows.append(row)
        lo.append(l)
        hi.append(u)

    for v in range(nv):
        add([(X(v, h), 1) for h in range(nh)], 1, 1)
    span = p["u_max"] - p["u_min"]
    for h in range(nh):
        add([(X(v, h), V.ram.iloc[v]) for v in range(nv)] + [(S(h), -H.ram[h])], -np.inf, 0)
        add([(X(v, h), V.vcpus.iloc[v]) for v in range(nv)] + [(S(h), -p["ratio"] * H.cores[h])], -np.inf, 0)
        add([(X(v, h), V.d.iloc[v]) for v in range(nv)] + [(S(h), -p["u_max"] * H.cap[h])], -np.inf, 0)
        for t in np.linspace(p["u_min"], p["u_max"], CUTS):           # r >= f(t) + f'(t) (u - t), u = load / cap
            f, df = ((t - p["u_min"]) / span) ** 2, 2 * (t - p["u_min"]) / span ** 2
            add([(R(h), 1)] + [(X(v, h), -df * V.d.iloc[v] / H.cap[h]) for v in range(nv)], f - df * t, np.inf)
    integrality = np.r_[np.ones(nx + nh), np.zeros(nh)]
    ub = np.r_[np.ones(nx + nh), np.full(nh, np.inf)]
    t0 = time.perf_counter()
    res = milp(c, constraints=LinearConstraint(np.array(rows), lo, hi), integrality=integrality,
               bounds=Bounds(np.zeros(nvar), ub), options={"time_limit": time_limit, "disp": False})
    secs = time.perf_counter() - t0
    assert res.x is not None, f"MILP found no solution: {res.message}"
    x = res.x[:nx].reshape(nv, nh)
    return x.argmax(axis=1), res, secs


def instance(rng, n, tasks, carbon):
    H = hosts_frame()
    hour = int(rng.choice(sorted(carbon.hour[carbon.hour >= test_windows(CFG)[0]].unique())))
    ci_zone = carbon[carbon.hour == hour].set_index("zone").ci
    ci = H.zone.map(ci_zone).to_numpy(float)
    V = tasks.sample(n, random_state=int(rng.integers(1 << 31))).sort_values("arrival_s")
    V = pd.DataFrame({"vcpus": V.vcpus.to_numpy(), "ram": V.ram_mb.to_numpy(),
                      "d": V.u_mean.to_numpy() * V.vcpus.to_numpy() * CFG["workload"]["vm_mips_per_vcpu"]})
    return V, H, ci, hour


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", type=int, default=21)
    ap.add_argument("--time-limit", type=float, default=120)
    a = ap.parse_args()
    proc = path(CFG, "processed")
    tasks = pd.read_csv(proc / "google_tasks.csv")
    tasks = tasks[tasks.window.isin(test_windows(CFG))]
    tasks = tasks.join(pd.read_csv(proc / "usage.csv").groupby("task_id").u.mean().rename("u_mean"), on="task_id")
    carbon = pd.read_csv(proc / "carbon_hourly.csv")
    p, rng, rows = params(), np.random.default_rng(CFG["replication"]["seed"]), []
    for k in range(a.instances):
        n = SIZES[k % len(SIZES)]
        V, H, ci, hour = instance(rng, n, tasks, carbon)
        t0 = time.perf_counter()
        g = greedy(V, H, ci, p)
        g_secs = time.perf_counter() - t0
        m, res, m_secs = solve_milp(V, H, ci, p, a.time_limit)
        fg, fm = objective(g, V, H, ci, p), objective(m, V, H, ci, p)
        rows.append({"instance": k, "hosts": len(H), "vms": n, "hour": hour, "f_greedy": fg, "f_milp": fm,
                     "gap_pct": 100 * (fg - fm) / fm, "milp_bound": res.fun, "milp_status": res.message,
                     "hosts_on_greedy": len(set(g)), "hosts_on_milp": len(set(m)),
                     "greedy_ms": 1e3 * g_secs, "milp_s": m_secs})
        print(f"instance {k}: n={n} greedy {fg:.5f} milp {fm:.5f} gap {rows[-1]['gap_pct']:.2f} % ({m_secs:.1f} s)", flush=True)
    df = pd.DataFrame(rows)
    out = path(CFG, "results") / "tables"
    out.mkdir(parents=True, exist_ok=True)
    df.round(6).to_csv(out / "milp_check.csv", index=False)
    s = df.groupby("vms").agg(instances=("gap_pct", "size"), gap_mean_pct=("gap_pct", "mean"),
                              gap_max_pct=("gap_pct", "max"), greedy_ms_mean=("greedy_ms", "mean"),
                              milp_s_mean=("milp_s", "mean"), milp_s_max=("milp_s", "max")).reset_index().round(3)
    (out / "milp_check.md").write_text("# Greedy placement vs exact MILP (generated by experiments/milp_check.py)\n\n"
                                      + md_table(s) + "\n", encoding="utf-8")
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
