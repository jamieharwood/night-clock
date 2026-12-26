#pragma once

// Night Clock ESP32-S3-WROOM-1 pin map. Keep in sync with hardware schematic.
namespace pins {
constexpr int kI2cSda = 8;
constexpr int kI2cScl = 9;
constexpr int kTlcSin = 11;
constexpr int kTlcSclk = 12;
constexpr int kTlcXlat = 13;
constexpr int kTlcBlank = 14;
constexpr int kBtn1 = 4;
constexpr int kBtn2 = 5;
constexpr int kBtn3 = 6;
constexpr int kBtn4 = 7;
constexpr int kUsbPresent = 15;  // VBUS divider / charger PG optional
constexpr int kLedBoostEn = 16;
constexpr int kStatusLed = 21;
}  // namespace pins
