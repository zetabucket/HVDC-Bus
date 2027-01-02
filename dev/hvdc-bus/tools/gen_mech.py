"""Moulded plastic base and barrier divider for the HVDC-Bus board -> mech/.

Per Shawn 2026-12-27: a thin-wall plastic base under the PCB, the PCB screwed to it
with plastite-type thread-forming screws, and a divider screwed to the base the same
way (the earlier snap-in divider and its 3 mm board holes are gone).

Stack (z = 0 at the board's top face):
  base floor  FLOOR_T thick, top at Z_FLOOR = -(1.6 board + STANDOFF); STANDOFF clears
              the terminal legs (4.0 long, 2.4 below the board) by 1.6
  PCB bosses  one under each of the five plated M3 holes, 6.4 OD (2 mm wall),
              up to the board's underside; pilot for an EJOT PT K30 / Plastite #4
              (M3 class) thread-forming screw, head on the top washer pad
  ribs        drafted ribs under the floor laid on the load paths for vibration
              stiffness (Shawn 2026-12-27, replaces the honeycomb): a rim, a star from
              the centre screw through each corner PCB screw to each M5 ear and to
              each edge midpoint, a diamond joining the edge midpoints, and short
              stubs from the divider screw bosses to the rim
  ears        four corner lobes, blended into the base with R25 fillets, for M5 bolts
              into the outer IP67 enclosure, each a
              column from the rib tips up LIM_L with a SPIROL CL600 knurled aluminium
              compression limiter pressed in (CMPL 5 X 8 AK CL600)
  divider     the barrier fins / web / ribs from before (one potential per cell,
              two walls per fuse), now tied by low bridges across the board margin
              (clear of the silkscreen) to a skirt just outside the board edge; the
              skirt stands on the base floor and has eight lugs that take M3 class
              plastites (EJOT PT K30) into bosses in the base.
Every moulded side wall has a 3 deg draft (both parts mould along z; the base's
under-floor ribs draft downward).

Coordinates: KiCad 3D-model axes (x right, y up = -board y, z up from the board's
top face), so the STEPs drop on the board at the origin.
"""
import math
import os

import cadquery as cq
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
MECH = os.path.join(HERE, "..", "mech")
# HVDC_SNAP=1 builds the snap-fit draft (Shawn 2026-12-29): no divider-to-base screws; an
# array of clamshell snaps round the outline (IVT-S style: a U-frame latch with a window
# hanging from the divider flange, over a ramped catch on the base's outer wall). Output
# to mech/snap/, kicad models HVDCBus_*_snap.step, docs/hvdc_bus_snap_*.png and
# docs/hvdc_bus_snap_3d.html; the screwed design's files are untouched.
SNAP = os.environ.get("HVDC_SNAP") == "1"
SFX = "_snap" if SNAP else ""
if SNAP:
    MECH = os.path.join(MECH, "snap")

T = 2.0                    # nominal wall thickness (at mid height)
DRAFT = 3.0                # deg, every moulded side wall (Shawn 2026-12-26)
TAN = math.tan(math.radians(DRAFT))

# ---------------------------------------------------------------- divider (above the board)
FIN_H = 30.0               # over the board (Shawn 2026-12-27: +10 mm, was 20): clear above the
                           # lug + screw head ~13, Littelfuse end caps 17.7, Mersen body top 20.3
FIN_T = T + 1.0            # walls and full-height ribs, nominal at mid height (Shawn 2026-12-27:
                           # +1 mm, was 2); skirt, rails and screw rings stay T
RAIL_H = 3.0               # edge rail, under the cables leaving the output terminals
X0, Y0 = L.IN_X - 6.4, L.OUT_Y0 - 1.5       # rail centrelines: left inboard of the HV IN labels, top just
X1, Y1 = L.CH_X[-1] + 16.7, L.BOARD_H - 3.5 - L.PAD_BOT   # above the output terminals;
# right: the wall right of fuse D is the frame edge (right-hand strip gone with the 1 kV trim)
WEB_T = 1.5                # web lying on the board face
WEB_CLR = 0.5              # web cut-out clearance round pads and bodies
RIB_H = 6.0                # cross ribs under the fuse bodies (Littelfuse body / caps bottom ~6.6)
RIB_PITCH = 13.0           # target cross-rib pitch (was 8.5; less density per Shawn 2026-12-27)
CORNER_R = L.WASHER_D / 2 + 0.5 + FIN_T / 2 + FIN_H / 2 * TAN   # arc round a corner screw head
# cross ribs in the - channels between fuses: evenly spaced from the pocket under the -
# terminal to the bottom rail (Shawn 2026-12-27, equal rib spacing). Only those under the
# fuse bodies (clear of the fuse terminal blocks) also run, low, across the fuse channels.
_n = round((Y1 - (27.6 + L.PAD_TOP)) / RIB_PITCH)
RIB_YS = [(27.6 + L.PAD_TOP) + (Y1 - (27.6 + L.PAD_TOP)) * k / _n for k in range(1, _n)]
RIB_LOW_YS = [y for y in RIB_YS if abs(y - (L.FUSE_TOP_Y + L.FUSE_BOT_Y) / 2) < 18.0]
POCKET_Y = 28.6 + L.PAD_TOP   # cross fin (28.6: the 3 mm wall foot, 2.3 mm half width, clears the - terminal body) under the - terminals: pads end 26.7, fuse tabs start 28.5 (+ pad)
FUSE_MID = (L.FUSE_TOP_Y + L.FUSE_BOT_Y) / 2
J_WALL_Y = (L.NEG_BAND_Y1 + L.BUS_TOP) / 2   # between J2 (HV-) and J1 (HV+)
IN_J2_WALLS_Y = (L.IN_NEG_Y - L.OUT_HY["M5"] - 1.0 - T / 2, L.IN_NEG_Y + L.OUT_HY["M5"] + 1.0 + T / 2)   # just above / below J2
IN_J1_WALL_Y = L.IN_POS_Y + L.OUT_HY["M5"] + 1.0 + T / 2   # under J1's pads
# centre screw tube (Shawn 2026-12-28, uniform thickness): the B/C channel walls bend round
# the screw as a FIN_T ring tangent to both walls, so the bore at mid height is the gap
# between the walls' inner faces (5.8; 5.0 at the board, washer 3.5) - no thick lumps
_ctr_mid = ((L.CH_X[2] - 0.7) - (L.CH_X[1] + 16.7)) / 2 - FIN_T / 2
CTR_R = (_ctr_mid - FIN_H / 2 * TAN, _ctr_mid + FIN_T)   # (bore at the board, ring outer at mid height)
PCB_GAP = 0.5              # board edge to the skirt's inner face
# bridges from the rails to the skirt, over the board margin, between the labels

