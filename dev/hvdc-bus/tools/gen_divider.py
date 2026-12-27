"""Snap-in barrier divider for the HVDC-Bus board -> mech/.

Barrier-strip style (Shawn 2026-12-26, after rejecting a closed shroud): an open-top
frame of 2 mm fins standing between metal parts of different potential, like the
barriers on a ring-terminal strip. Every screw stays reachable with the divider
fitted; it stops a tool, lug or loose debris from bridging two potentials. Touch
protection (IP2X) comes from the outer IP67 enclosure the PCBA + cover sit in.

Exposed metal, by potential:
  HV-    : J2, the four - (M4) output terminals
  HV+    : J1, the four bus-side fuse terminals
  OUT_x  : channel x's + (M5) output terminal and its output-side fuse terminal
           (same net, so no barrier between them)
  chassis: the five M4 mounting screws

Fins (all FIN_H tall):
  output row : between every - / + pair, from the top rail down past the terminals,
               and an end fin outboard of A- and D+
  - pocket   : under every - terminal (except A's) a short cross fin closes the pocket
  fuses      : two walls between every pair of fuses, so each fuse runs in its own
               channel, closed at the bottom by a full-height bottom rail: a dropped
               fuse screw can't leave it (B / C walls merge with the centre screw tube)
  left strip : J2 / J1 cross fin; a fin between the input terminals and fuse A
  right end  : a fin outboard of fuse D
  corners    : a tall arc between each corner screw (chassis) and the terminals
Tying it into one stiff part (Shawn 2026-12-26):
  base web   : a 1.5 mm plate lying on the board face over the whole frame, cut out
               round every terminal, fuse terminal, the centre screw and the centre
               silk block (the HV warning stays visible)
  edge rail  : 3 mm tall round the edge; the top rail sits just above the output
               terminals, with the + / - marks above it; the left rail runs inboard
               of the HV IN labels
  fuse ribs  : five, 8 mm apart, 6 mm tall across all four + cells under the fuse bodies,
               full height across the - channels and the right-hand strip;
               it also blocks most of the window under each fuse body

Fixing: split snap pegs into the board's 3 mm NPTH divider holes, one per hole; a
fin that runs beside a hole gets a boss over it.

Coordinates: KiCad 3D-model axes (x right, y up = -board y, z up from the board's
top face), so the STEP drops on the board at the origin.
"""
import math
import os

import cadquery as cq
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
MECH = os.path.join(HERE, "..", "mech")

T = 2.0                    # nominal wall thickness (at mid height)
DRAFT = 3.0                # deg, every moulded side wall (Shawn 2026-12-26)
FIN_H = 20.0               # over the board: lug + screw head ~13 on the output terminals,
                           # Littelfuse end caps 17.7, Mersen body top 20.3 (ceramic)
RAIL_H = 3.0               # edge rail, under the cables leaving the output terminals
X0, Y0 = L.DIV_RAIL_X0, L.DIV_RAIL_Y0         # rail centrelines: left inboard of the HV IN labels (x <= 3.8,
X1, Y1 = L.BOARD_W - 3.5, L.BOARD_H - 3.5   # J1/J2 bodies from 7.4); top just above the
                           # output terminals (pads from 13.5), the + / - marks above it
WEB_T = 1.5                # base web lying on the board face (stiffness, board protection)
WEB_CLR = 0.5              # web cut-out clearance round pads and bodies
RIB_H = 6.0                # cross ribs under the fuse bodies (Littelfuse body / caps bottom ~6.6)
RIB_YS = [((L.FUSE_TOP_Y + L.FUSE_BOT_Y) / 2) + k * 8.0 for k in (-2, -1, 0, 1, 2)]   # under the 37.9 body
CORNER_R = L.WASHER_D / 2 + 0.5 + T / 2 + FIN_H / 2 * math.tan(math.radians(DRAFT))   # arc centreline round a corner screw: base face 0.5 off the washer
POCKET_Y = 27.6            # cross fin under the - terminals: pads end 26.7, fuse tabs start 28.5
FUSE_MID = (L.FUSE_TOP_Y + L.FUSE_BOT_Y) / 2
J_WALL_Y = (L.NEG_BAND_Y1 + L.BUS_TOP) / 2   # between J2 (HV-) and J1 (HV+)
CTR_R = (L.WASHER_D / 2 + 0.5, L.WASHER_D / 2 + 0.5 + T)   # centre screw tube (5.0 / 7.0)

