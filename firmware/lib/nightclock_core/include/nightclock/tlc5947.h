#pragma once

#include "nightclock/color.h"

#include <array>
#include <cstdint>

namespace nightclock {

// 4 digits × 7 segments × RGB = 84 channels, plus 2 colon dots × RGB = 6.
// Five TLC5947 devices × 24 channels = 120, last 30 unused.
constexpr int kTlcCount = 5;
constexpr int kChannelsPerTlc = 24;
constexpr int kTotalChannels = kTlcCount * kChannelsPerTlc;

struct Framebuffer {
  std::array<Rgb12, 4> digits{};
  std::array<uint8_t, 4> glyphs{};
  Rgb12 colon{};
  bool colon_on = true;
};

// Pack grayscale into TLC5947 bit order: OUT23..OUT0, 12 bits each, MSB first.
void pack_tlc5947_frame(const std::array<uint16_t, kTotalChannels>& channels,
                        std::array<uint8_t, kTlcCount * 36>& out);

void render_framebuffer(const Framebuffer& fb, std::array<uint16_t, kTotalChannels>& channels);

}  // namespace nightclock
