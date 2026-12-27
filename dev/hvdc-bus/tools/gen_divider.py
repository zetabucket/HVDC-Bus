"""Snap-in dielectric divider (shroud) for the HVDC-Bus board -> mech/.

Goal (Shawn 2026-12-26): a thin-wall (2 mm nominal) plastic body that stops a tool
or loose debris from bridging metal parts of different potential. Ideal: no exposed
metal part has a straight line of sight to a metal part of another potential. The
output-side fuse terminal and its own + output terminal are the same net, so they
may share a cell.

Exposed metal, by potential:
  HV-    : J2, the four - (M4) output terminals
  HV+    : J1, the four bus-side fuse terminals (+ the fuse's bus-side end)
  OUT_x  : channel x's + (M5) output terminal, its output-side fuse terminal
  chassis: the five M4 mounting screws

How it gets there: an open-bottom box. A perimeter wall and internal walls split the
board into cells, one potential per cell, and a deck closes the top. Each cell is
open only through (a) a hole in the deck right over a screw, for the torque tool,
and (b) a cable notch in the perimeter wall. A straight line crosses a plane once
at most, so it cannot leave one cell through the deck (or a wall) and enter another
through the same deck (or the same wall): no line of sight between cells, other
than the one residual gap noted at the fuse saddle below.

Cells (left to right):
  left strip   : J2 + channel A's - terminal (HV-) above, J1 (HV+) below a cross wall
  per channel  : "+ cell" = + terminal + whole fuse column (OUT_x at the top,
                 HV+ at the bottom), split at mid-fuse by a saddle rib over the fuse body
  between      : "- strip" = the next channel's - terminal (HV-)
  centre screw : its own tube (chassis), open on top for the driver

Fuse saddle: the rib drops over the fuse body from above, so it cannot close under
the body. An 11.4 mm wide window stays open under and beside the body, between the
output-side and bus-side fuse terminals. These are the two ends of one fuse:
same potential while the fuse is whole, load voltage across it once it blows.

Fixing: snap-fit split pegs into the board's 3 mm NPTH divider holes (Shawn
2026-12-26), one peg per hole; walls that sit off a hole get a boss over it.
Corner screws stay outside the body; the centre screw sits in a tube and is driven
through the deck. Fit the divider after the lugs are torqued: cable notches are
open at the bottom, so it drops over wired cables.

Coordinates: built in KiCad 3D-model axes (x right, y up = -board y, z up from the
board's top face), so the STEP drops on the board at the origin.
"""
import os

import cadquery as cq
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
MECH = os.path.join(HERE, "..", "mech")

T = 2.0                    # nominal wall / deck thickness
Z_IN = 22.5                # deck underside: Mersen MEV55C-S body top 20.3 (tab plane 6.2 + 14.1) + 2.2
Z_TOP = Z_IN + T           # 24.5 overall above the board
EMB = 0.6                  # raised text on the deck

# outline (wall centrelines), clear of the silkscreen labels the cover must not hide:
# top above the + / - marks under the fuse labels, left inboard of the HV IN labels
X0, Y0 = 5.6, 8.0
X1, Y1 = L.BOARD_W - 3.5, L.BOARD_H - 3.5
CORNER_R = L.WASHER_D / 2 + 0.5 + T / 2      # wall centreline around a corner screw (5.9)

WALL_DX = (-0.7, 16.7)     # + cell walls rel. to the channel centre: 1 mm outboard of the
                           # output-row holes (x+0.3, x+15.7), 0.95 clear of the fuse tab
                           # (x+1.25..14.75) and 1.2 clear of the - terminal pads
J_WALL_Y = (L.NEG_BAND_Y1 + L.BUS_TOP) / 2  # cross wall between J2 (HV-) and J1 (HV+)
FUSE_MID = (L.FUSE_TOP_Y + L.FUSE_BOT_Y) / 2
SADDLE_HW = 5.7            # saddle window half width: 10.31 body / 2 + 0.55
SADDLE_TOP = 20.8          # window top (Mersen body top 20.3 + 0.5)
CTR_R = (L.WASHER_D / 2 + 0.5, L.WASHER_D / 2 + 0.5 + T)   # centre screw tube (5.0 / 7.0)

NOTCH_W, NOTCH_H = 11.0, 14.0   # cable notches: open at the bottom, lug + cable exit
HOLE_R = {"M5": 6.5, "M4": 6.0} # deck tool holes (socket for M5 / M4)

PEG_D, PEG_BARB, PEG_SLOT = 2.8, 3.5, 0.9   # 3.0 hole: shank, barb, split
BOSS_R, BOSS_H = 2.5, 4.0


def by(y):
    """board y (down) -> model y (up)"""
    return -y


