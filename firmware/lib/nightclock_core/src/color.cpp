#include "nightclock/color.h"

#include "nightclock/lux_curve.h"

#include <algorithm>
#include <cmath>

namespace nightclock {
namespace {

uint8_t lerp_u8(uint8_t a, uint8_t b, float t) {
  const float v = static_cast<float>(a) + (static_cast<float>(b) - static_cast<float>(a)) * t;
  return static_cast<uint8_t>(std::lround(std::min(255.0f, std::max(0.0f, v))));
}

}  // namespace

Rgb blend_night_color(const Rgb& day, const Rgb& night, float lux, float night_lux,
                      float day_lux, bool auto_night_color) {
  if (!auto_night_color) {
    return day;
  }
  if (day_lux <= night_lux) {
    day_lux = night_lux + 1.0f;
  }
  if (lux <= night_lux) {
    return night;
  }
  if (lux >= day_lux) {
    return day;
  }
  const float t = (lux - night_lux) / (day_lux - night_lux);
  return Rgb{lerp_u8(night.r, day.r, t), lerp_u8(night.g, day.g, t),
             lerp_u8(night.b, day.b, t)};
}

Rgb12 apply_brightness(const Rgb& color, uint16_t pwm12) {
  pwm12 = clamp_pwm12(pwm12);
  auto scale = [pwm12](uint8_t c) -> uint16_t {
    return static_cast<uint16_t>((static_cast<uint32_t>(c) * pwm12 + 127) / 255);
  };
  return Rgb12{scale(color.r), scale(color.g), scale(color.b)};
}

}  // namespace nightclock
