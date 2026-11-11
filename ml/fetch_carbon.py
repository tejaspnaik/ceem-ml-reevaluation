"""Hourly carbon intensity and renewable share from the Electricity Maps API (v3 `past-range`) -> <out>/<ZONE>.csv
in the format `prepare_data.py --steps carbon` reads (timestamp, carbon_intensity, renewable_pct), plus provenance
columns (is_estimated, emission_factor_type) that the pipeline ignores (A-06, A-72).

The key comes from the EM_API_KEY environment variable or the git-ignored .env file and is never printed or written.
Usage: python ml/fetch_carbon.py --start 2019-05-02T03:00:00Z --hours 696 --out data/raw/carbon2019
"""
import argparse
import json
import os
import re
import urllib.request

import pandas as pd

from common import ROOT, load_config

API = "https://api.electricitymaps.com/v3"
CHUNK = pd.Timedelta(days=10)                  # past-range returns at most 10 days of hourly data per request


def api_key():
    if key := os.environ.get("EM_API_KEY"):
        return key
    m = re.search(r"EM_API_KEY\s*=\s*['\"]?([^'\"\s]+)", (ROOT / ".env").read_text(encoding="utf-8"))
    assert m, "set EM_API_KEY or put it in .env"
    return m.group(1)


def get(endpoint, zone, start, end, key):
    url = f"{API}/{endpoint}/past-range?zone={zone}&start={start:%Y-%m-%dT%H:%M:%SZ}&end={end:%Y-%m-%dT%H:%M:%SZ}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"auth-token": key}), timeout=60) as r:
        return json.load(r)["data"]


def to_frame(ci, pb):
    """API rows of both endpoints -> one row per hour (renewable share joined on the hour)."""
    c = pd.DataFrame(ci)[["datetime", "carbonIntensity", "isEstimated", "emissionFactorType"]]
    df = c.merge(pd.DataFrame(pb)[["datetime", "renewablePercentage"]], on="datetime", how="left")
    df["timestamp"] = pd.to_datetime(df.datetime, utc=True)
    df = df.rename(columns={"carbonIntensity": "carbon_intensity", "renewablePercentage": "renewable_pct",
                            "isEstimated": "is_estimated", "emissionFactorType": "emission_factor_type"})
    return df[["timestamp", "carbon_intensity", "renewable_pct", "is_estimated", "emission_factor_type"]].sort_values("timestamp")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", required=True)
    ap.add_argument("--hours", type=int, default=load_config()["replication"]["time"]["hours_total"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--zones", nargs="+", help="default: workload.yaml carbon.zones")
    a = ap.parse_args()
    start, key, out = pd.Timestamp(a.start), api_key(), ROOT / a.out
    end = start + pd.Timedelta(hours=a.hours)
    out.mkdir(parents=True, exist_ok=True)
    for zone in a.zones or load_config()["workload"]["carbon"]["zones"]:
        ci, pb, t = [], [], start
        while t < end:
            ci += get("carbon-intensity", zone, t, min(t + CHUNK, end), key)
            pb += get("power-breakdown", zone, t, min(t + CHUNK, end), key)
            t += CHUNK
        df = to_frame(ci, pb)
        df.to_csv(out / f"{zone}.csv", index=False)
        print(f"{zone}: {len(df)}/{a.hours} hours, {int(df.is_estimated.sum())} estimated, "
              f"{df.renewable_pct.isna().sum()} without renewable share, factors {sorted(df.emission_factor_type.unique())}")


if __name__ == "__main__":
    main()
