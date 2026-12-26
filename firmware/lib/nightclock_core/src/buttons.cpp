#include "nightclock/buttons.h"

#include <cstring>

namespace nightclock {

ButtonStateMachine::ButtonStateMachine(ButtonConfig cfg) : cfg_(cfg) {}

ButtonEvent ButtonStateMachine::update(bool pressed, uint32_t now_ms) {
  if (pressed != last_raw_) {
    last_raw_ = pressed;
    last_change_ms_ = now_ms;
  }
  if ((now_ms - last_change_ms_) < cfg_.debounce_ms) {
    return ButtonEvent::None;
  }

  ButtonEvent ev = ButtonEvent::None;
  if (pressed != stable_) {
    stable_ = pressed;
    if (stable_) {
      press_start_ms_ = now_ms;
      long_fired_ = false;
    } else if (!long_fired_) {
      ev = ButtonEvent::ShortPress;
    }
  } else if (stable_ && !long_fired_ && (now_ms - press_start_ms_) >= cfg_.long_press_ms) {
    long_fired_ = true;
    ev = ButtonEvent::LongPress;
  }
  return ev;
}

ButtonAction parse_action(const char* name) {
  if (name == nullptr) {
    return ButtonAction::None;
  }
  if (std::strcmp(name, "toggle_web_ui") == 0) return ButtonAction::ToggleWebUi;
  if (std::strcmp(name, "brightness_boost") == 0) return ButtonAction::BrightnessBoost;
  if (std::strcmp(name, "cycle_color") == 0) return ButtonAction::CycleColor;
  if (std::strcmp(name, "show_date") == 0) return ButtonAction::ShowDate;
  if (std::strcmp(name, "show_battery") == 0) return ButtonAction::ShowBattery;
  if (std::strcmp(name, "toggle_night_mode") == 0) return ButtonAction::ToggleNightMode;
  if (std::strcmp(name, "manual_ntp_sync") == 0) return ButtonAction::ManualNtpSync;
  if (std::strcmp(name, "webhook") == 0) return ButtonAction::Webhook;
  return ButtonAction::None;
}

const char* action_name(ButtonAction action) {
  switch (action) {
    case ButtonAction::None:
      return "none";
    case ButtonAction::ToggleWebUi:
      return "toggle_web_ui";
    case ButtonAction::BrightnessBoost:
      return "brightness_boost";
    case ButtonAction::CycleColor:
      return "cycle_color";
    case ButtonAction::ShowDate:
      return "show_date";
    case ButtonAction::ShowBattery:
      return "show_battery";
    case ButtonAction::ToggleNightMode:
      return "toggle_night_mode";
    case ButtonAction::ManualNtpSync:
      return "manual_ntp_sync";
    case ButtonAction::Webhook:
      return "webhook";
  }
  return "none";
}

}  // namespace nightclock
