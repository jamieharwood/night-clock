#pragma once

#include <cstdint>

namespace nightclock {

// Segment bits: A B C D E F G  (bit0 = A ... bit6 = G)
constexpr uint8_t SEG_A = 1u << 0;
constexpr uint8_t SEG_B = 1u << 1;
constexpr uint8_t SEG_C = 1u << 2;
constexpr uint8_t SEG_D = 1u << 3;
constexpr uint8_t SEG_E = 1u << 4;
constexpr uint8_t SEG_F = 1u << 5;
constexpr uint8_t SEG_G = 1u << 6;

uint8_t glyph_for_char(char c);
void format_hhmm(int hour, int minute, bool hour24, char out[5], bool& leading_blank);
void glyphs_for_hhmm(int hour, int minute, bool hour24, uint8_t out[4]);

}  // namespace nightclock