SILK_CLR = 0.6             # margin cover window round a silk item
WIN_R = 1.0                # corner radius on every margin cover cutout (Shawn 2026-12-27)
FLANGE_T = 2.0             # divider flange out to the base outline
EAR_NOTCH_R = 8.0          # flange notch round an M5 ear: 10 mm washer, ~13 mm socket, clearance

# ---------------------------------------------------------------- base (below the board)
# base height = the SPIROL M5 limiter length (Shawn 2026-12-28): rib tips to deck = LIM_L.
# The floor sits 0.5 mm under the terminal legs (4.0 pins, 2.4 below the board).
STANDOFF = 2.9
Z_PCB_BOT = -L.BOARD_T
Z_FLOOR = Z_PCB_BOT - STANDOFF          # floor top (-5.6)
FLOOR_T = 2.0
RIB_D = 8.0 - 1.6 - STANDOFF - 2.0   # under-floor rib depth: LIM_L - BOARD_T - STANDOFF - FLOOR_T (1.5)
RIB_W = 1.5                # under-floor rib width (nominal)
RIB_R = 1.2                # fillet at rib/rib and rib/wall junctions (plan) and rib roots
EAR_FILLET = 25.0          # fillet where an ear lobe meets the base outline (Shawn 2026-12-27)
BASE_M = 11.0              # base outline past the board edge
BASE_R = 4.0               # base corner radius
PT30P = (2.4, 6.4)         # PCB screw boss (M3 class, EJOT PT K30): pilot (0.8 d, PC) and OD (2 mm wall)
PT30 = (2.4, 6.0)          # divider screw boss: pilot and OD (2 d)
SCREW_OFF = 7.5            # divider screw centre past the board edge
# snap fits (snap draft only). n = outward from the base outline's straight edge, u along it
SN_TW, SN_TT = 12.0, 1.6       # latch frame width, leg/bar thickness (nominal, drafted)
SN_G = 0.35                    # latch inner face to the base outline (mid height; 0.16 at the root after draft)
SN_WW = 7.0                    # window width (open to the top: moulds from top and bottom)
SN_ZB, SN_ZW = -7.3, -4.9      # latch frame bottom, window bottom edge (0.2 under the latch face)
SN_CW, SN_CP = 5.6, 1.1        # catch width, protrusion past the outline (~0.7 engagement)
SN_ZL, SN_ZR, SN_ZT = -4.4, -3.8, -2.0   # catch latch face, ramp foot, ramp top (+0.3, Shawn 2027-01-02: easier assembly, 0.5 slack under the window edge)
LUG_T = 2.5                # divider lug plate, on top of the base bosses
CLEAR30 = 3.4              # M3 clearance through a lug
# divider-to-base screws: two per edge, eight in all (Shawn 2026-12-28). Top: on the walls
# between channels A/B and C/D, each carrying a cable-tie base for two channels' cables;
# left: at J2 and J1 (tie-downs for the input cables); bottom and right: 40 / 30 mm in
# from the corners.
LUGS = [(L.CH_X[0] + 16.7, -SCREW_OFF), (L.CH_X[2] + 16.7, -SCREW_OFF),
        (40.0, L.BOARD_H + SCREW_OFF), (L.BOARD_W - 40.0, L.BOARD_H + SCREW_OFF),
        (-SCREW_OFF, 30.0), (-SCREW_OFF, L.BOARD_H - 30.0),      # mirror the right side (Shawn 2026-12-29)
        (L.BOARD_W + SCREW_OFF, 30.0), (L.BOARD_W + SCREW_OFF, L.BOARD_H - 30.0)]
if SNAP:
    LUGS = []           # no divider screws: the snaps hold it
# enclosure mounting (Shawn 2026-12-27): four corner ears for M5 bolts, each with a SPIROL
# CL600 knurled aluminium press-in compression limiter, CMPL 5 X 8 AK CL600 (2024 Al,
# rated to class 10.9 bolts). SPIROL CL600 metric table (catalogue p.14, checked
# 2026-12-28), M5: pilot 8.47-8.63, knurl 8.82, recommended hole 8.64-8.74, ID 6.05-6.15,
# length +0/-0.15. The host hole is a straight core pin: any taper must stay inside the
# 8.64-8.74 band over the limiter length (SPIROL), i.e. under ~0.35 deg, not the 3 deg
# draft. Limiter length = host thickness. The limiter runs the full clamp stack,
# from the rib tips (the face that sits on the enclosure) up to the bolt head.
LIM_L = 8.0                # limiter length (standard 3 / 4 / 5 / 6 / 8)
LIM_HOLE = 8.69            # host hole (8.64-8.74)
LIM_OD, LIM_ID = 8.6, 6.1  # limiter model (pilot OD, ID)
LIM_DRAFT = 0.3           # deg on the limiter hole (5 mm half -> +0.05 on dia, inside the band)
PILOT_DRAFT = 1.0         # deg on the screw pilots
EAR_WALL = 2.5             # wall round the limiter hole (thinned per Shawn 2026-12-27; a
                           # touch over the 2 mm nominal for the knurl's press-fit hoop stress)
EAR_BOSS = LIM_HOLE + 2 * EAR_WALL   # ear boss OD round the limiter (13.7)
EAR_OFF = 9.0              # ear centre past the board corner, in x and y (clear of the divider skirt)
if SNAP:
    # no screws outside the board (Shawn 2026-12-29: bring the base, flange and mounting holes in):
    # the base's outer wall merges with the pocket wall (0.5 gap + 2 + 2), and the ears come in
    # until a 13 mm socket on the M5 washer just clears the divider skirt's corner
    BASE_M = PCB_GAP + 2 * FLOOR_T                       # 4.5
    EAR_OFF = 5.5
    EAR_NOTCH_R = 7.0


def by(y):
    """board y (down) -> model y (up)"""
    return -y


def board_shape(o=0.0):
    """board outline offset by o: corners are arcs concentric with the corner screws"""
    r = L.BOARD_R
    return box(r, r, L.BOARD_W - r, L.BOARD_H - r).buffer(r + o, 128)


