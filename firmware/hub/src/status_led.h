#pragma once
#include <stdint.h>
void statusLedBegin();
void statusLedFlash(uint32_t rgb);   // short feedback blink
void statusLedLoop(bool wifiUp, bool mqttUp);
