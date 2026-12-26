#include "nightclock/tlc5947.h"

#include "nightclock/lux_curve.h"

namespace nightclock {

void pack_tlc5947_frame(const std::array<uint16_t, kTotalChannels>& channels,
                        std::array<uint8_t, kTlcCount * 36>& out) {
  out.fill(0);
  // Devices are shifted last-in-chain first. Channel 0 of device 0 is OUT0.
  // Bitstream per device: 24 × 12 bits = 288 bits = 36 bytes, OUT23 first.
  int bit_index = 0;
  auto put_bit = [&](bool bit) {
    if (bit) {
      out[bit_index / 8] |= static_cast<uint8_t>(0x80 >> (bit_index % 8));
    }
    ++bit_index;
  };

  for (int dev = kTlcCount - 1; dev >= 0; --dev) {
    for (int ch = kChannelsPerTlc - 1; ch >= 0; --ch) {
      const uint16_t value = clamp_pwm12(channels[dev * kChannelsPerTlc + ch]);
      for (int b = 11; b >= 0; --b) {
        put_bit((value >> b) & 1);
      }
    }
  }
}

void render_framebuffer(const Framebuffer& fb, std::array<uint16_t, kTotalChannels>& channels) {
  channels.fill(0);
  // Mapping: digit d segment s colour c → channel (d*21 + s*3 + c)
  // Colon uses channels 84,85,86 (dot0 RGB) and 87,88,89 (dot1 RGB) on TLC #4.
  for (int d = 0; d < 4; ++d) {
    for (int s = 0; s < 7; ++s) {
      const bool on = (fb.glyphs[d] >> s) & 1;
      const int base = d * 21 + s * 3;
      channels[base + 0] = on ? fb.digits[d].r : 0;
      channels[base + 1] = on ? fb.digits[d].g : 0;
      channels[base + 2] = on ? fb.digits[d].b : 0;
    }
  }
  if (fb.colon_on) {
    channels[84] = fb.colon.r;
    channels[85] = fb.colon.g;
    channels[86] = fb.colon.b;
    channels[87] = fb.colon.r;
    channels[88] = fb.colon.g;
    channels[89] = fb.colon.b;
  }
}

}  // namespace nightclock
