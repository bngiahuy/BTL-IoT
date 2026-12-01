#include <WiFi.h>
#include <esp_now.h>
#include "sensors_rx.h"
#include "state.h"
#include "pins.h"
#include "protocol.h"

static QueueHandle_t nodeQueue;
static uint32_t lastNodeMs = 0;
static bool haveSeq = false;
static uint16_t lastSeq = 0;
static uint32_t received = 0, lost = 0;

// Runs in the Wi-Fi task: only queue the packet.
static void onEspNowRecv(const uint8_t *mac, const uint8_t *data, int len) {
  if (len != sizeof(NodePacket)) return;
  NodePacket p;
  memcpy(&p, data, sizeof(p));
  xQueueSend(nodeQueue, &p, 0);
}

void sensorsRxBegin() {
  nodeQueue = xQueueCreate(16, sizeof(NodePacket));
  if (esp_now_init() != ESP_OK) { Serial.println("[NOW] init failed"); return; }
  esp_now_register_recv_cb(onEspNowRecv);
  Serial.println("[NOW] ready (channel follows the router)");
}

void sensorsRxLoop() {
  NodePacket p;
  while (xQueueReceive(nodeQueue, &p, 0) == pdTRUE) {
    lastNodeMs = millis();
    if (!state.nodeOnline) { state.nodeOnline = true; state.dirty = true; }
    if (p.type != MSG_SENSOR) continue;          // HELLO packets are only for channel discovery
    if (haveSeq) lost += (uint16_t)(p.seq - lastSeq - 1);   // uint16 wrap-around is handled by the cast
    haveSeq = true;
    lastSeq = p.seq;
    received++;
    // Halving keeps the ratio over roughly the last 100 packets without a ring buffer.
    if (received + lost > 100) { received /= 2; lost /= 2; }
    state.pktLossPct = 100.0f * lost / (received + lost);
    if (!(p.flags & 1)) {
      state.temperature = p.tempX100 / 100.0f;
      state.humidity = p.humX100 / 100.0f;
    }
    Serial.printf("[NOW] seq=%u T=%.2f H=%.2f loss=%.1f%%\n", p.seq, p.tempX100 / 100.0f,
                  p.humX100 / 100.0f, state.pktLossPct);
  }
  if (state.nodeOnline && millis() - lastNodeMs > NODE_TIMEOUT_MS) {
    state.nodeOnline = false;
    state.dirty = true;
    Serial.println("[NOW] node offline");
  }
}
