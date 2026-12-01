// Wi-Fi + CoreIOT (ThingsBoard MQTT device API, guide Appendix A) with PubSubClient.
#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <Preferences.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "cloud.h"
#include "ota.h"
#include "actuators.h"
#include "state.h"
#include "kws.h"
#include "pins.h"
#include "secrets.h"

static WiFiClient net;
static PubSubClient mqtt(net);
static uint32_t nextTry = 0, backoffMs = 1000, lastTelemetry = 0;

bool wifiUp() { return WiFi.status() == WL_CONNECTED; }
bool cloudConnected() { return mqtt.connected(); }
bool cloudPublish(const char *topic, const char *payload) { return mqtt.publish(topic, payload); }
void cloudPublishTelemetry(const char *json) { mqtt.publish("v1/devices/me/telemetry", json); }

static void publishTelemetry() {
  JsonDocument doc;
  fillStatus(doc);
  String out;
  serializeJson(doc, out);
  if (mqtt.publish("v1/devices/me/telemetry", out.c_str())) {
    state.dirty = false;
    lastTelemetry = millis();
    Serial.printf("[MQTT] telemetry %s\n", out.c_str());
  }
}

static void publishClientAttributes() {
  JsonDocument doc;
  doc["fw_version"] = FW_VERSION;
  doc["model_version"] = kwsModelVersion();
  doc["ip"] = WiFi.localIP().toString();
  doc["mac"] = WiFi.macAddress();
  String out;
  serializeJson(doc, out);
  mqtt.publish("v1/devices/me/attributes", out.c_str());
}

static void applyShared(JsonObject o) {
  if (!o["tempThreshold"].isNull())  state.tempThreshold = o["tempThreshold"];
  if (!o["tempHysteresis"].isNull()) state.tempHysteresis = o["tempHysteresis"];
  if (!o["autoFan"].isNull())        state.autoFan = o["autoFan"];
  if (!o["kwsThreshold"].isNull())   state.kwsThreshold = o["kwsThreshold"];
  Serial.printf("[MQTT] shared: thr=%.1f hyst=%.1f autoFan=%d kws=%.2f\n", state.tempThreshold,
                state.tempHysteresis, state.autoFan, state.kwsThreshold);
  otaOnAttributes(o);
}

static void handleRpc(const char *id, JsonDocument &doc) {
  const char *method = doc["method"] | "";
  JsonVariant p = doc["params"];
  // some widgets send "true"/"false" as strings; `| false` would read those as false
  bool on = p.is<const char *>() ? !strcmp(p.as<const char *>(), "true") : (p | false);
  char reply[24];
  Serial.printf("[RPC] id=%s method=%s params=%d\n", id, method, on);
  if (!strcmp(method, "setFan")) {
    setDevice(DEV_FAN, on, SRC_DASHBOARD);
    snprintf(reply, sizeof(reply), "{\"fan\":%s}", state.fan ? "true" : "false");
  } else if (!strcmp(method, "setLight")) {
    setDevice(DEV_LIGHT, on, SRC_DASHBOARD);
    snprintf(reply, sizeof(reply), "{\"light\":%s}", state.light ? "true" : "false");
  } else if (!strcmp(method, "getFan")) {
    strcpy(reply, state.fan ? "true" : "false");
  } else if (!strcmp(method, "getLight")) {
    strcpy(reply, state.light ? "true" : "false");
  } else {
    strcpy(reply, "{\"error\":\"unknown\"}");
  }
  char topic[64];
  snprintf(topic, sizeof(topic), "v1/devices/me/rpc/response/%s", id);
  mqtt.publish(topic, reply);
}

