# 4-inch RGB 7-segment night clock

A bedside `HH:MM` clock with 101.6 mm RGB digits, automatic ambient dimming, battery backup, and a local web UI.

The display is a documented discrete LED board, not an unverified integrated module. See `docs/ARCHITECTURE.md` for the pinout, power budget, and the reason that choice was made.

## Layout

- `hardware/digit` — two-digit LED board, KiCad project, Gerbers, BOM, CPL
- `hardware/controller` — ESP32-S3 controller, KiCad project, Gerbers, BOM, CPL
- `firmware` — ESP32 firmware, web UI, and native unit tests
- `enclosure` — parametric OpenSCAD and exported STL/3MF files
- `docs` — architecture, BOM, and assembly

## Checks

```bash
kicad-cli sch erc --severity-error hardware/digit/digit.kicad_sch
kicad-cli pcb drc --severity-error hardware/digit/digit.kicad_pcb
kicad-cli sch erc --severity-error hardware/controller/controller.kicad_sch
kicad-cli pcb drc --severity-error hardware/controller/controller.kicad_pcb
cd firmware && make test && pio run -e esp32s3
```

Regenerating `hardware/scripts/generate_controller.py` rewrites the schematic and keeps the existing routed controller PCB unless `NIGHTCLOCK_FORCE_PCB=1` is set.
