#pragma once
#include <stdint.h>

#define AUDIO_SAMPLE_RATE 16000

// INMP441: 24-bit data left-justified in a 32-bit slot. Shifting right selects the gain:
// a larger shift = lower gain. Choose it with `collect.py --monitor`, then FREEZE it.
// Capture and inference must use this same function, or the model's accuracy collapses.
#ifndef AUDIO_GAIN_SHIFT
#define AUDIO_GAIN_SHIFT 15   // 14 clipped on close/loud speech (test take 2026-11-24); 16 tried 2026-12-12: worse (1/20), the model was trained at 15
#endif

static inline int16_t pcm16_from_i2s(int32_t raw) {
  int32_t s = raw >> AUDIO_GAIN_SHIFT;
  if (s > 32767)  s = 32767;
  if (s < -32768) s = -32768;
  return (int16_t)s;
}
