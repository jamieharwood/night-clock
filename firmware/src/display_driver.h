#pragma once

#include "nightclock/color.h"
#include "nightclock/tlc5947.h"

class DisplayDriver {
 public:
  void begin();
  void show_time(int hour, int minute, bool hour24, bool colon_on,
                 const nightclock::Rgb12& color, const nightclock::Rgb12& colon);
  void show_glyphs(const uint8_t glyphs[4], bool colon_on, const nightclock::Rgb12& color,
                   const nightclock::Rgb12& colon);
  void blank();
};
