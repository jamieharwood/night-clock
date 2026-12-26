#!/usr/bin/env python3
"""Generate the identical 2-digit RGB LED board schematic and routed PCB."""

from __future__ import annotations

import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_helpers import FP_DIR, Schematic

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "digit"
BOARD_W = 190.0
BOARD_H = 136.0
DIGIT_CENTRES = ((56.0, 82.0), (138.0, 82.0))

# 7-segment LED centres for a 4-inch digit. Three LEDs per segment, wired in parallel.
SEGMENTS = {
    "A": [(0, 46), (0, 0)],  # placeholder replaced below
}


def digit_led_positions(cx: float, cy: float) -> dict[str, list[tuple[float, float]]]:
    # Digit height 101.6 mm, width 56 mm. Coordinates in mm, Y up on PCB.
    w, h = 56.0, 101.6
    left, right = cx - w / 2, cx + w / 2
    bot, top = cy - h / 2, cy + h / 2
    mid = cy
    inset = 8.0
    xs = [cx - 12, cx, cx + 12]
    ys_u = [mid + 16, mid + 28, mid + 40]
    ys_l = [mid - 16, mid - 28, mid - 40]
    return {
        "A": [(x, top - 4) for x in xs],
        "D": [(x, bot + 4) for x in xs],
        "G": [(x, mid) for x in xs],
        "F": [(left + 4, y) for y in ys_u],
        "B": [(right - 4, y) for y in ys_u],
        "E": [(left + 4, y) for y in ys_l],
        "C": [(right - 4, y) for y in ys_l],
    }