def plan():
    """2D plan in board coordinates: wall material (shapely), deck outline, holes."""
    outline = box(X0, Y0, X1, Y1)
    for hx, hy in L.HOLES[:4]:
        outline = outline.difference(Point(hx, hy).buffer(CORNER_R, 64))
    walls = [outline.exterior.buffer(T / 2, join_style=2)]
    lines = []
    for x in L.CH_X:
        for dx in WALL_DX:
            lines.append(LineString([(x + dx, Y0), (x + dx, Y1)]))
    lines.append(LineString([(X0, J_WALL_Y), (L.CH_X[0] + WALL_DX[0], J_WALL_Y)]))
    # stubs out to the two top perimeter holes (the top wall runs below the labels)
    for hx, hy in L.FIRTREE_HOLES:
        if hy < Y0:
            lines.append(LineString([(hx, hy), (hx, Y0)]))
    walls += [ln.buffer(T / 2, cap_style=2) for ln in lines]
    # saddle ribs across each + cell, mid fuse (the window is cut in 3D)
    saddles = [LineString([(x + WALL_DX[0], FUSE_MID), (x + WALL_DX[1], FUSE_MID)]).buffer(T / 2, cap_style=2)
               for x in L.CH_X]
    cx, cy = L.CENTER_HOLE
    walls.append(Point(cx, cy).buffer(CTR_R[1], 64).difference(Point(cx, cy).buffer(CTR_R[0], 64)))
    wall = unary_union(walls).intersection(outline.buffer(T / 2, join_style=2))
    wall = unary_union([wall] + [ln.buffer(T / 2, cap_style=2) for ln in lines if ln.bounds[1] < Y0])
    deck = outline.buffer(T / 2, join_style=2)
    tool_holes = []
    for x in L.CH_X:
        tool_holes += [(x - L.OUT_PITCH / 2, L.OUT_Y, HOLE_R["M4"]), (x + L.OUT_PITCH / 2, L.OUT_Y, HOLE_R["M5"])]
    for fx in L.FUSE_X:
        tool_holes += [(fx, L.FUSE_TOP_Y, HOLE_R["M4"]), (fx, L.FUSE_BOT_Y, HOLE_R["M4"])]
    tool_holes += [(L.IN_X, L.IN_NEG_Y, HOLE_R["M5"]), (L.IN_POS_X, L.IN_POS_Y, HOLE_R["M5"]), (cx, cy, CTR_R[0])]
    # cable notches: top wall at every output terminal, left wall at J1 / J2
    notches = [("top", x + s * L.OUT_PITCH / 2) for x in L.CH_X for s in (-1, 1)]
    notches += [("left", L.IN_NEG_Y), ("left", L.IN_POS_Y)]
    # posts: divider holes that no wall passes over (between fuses A/B and C/D)
    posts, bosses = [], []
    for hx, hy in L.FIRTREE_HOLES:
        p = Point(hx, hy)
        if not unary_union([wall] + saddles).buffer(-0.01).contains(p.buffer(L.FIRTREE_D / 2 - 0.05)):
            near = wall.distance(p) < BOSS_R
            (bosses if near else posts).append((hx, hy))
    return outline, wall, saddles, deck, tool_holes, notches, posts, bosses


def poly_solid(poly, z0, h):
    """extrude a shapely polygon (with holes) from z0, in model axes"""
    polys = [poly] if poly.geom_type == "Polygon" else list(poly.geoms)
    out = None
    for p in polys:
        ext = [(x, by(y)) for x, y in p.exterior.coords[:-1]]
        s = cq.Workplane("XY").polyline(ext).close().extrude(h)
        for r in p.interiors:
            s = s.cut(cq.Workplane("XY").polyline([(x, by(y)) for x, y in r.coords[:-1]]).close().extrude(h))
        s = s.translate((0, 0, z0))
        out = s if out is None else out.union(s)
    return out


def peg(x, y):
    """split snap peg under the board face (z < 0): shank through the 1.6 laminate,
    barb 0.25 proud per side below it, lead-in cone, split for spring"""
    t = L.BOARD_T
    shank = cq.Workplane("XY").circle(PEG_D / 2).extrude(-(t + 0.15))
    barb = (cq.Workplane("XY").workplane(offset=-(t + 0.15)).circle(PEG_BARB / 2)
            .workplane(offset=-1.8).circle(2.2 / 2).loft())
    p = shank.union(barb)
    p = p.cut(cq.Workplane("XY").box(PEG_SLOT, 5, 4.0, centered=(True, True, False)).translate((0, 0, -4.0)))
    return p.translate((x, by(y), 0))


