// Family Departures Board: 22 x 7 split-flap style letter grid on a 7.5" e-paper panel.
//
// MQTT (all under MQTT_TOPIC_ROOT, default "departures"):
//   departures/board/set          {"lines":[7 strings], "row_colors":[7 "#rrggbb"], "silent":false}
//                                 any field may be omitted; missing lines keep their text
//   departures/board/row/<1-7>/set   plain text for one row
//   departures/board/state        retained: the text currently shown + colours
//   departures/button/A, /B       "press" when a button is pressed
//   departures/sensor/light       0..4095 every minute
//   departures/status             "online" / "offline" (LWT)
// Home Assistant MQTT discovery creates two button triggers and a light-level sensor.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <departures_core.h>
#include <time.h>

#include "audio.h"
#include "buttons.h"
#include "config.h"
#include "display.h"
#include "leds.h"

#if __has_include("secrets.h")
#include "secrets.h"
#else
#error "Copy include/secrets.example.h to include/secrets.h and fill in your Wi-Fi and MQTT details"
#endif

using dep::Grid;
using dep::ROWS;

static WiFiClient net;
static PubSubClient mqtt(net);
static Preferences prefs;
static dep::Rng rng(1);

static Grid shown;          // what the panel shows now
static Grid target;         // what it should show
static Grid saved;          // last text from Home Assistant (restored after the info screen)
static bool silentUpdate = false;
static uint32_t infoUntil = 0;
static int lastFullRefreshDay = -1;
static uint32_t lastLightPublish = 0;
static uint32_t lastMqttAttempt = 0;

static String topic(const char* sub) { return String(MQTT_TOPIC_ROOT) + "/" + sub; }

// ------------------------------------------------------------------ time helpers
static bool timeValid(struct tm& t) { return getLocalTime(&t, 0) && t.tm_year > 120; }

static bool quietNow() {
  struct tm t;
  if (!timeValid(t)) return false;
  return dep::inQuietHours(t.tm_hour * 60 + t.tm_min, QUIET_START_MIN, QUIET_END_MIN);
}

// ------------------------------------------------------------------ persistence
static void saveGrid() {
  prefs.begin("departures", false);
  for (int r = 0; r < ROWS; ++r) prefs.putString(("r" + String(r)).c_str(), saved.rows[r].c_str());
  prefs.end();
}

static void loadGrid() {
  prefs.begin("departures", true);
  for (int r = 0; r < ROWS; ++r) saved.setRow(r, prefs.getString(("r" + String(r)).c_str(), "").c_str());
  prefs.end();
}

// ------------------------------------------------------------------ the flip engine
// Animates every changed row in turn: a couple of random-letter frames, then the final text.
static void applyTarget(bool silent) {
  const uint8_t mask = dep::changedRows(shown, target);
  if (!mask) return;
  for (int r = 0; r < ROWS; ++r) {
    if (!(mask & (1 << r))) continue;
    const int changed = dep::changedTiles(shown.rows[r], target.rows[r]);
    const int frames = FLIP_FRAMES_MIN + rng.below(FLIP_FRAMES_MAX - FLIP_FRAMES_MIN + 1);
    auto seq = dep::flipFrames(shown.rows[r], target.rows[r], silent ? 0 : frames, rng);
    for (size_t f = 0; f < seq.size(); ++f) {
      if (!silent) audio::clack((changed + (int)seq.size() - 1) / (int)seq.size(), 250);
      display::drawRow(r, seq[f]);
      mqtt.loop();
    }
    shown.rows[r] = target.rows[r];
    if (!silent) delay(ROW_STAGGER_MS);
  }
}

static void publishState() {
  JsonDocument doc;
  JsonArray lines = doc["lines"].to<JsonArray>();
  for (int r = 0; r < ROWS; ++r) lines.add(saved.rows[r].c_str());
  String out;
  serializeJson(doc, out);
  mqtt.publish(topic("board/state").c_str(), out.c_str(), true);
}

// ------------------------------------------------------------------ info screen (hold A + B)
static void showInfo() {
  char buf[40];
  target = Grid();
  target.setRow(0, "DEPARTURES BOARD");
  snprintf(buf, sizeof buf, "WIFI %s", WiFi.isConnected() ? WiFi.SSID().c_str() : "NOT CONNECTED");
  target.setRow(1, buf);
  target.setRow(2, ("IP " + WiFi.localIP().toString()).c_str());
  snprintf(buf, sizeof buf, "SIGNAL %d DBM", (int)WiFi.RSSI());
  target.setRow(3, buf);
  target.setRow(4, mqtt.connected() ? "HOME ASSISTANT OK" : "HOME ASSISTANT OFFLINE");
  snprintf(buf, sizeof buf, "LIGHT %d", leds::lightRaw());
  target.setRow(5, buf);
  target.setRow(6, "FW " __DATE__);
  applyTarget(true);
  infoUntil = millis() + INFO_SCREEN_MS;
}

