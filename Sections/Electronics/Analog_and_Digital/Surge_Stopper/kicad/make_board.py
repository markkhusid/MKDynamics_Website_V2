"""70 x 50 mm, 4-layer, 1.6 mm board for the LTC4364-2 surge stopper.

Outer layers are the component and signal layers. In1.Cu is a solid ground
plane, so the bottom signal routes do not cut the ground into islands.

Run with KiCad's Python:
  <AppImage mount>/bin/python3.11 make_board.py

Q1 drain (tab) is VIN. Q1 source and Q2 source share SRC. Q2 drain is SNS,
then R3, then OUT. R4 is the HGATE series resistor. Rload is off-board at J2.
C4 is the output capacitor called Cload in the LTspice drawing.
"""

from __future__ import annotations

import glob
import os

import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM

FP = glob.glob("/tmp/.mount_kicad*/share/kicad/footprints")[0]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "surge_stopper.kicad_pcb")

# Nets. SRC is the common source of Q1 and Q2. SNS is Q2 drain / R3 input.
NETS = [
    "VIN", "SRC", "SNS", "OUT", "GND", "VCC", "HGATE", "GATE1", "DGATE",
    "UV", "OV", "FB", "FLT", "ENOUT", "TMR",
]


def P(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


def xy(item):
    pos = item.GetPosition()
    return (ToMM(pos.x), ToMM(pos.y))


b = pcbnew.BOARD()
b.SetCopperLayerCount(4)
ds = b.GetDesignSettings()
ds.SetBoardThickness(FromMM(1.6))
# MSOP pad gap is 0.2 mm, so clearance stays at 0.2 and signal tracks may be 0.15.
ds.m_TrackMinWidth = FromMM(0.15)
ds.m_MinClearance = FromMM(0.20)

nets = {}
for name in NETS:
    item = pcbnew.NETINFO_ITEM(b, name)
    b.Add(item)
    nets[name] = item

# Outline, 70 x 50 mm.
for a, c in (((0, 0), (70, 0)), ((70, 0), (70, 50)), ((70, 50), (0, 50)), ((0, 50), (0, 0))):
    shape = pcbnew.PCB_SHAPE(b)
    shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
    shape.SetStart(P(*a))
    shape.SetEnd(P(*c))
    shape.SetLayer(pcbnew.Edge_Cuts)
    shape.SetWidth(FromMM(0.1))
    b.Add(shape)

refs = {}


def load(lib, name, ref, value, rot=0.0):
    fp = pcbnew.FootprintLoad(os.path.join(FP, lib + ".pretty"), name)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetOrientation(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
    b.Add(fp)
    refs[ref] = fp
    return fp


def move_pad_to(ref, pad_num, x, y):
    fp = refs[ref]
    pad = next(p for p in fp.Pads() if p.GetNumber() == str(pad_num))
    fp.Move(P(x, y) - pad.GetPosition())


def pad(ref, num):
    fp = refs[ref]
    return next(p for p in fp.Pads() if p.GetNumber() == str(num))


def net_of(ref, num, name):
    pad(ref, num).SetNet(nets[name])


# Power row. Q1 rot 180 puts the drain tab on the left and the source lead on the right.
# Q2 rot 0 puts the source lead on the left and the drain tab on the right.
load("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "J1", "VIN", 0)
load("Package_TO_SOT_SMD", "TO-263-2", "Q1", "FDB33N25", 180)
load("Package_TO_SOT_SMD", "TO-263-2", "Q2", "FDB3682", 0)
load("Resistor_SMD", "R_2512_6332Metric", "R3", "10m", 0)
load("Capacitor_SMD", "C_1812_4532Metric", "C4", "22u", 0)
load("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "J2", "LOAD", 0)

# Place Q1 by its source pad, Q2 by its source pad, on a common horizontal.
move_pad_to("Q1", "3", 32, 36)
move_pad_to("Q2", "3", 42, 36)
move_pad_to("J1", "1", 8, 36)
move_pad_to("R3", "1", 58, 36)
move_pad_to("C4", "1", 58, 28)
move_pad_to("J2", "1", 66, 28)

# Controller and the parts that hang on its pins.
load("Package_SO", "MSOP-16_3x4.039mm_P0.5mm", "U1", "LTC4364-2", 0)
refs["U1"].SetPosition(P(36, 16))

# Column of 0805/1206 parts to the left and right of U1, on a 4 mm pitch,
# anchored by pad 1 so a short track can reach them after the fan-out.
LEFT = [
    ("R4", "Resistor_SMD", "R_0805_2012Metric", "10", 12, 30),
    ("C1", "Capacitor_SMD", "C_0805_2012Metric", "6.8n", 12, 26),
    ("R9", "Resistor_SMD", "R_1206_3216Metric", "2.2k", 30, 11),
    ("C3", "Capacitor_SMD", "C_0805_2012Metric", "100n", 14, 18),
    ("R1", "Resistor_SMD", "R_0805_2012Metric", "383k", 12, 10),
    ("R10", "Resistor_SMD", "R_0805_2012Metric", "90.9k", 12, 6),
]
RIGHT = [
    ("R5", "Resistor_SMD", "R_0805_2012Metric", "102k", 58, 24),
    ("R6", "Resistor_SMD", "R_0805_2012Metric", "4.99k", 58, 20),
    ("R7", "Resistor_SMD", "R_0805_2012Metric", "100k", 58, 16),
    ("R8", "Resistor_SMD", "R_0805_2012Metric", "100k", 58, 12),
    ("C2", "Capacitor_SMD", "C_1210_3225Metric", "6.8u", 58, 8),
    ("R2", "Resistor_SMD", "R_0805_2012Metric", "10k", 48, 6),
]
for ref, lib, name, value, x, y in LEFT + RIGHT:
    load(lib, name, ref, value, 0)
    move_pad_to(ref, "1", x, y)

load("Diode_THT", "D_DO-201AD_P15.24mm_Horizontal", "D1", "1N5373B", 0)
move_pad_to("D1", "1", 8, 22)


def put_ref(ref, x, y):
    refs[ref].Reference().SetPosition(P(x, y))


# Default silk for the zener crosses C1 and C3. Park the references clear of both.
put_ref("C1", 8.2, 26.0)
put_ref("C3", 11.0, 18.0)
put_ref("D1", 20.0, 26.4)

# Net assignment. Footprint pad numbers match the symbols.
net_of("J1", "1", "VIN")
net_of("J1", "2", "GND")
net_of("Q1", "1", "GATE1")
net_of("Q1", "2", "VIN")
net_of("Q1", "3", "SRC")
net_of("Q2", "1", "DGATE")
net_of("Q2", "2", "SNS")
net_of("Q2", "3", "SRC")
net_of("R3", "1", "SNS")
net_of("R3", "2", "OUT")
net_of("C4", "1", "OUT")
net_of("C4", "2", "GND")
net_of("J2", "1", "OUT")
net_of("J2", "2", "GND")
net_of("R4", "1", "HGATE")
net_of("R4", "2", "GATE1")
net_of("C1", "1", "HGATE")
net_of("C1", "2", "GND")
net_of("R9", "1", "VIN")
net_of("R9", "2", "VCC")
net_of("C3", "1", "VCC")
net_of("C3", "2", "GND")
net_of("D1", "1", "VCC")
net_of("D1", "2", "GND")
net_of("R1", "1", "VIN")
net_of("R1", "2", "UV")
net_of("R10", "1", "UV")
net_of("R10", "2", "OV")
net_of("R2", "1", "OV")
net_of("R2", "2", "GND")
net_of("R5", "1", "OUT")
net_of("R5", "2", "FB")
net_of("R6", "1", "FB")
net_of("R6", "2", "GND")
net_of("R7", "1", "OUT")
net_of("R7", "2", "ENOUT")
net_of("R8", "1", "OUT")
net_of("R8", "2", "FLT")
net_of("C2", "1", "TMR")
net_of("C2", "2", "GND")

# MSOP: 1 OUT, 2 SENSE, 4 DGATE, 5 SOURCE, 6 HGATE, 8 VCC,
# 9 SHDN tied to VCC, 10 UV, 11 OV, 12 GND, 13 FLT, 14 ENOUT, 15 TMR, 16 FB.
# Pins 3 and 7 are NC and stay without a net.
u1 = {
    "1": "OUT", "2": "SNS", "4": "DGATE", "5": "SRC", "6": "HGATE", "8": "VCC",
    "9": "VCC", "10": "UV", "11": "OV", "12": "GND", "13": "FLT", "14": "ENOUT",
    "15": "TMR", "16": "FB",
}
for num, name in u1.items():
    net_of("U1", num, name)


def net_tab_pieces(ref, name):
    """TO-263-2 splits the tab into extra unnumbered pads. They are the same copper."""
    tab = pad(ref, "2")
    box = tab.GetBoundingBox()
    for item in refs[ref].Pads():
        if item.GetNumber():
            continue
        if box.Contains(item.GetPosition()):
            item.SetNet(nets[name])


net_tab_pieces("Q1", "VIN")
net_tab_pieces("Q2", "SNS")


# Copper already drawn, so a later via or track does not land on a foreign net.
FCOPPER = []
BCOPPER = []


def track(name, start, end, width, layer):
    if abs(start[0] - end[0]) < 1e-4 and abs(start[1] - end[1]) < 1e-4:
        return
    item = pcbnew.PCB_TRACK(b)
    item.SetStart(P(*start))
    item.SetEnd(P(*end))
    item.SetWidth(FromMM(width))
    item.SetLayer(layer)
    item.SetNet(nets[name])
    b.Add(item)
    if layer == pcbnew.F_Cu:
        FCOPPER.append((start, end, name, width))
    elif layer == pcbnew.B_Cu:
        BCOPPER.append((start, end, name, width))


def poly(name, points, width, layer=pcbnew.F_Cu):
    for a, c in zip(points, points[1:]):
        track(name, a, c, width, layer)


def L(name, a, b, width=0.25, layer=pcbnew.F_Cu):
    """Horizontal then vertical. Kept off the pad by starting at the pad center."""
    poly(name, [a, (b[0], a[1]), b], width, layer)


def zone(name, rect, layer, clearance=0.2, priority=1):
    x0, y0, x1, y1 = rect
    item = pcbnew.ZONE(b)
    item.SetLayer(layer)
    item.SetNet(nets[name])
    item.SetLocalClearance(FromMM(clearance))
    item.SetMinThickness(FromMM(0.25))
    item.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    item.SetAssignedPriority(priority)
    item.SetZoneName(name + "_" + b.GetLayerName(layer))
    outline = item.Outline()
    outline.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        outline.Append(FromMM(x), FromMM(y))
    b.Add(item)
    return item


def bbox(points, margin):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


def pxy(ref, num):
    return xy(pad(ref, num))


# Copper zones stay off the neighboring pad of the other net.
# R3 pads are 6 mm apart, so the SNS pour stops before the OUT pad.
q1_tab = pxy("Q1", "2")
q2_tab = pxy("Q2", "2")


def around(center, hx, hy):
    return (center[0] - hx, center[1] - hy, center[0] + hx, center[1] + hy)


zone("VIN", around(q1_tab, 5.0, 5.6), pcbnew.F_Cu, 0.3, 2)
zone("SRC", bbox([pxy("Q1", "3"), pxy("Q2", "3")], 1.2), pcbnew.F_Cu, 0.3, 2)
zone("SNS", (q2_tab[0] - 5.8, min(q2_tab[1], pxy("R3", "1")[1]) - 1.2,
             pxy("R3", "1")[0] + 1.0, max(q2_tab[1], pxy("R3", "1")[1]) + 1.2), pcbnew.F_Cu, 0.3, 2)
# Cover the trunk at x=56.7 as well as R3 and J2, so the pour ties the output together.
# Below C4's ground pad (y to 29.7) and left of J2, so those pads can take vias.
zone("OUT", (56.4, 32.0, 64.9, 38.5), pcbnew.F_Cu, 0.3, 2)
# Bottom islands cover the via farms so a B.Cu route can join the pour.
# Ground is the internal plane. Signal tracks on B.Cu do not cut it.
zone("VIN", around(q1_tab, 5.2, 5.4), pcbnew.B_Cu, 0.6, 3)
zone("SNS", around(q2_tab, 5.2, 5.4), pcbnew.B_Cu, 0.6, 3)
zone("GND", (0.6, 0.6, 69.4, 49.4), pcbnew.In1_Cu, 0.25, 1)


def via_at(name, x, y, drill=0.3, size=0.6):
    via = pcbnew.PCB_VIA(b)
    via.SetPosition(P(x, y))
    via.SetDrill(FromMM(drill))
    via.SetWidth(FromMM(size))
    via.SetViaType(pcbnew.VIATYPE_THROUGH)
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(nets[name])
    b.Add(via)


# (x, y, net) of every via, including the farms, so later vias keep their clearance.
vias = []


def via_farm(name, center, half_x, half_y, step=1.5):
    x0 = center[0] - half_x
    y0 = center[1] - half_y
    count = 0
    x = x0
    while x <= center[0] + half_x + 1e-6:
        y = y0
        while y <= center[1] + half_y + 1e-6:
            via_at(name, x, y)
            vias.append((x, y, name))
            count += 1
            y += step
        x += step
    return count


# Tab pad is 9.4 x 10.8. Keep the 0.6 mm via pad inside it: half-span 3.6 x 4.2.
n_vin = via_farm("VIN", q1_tab, 3.2, 3.8)
n_sns = via_farm("SNS", q2_tab, 3.2, 3.8)

# GND via beside every GND pad except where a bottom island would short it.
gnd_pads = []
for ref, fp in refs.items():
    for item in fp.Pads():
        if item.GetNetname() == "GND":
            gnd_pads.append(xy(item))
# GND vias are placed after the pour rectangles exist, so a via is not dropped in VIN or OUT.

# Neck from the input pin to the VIN pour, kept off J1's ground pin.
poly("VIN", [pxy("J1", "1"), (16.0, pxy("J1", "1")[1]), (q1_tab[0], q1_tab[1])], 1.2)
# Pins 8 and 9 are both VCC and sit on opposite corners. Join them on F.Cu
# under the package so the B.Cu route does not have to circle the MSOP.
_p8, _p9 = pxy("U1", "8"), pxy("U1", "9")
_y = max(_p8[1], _p9[1]) + 0.9
poly("VCC", [_p8, (_p8[0], _y), (_p9[0], _y), _p9], 0.2)
# OUT stays on F.Cu and stays off the Q2 tab (x to 55.9, y from 28.1).
# The trunk approaches each resistor from the left so it does not cross pad 2.
_out = pxy("U1", "1")
_r8, _r7, _r5 = pxy("R8", "1"), pxy("R7", "1"), pxy("R5", "1")
_c4 = pxy("C4", "1")
poly("OUT", [
    _out, (_out[0], 13.40), (27.50, 13.40), (27.50, 22.00), (56.70, 22.00),
    (56.70, _r8[1]), _r8, (56.70, _r8[1]),
    (56.70, _r7[1]), _r7, (56.70, _r7[1]),
    (56.70, _r5[1]), _r5, _c4,
], 0.20)
# Around C4's ground pad and J2's ground pin, then into R3 and the pour.
_j2 = pxy("J2", "1")
_r3out = pxy("R3", "2")
poly("OUT", [
    _c4, (_c4[0], 25.6), (68.0, 25.6), (68.0, _r3out[1]), _r3out,
], 0.60)
poly("OUT", [(68.0, _j2[1]), _j2], 0.60)
# OV bus between the divider resistors. U1 pin 11 joins this bus on B.Cu.
_r10 = pxy("R10", "2")
_r2 = pxy("R2", "1")
poly("OV", [_r10, _r2], 0.20)

# Bottom routes join the pads the pours do not already cover.
# MSOP pins are on a 0.5 mm pitch, so the via for each pin is staggered
# off that pitch before the track drops to B.Cu.
import heapq

STEP = 0.5


PAD_BOXES = []
# SMD pads have no copper on B.Cu. Only through-hole pads block a bottom track.
BOTTOM_PADS = []
for _ref, _fp in refs.items():
    for _pad in _fp.Pads():
        _bb = _pad.GetBoundingBox()
        _box = (
            ToMM(_bb.GetLeft()), ToMM(_bb.GetTop()),
            ToMM(_bb.GetRight()), ToMM(_bb.GetBottom()),
            _pad.GetNetname() or "",
        )
        PAD_BOXES.append(_box)
        if _pad.IsOnLayer(pcbnew.B_Cu):
            BOTTOM_PADS.append(_box)


def clears_pads(x, y, name):
    """Keep a via off every pad. Own-net pads can be closer than foreign pads."""
    for x0, y0, x1, y1, net in PAD_BOXES:
        # A via may sit on its own pad. It has to stay clear of every other net.
        if net == name:
            continue
        margin = 0.75
        if x0 - margin <= x <= x1 + margin and y0 - margin <= y <= y1 + margin:
            return False
    return True


POURS = [
    ("VIN", around(q1_tab, 5.0, 5.6)),
    ("SRC", bbox([pxy("Q1", "3"), pxy("Q2", "3")], 1.2)),
    ("SNS", (q2_tab[0] - 5.8, min(q2_tab[1], pxy("R3", "1")[1]) - 1.2,
             pxy("R3", "1")[0] + 1.0, max(q2_tab[1], pxy("R3", "1")[1]) + 1.2)),
    ("OUT", (56.4, 32.0, 64.9, 38.5)),
]
# Bottom islands are larger than the via farms so the stitch via sits in copper.
ISLANDS = [
    ("VIN", around(q1_tab, 5.2, 5.4)),
    ("SNS", around(q2_tab, 5.2, 5.4)),
]


def segment_distance(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    length = dx * dx + dy * dy
    if length < 1e-9:
        return ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length))
    qx, qy = ax + t * dx, ay + t * dy
    return ((px - qx) ** 2 + (py - qy) ** 2) ** 0.5


def via_clear(x, y, name, gap=0.90, explain=False):
    if not (1.2 <= x <= 68.8 and 1.2 <= y <= 48.8):
        return False
    if not clears_pads(x, y, name):
        if explain:
            for x0, y0, x1, y1, net in PAD_BOXES:
                if net == name:
                    continue
                if x0 - 0.75 <= x <= x1 + 0.75 and y0 - 0.75 <= y <= y1 + 0.75:
                    print(f"  pad {net} {(round(x0,2), round(y0,2), round(x1,2), round(y1,2))}")
        return False
    for (x0, y0), (x1, y1), net, width in FCOPPER:
        if net != name and segment_distance(x, y, x0, y0, x1, y1) < width / 2 + 0.45:
            if explain:
                print(f"  track {net} {(round(x0,2), round(y0,2))} -> {(round(x1,2), round(y1,2))} w={width}")
            return False
    # A cell already used by a via or a B.Cu track cannot take another via.
    if cell_of(x, y) in blocked:
        return False
    for vx, vy, _net in vias:
        if (x - vx) ** 2 + (y - vy) ** 2 < gap ** 2:
            return False
    for net, (x0, y0, x1, y1) in POURS + ISLANDS:
        if net != name and x0 - 0.4 <= x <= x1 + 0.4 and y0 - 0.4 <= y <= y1 + 0.4:
            return False
    # Stay off the via farms. A same-net stitch via sits just outside this box,
    # still inside the pour, so the farm copper and the routed net meet.
    for center, hx, hy in ((q1_tab, 3.5, 4.1), (q2_tab, 3.5, 4.1)):
        if abs(x - center[0]) < hx and abs(y - center[1]) < hy:
            return False
    return True


def segment_hits_box(ax, ay, bx, by, x0, y0, x1, y1):
    """True when segment AB meets the closed axis-aligned box."""
    dx, dy = bx - ax, by - ay
    pairs = ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay))
    u0, u1 = 0.0, 1.0
    for pi, qi in pairs:
        if abs(pi) < 1e-12:
            if qi < 0:
                return False
            continue
        t = qi / pi
        if pi < 0:
            if t > u1:
                return False
            u0 = max(u0, t)
        else:
            if t < u0:
                return False
            u1 = min(u1, t)
    return u0 <= u1


def segment_clear(a, b, name, width, explain=False):
    """An F.Cu segment keeps 0.2 mm from foreign pads and foreign F.Cu tracks."""
    ax, ay = a
    bx, by = b
    gap = width / 2 + 0.20
    for x0, y0, x1, y1, net in PAD_BOXES:
        if net == name:
            continue
        if segment_hits_box(ax, ay, bx, by, x0 - gap, y0 - gap, x1 + gap, y1 + gap):
            if explain:
                print(f"  pad {net} {(round(x0,2), round(y0,2), round(x1,2), round(y1,2))}")
            return False
    length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
    steps = max(1, int(length / 0.15))
    for (x0, y0), (x1, y1), net, other in FCOPPER:
        if net == name:
            continue
        limit = gap + other / 2
        for i in range(steps + 1):
            t = i / steps
            px = ax + (bx - ax) * t
            py = ay + (by - ay) * t
            if segment_distance(px, py, x0, y0, x1, y1) < limit:
                if explain:
                    print(f"  track {net} {(x0, y0)} -> {(x1, y1)} w={other} at {(round(px,2), round(py,2))}")
                return False
    return True


def audit_top_copper():
    for (a, c, name, width) in FCOPPER:
        if not segment_clear(a, c, name, width, explain=True):
            raise RuntimeError(f"F.Cu {name} {a} -> {c} is inside foreign copper")


VIA_KEEP = 0.30 + 0.25 / 2 + 0.20


def crowded(x, y, name, allow, explain=False):
    """True when a B.Cu track center at (x, y) would break 0.2 mm clearance."""
    for vx, vy, net in vias:
        if any(abs(vx - ax) < 1e-3 and abs(vy - ay) < 1e-3 for ax, ay in allow):
            continue
        if (x - vx) ** 2 + (y - vy) ** 2 < VIA_KEEP ** 2:
            if explain:
                print(f"    via {net} {(vx, vy)}")
            return True
    for a, c, net, width in BCOPPER:
        if net == name:
            continue
        limit = width / 2 + 0.25 / 2 + 0.20
        if segment_distance(x, y, a[0], a[1], c[0], c[1]) < limit:
            if explain:
                print(f"    track {net} {a} -> {c} w={width}")
            return True
    guard = 0.25 / 2 + 0.20
    for x0, y0, x1, y1, net in BOTTOM_PADS:
        if net == name:
            continue
        if x0 - guard <= x <= x1 + guard and y0 - guard <= y <= y1 + guard:
            if explain:
                print(f"    pad {net} {(round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2))}")
            return True
    return False


def drop_via(name, px, py):
    """Orthogonal F.Cu hop to a via that clears pads and existing copper."""
    for radius in (1.8, 2.4, 3.0, 3.6, 4.4):
        for dx, dy in ((-radius, 0), (radius, 0), (0, -radius), (0, radius)):
            x, y = px + dx, py + dy
            if not via_clear(x, y, name):
                continue
            if not segment_clear((px, py), (x, y), name, 0.20):
                continue
            via_at(name, x, y, drill=0.3, size=0.50)
            vias.append((x, y, name))
            track(name, (px, py), (x, y), 0.20, pcbnew.F_Cu)
            return (x, y)
    raise RuntimeError(f"no via site for {name} at {(round(px, 2), round(py, 2))}")


def cell_of(x, y):
    return (int(round(x / STEP)), int(round(y / STEP)))


blocked = set()


def block_disc(x, y, radius):
    r = int(radius / STEP) + 1
    c = cell_of(x, y)
    for ix in range(c[0] - r, c[0] + r + 1):
        for iy in range(c[1] - r, c[1] + r + 1):
            if (ix - c[0]) ** 2 + (iy - c[1]) ** 2 <= (radius / STEP) ** 2:
                blocked.add((ix, iy))


def route_bottom(name, start, goal):
    """4-connected B.Cu path that keeps 0.2 mm from foreign vias and tracks."""
    s = cell_of(*start)
    g = cell_of(*goal)
    allow = (start, goal)

    def open_cell(ix, iy):
        x, y = ix * STEP, iy * STEP
        if not (0.6 <= x <= 69.4 and 0.6 <= y <= 49.4):
            return False
        return not crowded(x, y, name, allow)

    path = []
    if s != g:
        heap = [(0, s)]
        came = {s: None}
        cost = {s: 0}
        while heap:
            _score, cur = heapq.heappop(heap)
            if cur == g:
                break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nxt = (cur[0] + dx, cur[1] + dy)
                if nxt in came or not open_cell(*nxt):
                    continue
                came[nxt] = cur
                cost[nxt] = cost[cur] + 1
                heapq.heappush(heap, (cost[nxt] + abs(nxt[0] - g[0]) + abs(nxt[1] - g[1]), nxt))
        else:
            raise RuntimeError(
                f"no B.Cu path for {name} {start} -> {goal} visited={len(came)}"
            )
        cur = g
        while cur is not None:
            path.append((cur[0] * STEP, cur[1] * STEP))
            cur = came[cur]
        path.reverse()
    full = [start]
    for point in path + [goal]:
        if abs(point[0] - full[-1][0]) > 1e-6 or abs(point[1] - full[-1][1]) > 1e-6:
            full.append(point)
    poly(name, full, 0.25, pcbnew.B_Cu)


# Terminals the pours do not join. GND uses the bottom pour.
def stitch(name, x, y):
    """Via in this net's pour, outside the via farm, so a B.Cu route can join it."""
    for dx, dy in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.8), (0, -0.8), (0.5, 0.8), (-0.5, 0.8)):
        if via_clear(x + dx, y + dy, name):
            via_at(name, x + dx, y + dy, drill=0.3, size=0.55)
            vias.append((x + dx, y + dy, name))
            return (x + dx, y + dy)
    raise RuntimeError(f"stitch {name} blocked at {(round(x, 2), round(y, 2))}")


