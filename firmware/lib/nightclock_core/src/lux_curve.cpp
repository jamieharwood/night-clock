#include "nightclock/lux_curve.h"

#include <algorithm>
#include <cmath>

namespace nightclock {

uint16_t clamp_pwm12(int value) {
  if (value < 0) {
    return 0;
  }
  if (value > 4095) {
    return 4095;
  }
  return static_cast<uint16_t>(value);
}

LuxCurve::LuxCurve(LuxCurveConfig cfg) { set_config(cfg); }

void LuxCurve::set_config(const LuxCurveConfig& cfg) {
  cfg_ = cfg;
  if (cfg_.min_lux < 0.001f) {
    cfg_.min_lux = 0.001f;
  }
  if (cfg_.max_lux <= cfg_.min_lux) {
    cfg_.max_lux = cfg_.min_lux * 10.0f;
  }
  if (cfg_.min_pwm > cfg_.max_pwm) {
    std::swap(cfg_.min_pwm, cfg_.max_pwm);
  }
  cfg_.min_pwm = clamp_pwm12(cfg_.min_pwm);
  cfg_.max_pwm = clamp_pwm12(cfg_.max_pwm);
  if (cfg_.hysteresis < 0.0f) {
    cfg_.hysteresis = 0.0f;
  }
}

uint16_t LuxCurve::pwm_for_lux(float lux) const {
  if (!cfg_.enabled) {
    return cfg_.manual_pwm == 0 ? cfg_.max_pwm : clamp_pwm12(cfg_.manual_pwm);
  }
  if (cfg_.manual_pwm > 0) {
    return clamp_pwm12(cfg_.manual_pwm);
  }
  if (lux < cfg_.min_lux) {
    lux = cfg_.min_lux;
  }
  if (lux > cfg_.max_lux) {
    lux = cfg_.max_lux;
  }
  const float log_min = std::log(cfg_.min_lux);
  const float log_max = std::log(cfg_.max_lux);
  const float t = (std::log(lux) - log_min) / (log_max - log_min);
  const float pwm = static_cast<float>(cfg_.min_pwm) +
                    t * static_cast<float>(cfg_.max_pwm - cfg_.min_pwm);
  return clamp_pwm12(static_cast<int>(std::lround(pwm)));
}

uint16_t LuxCurve::update(float lux) {
  if (lux < 0.0f) {
    lux = 0.0f;
  }
  if (last_lux_ < 0.0f) {
    last_lux_ = lux;
    last_pwm_ = pwm_for_lux(lux);
    return last_pwm_;
  }

  const float band = std::max(cfg_.hysteresis, 0.0f);
  const float lo = last_lux_ * (1.0f - band);
  const float hi = last_lux_ * (1.0f + band);
  if (lux >= lo && lux <= hi && cfg_.manual_pwm == 0 && cfg_.enabled) {
    return last_pwm_;
  }

  last_lux_ = lux;
  last_pwm_ = pwm_for_lux(lux);
  return last_pwm_;
}

}  // namespace nightclock