def board_ring(o0, o1):
    """ring between offsets o0 and o1 outside the board outline (corners concentric with
    the corner screws)"""
    return board_shape(o1).difference(board_shape(o0))


def divider_plan():
    """2D plan in board coordinates -> (tall fins, low rail) as shapely areas"""
    outline = box(X0, Y0, X1, Y1)
    for hx, hy in L.PERIM_HOLES:
        outline = outline.difference(Point(hx, hy).buffer(CORNER_R, 64))
    rail = outline.exterior.buffer(T / 2, join_style=2)
    rail_t = outline.exterior.buffer(FIN_T / 2, join_style=2)   # full-height parts of the frame
    fins = []
    xa, xd = L.CH_X[0], L.CH_X[-1]
    # output row: between - and + of each channel, and between channels
    # every wall runs straight from the top rail to the bottom rail (Shawn 2026-12-27: no
    # jogs); the walls each side of a fuse sit 1 mm out past its tabs and still clear the
    # output terminals above
    for x in L.CH_X:
        fins.append([(x - 0.7, Y0), (x - 0.7, Y1)])
    for xl, xr in zip(L.CH_X, L.CH_X[1:]):
        # - pocket closed underneath, then two walls down to the bottom rail: every fuse
        # runs in its own channel, so a dropped fuse screw stays there (Shawn 2026-12-26).
        # Walls step 1 mm out past the fuse tabs.
        fins.append([(xl + 16.7, Y0), (xl + 16.7, Y1)])
        fins.append([(xl + 16.7, POCKET_Y), (xr - 0.7, POCKET_Y)])
    # left strip: A's output fin carries on down between J1/J2 and fuse A (1 mm in:
    # clear of the tab), cross fin between J2 and J1, end fin left of A-
    fins.append([(X0, J_WALL_Y), (xa - 0.7, J_WALL_Y)])
    # input strip (Shawn 2026-12-27): A- pocket closed underneath (wall between HV- IN and
    # F1-), and a wall under J1, so each input terminal has its own cell
    fins.append([(X0, POCKET_Y), (xa - 0.7, POCKET_Y)])
    fins.append([(X0, IN_J1_WALL_Y), (xa - 0.7, IN_J1_WALL_Y)])
    for y in IN_J2_WALLS_Y:          # walls hugging J2 above and below (Shawn 2026-12-27)
        fins.append([(X0, y), (xa - 0.7, y)])
    fins.append([(X0 - 0.5, Y0), (X0 - 0.5, POCKET_Y)])   # 0.5 out: 3 mm foot clears A-'s body
    # right end: fin right of D+, stepped out past fuse D's tab
    fins.append([(xd + 16.7, Y0), (xd + 16.7, Y1)])
    def fw(f):                 # pocket fins under the - terminals and the frame edge left of
        return FIN_T          # every wall 3 mm (Shawn 2026-12-28: uniform wall and rib thickness)
    fin = unary_union([LineString(f).buffer(fw(f) / 2, cap_style=2, join_style=2) for f in fins])
    # tall arcs round the corner screws (part of the rail outline near each corner)
    arcs = unary_union([Point(hx, hy).buffer(CORNER_R + FIN_T / 2 + 0.01, 64) for hx, hy in L.PERIM_HOLES])
    bottom = box(X0 - FIN_T, Y1 - FIN_T, X1 + FIN_T, Y1 + FIN_T).intersection(rail_t)   # bottom rail, full height:
    fin = unary_union([fin, rail_t.intersection(arcs), bottom])                  # closes the fuse channels
    cx, cy = L.CENTER_HOLE
    tube = Point(cx, cy).buffer(CTR_R[1], 64)
    fin = unary_union([fin, tube]).difference(Point(cx, cy).buffer(CTR_R[0] + FIN_H / 2 * TAN, 64))
    fin = fin.intersection(outline.buffer(FIN_T / 2, join_style=2))
    # the same fins as simple pieces (one per straight run, square ends overlapping at
    # the joints): a drafted extrusion of the whole network fails in the CAD kernel
    pieces = [LineString([p, q]).buffer(fw(f) / 2, cap_style=3, join_style=2) for f in fins for p, q in zip(f, f[1:])]
    pieces += list(getattr(rail_t.intersection(arcs), "geoms", [rail_t.intersection(arcs)]))
    pieces += [bottom, tube.difference(Point(cx, cy).buffer(CTR_R[0] + FIN_H / 2 * TAN, 64))]
    pieces = [p.intersection(outline.buffer(FIN_T / 2, join_style=2)) for p in pieces]
    # input terminal walls carried on, full height, over the margin to the skirt at the
    # board edge (Shawn 2026-12-27)
    # (the HV+ IN label is centred on J1 to make room for J_WALL_Y); likewise the walls between
    # the output terminals up to the top edge. Any that would cover a label or a corner
    # screw ring stays inside the frame.
    ext = [LineString([(-PCB_GAP - T / 2, y), (X0 + 0.5, y)]) for y in (J_WALL_Y,) + IN_J2_WALLS_Y]
    ext += [LineString([(x, -PCB_GAP - T / 2), (x, Y0 + 0.5)]) for c in L.CH_X for x in (c - 0.7, c + 16.7)]
    blk = unary_union([w for w in silk_windows()] + [Point(h).buffer(CORNER_R + T) for h in L.PERIM_HOLES])
    for ln in ext:
        p = ln.buffer(FIN_T / 2, cap_style=2)
        if not p.buffer(FIN_H / 2 * TAN).intersects(blk):
            pieces.append(p)
    # HV+ like HV- (Shawn 2026-12-28): the wall under J1 runs out to the bottom-left
    # corner screw ring (it can't pass it to the edge)
    pieces.append(LineString([(L.HOLES[2][0], IN_J1_WALL_Y), (X0 + 0.5, IN_J1_WALL_Y)]).buffer(FIN_T / 2, cap_style=2)
                  .difference(Point(L.HOLES[2]).buffer(CORNER_R - T / 2, 64)))
    # cross rib under the fuse bodies, mid fuse, from the fin left of fuse A to the one right of D
    # (more of them, Shawn 2026-12-26): RIB_H under the fuse bodies at every RIB_YS, across
    # the whole fuse field; full height in the - channels between fuses and the right-hand
    # strip, where there is no metal. The B / C channel keeps its silk window clear.
    rib = unary_union([LineString([(L.CH_X[0] - 0.7, y), (L.CH_X[-1] + 16.7, y)]).buffer(FIN_T / 2, cap_style=2)
                       for y in RIB_LOW_YS])
    rib = rib.difference(box(cx - 6.0, L.FUSE_TOP_Y + 3.0, cx + 6.0, FUSE_MID - FIN_T / 2 - 0.1))
    rib = rib.difference(Point(cx, cy).buffer(CTR_R[0] + 0.5, 64))      # keep the centre screw bore clear
    for xl, xr in zip(L.CH_X, L.CH_X[1:]):
        ys = RIB_YS
        if abs((xl + xr) / 2 + L.FUSE_DX - cx) < 1:     # centre channel: ribs only clear of the
            ys = [y for y in RIB_YS                      # silk window and the centre screw tube
                  if y > cy + CTR_R[1] + 2.0 or y < L.FUSE_TOP_Y + 3.0 - 2.0]
        pieces += [LineString([(xl + 16.7, y), (xr - 0.7, y)]).buffer(FIN_T / 2, cap_style=3) for y in ys]
        if abs((xl + xr) / 2 + L.FUSE_DX - cx) < 1:     # full-height walls closing the label
            e = 0.4 + FIN_H / 2 * TAN + FIN_T / 2        # window top and bottom (Shawn 2026-12-27),
            for y in (L.FUSE_TOP_Y + 3.0 - e,):   # feet clear of the silk; the screw tube closes the bottom
                # (a rib through the tube and a bottom wall only made thick lumps, Shawn 2026-12-28);
                # cy: the centre screw tube tied to both side walls (Shawn 2026-12-27)
                pieces.append(LineString([(xl + 16.7, y), (xr - 0.7, y)]).buffer(FIN_T / 2, cap_style=3)
                              .difference(Point(cx, cy).buffer(CTR_R[0] + FIN_H / 2 * TAN, 64)))
    # base web: the whole frame area less the parts' footprints, the centre screw and the
    # centre silk block (warning stays visible)
    web = outline.buffer(FIN_T / 2, join_style=2)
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
    return fin, pieces, rail, rib, web


