#pragma once
#include <ArduinoJson.h>
// ThingsBoard firmware update over MQTT (guide 7.8)
void otaOnAttributes(JsonObject shared);                       // fw_title, fw_version, fw_size, ...
void otaOnChunk(const char *topic, const uint8_t *data, unsigned len);
void otaLoop();
void otaReportBoot();                                          // publish current_fw_* once per boot