def build_schematic() -> None:
    sch = Schematic("Night Clock 2-digit RGB board", "A1")
    # Power symbols
    for lib, name in [
        ("power", "GND"),
        ("power", "+3V3"),
        ("power", "+5V"),
        ("power", "PWR_FLAG"),
        ("Driver_LED", "TLC5947DAP"),
        ("Device", "C"),
        ("Device", "R"),
        ("Connector_Generic", "Conn_02x08_Odd_Even"),
        ("nightclock", "LED_RGB_6"),
    ]:
        sch.add_lib(lib, name)

    # Connector
    j = sch.place(
        "Connector_Generic",
        "Conn_02x08_Odd_Even",
        "J1",
        "BOARD_LINK",
        40,
        80,
        footprint="Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical",
    )
    conn_nets = {
        "1": "+5V",
        "2": "GND",
        "3": "+3V3",
        "4": "GND",
        "5": "TLC_SIN",
        "6": "TLC_SCLK",
        "7": "TLC_XLAT",
        "8": "TLC_BLANK",
        "9": "TLC_SOUT",
        "10": "GND",
        "11": "+5V",
        "12": "GND",
        "13": "NC13",
        "14": "NC14",
        "15": "NC15",
        "16": "NC16",
    }
    for pin, net in conn_nets.items():
        if net.startswith("NC"):
            sch.no_connect(*j[pin])
        else:
            sch.stub_label(j[pin], net, 7.62)

    # Two TLC5947 drivers
    drivers = []
    for i, x in enumerate((110, 200)):
        pins = sch.place(
            "Driver_LED",
            "TLC5947DAP",
            f"U{i+1}",
            "TLC5947DAP",
            x,
            80,
            footprint="Package_SO:HTSSOP-32-1EP_6.1x11mm_P0.65mm_EP5.2x11mm_Mask4.11x4.36mm",
        )
        drivers.append(pins)
        sch.stub_label(pins["1"], "GND", -7.62)
        sch.stub_label(pins["32"], "+3V3", 7.62)
        sch.stub_label(pins["33"], "GND", 7.62)
        sch.stub_label(pins["3"], "TLC_SCLK", -7.62)
        sch.stub_label(pins["30"], "TLC_XLAT", 7.62)
        sch.stub_label(pins["2"], "TLC_BLANK", -7.62)
        if i == 0:
            sch.stub_label(pins["4"], "TLC_SIN", -7.62)
            sch.stub_label(pins["29"], "TLC_MID", 7.62)
        else:
            sch.stub_label(pins["4"], "TLC_MID", -7.62)
            sch.stub_label(pins["29"], "TLC_SOUT", 7.62)
        # IREF resistor
        r = sch.place("Device", "R", f"R{i+1}", "2.2k", x, 130, footprint="Resistor_SMD:R_0603_1608Metric")
        sch.stub_label(r["1"], "GND", -5.08)
        sch.stub_label(r["2"], f"IREF{i+1}", 5.08)
        sch.stub_label(pins["31"], f"IREF{i+1}", 7.62)
        # decoupling
        c = sch.place("Device", "C", f"C{i+1}", "100n", x + 25, 130, footprint="Capacitor_SMD:C_0603_1608Metric")
        sch.stub_label(c["1"], "+3V3", -5.08)
        sch.stub_label(c["2"], "GND", 5.08)

    # LEDs: 2 digits × 7 segments × 3 LEDs
    ref = 1
    segs = ["A", "B", "C", "D", "E", "F", "G"]
    for d in range(2):
        for si, seg in enumerate(segs):
            color_nets = {
                "R": f"D{d}{seg}R",
                "G": f"D{d}{seg}G",
                "B": f"D{d}{seg}B",
            }
            # map to driver outputs: digit d uses U(d+1), 7 segs × 3 = 21 channels
            base = si * 3
            drv = drivers[d]
            # OUT pins: OUT0 is pin 5
            out_pin = {n: str(5 + n) for n in range(24)}
            sch.stub_label(drv[out_pin[base + 0]], color_nets["R"], 10.16)
            sch.stub_label(drv[out_pin[base + 1]], color_nets["G"], 10.16)
            sch.stub_label(drv[out_pin[base + 2]], color_nets["B"], 10.16)
            for led_i in range(3):
                x = 50.8 + d * 254.0 + si * 30.48
                y = 203.2 + led_i * 30.48
                p = sch.place(
                    "nightclock",
                    "LED_RGB_6",
                    f"D{ref}",
                    "TC5050RGB",
                    x,
                    y,
                    footprint="LED_SMD:LED_RGB_5050-6",
                )
                ref += 1
                sch.stub_label(p["1"], "+5V", -7.62)  # GA
                sch.stub_label(p["2"], "+5V", -7.62)  # RA
                sch.stub_label(p["3"], "+5V", -7.62)  # BA
                sch.stub_label(p["6"], color_nets["G"], 7.62)
                sch.stub_label(p["5"], color_nets["R"], 7.62)
                sch.stub_label(p["4"], color_nets["B"], 7.62)
        for unused in range(21, 24):
            sch.no_connect(*drivers[d][str(5 + unused)])

    # Power flags
    for i, (net, x) in enumerate((("+5V", 40), ("+3V3", 70), ("GND", 100))):
        fl = sch.place("power", "PWR_FLAG", f"#FLG0{i+1}", "PWR_FLAG", x, 30)
        sch.stub_label(fl["1"], net, 5.08)
        pwr_name = "GND" if net == "GND" else net
        # power symbols
    g = sch.place("power", "GND", "#PWR01", "GND", 40, 45)
    sch.stub_label(g["1"], "GND", 5.08)
    v5 = sch.place("power", "+5V", "#PWR02", "+5V", 70, 45)
    sch.stub_label(v5["1"], "+5V", 5.08)
    v3 = sch.place("power", "+3V3", "#PWR03", "+3V3", 100, 45)
    sch.stub_label(v3["1"], "+3V3", 5.08)

    OUT.mkdir(parents=True, exist_ok=True)
    sch.write(OUT / "digit.kicad_sch")


def mm(x: float) -> int:
    return pcbnew.FromMM(x)


def add_fp(board, lib: str, name: str, ref: str, value: str, x: float, y: float, rot=0, back=False):
    pretty = FP_DIR / f"{lib}.pretty"
    fp = pcbnew.FootprintLoad(str(pretty), name)
    if fp is None:
        raise RuntimeError(f"missing footprint {lib}:{name}")
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    board.Add(fp)
    if rot:
        fp.SetOrientationDegrees(rot)
    if back:
        fp.Flip(fp.GetPosition(), False)
    return fp


def net(board, name: str):
    n = board.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
    return n


def set_pad(fp, num: str, board, name: str) -> None:
    pad = fp.FindPadByNumber(num)
    if pad is None:
        raise RuntimeError(f"{fp.GetReference()} missing pad {num}")
    pad.SetNet(net(board, name))


