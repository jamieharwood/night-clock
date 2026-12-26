#include "nightclock/time_format.h"

#include <cstdlib>
#include <cstring>
#include <ctime>

namespace nightclock {

bool is_valid_posix_tz(const char* posix_tz) {
  if (posix_tz == nullptr || posix_tz[0] == '\0') {
    return false;
  }
  // POSIX TZ strings always start with a standard-time abbreviation or offset.
  return std::strlen(posix_tz) < 64;
}

bool utc_to_local(std::time_t utc, const char* posix_tz, CivilTime& out) {
  if (!is_valid_posix_tz(posix_tz)) {
    return false;
  }
  const char* old = std::getenv("TZ");
  char saved[80] = {0};
  if (old != nullptr) {
    std::strncpy(saved, old, sizeof(saved) - 1);
  }
  setenv("TZ", posix_tz, 1);
  tzset();
  std::tm local {};
  const std::tm* converted = localtime_r(&utc, &local);
  if (converted == nullptr) {
    if (old != nullptr) {
      setenv("TZ", saved, 1);
    } else {
      unsetenv("TZ");
    }
    tzset();
    return false;
  }
  out.year = local.tm_year + 1900;
  out.month = local.tm_mon + 1;
  out.day = local.tm_mday;
  out.hour = local.tm_hour;
  out.minute = local.tm_min;
  out.second = local.tm_sec;
  out.wday = local.tm_wday;
  out.dst = local.tm_isdst > 0;
  if (old != nullptr) {
    setenv("TZ", saved, 1);
  } else {
    unsetenv("TZ");
  }
  tzset();
  return true;
}

}  // namespace nightclock