# Right-hand pins. FB, ENOUT and FLT stay on F.Cu. Their lanes sit in the
# gap between C2 (pad top 9.35) and R8 (pad bottom 11.3): track centers
# 9.85, 10.35 and 10.85. TMR, OV, UV and GND drop to a via and finish on B.Cu.
_fb_pin, _tmr_pin = pxy("U1", "16"), pxy("U1", "15")
_en_pin, _flt_pin = pxy("U1", "14"), pxy("U1", "13")
_gnd_pin, _ov_pin, _uv_pin = pxy("U1", "12"), pxy("U1", "11"), pxy("U1", "10")
_r6_fb, _r5_fb = pxy("R6", "1"), pxy("R5", "2")
_r7_en, _r8_flt = pxy("R7", "2"), pxy("R8", "2")
_c2_tmr = pxy("C2", "1")

poly("FB", [
    _fb_pin, (39.2, _fb_pin[1]), (39.2, 9.85), (64.5, 9.85),
    (64.5, 22.0), (_r6_fb[0], 22.0), _r6_fb,
], 0.15)
poly("FB", [(64.5, 22.0), (64.5, _r5_fb[1]), _r5_fb], 0.15)
poly("ENOUT", [
    _en_pin, (42.4, _en_pin[1]), (42.4, 10.35), (63.0, 10.35),
    (63.0, _r7_en[1]), _r7_en,
], 0.15)
poly("FLT", [
    _flt_pin, (44.8, _flt_pin[1]), (44.8, 10.85), (61.5, 10.85),
    (61.5, _r8_flt[1]), _r8_flt,
], 0.15)


