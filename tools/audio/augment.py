"""Make extra TRAINING clips from the real recordings (data augmentation).

  python augment.py [copies_per_clip]      # default 4; writes dataset/_upload_aug/train/*.wav

Every new clip is derived from one real training recording by a random mix of: volume change (0.5-3x, the real
clips are quiet), time shift (+-200 ms), speed change (0.9-1.1x) and a background-noise clip from the
real 'noise' class added at 10-25 dB SNR. The TEST set is never augmented: it stays real recordings only, so the
accuracy measured on it is honest. Report this in the data description (README / report).
"""
import random
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
SRC = HERE / "dataset" / "_upload" / "train"
OUT = HERE / "dataset" / "_upload_aug" / "train"
SR, N = 16000, 16000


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


def make(x, noises, rng):
    speed = rng.uniform(0.9, 1.1)
    x = np.interp(np.arange(0, len(x), speed), np.arange(len(x)), x)       # speed / pitch change
    shift = rng.randint(-3200, 3200)                                        # +-200 ms
    x = fix_len(np.roll(np.pad(x, (0, N)), shift)[:N] if shift >= 0 else np.roll(np.pad(x, (N, 0)), shift)[-N:])
    x = x * rng.uniform(0.5, 3.0)
    n = rng.choice(noises)
    snr = rng.uniform(10, 25)
    ps, pn = np.mean(x ** 2) + 1e-6, np.mean(n ** 2) + 1e-6
    return x + n * np.sqrt(ps / (pn * 10 ** (snr / 10)))


def main():
    copies = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    rng = random.Random(7)
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC.glob("*.wav"))
    noises = [fix_len(read(f)) for f in files if f.name.startswith("noise.")]
    count = 0
    for f in files:
        x = fix_len(read(f))
        for k in range(copies):
            parts = f.name.split(".")                     # label.spkN.sN.NNN.wav
            write(OUT / f"{parts[0]}.aug.{parts[1]}.{parts[3]}.{k}.wav", make(x, noises, rng))
            count += 1
    print(f"{count} augmented clips written to {OUT}")


if __name__ == "__main__":
    main()
