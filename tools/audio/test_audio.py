import array
import math
import wave

import collect
from serial_frames import MAGIC, checksum, parse_frames


def make_frame(seq, samples):
    body = seq.to_bytes(2, "little") + len(samples).to_bytes(2, "little") + array.array("h", samples).tobytes()
    return MAGIC + body + bytes([checksum(body)])


def test_roundtrip_resync_and_wav(tmp_path):
    sine = [int(8000 * math.sin(i / 5)) for i in range(256 * 3)]
    frames = [make_frame(s, sine[s * 256:(s + 1) * 256]) for s in range(3)]
    corrupt = bytearray(frames[1]); corrupt[10] ^= 0xFF          # bad checksum: dropped
    stream = bytearray(b"\x01\x02\xAA" + frames[0] + bytes(corrupt) + frames[2])
    got, buf = [], bytearray()
    for i in range(0, len(stream), 100):                          # arrives in chunks
        buf.extend(stream[i:i + 100])
        got += parse_frames(buf)
    assert [s for s, _ in got] == [0, 2]
    pcm = b"".join(p for _, p in got)
    path = tmp_path / "x" / "t.wav"
    collect.save_wav(str(path), pcm)
    with wave.open(str(path)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 16000)
        assert w.readframes(w.getnframes()) == pcm
