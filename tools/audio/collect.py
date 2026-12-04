#!/usr/bin/env python3
"""Voice dataset collection tool (guide section 7.11).

Reads the PCM stream sent by the hub capture firmware over USB serial and writes
labelled 16 kHz / mono / 16-bit WAV files:  dataset/<label>/<label>.<speaker>.<session>.<nnn>.wav

Examples
  python collect.py --port COM5 --monitor
  # one clip per Enter press (slow, very clean)
  python collect.py --port COM5 --speaker an --session s1 --count 30 --labels bat_den tat_den
  # long takes: repeat the word every ~2 s for 40 s; the tool cuts one 1 s clip per utterance
  python collect.py --port COM5 --speaker an --session s1 --auto 40 --count 100 --labels bat_den tat_den
  # background and other speech: the take is chopped into consecutive 1 s clips
  python collect.py --port COM5 --speaker an --session s1 --auto 60 --count 200 --labels noise unknown
"""
import argparse
import array
import glob
import os
import time
import wave

from serial_frames import parse_frames

SAMPLE_RATE = 16000
BAUD = 921600


class Recorder:
    """Pulls frames from a serial-like object (needs read, in_waiting, reset_input_buffer)."""

    def __init__(self, ser):
        self.ser = ser
        self.buf = bytearray()
        self.last_seq = None

    def _pump(self):
        data = self.ser.read(self.ser.in_waiting or 1)
        if data:
            self.buf.extend(data)
        return parse_frames(self.buf)

    def flush(self):
        self.ser.reset_input_buffer()
        self.buf.clear()
        self.last_seq = None

    def record(self, seconds):
        """Return (pcm_bytes, lost_frames) for the next `seconds` of audio."""
        need = int(seconds * SAMPLE_RATE) * 2
        pcm = bytearray()
        lost = 0
        while len(pcm) < need:
            for seq, payload in self._pump():
                if self.last_seq is not None:
                    lost += (seq - self.last_seq - 1) & 0xFFFF
                self.last_seq = seq
                pcm.extend(payload)
        return bytes(pcm[:need]), lost


def to_samples(pcm):
    s = array.array("h")
    s.frombytes(pcm)                      # little-endian host assumed (x86 / ARM PCs)
    return s


def level(pcm):
    s = to_samples(pcm)
    if not s:
        return 0, 0.0
    peak = max(abs(v) for v in s)
    rms = (sum(v * v for v in s) / len(s)) ** 0.5
    return peak, rms


