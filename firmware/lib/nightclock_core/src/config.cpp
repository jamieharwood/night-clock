#include "nightclock/config.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <sstream>

namespace nightclock {
namespace {

std::string json_escape(const std::string& in) {
  std::string out;
  out.reserve(in.size());
  for (char c : in) {
    switch (c) {
      case '\\':
        out += "\\\\";
        break;
      case '"':
        out += "\\\"";
        break;
      case '\n':
        out += "\\n";
        break;
      default:
        out += c;
        break;
    }
  }
  return out;
}

bool extract_string(const std::string& json, const char* key, std::string& out) {
  const std::string needle = std::string("\"") + key + "\":";
  auto pos = json.find(needle);
  if (pos == std::string::npos) {
    return false;
  }
  pos += needle.size();
  while (pos < json.size() && (json[pos] == ' ')) {
    ++pos;
  }
  if (pos >= json.size() || json[pos] != '"') {
    return false;
  }
  ++pos;
  std::string value;
  while (pos < json.size() && json[pos] != '"') {
    if (json[pos] == '\\' && pos + 1 < json.size()) {
      value += json[pos + 1];
      pos += 2;
      continue;
    }
    value += json[pos++];
  }
  out = value;
  return true;
}

bool extract_number(const std::string& json, const char* key, double& out) {
  const std::string needle = std::string("\"") + key + "\":";
  auto pos = json.find(needle);
  if (pos == std::string::npos) {
    return false;
  }
  pos += needle.size();
  out = std::strtod(json.c_str() + pos, nullptr);
  return true;
}

bool extract_bool(const std::string& json, const char* key, bool& out) {
  const std::string needle = std::string("\"") + key + "\":";
  auto pos = json.find(needle);
  if (pos == std::string::npos) {
    return false;
  }
  pos += needle.size();
  while (pos < json.size() && json[pos] == ' ') {
    ++pos;
  }
  if (json.compare(pos, 4, "true") == 0) {
    out = true;
    return true;
  }
  if (json.compare(pos, 5, "false") == 0) {
    out = false;
    return true;
  }
  return false;
}

}  // namespace

std::string serialize_config(const ClockConfig& cfg) {
  std::ostringstream os;
  os << "{";
  os << "\"wifi_ssid\":\"" << json_escape(cfg.wifi_ssid) << "\",";
  os << "\"wifi_password\":\"" << json_escape(cfg.wifi_password) << "\",";
  os << "\"ntp_server\":\"" << json_escape(cfg.ntp_server) << "\",";
  os << "\"posix_tz\":\"" << json_escape(cfg.posix_tz) << "\",";
  os << "\"hour24\":" << (cfg.hour24 ? "true" : "false") << ",";
  os << "\"colon_blink\":" << (cfg.colon_blink ? "true" : "false") << ",";
  os << "\"day_r\":" << int(cfg.day_color.r) << ",\"day_g\":" << int(cfg.day_color.g)
     << ",\"day_b\":" << int(cfg.day_color.b) << ",";
  os << "\"night_r\":" << int(cfg.night_color.r) << ",\"night_g\":" << int(cfg.night_color.g)
     << ",\"night_b\":" << int(cfg.night_color.b) << ",";
  os << "\"auto_night_color\":" << (cfg.auto_night_color ? "true" : "false") << ",";
  os << "\"night_lux_threshold\":" << cfg.night_lux_threshold << ",";
  os << "\"auto_dim\":" << (cfg.lux.enabled ? "true" : "false") << ",";
  os << "\"min_lux\":" << cfg.lux.min_lux << ",";
  os << "\"max_lux\":" << cfg.lux.max_lux << ",";
  os << "\"min_pwm\":" << cfg.lux.min_pwm << ",";
  os << "\"max_pwm\":" << cfg.lux.max_pwm << ",";
  os << "\"hysteresis\":" << cfg.lux.hysteresis << ",";
  os << "\"manual_pwm\":" << cfg.lux.manual_pwm << ",";
  for (int i = 0; i < 4; ++i) {
    os << "\"btn" << i << "_short\":\"" << action_name(cfg.btn_short[i]) << "\",";
    os << "\"btn" << i << "_long\":\"" << action_name(cfg.btn_long[i]) << "\",";
  }
  os << "\"webhook_url\":\"" << json_escape(cfg.webhook_url) << "\",";
  os << "\"ntp_interval_hours\":" << cfg.ntp_interval_hours;
  os << "}";
  return os.str();
}

bool deserialize_config(const std::string& json, ClockConfig& cfg) {
  if (json.find('{') == std::string::npos) {
    return false;
  }
  extract_string(json, "wifi_ssid", cfg.wifi_ssid);
  extract_string(json, "wifi_password", cfg.wifi_password);
  extract_string(json, "ntp_server", cfg.ntp_server);
  extract_string(json, "posix_tz", cfg.posix_tz);
  extract_bool(json, "hour24", cfg.hour24);
  extract_bool(json, "colon_blink", cfg.colon_blink);
  double n = 0;
  if (extract_number(json, "day_r", n)) cfg.day_color.r = static_cast<uint8_t>(n);
  if (extract_number(json, "day_g", n)) cfg.day_color.g = static_cast<uint8_t>(n);
  if (extract_number(json, "day_b", n)) cfg.day_color.b = static_cast<uint8_t>(n);
  if (extract_number(json, "night_r", n)) cfg.night_color.r = static_cast<uint8_t>(n);
  if (extract_number(json, "night_g", n)) cfg.night_color.g = static_cast<uint8_t>(n);
  if (extract_number(json, "night_b", n)) cfg.night_color.b = static_cast<uint8_t>(n);
  extract_bool(json, "auto_night_color", cfg.auto_night_color);
  if (extract_number(json, "night_lux_threshold", n)) cfg.night_lux_threshold = static_cast<float>(n);
  extract_bool(json, "auto_dim", cfg.lux.enabled);
  if (extract_number(json, "min_lux", n)) cfg.lux.min_lux = static_cast<float>(n);
  if (extract_number(json, "max_lux", n)) cfg.lux.max_lux = static_cast<float>(n);
  if (extract_number(json, "min_pwm", n)) cfg.lux.min_pwm = static_cast<uint16_t>(n);
  if (extract_number(json, "max_pwm", n)) cfg.lux.max_pwm = static_cast<uint16_t>(n);
  if (extract_number(json, "hysteresis", n)) cfg.lux.hysteresis = static_cast<float>(n);
  if (extract_number(json, "manual_pwm", n)) cfg.lux.manual_pwm = static_cast<uint16_t>(n);
  std::string action;
  for (int i = 0; i < 4; ++i) {
    char key[24];
    std::snprintf(key, sizeof(key), "btn%d_short", i);
    if (extract_string(json, key, action)) cfg.btn_short[i] = parse_action(action.c_str());
    std::snprintf(key, sizeof(key), "btn%d_long", i);
    if (extract_string(json, key, action)) cfg.btn_long[i] = parse_action(action.c_str());
  }
  extract_string(json, "webhook_url", cfg.webhook_url);
  if (extract_number(json, "ntp_interval_hours", n)) {
    cfg.ntp_interval_hours = static_cast<uint16_t>(n);
  }
  return true;
}

}  // namespace nightclock
