"""Phone microphone test from a recording (no firewall / HTTPS needed).

  python phone_file_test.py order            # prints the 20 commands to read, in order
  python phone_file_test.py run <recording>  # recording = voice-memo file from the phone (m4a/mp3/wav/ogg/amr...)

Record 20 commands with the phone's voice recorder, one every ~3 s, in the printed order. The script splits the
recording at the pauses, posts every command to the gateway like the web page does (/api/voice_audio: ffmpeg,
loudest 1 s, level normalisation, hub model, same threshold) and compares with the order. Run with the gateway
tools/.venv python on the PC that runs the gateway (gateway on http://127.0.0.1:5000, VOICE_ON_HUB=1).
Writes docs/evidence/measurements/phone_file_<time>.csv/.txt.
"""
import random
import subprocess
import sys
import time
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import requests

GW = "http://127.0.0.1:5000/api/voice_audio"
OUT = Path(__file__).parent.parent / "docs" / "evidence" / "measurements"
PHRASE = {"bat_den": "BAT DEN", "tat_den": "TAT DEN", "bat_quat": "BAT QUAT", "tat_quat": "TAT QUAT"}
ORDER = [c for c in PHRASE for _ in range(5)]
random.Random(7).shuffle(ORDER)


def segments(x, sr=16000):
    """Voiced segments separated by >= 1.0 s of quiet; returns [(start, end)] in samples."""
    hop = sr // 100
    env = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2)) for i in range(0, len(x) - hop, hop)])
    floor = np.percentile(env, 20)
    thr = max(floor * 3.0, 150.0)
    voiced = env > thr
    segs, start, last = [], None, None
    for i, v in enumerate(voiced):
        if v:
            if start is None:
                start = i
            last = i
        elif start is not None and i - last > 100:      # 1.0 s of quiet closes the segment
            segs.append((start, last))
            start = None
    if start is not None:
        segs.append((start, last))
    segs = [(a, b) for a, b in segs if b - a >= 12]     # ignore clicks shorter than 0.12 s
    return [(a * hop, (b + 1) * hop) for a, b in segs]


def wav_bytes(y):
    tmp = Path(__file__).parent / "_phone_file_tmp.wav"
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(y.astype(np.int16).tobytes())
    b = tmp.read_bytes()
    tmp.unlink(missing_ok=True)
    return b


if len(sys.argv) < 2 or sys.argv[1] not in ("order", "run"):
    sys.exit(__doc__)
if sys.argv[1] == "order":
    for i, c in enumerate(ORDER, 1):
        print(f"{i:2d}. {PHRASE[c]}")
    sys.exit()

src = Path(sys.argv[2])
raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(src), "-f", "s16le", "-ac", "1",
                      "-ar", "16000", "pipe:1"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
segs = segments(x)
print(f"recording {len(x) / 16000:.1f} s, found {len(segs)} spoken commands (expected {len(ORDER)})")
if len(segs) != len(ORDER):
    print("Count differs: the comparison below shifts after the first missing/extra command. Re-record if so.")
rows = []
pad = np.zeros(8000, np.float32)                           # 0.5 s silence each side, like a 3 s browser take
for i, (a, b) in enumerate(segs[:len(ORDER)]):
    cmd = ORDER[i]
    clip = x[max(0, a - 3200):min(len(x), b + 3200)]
    clip = clip[:24000]                                    # keep at most 1.5 s around the word
    r = requests.post(GW, data=wav_bytes(np.concatenate([pad, clip, pad])), timeout=20)
    j = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    heard, conf, accepted = j.get("heard", ""), j.get("conf") or 0.0, r.status_code == 200
    if heard == cmd:
        res = "ok" if accepted else "low_conf"
    elif heard in PHRASE:
        res = "wrong"
    else:
        res = "other"
    rows.append((cmd, res, heard, conf))
    print(f"[{i + 1:2d}] {PHRASE[cmd]:9} -> {res:8} heard={heard or '-':9} conf={conf:.2f}", flush=True)
    time.sleep(1.8)                                        # hub cooldown 1.5 s
ok = sum(r[1] == "ok" for r in rows)
stamp = time.strftime("%Y%m%d_%H%M%S")
OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / f"phone_file_{stamp}.csv", "w") as f:
    f.write("trial,command,result,heard,conf\n")
    for i, r in enumerate(rows, 1):
        f.write(f"{i},{r[0]},{r[1]},{r[2]},{r[3]:.2f}\n")
lines = [f"phone recording test {stamp} ({src.name}): {ok}/{len(rows)} accepted correctly ({100 * ok / max(1, len(rows)):.0f} %)"]
for c in PHRASE:
    sub = [r for r in rows if r[0] == c]
    lines.append(f"  {c}: {sum(r[1] == 'ok' for r in sub)}/{len(sub)}")
for k in ("low_conf", "wrong", "other"):
    lines.append(f"  {k}: {sum(r[1] == k for r in rows)}")
(OUT / f"phone_file_{stamp}.txt").write_text("\n".join(lines) + "\n")
print("\n" + "\n".join(lines))
