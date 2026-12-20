"""Build the KiTherm_20A_SMD_Diode board with KiCad 10's pcbnew.

Board: 50 x 40 mm, 2 layers, 1.6 mm FR-4, 2 oz (70 um) copper both sides.
D1 = Vishay 20TQ045S (20 A Schottky, D2PAK / TO-263-2): tab = cathode (pin 2),
pin 3 = anode, pin 1 = N/C (Vishay datasheet doc. 93955).
Run with KiCad's Python:  "C:\Program Files\KiCad\10.0\bin\python.exe" make_board.py
"""
import pcbnew
from pcbnew import VECTOR2I, FromMM

LIB = r"C:\Program Files\KiCad\10.0\share\kicad\footprints\Package_TO_SOT_SMD.pretty"
OUT = "diode_20a.kicad_pcb"
X0, Y0, W, H = 100.0, 80.0, 50.0, 40.0          # board origin and size (mm)
DX, DY = 118.0, 100.0                           # D1 footprint origin


def P(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


b = pcbnew.BOARD()
b.SetCopperLayerCount(2)
ds = b.GetDesignSettings()
ds.SetBoardThickness(FromMM(1.6))

# nets
nets = {}
for name in ("ANODE", "CATHODE"):
    n = pcbnew.NETINFO_ITEM(b, name)
    b.Add(n)
    nets[name] = n

# outline
corners = [(X0, Y0), (X0 + W, Y0), (X0 + W, Y0 + H), (X0, Y0 + H)]
for i in range(4):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*corners[i]))
    s.SetEnd(P(*corners[(i + 1) % 4]))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(FromMM(0.1))
    b.Add(s)

# diode
fp = pcbnew.FootprintLoad(LIB, "TO-263-2")
fp.SetReference("D1")
fp.SetValue("20TQ045S")
fp.SetPosition(P(DX, DY))
b.Add(fp)
for pad in fp.Pads():
    num = pad.GetNumber()
    if num == "2":
        pad.SetNet(nets["CATHODE"])
    elif num == "3":
        pad.SetNet(nets["ANODE"])
    # pin 1 is N/C on the 20TQ...S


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
# top: cathode pour from the tab to the right edge
zone("CATHODE", pcbnew.F_Cu, [(DX - 4.0, Y0 + M), (X0 + W - M, Y0 + M), (X0 + W - M, Y0 + H - M), (DX - 4.0, Y0 + H - M)], name="cathode_top")
# top: anode pour on the left, reaching the anode lead (pad 3 at x = DX-7.65)
zone("ANODE", pcbnew.F_Cu, [(X0 + M, Y0 + M), (DX - 5.0, Y0 + M), (DX - 5.0, Y0 + H - M), (X0 + M, Y0 + H - M)], name="anode_top")
# bottom: cathode plane over the whole board (reached by the thermal vias)
zone("CATHODE", pcbnew.B_Cu, [(X0 + M, Y0 + M), (X0 + W - M, Y0 + M), (X0 + W - M, Y0 + H - M), (X0 + M, Y0 + H - M)], name="cathode_bottom")

# thermal vias under the tab: tab pad spans x DX-3.2..DX+6.2, y DY-5.4..DY+5.4
tab_cx = DX + 1.5
vias = []
for i in range(6):
    for j in range(6):
        x = tab_cx - 3.75 + i * 1.5
        y = DY - 3.75 + j * 1.5
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(P(x, y))
        v.SetDrill(FromMM(0.3))
        v.SetWidth(FromMM(0.6))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(nets["CATHODE"])
        b.Add(v)
        vias.append((x, y))

# 2 oz copper on both outer layers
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