def build():
    outline, wall, saddles, deck, tool_holes, notches, posts, bosses = plan()
    body = poly_solid(wall, 0, Z_IN)
    for s in saddles:
        body = body.union(poly_solid(s, 0, Z_IN))
    body = body.union(poly_solid(deck, Z_IN, T))
    for hx, hy in posts:
        body = body.union(cq.Workplane("XY").circle(3.0).extrude(Z_IN).translate((hx, by(hy), 0)))
    for hx, hy in bosses:
        body = body.union(cq.Workplane("XY").circle(BOSS_R).extrude(BOSS_H).translate((hx, by(hy), 0)))
    # saddle windows over each fuse body
    for fx in L.FUSE_X:
        win = (cq.Workplane("XZ").center(fx, SADDLE_TOP - SADDLE_HW).circle(SADDLE_HW).extrude(T, both=True)
               .union(cq.Workplane("XY").box(2 * SADDLE_HW, 2 * T, SADDLE_TOP - SADDLE_HW + 0.01,
                                             centered=(True, True, False)).translate((fx, 0, -0.005))))
        body = body.cut(win.translate((0, by(FUSE_MID), 0)))
    # tool holes through the deck
    for hx, hy, r in tool_holes:
        body = body.cut(cq.Workplane("XY").circle(r).extrude(Z_TOP + 1).translate((hx, by(hy), 0)))
    # centre screw: clear the tube bore all the way down
    cx, cy = L.CENTER_HOLE
    body = body.cut(cq.Workplane("XY").circle(CTR_R[0]).extrude(Z_TOP + 1).translate((cx, by(cy), -0.5)))
    # cable notches (open at the bottom)
    for side, v in notches:
        if side == "top":
            n = cq.Workplane("XY").box(NOTCH_W, 4 * T, NOTCH_H, centered=(True, True, False)).translate((v, by(Y0), -0.01))
        else:
            n = cq.Workplane("XY").box(4 * T, NOTCH_W, NOTCH_H, centered=(True, True, False)).translate((X0, by(v), -0.01))
        body = body.cut(n)
    # relief where a wall meets a fuse end tab (D's bus-side tab vs the bottom-right
    # corner screw wall): the tab edge itself closes the 0.3 gap
    for fx in L.FUSE_X:
        for fy in (L.FUSE_TOP_Y, L.FUSE_BOT_Y):
            body = body.cut(cq.Workplane("XY").box(L.FUSE_TAB_W + 0.6, L.FUSE_L - L.FUSE_PITCH + 0.6, 2.2,
                                                   centered=(True, True, False)).translate((fx, by(fy), 5.9)))
    for hx, hy in L.FIRTREE_HOLES:
        body = body.union(peg(hx, hy))
    # deck markings (raised): polarity by every output, inputs, warning
    marks = []
    for x in L.CH_X:
        marks += [("-", x - L.OUT_PITCH / 2, 10.6, 4.0, 0), ("+", x + L.OUT_PITCH / 2, 10.6, 4.0, 0)]
    marks += [("HV-", L.IN_X, L.IN_NEG_Y - 9.0, 3.0, 0), ("HV+", L.IN_POS_X, L.IN_POS_Y + 9.0, 3.0, 0)]
    mx = (L.CH_X[1] + WALL_DX[1] + L.CH_X[2] + WALL_DX[0]) / 2
    marks += [("HIGH VOLTAGE", mx, 44.0, 2.6, 90), ("500 V DC", (L.CH_X[0] + WALL_DX[1] + L.CH_X[1] + WALL_DX[0]) / 2,
                                                    44.0, 2.6, 90)]
    for txt, x, y, h, rot in marks:
        t = (cq.Workplane("XY").workplane(offset=Z_TOP)
             .text(txt, h, EMB, kind="bold", halign="center", valign="center"))
        t = t.rotate((0, 0, 0), (0, 0, 1), rot).translate((x, by(y), 0))
        body = body.union(t)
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
    print(f"divider -> {stem}.step/.stl  {bb.xlen:.1f} x {bb.ylen:.1f} x {Z_TOP:.1f} mm over the board, "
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
    views = {"iso": ("-40,0,-30", 1.0), "xray": ("0,0,0", 0.45)}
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
                        "pcb", "render", "--quality", "high", "--perspective", "--rotate", rot, "--zoom", "0.9",
                        "-w", "1600", "-h", "1100", "--background", "opaque", "-o", f"/w/{name}.png",
                        f"div_{name}.kicad_pcb"], check=True, capture_output=True)
        shutil.copy(os.path.join(tmp, f"{name}.png"), os.path.join(docs, f"hvdc_bus_divider_{name}.png"))
    print("divider renders ->", docs)


if __name__ == "__main__":
    import sys
    if "--render-only" not in sys.argv:
        main()
    render()
