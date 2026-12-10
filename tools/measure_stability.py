"""Stability measurements for the report (guide section 8, M-12 and M-13).

  python measure_stability.py cycles --hub http://192.168.0.46 [-n 20] [--device fan]
  python measure_stability.py soak   --hub http://192.168.0.46 [--minutes 120]

cycles (M-13): switch the device on and off n times while Wi-Fi is active and check that the hub does not reset
               (its `uptime_s` must keep growing). The project has a fan module, not a relay: same switching stress.
soak   (M-12): poll /api/status every 10 s for the given time, toggle the light every 5 min and the fan every 10 min
               (5 s on), and count resets (uptime going backwards), failed polls and node-offline polls.

Writes docs/evidence/measurements/<mode>_<time>.csv (+ .txt summary). Leaves the fan and light off at the end.
"""
import argparse
import csv
import os
import time

import requests

HUB = ""


def get_status():
    r = requests.get(f"{HUB}/api/status", timeout=5)
    r.raise_for_status()
    return r.json()


def set_dev(dev, on):
    r = requests.post(f"{HUB}/api/{dev}", json={"on": on}, timeout=5)
    r.raise_for_status()
    return r.json()


def out_paths(mode):
    d = os.path.join(os.path.dirname(__file__), "..", "docs", "evidence", "measurements")
    os.makedirs(d, exist_ok=True)
    base = os.path.join(d, time.strftime(f"{mode}_%Y%m%d_%H%M%S"))
    return base + ".csv", base + ".txt"


def cycles(n, dev, hold):
    csv_path, txt_path = out_paths("m13_cycles")
    first = get_status()
    resets = fails = 0
    last_up = first["uptime_s"]
    rows = []
    for i in range(n):
        for on in (True, False):
            t = time.strftime("%H:%M:%S")
            try:
                set_dev(dev, on)
                ok = 1
            except requests.RequestException:
                ok, fails = 0, fails + 1
            time.sleep(hold)
            try:
                s = get_status()
                up = s["uptime_s"]
                if up < last_up:
                    resets += 1
                last_up = up
                rows.append([i, int(on), t, ok, up, int(s["node_online"]), s["fan"] if dev == "fan" else s["light"]])
            except requests.RequestException:
                fails += 1
                rows.append([i, int(on), t, 0, "", "", ""])
    try:
        set_dev(dev, False)
    except requests.RequestException:
        pass
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cycle", "on", "time", "command_ok", "uptime_s", "node_online", "state_after"])
        w.writerows(rows)
    last = get_status()
    summary = (f"M-13: {n} on/off cycles of '{dev}' ({2 * n} commands, {hold} s each state)\n"
               f"resets seen (uptime going backwards): {resets}\nfailed requests: {fails}\n"
               f"uptime at start {first['uptime_s']} s, at end {last['uptime_s']} s, firmware {last['fw_version']}\n")
    open(txt_path, "w").write(summary)
    print(summary + "saved " + os.path.normpath(csv_path))


def soak(minutes):
    csv_path, txt_path = out_paths("m12_soak")
    end = time.time() + minutes * 60
    start = time.time()
    last_up = None
    polls = fails = resets = offline = toggles = 0
    nxt_light, nxt_fan = start + 300, start + 600
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "elapsed_s", "ok", "uptime_s", "node_online", "wifi_rssi", "event"])
        while time.time() < end:
            event = ""
            now = time.time()
            try:
                if now >= nxt_light:
                    set_dev("light", True); time.sleep(1); set_dev("light", False)
                    toggles += 1; nxt_light += 300; event = "light toggle"
                if now >= nxt_fan:
                    set_dev("fan", True); time.sleep(5); set_dev("fan", False)
                    toggles += 1; nxt_fan += 600; event = (event + "; " if event else "") + "fan toggle"
            except requests.RequestException:
                event += " (toggle failed)"
            polls += 1
            try:
                s = get_status()
                up = s["uptime_s"]
                if last_up is not None and up < last_up:
                    resets += 1; event += " RESET"
                last_up = up
                if not s["node_online"]:
                    offline += 1
                w.writerow([time.strftime("%H:%M:%S"), int(now - start), 1, up, int(s["node_online"]), s["wifi_rssi"], event])
            except requests.RequestException:
                fails += 1
                w.writerow([time.strftime("%H:%M:%S"), int(now - start), 0, "", "", "", event])
            f.flush()
            time.sleep(10)
    for dev in ("fan", "light"):
        try:
            set_dev(dev, False)
        except requests.RequestException:
            pass
    summary = (f"M-12: soak of {minutes} min, {polls} polls (10 s), {toggles} toggles\n"
               f"resets (uptime going backwards): {resets}\nfailed polls: {fails}\nnode-offline polls: {offline}\n")
    open(txt_path, "w").write(summary)
    print(summary + "saved " + os.path.normpath(csv_path))


def main():
    global HUB
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["cycles", "soak"])
    ap.add_argument("--hub", required=True)
    ap.add_argument("-n", type=int, default=20)
    ap.add_argument("--device", choices=["fan", "light"], default="fan")
    ap.add_argument("--hold", type=float, default=2.0, help="seconds per state in cycles mode")
    ap.add_argument("--minutes", type=int, default=120)
    a = ap.parse_args()
    HUB = a.hub.rstrip("/")
    cycles(a.n, a.device, a.hold) if a.mode == "cycles" else soak(a.minutes)


if __name__ == "__main__":
    main()
