#pragma once

#include "nightclock/config.h"

namespace config_store {
void begin();
nightclock::ClockConfig load();
void save(const nightclock::ClockConfig& cfg);
}  // namespace config_store
