"""Local latency measurements for the report (guide section 8). Toggles the light a few times.

  python measure_local.py --hub http://192.168.0.48 --gateway https://127.0.0.1:5000 [-n 30]

Writes one CSV row per sample to docs/evidence/measurements/local_<time>.csv and prints a summary.
"""
import argparse
import csv
import os
import statistics
import time

import requests
import urllib3

urllib3.disable_warnings()  # the gateway's https certificate is self-signed


def timed(fn):
    t = time.perf_counter()
    fn()
    return (time.perf_counter() - t) * 1000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hub", required=True)
    ap.add_argument("--gateway", help="gateway base URL; skipped when omitted")
    ap.add_argument("-n", type=int, default=30)
    args = ap.parse_args()

    tests = {
        "hub GET /api/status": lambda i: requests.get(f"{args.hub}/api/status", timeout=5).raise_for_status(),
        "hub POST /api/light": lambda i: requests.post(f"{args.hub}/api/light", json={"on": i % 2 == 0},
                                                       timeout=5).raise_for_status(),
    }
    if args.gateway:
        tests["gateway POST /api/control (-> hub)"] = lambda i: requests.post(
            f"{args.gateway}/api/control", json={"device": "light", "on": i % 2 == 0},
            timeout=10, verify=False).raise_for_status()

    out = os.path.join(os.path.dirname(__file__), "..", "docs", "evidence", "measurements")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, time.strftime("local_%Y%m%d_%H%M%S.csv"))
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["test", "sample", "ms", "ok"])
        for name, fn in tests.items():
            ms, fails = [], 0
            for i in range(args.n):
                try:
                    v = timed(lambda: fn(i))
                    ms.append(v)
                    w.writerow([name, i, f"{v:.1f}", 1])
                except requests.RequestException:
                    fails += 1
                    w.writerow([name, i, "", 0])
                time.sleep(0.2)
            if ms:
                p95 = sorted(ms)[int(0.95 * (len(ms) - 1))]
                print(f"{name}: n={len(ms)} fail={fails} mean={statistics.mean(ms):.0f} ms "
                      f"median={statistics.median(ms):.0f} p95={p95:.0f} max={max(ms):.0f}")
            else:
                print(f"{name}: all {fails} requests failed")
    requests.post(f"{args.hub}/api/light", json={"on": False}, timeout=5)  # leave the light off
    print("saved", os.path.normpath(path))


if __name__ == "__main__":
    main()
