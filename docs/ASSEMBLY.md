# Assembly

1. Order two digit boards and one controller board from the Gerber, BOM, and CPL files. Ask JLCPCB to assemble SMD parts. Fit the 2.54 mm headers, CR2032 holder, and tactile switches by hand if they are not in the assembly quote.
2. Inspect LED polarity against the TCWIN pinout in `docs/ARCHITECTURE.md` before first power.
3. Program the ESP32-S3 over USB-C: `cd firmware && pio run -e esp32s3 -t upload`.
4. Print the enclosure parts. Each half is 206.8 × 152.8 × 72 mm. Use the baffle behind the diffuser, and fit the diffuser on the front face.
5. Mount each digit board on the M3 standoffs. Plug the left board into controller J2 and the right board into J3 with a short 2×8 cable or stacking header.
6. Fit two 21700 cells in parallel in the left cradle, positive to `VBAT` and negative to `CELL_N`. Do not reverse the cells. The DW01A / 8205A stage is the pack protection.
7. Fit the CR2032 with the positive terminal up.
8. Close the rear covers, join the halves with the printed pins, and fit the button caps.
9. First boot creates the setup access point if no Wi-Fi credentials are stored. Set time zone, colours, night threshold, and button actions in the web UI.
10. On battery, the web UI sleeps after the boot sync. Press the button assigned to Toggle Web UI to wake it. USB-C keeps the UI available and charges the pack.
