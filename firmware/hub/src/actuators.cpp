#include <Adafruit_NeoPixel.h>
#include "actuators.h"
#include "pins.h"

static Adafruit_NeoPixel lightPixels(LIGHT_PIXELS, PIN_LIGHT, NEO_GRB + NEO_KHZ800);

void actuatorsBegin() {
  pinMode(PIN_FAN, OUTPUT);
  digitalWrite(PIN_FAN, !FAN_ACTIVE);       // safe state at every boot
  lightPixels.begin();
  lightPixels.setBrightness(LIGHT_BRIGHTNESS);  // full white on 4 pixels sags the 3.3 V port: LEDs 3-4 stay dark
  lightPixels.clear();
  lightPixels.show();
}

bool setDevice(Device d, bool on, Source src) {
  if (d == DEV_FAN) {
    digitalWrite(PIN_FAN, on ? FAN_ACTIVE : !FAN_ACTIVE);
    state.fan = on;
  } else {
    if (on) lightPixels.fill(0xFFFFFF); else lightPixels.clear();
    lightPixels.show();
    state.light = on;
  }
  if (src != SRC_VOICE) state.lastCmdSrc = src;   // voice sets its own in applyCommand
  state.dirty = true;
  Serial.printf("[ACT] device=%s on=%d src=%s\n", d == DEV_FAN ? "fan" : "light", on, sourceName(src));
  return true;
}

float kwsThresholdFor(const char *label, float relax) {
  float off = 0;
  if (!strcmp(label, "tat_quat")) off = -0.15f;   // true utterances only reach ~0.65
  float t = state.kwsThreshold + off - relax;
  return t < 0.40f ? 0.40f : t > 0.95f ? 0.95f : t;
}

bool applyCommand(const char *label, float confidence, float relax) {
  if (confidence < kwsThresholdFor(label, relax)) return false;
  bool ok = true;
  if      (!strcmp(label, "bat_den"))  setDevice(DEV_LIGHT, true,  SRC_VOICE);
  else if (!strcmp(label, "tat_den"))  setDevice(DEV_LIGHT, false, SRC_VOICE);
  else if (!strcmp(label, "bat_quat")) setDevice(DEV_FAN,   true,  SRC_VOICE);
  else if (!strcmp(label, "tat_quat")) setDevice(DEV_FAN,   false, SRC_VOICE);
  else ok = false;                                  // noise, unknown, typos
  if (ok) {
    strlcpy(state.lastCmd, label, sizeof(state.lastCmd));
    state.lastCmdConf = confidence;
    state.lastCmdSrc = SRC_VOICE;
    state.voiceCount++;
  }
  return ok;
}