def signal_via(name, x, y):
    if not via_clear(x, y, name):
        raise RuntimeError(f"{name} via blocked at {(x, y)}")
    via_at(name, x, y, drill=0.3, size=0.50)
    vias.append((x, y, name))
    return (x, y)


_tmr_via = signal_via("TMR", 40.6, 13.6)
poly("TMR", [_tmr_pin, (40.6, _tmr_pin[1]), _tmr_via], 0.15)
_tmr_pad = signal_via("TMR", 55.2, 8.0)
poly("TMR", [_tmr_pad, _c2_tmr], 0.15)

_ov_via = signal_via("OV", 48.0, _ov_pin[1])
poly("OV", [_ov_pin, _ov_via], 0.15)
# Drop to the OV bus west of the FB lane, so the B.Cu run never crosses TMR.
_ov_pad = signal_via("OV", 38.5, 12.0)
poly("OV", [_ov_pad, (38.5, _r2[1])], 0.15)

# OUT's left vertical is x=27.5 from y=13.4 to 22. Cross north of it, then
# drop to the via on the clear side of that vertical.
# y=25.2 clears D1's 3.2 mm GND pad, whose copper reaches y=23.6.
_uv_via = signal_via("UV", 26.0, 25.2)
poly("UV", [
    _uv_pin, (35.0, _uv_pin[1]), (35.0, 12.8), (26.0, 12.8), _uv_via,
], 0.15)
_uv_r1 = signal_via("UV", 18.5, pxy("R1", "2")[1])
poly("UV", [_uv_r1, pxy("R1", "2")], 0.15)
_uv_r10 = signal_via("UV", pxy("R10", "1")[0], 4.2)
poly("UV", [_uv_r10, pxy("R10", "1")], 0.15)

