"""Mic check: record from the hub mic, show the level, then play it back on the PC (Windows).

Hub must run the capture firmware (pio run -e capture -t upload, then replug).

  python mic_echo.py --port COM5            # 3 s, Enter to repeat, Ctrl+C to quit
  python mic_echo.py --port COM5 -s 5

Healthy mic: silence peak ~1000, speech 3000-20000. Peak stuck at 32768 in silence = wiring/power fault.
Each take is also saved as echo.wav.
"""
import argparse
import os
import winsound

import serial

from collect import BAUD, Recorder, level, save_wav


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("-s", "--seconds", type=float, default=3.0)
    args = ap.parse_args()
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout, ser.dtr, ser.rts = args.port, BAUD, 0.1, False, False
    ser.open()
    rec = Recorder(ser)
    try:
        while True:
            input(f"Enter = record {args.seconds:g} s (Ctrl+C to quit) ")
            rec.flush()
            print("  speak now...")
            pcm, lost = rec.record(args.seconds)
            peak, rms = level(pcm)
            verdict = ("BROKEN: clipping in every frame" if peak >= 32767 and rms > 2000
                       else "DEAD: all zeros, mic not powered or SD not connected" if peak < 50 else "ok")
            print(f"  peak {peak}  rms {rms:.0f}  lost {lost}  -> {verdict}; playing back")
            save_wav(os.path.abspath("echo.wav"), pcm)
            winsound.PlaySound("echo.wav", winsound.SND_FILENAME)
    except (KeyboardInterrupt, EOFError):
        print("\nbye")
    finally:
        ser.close()


if __name__ == "__main__":
    main()