def poly_solid(poly, z0, h, draft=True):
    """extrude a shapely polygon (with holes) from z0, in model axes, with DRAFT on every
    side wall (material thins upward: the mould opens along z). The polygon is the
    section at mid height, so a 2 mm wall stays 2 mm nominal. The kernel's drafted
    prism is fussy about tiny edges, so the outline is cleaned harder on a retry."""
    k = TAN if draft else 0.0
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


PAD_RELIEF = 0.5           # clearance round a pad (solder fillet)
PAD_RELIEF_H = 2.0         # relief height in the wall foot


def pad_rects():
    """every terminal pad on the board (not the screw holes), as its plan bounding box"""
    import pcbnew
    b = pcbnew.LoadBoard(os.path.join(HERE, "..", "kicad", "hvdc_bus.kicad_pcb"))
    out = []
    for fp in b.GetFootprints():
        if fp.GetReference().startswith("H"):
            continue
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            out.append(box(bb.GetLeft() * 1e-6, bb.GetTop() * 1e-6, bb.GetRight() * 1e-6, bb.GetBottom() * 1e-6))
    return out


def snaps():
    """snap stations on the base outline's straight edges: (point on the edge, outward unit normal), board coords"""
    x0, y0, x1, y1 = -BASE_M, -BASE_M, L.BOARD_W + BASE_M, L.BOARD_H + BASE_M
    xs = [L.BOARD_W / 2 - 47.0, L.BOARD_W / 2, L.BOARD_W / 2 + 47.0]   # spread out (Shawn 2026-12-29), clear of the ear fillets
    ys = [L.BOARD_H / 2 - 25.0, L.BOARD_H / 2 + 25.0]
    return ([((x, y0), (0, -1)) for x in xs] + [((x, y1), (0, 1)) for x in xs]
            + [((x0, y), (-1, 0)) for y in ys] + [((x1, y), (1, 0)) for y in ys])


def _snap_rect(p, nrm, u0, u1, n0, n1):
    (px, py), (nx, ny) = p, nrm
    ux, uy = -ny, nx
    return Polygon([(px + ux * u + nx * n, py + uy * u + ny * n) for u, n in ((u0, n0), (u1, n0), (u1, n1), (u0, n1))])