def track(board, x1, y1, x2, y2, netname, layer, width=0.25):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    t.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    t.SetNet(net(board, netname))
    board.Add(t)


def via(board, x, y, netname):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetWidth(mm(0.55))
    v.SetDrill(mm(0.3))
    v.SetNet(net(board, netname))
    board.Add(v)


def pad_xy(fp, num: str) -> tuple[float, float]:
    p = fp.FindPadByNumber(num).GetPosition()
    return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)


def apply_rules(board) -> None:
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_MinClearance = mm(0.2)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_ViasMinSize = mm(0.5)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_HoleToHoleMin = mm(0.25)
    ds.m_HoleClearance = mm(0.25)
    ds.m_ViasMinSize = mm(0.5)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_SolderMaskMinWidth = mm(0.1)
    nc = ds.m_NetSettings.m_DefaultNetClass
    nc.SetClearance(mm(0.2))
    nc.SetTrackWidth(mm(0.2))
    nc.SetViaDiameter(mm(0.55))
    nc.SetViaDrill(mm(0.3))


def add_mounting_hole(board, ref: str, x: float, y: float) -> None:
    fp = pcbnew.FootprintLoad(str(FP_DIR / "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    if fp is None:
        raise RuntimeError("missing mounting hole footprint")
    fp.SetReference(ref)
    fp.SetValue("M3")
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    board.Add(fp)


def build_pcb() -> None:
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    apply_rules(board)
    # outline
    for (x1, y1, x2, y2) in (
        (0, 0, BOARD_W, 0),
        (BOARD_W, 0, BOARD_W, BOARD_H),
        (BOARD_W, BOARD_H, 0, BOARD_H),
        (0, BOARD_H, 0, 0),
    ):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)

    leds = []
    ref = 1
    segs = ["A", "B", "C", "D", "E", "F", "G"]
    digit_centres = list(DIGIT_CENTRES)
    for d, (cx, cy) in enumerate(digit_centres):
        positions = digit_led_positions(cx, cy)
        for seg in segs:
            rot = 0 if seg in ("A", "D", "G") else 90
            for (x, y) in positions[seg]:
                fp = add_fp(board, "LED_SMD", "LED_RGB_5050-6", f"D{ref}", "TC5050RGB", x, y, rot=rot)
                set_pad(fp, "1", board, "+5V")
                set_pad(fp, "2", board, "+5V")
                set_pad(fp, "3", board, "+5V")
                set_pad(fp, "6", board, f"D{d}{seg}G")
                set_pad(fp, "5", board, f"D{d}{seg}R")
                set_pad(fp, "4", board, f"D{d}{seg}B")
                leds.append((fp, d, seg))
                ref += 1

    drivers = []
    for i, x in enumerate((56.0, 138.0)):
        fp = add_fp(
            board,
            "Package_SO",
            "HTSSOP-32-1EP_6.1x11mm_P0.65mm_EP5.2x11mm_Mask4.11x4.36mm",
            f"U{i+1}",
            "TLC5947DAP",
            x,
            11.0,
            back=True,
        )
        set_pad(fp, "1", board, "GND")
        set_pad(fp, "32", board, "+3V3")
        set_pad(fp, "33", board, "GND")
        set_pad(fp, "3", board, "TLC_SCLK")
        set_pad(fp, "30", board, "TLC_XLAT")
        set_pad(fp, "2", board, "TLC_BLANK")
        if i == 0:
            set_pad(fp, "4", board, "TLC_SIN")
            set_pad(fp, "29", board, "TLC_MID")
        else:
            set_pad(fp, "4", board, "TLC_MID")
            set_pad(fp, "29", board, "TLC_SOUT")
        drivers.append(fp)
        r = add_fp(board, "Resistor_SMD", "R_0603_1608Metric", f"R{i+1}", "2.2k", x + 16, 13.0, back=False)
        set_pad(r, "1", board, "GND")
        set_pad(r, "2", board, f"IREF{i+1}")
        set_pad(fp, "31", board, f"IREF{i+1}")
        c = add_fp(board, "Capacitor_SMD", "C_0603_1608Metric", f"C{i+1}", "100n", x - 34, 13.0, back=False)
        set_pad(c, "1", board, "+3V3")
        set_pad(c, "2", board, "GND")

    j = add_fp(
        board,
        "Connector_PinHeader_2.54mm",
        "PinHeader_2x08_P2.54mm_Vertical",
        "J1",
        "BOARD_LINK",
        12.0,
        78.0,
        back=True,
    )
    conn = {
        "1": "+5V",
        "2": "GND",
        "3": "+3V3",
        "4": "GND",
        "5": "TLC_SIN",
        "6": "TLC_SCLK",
        "7": "TLC_XLAT",
        "8": "TLC_BLANK",
        "9": "TLC_SOUT",
        "10": "GND",
        "11": "+5V",
        "12": "GND",
        "13": "NC13",
        "14": "NC14",
        "15": "NC15",
        "16": "NC16",
    }
    for p, n in conn.items():
        set_pad(j, p, board, n)

    # Map driver outputs
    for d, fp in enumerate(drivers):
        for si, seg in enumerate(segs):
            for ci, col in enumerate(("R", "G", "B")):
                ch = si * 3 + ci
                set_pad(fp, str(5 + ch), board, f"D{d}{seg}{col}")
        for ch in range(21, 24):
            set_pad(fp, str(5 + ch), board, "")

    def add_seg(netname, x1, y1, x2, y2, layer, width=0.2):
        if abs(x1 - x2) < 0.001 and abs(y1 - y2) < 0.001:
            return
        track(board, x1, y1, x2, y2, netname, layer, width)

    def fanout_via(fp, pin: str, netname: str) -> tuple[float, float]:
        px, py = pad_xy(fp, pin)
        ox = pcbnew.ToMM(fp.GetPosition().x)
        side = -1 if px < ox else 1
        outward = 2.4 if int(pin) % 2 == 0 else 3.6
        vx = px + side * outward
        add_seg(netname, px, py, vx, py, pcbnew.B_Cu, 0.2)
        return vx, py

    # Escape every cathode pad to a via, then daisy-chain the three LEDs on B.Cu.
    cathode_vias: dict[str, list[tuple[float, float]]] = {}
    for d, _fp in enumerate(drivers):
        for seg in segs:
            for col, pad_num in (("G", "6"), ("R", "5"), ("B", "4")):
                netname = f"D{d}{seg}{col}"
                vias = []
                for led_fp, ld, lseg in leds:
                    if ld != d or lseg != seg:
                        continue
                    px, py = pad_xy(led_fp, pad_num)
                    lx = pcbnew.ToMM(led_fp.GetPosition().x)
                    ly = pcbnew.ToMM(led_fp.GetPosition().y)
                    dx, dy = px - lx, py - ly
                    if abs(dx) >= abs(dy):
                        vx, vy = px + (1.9 if dx >= 0 else -1.9), py
                    else:
                        vx, vy = px, py + (-1.9 if dy < 0 else 1.9)
                    add_seg(netname, px, py, vx, vy, pcbnew.F_Cu, 0.2)
                    via(board, vx, vy, netname)
                    vias.append((vx, vy))
                vias.sort(key=lambda p: (p[1], p[0]))
                for a, b in zip(vias, vias[1:]):
                    add_seg(netname, a[0], a[1], b[0], b[1], pcbnew.B_Cu, 0.2)
                cathode_vias[netname] = vias

    def route_digit(d: int, fp) -> None:
        # Left segments escape into the left corridor, right segments into the right corridor.
        groups = {
            "left": ["F", "E"],
            "right": ["B", "C", "A", "G", "D"],
        }
        if d == 0:
            corridors = {"left": 24.0, "right": 86.4}
            approach_left = 38.5
            approach_right = 68.5
        else:
            corridors = {"left": 110.0, "right": 168.4}
            approach_left = 120.5
            approach_right = 150.5

        jobs = []
        for side, seg_names in groups.items():
            for seg in seg_names:
                for col in ("G", "R", "B"):
                    netname = f"D{d}{seg}{col}"
                    vias = cathode_vias[netname]
                    vertical = seg in ("B", "C", "E", "F")
                    if vertical:
                        # Tap a different LED per colour so entry rows stay unique.
                        order = {"G": 0, "R": 1, "B": 2}[col]
                        tap = vias[order]
                        entry_x, entry_y = tap
                        if side == "left" and col != "G":
                            # Jog below the sibling cathode vias before turning left.
                            entry_y = tap[1] - 1.35
                            add_seg(netname, tap[0], tap[1], tap[0], entry_y, pcbnew.In2_Cu, 0.2)
                        elif side == "right" and col != "B":
                            entry_y = tap[1] - 1.35
                            add_seg(netname, tap[0], tap[1], tap[0], entry_y, pcbnew.In2_Cu, 0.2)
                            entry_x = tap[0]
                    else:
                        tap = max(vias, key=lambda p: p[0]) if side == "right" else min(vias, key=lambda p: p[0])
                        entry_x, entry_y = tap
                        if seg == "D":
                            # Step right only as far as the C column, then drop under C.
                            step_x = tap[0] + 3.2 + {"G": 0.0, "R": 0.8, "B": 1.6}[col]
                            entry_y = {"B": 31.4, "R": 30.7, "G": 30.0}[col]
                            add_seg(netname, tap[0], tap[1], step_x, tap[1], pcbnew.In2_Cu, 0.2)
                            add_seg(netname, step_x, tap[1], step_x, entry_y, pcbnew.In2_Cu, 0.2)
                            entry_x = step_x
                    jobs.append(
                        {
                            "net": netname,
                            "side": side,
                            "seg": seg,
                            "col": col,
                            "entry_x": entry_x,
                            "entry_y": entry_y,
                            "pin": str(5 + segs.index(seg) * 3 + ("R", "G", "B").index(col)),
                        }
                    )

        # Assign every net a drop column and a bay row before drawing copper.
        bay_i = 0
        for side in ("left", "right"):
            side_jobs = [j for j in jobs if j["side"] == side]
            side_jobs.sort(key=lambda j: j["entry_y"])
            for i, job in enumerate(side_jobs):
                job["drop_x"] = corridors[side] - i * 0.8 if side == "left" else corridors[side] + i * 0.8
                job["bay_y"] = 32.2 - bay_i * 0.58
                bay_i += 1
                pin_xy = pad_xy(fp, job["pin"])
                job["pin_xy"] = pin_xy
                job["pin_side"] = "left" if pin_xy[0] < pcbnew.ToMM(fp.GetPosition().x) else "right"
        # Lower pins take the approach column nearest the driver so pin rows do not
        # cross a taller neighbour's drop.
        for pin_side, origin, step in (("left", approach_left, -0.8), ("right", approach_right, 0.8)):
            ordered = sorted((j for j in jobs if j["pin_side"] == pin_side), key=lambda j: j["pin_xy"][1])
            for slot, job in enumerate(ordered):
                job["approach_x"] = origin + slot * step
        for job in jobs:
            netname = job["net"]
            drop_x = job["drop_x"]
            bay_y = job["bay_y"]
            approach_x = job["approach_x"]
            pin_xy = job["pin_xy"]
            add_seg(netname, job["entry_x"], job["entry_y"], drop_x, job["entry_y"], pcbnew.In2_Cu, 0.2)
            add_seg(netname, drop_x, job["entry_y"], drop_x, bay_y, pcbnew.In2_Cu, 0.2)
            via(board, drop_x, bay_y, netname)
            add_seg(netname, drop_x, bay_y, approach_x, bay_y, pcbnew.B_Cu, 0.2)
            via(board, approach_x, bay_y, netname)
            add_seg(netname, approach_x, bay_y, approach_x, pin_xy[1], pcbnew.In2_Cu, 0.2)
            via(board, approach_x, pin_xy[1], netname)
            fx, fy = fanout_via(fp, job["pin"], netname)
            # Finish on B.Cu so the pin row does not cross neighbouring In2 drops.
            add_seg(netname, approach_x, pin_xy[1], fx, fy, pcbnew.B_Cu, 0.2)

    for d, fp in enumerate(drivers):
        route_digit(d, fp)
    print("cathode routes done")

    jpins = {n: pad_xy(j, n) for n in conn}
    u1, u2 = drivers

    header_escape_x = {
        "3": 6.4,
        "5": 7.2,
        "7": 8.0,
        "9": 8.8,
        "6": 16.6,
        "8": 17.4,
    }

    def header_escape(netname: str, pin: str, lane_y: float) -> float:
        px, py = jpins[pin]
        escape_x = header_escape_x[pin]
        add_seg(netname, px, py, escape_x, py, pcbnew.B_Cu, 0.25)
        via(board, escape_x, py, netname)
        add_seg(netname, escape_x, py, escape_x, lane_y, pcbnew.In2_Cu, 0.25)
        via(board, escape_x, lane_y, netname)
        return escape_x

    # Highways sit on F.Cu, below the LED field and above the driver pin rows.
    highway_y = {
        "TLC_SIN": 16.40,
        "TLC_SCLK": 16.98,
        "TLC_XLAT": 17.56,
        "TLC_BLANK": 18.14,
        "TLC_SOUT": 18.72,
        "TLC_MID": 19.30,
        "+3V3": 19.88,
    }
    drop_x = {
        ("U1", "2"): 47.2,
        ("U1", "3"): 46.4,
        ("U1", "4"): 45.6,
        ("U1", "29"): 64.4,
        ("U1", "30"): 65.2,
        ("U1", "32"): 66.8,
        ("U2", "2"): 129.2,
        ("U2", "3"): 128.4,
        ("U2", "4"): 127.6,
        ("U2", "29"): 146.4,
        ("U2", "30"): 147.2,
        ("U2", "32"): 148.8,
    }

    def land_pin(netname: str, fp, pin: str, lane_y: float, rise_x: float) -> None:
        px, py = pad_xy(fp, pin)
        vx = drop_x[(fp.GetReference(), pin)]
        hy = highway_y[netname]
        add_seg(netname, px, py, vx, py, pcbnew.B_Cu, 0.2)
        via(board, vx, py, netname)
        via(board, rise_x, lane_y, netname)
        add_seg(netname, rise_x, lane_y, rise_x, hy, pcbnew.In2_Cu, 0.25)
        via(board, rise_x, hy, netname)
        add_seg(netname, rise_x, hy, vx, hy, pcbnew.F_Cu, 0.2)
        via(board, vx, hy, netname)
        add_seg(netname, vx, hy, vx, py, pcbnew.In2_Cu, 0.2)

    def route_lane(netname: str, pin: str, lane_y: float, targets: list[tuple]) -> None:
        start_x = header_escape(netname, pin, lane_y)
        xs = [start_x]
        for fp, tpin, rise_x in targets:
            land_pin(netname, fp, tpin, lane_y, rise_x)
            xs.append(rise_x)
        add_seg(netname, min(xs), lane_y, max(xs), lane_y, pcbnew.B_Cu, 0.25)

    # Bottom lanes stay under the driver pin field. Rise columns sit outside the cathode fanout.
    route_lane("TLC_SIN", "5", 0.8, [(u1, "4", 27.2)])
    route_lane("TLC_SCLK", "6", 1.4, [(u1, "3", 26.4), (u2, "3", 108.4)])
    route_lane("TLC_XLAT", "7", 2.0, [(u1, "30", 78.6), (u2, "30", 160.6)])
    route_lane("TLC_BLANK", "8", 2.6, [(u1, "2", 25.6), (u2, "2", 107.6)])
    route_lane("TLC_SOUT", "9", 3.25, [(u2, "29", 161.4)])
    land_pin("TLC_MID", u1, "29", 3.9, 79.4)
    land_pin("TLC_MID", u2, "4", 3.9, 106.8)
    add_seg("TLC_MID", 79.4, 3.9, 106.8, 3.9, pcbnew.B_Cu, 0.25)

    # +3V3 feeds both drivers and their decoupling capacitors.
    v3x = header_escape("+3V3", "3", 4.6)
    add_seg("+3V3", v3x, 4.6, 162.2, 4.6, pcbnew.B_Cu, 0.3)
    for i, fp in enumerate(drivers):
        land_pin("+3V3", fp, "32", 4.6, 80.2 if i == 0 else 162.2)
        cfp = rfp = None
        for item in board.GetFootprints():
            if item.GetReference() == f"C{i+1}":
                cfp = item
            if item.GetReference() == f"R{i+1}":
                rfp = item
        cx, cy = pad_xy(cfp, "1")
        via(board, cx, 4.6, "+3V3")
        add_seg("+3V3", cx, cy, cx, 4.6, pcbnew.F_Cu, 0.25)
        gx, gy = pad_xy(cfp, "2")
        via(board, gx, 5.4, "GND")
        add_seg("GND", gx, gy, gx, 5.4, pcbnew.F_Cu, 0.25)
        rx, ry = pad_xy(rfp, "2")
        rgx, rgy = pad_xy(rfp, "1")
        ix, iy = pad_xy(fp, "31")
        iref_x = ix + 6.4
        via(board, iref_x, iy, f"IREF{i+1}")
        add_seg(f"IREF{i+1}", ix, iy, iref_x, iy, pcbnew.B_Cu, 0.2)
        add_seg(f"IREF{i+1}", rx, ry, rx + 1.6, ry, pcbnew.F_Cu, 0.2)
        add_seg(f"IREF{i+1}", rx + 1.6, ry, rx + 1.6, 15.25, pcbnew.F_Cu, 0.2)
        add_seg(f"IREF{i+1}", rx + 1.6, 15.25, iref_x, 15.25, pcbnew.F_Cu, 0.2)
        add_seg(f"IREF{i+1}", iref_x, 15.25, iref_x, iy, pcbnew.F_Cu, 0.2)
        via(board, rgx - 3.5, rgy + 1.45, "GND")
        add_seg("GND", rgx, rgy, rgx - 3.5, rgy, pcbnew.F_Cu, 0.25)
        add_seg("GND", rgx - 3.5, rgy, rgx - 3.5, rgy + 1.45, pcbnew.F_Cu, 0.25)
    print("control and power routes done")

    # Power planes. Fill happens after save/reload because in-process
    # ZONE_FILLER can segfault on a freshly constructed BOARD.
    def add_zone(netname, layer):
        z = pcbnew.ZONE(board)
        z.SetNet(net(board, netname))
        z.SetLayer(layer)
        z.SetLocalClearance(mm(0.4))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in ((2.0, 2.0), (BOARD_W - 2.0, 2.0), (BOARD_W - 2.0, BOARD_H - 2.0), (2.0, BOARD_H - 2.0)):
            outline.Append(mm(x), mm(y))
        board.Add(z)

    add_zone("+5V", pcbnew.F_Cu)
    add_zone("GND", pcbnew.In1_Cu)
    for hx, hy in ((16.0, 112.0), (BOARD_W - 16.0, 112.0), (12.4, 42.0), (BOARD_W - 6.0, 124.0)):
        keep = pcbnew.ZONE(board)
        keep.SetIsRuleArea(True)
        keep.SetDoNotAllowCopperPour(True)
        keep.SetDoNotAllowTracks(False)
        keep.SetDoNotAllowVias(False)
        keep.SetDoNotAllowPads(False)
        keep.SetLayerSet(pcbnew.LSET.AllCuMask(4))
        outline = keep.Outline()
        outline.NewOutline()
        for dx, dy in ((-2.4, -2.4), (2.4, -2.4), (2.4, 2.4), (-2.4, 2.4)):
            outline.Append(mm(hx + dx), mm(hy + dy))
        board.Add(keep)
    # +3V3 is routed, not poured: In2 carries the escape and highway channels.

    for hx, hy, href in (
        (16.0, 112.0, "H1"),
        (BOARD_W - 16.0, 112.0, "H2"),
        (12.4, 42.0, "H3"),
        (BOARD_W - 6.0, 124.0, "H4"),
    ):
        add_mounting_hole(board, href, hx, hy)

    # PTH header pads already meet the +5V pour and the GND plane.
    # Stitch each B.Cu ground pad to the In1 plane with a nearby via.
    for fp in drivers:
        # Via in the exposed pad ties the driver ground to the In1 plane.
        via(board, pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y), "GND")
        gx, gy = pad_xy(fp, "1")
        via(board, gx - 2.2, gy, "GND")
        add_seg("GND", gx, gy, gx - 2.2, gy, pcbnew.B_Cu, 0.25)

    pcb_path = OUT / "digit.kicad_pcb"
    board.Save(str(pcb_path))
    filled = pcbnew.LoadBoard(str(pcb_path))
    filler = pcbnew.ZONE_FILLER(filled)
    filler.Fill(filled.Zones())
    filled.Save(str(pcb_path))
    print("wrote", pcb_path)


def write_project() -> None:
    (OUT / "digit.kicad_pro").write_text(
        """{
  "meta": {"filename": "digit.kicad_pro", "version": 1},
  "sheets": [["digit.kicad_sch", "Root"]],
  "text_variables": {}
}
""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    build_schematic()
    build_pcb()
    write_project()
    print("digit board generated")
