"""Cut phone/PC recordings into dataset clips, exactly like collect.py does for the hub mic.

Record one take per label on the phone (any app, any format: m4a, mp3, wav ...):
commands = say the word every ~2 s; noise / unknown = continuous sound or other speech.
Copy the files to the PC, then:

  python import_phone.py --label bat_den --speaker spk1 --session p1 take1.m4a take2.m4a

Clips land in dataset/<label>/<label>.<speaker>.<session>.<nnn>.wav (16 kHz mono 16-bit).
Use a session name starting with "p" so phone clips can be told apart from hub-mic clips.
"""
import argparse
import glob
import os
import subprocess

import imageio_ffmpeg  # bundles an ffmpeg binary: pip install imageio-ffmpeg

from collect import SAMPLE_RATE, chop, level, save_wav, segment_utterances


def decode(path):
    """Any audio file -> raw 16 kHz mono signed 16-bit PCM bytes."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", path,
           "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "s16le", "-"]
    return subprocess.run(cmd, capture_output=True, check=True).stdout


def import_file(path, label, speaker, session, out="dataset", threshold=0.0):
    pcm = decode(path)
    clips = chop(pcm) if label in ("noise", "unknown") else segment_utterances(pcm, threshold=threshold)
    folder = os.path.join(out, label)
    prefix = f"{label}.{speaker}.{session}."
    idx = len(glob.glob(os.path.join(folder, prefix + "*.wav")))
    for clip in clips:
        idx += 1
        save_wav(os.path.join(folder, f"{prefix}{idx:03d}.wav"), clip)
    return len(clips), level(pcm)[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--label", required=True)
    ap.add_argument("--speaker", default="spk1")
    ap.add_argument("--session", default="p1")
    ap.add_argument("--threshold", type=float, default=0.0, help="RMS threshold (0 = automatic)")
    ap.add_argument("--out", default="dataset")
    args = ap.parse_args()
    for f in args.files:
        n, peak = import_file(f, args.label, args.speaker, args.session, args.out, args.threshold)
        print(f"{f}: {n} clip(s), peak {peak}")
        if n == 0 and args.label not in ("noise", "unknown"):
            print("  nothing detected: pause ~2 s between words, speak closer, or lower --threshold")


if __name__ == "__main__":
    main()
