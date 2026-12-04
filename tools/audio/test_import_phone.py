import array
import math
import wave

from import_phone import import_file


def test_phone_take_cut_into_16k_mono_clips(tmp_path):
    # 44.1 kHz stereo like a phone: 3 tone "words" of 0.4 s, 2 s apart, in 7 s of silence
    rate, src = 44100, tmp_path / "take.wav"
    s = array.array("h", [0] * (rate * 7 * 2))
    for start in (1.0, 3.0, 5.0):
        for i in range(int(0.4 * rate)):
            v = int(8000 * math.sin(2 * math.pi * 440 * i / rate))
            j = int((start + i / rate) * rate) * 2
            s[j] = s[j + 1] = v
    with wave.open(str(src), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(s.tobytes())

    n, peak = import_file(str(src), "bat_den", "spk9", "p1", out=str(tmp_path / "ds"))
    assert n == 3 and peak > 7000
    clips = sorted((tmp_path / "ds" / "bat_den").glob("bat_den.spk9.p1.*.wav"))
    assert len(clips) == 3
    with wave.open(str(clips[0])) as w:
        assert (w.getframerate(), w.getnchannels(), w.getnframes()) == (16000, 1, 16000)
