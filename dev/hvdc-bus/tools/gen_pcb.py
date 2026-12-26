"""Place parts, pour the HV zones, add silk, and run DRC.

Run gen_footprints.py first. Writes kicad/hvdc_bus.kicad_pcb and
kicad/drc_report.txt. Needs the KiCad 7+ pcbnew Python module.
"""
import math
import os
import re
import pcbnew
import layout as L
import netlist as N

HERE = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.normpath(os.path.join(HERE, "..", "kicad"))
LIB = os.path.join(KDIR, "HVDCBus.pretty")
OUT = os.path.join(KDIR, "hvdc_bus.kicad_pcb")
F, B = pcbnew.F_Cu, pcbnew.B_Cu


def mm(v):
    return pcbnew.FromMM(v)


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


class Board:
    def __init__(self):
        self.b = pcbnew.BOARD()
        self.b.SetCopperLayerCount(L.CU_LAYERS)
        ds = self.b.GetDesignSettings()
        ds.SetBoardThickness(mm(L.BOARD_T))
        ds.m_CopperEdgeClearance = mm(L.EDGE_CLR)
        ds.m_HoleClearance = mm(0.3)
        ds.m_HoleToHoleMin = mm(0.5)
        ds.m_MinClearance = mm(0.3)
        nc = ds.m_NetSettings.m_DefaultNetClass
        nc.SetClearance(mm(L.HV_CLR))
        nc.SetTrackWidth(mm(2.0))
        self.nets = {}

    def net(self, name):
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(n)
            self.nets[name] = n
        return self.nets[name]

    def place(self, comp, x, y, rot=0):
        name = comp["footprint"].split(":")[1]
        fp = pcbnew.FootprintLoad(LIB, name)
        fp.SetFPID(pcbnew.LIB_ID("HVDCBus", name))
        fp.SetReference(comp["ref"])
        fp.SetValue(comp["value"])
        fp.SetPosition(V(x, y))
        fp.SetOrientationDegrees(rot)
        for p in fp.Pads():
            num = p.GetNumber()
            if num in comp["pins"]:
                p.SetNet(self.net(comp["pins"][num]))
                p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        if comp.get("lcsc"):
            fp.SetField("LCSC", comp["lcsc"]) if hasattr(fp, "SetField") else None
        self.b.Add(fp)
        return fp

    def zone(self, pts, net, layer, priority=0, name=""):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer)
        z.SetNet(self.net(net))
        z.SetZoneName(name or net)
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(mm(L.HV_CLR))
        z.SetMinThickness(mm(0.5))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in pts:
            ol.Append(mm(x), mm(y))
        self.b.Add(z)
        return z

    def keepout_circle(self, cx, cy, r):
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        ls.AddLayer(F)
        ls.AddLayer(B)
        z.SetLayerSet(ls)
        ol = z.Outline()
        ol.NewOutline()
        for i in range(48):
            a = 2 * math.pi * i / 48
            ol.Append(mm(cx + r * math.cos(a)), mm(cy + r * math.sin(a)))
        self.b.Add(z)

    def silk(self, x, y, s, size=1.5, layer=pcbnew.F_SilkS, bold=True, rot=0):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetPosition(V(x, y))
        t.SetLayer(layer)
        t.SetTextSize(V(size, size))
        t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
        if rot:
            t.SetTextAngleDegrees(rot)
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        self.b.Add(t)

    def silk_rect(self, x0, y0, x1, y1, w=0.25):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            s = pcbnew.PCB_SHAPE(self.b)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(V(*a))
            s.SetEnd(V(*b))
            s.SetLayer(pcbnew.F_SilkS)
            s.SetWidth(mm(w))
            self.b.Add(s)

    def edge(self):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(V(0, 0))
        s.SetEnd(V(L.BOARD_W, L.BOARD_H))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        self.b.Add(s)


