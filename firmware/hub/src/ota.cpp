#include <Update.h>
#include <mbedtls/sha256.h>
#include "ota.h"
#include "cloud.h"
#include "pins.h"

static const unsigned CHUNK = 4096;

static struct {
  bool active = false, want = false;
  size_t size = 0, written = 0;
  unsigned index = 0, reqId = 0, retries = 0;
  uint32_t lastReq = 0;
  String algo, checksum, version;
  mbedtls_sha256_context sha;
} ota;

static void report(const char *state, const char *err = nullptr) {
  char buf[128];
  if (err) snprintf(buf, sizeof(buf), "{\"fw_state\":\"%s\",\"fw_error\":\"%s\"}", state, err);
  else     snprintf(buf, sizeof(buf), "{\"fw_state\":\"%s\"}", state);
  cloudPublishTelemetry(buf);
  Serial.printf("[OTA] state=%s %s\n", state, err ? err : "");
}

static void fail(const char *why) {
  Update.abort();
  mbedtls_sha256_free(&ota.sha);
  ota.active = false;
  report("FAILED", why);
}

void otaReportBoot() {
  static bool done = false;
  if (done) return;
  done = true;
  // After a successful update this tells CoreIOT that the new version is running.
  cloudPublishTelemetry("{\"current_fw_title\":\"" FW_TITLE "\",\"current_fw_version\":\"" FW_VERSION
                        "\",\"fw_state\":\"UPDATED\"}");
}

void otaOnAttributes(JsonObject o) {
  if (ota.active || o["fw_title"].isNull() || o["fw_version"].isNull() || o["fw_size"].isNull()) return;
  if (strcmp(o["fw_title"] | "", FW_TITLE) || !strcmp(o["fw_version"] | "", FW_VERSION)) return;

  ota.version = o["fw_version"].as<String>();
  ota.size = o["fw_size"];
  ota.algo = o["fw_checksum_algorithm"] | "";
  ota.checksum = o["fw_checksum"] | "";
  Serial.printf("[OTA] new firmware %s (%u bytes, %s)\n", ota.version.c_str(), (unsigned)ota.size, ota.algo.c_str());

  if (!Update.begin(ota.size)) { report("FAILED", "no space"); return; }
  if (ota.algo == "MD5") Update.setMD5(ota.checksum.c_str());   // checked inside Update.end()
  mbedtls_sha256_init(&ota.sha);
  mbedtls_sha256_starts(&ota.sha, 0);
  ota.written = ota.index = ota.retries = 0;
  ota.reqId++;
  ota.active = ota.want = true;
  report("DOWNLOADING");
}

void otaLoop() {
  if (!ota.active) return;
  if (!ota.want && millis() - ota.lastReq < 10000) return;
  if (!ota.want && ++ota.retries > 3) { fail("chunk timeout"); return; }
  char topic[64], payload[8];
  snprintf(topic, sizeof(topic), "v2/fw/request/%u/chunk/%u", ota.reqId, ota.index);
  snprintf(payload, sizeof(payload), "%u", CHUNK);
  cloudPublish(topic, payload);
  ota.want = false;
  ota.lastReq = millis();
}

static void finish() {
  report("DOWNLOADED");
  uint8_t hash[32];
  mbedtls_sha256_finish(&ota.sha, hash);
  mbedtls_sha256_free(&ota.sha);
  if (ota.algo == "SHA256") {
    char hex[65];
    for (int i = 0; i < 32; i++) sprintf(hex + 2 * i, "%02x", hash[i]);
    if (!ota.checksum.equalsIgnoreCase(hex)) { fail("sha256 mismatch"); return; }
  } else if (ota.algo != "MD5") {
    Serial.printf("[OTA] checksum algorithm '%s' not verified\n", ota.algo.c_str());
  }
  if (!Update.end(true)) { fail("verify/end failed"); return; }
  report("VERIFIED");
  report("UPDATING");
  ota.active = false;
  delay(500);
  ESP.restart();
}

void otaOnChunk(const char *topic, const uint8_t *data, unsigned len) {
  const char *p = strstr(topic, "/chunk/");
  if (!ota.active || !p || (unsigned)atoi(p + 7) != ota.index) return;
  if (Update.write((uint8_t *)data, len) != len) { fail("flash write"); return; }
  mbedtls_sha256_update(&ota.sha, data, len);
  ota.written += len;
  ota.index++;
  ota.retries = 0;
  if (ota.index % 16 == 0) Serial.printf("[OTA] %u / %u bytes\n", (unsigned)ota.written, (unsigned)ota.size);
  if (ota.written >= ota.size) finish();
  else ota.want = true;     // request the next chunk from otaLoop (not from inside the MQTT callback)
}
