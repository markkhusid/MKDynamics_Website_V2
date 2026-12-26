"""Write the LTC4364-2 schematic as a KiCad 10 sheet.

Nets match LTSpice/LTC4364-2_nominal.asc:
VIN — Q1 drain; Q1 source tied to Q2 source; Q2 drain — R3 — OUT.
R4 is in series with HGATE. DGATE ties to the Q2 gate. SHDN ties to VCC.
Rload is the external test load (DNP, not on the board). C4 is the LTspice Cload.
"""

from __future__ import annotations

import math
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
KICAD = Path("/tmp")
MOUNT = next(KICAD.glob(".mount_kicad*/share/kicad/symbols"))
SHEET = uuid.uuid4()
PROJECT = "surge_stopper"


def uid() -> str:
    return str(uuid.uuid4())


def extract(path: Path, lib_id: str) -> tuple[str, dict[str, tuple[float, float, float]]]:
    text = path.read_text(encoding="utf-8")
    start = text.find("(symbol ")
    depth = 0
    end = start
    for i, ch in enumerate(text[start:], start):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    body = text[start:end]
    body = body.replace('(symbol "', f'(symbol "{lib_id}"\n\t\t(pin_numbers hide\n\t\tX"', 1)
    # The replace above is wrong if I inject text. Do a single token rename instead.
    body = text[start:end]
    quote = body.find('"')
    quote2 = body.find('"', quote + 1)
    body = body[:quote] + f'"{lib_id}"' + body[quote2 + 1:]
    if "Q_NMOS_GDS" in lib_id:
        body = body.replace("(pin input line", "(pin passive line", 1)
    pins = {}
    # Pins live in the unit symbol. Take (pin ...) blocks and the following number.
    cursor = 0
    while True:
        at = body.find("(pin ", cursor)
        if at < 0:
            break
        window = body[at:at + 500]
        loc = window.find("(at ")
        num = window.find('(number "')
        if loc < 0 or num < 0:
            cursor = at + 4
            continue
        coords = window[loc + 4:].split(")")[0].split()
        number = window[num + 9:].split('"')[0]
        pins[number] = (float(coords[0]), float(coords[1]), float(coords[2]))
        cursor = at + 4
    return "\t\t" + body.replace("\n", "\n\t\t"), pins


def ltc_symbol() -> tuple[str, dict[str, tuple[float, float, float]]]:
    """16-pin MSOP pinout. Library Y is up. Pin angle points into the body."""
    left = {
        "1": ("OUT", 8.89),
        "2": ("SENSE", 6.35),
        "3": ("NC", 3.81),
        "4": ("DGATE", 1.27),
        "5": ("SOURCE", -1.27),
        "6": ("HGATE", -3.81),
        "7": ("NC", -6.35),
        "8": ("VCC", -8.89),
    }
    right = {
        "16": ("FB", 8.89),
        "15": ("TMR", 6.35),
        "14": ("ENOUT", 3.81),
        "13": ("FLT", 1.27),
        "12": ("GND", -1.27),
        "11": ("OV", -3.81),
        "10": ("UV", -6.35),
        "9": ("SHDN", -8.89),
    }
    pins = {}
    pin_txt = []
    for num, (name, y) in left.items():
        pins[num] = (-12.7, y, 0.0)
        pin_txt.append(_pin(num, name, -12.7, y, 0))
    for num, (name, y) in right.items():
        pins[num] = (12.7, y, 180.0)
        pin_txt.append(_pin(num, name, 12.7, y, 180))
    body = f"""(symbol "surge:LTC4364-2"
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(property "Reference" "U" (at 0 12.7 0) (effects (font (size 1.27 1.27))))
		(property "Value" "LTC4364-2" (at 0 -12.7 0) (effects (font (size 1.27 1.27))))
		(property "Footprint" "Package_SO:MSOP-16_3x4.039mm_P0.5mm" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(symbol "LTC4364-2_0_1"
			(rectangle (start -10.16 10.16) (end 10.16 -10.16)
				(stroke (width 0.254) (type default)) (fill (type background))))
		(symbol "LTC4364-2_1_1"
{chr(10).join(pin_txt)}
		)
		(embedded_fonts no)
	)"""
    return body, pins


def _pin(num: str, name: str, x: float, y: float, angle: float) -> str:
    return (
        f'\t\t\t(pin passive line (at {x} {y} {angle:g}) (length 2.54)\n'
        f'\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))\n'
        f'\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27)))))'
    )


