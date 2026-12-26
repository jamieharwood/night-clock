#include <Arduino.h>

#include "config_store.h"
#include "display_driver.h"
#include "pins.h"
#include "web_ui.h"

#include "nightclock/buttons.h"
#include "nightclock/color.h"
#include "nightclock/lux_curve.h"
#include "nightclock/sevenseg.h"
#include "nightclock/time_format.h"

#include <Adafruit_MAX1704X.h>
#include <Adafruit_VEML7700.h>
#include <ArduinoJson.h>
#include <DNSServer.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <RTClib.h>
#include <WebServer.h>
#include <WiFi.h>
#include <Wire.h>
#include <ctime>

namespace {

DisplayDriver display;
Adafruit_VEML7700 veml;
Adafruit_MAX17048 gauge;
RTC_DS3231 rtc;
WebServer server(80);
DNSServer dns;
nightclock::ClockConfig cfg;
nightclock::LuxCurve lux_curve;
nightclock::ButtonStateMachine buttons[4];

bool wifi_ready = false;
bool ap_mode = false;
bool web_awake = false;
bool night_override = false;
bool boost_override = false;
uint32_t boost_until_ms = 0;
uint32_t overlay_until_ms = 0;
enum class Overlay { None, Date, Battery } overlay = Overlay::None;
uint32_t last_ntp_ms = 0;
float last_lux = 0;
uint16_t last_pwm = 0;
float battery_pct = 0;
float battery_v = 0;

const int kBtnPins[4] = {pins::kBtn1, pins::kBtn2, pins::kBtn3, pins::kBtn4};

nightclock::CivilTime now_local() {
  nightclock::CivilTime civil;
  const DateTime n = rtc.now();
  nightclock::utc_to_local(n.unixtime(), cfg.posix_tz.c_str(), civil);
  return civil;
}

void apply_tz() {
  setenv("TZ", cfg.posix_tz.c_str(), 1);
  tzset();
}

bool sync_ntp() {
  if (WiFi.status() != WL_CONNECTED) {
    return false;
  }
  configTzTime(cfg.posix_tz.c_str(), cfg.ntp_server.c_str(), "time.nist.gov");
  struct tm timeinfo {};
  if (!getLocalTime(&timeinfo, 8000)) {
    return false;
  }
  rtc.adjust(DateTime(timeinfo.tm_year + 1900, timeinfo.tm_mon + 1, timeinfo.tm_mday,
                      timeinfo.tm_hour, timeinfo.tm_min, timeinfo.tm_sec));
  last_ntp_ms = millis();
  return true;
}

void start_ap() {
  ap_mode = true;
  wifi_ready = false;
  WiFi.mode(WIFI_AP);
  WiFi.softAP("NightClock-Setup");
  dns.start(53, "*", WiFi.softAPIP());
}

void start_wifi() {
  if (cfg.wifi_ssid.empty()) {
    start_ap();
    return;
  }
  WiFi.mode(WIFI_STA);
  WiFi.begin(cfg.wifi_ssid.c_str(), cfg.wifi_password.c_str());
  const uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 12000) {
    delay(150);
  }
  if (WiFi.status() == WL_CONNECTED) {
    wifi_ready = true;
    ap_mode = false;
    apply_tz();
    sync_ntp();
  } else {
    start_ap();
  }
}

void fire_webhook() {
  if (cfg.webhook_url.empty() || WiFi.status() != WL_CONNECTED) {
    return;
  }
  HTTPClient http;
  http.begin(cfg.webhook_url.c_str());
  http.GET();
  http.end();
}

void dispatch(nightclock::ButtonAction action) {
  switch (action) {
    case nightclock::ButtonAction::None:
      break;
    case nightclock::ButtonAction::ToggleWebUi:
      web_awake = !web_awake;
      if (web_awake && !wifi_ready && !ap_mode) {
        start_wifi();
      }
      break;
    case nightclock::ButtonAction::BrightnessBoost:
      boost_override = true;
      boost_until_ms = millis() + 15000;
      break;
    case nightclock::ButtonAction::CycleColor: {
      static const nightclock::Rgb presets[] = {
          {0, 180, 255}, {255, 80, 0}, {0, 255, 90}, {255, 255, 255}, {180, 0, 255}};
      static int idx = 0;
      idx = (idx + 1) % 5;
      cfg.day_color = presets[idx];
      config_store::save(cfg);
      break;
    }
    case nightclock::ButtonAction::ShowDate:
      overlay = Overlay::Date;
      overlay_until_ms = millis() + 3000;
      break;
    case nightclock::ButtonAction::ShowBattery:
      overlay = Overlay::Battery;
      overlay_until_ms = millis() + 3000;
      break;
    case nightclock::ButtonAction::ToggleNightMode:
      night_override = !night_override;
      break;
    case nightclock::ButtonAction::ManualNtpSync:
      if (!wifi_ready) {
        start_wifi();
      }
      sync_ntp();
      break;
    case nightclock::ButtonAction::Webhook:
      fire_webhook();
      break;
  }
}