def build_divider():
    fin, pieces, rail, rib, web = divider_plan()
    body = poly_solid(rail, 0, RAIL_H)
    for p in pieces:
        for q in getattr(p, "geoms", [p]):
            if q.area > 0.5:
                body = body.union(poly_solid(q, 0, FIN_H))
    body = body.union(poly_solid(rib, 0, RIB_H)).union(poly_solid(web, 0, WEB_T))
    # relief where a wall meets a fuse end tab (the bottom-right corner arc at D's bus tab):
    # a pocket open to the top, drafted, so no undercut; the tab edge closes the gap
    for fx in L.FUSE_X:
        for fy in (L.FUSE_TOP_Y, L.FUSE_BOT_Y):
            w, hh = L.FUSE_TAB_W + 0.6, L.FUSE_L - L.FUSE_PITCH + 0.6
            body = body.cut(cq.Workplane("XY").rect(w, hh).extrude(FIN_H, taper=-DRAFT).translate((fx, by(fy), 5.9)))
    # solder reliefs: the 3 mm walls (Shawn 2026-12-27) are 4.6 mm wide at the foot after
    # draft and would sit on the edge of the terminal pads next to them, so each pad gets a
    # small pocket in the wall foot (PAD_RELIEF round the pad, PAD_RELIEF_H tall, open to
    # the board and drafted: moulded from the core side, no undercut)
    foot = unary_union([q for p in pieces for q in getattr(p, "geoms", [p])]).buffer(FIN_H / 2 * TAN)
    rel = unary_union([r for r in pad_rects() if r.distance(foot) < PAD_RELIEF]).buffer(PAD_RELIEF, join_style=2)
    rel = rel.intersection(foot.buffer(1.0))
    if not rel.is_empty:
        body = body.cut(poly_solid(rel, -0.01, PAD_RELIEF_H))
    # skirt just outside the board edge, from the base deck (board top level) to the rail top;
    # below that the base's pocket wall surrounds the board (Shawn 2026-12-28, board inset)
    body = body.union(poly_solid(board_ring(PCB_GAP, PCB_GAP + T), 0, RAIL_H))
    # bridges over the board margin, rail to skirt
    for side, v in bridges():
        e = PCB_GAP + T / 2
        seg = {"top": [(v, Y0), (v, -e)], "bottom": [(v, Y1), (v, L.BOARD_H + e)],
               "left": [(X0, v), (-e, v)], "right": [(X1, v), (L.BOARD_W + e, v)]}[side]
        body = body.union(poly_solid(LineString(seg).buffer(T / 2, cap_style=2), 0, RAIL_H))
    # rail-height ring round each corner screw, concentric with it (Shawn 2026-12-27)
    skirt_in = board_shape(PCB_GAP + 0.2)
    for h in L.PERIM_HOLES:
        ring = Point(h).buffer(CORNER_R + T / 2, 64).difference(Point(h).buffer(CORNER_R - T / 2, 64))
        # blend the ring into the skirt with R2 fillets, filling the pocket between them
        skirt = board_shape(PCB_GAP + T).difference(skirt_in)
        local = Point(h).buffer(CORNER_R + 6.0, 64)
        blend = unary_union([ring, skirt]).buffer(2.0, 32).buffer(-2.0, 32).intersection(local)
        blend = blend.difference(Point(h).buffer(CORNER_R - T / 2, 64))
        body = body.union(poly_solid(blend.intersection(skirt_in.buffer(0.5, join_style=2)), 0, RAIL_H))
    # margin cover (Shawn 2026-12-27): the board margin between the rail and the skirt is
    # filled with a web on the board face too, so only the silkscreen and the screws show
    band = board_shape(PCB_GAP + 0.2).difference(
        box(X0, Y0, X1, Y1).buffer(T / 2 - 0.2, join_style=2))
    cut = unary_union(silk_windows()).intersection(band)
    cut = cut.buffer(-WIN_R, 32).buffer(WIN_R, 32)            # R1 on the cutouts' outside corners
    band = band.difference(unary_union([cut] + [Point(h).buffer(CORNER_R - T / 2, 64) for h in L.PERIM_HOLES]))
    band = band.buffer(-WIN_R, 32).buffer(WIN_R, 32)          # and on their inside corners
    body = body.union(poly_solid(band, 0, WEB_T))
    # flange (Shawn 2026-12-27): a plate from the skirt out to the base's outline, at the lug
    # level, so the divider's footprint matches the base; notched round each M5 ear for the
    # bolt head, washer and a socket
    fl = base_outline().difference(board_shape(PCB_GAP + T / 2))
    fl = fl.difference(unary_union([Point(e).buffer(EAR_NOTCH_R, 64) for e in ears_xy()]))
    ro = 1.0 if SNAP else 1.5                       # (snap draft: the flange is only 3 mm wide)
    fl = fl.buffer(-ro, 64).buffer(ro, 64)         # round the tips where a notch meets the R25 fillet
    # drop slivers cut off outside the ear notches (pieces that don't reach the skirt)
    fl = unary_union([g for g in getattr(fl, "geoms", [fl]) if g.intersects(board_shape(PCB_GAP + T))])
    body = body.union(poly_solid(fl, 0, FLANGE_T))     # on the base deck, level with the board top
    # screw lugs: plate from the skirt out to each base boss
    for lx, ly in LUGS:
        if ly < 0 or ly > L.BOARD_H:
            pl = box(lx - 4.0, min(ly, 0) - 4.0 if ly < 0 else L.BOARD_H, lx + 4.0, ly + 4.0 if ly > 0 else 0)
            pl = box(lx - 4.0, ly - 3.5, lx + 4.0, -PCB_GAP - T / 2) if ly < 0 else box(lx - 4.0, L.BOARD_H + PCB_GAP + T / 2, lx + 4.0, ly + 3.5)
        else:
            pl = box(lx - 3.5, ly - 4.0, -PCB_GAP - T / 2, ly + 4.0) if lx < 0 else box(L.BOARD_W + PCB_GAP + T / 2, ly - 4.0, lx + 3.5, ly + 4.0)
        body = body.union(poly_solid(pl, 0, FLANGE_T))   # flush with the flange (no raised pads)
        body = body.cut(cq.Workplane("XY").circle(CLEAR30 / 2).extrude(LUG_T + 1, taper=-PILOT_DRAFT)
                        .translate((lx, by(ly), -0.5)))       # 3.4 min at the bottom, 1 deg draft
    if SNAP:
        # U-frame latches: two legs and a bottom bar hanging outside the base wall, joined to
        # the flange by a bridge; the window is open to the top through the flange (no side action)
        for p, nrm in snaps():
            body = body.union(poly_solid(_snap_rect(p, nrm, -SN_TW / 2, SN_TW / 2, -1.0, SN_G + SN_TT), 0, FLANGE_T))
            # parting line at the flange's underside (z = 0, Shawn 2026-12-29): the frame below it
            # comes out of the lower half, so it tapers DOWNWARD (thinner toward the tip); the
            # window is cored from the upper half through the flange slot, so it widens upward
            body = body.union(poly_solid(_snap_rect(p, nrm, -SN_TW / 2, SN_TW / 2, SN_G, SN_G + SN_TT), 0, -SN_ZB).mirror("XY"))
            hw = FLANGE_T + 1 - SN_ZW
            body = body.cut(poly_solid(_snap_rect(p, nrm, -SN_WW / 2, SN_WW / 2, -0.6, SN_G + SN_TT + 1.0), 0, hw)
                            .mirror("XY").translate((0, 0, FLANGE_T + 1)))
    return body