// ------------------------------------------------------------------ MQTT
static void onMessage(char* t, byte* payload, unsigned int len) {
  String tp(t);
  String body;
  body.reserve(len);
  for (unsigned int i = 0; i < len; ++i) body += (char)payload[i];

  if (tp == topic("board/set")) {
    JsonDocument doc;
    if (deserializeJson(doc, body)) return;
    JsonArray lines = doc["lines"];
    for (int r = 0; r < ROWS && r < (int)lines.size(); ++r)
      if (!lines[r].isNull()) saved.setRow(r, lines[r].as<const char*>());
    JsonArray cols = doc["row_colors"];
    for (int r = 0; r < ROWS && r < (int)cols.size(); ++r) {
      uint8_t cr, cg, cb;
      if (dep::parseHexColor(cols[r] | "", cr, cg, cb)) leds::setRowColor(r, cr, cg, cb);
    }
    silentUpdate = doc["silent"] | false;
  } else if (tp.startsWith(topic("board/row/")) && tp.endsWith("/set")) {
    const int r = tp.substring(topic("board/row/").length()).toInt() - 1;
    if (r < 0 || r >= ROWS) return;
    saved.setRow(r, body.c_str());
    silentUpdate = false;
  } else {
    return;
  }
  saveGrid();
  publishState();
  if (!infoUntil) target = saved;
}

static void publishDiscovery() {
  const String dev = "{\"identifiers\":[\"" DEVICE_NAME "\"],\"name\":\"Departures Board\",\"manufacturer\":\"LLH Labs\",\"model\":\"Family Departures Board rev A.1\"}";
  for (const char* b : {"A", "B"}) {
    String cfg = String("{\"automation_type\":\"trigger\",\"topic\":\"") + topic("button/") + b +
                 "\",\"payload\":\"press\",\"type\":\"button_short_press\",\"subtype\":\"button_" + b +
                 "\",\"device\":" + dev + "}";
    mqtt.publish((String("homeassistant/device_automation/" DEVICE_NAME "/button_") + b + "/config").c_str(), cfg.c_str(), true);
  }
  String s = String("{\"name\":\"Light level\",\"unique_id\":\"" DEVICE_NAME "_light\",\"state_topic\":\"") +
             topic("sensor/light") + "\",\"availability_topic\":\"" + topic("status") +
             "\",\"state_class\":\"measurement\",\"icon\":\"mdi:brightness-6\",\"device\":" + dev + "}";
  mqtt.publish("homeassistant/sensor/" DEVICE_NAME "/light/config", s.c_str(), true);
}

static void mqttConnect() {
  if (mqtt.connected() || !WiFi.isConnected() || millis() - lastMqttAttempt < 5000) return;
  lastMqttAttempt = millis();
  if (!mqtt.connect(DEVICE_NAME, MQTT_USER, MQTT_PASSWORD, topic("status").c_str(), 1, true, "offline")) return;
  mqtt.publish(topic("status").c_str(), "online", true);
  mqtt.subscribe(topic("board/set").c_str());
  mqtt.subscribe(topic("board/row/+/set").c_str());
  publishDiscovery();
  publishState();
}

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  rng = dep::Rng(esp_random());
  buttons::begin();
  leds::begin();
  audio::begin();
  display::begin();

  loadGrid();
  bool empty = true;
  for (int r = 0; r < ROWS; ++r) empty &= saved.rows[r] == std::string(dep::COLS, ' ');
  if (empty) {
    saved.setRow(0, "FAMILY DEPARTURES");
    saved.setRow(2, "WAITING FOR");
    saved.setRow(3, "HOME ASSISTANT");
  }
  shown = saved;
  target = saved;
  display::drawAll(shown);

  WiFi.mode(WIFI_STA);
  WiFi.setHostname(DEVICE_NAME);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  configTzTime(TIMEZONE, NTP_SERVER);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setBufferSize(2048);
  mqtt.setCallback(onMessage);
}

void loop() {
  mqttConnect();
  mqtt.loop();
  leds::tick();

  const bool quiet = quietNow();
  audio::setMuted(quiet);
  leds::setEnabled(!quiet);

  switch (buttons::poll()) {
    case buttons::PRESS_A:
      mqtt.publish(topic("button/A").c_str(), "press");
      if (!quiet) audio::clack(1);
      break;
    case buttons::PRESS_B:
      mqtt.publish(topic("button/B").c_str(), "press");
      if (!quiet) audio::clack(1);
      break;
    case buttons::HOLD_BOTH:
      showInfo();
      break;
    default:
      break;
  }

  if (infoUntil && (int32_t)(millis() - infoUntil) >= 0) {
    infoUntil = 0;
    target = saved;
  }

  if (!(quiet && QUIET_DEFER_UPDATES) && !(target == shown)) {
    applyTarget(quiet || silentUpdate);
    silentUpdate = false;
  }

  struct tm t;
  if (timeValid(t) && t.tm_hour * 60 + t.tm_min == NIGHTLY_FULL_REFRESH_MIN && t.tm_yday != lastFullRefreshDay) {
    lastFullRefreshDay = t.tm_yday;
    display::drawAll(shown);   // full refresh clears partial-update ghosting
  }

  if (mqtt.connected() && millis() - lastLightPublish > 60000) {
    lastLightPublish = millis();
    mqtt.publish(topic("sensor/light").c_str(), String(leds::lightRaw()).c_str());
  }
  delay(5);
}
