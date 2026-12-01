#include <Arduino.h>
#include "kws.h"
#include "actuators.h"
#include "state.h"
#include "status_led.h"
#include "pins.h"

bool kwsOnResult(const char *label, float confidence, float relax) {
  static uint32_t lastAccepted = 0;
  Serial.printf("[KWS] label=%s conf=%.2f\n", label, confidence);
  if (lastAccepted && millis() - lastAccepted < KWS_COOLDOWN_MS) return false;
  if (applyCommand(label, confidence, relax)) {
    lastAccepted = millis();
    statusLedFlash(0x0000FF);
    return true;
  }
  statusLedFlash(0xFF4000);        // rejected: noise, unknown or low confidence
  return false;
}

#ifdef HAS_VOICE_MODEL
// ---------------------------------------------------------------- TinyML (J4)
// Edge Impulse Arduino export. The project must be named smarthome_voice, which gives this header.
#include <smarthome_voice_inferencing.h>
#include "audio_i2s.h"

static_assert(EI_CLASSIFIER_FREQUENCY == AUDIO_SAMPLE_RATE, "train the model at 16 kHz");
static_assert(EI_CLASSIFIER_RAW_SAMPLE_COUNT == KWS_WINDOW, "train the model with a 1000 ms window");

static const uint32_t STRIDE = AUDIO_SAMPLE_RATE / 4;   // classify the last 1 s every 250 ms
static int16_t ring[KWS_WINDOW];                        // newest audio, written by captureTask
static uint32_t ringHead = 0, ringFilled = 0;
static portMUX_TYPE ringMux = portMUX_INITIALIZER_UNLOCKED;
static TaskHandle_t inferHandle;
static SemaphoreHandle_t modelLock;                     // run_classifier is not re-entrant
static const int16_t *sigBuf;

// Result handed from the inference task to loop(), where all actuator code runs.
static portMUX_TYPE pendMux = portMUX_INITIALIZER_UNLOCKED;
static char pendLabel[16];
static float pendConf;
static bool pending = false;

static int getData(size_t offset, size_t length, float *out) {
  return numpy::int16_to_float(sigBuf + offset, out, length);
}

bool kwsClassify(const int16_t *pcm, char *label, size_t labelLen, float *conf) {
  signal_t sig;
  sig.total_length = KWS_WINDOW;
  sig.get_data = getData;
  ei_impulse_result_t res = {};
  xSemaphoreTake(modelLock, portMAX_DELAY);
  sigBuf = pcm;
  EI_IMPULSE_ERROR err = run_classifier(&sig, &res, false);
  xSemaphoreGive(modelLock);
  if (err != EI_IMPULSE_OK) {
    Serial.printf("[KWS] run_classifier error %d\n", (int)err);
    return false;
  }
  size_t best = 0;
  for (size_t i = 1; i < EI_CLASSIFIER_LABEL_COUNT; i++)
    if (res.classification[i].value > res.classification[best].value) best = i;
  strlcpy(label, res.classification[best].label, labelLen);
  {   // Score trace for tuning (tools/sweep_rule.py): only windows where some command scores >= 0.25
    float mx = 0;
    for (size_t i = 0; i < EI_CLASSIFIER_LABEL_COUNT; i++) {
      const char *l = res.classification[i].label;
      if ((!strncmp(l, "bat_", 4) || !strncmp(l, "tat_", 4)) && res.classification[i].value > mx) mx = res.classification[i].value;
    }
    if (mx >= 0.25f) {
      Serial.print("[DBG]");
      for (size_t i = 0; i < EI_CLASSIFIER_LABEL_COUNT; i++)
        Serial.printf(" %s=%.2f", res.classification[i].label, res.classification[i].value);
      int32_t pk = 0; int64_t sq = 0;
      for (size_t i = 0; i < KWS_WINDOW; i++) { const int32_t v = abs((int)pcm[i]); if (v > pk) pk = v; sq += (int64_t)pcm[i] * pcm[i]; }
      Serial.printf(" | rms=%d peak=%d\n", (int)sqrt((double)sq / KWS_WINDOW), (int)pk);
    }
  }
#ifdef KWS_DEBUG
  Serial.print("[DBG]");
  for (size_t i = 0; i < EI_CLASSIFIER_LABEL_COUNT; i++)
    Serial.printf(" %s=%.2f", res.classification[i].label, res.classification[i].value);
  int32_t peak = 0; int64_t sq = 0;
  for (size_t i = 0; i < KWS_WINDOW; i++) { int32_t v = abs((int)pcm[i]); if (v > peak) peak = v; sq += (int64_t)pcm[i] * pcm[i]; }
  Serial.printf(" | rms=%d peak=%d\n", (int)sqrt((double)sq / KWS_WINDOW), (int)peak);
#endif
  *conf = res.classification[best].value;
  return true;
}

