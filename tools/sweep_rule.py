"""Replay the firmware decision rule offline on the per-window scores saved by loop_test.py.

  python sweep_rule.py [loop_test_<time>_windows.json]      # default: the newest one

Firmware rule (kws.cpp): a window is a command if its top class is bat_*/tat_* with score >= threshold; the same
command in N consecutive windows (250 ms apart) fires it. Sweeps threshold x N and prints, for the real test clips
played through the speaker: correct / wrong / none for the 4 commands and false triggers on noise+unknown clips.
Pick the row with no false triggers and the most correct commands, then set it in firmware (state.h / kws.cpp).
"""
import json
import sys
from pathlib import Path

OUT = Path(__file__).parent.parent / "docs" / "evidence" / "measurements"
COMMANDS = ("bat_den", "tat_den", "bat_quat", "tat_quat")


def fired(windows, thr, need):
    """Label of the first command that the rule would fire for this clip, or None."""
    last, run = None, 0
    for w in windows:
        top = max(w, key=w.get) if w else None
        if top in COMMANDS and w[top] >= thr:
            run = run + 1 if top == last else 1
            last = top
            if run >= need:
                return top
        else:
            last, run = None, 0
    return None


def count_fires(windows, thr, need, cooldown=6):
    """How many times the rule would fire over a long recording (cooldown 6 windows = 1.5 s)."""
    n, i = 0, 0
    while i < len(windows):
        f = fired(windows[i:], thr, need)
        if f is None:
            break
        n += 1
        # advance past the firing window plus the cooldown
        last, run = None, 0
        for j in range(i, len(windows)):
            w = windows[j]
            top = max(w, key=w.get) if w else None
            if top in COMMANDS and w[top] >= thr:
                run = run + 1 if top == last else 1
                last = top
                if run >= need:
                    i = j + 1 + cooldown
                    break
            else:
                last, run = None, 0
    return n


def main():
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted(OUT.glob("loop_test_*_windows.json"))[-1]
    clips = json.loads(p.read_text(encoding="utf-8"))
    cmd = [c for c in clips if c["label"] in COMMANDS]
    oth = [c for c in clips if c["label"] not in COMMANDS]
    print(f"{p.name}: {len(cmd)} command clips, {len(oth)} noise/unknown clips")
    print(" thr  N | correct  wrong  none | false triggers (count; 'talk' = 20 s of speech)")
    for need in (1, 2, 3):
        for thr in (0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9):
            res = [fired(c["windows"], thr, need) for c in cmd]
            ok = sum(r == c["label"] for r, c in zip(res, cmd))
            wrong = sum(r is not None and r != c["label"] for r, c in zip(res, cmd))
            ft = sum(count_fires(c["windows"], thr, need) for c in oth)
            print(f" {thr:.2f}  {need} | {ok:4d}/{len(cmd)} {wrong:5d} {len(cmd) - ok - wrong:5d} | {ft} in {len(oth)} clip(s)")


if __name__ == "__main__":
    main()