def build():
    bd = Board()
    bd.edge()
    comps = {c["ref"]: c for c in N.components()}
    W, H, e = L.BOARD_W, L.BOARD_H, L.EDGE_CLR

    bd.place(comps["J1"], L.IN_X, L.IN_POS_Y)
    bd.place(comps["J2"], L.IN_X, L.IN_NEG_Y)
    for i, x in enumerate(L.CH_X):
        bd.place(comps[f"XT{2*i+1}"], x, L.FUSE_BOT_Y)
        bd.place(comps[f"XT{2*i+2}"], x, L.FUSE_TOP_Y)
        bd.place(comps[f"F{i+1}"], x, L.FUSE_BOT_Y)
        bd.place(comps[f"J{2*i+3}"], x - L.OUT_PITCH / 2, L.OUT_Y)
        bd.place(comps[f"J{2*i+4}"], x + L.OUT_PITCH / 2, L.OUT_Y)
    for i, (x, y) in enumerate(L.HOLES):
        bd.place(comps[f"H{i+1}"], x, y)
        bd.keepout_circle(x, y, L.HOLE_KEEP_R)

    # HV+ bus: bottom band on both layers, from the input terminal to every fuse.
    bus = [(e, L.BUS_Y0), (W - e, L.BUS_Y0), (W - e, H - e), (e, H - e)]
    bd.zone(bus, "HV_P", F, 1, "HV_P_top")
    bd.zone(bus, "HV_P", B, 1, "HV_P_bot")
    # Fused outputs: top layer from the output-side fuse terminal up to the + pad.
    for ch, x in zip(L.CH_NAMES, L.CH_X):
        x0, x1 = max(e, x - L.OUT_HALF), min(W - e, x + L.OUT_HALF)
        bd.zone([(x0, e), (x1, e), (x1, L.OUT_Y1), (x0, L.OUT_Y1)], f"OUT_{ch}", F, 2, f"OUT_{ch}")
    # HV- return: bottom layer over the whole upper area (input terminal to every - pad),
    # plus a top-layer strip at the input terminal. It never runs under the HV+ bus.
    bd.zone([(e, e), (W - e, e), (W - e, L.RET_Y1), (e, L.RET_Y1)], "HV_N", B, 0, "HV_N_bot")
    bd.zone([(e, e + 12), (L.NEG_STRIP_X1, e + 12), (L.NEG_STRIP_X1, L.RET_Y1), (e, L.RET_Y1)],
            "HV_N", F, 0, "HV_N_top")

    # Silk
    for i, (ch, x) in enumerate(zip(L.CH_NAMES, L.CH_X)):
        name, duty, fuse = N.CHANNELS[ch]
        bd.silk(x, L.OUT_Y + 9.0, ch, 4.0)
        bd.silk(x, L.OUT_Y + 13.5, name, 1.3, bold=False)
        bd.silk(x - L.OUT_PITCH / 2, L.OUT_Y - 7.5, "+ M5", 1.8)
        bd.silk(x + L.OUT_PITCH / 2, L.OUT_Y - 7.5, "- M4", 1.8)
        bd.silk(x + 9.5, (L.FUSE_TOP_Y + L.FUSE_BOT_Y) / 2, f"F{i+1}", 1.6, rot=90)
        bd.silk(x - 9.5, (L.FUSE_TOP_Y + L.FUSE_BOT_Y) / 2, fuse.split(".")[0], 1.1, bold=False, rot=90)
    bd.silk(L.IN_X, L.IN_POS_Y - 8.0, "HV+ IN", 1.8)
    bd.silk(L.IN_X, L.IN_NEG_Y + 8.0, "HV- IN", 1.8)
    bd.silk(L.IN_X, L.IN_POS_Y + 8.0, "M5 2.8 N*m", 1.0, bold=False)
    bd.silk(W / 2, H - 9.0, "DANGER  HIGH VOLTAGE  1000 V DC", 2.2)
    bd.silk(W / 2, H - 5.5, "HVDC-BUS v0.1   fuse screws M4 2.8 N*m", 1.2, bold=False)
    bd.silk(W / 2, 72.0, "HVDC-BUS v0.1", 2.0, pcbnew.B_SilkS)
    bd.silk(W / 2, 76.0, "HV- return (bottom)", 1.2, pcbnew.B_SilkS, bold=False)
    return bd


def main():
    bd = build()
    pcbnew.SaveBoard(OUT, bd.b)
    b = pcbnew.LoadBoard(OUT)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.GetDesignSettings().SetAuxOrigin(V(0, L.BOARD_H))
    pcbnew.SaveBoard(OUT, b)
    with open(os.path.join(KDIR, "fp-lib-table"), "w") as fh:
        fh.write('(fp_lib_table\n  (lib (name "HVDCBus")(type "KiCad")(uri "${KIPRJMOD}/HVDCBus.pretty")(options "")(descr "HVDC-Bus parts"))\n)\n')
    rpt = os.path.join(KDIR, "drc_report.txt")
    pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open(rpt).read()
    print("pcb ->", OUT)
    for m in re.findall(r"\*\* Found .*", txt):
        print(m)


if __name__ == "__main__":
    main()