// Reads the mic without pause so no audio is lost while the model runs in inferTask.
static void captureTask(void *) {
  i2sInit();
  static int32_t raw[FRAME_SAMPLES];
  uint32_t sinceWake = 0;
  for (;;) {
    size_t bytes = 0;
    i2s_read(I2S_NUM_0, raw, sizeof(raw), &bytes, portMAX_DELAY);
    const uint32_t n = bytes / sizeof(int32_t);
    portENTER_CRITICAL(&ringMux);
    for (uint32_t i = 0; i < n; i++) {
      ring[ringHead] = pcm16_from_i2s(raw[i]);
      ringHead = (ringHead + 1) % KWS_WINDOW;
    }
    ringFilled = min<uint32_t>(ringFilled + n, KWS_WINDOW);
    portEXIT_CRITICAL(&ringMux);
    sinceWake += n;
    if (sinceWake >= STRIDE) { sinceWake = 0; xTaskNotifyGive(inferHandle); }
  }
}

static void inferTask(void *) {
  static int16_t win[KWS_WINDOW];
  char last[16] = "";
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    portENTER_CRITICAL(&ringMux);
    const bool full = ringFilled == KWS_WINDOW;
    for (uint32_t i = 0; full && i < KWS_WINDOW; i++) win[i] = ring[(ringHead + i) % KWS_WINDOW];  // oldest first
    portEXIT_CRITICAL(&ringMux);
    if (!full) continue;

    // Mic health. A dead / unplugged mic delivers exact zeros; the model reads digital silence as "bat_den" (0.78),
    // which kept the light switched on (2026-12-12). A real quiet room has rms ~90, so rms < 5 means "no mic": skip.
    int32_t pk = 0; int64_t sq = 0;
    for (uint32_t i = 0; i < KWS_WINDOW; i++) {
      const int16_t v = win[i];
      if (abs((int)v) > pk) pk = abs((int)v);
      sq += (int64_t)v * v;
    }
    const int rms = (int)sqrt((double)sq / KWS_WINDOW);
    static uint8_t micTick = 0;
    if ((micTick++ & 15) == 0)                       // every 16 windows = 4 s
      Serial.printf("[MIC] rms=%d peak=%d%s\n", rms, (int)pk, rms < 5 ? "  NO SIGNAL: check the INMP441 wiring" : "");
    if (rms < 5) { last[0] = '\0'; continue; }
    char label[16];
    float conf;
    const uint32_t t0 = millis();
    if (!kwsClassify(win, label, sizeof(label), &conf)) continue;
    const bool cmd = (!strncmp(label, "bat_", 4) || !strncmp(label, "tat_", 4)) && conf >= kwsThresholdFor(label);
    if (cmd) Serial.printf("[KWS] window %s %.2f (%lu ms)\n", label, conf, millis() - t0);
    // A command must win two windows in a row (250 ms apart), unless one window is very sure (>= 0.8): short words
    // such as "tat den" often score high in a single window only (sweep on real voice 2026-12-12: 13/32 -> 19/32).
    if (cmd && (conf >= 0.80f || !strcmp(label, last))) {
      portENTER_CRITICAL(&pendMux);
      strlcpy(pendLabel, label, sizeof(pendLabel));
      pendConf = conf;
      pending = true;
      portEXIT_CRITICAL(&pendMux);
      last[0] = '\0';
    } else {
      strlcpy(last, cmd ? label : "", sizeof(last));
    }
  }
}

const char *kwsModelVersion() {
  static char v[24];
  snprintf(v, sizeof(v), "ei-v%d", (int)EI_CLASSIFIER_PROJECT_DEPLOY_VERSION);
  return v;
}

void kwsBegin() {
  modelLock = xSemaphoreCreateMutex();
  xTaskCreatePinnedToCore(inferTask, "kws_infer", 8192, nullptr, 1, &inferHandle, 0);
  xTaskCreatePinnedToCore(captureTask, "kws_mic", 4096, nullptr, 3, nullptr, 1);
  Serial.printf("[KWS] model %s, %d labels, threshold %.2f\n", kwsModelVersion(),
                (int)EI_CLASSIFIER_LABEL_COUNT, state.kwsThreshold);
}

void kwsLoop() {
  char label[16];
  float conf;
  bool got = false;
  portENTER_CRITICAL(&pendMux);
  if (pending) {
    strlcpy(label, pendLabel, sizeof(label));
    conf = pendConf;
    pending = false;
    got = true;
  }
  portEXIT_CRITICAL(&pendMux);
  if (got) kwsOnResult(label, conf);
}

#else
// ---------------------------------------------------------------- serial mock (no model yet)
const char *kwsModelVersion() { return "mock"; }

void kwsBegin() {
  Serial.println("[KWS] mock mode: type bat_den / tat_den / bat_quat / tat_quat + Enter");
}

void kwsLoop() {
  static String line;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      line.trim();
      if (line.length()) kwsOnResult(line.c_str(), 1.0f);
      line = "";
    } else {
      line += c;
    }
  }
}
#endif