static void onMessage(char *topic, byte *payload, unsigned int len) {
  static const char RPC[] = "v1/devices/me/rpc/request/";
  if (!strncmp(topic, "v2/fw/response/", 15)) { otaOnChunk(topic, payload, len); return; }

  JsonDocument doc;
  if (deserializeJson(doc, payload, len)) { Serial.println("[MQTT] bad json"); return; }
  if (!strncmp(topic, RPC, sizeof(RPC) - 1)) {
    handleRpc(topic + sizeof(RPC) - 1, doc);
  } else {
    // Request reply is {"shared":{...}}, a pushed update is the flat object.
    JsonObject o = doc["shared"].is<JsonObject>() ? doc["shared"].as<JsonObject>() : doc.as<JsonObject>();
    applyShared(o);
  }
}

static void connectMqtt() {
  Serial.printf("[MQTT] connecting to %s:%d\n", COREIOT_HOST, COREIOT_PORT);
  if (!mqtt.connect("smarthome-hub", DEVICE_TOKEN, nullptr)) {
    Serial.printf("[MQTT] failed rc=%d, retry in %us\n", mqtt.state(), backoffMs / 1000);
    nextTry = millis() + backoffMs;
    backoffMs = min<uint32_t>(backoffMs * 2, 30000);
    return;
  }
  backoffMs = 1000;
  Serial.println("[MQTT] connected");
  mqtt.subscribe("v1/devices/me/rpc/request/+");
  mqtt.subscribe("v1/devices/me/attributes");
  mqtt.subscribe("v1/devices/me/attributes/response/+");
  mqtt.subscribe("v2/fw/response/+/chunk/+");
  publishClientAttributes();
  mqtt.publish("v1/devices/me/attributes/request/1",
               "{\"sharedKeys\":\"tempThreshold,tempHysteresis,autoFan,kwsThreshold,"
               "fw_title,fw_version,fw_size,fw_checksum,fw_checksum_algorithm\"}");
  otaReportBoot();
  state.dirty = true;
}


// ------------------------------------------------------------ Wi-Fi credentials + setup portal
// Credentials come from secrets.h, unless the setup portal saved others in NVS for the same build (the saved
// pair is ignored when secrets.h changes, so re-flashing with a new Wi-Fi always wins).
static String wifiSsid = WIFI_SSID, wifiPass = WIFI_PASSWORD;
static const char *PORTAL_SSID = "SmartHome-Hub-Setup", *PORTAL_PASS = "smarthome1";
static const uint32_t PORTAL_AFTER_MS = 45000;      // never connected since boot for this long -> open the portal
static WebServer *portal = nullptr;
static DNSServer dnsServer;
static bool everUp = false;
static uint32_t portalStarted = 0;
static const uint32_t PORTAL_RETRY_MS = 300000;      // nobody used the portal: restart and try the saved Wi-Fi again
static String portalNetworks;

static String compiledDefault() { return String(WIFI_SSID) + "|" + WIFI_PASSWORD; }

static void loadWifi() {
  Preferences p;
  if (!p.begin("wifi", true)) return;               // nothing saved yet
  if (p.isKey("ssid") && p.getString("dflt", "") == compiledDefault()) {
    wifiSsid = p.getString("ssid", WIFI_SSID);
    wifiPass = p.getString("pass", WIFI_PASSWORD);
  }
  p.end();
}

static String htmlEscape(const String &in) {
  String o;
  for (size_t i = 0; i < in.length(); i++) {
    char c = in[i];
    if (c == '<') o += "&lt;"; else if (c == '>') o += "&gt;"; else if (c == '&') o += "&amp;"; else if (c == '"') o += "&quot;"; else o += c;
  }
  return o;
}

static void portalPage() {
  String h = "<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>Smart Home Hub</title>"
             "<body style='font-family:sans-serif;max-width:420px;margin:2em auto;padding:0 1em'>"
             "<h2>Smart Home Hub: Wi-Fi setup</h2><p>The hub could not join its Wi-Fi. Pick the 2.4 GHz network it should use.</p>"
             "<form method=post action=/save><label>Wi-Fi name<br><input name=ssid list=nets required style='width:100%'></label>"
             "<datalist id=nets>" + portalNetworks + "</datalist><br><br>"
             "<label>Password<br><input name=pass type=password style='width:100%'></label><br><br>"
             "<button type=submit>Save and restart</button></form></body>";
  portal->send(200, "text/html", h);
}

