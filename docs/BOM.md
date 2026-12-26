# Bill of materials

LCSC numbers below were checked against the LCSC product page title during this design. Confirm stock and the exact JLCPCB assembly listing before ordering. Parts without an LCSC number are listed by manufacturer part or footprint and should be matched in the JLCPCB parts library at order time.

## Controller board

| Qty | Designators | Part | LCSC |
| --- | --- | --- | --- |
| 1 | U1 | ESP32-S3-WROOM-1-N16R2 | C2913205 |
| 1 | U2 | BQ25895RTWR | C80200 |
| 1 | U3 | DW01A | C351410 |
| 1 | Q1 | 8205A, TSSOP-8, HXY | C5148694 |
| 1 | U4 | MAX17048G+T10 | C2682616 |
| 1 | U5 | AP2112K-3.3 | C51118 |
| 1 | U6 | MT3608 | C84817 |
| 1 | U7 | DS3231SN | C9866 |
| 1 | U8 | VEML7700 | C504893 |
| 1 | U9 | TLC5947DAP | C1554203 |
| 2 | D1, D2 | TC5050RGBF08-3CJH-AF53A | C784540 |
| 1 | D3 | B5819W | C8598 |
| 1 | D4 | 0603 green LED | C72041 |
| 1 | J1 | TYPE-C-31-M-12 | C165948 |
| 1 | L1 | 1 µH, Bourns SRN4018 footprint | match at order |
| 1 | L2 | 10 µH, Bourns SRN4018 footprint | match at order |
| 1 | BT1 | CR2032 holder, Keystone 3034 footprint | match at order |
| 4 | SW1–SW4 | PTS647 tactile switch | match at order |
| 2 | J2, J3 | 2×8 2.54 mm header | match at order |
| 2 | J4, J5 | 1×2 2.54 mm header | C492401 for a 2-pin header; confirm orientation |
| 2 | R1, R2 | 5.1 kΩ 0603 | C23186 |
| 1 | R3 | 200 Ω 0603 | C8218 |
| 12 | R4–R6, R9–R17, R23 | 10 kΩ 0603 | C25804 |
| 1 | R7 | 2.2 kΩ 0603 | C4190 |
| 1 | R8 | 75 kΩ 0603 | C23242 |
| 2 | R18, R19 | 100 kΩ 0603 | C25803 |
| 1 | R20 | 1 kΩ 0603 | C21190 |
| 6 | C1, C2, C5–C7 | 10 µF 0805 | C15850 |
| 1 | C3 | 4.7 µF 0805 | C1779 |
| 1 | C4 | 47 nF 0603 | C1622 |
| 1 | C8 | 22 µF 0805 | C45783 |
| 2 | C9, C15 | 1 µF 0603 | C15849 |
| 5 | C10–C14 | 100 nF 0603 | C14663 |

## One digit board, build two

| Qty | Designators | Part | LCSC |
| --- | --- | --- | --- |
| 42 | D1–D42 | TC5050RGBF08-3CJH-AF53A | C784540 |
| 2 | U1, U2 | TLC5947DAP | C1554203 |
| 2 | R1, R2 | 2.2 kΩ 0603 | C4190 |
| 2 | C1, C2 | 100 nF 0603 | C14663 |
| 1 | J1 | 2×8 2.54 mm header | match at order |

## Mechanical and pack

| Qty | Part |
| --- | --- |
| 2 | 21700 Li-ion cells, parallel, protected by the on-board DW01A / 8205A |
| 1 | CR2032 |
| 1 | Printed enclosure set from `enclosure/stl` |
| 8 | M3 screws for the board standoffs |

JLCPCB upload files:

- `hardware/digit/gerbers`, `hardware/digit/bom_jlcpcb.csv`, `hardware/digit/cpl_jlcpcb.csv`
- `hardware/controller/gerbers`, `hardware/controller/bom_jlcpcb.csv`, `hardware/controller/cpl_jlcpcb.csv`

Digit drivers, resistors, capacitors, and LEDs are on the bottom side. Review the CPL rotation in the JLCPCB preview before paying for assembly.
