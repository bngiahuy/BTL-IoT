#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>

enum Device { DEV_FAN, DEV_LIGHT };
enum Source { SRC_VOICE, SRC_DASHBOARD, SRC_WEB, SRC_RULE, SRC_GATEWAY };

// Shared by all modules. Everything runs in loop() on one core, so no locking.
struct HubState {
  float temperature = NAN, humidity = NAN;
  bool  nodeOnline = false;
  float pktLossPct = 0;
  bool  fan = false, light = false;
  char  lastCmd[16] = "";
  float lastCmdConf = 0;
  uint32_t voiceCount = 0;     // accepted sensor-mic commands, lets the gateway log repeats
  Source lastCmdSrc = SRC_WEB;
  bool  dirty = false;            // true = publish telemetry now

  // Shared attributes from CoreIOT (the automatic fan rule itself lives in the rule chain)
  float tempThreshold = 30, tempHysteresis = 2;
  bool  autoFan = true;
  float kwsThreshold = 0.65;   // was 0.8; swept on real-voice + loop tests 2026-12-12 (see tools/sweep_rule.py)
};
extern HubState state;

const char *sourceName(Source s);
// Telemetry keys of guide 6.4 (+ fw_version); used by /api/status and MQTT telemetry.
void fillStatus(JsonDocument &doc);
