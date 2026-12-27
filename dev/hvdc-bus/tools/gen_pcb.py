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
        ds.m_CopperEdgeClearance = mm(L.SLOT_CLR)   # divider slots; outer edge kept at EDGE_CLR by the pour outlines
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
        z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.SMOOTHING_FILLET)
        z.SetCornerRadius(mm(L.CU_FILLET))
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
        for i, (x, y) in enumerate(L.FIRTREE_HOLES):    # divider pegs: drilled, not routed
            fp = pcbnew.FootprintLoad(LIB, "NPTH_DividerPeg_3mm")
            fp.SetFPID(pcbnew.LIB_ID("HVDCBus", "NPTH_DividerPeg_3mm"))
            fp.SetReference(f"FT{i+1}")
            fp.SetValue("FT")
            fp.SetPosition(V(x, y))
            self.b.Add(fp)

    def slot(self, cx, cy, vert):
        """Routed oblong slot SLOT_W x SLOT_L on Edge.Cuts (two lines + two arcs)."""
        r, h = L.SLOT_W / 2, L.SLOT_L / 2 - L.SLOT_W / 2
        def P(u, v):          # u along the slot, v across it
            return V(cx + v, cy + u) if vert else V(cx + u, cy + v)
        for a, b in (((-h, -r), (h, -r)), ((-h, r), (h, r))):
            s = pcbnew.PCB_SHAPE(self.b)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(P(*a)); s.SetEnd(P(*b))
            s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); self.b.Add(s)
        for k in (1, -1):
            s = pcbnew.PCB_SHAPE(self.b)
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetArcGeometry(P(k * h, -r), P(k * (h + r), 0), P(k * h, r))
            s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); self.b.Add(s)


def add_logo(bd, cx, cy, size, layer=pcbnew.F_SilkS):
    """Sad-fumo line art (tools/fumo_art.py, shared with LVDC-BUS) as filled silkscreen
    polygons, size mm square, centred on (cx, cy)."""
    import cv2
    import fumo_art
    img = fumo_art.draw(8.0)
    _, img = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY)
    k = size / img.shape[0]
    cs, hier = cv2.findContours(img, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    hier = hier[0]

    def poly(c):
        c = cv2.approxPolyDP(c, 1.5, True)[:, 0, :]
        p = pcbnew.SHAPE_POLY_SET()
        p.NewOutline()
        for px, py in c:
            p.Append(mm(float(cx + px * k - size / 2)), mm(float(cy + py * k - size / 2)))
        return p

    for i, c in enumerate(cs):
        if hier[i][3] != -1 or cv2.contourArea(c) < 20:
            continue
        ps = poly(c)
        j = hier[i][2]
        while j != -1:
            if cv2.contourArea(cs[j]) > 20:
                ps.BooleanSubtract(poly(cs[j]), pcbnew.SHAPE_POLY_SET.PM_STRICTLY_SIMPLE)
            j = hier[j][0]
        ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_STRICTLY_SIMPLE)
        sh = pcbnew.PCB_SHAPE(bd.b, pcbnew.SHAPE_T_POLY)
        sh.SetPolyShape(ps)
        sh.SetFilled(True)
        sh.SetWidth(0)
        sh.SetLayer(layer)
        bd.b.Add(sh)


