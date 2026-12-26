# Night Clock architecture

## Display choice

The clock uses a documented discrete RGB LED board rather than the Houkem `KEM-40011-A/BRGB`. That module is the right physical size, but no public RGB pinout was available that could be checked against a datasheet. A guessed pinout would not be manufacturable.

Each digit is built from TCWIN `TC5050RGBF08-3CJH-AF53A` LEDs (LCSC C784540). The package pinout used on the board is the manufacturer order: pin 1 green anode, pin 2 red anode, pin 3 blue anode, pin 4 blue cathode, pin 5 red cathode, pin 6 green cathode. Anodes sit on +5 V. Cathodes return to TLC5947 constant-current sinks.

Three LEDs sit in parallel on each segment channel. A 3D-printed baffle and diffuser turn those LEDs into a 101.6 mm seven-segment digit. Two identical 190 × 136 mm digit boards make `HH` and `MM`. The colon is two RGB LEDs on the controller board. This split keeps each board inside both a practical JLCPCB panel and the 256 mm Bambu Lab P1S bed, and it keeps the controller on the left half.

Trade-off: a single integrated 4-inch module would be simpler to assemble, but only if its pinout were published and verified. The discrete board costs more placement work and needs the printed optics, and every LED net is inspectable.

## Boards

| Board | Size | Layers | Role |
| --- | --- | --- | --- |
| Digit, quantity 2 | 190 × 136 mm | 4 | Two digits, two TLC5947, board-link header |
| Controller | 180 × 110 mm | 4 | ESP32-S3, charger, gauge, RTC, colon, buttons, sensor |

Digit copper: +5 V pour on F.Cu, GND plane on In1.Cu, signals on F.Cu, In2.Cu, and B.Cu. Controller copper: signals on F.Cu and B.Cu, with some Freerouting escapes on the inner layers, GND plane on In1.Cu, +3V3 plane on In2.Cu.

KiCad 8 ERC and DRC, error severity: 0 violations and 0 unconnected pads on both boards.

## Power path

USB-C `TYPE-C-31-M-12` uses 5.1 kΩ CC resistors to GND. `BQ25895` charges the pack and powers the system from USB or battery through its power path. Charge enable is tied on, OTG is tied off, ILIM is 200 Ω, and DSEL is pulled to GND through 10 kΩ. Two 21700 cells sit in parallel on `VBAT` / `CELL_N`. `DW01A` plus an `8205A` dual FET disconnect the pack on over-charge, over-discharge, or over-current. `MAX17048` reports cell voltage and state of charge. `AP2112K-3.3` makes the logic rail from `SYS`. `MT3608` boosts `SYS` to about 5.1 V for the LED rail, enabled from GPIO16.

`VBUS` is divided by 100 kΩ / 100 kΩ onto GPIO15 so firmware can tell USB power from battery power.

## Time, light, and controls

- RTC: `DS3231SN` on I2C, CR2032 backup in a Keystone 3034 holder.
- Light: `VEML7700` on I2C, looking through a window in the right half.
- MCU: `ESP32-S3-WROOM-1-N16R2` (LCSC C2913205). The N16R8 module was out of stock; N16R2 uses the same footprint with 16 MB flash and 2 MB PSRAM.
- LED drivers: five TLC5947 devices, 120 channels. Digit boards use 84 channels. Colon channels are 84–89 on the controller driver.
- Buttons: four top-edge switches, active low, 10 kΩ pull-ups.

### Controller pin map

| Function | ESP32 GPIO | Module pin |
| --- | --- | --- |
| I2C SDA | 8 | 12 |
| I2C SCL | 9 | 17 |
| TLC SIN | 11 | 19 |
| TLC SCLK | 12 | 20 |
| TLC XLAT | 13 | 21 |
| TLC BLANK | 14 | 22 |
| Button 1–4 | 4–7 | 4–7 |
| USB present | 15 | 8 |
| LED boost enable | 16 | 9 |
| Status LED | 21 | 23 |
| USB D− / D+ | 19 / 20 | 13 / 14 |

### Digit link, J2 left and J3 right

| Pin | Net |
| --- | --- |
| 1, 11 | +5 V |
| 2, 4, 10, 12 | GND |
| 3 | +3V3 |
| 5 | TLC data into that board |
| 6 | SCLK |
| 7 | XLAT |
| 8 | BLANK |
| 9 | data onward from the left board; unused on the right board |

## Firmware

PlatformIO Arduino on ESP32-S3. Native unit tests cover the lux curve, night-color blend, time formatting, seven-segment glyphs, button short/long press, and config serialization.

On USB power the web UI stays available. On battery, Wi-Fi sleeps after the boot sync unless a button wakes the UI. NTP resync follows the configured interval, defaulting to the UK POSIX rule `GMT0BST,M3.5.0/1,M10.5.0/2`.

## Power and battery budget

Assumptions, stated so the estimate can be checked:

- Pack: 2 × 21700 in parallel, 5000 mAh each, 3.7 V nominal, 10 Ah usable before the protection cutoff. Use 85% of that, about 8.5 Ah, as the practical capacity.
- TLC5947 reference resistor 2.2 kΩ. Channel current is on the order of 20 mA, shared by three parallel LEDs.
- A lit segment therefore draws about 20 mA from the 5 V rail. A typical `HH:MM` uses about 20 segments, plus the colon.
- Boost and wiring efficiency about 80%. Night brightness is about 3% PWM. Day brightness is about 35% PWM.
- ESP32-S3 with Wi-Fi asleep and the display scanning: about 25 mA from the cell. Wi-Fi awake: about 110 mA, used for a short NTP window.

Night estimate: LED rail current ≈ 20 segments × 20 mA × 0.03 = 12 mA at 5 V, about 20 mA from the cell after boost loss, plus 25 mA controller, about 45 mA. Runtime ≈ 8500 mAh / 45 mA ≈ 190 hours, about 8 days, if the clock stays at the night floor.

Day estimate: 20 × 20 mA × 0.35 = 140 mA at 5 V, about 240 mA from the cell, plus 25 mA, about 265 mA. Runtime ≈ 8500 / 265 ≈ 32 hours.

A mixed day of 10 hours at day brightness and 14 hours at night brightness averages about 135 mA and lasts about 2.5 days. USB power-path operation covers continuous plugged-in use. These figures are engineering estimates, not measured pack tests.

## Enclosure

Each half is 206.8 × 152.8 × 72 mm and fits a 256 × 256 mm bed. The halves join with printed pins. Each half carries one 190 × 136 mm digit PCB, a baffle, and a diffuser. The left half also carries the controller, USB-C cutout, and 21700 cradle. The right half has the VEML7700 window. Four button holes sit on the top edge.