def bridges():
    """rail-to-skirt bridges over the board margin: evenly spaced candidates on each side,
    top ones midway between the channel label windows; any that would cross a silk window or a
    corner screw ring is dropped (so they follow the layout instead of fixed positions)"""
    cand = ([("top", x + 16.7) for x in L.CH_X[:-1]]          # on the walls between channels
            # sides and bottom: in line with the tall walls and ribs inside the frame
            # (Shawn 2026-12-27), so each bridge carries on a wall
            + [("left", y) for y in (POCKET_Y, J_WALL_Y, IN_J1_WALL_Y) + IN_J2_WALLS_Y]
            + [("right", y) for y in [POCKET_Y] + RIB_YS]
            + [("bottom", x) for x in [x - 0.7 for x in L.CH_X] + [x + 16.7 for x in L.CH_X]])
    keep_out = unary_union([w.buffer(1.5) for w in silk_windows()]
                           + [Point(h).buffer(CORNER_R + T) for h in L.PERIM_HOLES])
    out = []
    for side, v in cand:
        e = PCB_GAP + T / 2
        seg = {"top": [(v, Y0), (v, -e)], "bottom": [(v, Y1), (v, L.BOARD_H + e)],
               "left": [(X0, v), (-e, v)], "right": [(X1, v), (L.BOARD_W + e, v)]}[side]
        if not LineString(seg).buffer(T / 2).intersects(keep_out):
            out.append((side, float(v)))
    return out


def silk_windows():
    """windows in the margin cover over the top-side silk outside the divider frame: each
    item's box plus SILK_CLR, read from the board. A channel's labels (F-label, fuse part
    number, - and +) share one window, their convex hull, for a continuous profile
    (Shawn 2026-12-27); the HV IN labels get one each."""
    import pcbnew
    b = pcbnew.LoadBoard(os.path.join(HERE, "..", "kicad", "hvdc_bus.kicad_pcb"))
    frame = box(X0, Y0, X1, Y1)
    groups = {}
    for d in b.GetDrawings():
        if d.GetLayer() != pcbnew.F_SilkS:
            continue
        bb = d.GetBoundingBox()
        r = box(*(pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())))
        if frame.buffer(-T).contains(r):
            continue
        c = r.centroid
        if c.y < Y0:                                   # top margin: group by channel
            key = ("ch", min(range(len(L.CH_X)), key=lambda i: abs(L.CH_X[i] - c.x)))
        else:
            key = ("item", len(groups))
        groups.setdefault(key, []).append(r.buffer(SILK_CLR, join_style=2))
    return [unary_union(g).convex_hull for g in groups.values()]


EAR_PITCH = (math.ceil(L.BOARD_W + 2 * EAR_OFF), math.ceil(L.BOARD_H + 2 * EAR_OFF))   # whole mm (Shawn 2026-12-28)


def ears_xy():
    """M5 enclosure bolt pattern: EAR_PITCH, whole millimetres, centred on the board"""
    cx, cy, hx, hy = L.BOARD_W / 2, L.BOARD_H / 2, EAR_PITCH[0] / 2, EAR_PITCH[1] / 2
    return [(cx - hx, cy - hy), (cx + hx, cy - hy), (cx - hx, cy + hy), (cx + hx, cy + hy)]


def build_limiters():
    """the four compression limiters, seated in the ears (render only)"""
    z_tip = Z_FLOOR - FLOOR_T - RIB_D
    out = None
    for ex, ey in ears_xy():
        t = (cq.Workplane("XY").circle(LIM_OD / 2).circle(LIM_ID / 2).extrude(LIM_L)
             .translate((ex, by(ey), z_tip)))
        out = t if out is None else out.union(t)
    return out


