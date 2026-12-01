"""Config, path and window helpers shared by the ml/ and experiments/ scripts."""
import os
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG_NAMES = ("replication", "hosts", "workload", "predictors", "scheduling")


def load_config():
    """configs/*.yaml, or the directory in CEEM_CONFIG_DIR (used by the end-to-end test to redirect all outputs);
    CEEM_PROFILE=<name> overlays replication.yaml `profiles.<name>` (e.g. google2019: other trace, separate outputs);
    a profile's `hosts:`, `workload:`, `predictors:` or `scheduling:` section overlays that file instead."""
    d = Path(os.environ.get("CEEM_CONFIG_DIR", ROOT / "configs"))
    cfg = {n: yaml.safe_load((d / f"{n}.yaml").read_text(encoding="utf-8")) for n in CONFIG_NAMES}
    if profile := os.environ.get("CEEM_PROFILE"):
        over = cfg["replication"]["profiles"][profile]
        for n in CONFIG_NAMES[1:]:
            _merge(cfg[n], over.get(n, {}))
        _merge(cfg["replication"], {k: v for k, v in over.items() if k not in CONFIG_NAMES})
    return cfg


def _merge(base, over):
    for k, v in over.items():
        base[k] = _merge(base.get(k, {}), v) if isinstance(v, dict) else v
    return base


def path(cfg, key):
    return ROOT / cfg["replication"]["paths"][key]


def split_hour(cfg):
    """Chronological 80/20 boundary on the 696-hour axis (R11)."""
    t = cfg["replication"]["time"]
    return t["hours_total"] * t["split_fraction"]


def test_windows(cfg):
    """Arrival-window start hours used for evaluation; seed k -> window k (A-42); an explicit `test_window_hours`
    list (profile main20, A-83) overrides start + step * k."""
    e = cfg["replication"]["experiment"]
    if "test_window_hours" in e:
        assert len(e["test_window_hours"]) >= len(e["seeds"]), "one test window per seed"
        return e["test_window_hours"][:len(e["seeds"])]
    return [e["test_window_start"] + e["test_window_step"] * k for k in range(len(e["seeds"]))]


def train_windows(cfg):
    """Arrival-window start hours inside the training period (RLS training, LSTM training samples)."""
    r = cfg["replication"]["rls_training"]
    return [r["train_window_start"] + r["train_window_step"] * k for k in range(r["episodes"])]


def md_table(df):
    """Markdown table of a DataFrame (avoids the optional `tabulate` dependency of DataFrame.to_markdown)."""
    rows = [list(map(str, df.columns))] + [[str(v) for v in r] for r in df.itertuples(index=False)]
    return "\n".join(["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(df.columns)]
                     + ["| " + " | ".join(r) + " |" for r in rows[1:]])


def history_window(u, r, seq):
    """The `seq` values before step r of series u, left-padded with u[0] (A-10). Uses no value at or after r."""
    h = u[max(0, r - seq):r]
    return np.concatenate([np.full(seq - len(h), u[0]), h])


def vm_sizes(cpu_cores, mem_gb, vm_types):
    """Smallest catalog VM covering both requests (A-28); returns (vcpus, ram_mb) arrays, 0 where nothing fits."""
    cpu_cores, mem_gb = np.asarray(cpu_cores, float), np.asarray(mem_gb, float)
    vcpus, ram = np.zeros(cpu_cores.shape, int), np.zeros(cpu_cores.shape, int)
    for t in sorted(vm_types, key=lambda t: t["vcpus"]):
        fits = (vcpus == 0) & (t["vcpus"] >= cpu_cores - 1e-9) & (t["ram_mb"] >= mem_gb * 1024 - 1e-6)
        vcpus[fits], ram[fits] = t["vcpus"], t["ram_mb"]
    return vcpus, ram
