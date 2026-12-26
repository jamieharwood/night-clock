#!/usr/bin/env python3
"""Helpers for generating KiCad 8 schematic and PCB files."""

from __future__ import annotations

import math
import re
import uuid
from pathlib import Path

SYM_DIR = Path("/usr/share/kicad/symbols")
FP_DIR = Path("/usr/share/kicad/footprints")


def new_uuid() -> str:
    return str(uuid.uuid4())


def extract_sexpr(text: str, start: int) -> str:
    depth = 0
    for i, ch in enumerate(text[start:], start):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    raise ValueError("unbalanced s-expression")


def load_lib_symbol(lib_file: Path, name: str) -> str:
    text = lib_file.read_text(encoding="utf-8")
    needle = f'(symbol "{name}"'
    idx = text.find(needle)
    if idx < 0:
        raise KeyError(f"{name} not in {lib_file}")
    sexpr = extract_sexpr(text, idx)
    # Derived symbols keep pins on the parent.
    extends = re.search(r'\(extends "([^"]+)"\)', sexpr)
    if extends and "(pin " not in sexpr:
        parent = load_lib_symbol(lib_file, extends.group(1))
        sexpr = parent.replace(extends.group(1), name)
    return sexpr


def rename_lib_symbol(sexpr: str, lib: str, name: str) -> str:
    return sexpr.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)


def parse_symbol_pins(sexpr: str) -> dict[str, tuple[float, float, int]]:
    pins: dict[str, tuple[float, float, int]] = {}
    for m in re.finditer(
        r'\(pin\s+\S+\s+\S+\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+(\d+)\)[\s\S]*?\(number\s+"([^"]+)"',
        sexpr,
    ):
        pins[m.group(4)] = (float(m.group(1)), float(m.group(2)), int(m.group(3)))
    return pins


def rotate_point(x: float, y: float, rot: int) -> tuple[float, float]:
    r = rot % 360
    if r == 0:
        return x, y
    if r == 90:
        return -y, x
    if r == 180:
        return -x, -y
    if r == 270:
        return y, -x
    rad = math.radians(r)
    return x * math.cos(rad) - y * math.sin(rad), x * math.sin(rad) + y * math.cos(rad)


class Schematic:
    def __init__(self, title: str, paper: str = "A2"):
        self.title = title
        self.paper = paper
        self.lib_symbols: dict[str, str] = {}
        self.items: list[str] = []
        self.pin_maps: dict[str, dict[str, tuple[float, float, int]]] = {}

    def add_lib(self, lib: str, name: str, sexpr: str | None = None) -> None:
        key = f"{lib}:{name}"
        if key in self.lib_symbols:
            return
        if sexpr is None:
            custom = Path(__file__).resolve().parents[1] / "symbols" / f"{lib}.kicad_sym"
            src = custom if custom.exists() else SYM_DIR / f"{lib}.kicad_sym"
            sexpr = load_lib_symbol(src, name)
        renamed = rename_lib_symbol(sexpr, lib, name) if sexpr.startswith(f'(symbol "{name}"') else sexpr
        if not renamed.startswith(f'(symbol "{lib}:{name}"'):
            renamed = renamed.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
        self.lib_symbols[key] = renamed
        self.pin_maps[key] = parse_symbol_pins(sexpr)

    def place(
        self,
        lib: str,
        name: str,
        ref: str,
        value: str,
        x: float,
        y: float,
        rot: int = 0,
        footprint: str = "",
        unit: int = 1,
    ) -> dict[str, tuple[float, float]]:
        key = f"{lib}:{name}"
        if key not in self.lib_symbols:
            self.add_lib(lib, name)
        x = round(x / 1.27) * 1.27
        y = round(y / 1.27) * 1.27
        uid = new_uuid()
        self.items.append(
            f"""  (symbol (lib_id "{key}") (at {x:.2f} {y:.2f} {rot}) (unit {unit})
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)
    (uuid "{uid}")
    (property "Reference" "{ref}" (at {x:.2f} {y - 5.08:.2f} 0)
      (effects (font (size 1.27 1.27))))
    (property "Value" "{value}" (at {x:.2f} {y + 5.08:.2f} 0)
      (effects (font (size 1.27 1.27))))
    (property "Footprint" "{footprint}" (at {x:.2f} {y:.2f} 0)
      (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0)
      (effects (font (size 1.27 1.27)) (hide yes)))
    (instances (project "nightclock" (path "/" (reference "{ref}") (unit {unit}))))
  )"""
        )
        world: dict[str, tuple[float, float]] = {}
        for num, (px, py, prot) in self.pin_maps[key].items():
            rx, ry = rotate_point(px, py, rot)
            # KiCad schematic Y grows downward in the file? In eeschema, +Y is up in
            # symbol space but the sheet Y increases downward. Symbol pin coords
            # already use +Y up; sheet placement uses +Y down, so invert Y.
            world[num] = (x + rx, y - ry)
        return world

    def wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        self.items.append(
            f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) (stroke (width 0) (type default)) (uuid "{new_uuid()}"))'
        )

    def label(self, name: str, x: float, y: float, rot: int = 0) -> None:
        self.items.append(
            f'  (global_label "{name}" (shape input) (at {x:.2f} {y:.2f} {rot}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify left)) (uuid "{new_uuid()}"))'
        )

    def no_connect(self, x: float, y: float) -> None:
        self.items.append(f'  (no_connect (at {x:.2f} {y:.2f}) (uuid "{new_uuid()}"))')

    def stub_label(self, pin: tuple[float, float], net: str, dx: float = 5.08) -> None:
        x, y = pin
        # Keep stubs short so neighbouring symbol pins cannot touch.
        if abs(dx) > 5.08:
            dx = 5.08 if dx > 0 else -5.08
        self.wire(x, y, x + dx, y)
        self.label(net, x + dx, y, 0 if dx >= 0 else 180)

    def write(self, path: Path) -> None:
        libs = "\n".join(self.lib_symbols.values())
        body = "\n".join(self.items)
        path.write_text(
            f"""(kicad_sch
  (version 20231120)
  (generator "nightclock")
  (generator_version "8.0")
  (uuid "{new_uuid()}")
  (paper "{self.paper}")
  (title_block (title "{self.title}") (date "2026-12-26") (rev "A") (company "Night Clock"))
  (lib_symbols
{libs}
  )
{body}
  (sheet_instances (path "/" (page "1")))
)
""",
            encoding="utf-8",
        )
