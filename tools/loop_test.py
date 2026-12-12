"""Closed-loop device test with no human: play the REAL test-set clips through the PC speaker, the hub hears them
on its own mic, and the hub serial log says what it did.

  python loop_test.py COM5 [--peak 14000] [--reps 1] [--list]

* Test clips: tools/audio/dataset/_upload/test/*.wav (real recordings, never used for training).
* Every clip is rescaled to --peak (16-bit units) so the playback level is comparable to speech at the mic;
  the hub's [DBG] lines report the level it actually heard (rms / peak), printed per clip so the speaker
  volume can be corrected (a person 20-30 cm away gave rms ~900-8800, peak up to 32767).
* Result per command clip: ok (right device + state), wrong (another command applied), none (nothing applied).
  noise / unknown clips must give 'none'; any applied command there is a false trigger.
* Writes docs/evidence/measurements/loop_test_<time>.csv and .txt.
Needs the hub next to the speaker, a quiet room and the PC volume set once (start with ~40-50 %).
"""
import argparse
import json
import re
import tempfile
import time
import wave
import winsound
from pathlib import Path

import numpy as np
import serial

HERE = Path(__file__).parent
TEST = HERE / "audio" / "dataset" / "_upload" / "test"
OUT = HERE.parent / "docs" / "evidence" / "measurements"
EXPECT = {"bat_den": ("light", 1), "tat_den": ("light", 0), "bat_quat": ("fan", 1), "tat_quat": ("fan", 0)}
SR = 16000
DBG_OK = re.compile(r"^\[DBG\]( \w+=\d\.\d\d)+ \| rms=\d+ peak=\d+$")


def load(p):
    with wave.open(str(p), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)


def play_file(x, peak, tmp):
    x = x * (peak / (np.max(np.abs(x)) + 1e-6))
    pad = np.zeros(int(1.2 * SR), np.float32)                       # silence so the whole 1 s window sees the word
    y = np.concatenate([pad, x, pad]).clip(-32768, 32767).astype(np.int16)
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())
    winsound.PlaySound(tmp, winsound.SND_FILENAME | winsound.SND_ASYNC)
    return len(y) / SR


def listen(ser, seconds):
    acts, rms, peak = [], 0, 0
    best = {}                                  # highest score per class over all windows of this clip
    listen.windows = []                        # every window, in order (for offline rule sweeps)
    end = time.time() + seconds
    while time.time() < end:
        line = ser.readline().decode(errors="replace").strip()
        if line.startswith("[ACT]") and "src=voice" in line:
            acts.append((line.split("device=")[1].split()[0], int(line.split("on=")[1].split()[0])))
        elif line.startswith("[DBG]") and "rms=" in line:
            if not DBG_OK.match(line):          # a garbled serial line: skip it
                continue
            win = {k: float(v) for k, v in re.findall(r"(\w+)=(\d\.\d\d)", line.split("|")[0])}
            listen.windows.append(win)
            for k, v in win.items():
                best[k] = max(best.get(k, 0.0), v)
            rms = max(rms, int(re.search(r"rms=(\d+)", line).group(1)))
            peak = max(peak, int(re.search(r"peak=(\d+)", line).group(1)))
    listen.best = best
    return acts, rms, peak


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--peak", type=float, default=14000)
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--calibrate", action="store_true", help="loop one clip and print the level the hub hears")
    a = ap.parse_args()
    clips = sorted(TEST.glob("*.wav"))
    if a.list:
        print(len(clips), "test clips");  return
    ser = serial.Serial(a.port, 115200, timeout=0.3)
    time.sleep(2); ser.reset_input_buffer()
    tmp = str(Path(tempfile.gettempdir()) / "loop_test_clip.wav")
    if a.calibrate:                       # adjust PC volume / distance until rms is ~1000-5000 and peak < 30000
        x = load(clips[0])
        while True:
            dur = play_file(x, a.peak, tmp)
            _, rms, peak = listen(ser, dur + 0.5)
            print(f"hub hears rms={rms:5d} peak={peak:5d}", flush=True)
    rows, wins = [], []
    for rep in range(a.reps):
        for f in clips:
            label = f.name.split(".")[0]
            dur = play_file(load(f), a.peak, tmp)
            acts, rms, peak = listen(ser, dur + 1.3)
            if label in EXPECT:
                res = "none" if not acts else ("ok" if EXPECT[label] in acts else "wrong")
            else:
                res = "ok" if not acts else "false_trigger"
            rows.append((f.name, label, res, acts, rms, peak))
            wins.append({"clip": f.name, "label": label, "windows": listen.windows})
            cmds = {k: v for k, v in listen.best.items() if k not in ("noise", "unknown")}
            top = max(cmds, key=cmds.get) if cmds else "-"
            mine = listen.best.get(label, 0.0)
            print(f"{f.name:30} {res:13} rms={rms:5d} peak={peak:5d} best={top}:{cmds.get(top, 0):.2f} own={mine:.2f} {acts}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    cmd = [r for r in rows if r[1] in EXPECT]
    oth = [r for r in rows if r[1] not in EXPECT]
    ok = sum(r[2] == "ok" for r in cmd)
    lines = [f"loop test {stamp} (peak={a.peak:.0f}, reps={a.reps}): commands {ok}/{len(cmd)} correct ({100 * ok / max(1, len(cmd)):.0f} %)"]
    for c in EXPECT:
        sub = [r for r in cmd if r[1] == c]
        lines.append(f"  {c}: {sum(r[2] == 'ok' for r in sub)}/{len(sub)}")
    lines.append(f"  none: {sum(r[2] == 'none' for r in cmd)}, wrong: {sum(r[2] == 'wrong' for r in cmd)}")
    lines.append(f"  noise/unknown clips with a false trigger: {sum(r[2] == 'false_trigger' for r in oth)}/{len(oth)}")
    lines.append(f"  mic level heard: median rms {int(np.median([r[4] for r in rows]))}, median peak {int(np.median([r[5] for r in rows]))}")
    (OUT / f"loop_test_{stamp}_windows.json").write_text(json.dumps(wins), encoding="utf-8")
    (OUT / f"loop_test_{stamp}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(OUT / f"loop_test_{stamp}.csv", "w", encoding="utf-8") as fh:
        fh.write("clip,label,result,applied,rms,peak\n")
        for r in rows:
            fh.write(f"{r[0]},{r[1]},{r[2]},\"{r[3]}\",{r[4]},{r[5]}\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
