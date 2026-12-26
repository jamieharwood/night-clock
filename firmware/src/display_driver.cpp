#include "display_driver.h"

#include "nightclock/sevenseg.h"
#include "pins.h"

#include <Arduino.h>
#include <array>

namespace {
std::array<uint16_t, nightclock::kTotalChannels> g_channels{};
std::array<uint8_t, nightclock::kTlcCount * 36> g_packed{};

void shift_out_frame() {
  digitalWrite(pins::kTlcBlank, HIGH);
  for (uint8_t byte : g_packed) {
    for (int b = 7; b >= 0; --b) {
      digitalWrite(pins::kTlcSin, (byte >> b) & 1);
      digitalWrite(pins::kTlcSclk, HIGH);
      digitalWrite(pins::kTlcSclk, LOW);
    }
  }
  digitalWrite(pins::kTlcXlat, HIGH);
  digitalWrite(pins::kTlcXlat, LOW);
  digitalWrite(pins::kTlcBlank, LOW);
}
}  // namespace

void DisplayDriver::begin() {
  pinMode(pins::kTlcSin, OUTPUT);
  pinMode(pins::kTlcSclk, OUTPUT);
  pinMode(pins::kTlcXlat, OUTPUT);
  pinMode(pins::kTlcBlank, OUTPUT);
  pinMode(pins::kLedBoostEn, OUTPUT);
  digitalWrite(pins::kTlcSclk, LOW);
  digitalWrite(pins::kTlcXlat, LOW);
  digitalWrite(pins::kTlcBlank, HIGH);
  digitalWrite(pins::kLedBoostEn, HIGH);
  blank();
}

void DisplayDriver::show_glyphs(const uint8_t glyphs[4], bool colon_on,
                                const nightclock::Rgb12& color,
                                const nightclock::Rgb12& colon) {
  nightclock::Framebuffer fb;
  for (int i = 0; i < 4; ++i) {
    fb.glyphs[i] = glyphs[i];
    fb.digits[i] = color;
  }
  fb.colon_on = colon_on;
  fb.colon = colon;
  nightclock::render_framebuffer(fb, g_channels);
  nightclock::pack_tlc5947_frame(g_channels, g_packed);
  shift_out_frame();
}

void DisplayDriver::show_time(int hour, int minute, bool hour24, bool colon_on,
                              const nightclock::Rgb12& color,
                              const nightclock::Rgb12& colon) {
  uint8_t glyphs[4];
  nightclock::glyphs_for_hhmm(hour, minute, hour24, glyphs);
  show_glyphs(glyphs, colon_on, color, colon);
}

void DisplayDriver::blank() {
  uint8_t glyphs[4] = {0, 0, 0, 0};
  show_glyphs(glyphs, false, {}, {});
}