PEG_D, PEG_BARB, PEG_SLOT = 2.8, 3.5, 0.9   # 3.0 hole: shank, barb, split
BOSS_R, BOSS_H = 2.5, RAIL_H


def by(y):
    """board y (down) -> model y (up)"""
    return -y


def plan():
    """2D plan in board coordinates -> (tall fins, low rail) as shapely areas"""
    outline = box(X0, Y0, X1, Y1)
    for hx, hy in L.HOLES[:4]:
        outline = outline.difference(Point(hx, hy).buffer(CORNER_R, 64))
    rail = outline.exterior.buffer(T / 2, join_style=2)
    fins = []
    xa, xd = L.CH_X[0], L.CH_X[-1]
    # output row: between - and + of each channel, and between channels
    for x in L.CH_X:
        fins.append([(x + 0.3, Y0), (x + 0.3, POCKET_Y)])
    for xl, xr in zip(L.CH_X, L.CH_X[1:]):
        # - pocket closed underneath, then two walls down to the bottom rail: every fuse
        # runs in its own channel, so a dropped fuse screw stays there (Shawn 2026-12-26).
        # Walls step 1 mm out past the fuse tabs.
        fins.append([(xl + 15.7, Y0), (xl + 15.7, POCKET_Y), (xr + 0.3, POCKET_Y)])
        fins.append([(xl + 15.7, POCKET_Y), (xl + 16.7, POCKET_Y + 1.0), (xl + 16.7, Y1)])
        fins.append([(xr + 0.3, POCKET_Y), (xr - 0.7, POCKET_Y + 1.0), (xr - 0.7, Y1)])
    # left strip: A's output fin carries on down between J1/J2 and fuse A (1 mm in:
    # clear of the tab), cross fin between J2 and J1, end fin left of A-
    fins.append([(xa + 0.3, POCKET_Y), (xa - 0.7, POCKET_Y + 1.0), (xa - 0.7, Y1)])
    fins.append([(X0, J_WALL_Y), (xa - 0.7, J_WALL_Y)])
    fins.append([(X0, Y0), (X0, POCKET_Y)])
    # right end: fin right of D+, stepped out past fuse D's tab
    fins.append([(xd + 15.7, Y0), (xd + 15.7, POCKET_Y), (xd + 16.7, POCKET_Y + 1.0), (xd + 16.7, Y1)])
    fin = unary_union([LineString(f).buffer(T / 2, cap_style=2, join_style=2) for f in fins])
    # tall arcs round the corner screws (part of the rail outline near each corner)
    arcs = unary_union([Point(hx, hy).buffer(CORNER_R + T / 2 + 0.01, 64) for hx, hy in L.HOLES[:4]])
    bottom = box(X0 - T, Y1 - T, X1 + T, Y1 + T).intersection(rail)            # bottom rail, full height:
    fin = unary_union([fin, rail.intersection(arcs), bottom])                  # closes the fuse channels
    cx, cy = L.CENTER_HOLE
    tube = Point(cx, cy).buffer(CTR_R[1], 64)
    fin = unary_union([fin, tube]).difference(Point(cx, cy).buffer(CTR_R[0] + FIN_H / 2 * math.tan(math.radians(DRAFT)), 64))
    fin = fin.intersection(outline.buffer(T / 2, join_style=2))
    # the same fins as simple pieces (one per straight run, square ends overlapping at
    # the joints): a drafted extrusion of the whole network fails in the CAD kernel
    pieces = [LineString([p, q]).buffer(T / 2, cap_style=3, join_style=2) for f in fins for p, q in zip(f, f[1:])]
    pieces += list(getattr(rail.intersection(arcs), "geoms", [rail.intersection(arcs)]))
    pieces += [bottom, tube.difference(Point(cx, cy).buffer(CTR_R[0] + FIN_H / 2 * math.tan(math.radians(DRAFT)), 64))]
    pieces = [p.intersection(outline.buffer(T / 2, join_style=2)) for p in pieces]
    # stubs out to the two top perimeter holes (low)
    stubs = [LineString([(hx, hy), (hx, Y0)]).buffer(T / 2, cap_style=2) for hx, hy in L.FIRTREE_HOLES if hy < Y0]
    rail = unary_union([rail] + stubs)
    # cross rib under the fuse bodies, mid fuse, from the fin left of fuse A to the one right of D
    # (more of them, Shawn 2026-12-26): RIB_H under the fuse bodies at every RIB_YS, across
    # the whole fuse field; full height in the - channels between fuses and the right-hand
    # strip, where there is no metal. The B / C channel keeps its silk window clear.
    rib = unary_union([LineString([(L.CH_X[0] - 0.7, y), (L.CH_X[-1] + 16.7, y)]).buffer(T / 2, cap_style=2)
                       for y in RIB_YS])
    rib = rib.difference(box(cx - 6.0, L.FUSE_TOP_Y + 3.0, cx + 6.0, FUSE_MID - T / 2 - 0.1))
    rib = rib.difference(Point(cx, cy).buffer(CTR_R[0] + 0.5, 64))      # keep the centre screw bore clear
    for xl, xr in zip(L.CH_X, L.CH_X[1:]):
        if abs((xl + xr) / 2 + L.FUSE_DX - cx) < 1:
            continue
        pieces += [LineString([(xl + 16.7, y), (xr - 0.7, y)]).buffer(T / 2, cap_style=3) for y in RIB_YS]
    pieces += [LineString([(L.CH_X[-1] + 16.7, y), (X1, y)]).buffer(T / 2, cap_style=3) for y in RIB_YS]
    # base web: the whole frame area less the parts' footprints, the centre screw and the
    # centre silk block (warning stays visible)
    web = outline.buffer(T / 2, join_style=2)
    cut = []
    def rect(cx, cy, w, h):
        cut.append(box(cx - w / 2 - WEB_CLR, cy - h / 2 - WEB_CLR, cx + w / 2 + WEB_CLR, cy + h / 2 + WEB_CLR))
    m5 = (max(L.M5_BODY[1], 2 * L.OUT_HX["M5"]), max(L.M5_BODY[0], 2 * L.OUT_HY["M5"]))   # turned 90
    m4 = (max(L.M4_BODY[1], 2 * L.OUT_HX["M4"]), max(L.M4_BODY[0], 2 * L.OUT_HY["M4"]))
    for x in L.CH_X:
        rect(x - L.OUT_PITCH / 2, L.OUT_Y, *m4)
        rect(x + L.OUT_PITCH / 2, L.OUT_Y, *m5)
    for y in (L.IN_NEG_Y, L.IN_POS_Y):
        rect(L.IN_X, y, *m5)
    fz = (max(L.M4_BODY[0], L.M4_LEG_DX + L.M4_PAD[0]), max(L.M4_BODY[1], L.M4_LEG_DY + L.M4_PAD[1]))
    for fx in L.FUSE_X:
        for fy in (L.FUSE_TOP_Y, L.FUSE_BOT_Y):
            rect(fx, fy, *fz)
    cx, cy = L.CENTER_HOLE
    cut.append(Point(cx, cy).buffer(CTR_R[0], 64))
    cut.append(box(cx - 6.0, L.FUSE_TOP_Y + 3.0, cx + 6.0, L.FUSE_TOP_Y + 27.0))   # centre silk window
    web = web.difference(unary_union(cut))
    bosses = [(hx, hy) for hx, hy in L.FIRTREE_HOLES
              if not unary_union([fin, rail]).buffer(-0.01).contains(Point(hx, hy).buffer(L.FIRTREE_D / 2 - 0.05))]
    return fin, pieces, rail, rib, web, bosses


