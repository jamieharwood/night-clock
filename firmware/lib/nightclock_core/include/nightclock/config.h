#pragma once

#include "nightclock/buttons.h"
#include "nightclock/color.h"
#include "nightclock/lux_curve.h"

#include <string>

namespace nightclock {

struct ClockConfig {
  std::string wifi_ssid;
  std::string wifi_password;
  std::string ntp_server = "pool.ntp.org";
  std::string posix_tz = "GMT0BST,M3.5.0/1,M10.5.0/2";
  bool hour24 = true;
  bool colon_blink = true;
  Rgb day_color{0, 180, 255};
  Rgb night_color{180, 16, 0};
  bool auto_night_color = true;
  float night_lux_threshold = 2.0f;
  LuxCurveConfig lux;
  ButtonAction btn_short[4] = {ButtonAction::ToggleWebUi, ButtonAction::BrightnessBoost,
                               ButtonAction::CycleColor, ButtonAction::ShowBattery};
  ButtonAction btn_long[4] = {ButtonAction::ManualNtpSync, ButtonAction::ToggleNightMode,
                              ButtonAction::ShowDate, ButtonAction::Webhook};
  std::string webhook_url;
  uint16_t ntp_interval_hours = 8;
};

std::string serialize_config(const ClockConfig& cfg);
bool deserialize_config(const std::string& json, ClockConfig& cfg);

}  // namespace nightclock