def crop_peak(pcm, seconds=1.0):
    """Cut a window of `seconds` centred on the loudest 20 ms of the recording."""
    s = to_samples(pcm)
    n = int(seconds * SAMPLE_RATE)
    if len(s) <= n:
        return pcm
    chunk = SAMPLE_RATE // 50
    best, best_e = 0, -1
    for start in range(0, len(s) - chunk + 1, chunk):
        e = sum(v * v for v in s[start:start + chunk])
        if e > best_e:
            best, best_e = start, e
    begin = min(max(best + chunk // 2 - n // 2, 0), len(s) - n)
    return s[begin:begin + n].tobytes()


def crop_center(pcm, seconds=1.0):
    s = to_samples(pcm)
    n = int(seconds * SAMPLE_RATE)
    if len(s) <= n:
        return pcm
    begin = (len(s) - n) // 2
    return s[begin:begin + n].tobytes()


FRAME = SAMPLE_RATE // 50          # 20 ms


def frame_rms(s):
    out = []
    for start in range(0, len(s) - FRAME + 1, FRAME):
        seg = s[start:start + FRAME]
        out.append((sum(v * v for v in seg) / FRAME) ** 0.5)
    return out


def segment_utterances(pcm, seconds=1.0, threshold=0.0, min_len=0.08, max_len=0.95, hang=0.2):
    """Find isolated utterances in a long take; return 1 s clips centred on each one.

    An utterance is a run of loud 20 ms frames (RMS above `threshold`; 0 = automatic:
    4 x the quiet floor, at least 60). Skipped: clicks that are too short, utterances that are
    too long to fit in the window, events too close to the recording edges, and windows whose
    first or last 40 ms are loud (a word cut off, or a neighbour too close: leave 1.5-2 s
    between utterances). Words closer than 0.2 s merge into one event and are skipped as too long.
    """
    s = to_samples(pcm)
    n = int(seconds * SAMPLE_RATE)
    e = frame_rms(s)
    if not e:
        return []
    if threshold <= 0:
        floor = sorted(e)[len(e) // 5]            # 20th percentile = quiet floor
        threshold = max(4 * floor, 60.0)
    hang_frames = int(hang * 50)
    events = []
    start, last, quiet = None, 0, 0
    for i, v in enumerate(e):
        if v >= threshold:
            if start is None:
                start = i
            last, quiet = i, 0
        elif start is not None:
            quiet += 1
            if quiet > hang_frames:
                events.append((start, last + 1))
                start = None
    if start is not None:
        events.append((start, last + 1))

    clips = []
    for a, b in events:
        dur = (b - a) / 50
        if dur < min_len or dur > max_len:
            continue
        mid = ((a + b) // 2) * FRAME + FRAME // 2
        begin = mid - n // 2
        if begin < 0 or begin + n > len(s):
            continue
        win_a, win_b = begin // FRAME, (begin + n) // FRAME
        if any(v >= threshold for v in e[win_a:win_a + 2] + e[win_b - 2:win_b]):
            continue
        clips.append(s[begin:begin + n].tobytes())
    return clips


def chop(pcm, seconds=1.0):
    """Cut a take into consecutive clips (used for background noise and 'unknown' speech)."""
    n = int(seconds * SAMPLE_RATE) * 2
    return [pcm[i:i + n] for i in range(0, len(pcm) - n + 1, n)]


def save_wav(path, pcm):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm)


def monitor(rec):
    """Live level meter: use it to check the microphone and to choose AUDIO_GAIN_SHIFT."""
    rec.flush()
    print("Level meter (Ctrl+C to stop). Speak normally: peaks should reach ~3000-20000, never 32767.")
    while True:
        pcm, lost = rec.record(0.25)
        peak, rms = level(pcm)
        bar = "#" * min(60, peak // 600)
        print(f"peak {peak:6d}  rms {rms:8.1f}  lost {lost:3d}  {bar}")


def collect(rec, args):
    for label in args.labels:
        folder = os.path.join(args.out, label)
        prefix = f"{label}.{args.speaker}.{args.session}."
        existing = len(glob.glob(os.path.join(folder, prefix + "*.wav")))
        for k in range(args.count):
            idx = existing + k + 1
            while True:
                input(f"[{label} {k + 1}/{args.count}] press Enter, then say / make it ... ")
                time.sleep(0.2)
                rec.flush()
                print("  recording ...")
                pcm, lost = rec.record(args.window)
                if label == "noise":
                    clip = crop_center(pcm, 1.0)
                else:
                    clip = crop_peak(pcm, 1.0)
                peak, rms = level(clip)
                if lost:
                    print(f"  {lost} frame(s) lost, recording discarded: try again")
                    continue
                if peak >= 32000:
                    print("  clipping: increase AUDIO_GAIN_SHIFT (lower gain) in audio_frontend.h")
                if peak < 300 and label != "noise":
                    print("  very quiet: speak closer or check the microphone")
                path = os.path.join(folder, f"{prefix}{idx:03d}.wav")
                save_wav(path, clip)
                print(f"  saved {path}  peak {peak}  rms {rms:.0f}")
                break


def collect_auto(rec, args):
    for label in args.labels:
        folder = os.path.join(args.out, label)
        prefix = f"{label}.{args.speaker}.{args.session}."
        idx = len(glob.glob(os.path.join(folder, prefix + "*.wav")))
        saved = 0
        while saved < args.count:
            if label in ("noise", "unknown"):
                msg = "make the background sound / read other words aloud, non-stop"
            else:
                msg = "say it every ~2 s"
            input(f"[{label} {saved}/{args.count}] press Enter, then {msg} for {args.auto:.0f} s ... ")
            time.sleep(0.2)
            rec.flush()
            print("  recording ...")
            pcm, lost = rec.record(args.auto)
            if lost:
                print(f"  {lost} frame(s) lost, take discarded: try again")
                continue
            if label in ("noise", "unknown"):
                clips = chop(pcm)
            else:
                clips = segment_utterances(pcm, threshold=args.threshold)
            for clip in clips:
                idx += 1
                save_wav(os.path.join(folder, f"{prefix}{idx:03d}.wav"), clip)
            saved += len(clips)
            peak, _ = level(pcm)
            print(f"  {len(clips)} clip(s) saved ({saved}/{args.count}), take peak {peak}")
            if peak >= 32000:
                print("  clipping: increase AUDIO_GAIN_SHIFT (lower gain) in audio_frontend.h")
            if label not in ("noise", "unknown") and not clips:
                print("  nothing detected: speak louder / closer, pause ~2 s between words, or lower --threshold")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", required=True, help="serial port, e.g. COM5 or /dev/ttyACM0")
    ap.add_argument("--monitor", action="store_true", help="show a live level meter and exit")
    ap.add_argument("--labels", nargs="+", default=["bat_den", "tat_den", "bat_quat", "tat_quat", "noise", "unknown"])
    ap.add_argument("--count", type=int, default=30, help="clips per label in this run")
    ap.add_argument("--speaker", default="spk1")
    ap.add_argument("--session", default="s1")
    ap.add_argument("--window", type=float, default=2.0, help="seconds recorded before cropping to 1 s")
    ap.add_argument("--auto", type=float, default=0.0,
                    help="long-take mode: seconds per take (e.g. 40); cuts clips automatically")
    ap.add_argument("--threshold", type=float, default=0.0,
                    help="auto mode: RMS threshold for an utterance (0 = automatic)")
    ap.add_argument("--out", default="dataset")
    args = ap.parse_args()

    import serial                         # pip install pyserial
    # Set DTR/RTS low before opening: the default (both high) resets the ESP32-S3 USB port into download mode.
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout, ser.dtr, ser.rts = args.port, BAUD, 0.1, False, False
    ser.open()
    rec = Recorder(ser)
    try:
        if args.monitor:
            monitor(rec)
        elif args.auto > 0:
            collect_auto(rec, args)
        else:
            collect(rec, args)
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        ser.close()


if __name__ == "__main__":
    main()
