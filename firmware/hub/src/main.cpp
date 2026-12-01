#include <Arduino.h>
#include "actuators.h"
#include "cloud.h"
#include "kws.h"
#include "sensors_rx.h"
#include "status_led.h"
#include "web.h"
#include "pins.h"

void setup() {
  Serial.begin(115200);
  Serial.printf("\n[BOOT] %s %s\n", FW_TITLE, FW_VERSION);
  statusLedBegin();
  actuatorsBegin();
  cloudBegin();        // sets STA mode first: ESP-NOW then rides on the router's channel
  sensorsRxBegin();
  kwsBegin();
}

void loop() {
  provisionLoop();
  static bool webStarted = false;
  if (!webStarted && wifiUp()) { webBegin(); webStarted = true; }

  cloudLoop();
  sensorsRxLoop();
  kwsLoop();
  if (webStarted) webLoop();
  statusLedLoop(wifiUp(), cloudConnected());
}