def base_outline():
    outline = box(-BASE_M, -BASE_M, L.BOARD_W + BASE_M, L.BOARD_H + BASE_M)
    outline = outline.buffer(-BASE_R, join_style=2).buffer(BASE_R, 32)
    lobes = [Point(ex, ey).buffer(EAR_BOSS / 2 + 1.5, 64) for ex, ey in ears_xy()]
    # closing with R25 fills every concave corner (where a lobe meets an edge) with an R25
    # fillet. The simplify drops near-collinear vertices that otherwise make GEOS's offset
    # cut a false chord across a whole edge.
    u = unary_union([outline] + lobes).simplify(0.02)
    out = u.buffer(EAR_FILLET, 64).buffer(-EAR_FILLET, 64)
    x0, y0, x1, y1 = outline.bounds                  # the edges between the fillets stay put
    for p in ((x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2), ((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)):
        assert out.exterior.distance(Point(p)) < 0.01, f"base outline moved at {p}"
    return out


def rib_lines():
    """under-floor rib centre lines (board coordinates). Laid on the load paths from the
    board's mass (centre screw, corner screws) to the M5 bolts, plus the edge midpoints,
    so the first bending and twisting modes see deep ribs rather than bare floor."""
    x0, y0, x1, y1 = -BASE_M, -BASE_M, L.BOARD_W + BASE_M, L.BOARD_H + BASE_M
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    c = L.HOLES[4]                                   # centre screw
    mids = [(xm, y0), (x1, ym), (xm, y1), (x0, ym)]
    lines = []
    for (ex, ey), h in zip(ears_xy(), L.HOLES[:4]):  # ear -> corner screw -> centre
        lines.append([(ex, ey), h, c])
    for m in mids:                                   # centre -> edge midpoint
        lines.append([c, m])
    lines.append(mids + [mids[0]])                   # diamond through the midpoints
    for lx, ly in LUGS:                              # divider screw bosses -> rim
        if ly < 0 or ly > L.BOARD_H:
            lines.append([(lx, ly), (lx, y0 if ly < 0 else y1)])
        else:
            lines.append([(lx, ly), (x0 if lx < 0 else x1, ly)])
    return lines


def build_base():
    outline = base_outline()
    ears = ears_xy()
    z_under = Z_FLOOR - FLOOR_T                      # floor underside
    z_tip = z_under - RIB_D                          # rib tips: the face on the enclosure
    # board inset (Shawn 2026-12-28): the board sits in a pocket and the base's deck round it
    # is level with the board's top face, so the divider's flange and web seat on one flat
    # plane (z = 0). Pocket floor as before (4 mm under the board), a FLOOR_T pocket wall up
    # to the deck, a FLOOR_T deck, open underneath (ribbed) so every wall stays FLOOR_T.
    pocket = board_shape(PCB_GAP)
    # outer wall (Shawn 2026-12-28, no aberrations on the profile): one FLOOR_T band, rib tips
    # to deck top, a single draft face that is the outline at the top and closes in downward
    # (parting line at the deck edge). Everything else stays INSET of the outline so it never
    # breaks through the outer face as steps or slivers.
    inner = outline.buffer(-1.0)
    mid = outline.buffer(-(-z_tip) / 2 * TAN)
    rim = mid.difference(mid.buffer(-FLOOR_T))
    deck = inner.difference(pocket)
    body = poly_solid(pocket.buffer(FLOOR_T, join_style=2), z_under, FLOOR_T)     # pocket floor
    body = body.union(poly_solid(board_ring(PCB_GAP, PCB_GAP + FLOOR_T), z_under, -z_under))   # pocket wall
    body = body.union(poly_solid(deck, -FLOOR_T, FLOOR_T))                          # deck
    body = body.union(poly_solid(rim, 0, -z_tip).mirror("XY"))                      # outer wall
    # (no notch walls or notch floor: the ear blocks below fill the old moat round each ear)
    # no lip round the board (removed per Shawn 2026-12-27): the divider skirt is located by its eight screws
    # PCB screw bosses (5) and divider screw bosses (8)
    for hx, hy in L.HOLES:
        body = body.union(poly_solid(Point(hx, hy).buffer(PT30P[1] / 2, 48), Z_FLOOR, STANDOFF))
    for lx, ly in LUGS:      # divider screw bosses: under the deck, from the floor level up
        body = body.union(poly_solid(Point(lx, ly).buffer(PT30[1] / 2, 48), z_under, -FLOOR_T - z_under))
    # ear columns: LIM_L tall from the rib tips; the part above the floor underside drafts
    # up, the part below drafts down with the ribs
    top_h = z_tip + LIM_L - z_under
    for ex, ey in ears:
        body = body.union(poly_solid(Point(ex, ey).buffer(EAR_BOSS / 2, 64), z_under, top_h))
    # ear blocks (Shawn 2026-12-28): each limiter boss is merged solid into the body rather
    # than standing as a thin ring in a moat. The block runs from the ear (R EAR_NOTCH_R +
    # FLOOR_T round the limiter) to the board corner, clipped to the outline and the pocket,
    # full height (rib tips to the deck). Thick section round the limiter accepted (sink).
    corners = [(0, 0), (L.BOARD_W, 0), (0, L.BOARD_H), (L.BOARD_W, L.BOARD_H)]
    blocks = unary_union([unary_union([Point(e).buffer(EAR_NOTCH_R + FLOOR_T, 64), Point(c)]).convex_hull
                          for e, c in zip(ears, sorted(corners, key=lambda c: (c[1] > 0, c[0] > 0)))]
                         ).intersection(inner)
    for e, c in zip(ears, sorted(corners, key=lambda c: (c[1] > 0, c[0] > 0))):
        assert math.dist(e, c) < 20, (e, c)
    body = body.union(poly_solid(blocks.difference(pocket.buffer(FLOOR_T, join_style=2)), z_under, -z_under))
    # under-floor ribs + rim + lower ear columns, drafted downward: built upward, then mirrored
    ribs = [LineString(l).buffer(RIB_W / 2, cap_style=2, join_style=1) for l in rib_lines()]   # round joins: no mitre spikes
    ribs += [Point(ex, ey).buffer(EAR_BOSS / 2, 64) for ex, ey in ears]
    ribs.append(blocks)
    # screw bosses carried on down to the rib tips, for thread engagement in the thinner base
    ribs += [Point(h).buffer(PT30P[1] / 2, 48) for h in L.HOLES] + [Point(h).buffer(PT30[1] / 2, 48) for h in LUGS]
    grid = unary_union(ribs).intersection(inner)
    # R1.2 in plan wherever a rib meets a rib, the rim or an ear column (Shawn 2026-12-27)
    grid = unary_union([grid, outline.difference(inner.buffer(-1.0))]).buffer(RIB_R, 32).buffer(-RIB_R, 32).intersection(inner)
    under = poly_solid(grid, 0, RIB_D)
    under = under.mirror("XY").translate((0, 0, z_under))
    body = body.union(under)
    # under the deck the ribs and rim run on up to the deck's underside
    dg = grid.intersection(deck.difference(pocket.buffer(FLOOR_T, join_style=2)))
    if not dg.is_empty:
        h = -FLOOR_T - z_tip
        body = body.union(poly_solid(dg, 0, h).mirror("XY").translate((0, 0, -FLOOR_T)))
    if SNAP:
        # ramped catches on the outer wall: lead-in on top, flat latch face underneath, both
        # open to the mould (top half above, bottom half below): no side action
        prof = [(-0.6, SN_ZL), (SN_CP, SN_ZL), (SN_CP - 0.04, SN_ZR), (0.0, SN_ZT), (-0.6, SN_ZT)]
        for (px, py), (nx, ny) in snaps():
            w = cq.Workplane("XZ").polyline(prof).close().extrude(SN_CW, both=True)
            w = w.rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan2(-ny, nx))).translate((px, by(py), 0))
            prism = poly_solid(_snap_rect((px, py), (nx, ny), -SN_CW / 2, SN_CW / 2, -0.6, SN_CP + 0.2), SN_ZL, SN_ZT - SN_ZL)
            body = body.union(w.intersect(prism))
            # the wall strip between the catch and the deck edge was hidden from both mould
            # halves (an undercut): open it from above so the top half sees the catch's ramp
            body = body.cut(poly_solid(_snap_rect((px, py), (nx, ny), -SN_CW / 2, SN_CW / 2, -0.8, SN_CP + 1.0),
                                       SN_ZT, 0.5 - SN_ZT))
    # pilots (blind, 0.6 floor left), 1 deg taper with the nominal pilot at mid depth
    # (EJOT allows up to 1 deg on a cored pilot), opening upward
    for (hx, hy), d, top in ([((x, y), PT30P[0], Z_PCB_BOT) for x, y in L.HOLES]
                             + [((x, y), PT30[0], 0.0) for x, y in LUGS]):
        bot = z_tip + 0.6                            # blind, 0.6 left at the boss foot
        ph = top - bot + 1
        d0 = d - ph * math.tan(math.radians(PILOT_DRAFT))
        body = body.cut(cq.Workplane("XY").circle(d0 / 2).extrude(ph, taper=-PILOT_DRAFT).translate((hx, by(hy), bot)))
    # limiter holes: parting at the floor underside, each half opens away from it with
    # LIM_DRAFT, staying inside SPIROL's 8.64-8.74 band
    d0 = LIM_HOLE - 0.03
    for ex, ey in ears:
        p = (ex, by(ey), z_under)
        body = body.cut(cq.Workplane("XY").circle(d0 / 2).extrude(z_tip + LIM_L - z_under + 1, taper=-LIM_DRAFT).translate(p))
        body = body.cut(cq.Workplane("XY").circle(d0 / 2).extrude(RIB_D + 1, taper=-LIM_DRAFT)
                        .mirror("XY").translate(p))
    return body


