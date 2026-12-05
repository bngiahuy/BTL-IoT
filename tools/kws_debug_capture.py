"""Prompts a phrase every 5 s and logs the model's per-window scores from the hub ([DBG] lines).
  python kws_debug_capture.py COM5   ->  docs/evidence/measurements/kws_debug_<time>.log
Silence first (5 s) shows the noise floor; then each command x2; then 'xin chao' (normal talk) x2.
"""
import sys, time
from pathlib import Path
import serial

SEQ = ["(SILENCE - say nothing)", "BAT DEN", "BAT DEN", "TAT DEN", "TAT DEN", "BAT QUAT", "BAT QUAT",
       "TAT QUAT", "TAT QUAT", "xin chao cac ban (normal talk)", "hom nay troi dep (normal talk)"]
out = Path(__file__).parent.parent / "docs" / "evidence" / "measurements" / f"kws_debug_{time.strftime('%Y%m%d_%H%M%S')}.log"
out.parent.mkdir(parents=True, exist_ok=True)
ser = serial.Serial(sys.argv[1], 115200, timeout=0.3)
time.sleep(2); ser.reset_input_buffer()
with open(out, "w", encoding="utf-8") as f:
    for phrase in SEQ:
        print(f"SAY: {phrase}", flush=True)
        f.write(f"### {phrase}\n")
        end = time.time() + 5
        while time.time() < end:
            l = ser.readline().decode(errors="replace").strip()
            if l.startswith(("[DBG]", "[ACT]", "[KWS]")):
                f.write(l + "\n")
print("done ->", out)
