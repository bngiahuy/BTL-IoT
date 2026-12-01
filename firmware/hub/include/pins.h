#pragma once
// Fill in the real values after bring-up tests B4 and B5 (guide 4.5).
#define PIN_I2S_SCK    7
#define PIN_I2S_WS     8
#define PIN_I2S_SD     9
#define PIN_FAN        10      // tested: fan on port D8-D7 spins on GPIO10 (D7), not 17
#define FAN_ACTIVE     HIGH    // HIGH or LOW from test B4
#define PIN_LIGHT      18      // tested: light on port D10-D9 is driven by GPIO18 (D9), not 21
#define LIGHT_PIXELS   4
#define LIGHT_BRIGHTNESS 10    // TEST 2026-12-12: very low brightness to see if the mic noise drops
#define PIN_STATUS_LED 45      // onboard Neopixel
#define FW_TITLE       "smarthome-hub"
#define FW_VERSION     "1.2.0"
#define STATUS_OK_COLOR 0xAA00FF   // 1.0.0 = green (0x00FF00); 1.1.0 = blue (0x0000FF); 1.2.0 = purple (0xAA00FF); 1.3.0 = cyan (0x00FFFF, built only to repeat the OTA test, not the shipped source): visible proof of the OTA update

#define TELEMETRY_PERIOD_MS 10000
#define NODE_TIMEOUT_MS     30000
#define KWS_COOLDOWN_MS     1500