def poly_solid(poly, z0, h, draft=True):
    """extrude a shapely polygon (with holes) from z0, in model axes, with DRAFT on every
    side wall (material thins upward: the mould opens along z). The polygon is the
    section at mid height, so a 2 mm wall stays 2 mm nominal. The kernel's drafted
    prism is fussy about tiny edges, so the outline is cleaned harder on a retry."""
    k = math.tan(math.radians(DRAFT)) if draft else 0.0
    err = None
    for o, tol in ((0.3, 0.02), (0.3, 0.1), (0.6, 0.25), (0.6, 0.5)):
        try:
            return _poly_solid(poly.buffer(-o, join_style=2).buffer(o, join_style=2).simplify(tol), z0, h, k)
        except Exception as e:
            err = e
    raise err


def _poly_solid(poly, z0, h, k):
    base = poly.buffer(h / 2 * k, join_style=2, mitre_limit=10) if k else poly
    polys = [base] if base.geom_type == "Polygon" else list(base.geoms)
    out = None
    for p in polys:
        ext = [(x, by(y)) for x, y in p.exterior.coords[:-1]]
        s = cq.Workplane("XY").polyline(ext).close().extrude(h, taper=DRAFT if k else 0)
        for r in p.interiors:
            s = s.cut(cq.Workplane("XY").polyline([(x, by(y)) for x, y in r.coords[:-1]]).close()
                      .extrude(h, taper=-DRAFT if k else 0))
        s = s.translate((0, 0, z0))
        out = s if out is None else out.union(s)
    return out


