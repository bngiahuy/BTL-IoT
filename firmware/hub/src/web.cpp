#include <WebServer.h>
#include <LittleFS.h>
#include <ESPmDNS.h>
#include <WiFi.h>
#include <ArduinoJson.h>
#include "web.h"
#include "actuators.h"
#include "state.h"
#include "audio_i2s.h"
#include "kws.h"

static WebServer server(80);

static void sendJson(JsonDocument &doc, int code = 200) {
  String out;
  serializeJson(doc, out);
  server.send(code, "application/json", out);
}

static void handleStatus() {
  JsonDocument doc;
  fillStatus(doc);
  sendJson(doc);
}

static void handleInfo() {
  JsonDocument doc;
  doc["mac"] = WiFi.macAddress();
  doc["ip"] = WiFi.localIP().toString();
  doc["channel"] = WiFi.channel();
  doc["free_heap"] = ESP.getFreeHeap();
  doc["flash_size"] = ESP.getFlashChipSize();
  sendJson(doc);
}

static void handleSet(Device d) {
  JsonDocument doc;
  if (deserializeJson(doc, server.arg("plain")) || !doc["on"].is<bool>()) {
    server.send(400, "application/json", "{\"error\":\"expected {\\\"on\\\":true|false}\"}");
    return;
  }
  // optional "src": the gateway tags its commands so last_cmd_src is not always "web"
  const char *tag = doc["src"] | "web";
  Source src = !strcmp(tag, "gateway") ? SRC_GATEWAY : !strcmp(tag, "voice") ? SRC_VOICE : SRC_WEB;
  setDevice(d, doc["on"], src);
  if (src == SRC_VOICE) state.lastCmdSrc = SRC_VOICE;   // setDevice leaves voice to applyCommand
  Serial.printf("[WEB] POST %s on=%d\n", d == DEV_FAN ? "/api/fan" : "/api/light", (bool)doc["on"]);
  JsonDocument out;
  out[d == DEV_FAN ? "fan" : "light"] = d == DEV_FAN ? state.fan : state.light;
  sendJson(out);
}

#ifdef HAS_VOICE_MODEL
// Phone voice (J4): the gateway converts the phone recording to 1 s of 16 kHz s16le and uploads
// it here as a multipart file; the same TinyML model as the hub mic classifies it.
static int16_t phonePcm[KWS_WINDOW];
static size_t phoneBytes = 0;

static void handlePhoneUpload() {
  HTTPUpload &up = server.upload();
  if (up.status == UPLOAD_FILE_START) phoneBytes = 0;
  if (up.status != UPLOAD_FILE_WRITE) return;
  const size_t room = sizeof(phonePcm) - phoneBytes;
  const size_t n = up.currentSize < room ? up.currentSize : room;   // extra audio is ignored
  memcpy((uint8_t *)phonePcm + phoneBytes, up.buf, n);
  phoneBytes += n;
}

static void handlePhoneVoice() {
  if (phoneBytes < sizeof(phonePcm))   // shorter clip: pad with silence
    memset((uint8_t *)phonePcm + phoneBytes, 0, sizeof(phonePcm) - phoneBytes);
  JsonDocument doc;
  char label[16];
  float conf;
  if (!phoneBytes || !kwsClassify(phonePcm, label, sizeof(label), &conf)) {
    server.send(400, "application/json", "{\"error\":\"no audio or model error\"}");
    return;
  }
  doc["label"] = label;
  doc["conf"] = conf;
  doc["accepted"] = kwsOnResult(label, conf, 0.15f);   // push-to-talk: lower threshold
  fillStatus(doc);
  phoneBytes = 0;
  sendJson(doc);
}
#else
// MIC_STT: stand-in for the TinyML model. A task listens all the time; when the level jumps
// above the room noise it keeps 2 s of audio (with 0.3 s before the jump). The gateway polls
// /api/utterance and recognises it with Google STT. Remove with J4 (grep MIC_STT).
static const uint32_t UTT_SAMPLES = AUDIO_SAMPLE_RATE * 2, PRE_SAMPLES = AUDIO_SAMPLE_RATE * 3 / 10;
static int16_t utt[UTT_SAMPLES];
static volatile bool uttReady = false;

static void micTask(void *) {
  i2sInit();
  static int32_t raw[FRAME_SAMPLES];
  static int16_t pre[PRE_SAMPLES];       // ring buffer: audio just before the trigger
  uint32_t preHead = 0, fill = 0;
  bool capturing = false;
  float floorRms = 300;                  // running estimate of the room noise
  int loud = 0;
  for (;;) {
    size_t bytes;
    i2s_read(I2S_NUM_0, raw, sizeof(raw), &bytes, portMAX_DELAY);
    const uint32_t n = bytes / sizeof(int32_t);
    double sum = 0;
    for (uint32_t i = 0; i < n; i++) {
      int16_t v = pcm16_from_i2s(raw[i]);
      sum += (double)v * v;
      if (capturing) { if (fill < UTT_SAMPLES) utt[fill++] = v; }
      else { pre[preHead] = v; preHead = (preHead + 1) % PRE_SAMPLES; }
    }
    const float rms = sqrt(sum / max<uint32_t>(n, 1));
    if (capturing) {
      if (fill >= UTT_SAMPLES) { capturing = false; uttReady = true; Serial.println("[MIC] utterance ready"); }
      continue;
    }
    if (uttReady) continue;              // gateway has not fetched the last one yet
    loud = rms > max(4 * floorRms, 400.0f) ? loud + 1 : 0;
    if (loud < 2) { floorRms = 0.98f * floorRms + 0.02f * rms; continue; }
    for (uint32_t i = 0; i < PRE_SAMPLES; i++) utt[i] = pre[(preHead + i) % PRE_SAMPLES];
    fill = PRE_SAMPLES; capturing = true; loud = 0;
    Serial.printf("[MIC] speech (rms %.0f, floor %.0f)\n", rms, floorRms);
  }
}

static void handleUtterance() {
  if (!uttReady) { server.send(204); return; }
  server.send_P(200, "application/octet-stream", (const char *)utt, sizeof(utt));
  uttReady = false;
}

#endif

void webBegin() {
  LittleFS.begin(true);
  if (MDNS.begin("smarthome-hub")) MDNS.addService("http", "tcp", 80);
  server.on("/api/status", HTTP_GET, handleStatus);
  server.on("/api/info", HTTP_GET, handleInfo);
  server.on("/api/fan", HTTP_POST, [] { handleSet(DEV_FAN); });
  server.on("/api/light", HTTP_POST, [] { handleSet(DEV_LIGHT); });
#ifdef HAS_VOICE_MODEL
  server.on("/api/voice_pcm", HTTP_POST, handlePhoneVoice, handlePhoneUpload);
#else
  server.on("/api/utterance", HTTP_GET, handleUtterance);   // MIC_STT
  xTaskCreatePinnedToCore(micTask, "mic", 4096, nullptr, 1, nullptr, 0);   // MIC_STT
#endif
  server.serveStatic("/", LittleFS, "/index.html");
  server.begin();
  Serial.printf("[WEB] http://smarthome-hub.local  (%s)\n", WiFi.localIP().toString().c_str());
}

void webLoop() { server.handleClient(); }
