#!/usr/bin/env python3
"""Generate the Night Clock controller schematic and routed PCB."""

from __future__ import annotations

import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_helpers import FP_DIR, Schematic
from clearance_router import ClearanceRouter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "controller"
W, H = 180.0, 110.0

# Pad-to-net maps. Pin numbers follow the KiCad symbols and the checked datasheets.
NETS: dict[str, dict[str, str | None]] = {
    "J1": {
        "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "GND",
        "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
        "A5": "CC1", "B5": "CC2",
        "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
        "A8": None, "B8": None,
    },
    "U2": {
        "1": "VBUS", "2": "USB_DP", "3": "USB_DN", "4": None,
        "5": "I2C_SCL", "6": "I2C_SDA", "7": None, "8": "GND",
        "9": "GND", "10": "ILIM", "11": "TS", "12": "QON",
        "13": "VBAT", "14": "VBAT", "15": "SYS", "16": "SYS",
        "17": "GND", "18": "GND", "19": "SW", "20": "SW",
        "21": "BTST", "22": "REGN", "23": "PMID", "24": "DSEL", "25": "GND",
    },
    "U3": {"1": "PROT_OD", "2": "GND", "3": "PROT_OC", "4": None, "5": "VBAT", "6": "CELL_N"},
    "Q1": {
        "1": "FET_D", "8": "FET_D",
        "2": "CELL_N", "3": "CELL_N",
        "4": "PROT_OD", "5": "PROT_OC",
        "6": "GND", "7": "GND",
    },
    "U4": {"1": "GND", "2": "VBAT", "3": "VBAT", "4": "GND", "5": None, "6": "GND", "7": "I2C_SCL", "8": "I2C_SDA", "9": "GND"},
    "U5": {"1": "SYS", "2": "GND", "3": "SYS", "4": None, "5": "+3V3"},
    "U6": {"1": "BOOST_SW", "2": "GND", "3": "BOOST_FB", "4": "BOOST_EN", "5": "SYS", "6": None},
    "U7": {
        "1": None, "2": "+3V3", "3": None, "4": None,
        "13": "GND", "14": "RTC_VBAT", "15": "I2C_SDA", "16": "I2C_SCL",
    },
    "U8": {"1": "I2C_SCL", "2": "+3V3", "3": "GND", "4": "I2C_SDA"},
    "U9": {
        "1": "GND", "2": "TLC_BLANK", "3": "TLC_SCLK", "4": "TLC_SIN",
        "29": "TLC_LEFT", "30": "TLC_XLAT", "31": "IREF_C", "32": "+3V3", "33": "GND",
        "5": "COL0R", "6": "COL0G", "7": "COL0B", "8": "COL1R", "9": "COL1G", "10": "COL1B",
    },
    "D1": {"1": "+5V", "2": "+5V", "3": "+5V", "4": "COL0B", "5": "COL0R", "6": "COL0G"},
    "D2": {"1": "+5V", "2": "+5V", "3": "+5V", "4": "COL1B", "5": "COL1R", "6": "COL1G"},
    "D3": {"1": "+5V", "2": "BOOST_SW"},
    "BT1": {"1": "RTC_VBAT", "2": "GND"},
    "J4": {"1": "VBAT", "2": "CELL_N"},
    "J5": {"1": "VBAT", "2": "CELL_N"},
}

MCU = {
    "1": "GND", "2": "+3V3", "3": "ESP_EN",
    "4": "BTN1", "5": "BTN2", "6": "BTN3", "7": "BTN4",
    "8": "USB_PRESENT", "9": "BOOST_EN",
    "12": "I2C_SDA", "17": "I2C_SCL",
    "13": "USB_DN", "14": "USB_DP",
    "19": "TLC_SIN", "20": "TLC_SCLK", "21": "TLC_XLAT", "22": "TLC_BLANK",
    "23": "STATUS_LED", "27": "ESP_BOOT",
    "40": "GND", "41": "GND",
}

J_LEFT = {
    "1": "+5V", "2": "GND", "3": "+3V3", "4": "GND",
    "5": "TLC_LEFT", "6": "TLC_SCLK", "7": "TLC_XLAT", "8": "TLC_BLANK",
    "9": "TLC_MID", "10": "GND", "11": "+5V", "12": "GND",
    "13": None, "14": None, "15": None, "16": None,
}
J_RIGHT = {
    "1": "+5V", "2": "GND", "3": "+3V3", "4": "GND",
    "5": "TLC_MID", "6": "TLC_SCLK", "7": "TLC_XLAT", "8": "TLC_BLANK",
    "9": None, "10": "GND", "11": "+5V", "12": "GND",
    "13": None, "14": None, "15": None, "16": None,
}