def peg(x, y):
    """split snap peg under the board face (z < 0): shank through the 1.6 laminate,
    barb 0.35 proud per side below it, lead-in cone, split for spring"""
    t = L.BOARD_T
    shank = cq.Workplane("XY").circle(PEG_D / 2).extrude(-(t + 0.15), taper=DRAFT)   # 3 deg, thins toward the barb
    barb = (cq.Workplane("XY").workplane(offset=-(t + 0.15)).circle(PEG_BARB / 2)
            .workplane(offset=-1.8).circle(2.2 / 2).loft())
    p = shank.union(barb)
    p = p.cut(cq.Workplane("XY").box(PEG_SLOT, 5, 4.0, centered=(True, True, False)).translate((0, 0, -4.0)))
    return p.translate((x, by(y), 0))


def build():
    fin, pieces, rail, rib, web, bosses = plan()
    body = poly_solid(rail, 0, RAIL_H)
    for p in pieces:
        for q in getattr(p, "geoms", [p]):
            if q.area > 0.5:
                body = body.union(poly_solid(q, 0, FIN_H))
    body = body.union(poly_solid(rib, 0, RIB_H)).union(poly_solid(web, 0, WEB_T))
    for hx, hy in bosses:
        body = body.union(poly_solid(Point(hx, hy).buffer(BOSS_R, 32), 0, BOSS_H))
    # relief where a wall meets a fuse end tab (the bottom-right corner arc at D's bus tab):
    # a pocket open to the top, drafted, so no undercut; the tab edge closes the gap
    for fx in L.FUSE_X:
        for fy in (L.FUSE_TOP_Y, L.FUSE_BOT_Y):
            w, hh = L.FUSE_TAB_W + 0.6, L.FUSE_L - L.FUSE_PITCH + 0.6
            body = body.cut(cq.Workplane("XY").rect(w, hh).extrude(FIN_H, taper=-DRAFT).translate((fx, by(fy), 5.9)))
    for hx, hy in L.FIRTREE_HOLES:
        body = body.union(peg(hx, hy))
    return body


def interference(body):
    """volume of the divider inside the parts' keep-out envelopes (should be 0)"""
    env = []
    def blk(cx, cy, w, h, z0, z1):
        env.append(cq.Workplane("XY").box(w, h, z1 - z0, centered=(True, True, False)).translate((cx, by(cy), z0)))
    for x in L.CH_X:
        blk(x - L.OUT_PITCH / 2, L.OUT_Y, L.M4_BODY[1] + 0.6, L.M4_BODY[0] + 0.6, 0.01, 14)   # turned 90
        blk(x + L.OUT_PITCH / 2, L.OUT_Y, L.M5_BODY[1] + 0.6, L.M5_BODY[0] + 0.6, 0.01, 14)
    for fx in L.FUSE_X:
        for fy in (L.FUSE_TOP_Y, L.FUSE_BOT_Y):
            blk(fx, fy, L.M4_BODY[0] + 0.6, L.M4_BODY[1] + 0.6, 0.01, 12)
        for fy in (L.FUSE_TOP_Y, L.FUSE_BOT_Y):                                                    # end tabs
            blk(fx, fy, L.FUSE_TAB_W + 0.6, 2 * ((L.FUSE_L - L.FUSE_PITCH) / 2 + 0.3), 6.0, 8.0)
        env.append(cq.Workplane("XZ").circle(5.155 + 0.3).extrude(20.5, both=True)                  # body (Mersen height)
                   .translate((fx, by((L.FUSE_TOP_Y + L.FUSE_BOT_Y) / 2), 20.3 - 5.155)))
    for y in (L.IN_NEG_Y, L.IN_POS_Y):
        blk(L.IN_X, y, L.M5_BODY[1] + 0.6, L.M5_BODY[0] + 0.6, 0.01, 14)
    # screw washers: sampled (the boolean check is unreliable against the centre tube bore)
    import math
    solid = body.val()
    for hx, hy in L.HOLES:
        n = sum(solid.isInside(cq.Vector(hx + r * math.cos(a), by(hy) + r * math.sin(a), z))
                for r in (0, 2.25, L.WASHER_D / 2) for a in [k * math.pi / 8 for k in range(16)] for z in (0.5, 3, 5.5))
        if n:
            print(f"  hit: {n} sample points inside the washer at screw ({hx:.1f}, {hy:.1f})")
    v = 0.0
    for i, e in enumerate(env):
        hit = e.val().Volume() - sum(s.Volume() for s in e.cut(body).solids().vals())
        if hit > 1e-2:
            bb = e.val().BoundingBox()
            print(f"  hit {hit:.2f} mm3 in part envelope x {bb.xmin:.1f}..{bb.xmax:.1f} y {-bb.ymax:.1f}..{-bb.ymin:.1f}")
            v += hit
    return v


