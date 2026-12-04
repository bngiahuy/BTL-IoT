"""Second augmentation pass, aimed at the failures seen on the device (2026-12-12 hub test: 6/20 commands).

  python augment_v2.py [copies_per_command_clip]      # default 6; writes dataset/_upload_aug2/train/*.wav

What the device log showed and what this adds (only the TRAINING set is touched, the test set stays real):
  * peaks at full scale when speaking close      -> loud variants: target peak 3000..48000, hard-clipped at int16
  * word cut by the sliding 1 s window           -> cut-word negatives labelled 'unknown': only 20-50 % of the
    voiced part is inside the window, so a half word no longer scores bat_den / tat_den at 1.00
  * word position inside the window              -> whole word kept inside the window, any shift up to +-400 ms
  * few speakers (2)                             -> speed 0.85-1.15 (voice length / pitch) and a random
    first-order spectral tilt (different mic / voice colour)
  * background                                   -> real 'noise' clips mixed in at 5-25 dB SNR
Output names: label.aug2.<spk>.<nnn>.<k>.wav, so they are traceable and never confused with real clips.
"""
import random
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
SRC = HERE / "dataset" / "_upload" / "train"
OUT = HERE / "dataset" / "_upload_aug2" / "train"
SR, N = 16000, 16000
COMMANDS = ("bat_den", "tat_den", "bat_quat", "tat_quat")


def read(p):
    with wave.open(str(p), "rb") as w:
        assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)


def write(p, x):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.clip(x, -32768, 32767).astype(np.int16).tobytes())


def fix_len(x):
    return np.pad(x, (0, max(0, N - len(x))))[:N]


def voiced(x):
    """(start, end) sample of the voiced part from a 20 ms energy envelope, or None."""
    env = np.convolve(np.abs(x), np.ones(320) / 320, mode="same")
    floor, peak = np.percentile(env, 10), np.percentile(env, 98)
    if peak < 3 * floor + 50:
        return None
    idx = np.where(env > floor + 0.25 * (peak - floor))[0]
    return (int(idx[0]), int(idx[-1])) if len(idx) else None


def place(x, shift):
    """Move the clip by `shift` samples, zero fill (no wrap-around)."""
    y = np.zeros(N, np.float32)
    if shift >= 0:
        y[shift:] = x[:N - shift]
    else:
        y[:N + shift] = x[-shift:]
    return y


def colour(x, rng):
    """Speed/pitch change plus a random spectral tilt."""
    speed = rng.uniform(0.85, 1.15)
    x = np.interp(np.arange(0, len(x), speed), np.arange(len(x)), x)
    c = rng.uniform(-0.4, 0.8)
    return np.append(x[0], x[1:] - c * x[:-1])


def finish(x, noise, rng, peak_range=(3000, 48000)):
    snr = rng.uniform(5, 25)
    ps, pn = np.mean(x ** 2) + 1e-6, np.mean(noise ** 2) + 1e-6
    x = x + noise * np.sqrt(ps / (pn * 10 ** (snr / 10)))
    x = x * rng.uniform(*peak_range) / (np.max(np.abs(x)) + 1e-6)      # > 32767 clips, like the hub mic did
    return np.clip(x, -32768, 32767)


def command_clip(x, noise, rng):
    x = fix_len(colour(x, rng))
    v = voiced(x)
    if v is None:
        return finish(x, noise, rng)
    a, b = v
    lo, hi = max(-a, -6400), min(N - 1 - b, 6400)            # whole word stays inside the window
    return finish(place(x, rng.randint(min(lo, hi), max(lo, hi))), noise, rng)


def cut_clip(x, noise, rng):
    """Only 20-50 % of the word is in the window (head or tail cut off) -> label 'unknown'."""
    x = fix_len(colour(x, rng))
    v = voiced(x)
    if v is None:
        return None
    a, b = v
    if not 0.25 * SR < b - a < 0.85 * SR:                    # noisy clip: the voiced part is not trustworthy
        return None
    keep = rng.uniform(0.2, 0.5) * (b - a)
    shift = int(-(b - keep)) if rng.random() < 0.5 else int(N - a - keep)   # tail visible at the left / head at the right
    return finish(place(x, shift), noise, rng)


def plain_clip(x, noise, rng):
    """noise / unknown classes: random position, level and colour."""
    x = fix_len(colour(x, rng))
    return finish(place(x, rng.randint(-4000, 4000)), noise, rng, peak_range=(1500, 30000))


def main():
    copies = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    rng = random.Random(11)
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC.glob("*.wav"))
    noises = [fix_len(read(f)) for f in files if f.name.startswith("noise.")]
    counts = {}
    for f in files:
        parts = f.name.split(".")                            # label.spkN.sN.NNN.wav
        label, spk, num = parts[0], parts[1], parts[3]
        x = read(f)
        jobs = []
        if label in COMMANDS:
            jobs += [(label, command_clip)] * copies + [("unknown", cut_clip)] * 2
        else:
            jobs += [(label, plain_clip)] * 2
        for k, (lab, fn) in enumerate(jobs):
            y = fn(x, rng.choice(noises), rng)
            if y is None:
                continue
            write(OUT / f"{lab}.aug2.{spk}.{label}{num}.{k}.wav", y)
            counts[lab] = counts.get(lab, 0) + 1
    print(f"written to {OUT}: {counts}, total {sum(counts.values())}")


if __name__ == "__main__":
    main()
