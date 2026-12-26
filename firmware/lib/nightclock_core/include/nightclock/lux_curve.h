#pragma once

#include <cstdint>

namespace nightclock {

struct LuxCurveConfig {
  float min_lux = 0.05f;
  float max_lux = 400.0f;
  uint16_t min_pwm = 24;     // ultra-low bedroom floor, 12-bit
  uint16_t max_pwm = 4095;
  float hysteresis = 0.12f;  // 12% relative lux band
  bool enabled = true;
  uint16_t manual_pwm = 0;   // 0 = auto
};

class LuxCurve {
 public:
  explicit LuxCurve(LuxCurveConfig cfg = {});

  void set_config(const LuxCurveConfig& cfg);
  const LuxCurveConfig& config() const { return cfg_; }

  // Map lux to 12-bit PWM using a log curve. Applies hysteresis against the
  // last accepted lux sample so bedroom lighting flicker does not hunt.
  uint16_t update(float lux);

  uint16_t pwm_for_lux(float lux) const;
  float last_lux() const { return last_lux_; }
  uint16_t last_pwm() const { return last_pwm_; }

 private:
  LuxCurveConfig cfg_;
  float last_lux_ = -1.0f;
  uint16_t last_pwm_ = 0;
};

uint16_t clamp_pwm12(int value);

}  // namespace nightclock
