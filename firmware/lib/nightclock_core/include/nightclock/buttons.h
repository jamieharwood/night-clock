#pragma once

#include <cstdint>

namespace nightclock {

enum class ButtonEvent : uint8_t { None = 0, ShortPress, LongPress };

enum class ButtonAction : uint8_t {
  None = 0,
  ToggleWebUi,
  BrightnessBoost,
  CycleColor,
  ShowDate,
  ShowBattery,
  ToggleNightMode,
  ManualNtpSync,
  Webhook,
};

struct ButtonConfig {
  uint32_t debounce_ms = 30;
  uint32_t long_press_ms = 800;
};

class ButtonStateMachine {
 public:
  explicit ButtonStateMachine(ButtonConfig cfg = {});

  // pressed is the debounced-raw electrical state (true = held).
  ButtonEvent update(bool pressed, uint32_t now_ms);

 private:
  ButtonConfig cfg_;
  bool stable_ = false;
  bool last_raw_ = false;
  bool long_fired_ = false;
  uint32_t last_change_ms_ = 0;
  uint32_t press_start_ms_ = 0;
};

ButtonAction parse_action(const char* name);
const char* action_name(ButtonAction action);

}  // namespace nightclock
