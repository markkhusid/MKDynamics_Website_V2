"""Build the KiTherm_STPSC10H065B_DPAK_6A board with KiCad 10's pcbnew.

Same board as KiTherm_20A_SMD_Diode (50 x 40 mm, 2 layers, 1.6 mm FR-4, 2 oz copper),
with D1 = ST STPSC10H065B-TR (650 V, 10 A SiC Schottky, DPAK / TO-252-2):
tab = cathode (pin 2), pin 3 = anode, pin 1 = N/C (ST datasheet DS9226 rev 8, cover pinout).
Footprint origin at the same place as the D2PAK (118, 100).
Pours keep the original offsets from the tab and anode-pad edges; the 6x6 via grid
is scaled in proportion to the DPAK tab pad (x by 6.4/9.4, y by 5.8/10.8).
Run with KiCad's Python:  "C:\Program Files\KiCad\10.0\bin\python.exe" make_board.py
"""
import pcbnew
from pcbnew import VECTOR2I, FromMM

LIB = r"C:\Program Files\KiCad\10.0\share\kicad\footprints\Package_TO_SOT_SMD.pretty"
OUT = "stpsc10h065b_dpak.kicad_pcb"
X0, Y0, W, H = 100.0, 80.0, 50.0, 40.0          # board origin and size (mm), same as original
DX, DY = 118.0, 100.0                           # D1 footprint origin, same as original


def P(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


b = pcbnew.BOARD()
b.SetCopperLayerCount(2)
ds = b.GetDesignSettings()
ds.SetBoardThickness(FromMM(1.6))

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

fp = pcbnew.FootprintLoad(LIB, "TO-252-2")
fp.SetReference("D1")
fp.SetValue("STPSC10H065B-TR")
fp.SetPosition(P(DX, DY))
b.Add(fp)
for pad in fp.Pads():
    num = pad.GetNumber()
    if num == "2":
        pad.SetNet(nets["CATHODE"])
    elif num == "3":
        pad.SetNet(nets["ANODE"])
    # pin 1 is N/C on the STPSC10H065B DPAK

# pad geometry from the library footprints (local coordinates, mm)
# original TO-263-2: tab pad 2 at (1.5, 0) size 9.4 x 10.8; anode pad 3 at (-7.65, 2.54) size 4.6 x 1.1
# DPAK TO-252-2:     tab pad 2 at (1.26, 0) size 6.4 x 5.8; anode pad 3 at (-5.04, 2.28) size 2.2 x 1.2
o_tab_left = 1.5 - 9.4 / 2            # -3.2
o_anode_right = -7.65 + 4.6 / 2       # -5.35
cath_off = (DX - 4.0) - (DX + o_tab_left)        # original cathode pour left edge minus tab left edge = -0.8
anode_off = (DX - 5.0) - (DX + o_anode_right)    # original anode pour right edge minus anode pad right edge = +0.35
n_tab_left = DX + 1.26 - 6.4 / 2
n_anode_right = DX - 5.04 + 2.2 / 2
cath_left = n_tab_left + cath_off
anode_right = n_anode_right + anode_off
print("cathode pour left", round(cath_left, 3), "anode pour right", round(anode_right, 3))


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
zone("CATHODE", pcbnew.F_Cu, [(cath_left, Y0 + M), (X0 + W - M, Y0 + M), (X0 + W - M, Y0 + H - M), (cath_left, Y0 + H - M)], name="cathode_top")
zone("ANODE", pcbnew.F_Cu, [(X0 + M, Y0 + M), (anode_right, Y0 + M), (anode_right, Y0 + H - M), (X0 + M, Y0 + H - M)], name="anode_top")
zone("CATHODE", pcbnew.B_Cu, [(X0 + M, Y0 + M), (X0 + W - M, Y0 + M), (X0 + W - M, Y0 + H - M), (X0 + M, Y0 + H - M)], name="cathode_bottom")

# thermal vias: original 6x6 grid, pitch 1.5, centred on tab centre (DX+1.5, DY);
# scaled in proportion to the tab pad size so the relative via positions inside the tab stay the same.
tab_cx = DX + 1.26
sx = 6.4 / 9.4
sy = 5.8 / 10.8
half_x = 3.75 * sx
half_y = 3.75 * sy
px = 2 * half_x / 5
py = 2 * half_y / 5
print("via pitch x", round(px, 4), "y", round(py, 4), "half span", round(half_x, 4), round(half_y, 4))
vias = []
for i in range(6):
    for j in range(6):
        x = tab_cx - half_x + i * px
        y = DY - half_y + j * py
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(P(x, y))
        v.SetDrill(FromMM(0.3))
        v.SetWidth(FromMM(0.6))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(nets["CATHODE"])
        b.Add(v)
        vias.append((x, y))

try:
    st = b.GetStackupOrDefault() if hasattr(b, "GetStackupOrDefault") else b.GetDesignSettings().GetStackupDescriptor()
    for it in st.GetList():
        if it.GetLayerName() in ("F.Cu", "B.Cu") or it.GetBrdLayerId() in (pcbnew.F_Cu, pcbnew.B_Cu):
            it.SetThickness(FromMM(0.070))
    print("stackup set via", type(st).__name__)
except Exception as e:
    print("stackup not changed:", e)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
print("saved", OUT, "vias", len(vias), "zones", len(b.Zones()))
for z in b.Zones():
    print(z.GetZoneName(), z.GetNetname(), b.GetLayerName(z.GetLayer()), "filled", z.IsFilled())
for pad in fp.Pads():
    print("pad", pad.GetNumber(), pad.GetNetname(), pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y))

