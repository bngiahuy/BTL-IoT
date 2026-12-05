"""Digital check of the laptop/phone voice path (no microphone): POST the real test-set clips to the gateway
exactly like the web page does (/api/voice_audio), the gateway crops 1 s, the hub model decides.

  python phone_path_test.py [peak]        # gateway must run on this PC with VOICE_ON_HUB=1; default peak 10000
"""
import sys
import time
import wave
from pathlib import Path

import numpy as np
import requests

TEST = Path(__file__).parent / "audio" / "dataset" / "_upload" / "test"
GW = "http://127.0.0.1:5000/api/voice_audio"
COMMANDS = ("bat_den", "tat_den", "bat_quat", "tat_quat")
peak = float(sys.argv[1]) if len(sys.argv) > 1 else 10000
ok = wrong = none = fp = 0
n_cmd = n_oth = 0
for f in sorted(TEST.glob("*.wav")):
    label = f.name.split(".")[0]
    with wave.open(str(f), "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    x = x * (peak / (np.max(np.abs(x)) + 1e-6))
    pad = np.zeros(8000, np.float32)                      # 0.5 s of silence each side, like a 3 s browser take
    y = np.concatenate([pad, x, pad]).astype(np.int16)
    tmp = Path(__file__).parent / "_phone_tmp.wav"
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(y.tobytes())
    r = requests.post(GW, data=tmp.read_bytes(), timeout=20)
    j = r.json()
    heard, accepted = j.get("heard", ""), r.status_code == 200
    if label in COMMANDS:
        n_cmd += 1
        if accepted and heard == label: ok += 1
        elif accepted: wrong += 1
        else: none += 1
    else:
        n_oth += 1
        fp += accepted
    print(f"{f.name:30} -> {heard or '-':9} conf={j.get('conf') or 0:.2f} {'ACCEPTED' if accepted else 'rejected'}")
    time.sleep(1.7)                                       # hub cooldown 1.5 s
tmp.unlink(missing_ok=True)
print(f"\ncommands: {ok}/{n_cmd} correct, {wrong} wrong, {none} not accepted; noise/unknown accepted as a command: {fp}/{n_oth}")
