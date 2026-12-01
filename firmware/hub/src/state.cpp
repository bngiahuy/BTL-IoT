#include <WiFi.h>
#include "state.h"
#include "pins.h"

HubState state;

const char *sourceName(Source s) {
  static const char *names[] = {"voice", "dashboard", "web", "rule", "gateway"};
  return names[s];
}

void fillStatus(JsonDocument &doc) {
  if (!isnan(state.temperature)) doc["temperature"] = state.temperature;
  if (!isnan(state.humidity))    doc["humidity"] = state.humidity;
  doc["node_online"]   = state.nodeOnline;
  doc["pkt_loss_pct"]  = state.pktLossPct;
  doc["light"]         = state.light;
  doc["fan"]           = state.fan;
  doc["last_cmd"]      = state.lastCmd;
  doc["last_cmd_conf"] = state.lastCmdConf;
  doc["last_cmd_src"]  = sourceName(state.lastCmdSrc);
  doc["voice_n"]       = state.voiceCount;
  doc["wifi_rssi"]     = WiFi.RSSI();
  doc["uptime_s"]      = millis() / 1000;
  doc["fw_version"]    = FW_VERSION;
}
