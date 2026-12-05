"""Guided on-device voice test (M-07): the script tells you which command to say, then reads the hub log.

  python voice_test.py COM5 [trials_per_command]      # default 5

For each trial it shows 'SAY: <command>', waits 3.5 s and checks the hub serial log for the [ACT] line the
voice command produced. Outcomes: ok (right device + state), wrong (another command was applied), none (nothing
applied). Then a 20 s free-talk phase counts commands applied by mistake (false triggers). Writes
docs/evidence/measurements/voice_test_<time>.csv/.txt.
"""
import json
import random
import re
import sys
import time
from pathlib import Path

import serial

PHRASE = {"bat_den": "bat den", "tat_den": "tat den", "bat_quat": "bat quat", "tat_quat": "tat quat"}
EXPECT = {"bat_den": ("light", 1), "tat_den": ("light", 0), "bat_quat": ("fan", 1), "tat_quat": ("fan", 0)}
OUT = Path(__file__).parent.parent / "docs" / "evidence" / "measurements"


DBG_OK = re.compile(r"^\[DBG\]( \w+=\d\.\d\d)+ \| rms=\d+ peak=\d+$")
WINDOWS = []        # every [DBG] window of the current phase, saved for sweep_rule.py


def acts(ser, seconds):
    """Return the voice [ACT] results seen within `seconds`: [(device, on)]."""
    got, end = [], time.time() + seconds
    while time.time() < end:
        line = ser.readline().decode(errors="replace").strip()
        if DBG_OK.match(line):
            WINDOWS.append({k: float(v) for k, v in re.findall(r"(\w+)=(\d\.\d\d)", line.split("|")[0])})
        if line.startswith("[ACT]") and "src=voice" in line:
            dev = line.split("device=")[1].split()[0]
            on = int(line.split("on=")[1].split()[0])
            got.append((dev, on))
    return got


def main():
    port = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    ser = serial.Serial(port, 115200, timeout=0.5)
    trials = [c for c in PHRASE for _ in range(n)]
    random.Random(3).shuffle(trials)
    rows, saved = [], []
    print("Stand 20-30 cm from the mic. Say the command when you see SAY. Starting in 5 s...")
    time.sleep(5)
    ser.reset_input_buffer()
    for i, cmd in enumerate(trials, 1):
        print(f"[{i:2d}/{len(trials)}] SAY: {PHRASE[cmd].upper()}", flush=True)
        WINDOWS.clear()
        got = acts(ser, 3.5)
        got += acts(ser, 1.0)      # short pause (the word may end late)
        saved.append({"clip": f"trial{i}", "label": cmd, "windows": list(WINDOWS)})
        res = "none" if not got else ("ok" if EXPECT[cmd] in got else "wrong")
        rows.append((cmd, res, got))
        print(f"        -> {res}  {got}")
    print("\nNow talk normally (anything that is NOT a command) for 20 s...", flush=True)
    WINDOWS.clear()
    false = acts(ser, 20)
    saved.append({"clip": "talk", "label": "talk", "windows": list(WINDOWS)})
    print(f"false triggers while talking: {len(false)} {false}")
    ok = sum(r[1] == "ok" for r in rows)
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    with open(OUT / f"voice_test_{stamp}.csv", "w", encoding="utf-8") as f:
        f.write("trial,command,result,applied\n")
        for i, (c, r, g) in enumerate(rows, 1):
            f.write(f"{i},{c},{r},\"{g}\"\n")
    per = {c: (sum(1 for r in rows if r[0] == c and r[1] == 'ok'), sum(1 for r in rows if r[0] == c)) for c in PHRASE}
    summary = [f"voice test {stamp}: {ok}/{len(rows)} commands applied correctly ({100 * ok / len(rows):.0f} %)"]
    summary += [f"  {c}: {a}/{b}" for c, (a, b) in per.items()]
    summary += [f"  none: {sum(r[1] == 'none' for r in rows)}, wrong: {sum(r[1] == 'wrong' for r in rows)}",
                f"  false triggers in 20 s of normal talking: {len(false)}"]
    (OUT / f"voice_test_{stamp}_windows.json").write_text(json.dumps(saved), encoding="utf-8")
    (OUT / f"voice_test_{stamp}.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
