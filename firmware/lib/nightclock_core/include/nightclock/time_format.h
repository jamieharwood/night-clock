#pragma once

#include <ctime>

namespace nightclock {

struct CivilTime {
  int year = 2026;
  int month = 1;
  int day = 1;
  int hour = 0;
  int minute = 0;
  int second = 0;
  int wday = 0;
  bool dst = false;
};

// Apply a POSIX TZ string and convert UTC epoch seconds to local civil time.
bool utc_to_local(std::time_t utc, const char* posix_tz, CivilTime& out);

bool is_valid_posix_tz(const char* posix_tz);

}  // namespace nightclock