void handle_root() { server.send_P(200, "text/html", kIndexHtml); }

void handle_status() {
  const auto t = now_local();
  char buf[8];
  bool blank = false;
  nightclock::format_hhmm(t.hour, t.minute, cfg.hour24, buf, blank);
  JsonDocument doc;
  char pretty[8];
  snprintf(pretty, sizeof(pretty), "%c%c:%c%c", buf[0], buf[1], buf[2], buf[3]);
  doc["time"] = pretty;
  doc["lux"] = last_lux;
  doc["pwm"] = last_pwm;
  doc["battery_pct"] = battery_pct;
  doc["battery_v"] = battery_v;
  doc["wifi"] = wifi_ready ? "connected" : (ap_mode ? "ap" : "offline");
  String out;
  serializeJson(doc, out);
  server.send(200, "application/json", out);
}

void handle_get_config() {
  JsonDocument doc;
  doc["wifi_ssid"] = cfg.wifi_ssid;
  doc["wifi_password"] = cfg.wifi_password;
  doc["ntp_server"] = cfg.ntp_server;
  doc["posix_tz"] = cfg.posix_tz;
  doc["hour24"] = cfg.hour24;
  doc["colon_blink"] = cfg.colon_blink;
  doc["day_r"] = cfg.day_color.r;
  doc["day_g"] = cfg.day_color.g;
  doc["day_b"] = cfg.day_color.b;
  doc["night_r"] = cfg.night_color.r;
  doc["night_g"] = cfg.night_color.g;
  doc["night_b"] = cfg.night_color.b;
  doc["auto_night_color"] = cfg.auto_night_color;
  doc["night_lux_threshold"] = cfg.night_lux_threshold;
  doc["auto_dim"] = cfg.lux.enabled;
  doc["min_pwm"] = cfg.lux.min_pwm;
  doc["max_pwm"] = cfg.lux.max_pwm;
  doc["manual_pwm"] = cfg.lux.manual_pwm;
  for (int i = 0; i < 4; ++i) {
    char key[20];
    snprintf(key, sizeof(key), "btn%d_short", i);
    doc[key] = nightclock::action_name(cfg.btn_short[i]);
    snprintf(key, sizeof(key), "btn%d_long", i);
    doc[key] = nightclock::action_name(cfg.btn_long[i]);
  }
  doc["webhook_url"] = cfg.webhook_url;
  String out;
  serializeJson(doc, out);
  server.send(200, "application/json", out);
}

void handle_post_config() {
  JsonDocument doc;
  if (deserializeJson(doc, server.arg("plain"))) {
    server.send(400, "application/json", "{\"ok\":false}");
    return;
  }
  if (doc["wifi_ssid"].is<const char*>()) cfg.wifi_ssid = doc["wifi_ssid"].as<const char*>();
  if (doc["wifi_password"].is<const char*>()) cfg.wifi_password = doc["wifi_password"].as<const char*>();
  if (doc["ntp_server"].is<const char*>()) cfg.ntp_server = doc["ntp_server"].as<const char*>();
  if (doc["posix_tz"].is<const char*>()) cfg.posix_tz = doc["posix_tz"].as<const char*>();
  if (doc["hour24"].is<bool>()) cfg.hour24 = doc["hour24"];
  if (doc["colon_blink"].is<bool>()) cfg.colon_blink = doc["colon_blink"];
  if (doc["day_r"].is<int>()) cfg.day_color.r = doc["day_r"];
  if (doc["day_g"].is<int>()) cfg.day_color.g = doc["day_g"];
  if (doc["day_b"].is<int>()) cfg.day_color.b = doc["day_b"];
  if (doc["night_r"].is<int>()) cfg.night_color.r = doc["night_r"];
  if (doc["night_g"].is<int>()) cfg.night_color.g = doc["night_g"];
  if (doc["night_b"].is<int>()) cfg.night_color.b = doc["night_b"];
  if (doc["auto_night_color"].is<bool>()) cfg.auto_night_color = doc["auto_night_color"];
  if (doc["night_lux_threshold"].is<float>()) cfg.night_lux_threshold = doc["night_lux_threshold"];
  if (doc["auto_dim"].is<bool>()) cfg.lux.enabled = doc["auto_dim"];
  if (doc["min_pwm"].is<int>()) cfg.lux.min_pwm = doc["min_pwm"];
  if (doc["max_pwm"].is<int>()) cfg.lux.max_pwm = doc["max_pwm"];
  if (doc["manual_pwm"].is<int>()) cfg.lux.manual_pwm = doc["manual_pwm"];
  if (doc["webhook_url"].is<const char*>()) cfg.webhook_url = doc["webhook_url"].as<const char*>();
  for (int i = 0; i < 4; ++i) {
    char key[20];
    snprintf(key, sizeof(key), "btn%d_short", i);
    if (doc[key].is<const char*>()) cfg.btn_short[i] = nightclock::parse_action(doc[key]);
    snprintf(key, sizeof(key), "btn%d_long", i);
    if (doc[key].is<const char*>()) cfg.btn_long[i] = nightclock::parse_action(doc[key]);
  }
  lux_curve.set_config(cfg.lux);
  apply_tz();
  config_store::save(cfg);
  server.send(200, "application/json", "{\"ok\":true}");
}

