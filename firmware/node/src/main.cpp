// ESP-NOW sensor node (guide 7.6): DHT20 every 5 s -> hub, follows the hub's Wi-Fi channel.
#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <Preferences.h>
#include <Wire.h>
#include <Adafruit_AHTX0.h>
#include "protocol.h"

// Hub STA MAC (hub prints it with WiFi.macAddress(); GET /api/info shows it too)
static const uint8_t HUB_MAC[6] = {0x10, 0x20, 0xBA, 0x06, 0x58, 0x0C};   // hub Wi-Fi STA MAC (COM5 board)
static const uint8_t  NODE_ID = 1;
static const uint32_t SEND_PERIOD_MS = 5000;

Adafruit_AHTX0 aht;
Preferences prefs;
volatile bool sendDone = false, sendOk = false;
uint16_t seq = 0;
uint8_t failCount = 0;

void onSent(const uint8_t *mac, esp_now_send_status_t status) {
  sendOk = (status == ESP_NOW_SEND_SUCCESS);   // success = the hub acknowledged
  sendDone = true;
}

void setChannel(uint8_t ch) {
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
  esp_wifi_set_promiscuous(false);
}

bool sendPacket(const NodePacket &p) {
  sendDone = false;
  if (esp_now_send(HUB_MAC, (const uint8_t *)&p, sizeof(p)) != ESP_OK) return false;
  uint32_t t0 = millis();
  while (!sendDone && millis() - t0 < 100) delay(1);
  return sendDone && sendOk;
}

bool findHubChannel() {                          // scan 1..13 until the hub acknowledges
  NodePacket hello = {};
  hello.type = MSG_HELLO;
  hello.nodeId = NODE_ID;
  for (uint8_t ch = 1; ch <= 13; ch++) {
    setChannel(ch);
    for (int i = 0; i < 3; i++) {
      hello.seq = seq++;
      if (sendPacket(hello)) {
        prefs.putUChar("ch", ch);
        Serial.printf("[NOW] hub found on channel %u\n", ch);
        return true;
      }
    }
  }
  return false;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(11, 12);
  if (!aht.begin()) Serial.println("[NODE] DHT20 not found");
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  Serial.printf("[NODE] MAC %s\n", WiFi.macAddress().c_str());
  if (esp_now_init() != ESP_OK) { Serial.println("[NOW] init failed"); return; }
  esp_now_register_send_cb(onSent);
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, HUB_MAC, 6);
  peer.channel = 0;                              // 0 = current channel
  peer.encrypt = false;
  esp_now_add_peer(&peer);
  prefs.begin("node", false);
  setChannel(prefs.getUChar("ch", 1));
}

void loop() {
  static uint32_t last = 0;
  if (millis() - last < SEND_PERIOD_MS) return;
  last = millis();

  sensors_event_t hum, temp;
  NodePacket p = {};
  p.type = MSG_SENSOR;
  p.nodeId = NODE_ID;
  p.seq = seq++;
  if (aht.getEvent(&hum, &temp)) {
    p.tempX100 = (int16_t)lroundf(temp.temperature * 100);
    p.humX100  = (uint16_t)lroundf(hum.relative_humidity * 100);
  } else {
    p.flags |= 0x01;
  }

  if (sendPacket(p)) {
    failCount = 0;
    Serial.printf("[NOW] sent seq=%u T=%.2f H=%.2f\n", p.seq, p.tempX100 / 100.0f, p.humX100 / 100.0f);
  } else if (++failCount >= 3) {                 // hub unreachable: rescan channels
    Serial.println("[NOW] hub lost, scanning channels");
    findHubChannel();
    failCount = 0;
  }
}
