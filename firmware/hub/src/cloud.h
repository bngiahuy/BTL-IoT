#pragma once
#include <ArduinoJson.h>
void cloudBegin();
void cloudLoop();
void provisionLoop();   // Wi-Fi setup portal when the hub cannot join its network (call every loop)
bool wifiUp();
bool cloudConnected();
bool cloudPublish(const char *topic, const char *payload);
void cloudPublishTelemetry(const char *json);   // arbitrary telemetry keys, e.g. fw_state