def interference(div, base):
    """divider and base volume inside the parts' envelopes and the board (should be 0)"""
    env = []
    def blk(cx, cy, w, h, z0, z1):
        env.append(cq.Workplane("XY").box(w, h, z1 - z0, centered=(True, True, False)).translate((cx, by(cy), z0)))
    for x in L.CH_X:
        blk(x - L.OUT_PITCH / 2, L.OUT_Y, L.M4_BODY[1] + 0.6, L.M4_BODY[0] + 0.6, 0.01, 14)   # turned 90
        blk(x + L.OUT_PITCH / 2, L.OUT_Y, L.M5_BODY[1] + 0.6, L.M5_BODY[0] + 0.6, 0.01, 14)
    for fx in L.FUSE_X:
        for fy in (L.FUSE_TOP_Y, L.FUSE_BOT_Y):
            blk(fx, fy, L.M4_BODY[0] + 0.6, L.M4_BODY[1] + 0.6, 0.01, 12)
            blk(fx, fy, L.FUSE_TAB_W + 0.6, 2 * ((L.FUSE_L - L.FUSE_PITCH) / 2 + 0.3), 6.0, 8.0)
        env.append(cq.Workplane("XZ").circle(5.155 + 0.3).extrude(20.5, both=True)
                   .translate((fx, by(FUSE_MID), 20.3 - 5.155)))
    for y in (L.IN_NEG_Y, L.IN_POS_Y):
        blk(L.IN_X, y, L.M5_BODY[1] + 0.6, L.M5_BODY[0] + 0.6, 0.01, 14)
    env.append(cq.Workplane("XY").add(poly_solid(board_shape(), Z_PCB_BOT + 0.01, L.BOARD_T - 0.02, draft=False)))   # the board itself
    v = 0.0
    for name, body in (("divider", div), ("base", base)):
        for e in env:
            hit = e.val().Volume() - sum(s.Volume() for s in e.cut(body).solids().vals())
            if hit > 1e-2:
                bb = e.val().BoundingBox()
                print(f"  {name} hit {hit:.2f} mm3 in envelope x {bb.xmin:.1f}..{bb.xmax:.1f} y {-bb.ymax:.1f}..{-bb.ymin:.1f}")
                v += hit
        solid = body.val()
        for hx, hy in L.HOLES:      # screw heads on the top washer pads (sampled)
            n = sum(solid.isInside(cq.Vector(hx + r * math.cos(a), by(hy) + r * math.sin(a), z))
                    for r in (0, 2.25, L.WASHER_D / 2 - 0.05) for a in [k * math.pi / 8 for k in range(16)]
                    for z in (0.5, 3, 5.5))
            if n:
                print(f"  {name}: {n} sample points inside the screw head / washer at ({hx:.1f}, {hy:.1f})")
                v += n
    return v


def save(body, name, color):
    os.makedirs(MECH, exist_ok=True)
    stem = os.path.join(MECH, f"hvdc_bus_{name}")
    cq.exporters.export(body, stem + ".step")
    cq.exporters.export(body, stem + ".stl", tolerance=0.02, angularTolerance=0.1)
    kdir = os.path.join(HERE, "..", "kicad", "HVDCBus.3dshapes")
    cq.Assembly().add(body, name=name, color=cq.Color(*color)).save(os.path.join(kdir, f"HVDCBus_{name}{SFX}.step"))
    v = body.val().Volume()
    bb = body.val().BoundingBox()
    print(f"{name} -> {stem}.step/.stl  {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, "
          f"{v / 1000:.1f} cm3 ({v / 1000 * 1.2:.0f} g in PC)")
    return stem + ".step"


def main():
    div = build_divider()
    base = build_base()
    sd = save(div, "divider", (0.95, 0.55, 0.1))
    sb = save(base, "base", (0.25, 0.25, 0.27))
    save(build_limiters(), "limiters", (0.78, 0.79, 0.8))
    print(f"interference with parts and board: {interference(cq.importers.importStep(sd), cq.importers.importStep(sb)):.3f}")


def render():
    """KiCad 3D renders with base and divider fitted -> docs/hvdc_bus_mech_*.png
    (a throwaway copy of the board gets one extra footprint carrying both STEPs)."""
    import shutil, subprocess
    import pcbnew
    kdir = os.path.join(HERE, "..", "kicad")
    docs = os.path.join(HERE, "..", "docs")
    tmp = "/tmp/_hvdc_mech"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(kdir, tmp)
    os.chmod(tmp, 0o777)
    b = pcbnew.LoadBoard(os.path.join(kdir, "hvdc_bus.kicad_pcb"))
    fp = pcbnew.FOOTPRINT(b)
    fp.SetReference("MECH1")
    fp.Reference().SetVisible(False)
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    for n in ("divider", "base", "limiters"):
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = f"${{KIPRJMOD}}/HVDCBus.3dshapes/HVDCBus_{n}{SFX}.step"
        fp.Models().push_back(m)
    b.Add(fp)
    pcbnew.SaveBoard(os.path.join(tmp, "mech.kicad_pcb"), b)
    views = {"iso": "-50,0,25", "top": "0,0,0", "under": "-130,0,25"}
    for name, rot in views.items():
        subprocess.run(["docker", "run", "--rm", "-v", f"{tmp}:/w", "-w", "/w", "kicad/kicad:9.0", "kicad-cli",
                        "pcb", "render", "--quality", "high"] + (["--perspective"] if name != "top" else [])
                       + ["--rotate", rot, "--zoom", "0.85", "-w", "1600", "-h", "1100", "--background", "opaque",
                          "-o", f"/w/{name}.png", "mech.kicad_pcb"], check=True, capture_output=True)
        shutil.copy(os.path.join(tmp, f"{name}.png"), os.path.join(docs, f"hvdc_bus_{'snap' if SNAP else 'mech'}_{name}.png"))
    print("mech renders ->", docs)


if __name__ == "__main__":
    import sys
    if "--render-only" not in sys.argv:
        main()
    render()
    import gen_viewer           # keep the interactive viewer in step with the parts (Shawn 2026-12-27)
    gen_viewer.main()