# The MSOP pad keep-out leaves a slot at x=36, between the two pin columns.
_gnd_via = signal_via("GND", 36.0, _gnd_pin[1])
poly("GND", [_gnd_pin, _gnd_via], 0.15)

# VCC leaves pin 8 on F.Cu at the pin's own y, drops through a via, and
# returns to F.Cu beside the zener. y=17.75 is clear of the signal lanes.
_c3v, _r9v, _d1v = pxy("C3", "1"), pxy("R9", "2"), pxy("D1", "1")
_p8 = pxy("U1", "8")
_vcc_u = signal_via("VCC", 50.0, _p8[1])
poly("VCC", [_p8, _vcc_u], 0.20)
_vcc_z = signal_via("VCC", 10.6, 27.8)
poly("VCC", [_vcc_z, (10.6, _c3v[1]), _c3v], 0.20)
poly("VCC", [
    (10.6, _c3v[1]), (10.6, _r9v[1] - 2.2), (_r9v[0], _r9v[1] - 2.2), _r9v,
], 0.20)
poly("VCC", [(10.6, _r9v[1] - 2.2), (_d1v[0], _r9v[1] - 2.2), _d1v], 0.20)

audit_top_copper()

# J1 reaches the Q1 tab on the F.Cu neck. The tab pours join Q1 drain, Q2 drain,
# and the two sources. These stitches are the B.Cu door into those pours.
vin_stitch = stitch("VIN", q1_tab[0] + 4.2, q1_tab[1])
sns_stitch = stitch("SNS", q2_tab[0] - 4.7, q2_tab[1])
src_stitch = stitch("SRC", (pxy("Q1", "3")[0] + pxy("Q2", "3")[0]) / 2.0, pxy("Q1", "3")[1])