def build_schematic() -> None:
    sch = Schematic("Night Clock controller", "A1")
    libs = [
        ("power", "GND"), ("power", "+3V3"), ("power", "+5V"), ("power", "PWR_FLAG"),
        ("RF_Module", "ESP32-S3-WROOM-1"),
        ("Battery_Management", "BQ25895RTW"),
        ("Regulator_Linear", "AP2112K-3.3"),
        ("Regulator_Switching", "MT3608"),
        ("Driver_LED", "TLC5947DAP"),
        ("Connector", "USB_C_Receptacle_USB2.0_16P"),
        ("Device", "R"), ("Device", "C"), ("Device", "L"), ("Device", "D_Schottky"),
        ("Device", "Battery_Cell"),
        ("Switch", "SW_Push"),
        ("Connector_Generic", "Conn_01x02"),
        ("Connector_Generic", "Conn_02x08_Odd_Even"),
        ("nightclock", "VEML7700"),
        ("nightclock", "MAX17048"),
        ("nightclock", "DW01A"),
        ("nightclock", "FS8205A"),
        ("nightclock", "DS3231SN"),
        ("nightclock", "LED_RGB_6"),
        ("Device", "LED"),
    ]
    for lib, name in libs:
        sch.add_lib(lib, name)

    def label_map(pins, mapping, dx=5.08):
        for pin, net in mapping.items():
            if pin not in pins:
                raise RuntimeError(f"missing pin {pin}")
            if net is None:
                sch.no_connect(*pins[pin])
            else:
                sch.stub_label(pins[pin], net, dx)

    usb = sch.place(
        "Connector", "USB_C_Receptacle_USB2.0_16P", "J1", "USB_C", 50, 60,
        footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    )
    label_map(usb, NETS["J1"], 7.62)
    for ref, net, x in (("R1", "CC1", 90), ("R2", "CC2", 120)):
        r = sch.place("Device", "R", ref, "5.1k", x, 40, footprint="Resistor_SMD:R_0603_1608Metric")
        sch.stub_label(r["1"], net, -5.08)
        sch.stub_label(r["2"], "GND", 5.08)

    chg = sch.place(
        "Battery_Management", "BQ25895RTW", "U2", "BQ25895RTWR", 180, 70,
        footprint="Package_DFN_QFN:Texas_RTW_WQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",
    )
    label_map(chg, NETS["U2"], 7.62)

    prot = sch.place("nightclock", "DW01A", "U3", "DW01A", 280, 40, footprint="Package_TO_SOT_SMD:SOT-23-6")
    label_map(prot, NETS["U3"])
    fet = sch.place("nightclock", "FS8205A", "Q1", "8205A", 280, 80, footprint="Package_SO:TSSOP-8_4.4x3mm_P0.65mm")
    label_map(fet, NETS["Q1"])
    gauge = sch.place(
        "nightclock", "MAX17048", "U4", "MAX17048", 340, 60,
        footprint="Package_DFN_QFN:DFN-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm",
    )
    label_map(gauge, NETS["U4"])

    ldo = sch.place("Regulator_Linear", "AP2112K-3.3", "U5", "AP2112K-3.3", 180, 140, footprint="Package_TO_SOT_SMD:SOT-23-5")
    label_map(ldo, NETS["U5"])
    boost = sch.place("Regulator_Switching", "MT3608", "U6", "MT3608", 240, 140, footprint="Package_TO_SOT_SMD:SOT-23-6")
    label_map(boost, NETS["U6"])
    diode = sch.place("Device", "D_Schottky", "D3", "B5819W", 300, 140, footprint="Diode_SMD:D_SOD-123")
    sch.stub_label(diode["1"], "+5V", -5.08)  # cathode
    sch.stub_label(diode["2"], "BOOST_SW", 5.08)

    mcu = sch.place(
        "RF_Module", "ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1-N16R2", 90, 200,
        footprint="RF_Module:ESP32-S3-WROOM-1",
    )
    for pin, xy in mcu.items():
        net = MCU.get(pin)
        if net is None:
            sch.no_connect(*xy)
        else:
            sch.stub_label(xy, net, 5.08)

    rtc = sch.place("nightclock", "DS3231SN", "U7", "DS3231SN", 220, 210, footprint="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm")
    label_map(rtc, NETS["U7"], 7.62)
    als = sch.place("nightclock", "VEML7700", "U8", "VEML7700", 320, 200, footprint="nightclock:VEML7700")
    label_map(als, NETS["U8"])
    cell = sch.place("Device", "Battery_Cell", "BT1", "CR2032", 380, 200, footprint="Battery:BatteryHolder_Keystone_3034_1x20mm")
    sch.stub_label(cell["1"], "RTC_VBAT", -5.08)
    sch.stub_label(cell["2"], "GND", 5.08)

    tlc = sch.place(
        "Driver_LED", "TLC5947DAP", "U9", "TLC5947DAP", 90, 300,
        footprint="Package_SO:HTSSOP-32-1EP_6.1x11mm_P0.65mm_EP5.2x11mm_Mask4.11x4.36mm",
    )
    tlc_map = dict(NETS["U9"])
    for ch in range(6, 24):
        tlc_map[str(5 + ch)] = None
    label_map(tlc, tlc_map, 7.62)
    for i, nets in enumerate((("COL0R", "COL0G", "COL0B"), ("COL1R", "COL1G", "COL1B"))):
        led = sch.place("nightclock", "LED_RGB_6", f"D{i+1}", "TC5050RGB", 200 + i * 40, 300, footprint="LED_SMD:LED_RGB_5050-6")
        sch.stub_label(led["1"], "+5V", -7.62)
        sch.stub_label(led["2"], "+5V", -7.62)
        sch.stub_label(led["3"], "+5V", -7.62)
        sch.stub_label(led["5"], nets[0], 7.62)
        sch.stub_label(led["6"], nets[1], 7.62)
        sch.stub_label(led["4"], nets[2], 7.62)

    status = sch.place("Device", "LED", "D4", "STATUS", 280, 300, footprint="LED_SMD:LED_0603_1608Metric")
    sch.stub_label(status["1"], "GND", -5.08)
    sch.stub_label(status["2"], "STATUS_A", 5.08)

    for i, net in enumerate(("BTN1", "BTN2", "BTN3", "BTN4")):
        sw = sch.place("Switch", "SW_Push", f"SW{i+1}", "BUTTON", 50 + i * 40, 360, footprint="Button_Switch_SMD:SW_SPST_PTS647_Sx50")
        sch.stub_label(sw["1"], net, -5.08)
        sch.stub_label(sw["2"], "GND", 5.08)
        r = sch.place("Device", "R", f"R{10+i}", "10k", 50 + i * 40, 385, footprint="Resistor_SMD:R_0603_1608Metric")
        sch.stub_label(r["1"], "+3V3", -5.08)
        sch.stub_label(r["2"], net, 5.08)

    for i, (name, mapping) in enumerate((("J2", J_LEFT), ("J3", J_RIGHT))):
        j = sch.place(
            "Connector_Generic", "Conn_02x08_Odd_Even", name, "DIGIT_LINK", 220 + i * 60, 360,
            footprint="Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical",
        )
        label_map(j, mapping, 7.62)

    for ref, net in (("J4", "CELL1"), ("J5", "CELL2")):
        j = sch.place("Connector_Generic", "Conn_01x02", ref, net, 340 + (0 if ref == "J4" else 30), 360, footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical")
        sch.stub_label(j["1"], "VBAT", -5.08)
        sch.stub_label(j["2"], "CELL_N", 5.08)

    resistors = [
        ("R3", "200R", "ILIM", "GND"),
        ("R4", "10k", "TS", "REGN"),
        ("R5", "10k", "TS", "GND"),
        ("R6", "10k", "QON", "VBAT"),
        ("R7", "2.2k", "IREF_C", "GND"),
        ("R8", "75k", "+5V", "BOOST_FB"),
        ("R9", "10k", "BOOST_FB", "GND"),
        ("R14", "10k", "I2C_SDA", "+3V3"),
        ("R15", "10k", "I2C_SCL", "+3V3"),
        ("R16", "10k", "ESP_EN", "+3V3"),
        ("R17", "10k", "ESP_BOOT", "+3V3"),
        ("R18", "100k", "VBUS", "USB_PRESENT"),
        ("R19", "100k", "USB_PRESENT", "GND"),
        ("R20", "1k", "STATUS_A", "STATUS_LED"),
        ("R23", "10k", "DSEL", "GND"),
        ("R21", "100R", "VBAT", "DW_VCC"),
        ("R22", "1k", "CELL_N", "PROT_CS"),
    ]
    # DW01 VCC is VBAT through 100 ohm, already mapped pin 5 to VBAT. Drop R21/R22 extras
    # that would fight the direct connection; keep the direct datasheet connection.
    resistors = [r for r in resistors if r[0] not in ("R21", "R22")]
    for i, (ref, val, a, b) in enumerate(resistors):
        r = sch.place("Device", "R", ref, val, 40 + (i % 8) * 45, 430 + (i // 8) * 25, footprint="Resistor_SMD:R_0603_1608Metric")
        sch.stub_label(r["1"], a, -5.08)
        sch.stub_label(r["2"], b, 5.08)

    caps = [
        ("C1", "10u", "VBUS", "GND"),
        ("C2", "10u", "PMID", "GND"),
        ("C3", "4.7u", "REGN", "GND"),
        ("C4", "47n", "BTST", "SW"),
        ("C5", "10u", "SYS", "GND"),
        ("C6", "10u", "VBAT", "GND"),
        ("C7", "10u", "SYS", "GND"),
        ("C8", "22u", "+5V", "GND"),
        ("C9", "1u", "+3V3", "GND"),
        ("C10", "100n", "+3V3", "GND"),
        ("C11", "100n", "+3V3", "GND"),
        ("C12", "100n", "+3V3", "GND"),
        ("C13", "100n", "SYS", "GND"),
        ("C14", "100n", "VBAT", "GND"),
        ("C15", "1u", "ESP_EN", "GND"),
        ("L1", "1uH", "SW", "SYS"),
        ("L2", "10uH", "SYS", "BOOST_SW"),
    ]
    for i, (ref, val, a, b) in enumerate(caps):
        lib, name, fp = ("Device", "C", "Capacitor_SMD:C_0603_1608Metric")
        if ref.startswith("L"):
            lib, name, fp = ("Device", "L", "Inductor_SMD:L_Bourns-SRN4018")
        elif val in ("10u", "22u", "4.7u"):
            fp = "Capacitor_SMD:C_0805_2012Metric"
        part = sch.place(lib, name, ref, val, 40 + (i % 8) * 45, 490 + (i // 8) * 25, footprint=fp)
        sch.stub_label(part["1"], a, -5.08)
        sch.stub_label(part["2"], b, 5.08)

    for i, (net, x) in enumerate((
        ("VBUS", 40), ("SYS", 70), ("VBAT", 100), ("+5V", 130),
        ("GND", 160), ("CELL_N", 190), ("RTC_VBAT", 220), ("FET_D", 250),
    )):
        fl = sch.place("power", "PWR_FLAG", f"#FLG{i+1}", "PWR_FLAG", x, 25)
        sch.stub_label(fl["1"], net, 5.08)
    for name, net, x in (("GND", "GND", 40), ("+3V3", "+3V3", 80), ("+5V", "+5V", 120)):
        p = sch.place("power", net, f"#PWR_{name}", net, x, 40)
        sch.stub_label(p["1"], net, 5.08)

    OUT.mkdir(parents=True, exist_ok=True)
    sch.write(OUT / "controller.kicad_sch")
    (OUT / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "nightclock")(type "KiCad")(uri "${KIPRJMOD}/../symbols/nightclock.kicad_sym")(options "")(descr ""))\n)\n',
        encoding="utf-8",
    )
    (OUT / "fp-lib-table").write_text(
        '(fp_lib_table\n  (version 7)\n  (lib (name "nightclock")(type "KiCad")(uri "${KIPRJMOD}/../footprints/nightclock.pretty")(options "")(descr ""))\n)\n',
        encoding="utf-8",
    )
    (OUT / "controller.kicad_pro").write_text(
        '{\n  "meta": {"filename": "controller.kicad_pro", "version": 1},\n  "sheets": [["controller.kicad_sch", "Root"]]\n}\n',
        encoding="utf-8",
    )


def mm(x: float) -> int:
    return pcbnew.FromMM(x)


def net_of(board, name: str):
    n = board.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
    return n


def add_fp(board, lib: str, name: str, ref: str, value: str, x: float, y: float, rot=0, back=False):
    pretty = FP_DIR / f"{lib}.pretty" if lib != "nightclock" else ROOT / "footprints" / "nightclock.pretty"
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


def pad_xy(fp, num: str) -> tuple[float, float]:
    p = fp.FindPadByNumber(num).GetPosition()
    return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)


def build_pcb() -> None:
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.2)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_ViasMinSize = mm(0.5)
    ds.m_MinThroughDrill = mm(0.2)
    ds.m_HoleClearance = mm(0.25)
    ds.m_CopperEdgeClearance = mm(0.3)
    nc = ds.m_NetSettings.m_DefaultNetClass
    nc.SetClearance(mm(0.2))
    nc.SetTrackWidth(mm(0.2))
    nc.SetViaDiameter(mm(0.6))
    nc.SetViaDrill(mm(0.3))

    for (x1, y1, x2, y2) in ((0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)

    fps = {}
    placements = [
        ("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "J1", "USB_C", 8.5, 28, 90),
        ("Package_DFN_QFN", "Texas_RTW_WQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm", "U2", "BQ25895", 28, 28, 0),
        ("Inductor_SMD", "L_Bourns-SRN4018", "L1", "1uH", 28, 16, 0),
        ("Package_TO_SOT_SMD", "SOT-23-6", "U3", "DW01A", 48, 16, 0),
        ("Package_SO", "TSSOP-8_4.4x3mm_P0.65mm", "Q1", "8205A", 60, 16, 0),
        ("Package_DFN_QFN", "DFN-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm", "U4", "MAX17048", 48, 30, 0),
        ("Package_TO_SOT_SMD", "SOT-23-5", "U5", "AP2112K", 64, 30, 0),
        ("Package_TO_SOT_SMD", "SOT-23-6", "U6", "MT3608", 78, 30, 0),
        ("Inductor_SMD", "L_Bourns-SRN4018", "L2", "10uH", 78, 16, 0),
        ("Diode_SMD", "D_SOD-123", "D3", "B5819W", 92, 16, 0),
        ("RF_Module", "ESP32-S3-WROOM-1", "U1", "ESP32-S3-N16R2", 36, 78, 0),
        ("Package_SO", "SOIC-16W_7.5x10.3mm_P1.27mm", "U7", "DS3231", 78, 62, 0),
        ("Battery", "BatteryHolder_Keystone_3034_1x20mm", "BT1", "CR2032", 108, 62, 0),
        ("Package_SO", "HTSSOP-32-1EP_6.1x11mm_P0.65mm_EP5.2x11mm_Mask4.11x4.36mm", "U9", "TLC5947", 108, 86, 0),
        ("LED_SMD", "LED_RGB_5050-6", "D1", "COLON0", 132, 78, 0),
        ("LED_SMD", "LED_RGB_5050-6", "D2", "COLON1", 132, 90, 0),
        ("LED_SMD", "LED_0603_1608Metric", "D4", "STATUS", 92, 48, 0),
        ("Connector_PinHeader_2.54mm", "PinHeader_2x08_P2.54mm_Vertical", "J2", "LEFT", 168, 36, 0),
        ("Connector_PinHeader_2.54mm", "PinHeader_2x08_P2.54mm_Vertical", "J3", "RIGHT", 168, 72, 0),
        ("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "J4", "CELL1", 150, 16, 0),
        ("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "J5", "CELL2", 160, 16, 0),
        ("Button_Switch_SMD", "SW_SPST_PTS647_Sx50", "SW1", "BTN1", 78, 100, 0),
        ("Button_Switch_SMD", "SW_SPST_PTS647_Sx50", "SW2", "BTN2", 98, 100, 0),
        ("Button_Switch_SMD", "SW_SPST_PTS647_Sx50", "SW3", "BTN3", 118, 100, 0),
        ("Button_Switch_SMD", "SW_SPST_PTS647_Sx50", "SW4", "BTN4", 138, 100, 0),
    ]
    for lib, name, ref, val, x, y, rot in placements:
        fps[ref] = add_fp(board, lib, name, ref, val, x, y, rot)
    veml = add_fp(board, "nightclock", "VEML7700", "U8", "VEML7700", 160, 100, 0)
    fps["U8"] = veml

    # Passives, placed in open channels.
    passives = [
        ("R", "R_0603_1608Metric", "R1", "5.1k", 18, 42),
        ("R", "R_0603_1608Metric", "R2", "5.1k", 18, 46),
        ("R", "R_0603_1608Metric", "R3", "200R", 38, 40),
        ("R", "R_0603_1608Metric", "R4", "10k", 38, 44),
        ("R", "R_0603_1608Metric", "R5", "10k", 44, 44),
        ("R", "R_0603_1608Metric", "R6", "10k", 38, 22),
        ("R", "R_0603_1608Metric", "R7", "2.2k", 120, 86),
        ("R", "R_0603_1608Metric", "R8", "75k", 92, 30),
        ("R", "R_0603_1608Metric", "R9", "10k", 98, 30),
        ("R", "R_0603_1608Metric", "R10", "10k", 78, 94),
        ("R", "R_0603_1608Metric", "R11", "10k", 98, 94),
        ("R", "R_0603_1608Metric", "R12", "10k", 118, 94),
        ("R", "R_0603_1608Metric", "R13", "10k", 138, 94),
        ("R", "R_0603_1608Metric", "R14", "10k", 64, 48),
        ("R", "R_0603_1608Metric", "R15", "10k", 70, 44),
        ("R", "R_0603_1608Metric", "R16", "10k", 88, 52),
        ("R", "R_0603_1608Metric", "R17", "10k", 88, 56),
        ("R", "R_0603_1608Metric", "R18", "100k", 8, 40),
        ("R", "R_0603_1608Metric", "R19", "100k", 8, 44),
        ("R", "R_0603_1608Metric", "R20", "1k", 98, 48),
        ("R", "R_0603_1608Metric", "R23", "10k", 44, 28),
        ("C", "C_0805_2012Metric", "C1", "10u", 18, 22),
        ("C", "C_0805_2012Metric", "C2", "10u", 18, 34),
        ("C", "C_0805_2012Metric", "C3", "4.7u", 38, 34),
        ("C", "C_0603_1608Metric", "C4", "47n", 38, 28),
        ("C", "C_0805_2012Metric", "C5", "10u", 38, 16),
        ("C", "C_0805_2012Metric", "C6", "10u", 70, 16),
        ("C", "C_0805_2012Metric", "C7", "10u", 64, 40),
        ("C", "C_0805_2012Metric", "C8", "22u", 100, 16),
        ("C", "C_0603_1608Metric", "C9", "1u", 64, 36),
        ("C", "C_0603_1608Metric", "C10", "100n", 76, 44),
        ("C", "C_0603_1608Metric", "C11", "100n", 90, 62),
        ("C", "C_0603_1608Metric", "C12", "100n", 120, 78),
        ("C", "C_0603_1608Metric", "C13", "100n", 70, 36),
        ("C", "C_0603_1608Metric", "C14", "100n", 54, 36),
        ("C", "C_0603_1608Metric", "C15", "1u", 64, 62),
    ]
    for kind, fpname, ref, val, x, y in passives:
        lib = "Resistor_SMD" if kind == "R" else "Capacitor_SMD"
        fps[ref] = add_fp(board, lib, fpname, ref, val, x, y)

    def assign(ref, mapping):
        fp = fps[ref]
        for pad, netname in mapping.items():
            p = fp.FindPadByNumber(str(pad))
            if p is None:
                raise RuntimeError(f"{ref} missing pad {pad}")
            if netname:
                p.SetNet(net_of(board, netname))

    for ref, mapping in NETS.items():
        assign(ref, mapping)
    assign("U1", MCU)
    assign("J2", J_LEFT)
    assign("J3", J_RIGHT)
    assign("SW1", {"1": "BTN1", "2": "GND"})
    assign("SW2", {"1": "BTN2", "2": "GND"})
    assign("SW3", {"1": "BTN3", "2": "GND"})
    assign("SW4", {"1": "BTN4", "2": "GND"})
    assign("D4", {"1": "GND", "2": "STATUS_A"})
    passive_nets = {
        "R1": ("CC1", "GND"), "R2": ("CC2", "GND"), "R3": ("ILIM", "GND"),
        "R4": ("TS", "REGN"), "R5": ("TS", "GND"), "R6": ("QON", "VBAT"),
        "R7": ("IREF_C", "GND"), "R8": ("+5V", "BOOST_FB"), "R9": ("BOOST_FB", "GND"),
        "R10": ("+3V3", "BTN1"), "R11": ("+3V3", "BTN2"), "R12": ("+3V3", "BTN3"), "R13": ("+3V3", "BTN4"),
        "R14": ("I2C_SDA", "+3V3"), "R15": ("I2C_SCL", "+3V3"),
        "R16": ("ESP_EN", "+3V3"), "R17": ("ESP_BOOT", "+3V3"),
        "R18": ("VBUS", "USB_PRESENT"), "R19": ("USB_PRESENT", "GND"),
        "R20": ("STATUS_A", "STATUS_LED"), "R23": ("DSEL", "GND"),
        "C1": ("VBUS", "GND"), "C2": ("PMID", "GND"), "C3": ("REGN", "GND"),
        "C4": ("BTST", "SW"), "C5": ("SYS", "GND"), "C6": ("VBAT", "GND"),
        "C7": ("SYS", "GND"), "C8": ("+5V", "GND"), "C9": ("+3V3", "GND"),
        "C10": ("+3V3", "GND"), "C11": ("+3V3", "GND"), "C12": ("+3V3", "GND"),
        "C13": ("SYS", "GND"), "C14": ("VBAT", "GND"), "C15": ("ESP_EN", "GND"),
        "L1": ("SW", "SYS"), "L2": ("SYS", "BOOST_SW"),
    }
    for ref, (a, b) in passive_nets.items():
        assign(ref, {"1": a, "2": b})

    for hx, hy, ref in ((6, 6, "H1"), (W - 6, 6, "H2"), (6, H - 6, "H3"), (W - 6, H - 6, "H4")):
        hole = pcbnew.FootprintLoad(str(FP_DIR / "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        hole.SetReference(ref)
        hole.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy)))
        board.Add(hole)

    # Collect pads by net.
    pads_by_net: dict[str, list[tuple[float, float, str]]] = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            name = pad.GetNetname()
            if not name:
                continue
            x, y = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
            pads_by_net.setdefault(name, []).append((x, y, fp.GetReference()))

    def add_track(x1, y1, x2, y2, netname, layer, width=0.2):
        if abs(x1 - x2) < 0.01 and abs(y1 - y2) < 0.01:
            return
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        t.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        t.SetWidth(mm(width))
        t.SetLayer(layer)
        t.SetNet(net_of(board, netname))
        board.Add(t)

    def add_via(x, y, netname):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(net_of(board, netname))
        board.Add(v)

    # Plane nets are poured. SMD pads get a short stub to a via outside the pad.
    plane_nets = {"GND", "+3V3"}
    router = ClearanceRouter(W, H, pitch=0.25, margin=1.2)
    # Antenna keepout only: module origin (36, 78), local y -27.75..-6.75.
    keepout = (12.0, 50.25, 60.0, 71.25)
    router.block_rect(*keepout, 0.3)
    pad_boxes = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            box = pad.GetBoundingBox()
            x1, y1 = pcbnew.ToMM(box.GetLeft()), pcbnew.ToMM(box.GetTop())
            x2, y2 = pcbnew.ToMM(box.GetRight()), pcbnew.ToMM(box.GetBottom())
            pad_boxes.append((x1, y1, x2, y2, pad.GetNetname(), pad.GetAttribute(), pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)))
            router.block_rect(x1, y1, x2, y2, 0.22)

    def in_keepout(x: float, y: float) -> bool:
        return keepout[0] <= x <= keepout[2] and keepout[1] <= y <= keepout[3]

    def via_clear(x: float, y: float, netname: str) -> bool:
        if in_keepout(x, y) or x < 2 or y < 2 or x > W - 2 or y > H - 2:
            return False
        for x1, y1, x2, y2, other, _attr, px, py in pad_boxes:
            if other == netname:
                continue
            if not other and abs(px - x) < 0.35 and abs(py - y) < 0.35:
                continue
            if x1 - 0.7 <= x <= x2 + 0.7 and y1 - 0.7 <= y <= y2 + 0.7:
                return False
        return True

    placed_vias: list[tuple[float, float]] = []
    for netname, pads in pads_by_net.items():
        if netname not in plane_nets:
            continue
        for x, y, ref in pads:
            fp = fps.get(ref)
            pad = None
            if fp:
                for candidate in fp.Pads():
                    if abs(pcbnew.ToMM(candidate.GetPosition().x) - x) < 0.05 and abs(pcbnew.ToMM(candidate.GetPosition().y) - y) < 0.05:
                        pad = candidate
                        break
            if pad is not None and pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                continue
            if pad is not None:
                size = pad.GetSize()
                if min(pcbnew.ToMM(size.x), pcbnew.ToMM(size.y)) >= 1.0 and via_clear(x, y, netname):
                    add_via(x, y, netname)
                    router.block_circle(x, y, 0.6)
                    placed_vias.append((x, y))
                    continue
            placed = False
            for dx, dy in ((1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4), (1.4, 1.4), (-1.4, 1.4), (1.4, -1.4), (-1.4, -1.4)):
                vx, vy = x + dx, y + dy
                if not via_clear(vx, vy, netname):
                    continue
                stub_hit = False
                for x1, y1, x2, y2, other, _attr, px, py in pad_boxes:
                    if other == netname:
                        continue
                    if not other and abs(px - x) < 0.35 and abs(py - y) < 0.35:
                        continue
                    for t in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9):
                        sx, sy = x + (vx - x) * t, y + (vy - y) * t
                        if x1 - 0.3 <= sx <= x2 + 0.3 and y1 - 0.3 <= sy <= y2 + 0.3:
                            stub_hit = True
                if stub_hit:
                    continue
                if any((vx - px) ** 2 + (vy - py) ** 2 < 0.85 ** 2 for px, py in placed_vias):
                    continue
                add_track(x, y, vx, vy, netname, pcbnew.F_Cu, 0.25)
                add_via(vx, vy, netname)
                router.block_circle(vx, vy, 0.6)
                router.block_rect(x, y, vx, vy, 0.4)
                placed_vias.append((vx, vy))
                placed = True
                break
            if not placed:
                print("plane via miss", netname, ref, round(x, 2), round(y, 2))

    print("blocked", sum(len(s) for s in router.blocked), "of", router.nx * router.ny)
    try:
        print("probe", router.route((97.25, 48.0), (92.75, 48.0))[:2])
    except RuntimeError as exc:
        print("probe fail", exc)
    try:
        print("usb probe", len(router.route((27.25, 89.25), (4.5, 27.25))))
    except RuntimeError as exc:
        print("usb probe fail", exc)
    signal_nets = [n for n in pads_by_net if n not in plane_nets and len(pads_by_net[n]) >= 2]
    def span(name: str) -> float:
        pts = pads_by_net[name]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))

    signal_nets.sort(key=lambda n: (0 if n in ("USB_DP", "USB_DM") else 1, span(n)))
    failed = []
    for netname in signal_nets:
        pads = pads_by_net[netname]
        escapes = []
        for x, y, ref in pads:
            spot = None
            fp = fps.get(ref)
            if fp is not None:
                cx = pcbnew.ToMM(fp.GetPosition().x)
                cy = pcbnew.ToMM(fp.GetPosition().y)
                dx, dy = x - cx, y - cy
                if abs(dx) < 0.2 and abs(dy) < 0.2:
                    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
                elif abs(dx) >= abs(dy):
                    dirs = [(1 if dx >= 0 else -1, 0), (0, 1), (0, -1), (-1 if dx >= 0 else 1, 0)]
                else:
                    dirs = [(0, 1 if dy >= 0 else -1), (1, 0), (-1, 0), (0, -1 if dy >= 0 else 1)]
                for sx, sy in dirs:
                    for step in range(3, 9):
                        clear = True
                        for mid in range(1, step + 1):
                            cell = router._cell(x + sx * mid * 0.25, y + sy * mid * 0.25)
                            if not router._in_bounds(*cell) or cell in router.blocked[0]:
                                clear = False
                                break
                        if clear:
                            spot = router._xy(*router._cell(x + sx * step * 0.25, y + sy * step * 0.25))
                            break
                    if spot:
                        break
            if spot is None:
                spot = router.nearest_free(x, y, 0, limit=16) or router.nearest_free(x, y, 1, limit=16)
            if spot is None:
                failed.append(f"{netname}: no escape at {x:.2f},{y:.2f}")
                continue
            add_track(x, y, spot[0], spot[1], netname, pcbnew.F_Cu, 0.2)
            router.block_rect(x, y, spot[0], spot[1], 0.42, layer=0)
            router.block_circle(spot[0], spot[1], 0.45)
            escapes.append(spot)
        if len(escapes) < 2:
            continue
        remaining = escapes[1:]
        chain = [escapes[0]]
        while remaining:
            lx, ly = chain[-1]
            remaining.sort(key=lambda p: (p[0] - lx) ** 2 + (p[1] - ly) ** 2)
            chain.append(remaining.pop(0))
        width = 0.4 if netname in ("VBUS", "SYS", "VBAT", "+5V", "SW", "BOOST_SW", "CELL_N", "PMID") else 0.2
        for a, b in zip(chain, chain[1:]):
            try:
                pts = router.route(a, b)
            except RuntimeError as exc:
                failed.append(f"{netname}: {exc}")
                continue
            if pts[0][2] == 1:
                add_via(a[0], a[1], netname)
                add_track(a[0], a[1], pts[0][0], pts[0][1], netname, pcbnew.B_Cu, width)
            else:
                add_track(a[0], a[1], pts[0][0], pts[0][1], netname, pcbnew.F_Cu, width)
            for p, q in zip(pts, pts[1:]):
                if p[2] != q[2]:
                    add_via(p[0], p[1], netname)
                else:
                    layer = pcbnew.F_Cu if p[2] == 0 else pcbnew.B_Cu
                    add_track(p[0], p[1], q[0], q[1], netname, layer, width)
            if pts[-1][2] == 1:
                add_track(pts[-1][0], pts[-1][1], b[0], b[1], netname, pcbnew.B_Cu, width)
                add_via(b[0], b[1], netname)
            else:
                add_track(pts[-1][0], pts[-1][1], b[0], b[1], netname, pcbnew.F_Cu, width)
            router.mark_route(pts, inflate=0.45)
            router.block_circle(a[0], a[1], 0.4)
            router.block_circle(b[0], b[1], 0.4)
        for x, y, ref in pads:
            router.block_circle(x, y, 0.28)
    if failed:
        print("ROUTE FAILURES", len(failed))
        for line in failed[:30]:
            print(" ", line)
    else:
        print("all signal nets routed")

    def add_zone(netname, layer):
        z = pcbnew.ZONE(board)
        z.SetNet(net_of(board, netname))
        z.SetLayer(layer)
        z.SetLocalClearance(mm(0.25))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.Outline().NewOutline()
        for x, y in ((1.5, 1.5), (W - 1.5, 1.5), (W - 1.5, H - 1.5), (1.5, H - 1.5)):
            z.Outline().Append(mm(x), mm(y))
        board.Add(z)

    add_zone("GND", pcbnew.In1_Cu)
    add_zone("+3V3", pcbnew.In2_Cu)

    path = OUT / "controller.kicad_pcb"
    board.Save(str(path))
    filled = pcbnew.LoadBoard(str(path))
    pcbnew.ZONE_FILLER(filled).Fill(filled.Zones())
    filled.Save(str(path))
    print("wrote", path)


if __name__ == "__main__":
    build_schematic()
    pcb_path = OUT / "controller.kicad_pcb"
    # The manufacturing board is finished by Freerouting. Do not replace it
    # with the placement-only generator unless explicitly requested.
    if pcb_path.exists() and not __import__("os").environ.get("NIGHTCLOCK_FORCE_PCB"):
        print("kept existing routed", pcb_path)
    else:
        build_pcb()
    print("controller generated")
