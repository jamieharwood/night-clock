#include "nightclock/sevenseg.h"

namespace nightclock {

uint8_t glyph_for_char(char c) {
  switch (c) {
    case '0':
      return SEG_A | SEG_B | SEG_C | SEG_D | SEG_E | SEG_F;
    case '1':
      return SEG_B | SEG_C;
    case '2':
      return SEG_A | SEG_B | SEG_D | SEG_E | SEG_G;
    case '3':
      return SEG_A | SEG_B | SEG_C | SEG_D | SEG_G;
    case '4':
      return SEG_B | SEG_C | SEG_F | SEG_G;
    case '5':
      return SEG_A | SEG_C | SEG_D | SEG_F | SEG_G;
    case '6':
      return SEG_A | SEG_C | SEG_D | SEG_E | SEG_F | SEG_G;
    case '7':
      return SEG_A | SEG_B | SEG_C;
    case '8':
      return SEG_A | SEG_B | SEG_C | SEG_D | SEG_E | SEG_F | SEG_G;
    case '9':
      return SEG_A | SEG_B | SEG_C | SEG_D | SEG_F | SEG_G;
    case '-':
      return SEG_G;
    case ' ':
    default:
      return 0;
  }
}

void format_hhmm(int hour, int minute, bool hour24, char out[5], bool& leading_blank) {
  if (minute < 0) {
    minute = 0;
  }
  if (minute > 59) {
    minute = 59;
  }
  int h = hour;
  leading_blank = false;
  if (!hour24) {
    h = hour % 12;
    if (h == 0) {
      h = 12;
    }
    leading_blank = h < 10;
  } else {
    if (h < 0) {
      h = 0;
    }
    if (h > 23) {
      h = 23;
    }
  }
  out[0] = leading_blank ? ' ' : static_cast<char>('0' + (h / 10));
  out[1] = static_cast<char>('0' + (h % 10));
  out[2] = static_cast<char>('0' + (minute / 10));
  out[3] = static_cast<char>('0' + (minute % 10));
  out[4] = '\0';
}

void glyphs_for_hhmm(int hour, int minute, bool hour24, uint8_t out[4]) {
  char text[5];
  bool blank = false;
  format_hhmm(hour, minute, hour24, text, blank);
  for (int i = 0; i < 4; ++i) {
    out[i] = glyph_for_char(text[i]);
  }
}

}  // namespace nightclock
