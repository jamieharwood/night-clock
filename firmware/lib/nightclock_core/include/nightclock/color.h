#pragma once

#include <cstdint>

namespace nightclock {

struct Rgb {
  uint8_t r = 0;
  uint8_t g = 0;
  uint8_t b = 0;
  Rgb() = default;
  Rgb(uint8_t rr, uint8_t gg, uint8_t bb) : r(rr), g(gg), b(bb) {}
};

struct Rgb12 {
  uint16_t r = 0;
  uint16_t g = 0;
  uint16_t b = 0;
  Rgb12() = default;
  Rgb12(uint16_t rr, uint16_t gg, uint16_t bb) : r(rr), g(gg), b(bb) {}
};

// Blend day→night colour as lux falls through [night_lux, day_lux].
Rgb blend_night_color(const Rgb& day, const Rgb& night, float lux, float night_lux,
                      float day_lux, bool auto_night_color);

// Scale an 8-bit colour by 12-bit brightness into 12-bit channel PWM.
Rgb12 apply_brightness(const Rgb& color, uint16_t pwm12);

}  // namespace nightclock
