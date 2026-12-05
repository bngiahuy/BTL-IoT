"""Parser for the PCM frames streamed by the hub capture firmware (guide section 7.11).

Frame layout (little-endian):
  0xAA 0x55 | seq (u16) | count (u16) | count x int16 samples | checksum (u8)
checksum = XOR of every byte from seq up to and including the last sample byte.
"""

MAGIC = b"\xAA\x55"
HEADER_LEN = 6            # magic (2) + seq (2) + count (2)
MAX_SAMPLES = 2048        # sanity limit used to reject false magic bytes


def checksum(data: bytes) -> int:
    c = 0
    for b in data:
        c ^= b
    return c


def parse_frames(buf: bytearray):
    """Remove every complete, valid frame from `buf`; return [(seq, pcm_bytes), ...].

    Corrupted or misaligned bytes are skipped, so the parser re-synchronises by itself.
    """
    frames = []
    while True:
        i = buf.find(MAGIC)
        if i < 0:
            del buf[:-1]              # keep the last byte: it may be the start of a magic pair
            break
        if i > 0:
            del buf[:i]
        if len(buf) < HEADER_LEN:
            break
        seq = buf[2] | (buf[3] << 8)
        n = buf[4] | (buf[5] << 8)
        if n == 0 or n > MAX_SAMPLES:  # implausible length: false magic
            del buf[:1]
            continue
        total = HEADER_LEN + 2 * n + 1
        if len(buf) < total:
            break
        if checksum(bytes(buf[2:total - 1])) != buf[total - 1]:
            del buf[:1]
            continue
        frames.append((seq, bytes(buf[HEADER_LEN:total - 1])))
        del buf[:total]
    return frames
