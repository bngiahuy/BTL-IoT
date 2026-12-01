#pragma once
#include <stddef.h>
#include <stdint.h>

// Model input: 1 s of 16 kHz mono 16-bit audio.
#define KWS_WINDOW 16000

void kwsBegin();
void kwsLoop();
// Single entry for a recognised label (hub mic, phone audio or the serial mock).
// Returns true when the command was carried out.
// relax lowers the threshold (push-to-talk phone/laptop audio is one deliberate 1 s window).
bool kwsOnResult(const char *label, float confidence, float relax = 0);
// "mock" without a model, else "ei-v<deploy version>"; published as the model_version attribute.
const char *kwsModelVersion();

#ifdef HAS_VOICE_MODEL
// Classify exactly KWS_WINDOW samples; false if the model failed.
bool kwsClassify(const int16_t *pcm, char *label, size_t labelLen, float *conf);
#endif
