#include <Adafruit_NeoPixel.h>
#include "status_led.h"
#include "pins.h"

static Adafruit_NeoPixel led(1, PIN_STATUS_LED, NEO_GRB + NEO_KHZ800);
static uint32_t flashUntil = 0;

void statusLedBegin() {
  led.begin();
  led.setBrightness(20);
  led.show();
}

void statusLedFlash(uint32_t rgb) {
  led.setPixelColor(0, rgb);
  led.show();
  flashUntil = millis() + 250;
}

// red = no Wi-Fi, yellow = Wi-Fi only, STATUS_OK_COLOR = cloud connected
void statusLedLoop(bool wifiUp, bool mqttUp) {
  if (millis() < flashUntil) return;
  led.setPixelColor(0, !wifiUp ? 0xFF0000 : !mqttUp ? 0xFFAA00 : STATUS_OK_COLOR);
  led.show();
}
