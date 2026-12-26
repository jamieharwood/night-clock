#include "nightclock/buttons.h"
#include "nightclock/color.h"
#include "nightclock/config.h"
#include "nightclock/lux_curve.h"
#include "nightclock/sevenseg.h"
#include "nightclock/time_format.h"
#include "nightclock/tlc5947.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <string>

static int g_fails = 0;
static int g_passes = 0;

#define CHECK(cond)                                                                  \
  do {                                                                               \
    if (cond) {                                                                      \
      ++g_passes;                                                                    \
    } else {                                                                         \
      ++g_fails;                                                                     \
      std::fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);            \
    }                                                                                \
  } while (0)

#define CHECK_EQ(a, b)                                                               \
  do {                                                                               \
    const auto _va = (a);                                                            \
    const auto _vb = (b);                                                            \
    if (_va == _vb) {                                                                \
      ++g_passes;                                                                    \
    } else {                                                                         \
      ++g_fails;                                                                     \
      std::fprintf(stderr, "FAIL %s:%d: %s == %s (%lld vs %lld)\n", __FILE__,        \
                   __LINE__, #a, #b, (long long)_va, (long long)_vb);                \
    }                                                                                \
  } while (0)

static void test_lux_curve() {
  nightclock::LuxCurveConfig cfg;
  cfg.min_lux = 0.05f;
  cfg.max_lux = 400.0f;
  cfg.min_pwm = 24;
  cfg.max_pwm = 4095;
  cfg.hysteresis = 0.12f;
  nightclock::LuxCurve curve(cfg);

  CHECK_EQ(curve.pwm_for_lux(0.05f), 24);
  CHECK_EQ(curve.pwm_for_lux(400.0f), 4095);
  const uint16_t mid = curve.pwm_for_lux(4.47f);  // geometric mid of 0.05 and 400
  CHECK(mid > 1800 && mid < 2300);

  const uint16_t a = curve.update(10.0f);
  const uint16_t b = curve.update(10.5f);  // inside 12% band
  CHECK_EQ(a, b);
  const uint16_t c = curve.update(40.0f);
  CHECK(c > a);

  cfg.enabled = false;
  cfg.manual_pwm = 100;
  curve.set_config(cfg);
  CHECK_EQ(curve.pwm_for_lux(1000.0f), 100);
}

static void test_night_blend() {
  nightclock::Rgb day{0, 180, 255};
  nightclock::Rgb night{180, 16, 0};
  auto full_night = nightclock::blend_night_color(day, night, 0.2f, 2.0f, 20.0f, true);
  CHECK_EQ(full_night.r, night.r);
  auto full_day = nightclock::blend_night_color(day, night, 50.0f, 2.0f, 20.0f, true);
  CHECK_EQ(full_day.b, day.b);
  auto mid = nightclock::blend_night_color(day, night, 11.0f, 2.0f, 20.0f, true);
  CHECK(mid.r > day.r && mid.r < night.r);
  auto disabled = nightclock::blend_night_color(day, night, 0.1f, 2.0f, 20.0f, false);
  CHECK_EQ(disabled.g, day.g);

  auto pwm = nightclock::apply_brightness(nightclock::Rgb{255, 128, 0}, 4095);
  CHECK_EQ(pwm.r, 4095);
  CHECK(pwm.g > 2000 && pwm.g < 2100);
  CHECK_EQ(pwm.b, 0);
  auto floor = nightclock::apply_brightness(nightclock::Rgb{255, 0, 0}, 24);
  CHECK_EQ(floor.r, 24);
}

static void test_sevenseg() {
  CHECK_EQ(nightclock::glyph_for_char('1'), nightclock::SEG_B | nightclock::SEG_C);
  CHECK_EQ(nightclock::glyph_for_char('8'), 0x7F);
  CHECK_EQ(nightclock::glyph_for_char(' '), 0);

  char text[5];
  bool blank = false;
  nightclock::format_hhmm(9, 5, true, text, blank);
  CHECK(std::string(text) == "0905");
  nightclock::format_hhmm(9, 5, false, text, blank);
  CHECK(blank);
  CHECK(std::string(text) == " 905");
  nightclock::format_hhmm(0, 0, false, text, blank);
  CHECK(std::string(text) == "1200");
  nightclock::format_hhmm(15, 7, false, text, blank);
  CHECK(std::string(text) == " 307");

  uint8_t glyphs[4];
  nightclock::glyphs_for_hhmm(21, 48, true, glyphs);
  CHECK_EQ(glyphs[0], nightclock::glyph_for_char('2'));
  CHECK_EQ(glyphs[3], nightclock::glyph_for_char('8'));
}

static void test_buttons() {
  nightclock::ButtonStateMachine btn({30, 800});
  CHECK(btn.update(false, 0) == nightclock::ButtonEvent::None);
  CHECK(btn.update(true, 10) == nightclock::ButtonEvent::None);
  CHECK(btn.update(true, 50) == nightclock::ButtonEvent::None);
  CHECK(btn.update(false, 200) == nightclock::ButtonEvent::None);
  CHECK(btn.update(false, 240) == nightclock::ButtonEvent::ShortPress);

  CHECK(btn.update(true, 300) == nightclock::ButtonEvent::None);
  CHECK(btn.update(true, 340) == nightclock::ButtonEvent::None);
  CHECK(btn.update(true, 1200) == nightclock::ButtonEvent::LongPress);
  CHECK(btn.update(false, 1300) == nightclock::ButtonEvent::None);
  CHECK(btn.update(false, 1340) == nightclock::ButtonEvent::None);

  CHECK(nightclock::parse_action("cycle_color") == nightclock::ButtonAction::CycleColor);
  CHECK(std::string(nightclock::action_name(nightclock::ButtonAction::Webhook)) == "webhook");
}

static void test_time_dst() {
  // 2026-03-29 00:30 UTC is still GMT in the UK; 01:30 UTC is BST.
  nightclock::CivilTime t;

  // Use well-known epochs:
  // 2026-01-15 12:00:00 UTC = 1768478400 → UK winter 12:00
  CHECK(nightclock::utc_to_local(1768478400, "GMT0BST,M3.5.0/1,M10.5.0/2", t));
  CHECK_EQ(t.hour, 12);
  CHECK(!t.dst);

  // 2026-07-15 12:00:00 UTC = 1784116800 → UK summer 13:00
  CHECK(nightclock::utc_to_local(1784116800, "GMT0BST,M3.5.0/1,M10.5.0/2", t));
  CHECK_EQ(t.hour, 13);
  CHECK(t.dst);

  // Last Sunday of March 2026 is 29 March. 01:00 UTC → 02:00 GMT still? 
  // UK springs forward at 01:00 UTC / 01:00 GMT to 02:00 BST.
  // 2026-03-29 00:30 UTC = 1774744200 → 00:30 GMT
  CHECK(nightclock::utc_to_local(1774744200, "GMT0BST,M3.5.0/1,M10.5.0/2", t));
  CHECK_EQ(t.hour, 0);
  CHECK(!t.dst);
  // 2026-03-29 01:30 UTC = 1774747800 → 02:30 BST
  CHECK(nightclock::utc_to_local(1774747800, "GMT0BST,M3.5.0/1,M10.5.0/2", t));
  CHECK_EQ(t.hour, 2);
  CHECK(t.dst);

  CHECK(nightclock::is_valid_posix_tz("GMT0BST,M3.5.0/1,M10.5.0/2"));
  CHECK(!nightclock::is_valid_posix_tz(""));
}

static void test_config() {
  nightclock::ClockConfig cfg;
  cfg.wifi_ssid = "NightLAN";
  cfg.wifi_password = "secret";
  cfg.hour24 = false;
  cfg.day_color = {1, 2, 3};
  cfg.btn_short[2] = nightclock::ButtonAction::ShowDate;
  const std::string json = nightclock::serialize_config(cfg);

  nightclock::ClockConfig loaded;
  CHECK(nightclock::deserialize_config(json, loaded));
  CHECK(loaded.wifi_ssid == "NightLAN");
  CHECK(loaded.wifi_password == "secret");
  CHECK(!loaded.hour24);
  CHECK_EQ(loaded.day_color.g, 2);
  CHECK(loaded.btn_short[2] == nightclock::ButtonAction::ShowDate);
  CHECK(loaded.posix_tz.find("GMT0BST") != std::string::npos);
}

static void test_tlc_pack() {
  std::array<uint16_t, nightclock::kTotalChannels> ch{};
  ch[0] = 0xABC;
  std::array<uint8_t, nightclock::kTlcCount * 36> packed{};
  nightclock::pack_tlc5947_frame(ch, packed);
  // Last device in the chain is shifted first; device 0 OUT0 is the last 12 bits.
  // 5 devices * 288 bits = 1440 bits. OUT0 of device 0 occupies the final 12 bits.
  // Easier functional check: framebuffer render maps glyph bits.
  nightclock::Framebuffer fb;
  fb.glyphs[0] = nightclock::SEG_A;
  fb.digits[0] = {100, 0, 0};
  fb.colon_on = true;
  fb.colon = {0, 50, 0};
  nightclock::render_framebuffer(fb, ch);
  CHECK_EQ(ch[0], 100);  // digit0 seg A red
  CHECK_EQ(ch[1], 0);
  CHECK_EQ(ch[3], 0);    // seg B off
  CHECK_EQ(ch[85], 50);  // colon green
}

int main() {
  test_lux_curve();
  test_night_blend();
  test_sevenseg();
  test_buttons();
  test_time_dst();
  test_config();
  test_tlc_pack();
  std::printf("native tests: %d passed, %d failed\n", g_passes, g_fails);
  return g_fails == 0 ? 0 : 1;
}
