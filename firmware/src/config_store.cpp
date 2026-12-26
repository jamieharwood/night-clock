#include "config_store.h"

#include <Preferences.h>

namespace config_store {
namespace {
Preferences prefs;
}

void begin() { prefs.begin("nightclock", false); }

nightclock::ClockConfig load() {
  nightclock::ClockConfig cfg;
  const String json = prefs.getString("cfg", "");
  if (json.length() > 0) {
    nightclock::deserialize_config(std::string(json.c_str()), cfg);
  }
  return cfg;
}

void save(const nightclock::ClockConfig& cfg) {
  const std::string json = nightclock::serialize_config(cfg);
  prefs.putString("cfg", json.c_str());
}

}  // namespace config_store