static void portalSave() {
  String ssid = portal->arg("ssid"), pass = portal->arg("pass");
  if (!ssid.length()) { portal->send(400, "text/plain", "Wi-Fi name is empty"); return; }
  Preferences p;
  p.begin("wifi", false);
  p.putString("ssid", ssid);
  p.putString("pass", pass);
  p.putString("dflt", compiledDefault());
  p.end();
  portal->send(200, "text/html", "<meta name=viewport content='width=device-width,initial-scale=1'><body style='font-family:sans-serif;margin:2em'>"
                                 "<h3>Saved</h3><p>The hub restarts and joins <b>" + htmlEscape(ssid) + "</b>. Reconnect your phone to your normal Wi-Fi.</p></body>");
  delay(1500);
  ESP.restart();
}

static void startPortal() {
  Serial.printf("[SETUP] no Wi-Fi: join '%s' (password %s) and open http://192.168.4.1\n", PORTAL_SSID, PORTAL_PASS);
  int n = WiFi.scanNetworks();                      // before the AP comes up, so the list is complete
  portalNetworks = "";
  for (int i = 0; i < n && i < 20; i++) portalNetworks += "<option value=\"" + htmlEscape(WiFi.SSID(i)) + "\">";
  WiFi.setAutoReconnect(false);                     // a station that keeps searching makes the AP beacons unreliable
  WiFi.disconnect(true);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(PORTAL_SSID, PORTAL_PASS);
  portalStarted = millis();
  dnsServer.start(53, "*", WiFi.softAPIP());
  portal = new WebServer(80);
  portal->on("/", HTTP_GET, portalPage);
  portal->on("/save", HTTP_POST, portalSave);
  portal->onNotFound([] { portal->sendHeader("Location", "http://192.168.4.1/"); portal->send(302, "text/plain", ""); });
  portal->begin();
}

void provisionLoop() {
  if (wifiUp()) {
    everUp = true;
    if (portal) { Serial.println("[SETUP] Wi-Fi is up, restarting"); delay(300); ESP.restart(); }
    return;
  }
  if (!portal) {
    if (!everUp && millis() > PORTAL_AFTER_MS) startPortal();
    return;
  }
  dnsServer.processNextRequest();
  portal->handleClient();
  if (millis() - portalStarted > PORTAL_RETRY_MS) ESP.restart();
}

void cloudBegin() {
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);           // modem sleep makes ESP-NOW reception unreliable
  WiFi.setAutoReconnect(true);
  WiFi.onEvent([](arduino_event_id_t, arduino_event_info_t) {
    Serial.printf("[WIFI] connected ip=%s channel=%d mac=%s\n", WiFi.localIP().toString().c_str(), WiFi.channel(), WiFi.macAddress().c_str());
  }, ARDUINO_EVENT_WIFI_STA_GOT_IP);
  WiFi.onEvent([](arduino_event_id_t, arduino_event_info_t) {
    Serial.println("[WIFI] disconnected, reconnecting");
  }, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  loadWifi();
  Serial.printf("[WIFI] connecting to %s\n", wifiSsid.c_str());
  WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
  mqtt.setServer(COREIOT_HOST, COREIOT_PORT);
  mqtt.setBufferSize(5120);       // OTA chunk (4096) + topic
  mqtt.setCallback(onMessage);
}

void cloudLoop() {
  if (!wifiUp()) return;
  if (!mqtt.connected()) {
    if (millis() >= nextTry) connectMqtt();
    return;
  }
  mqtt.loop();
  otaLoop();
  if (state.dirty || millis() - lastTelemetry >= TELEMETRY_PERIOD_MS) publishTelemetry();
}
