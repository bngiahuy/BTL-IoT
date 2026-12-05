"""Guided test of the laptop / phone microphone path (M-07, phone factor).

  python phone_mic_test.py [per_command=5] [gateway=http://127.0.0.1:5000]

Prompts 'SAY: <command>'. For each prompt press the mic button on the gateway page, say the command within the
3 s recording, and the script reads the result from the gateway's /api/voice_log (which model label the hub heard,
its confidence, and whether it was accepted). Keep the laptop a few metres from the hub, so the hub's own mic does
not also hear the command (its 1.5 s cooldown would reject the phone result).
Outcomes: ok (right label, accepted), low_conf (right label below the threshold), wrong (another command),
other (heard noise/unknown), none (nothing arrived within 12 s).
Writes docs/evidence/measurements/phone_mic_<time>.csv/.txt.
"""
import random
import sys
import time
import winsound
from pathlib import Path

import requests

PHRASE = {"bat_den": "bat den", "tat_den": "tat den", "bat_quat": "bat quat", "tat_quat": "tat quat"}
OUT = Path(__file__).parent.parent / "docs" / "evidence" / "measurements"
n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
gw = (sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:5000").rstrip("/")   # gateway uses a self-signed cert with GATEWAY_HTTPS=1
requests.packages.urllib3.disable_warnings()


def phone_rows():
    return [r for r in requests.get(gw + "/api/voice_log", timeout=5, verify=False).json() if r["mic"] == "phone"]


trials = [c for c in PHRASE for _ in range(n)]
random.Random(5).shuffle(trials)
seen = max((r["ts"] for r in phone_rows()), default=0)
rows = []
print("For each SAY: click the mic button on the page, then speak. Starting in 5 s...")
time.sleep(5)
for i, cmd in enumerate(trials, 1):
    winsound.Beep(880, 250)                      # reminder: click the mic button now
    print(f"[{i:2d}/{len(trials)}] SAY: {PHRASE[cmd].upper()}  (click the mic, then speak)", flush=True)
    new, end = None, time.time() + 12
    while time.time() < end and new is None:
        time.sleep(0.4)
        fresh = [r for r in phone_rows() if r["ts"] > seen]
        if fresh:
            new = min(fresh, key=lambda r: r["ts"])
    if new is None:
        res, heard, conf = "none", "", 0.0
    else:
        seen = new["ts"]
        heard, conf = new["heard"], new["conf"] or 0.0
        accepted = new["result"] != "rejected"
        if heard == cmd:
            res = "ok" if accepted else "low_conf"
        elif heard in PHRASE:
            res = "wrong"
        else:
            res = "other"
    rows.append((cmd, res, heard, conf))
    print(f"        -> {res}  heard={heard or '-'} conf={conf:.2f}")
    time.sleep(2.5)                              # lets the previous recording finish before the next prompt
ok = sum(r[1] == "ok" for r in rows)
stamp = time.strftime("%Y%m%d_%H%M%S")
OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / f"phone_mic_{stamp}.csv", "w", encoding="utf-8") as f:
    f.write("trial,command,result,heard,conf\n")
    for i, (c, r, h, cf) in enumerate(rows, 1):
        f.write(f"{i},{c},{r},{h},{cf:.2f}\n")
lines = [f"phone/laptop mic test {stamp}: {ok}/{len(rows)} accepted correctly ({100 * ok / len(rows):.0f} %)"]
for c in PHRASE:
    lines.append(f"  {c}: {sum(1 for r in rows if r[0] == c and r[1] == 'ok')}/{sum(1 for r in rows if r[0] == c)}")
for k in ("low_conf", "wrong", "other", "none"):
    lines.append(f"  {k}: {sum(r[1] == k for r in rows)}")
(OUT / f"phone_mic_{stamp}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