def build():
    bd = Board()
    bd.edge()
    comps = {c["ref"]: c for c in N.components()}
    W, H, e = L.BOARD_W, L.BOARD_H, L.EDGE_CLR

    bd.place(comps["J1"], L.IN_POS_X, L.IN_POS_Y, L.IN_ROT)
    bd.place(comps["J2"], L.IN_X, L.IN_NEG_Y, L.IN_ROT)
    for i, x in enumerate(L.CH_X):
        fx = L.FUSE_X[i]
        bd.place(comps[f"XT{2*i+1}"], fx, L.FUSE_BOT_Y)
        bd.place(comps[f"XT{2*i+2}"], fx, L.FUSE_TOP_Y)
        bd.place(comps[f"F{i+1}"], fx, L.FUSE_BOT_Y)
        bd.place(comps[f"J{2*i+3}"], x + L.OUT_PITCH / 2, L.OUT_Y, L.OUT_ROT)   # + (M5), right
        bd.place(comps[f"J{2*i+4}"], x - L.OUT_PITCH / 2, L.OUT_Y, L.OUT_ROT)   # - (M4), left
    for i, (x, y) in enumerate(L.HOLES):
        bd.place(comps[f"H{i+1}"], x, y)
        bd.keepout_circle(x, y, L.HOLE_KEEP_R)

    # Every net is poured identically on both layers and the nets never overlap in
    # plan (see layout.py), so no + / - pair is separated only by the laminate.
    def both(pts, net, prio, name):
        bd.zone(pts, net, F, prio, name + "_top")
        bd.zone(pts, net, B, prio, name + "_bot")

    both([(e, L.BUS_TOP), (L.BUS_X1, L.BUS_TOP), (L.BUS_X1, H - e), (e, H - e)],
         "HV_P", 1, "HV_P")
    for ch, x in zip(L.CH_NAMES, L.CH_X):
        o0, o1 = x + L.OUT_X[0], x + L.OUT_X[1]
        both([(o0, L.OUT_Y0), (o1, L.OUT_Y0), (o1, L.OUT_Y1), (o0, L.OUT_Y1)], f"OUT_{ch}", 2, f"OUT_{ch}")
    # HV-: the middle band with a tooth up to every - terminal
    pts = [(L.NEG_X0, L.NEG_BAND_Y1)]
    for x in L.CH_X:
        t0, t1 = x + L.NEG_TOOTH[0], x + L.NEG_TOOTH[1]
        pts += [(t0, L.NEG_TOOTH_Y0), (t1, L.NEG_TOOTH_Y0), (t1, L.NEG_BAND_Y0)]
    pts[-1] = (pts[-1][0], L.NEG_BAND_Y1)          # band ends at channel D's tooth
    both(pts, "HV_N", 0, "HV_N")

    # Silk
    for i, (ch, x) in enumerate(zip(L.CH_NAMES, L.CH_X)):
        name, duty, fuse = N.CHANNELS[ch]
        bd.silk(x + L.OUT_PITCH / 2, L.OUT_Y - 11.65, "+", 2.0)
        bd.silk(x - L.OUT_PITCH / 2, L.OUT_Y - 11.65, "-", 2.0)
        # fuse label above its channel's output terminals
        fx = x + {0: 6.5, 3: -2.5}.get(i, 0.3)   # A and D: clear of the top perimeter holes
        bd.silk(fx, 3.4, f"F{i+1}  {ch}: {name}", 1.3)
        bd.silk(fx, 5.5, fuse, 1.0, bold=False)
    bd.silk(L.IN_POS_X - 9.0, L.IN_POS_Y - 3.0, "HV+ IN", 1.5, rot=90)   # edge side, clear of the perimeter hole
    bd.silk(L.IN_X - 9.0, L.IN_NEG_Y, "HV- IN", 1.5, rot=90)
    # Main block in the middle of the board, between fuses B and C above the centre
    # screw: name, revision, sad fumo (fumo_art.py, shared with LVDC-BUS), warning.
    mx = L.CENTER_HOLE[0]            # between the divider's B and C channel walls
    y0 = L.FUSE_TOP_Y + 4.5          # clear of the divider's centre screw tube
    bd.silk(mx, y0, L.BOARD_NAME, 1.8)
    bd.silk(mx, y0 + 2.8, L.BOARD_REV, 1.3)
    add_logo(bd, mx, y0 + 8.0, 8.0)
    bd.silk(mx, y0 + 14.2, "DANGER", 1.4)
    bd.silk(mx, y0 + 16.2, "HIGH VOLTAGE", 1.15)
    bd.silk(mx, y0 + 18.2, "500 V DC", 1.4)
    bd.silk(mx, y0 + 20.0, "M5 2.5 N*m", 0.9, bold=False)
    bd.silk(mx, y0 + 21.4, "M4 2.8 N*m", 0.9, bold=False)
    bd.silk(L.CENTER_HOLE[0], L.IN_NEG_Y - 4.0, f"{L.BOARD_NAME}  {L.BOARD_REV}", 2.0, pcbnew.B_SilkS)
    bd.silk(L.CENTER_HOLE[0], L.IN_NEG_Y - 0.5, "HV+ / HV- never overlap", 1.2, pcbnew.B_SilkS, bold=False)
    return bd


def _shp(ps):
    """KiCad SHAPE_POLY_SET -> shapely (mm, board coordinates)"""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    out = []
    for i in range(ps.OutlineCount()):
        ring = lambda c: [(c.CPoint(k).x / 1e6, c.CPoint(k).y / 1e6) for k in range(c.PointCount())]
        out.append(Polygon(ring(ps.Outline(i)), [ring(ps.Hole(i, j)) for j in range(ps.HoleCount(i))]))
    return unary_union(out)


def add_thermal_vias(b):
    """Stitching / heat-transfer vias between the top and bottom copper of every pour,
    per Shawn 2026-12-26: 0.3 mm drill on a 3 mm grid (0.6 pad, tented). A via goes
    where both layers' fill of its net cover it with VIA_EDGE to spare and it keeps
    VIA_PAD_CLR from every pad. Returns the count per net."""
    from shapely.geometry import Point, box
    from shapely.ops import unary_union
    pads = unary_union([box(*(v / 1e6 for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())))
                        for fp in b.GetFootprints() for p in fp.Pads() for bb in [p.GetBoundingBox()]])
    pads = pads.buffer(L.VIA_PAD_CLR)
    count = {}
    nets = {}
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue
        n = z.GetNetname()
        e = nets.setdefault(n, [z.GetNetCode(), {F: [], B: []}])
        for lay in (F, B):
            if z.IsOnLayer(lay):
                e[1][lay].append(_shp(z.GetFilledPolysList(lay)))
    r = L.VIA_PAD / 2 + L.VIA_EDGE
    for n, (code, lay) in nets.items():
        both_ = unary_union(lay[F]).intersection(unary_union(lay[B]))
        ok = both_.buffer(-r).difference(pads)
        x0, y0, x1, y1 = ok.bounds if not ok.is_empty else (0, 0, -1, -1)
        g = L.VIA_PITCH
        i0, j0 = int(x0 // g), int(y0 // g)
        for i in range(i0, int(x1 // g) + 2):
            for j in range(j0, int(y1 // g) + 2):
                x, y = i * g + g / 2, j * g + g / 2
                if ok.contains(Point(x, y)):
                    v = pcbnew.PCB_VIA(b)
                    v.SetPosition(V(x, y))
                    v.SetDrill(mm(L.VIA_DRILL))
                    v.SetWidth(mm(L.VIA_PAD))
                    v.SetNetCode(code)
                    b.Add(v)
                    count[n] = count.get(n, 0) + 1
    return count


def main():
    bd = build()
    pcbnew.SaveBoard(OUT, bd.b)
    b = pcbnew.LoadBoard(OUT)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    nv = add_thermal_vias(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    print("thermal vias:", sum(nv.values()), nv)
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
