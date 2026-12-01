// env:capture: streams microphone frames over USB serial (guide 7.11.4-7.11.5).
// No other Serial prints here: they would corrupt the stream.
#include <Arduino.h>
#include "audio_i2s.h"

void setup() {
  Serial.begin(921600);
  i2sInit();
}

void loop() {
  static int32_t raw[FRAME_SAMPLES];
  static int16_t pcm[FRAME_SAMPLES];
  static uint16_t seq = 0;

  size_t bytes = 0;
  i2s_read(I2S_NUM_0, raw, sizeof(raw), &bytes, portMAX_DELAY);
  const uint16_t n = bytes / sizeof(int32_t);
  for (uint16_t i = 0; i < n; i++) pcm[i] = pcm16_from_i2s(raw[i]);

  uint8_t hdr[6] = {0xAA, 0x55, (uint8_t)(seq & 0xFF), (uint8_t)(seq >> 8),
                    (uint8_t)(n & 0xFF), (uint8_t)(n >> 8)};
  uint8_t cs = 0;
  for (int i = 2; i < 6; i++) cs ^= hdr[i];                 // checksum covers seq, count, samples
  const uint8_t *p = (const uint8_t *)pcm;
  for (uint16_t i = 0; i < n * 2; i++) cs ^= p[i];

  Serial.write(hdr, sizeof(hdr));
  Serial.write(p, n * 2);
  Serial.write(cs);
  seq++;
}