def main():
    os.makedirs(MECH, exist_ok=True)
    body = build()
    stem = os.path.join(MECH, "hvdc_bus_divider")
    cq.exporters.export(body, stem + ".step")
    cq.exporters.export(body, stem + ".stl", tolerance=0.02, angularTolerance=0.1)
    # same STEP for the KiCad project, so a render can show it on the board
    kdir = os.path.join(HERE, "..", "kicad", "HVDCBus.3dshapes")
    a = cq.Assembly().add(body, name="divider", color=cq.Color(0.95, 0.55, 0.1))
    a.save(os.path.join(kdir, "HVDCBus_divider.step"))
    v = body.val().Volume()
    bb = body.val().BoundingBox()
    print(f"divider -> {stem}.step/.stl  {bb.xlen:.1f} x {bb.ylen:.1f} x {FIN_H:.1f} mm over the board, "
          f"{v / 1000:.1f} cm3 ({v / 1000 * 1.2:.0f} g in PC)")
    print(f"interference with parts: {interference(cq.importers.importStep(stem + '.step')):.3f} mm3")



def render():
    """KiCad 3D renders of the board with the divider fitted -> docs/hvdc_bus_divider_*.png
    (a throwaway copy of the board gets one extra footprint carrying the divider STEP)."""
    import shutil, subprocess
    import pcbnew
    kdir = os.path.join(HERE, "..", "kicad")
    docs = os.path.join(HERE, "..", "docs")
    tmp = "/tmp/_hvdc_divider"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(kdir, tmp)
    os.chmod(tmp, 0o777)
    views = {"iso": ("-50,0,25", 1.0), "top": ("0,0,0", 1.0)}
    for name, (rot, opacity) in views.items():
        b = pcbnew.LoadBoard(os.path.join(kdir, "hvdc_bus.kicad_pcb"))
        fp = pcbnew.FOOTPRINT(b)
        fp.SetReference("DIV1")
        fp.Reference().SetVisible(False)
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = "${KIPRJMOD}/HVDCBus.3dshapes/HVDCBus_divider.step"
        m.m_Opacity = opacity
        fp.Models().push_back(m)
        b.Add(fp)
        pcbnew.SaveBoard(os.path.join(tmp, f"div_{name}.kicad_pcb"), b)
        subprocess.run(["docker", "run", "--rm", "-v", f"{tmp}:/w", "-w", "/w", "kicad/kicad:9.0", "kicad-cli",
                        "pcb", "render", "--quality", "high"] + (["--perspective"] if name == "iso" else []) + ["--rotate", rot, "--zoom", "0.9",
                        "-w", "1600", "-h", "1100", "--background", "opaque", "-o", f"/w/{name}.png",
                        f"div_{name}.kicad_pcb"], check=True, capture_output=True)
        shutil.copy(os.path.join(tmp, f"{name}.png"), os.path.join(docs, f"hvdc_bus_divider_{name}.png"))
    print("divider renders ->", docs)


if __name__ == "__main__":
    import sys
    if "--render-only" not in sys.argv:
        main()
    render()