# Left pins escape straight out. Right pins jog so the OV track at pin 11
# can pass the via row with 0.2 mm to spare.
U1_VIA = {}


def fan(num, points):
    name = u1[num]
    via_xy = points[-1]
    if not via_clear(*via_xy, name, explain=True):
        raise RuntimeError(f"U1 pin {num} via blocked at {via_xy}")
    for a, c in zip(points, points[1:]):
        if not segment_clear(a, c, name, 0.15, explain=True):
            raise RuntimeError(f"U1 pin {num} escape {a} -> {c} hits copper")
    via_at(name, via_xy[0], via_xy[1], drill=0.3, size=0.50)
    vias.append((via_xy[0], via_xy[1], name))
    poly(name, points, 0.15)
    U1_VIA[("U1", num)] = via_xy


fan("2", [pxy("U1", "2"), (31.00, 14.75)])
fan("5", [pxy("U1", "5"), (31.00, 16.25)])
# Pin 4 and pin 6 stop short of the SRC via at (31, 16.25). A straight run
# passes 0.175 mm from that via, under the 0.2 mm clearance.
_p4, _p6 = pxy("U1", "4"), pxy("U1", "6")
fan("4", [_p4, (32.0, _p4[1]), (32.0, 15.4)])
fan("6", [_p6, (32.0, _p6[1]), (32.0, 17.05)])