void handle_sync() {
  const bool ok = sync_ntp();
  server.send(ok ? 200 : 503, "application/json", ok ? "{\"ok\":true}" : "{\"ok\":false}");
}

void setup_web() {
  server.on("/", handle_root);
  server.on("/api/status", handle_status);
  server.on("/api/config", HTTP_GET, handle_get_config);
  server.on("/api/config", HTTP_POST, handle_post_config);
  server.on("/api/sync", HTTP_POST, handle_sync);
  server.onNotFound([]() {
    if (ap_mode) {
      server.sendHeader("Location", "http://192.168.4.1/");
      server.send(302, "text/plain", "");
    } else {
      server.send(404, "text/plain", "not found");
    }
  });
  server.begin();
}

}  // namespace

void setup() {
  Serial.begin(115200);
  pinMode(pins::kStatusLed, OUTPUT);
  pinMode(pins::kUsbPresent, INPUT);
  for (int pin : kBtnPins) {
    pinMode(pin, INPUT_PULLUP);
  }
  Wire.begin(pins::kI2cSda, pins::kI2cScl);
  config_store::begin();
  cfg = config_store::load();
  lux_curve.set_config(cfg.lux);
  apply_tz();
  display.begin();
  veml.begin();
  veml.setGain(VEML7700_GAIN_1);
  veml.setIntegrationTime(VEML7700_IT_100MS);
  gauge.begin();
  rtc.begin();
  if (rtc.lostPower()) {
    rtc.adjust(DateTime(F(__DATE__), F(__TIME__)));
  }
  start_wifi();
  setup_web();
}

void loop() {
  const uint32_t now = millis();
  if (ap_mode) {
    dns.processNextRequest();
  }
  if (web_awake || ap_mode) {
    server.handleClient();
  }

  for (int i = 0; i < 4; ++i) {
    const bool pressed = digitalRead(kBtnPins[i]) == LOW;
    const auto ev = buttons[i].update(pressed, now);
    if (ev == nightclock::ButtonEvent::ShortPress) {
      dispatch(cfg.btn_short[i]);
    } else if (ev == nightclock::ButtonEvent::LongPress) {
      dispatch(cfg.btn_long[i]);
    }
  }

  last_lux = veml.readLux();
  last_pwm = lux_curve.update(last_lux);
  if (boost_override && now < boost_until_ms) {
    last_pwm = cfg.lux.max_pwm;
  } else {
    boost_override = false;
  }

  battery_v = gauge.cellVoltage();
  battery_pct = gauge.cellPercent();

  const bool usb = digitalRead(pins::kUsbPresent) == HIGH;
  if (usb) {
    web_awake = true;
    if (!wifi_ready && !ap_mode) {
      start_wifi();
    }
  } else if (!web_awake && wifi_ready && (now - last_ntp_ms) > 20000UL) {
    WiFi.disconnect(true);
    WiFi.mode(WIFI_OFF);
    wifi_ready = false;
  }
  if (cfg.ntp_interval_hours > 0 &&
      (now - last_ntp_ms) > static_cast<uint32_t>(cfg.ntp_interval_hours) * 3600000UL) {
    if (!wifi_ready) {
      start_wifi();
    }
    sync_ntp();
  }

  const auto civil = now_local();
  nightclock::Rgb color = nightclock::blend_night_color(
      cfg.day_color, cfg.night_color, last_lux, cfg.night_lux_threshold,
      cfg.night_lux_threshold * 8.0f, cfg.auto_night_color || night_override);
  if (night_override) {
    color = cfg.night_color;
  }
  const auto pwm_color = nightclock::apply_brightness(color, last_pwm);
  const bool colon_on = !cfg.colon_blink || (civil.second % 2 == 0);

  if (overlay != Overlay::None && now < overlay_until_ms) {
    uint8_t glyphs[4] = {0, 0, 0, 0};
    if (overlay == Overlay::Date) {
      glyphs[0] = nightclock::glyph_for_char(static_cast<char>('0' + civil.day / 10));
      glyphs[1] = nightclock::glyph_for_char(static_cast<char>('0' + civil.day % 10));
      glyphs[2] = nightclock::glyph_for_char(static_cast<char>('0' + civil.month / 10));
      glyphs[3] = nightclock::glyph_for_char(static_cast<char>('0' + civil.month % 10));
    } else {
      int pct = static_cast<int>(battery_pct + 0.5f);
      if (pct > 99) pct = 99;
      glyphs[1] = nightclock::glyph_for_char(static_cast<char>('0' + pct / 10));
      glyphs[2] = nightclock::glyph_for_char(static_cast<char>('0' + pct % 10));
    }
    display.show_glyphs(glyphs, false, pwm_color, pwm_color);
  } else {
    overlay = Overlay::None;
    display.show_time(civil.hour, civil.minute, cfg.hour24, colon_on, pwm_color, pwm_color);
  }

  delay(20);
}