def snap(value: float) -> float:
    """KiCad's 50 mil connection grid."""
    return round(round(value / 1.27) * 1.27, 2)


def world(px: float, py: float, atx: float, aty: float, rot: float) -> tuple[float, float]:
    """Library Y-up pin to schematic Y-down."""
    py = -py
    a = math.radians(rot)
    rx = px * math.cos(a) - py * math.sin(a)
    ry = px * math.sin(a) + py * math.cos(a)
    return (snap(atx + rx), snap(aty + ry))


def outward(angle: float, rot: float) -> tuple[float, float]:
    """Unit step away from the body, in schematic Y-down."""
    a = math.radians(angle)
    dx, dy = -math.cos(a), math.sin(a)  # y-up outward, then y flipped
    # dy_world = -dy_library, and library outward y is -sin(inward)
    # recompute in world: library outward (-cos a, -sin a), flip y -> (-cos a, sin a)
    lx, ly = -math.cos(a), -math.sin(a)
    ly = -ly
    ar = math.radians(rot)
    rx = lx * math.cos(ar) - ly * math.sin(ar)
    ry = lx * math.sin(ar) + ly * math.cos(ar)
    norm = math.hypot(rx, ry) or 1.0
    rx, ry = rx / norm, ry / norm
    rx = 0.0 if abs(rx) < 1e-6 else math.copysign(1.0, rx)
    ry = 0.0 if abs(ry) < 1e-6 else math.copysign(1.0, ry)
    return rx, ry