# R3's sense via is placed before the ground vias so those vias stay off it.
_sns_r3 = drop_via("SNS", *pxy("R3", "1"))
groups = {
    "HGATE": [("U1", "6"), ("R4", "1"), ("C1", "1")],
    "DGATE": [("U1", "4"), ("Q2", "1")],
}
_u1_gnd = pxy("U1", "12")
for x, y in gnd_pads:
    if abs(x - _u1_gnd[0]) < 0.05 and abs(y - _u1_gnd[1]) < 0.05:
        continue
    placed = False
    for radius in (1.8, 2.4, 3.0, 3.6, 4.4):
        for dx, dy in ((0, -radius), (0, radius), (-radius, 0), (radius, 0)):
            vx, vy = x + dx, y + dy
            if via_clear(vx, vy, "GND") and segment_clear((x, y), (vx, vy), "GND", 0.25):
                via_at("GND", vx, vy, drill=0.3, size=0.50)
                vias.append((vx, vy, "GND"))
                track("GND", (x, y), (vx, vy), 0.25, pcbnew.F_Cu)
                placed = True
                break
        if placed:
            break
    if not placed:
        raise RuntimeError(f"no GND via near {(round(x, 2), round(y, 2))}")


def b_route(name, points, own):
    """B.Cu polyline that stays 0.2 mm off foreign vias and foreign tracks."""
    allow = list(own)
    for a, c in zip(points, points[1:]):
        length = ((c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2) ** 0.5
        steps = max(1, int(length / 0.25))
        for i in range(steps + 1):
            t = i / steps
            x = a[0] + (c[0] - a[0]) * t
            y = a[1] + (c[1] - a[1]) * t
            if crowded(x, y, name, allow, explain=True):
                raise RuntimeError(f"B.Cu {name} blocked at {(round(x, 2), round(y, 2))}")
    poly(name, points, 0.25, pcbnew.B_Cu)


b_route("TMR", [_tmr_via, (40.6, 8.2), (_tmr_pad[0], 8.2), _tmr_pad], [_tmr_via, _tmr_pad])
b_route("OV", [_ov_via, (_ov_pad[0], _ov_via[1]), _ov_pad], [_ov_via, _ov_pad])
b_route("UV", [
    _uv_via, (_uv_r1[0], _uv_via[1]), _uv_r1, (_uv_r1[0], _uv_r10[1]), _uv_r10,
], [_uv_via, _uv_r1, _uv_r10])
# Around the north edge. A run at y=27.8 cuts every net that joins the
# controller (y about 16) to the power row (y about 36).
b_route("VCC", [
    _vcc_u, (56.5, _vcc_u[1]), (56.5, 3.2), (10.6, 3.2), _vcc_z,
], [_vcc_u, _vcc_z])
# The four left vias leave no gap between them. Route sense along the north
# edge and source in from the west, so neither track has to loop the other.
_sns_u = U1_VIA[("U1", "2")]
# South of the controller, west of the OV vertical, north of the sense via farm.
# A loop around the U1 ground via would split the ground pour.
b_route("SNS", [
    _sns_u, (33.0, _sns_u[1]), (33.0, 18.5), (40.0, 18.5), (40.0, 28.0),
    (55.85, 28.0), (55.85, _sns_r3[1]), _sns_r3,
], [_sns_u, _sns_r3])
_src_u = U1_VIA[("U1", "5")]
b_route("SRC", [
    src_stitch, (src_stitch[0], 22.0), (28.0, 22.0), (28.0, _src_u[1]), _src_u,
], [src_stitch, _src_u])
# R9 sits east of the UV bottom track and R1 sits west of it. Join R9 to the
# drain stitch on the east side, and bring R1 up the west side.
_vin_r9 = drop_via("VIN", *pxy("R9", "1"))
_vin_r1 = drop_via("VIN", *pxy("R1", "1"))
b_route("VIN", [
    vin_stitch, (vin_stitch[0], _vin_r9[1]), _vin_r9,
], [vin_stitch, _vin_r9])
# North of the drain via farm, then west of the UV track and of C1's ground via.
# y=28 is north of the GATE1 via at R4, so that gate track can run south
# without crossing this trace. x=13 keeps C3's ground via on the main pour.
b_route("VIN", [
    (vin_stitch[0], 28.0), (13.0, 28.0), (13.0, _vin_r1[1]), _vin_r1,
], [(vin_stitch[0], 28.0), _vin_r1])
# South of the drain via farm, so the gate track does not cut through the VIN vias.
_g1_r4 = drop_via("GATE1", *pxy("R4", "2"))
_g1_q1 = drop_via("GATE1", *pxy("Q1", "1"))
b_route("GATE1", [
    _g1_r4, (_g1_r4[0], 45.2), (_g1_q1[0], 45.2), _g1_q1,
], [_g1_r4, _g1_q1])

anchors = {
    "VIN": [vin_stitch],
    "SNS": [sns_stitch],
    "SRC": [src_stitch],
}
for name, terms in groups.items():
    points = list(anchors.get(name, []))
    for ref, num in terms:
        if (ref, num) in U1_VIA:
            points.append(U1_VIA[(ref, num)])
            continue
        px, py = pxy(ref, num)
        points.append(drop_via(name, px, py))
    for a, c in zip(points, points[1:]):
        route_bottom(name, a, c)

try:
    stack = b.GetStackupOrDefault() if hasattr(b, "GetStackupOrDefault") else ds.GetStackupDescriptor()
    for item in stack.GetList():
        if item.GetLayerName() in ("F.Cu", "B.Cu"):
            item.SetThickness(FromMM(0.070))
    print("stackup", type(stack).__name__)
except Exception as exc:
    print("stackup not changed:", exc)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
print("saved", OUT)
print("vias", n_vin, n_sns, "gnd pads", len(gnd_pads))
print("--- pads ---")
for ref in sorted(refs):
    for item in refs[ref].Pads():
        if not item.GetNumber():
            continue
        x, y = xy(item)
        print(f"{ref:4} {item.GetNumber():>3} {item.GetNetname():6} {x:7.2f} {y:7.2f}")
