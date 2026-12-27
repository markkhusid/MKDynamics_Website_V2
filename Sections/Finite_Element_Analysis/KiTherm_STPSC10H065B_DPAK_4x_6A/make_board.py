"""Build the KiTherm_STPSC10H065B_DPAK_4x_6A board with KiCad 10's pcbnew.

Same board as KiTherm_20A_SMD_Diode / KiTherm_STPSC10H065B_DPAK_6A
(50 x 40 mm, 2 layers, 1.6 mm FR-4, 2 oz copper), with four STPSC10H065B-TR DPAKs in parallel:
D1, D2 on the top side by side (stacked along y), D3 under D1 and D4 under D2 on the bottom side.
Bottom parts are flipped top-bottom so the tab stays on the right and sits under the top tab.
Each part: tab (pin 2) = cathode, pin 3 = anode, pin 1 = N/C.
Each part gets its own cathode (tab) pour on its own side and its own 6x6 via grid under the tab,
scaled the same way as the single-DPAK run. The vias tie each top tab to the bottom tab under it.
Run with KiCad's Python:  "C:\Program Files\KiCad\10.0\bin\python.exe" make_board.py
"""
import pcbnew
from pcbnew import VECTOR2I, FromMM

LIB = r"C:\Program Files\KiCad\10.0\share\kicad\footprints\Package_TO_SOT_SMD.pretty"
OUT = "stpsc10h065b_dpak_4x.kicad_pcb"
X0, Y0, W, H = 100.0, 80.0, 50.0, 40.0
DX = 118.0
DY_A, DY_B = 94.0, 106.0          # pair centres, 12 mm apart, symmetric about the original y = 100


def P(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


b = pcbnew.BOARD()
b.SetCopperLayerCount(2)
b.GetDesignSettings().SetBoardThickness(FromMM(1.6))

nets = {}
for name in ("ANODE", "CATHODE"):
    n = pcbnew.NETINFO_ITEM(b, name)
    b.Add(n)
    nets[name] = n

corners = [(X0, Y0), (X0 + W, Y0), (X0 + W, Y0 + H), (X0, Y0 + H)]
for i in range(4):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*corners[i]))
    s.SetEnd(P(*corners[(i + 1) % 4]))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(FromMM(0.1))
    b.Add(s)

parts = [("D1", DY_A, False), ("D2", DY_B, False), ("D3", DY_A, True), ("D4", DY_B, True)]
for ref, dy, bottom in parts:
    fp = pcbnew.FootprintLoad(LIB, "TO-252-2")
    fp.SetReference(ref)
    fp.SetValue("STPSC10H065B-TR")
    fp.SetPosition(P(DX, dy))
    b.Add(fp)
    if bottom:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    for pad in fp.Pads():
        if pad.GetNumber() == "2":
            pad.SetNet(nets["CATHODE"])
        elif pad.GetNumber() == "3":
            pad.SetNet(nets["ANODE"])


def zone(net, layer, pts, clearance=0.3, name=""):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(nets[net])
    z.SetLocalClearance(FromMM(clearance))
    z.SetMinThickness(FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetAssignedPriority(0)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(FromMM(x), FromMM(y))
    if name:
        z.SetZoneName(name)
    b.Add(z)
    return z


M = 0.5
cath_left = (DX + 1.26 - 6.4 / 2) - 0.8        # tab left edge minus 0.8 mm, as in the single-DPAK run
anode_right = (DX - 5.04 + 2.2 / 2) + 0.35     # anode pad right edge plus 0.35 mm, as before
print("cathode pour left", round(cath_left, 3), "anode pour right", round(anode_right, 3))
YB = 100.0
GAP = 0.5                                      # half the gap between the two cathode pours on a side
for layer, side in ((pcbnew.F_Cu, "top"), (pcbnew.B_Cu, "bottom")):
    zone("ANODE", layer, [(X0 + M, Y0 + M), (anode_right, Y0 + M), (anode_right, Y0 + H - M), (X0 + M, Y0 + H - M)], name="anode_" + side)
    zone("CATHODE", layer, [(cath_left, Y0 + M), (X0 + W - M, Y0 + M), (X0 + W - M, YB - GAP), (cath_left, YB - GAP)], name="cathode_%s_A" % side)
    zone("CATHODE", layer, [(cath_left, YB + GAP), (X0 + W - M, YB + GAP), (X0 + W - M, Y0 + H - M), (cath_left, Y0 + H - M)], name="cathode_%s_B" % side)

# via grid: same scaling as the single-DPAK run
sx = 6.4 / 9.4
sy = 5.8 / 10.8
half_x = 3.75 * sx
half_y = 3.75 * sy
px = 2 * half_x / 5
py = 2 * half_y / 5
tab_cx = DX + 1.26
nv = 0
for dy in (DY_A, DY_B):
    for i in range(6):
        for j in range(6):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(P(tab_cx - half_x + i * px, dy - half_y + j * py))
            v.SetDrill(FromMM(0.3))
            v.SetWidth(FromMM(0.6))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetNet(nets["CATHODE"])
            b.Add(v)
            nv += 1

# connections so every pad of the parallel diodes is on one cathode / one anode net:
# short cathode links across the 1 mm split between the two cathode pours on each side,
# and 4 anode vias joining the top and bottom anode pours (as a real board would have).
def track(net, layer, a, c, width=1.0):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(FromMM(width)); t.SetLayer(layer); t.SetNet(nets[net])
    b.Add(t)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    track("CATHODE", layer, (147.0, YB - 1.5), (147.0, YB + 1.5))
for (x, y) in ((103.0, 83.0), (103.0, 117.0), (110.0, 83.0), (110.0, 117.0)):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(x, y)); v.SetDrill(FromMM(0.3)); v.SetWidth(FromMM(0.6))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nets["ANODE"])
    b.Add(v)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
print("saved", OUT, "vias", nv, "zones", len(b.Zones()))
for z in b.Zones():
    print(z.GetZoneName(), z.GetNetname(), b.GetLayerName(z.GetLayer()), "filled", z.IsFilled())
for fp in b.GetFootprints():
    print(fp.GetReference(), b.GetLayerName(fp.GetLayer()), pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y))
    for pad in fp.Pads():
        if pad.GetNumber():
            print("   pad", pad.GetNumber(), pad.GetNetname(), round(pcbnew.ToMM(pad.GetPosition().x), 3), round(pcbnew.ToMM(pad.GetPosition().y), 3), pad.GetLayerName())