class Sheet:
    def __init__(self) -> None:
        self.libs: list[str] = []
        self.pins: dict[str, dict[str, tuple[float, float, float]]] = {}
        self.body: list[str] = []
        self.seen_flag = set()

    def add_lib(self, path: Path | None, lib_id: str, custom=None) -> None:
        if custom:
            text, pins = custom
        else:
            text, pins = extract(path, lib_id)
        self.libs.append(text)
        self.pins[lib_id] = pins

    def place(self, lib_id, ref, value, footprint, x, y, rot, nets: dict[str, str], *, dnp=False) -> None:
        x, y = snap(x), snap(y)
        sym = uid()
        props = [
            ("Reference", ref, y - 4, False),
            ("Value", value, y + 4, False),
            ("Footprint", footprint, y, True),
            ("Datasheet", "~", y, True),
        ]
        lines = [
            "\t(symbol",
            f'\t\t(lib_id "{lib_id}")',
            f"\t\t(at {x} {y} {rot:g})",
            "\t\t(unit 1)",
            "\t\t(exclude_from_sim no)",
            f"\t\t(in_bom {'no' if dnp else 'yes'})",
            f"\t\t(on_board {'no' if dnp else 'yes'})",
            f"\t\t(dnp {'yes' if dnp else 'no'})",
            f'\t\t(uuid "{sym}")',
        ]
        for name, val, py, hide in props:
            hide_txt = " (hide yes)" if hide else ""
            lines.append(
                f'\t\t(property "{name}" "{val}" (at {x} {py} 0) (effects (font (size 1.27 1.27)){hide_txt}))'
            )
        for num in self.pins[lib_id]:
            lines.append(f'\t\t(pin "{num}" (uuid "{uid()}"))')
        lines += [
            "\t\t(instances",
            f'\t\t\t(project "{PROJECT}"',
            f'\t\t\t\t(path "/{SHEET}"',
            f'\t\t\t\t\t(reference "{ref}")',
            "\t\t\t\t\t(unit 1)",
            "\t\t\t\t)",
            "\t\t\t)",
            "\t\t)",
            "\t)",
        ]
        self.body.append("\n".join(lines))
        for num, net in nets.items():
            if net is None:
                px, py = world(*self.pins[lib_id][num][:2], x, y, rot)
                self.body.append(f'\t(no_connect (at {px} {py}) (uuid "{uid()}"))')
                continue
            self._stub(lib_id, num, x, y, rot, net)

    def _stub(self, lib_id, num, x, y, rot, net: str) -> None:
        px, py, ang = self.pins[lib_id][num]
        pin = world(px, py, x, y, rot)
        ox, oy = outward(ang, rot)
        end = (snap(pin[0] + 2.54 * ox), snap(pin[1] + 2.54 * oy))
        self.body.append(
            "\t(wire\n"
            f"\t\t(pts (xy {pin[0]} {pin[1]}) (xy {end[0]} {end[1]}))\n"
            "\t\t(stroke (width 0) (type solid))\n"
            f'\t\t(uuid "{uid()}")\n'
            "\t)"
        )
        justify = "left bottom" if ox >= 0 else "right bottom"
        angle = 0 if abs(ox) >= abs(oy) else 90
        self.body.append(
            f'\t(label "{net}"\n'
            f"\t\t(at {end[0]} {end[1]} {angle})\n"
            f"\t\t(effects (font (size 1.27 1.27)) (justify {justify}))\n"
            f'\t\t(uuid "{uid()}")\n'
            "\t)"
        )
        if net in ("GND", "VIN") and net not in self.seen_flag:
            self.seen_flag.add(net)
            self._flag(end, net)

    def _flag(self, at, net: str) -> None:
        # PWR_FLAG pin sits on the label so the net has a power-output driver.
        lib = "power:PWR_FLAG"
        px, py, ang = self.pins[lib]["1"]
        # Place the symbol so its pin lands on `at`. Rotation 0.
        origin = (snap(at[0] - px), snap(at[1] + py))
        ref = "#FLG" + ("01" if net == "VIN" else "02")
        self.place_raw(lib, ref, "PWR_FLAG", "", origin[0], origin[1], 0)

    def place_raw(self, lib_id, ref, value, footprint, x, y, rot) -> None:
        lines = [
            "\t(symbol",
            f'\t\t(lib_id "{lib_id}")',
            f"\t\t(at {x} {y} {rot:g})",
            "\t\t(unit 1)",
            "\t\t(exclude_from_sim yes)",
            "\t\t(in_bom no)",
            "\t\t(on_board no)",
            "\t\t(dnp no)",
            f'\t\t(uuid "{uid()}")',
            f'\t\t(property "Reference" "{ref}" (at {x} {y - 2} 0) (effects (font (size 1.27 1.27)) (hide yes)))',
            f'\t\t(property "Value" "{value}" (at {x} {y + 2} 0) (effects (font (size 1.27 1.27)) (hide yes)))',
            f'\t\t(property "Footprint" "{footprint}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))',
            f'\t\t(pin "1" (uuid "{uid()}"))',
            "\t\t(instances",
            f'\t\t\t(project "{PROJECT}"',
            f'\t\t\t\t(path "/{SHEET}" (reference "{ref}") (unit 1))',
            "\t\t\t)",
            "\t\t)",
            "\t)",
        ]
        self.body.append("\n".join(lines))

    def dump(self) -> str:
        note = (
            "LTC4364-2 as drawn in LTSpice/LTC4364-2_nominal.asc. "
            "Q1 source and Q2 source share one net. R4 is the HGATE series resistor. "
            "Rload is external and is not placed on the board. C4 is the LTspice Cload."
        )
        return (
            "(kicad_sch\n"
            "\t(version 20250114)\n"
            '\t(generator "surge_stopper_design")\n'
            '\t(generator_version "10")\n'
            f'\t(uuid "{SHEET}")\n'
            '\t(paper "A3")\n'
            "\t(title_block (title \"LTC4364-2 surge stopper\") (date \"2026-12-24\")"
            f' (comment 1 "{note}"))\n'
            "\t(lib_symbols\n"
            + "\n".join(self.libs)
            + "\n\t)\n"
            + "\n".join(self.body)
            + "\n\t(sheet_instances (path \"/\" (page \"1\")))\n"
            "\t(embedded_fonts no)\n)\n"
        )


def main() -> None:
    s = Sheet()
    s.add_lib(MOUNT / "Device.kicad_symdir" / "R.kicad_sym", "Device:R")
    s.add_lib(MOUNT / "Device.kicad_symdir" / "C.kicad_sym", "Device:C")
    s.add_lib(MOUNT / "Device.kicad_symdir" / "D_Zener.kicad_sym", "Device:D_Zener")
    s.add_lib(MOUNT / "Transistor_FET.kicad_symdir" / "Q_NMOS_GDS.kicad_sym", "Transistor_FET:Q_NMOS_GDS")
    s.add_lib(MOUNT / "Connector.kicad_symdir" / "Conn_01x02_Pin.kicad_sym", "Connector:Conn_01x02_Pin")
    s.add_lib(MOUNT / "power.kicad_symdir" / "PWR_FLAG.kicad_sym", "power:PWR_FLAG")
    s.add_lib(None, "surge:LTC4364-2", ltc_symbol())

    r = "Device:R"
    c = "Device:C"
    rf = "Resistor_SMD:R_0805_2012Metric"
    r9 = "Resistor_SMD:R_1206_3216Metric"
    r3 = "Resistor_SMD:R_2512_6332Metric"
    cf = "Capacitor_SMD:C_0805_2012Metric"
    c2 = "Capacitor_SMD:C_1210_3225Metric"
    c4 = "Capacitor_SMD:C_1812_4532Metric"
    conn = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"

    s.place("Connector:Conn_01x02_Pin", "J1", "VIN", conn, 30, 40, 0, {"1": "VIN", "2": "GND"})
    s.place(r, "R9", "2.2k", r9, 55, 40, 0, {"1": "VIN", "2": "VCC"})
    s.place("Device:D_Zener", "D1", "1N5373B", "Diode_THT:D_DO-201AD_P15.24mm_Horizontal", 80, 55, 0, {"1": "VCC", "2": "GND"})
    s.place(c, "C3", "100n", cf, 105, 55, 0, {"1": "VCC", "2": "GND"})
    s.place("Transistor_FET:Q_NMOS_GDS", "Q1", "FDB33N25", "Package_TO_SOT_SMD:TO-263-2", 80, 30, 0, {"1": "GATE1", "2": "VIN", "3": "SRC"})
    s.place("Transistor_FET:Q_NMOS_GDS", "Q2", "FDB3682", "Package_TO_SOT_SMD:TO-263-2", 130, 30, 0, {"1": "DGATE", "2": "SNS", "3": "SRC"})
    s.place(r, "R4", "10", rf, 55, 25, 0, {"1": "HGATE", "2": "GATE1"})
    s.place(c, "C1", "6.8n", cf, 55, 70, 0, {"1": "HGATE", "2": "GND"})
    s.place(r, "R3", "10m", r3, 175, 30, 90, {"1": "SNS", "2": "OUT"})
    s.place(c, "C4", "22u", c4, 200, 45, 0, {"1": "OUT", "2": "GND"})
    s.place("Connector:Conn_01x02_Pin", "J2", "LOAD", conn, 225, 40, 0, {"1": "OUT", "2": "GND"})
    s.place(r, "Rload", "4", "", 250, 40, 0, {"1": "OUT", "2": "GND"}, dnp=True)
    s.place(r, "R1", "383k", rf, 30, 90, 0, {"1": "VIN", "2": "UV"})
    s.place(r, "R10", "90.9k", rf, 55, 90, 0, {"1": "UV", "2": "OV"})
    s.place(r, "R2", "10k", rf, 80, 90, 0, {"1": "OV", "2": "GND"})
    s.place(r, "R5", "102k", rf, 200, 90, 0, {"1": "OUT", "2": "FB"})
    s.place(r, "R6", "4.99k", rf, 225, 90, 0, {"1": "FB", "2": "GND"})
    s.place(r, "R7", "100k", rf, 200, 110, 0, {"1": "OUT", "2": "ENOUT"})
    s.place(r, "R8", "100k", rf, 225, 110, 0, {"1": "OUT", "2": "FLT"})
    s.place(c, "C2", "6.8u", c2, 250, 110, 0, {"1": "TMR", "2": "GND"})
    ic = {str(i): name for i, name in enumerate(
        ["OUT", "SNS", None, "DGATE", "SRC", "HGATE", None, "VCC", "VCC", "UV", "OV", "GND", "FLT", "ENOUT", "TMR", "FB"],
        start=1,
    )}
    # pin 9 SHDN is tied to VCC. The list index 8 is pin 9.
    s.place(
        "surge:LTC4364-2",
        "U1",
        "LTC4364-2",
        "Package_SO:MSOP-16_3x4.039mm_P0.5mm",
        140,
        120,
        0,
        ic,
    )
    path = OUT / "surge_stopper.kicad_sch"
    path.write_text(s.dump(), encoding="utf-8")
    pro = OUT / "surge_stopper.kicad_pro"
    if not pro.exists():
        pro.write_text(
            """{
  "meta": {"filename": "surge_stopper.kicad_pro", "version": 3},
  "board": {"design_settings": {}},
  "boards": [],
  "cvpcb": {},
  "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
  "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "trackwidth": 0.25, "via_diameter": 0.6, "via_drill": 0.3}], "net_colors": null},
  "pcbnew": {"page_layout_descr_file": ""},
  "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
  "sheets": [],
  "text_variables": {}
}
""",
            encoding="utf-8",
        )
    print("wrote", path)


if __name__ == "__main__":
    main()
