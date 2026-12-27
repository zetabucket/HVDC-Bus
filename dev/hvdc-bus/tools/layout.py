"""Single source of truth for the HVDC-Bus floorplan.

Millimetres, board coordinates: origin at the top-left board corner, +x right,
+y down (KiCad convention). Every other script imports this file.

Floorplan (top view):
  - HV input (M5 terminals, HV+ and HV-) on the left edge.
  - Four fused outputs A, B, C, D along the top edge, left to right.
  - Each output: ISO bolt-down fuse standing on two M4 PCB terminals, running
    vertically from the HV+ bus (bottom band) up to the output pads.
  - Five mounting screws: four corners and one in the board centre.
"""
import math

# ---------------------------------------------------------------- isolation
# Design voltage 500 V DC (pack max 454 V) between HV+ and HV-, and from either
# to chassis (per Shawn, 2026-12-26; v0.1 was laid out for 1000 V).
# IPC-2221B table 6-1, B2 (external, uncoated, sea level) 301-500 V: 2.5 mm.
# IEC 60664-1 table F.4, printed wiring material, pollution degree 2, 500 V:
# 2.5 mm creepage for basic insulation. 2.5 mm is used wherever copper of two
# nets meets on one layer, and from copper to any screw washer (chassis).
HV_CLR = 2.5
EDGE_CLR = 2.5           # copper to board edge (enclosure wall assumed metal: see README)

CU_LAYERS = 2            # 2 layers, 2 oz (70 um) each
BOARD_T = 1.6

# --------------------------------------------------------------- terminals
# M5 terminal (inputs J1/J2 and every + output): SAMZO 91165401D5 (LCSC C54451086).
# Brass H62, tin plated, SPCC thread gasket. Body 11.1 x 9.2, 6.5 above the board
# (4.0 pins), chosen 2026-12-26 to match the ST-303's 6.2 body height (was
# 9118535TD5 at 8.5). Four legs 1.0 thick x 1.6 wide; maker layout: dia 2.5
# holes, 10.1 apart (x) and 5.0 apart (y). 60 A overload, screw torque 2.5 N*m.
# Datasheet: lcsc.com/datasheet/C54451086.pdf (drawing 91165-P025 rev A1)
M5_BODY = (11.1, 9.2)
M5_H = 6.5
M5_LEG_DX = 10.1
M5_LEG_DY = 5.0
M5_LEG = (1.0, 1.6)      # leg section, x by y
M5_SLOT = (2.5, 2.5)     # maker's round dia 2.5 hole (leg diagonal 1.9)
M5_PAD = (3.8, 4.0)

# Fuse terminal: STEIPU ST-303-43H2 (LCSC C48687438). M4 PCB terminal, brass,
# matte tin over nickel, 60 A, screw torque 2.8 N*m. Body 10.5 x 8.0, 6.2 above
# the board (10.2 overall with the 4.0 legs).
# Four legs 1.0 thick x 1.6 wide, 9.5 apart across (x) and 6.4 apart along (y).
# Datasheet: lcsc.com/datasheet/C48687438.pdf (ST-303, 2022-10-20)
M4_BODY = (10.5, 8.0)
M4_H = 6.2
M4_LEG_DX = 9.5
M4_LEG_DY = 6.4
M4_LEG = (1.0, 1.6)
M4_SLOT = (1.5, 2.3)
M4_PAD = (3.0, 3.8)

# ---------------------------------------------------------------- ISO fuse
# Littelfuse 10EV0xx.ZXPISO (bolt-down ISO, 500 V DC, 10-50 A). Datasheet
# outline: 64.0 overall, mounting holes 53.5 +/-0.5 apart, hole 5.3, body
# 37.9 long x 10.31 dia. (Values read from the 10EV+ datasheet text; check
# against the outline drawing before ordering.)
# Mersen MEV55C-S (DS-DCMEV5055-05-0225-EN p.15): slotted tabs 10.0 wide x 0.8
# thick, 4.6 slots, slot centres anywhere from 49.9 to 54.1 apart, 64.0 overall,
# body dia 10.3 sitting 2.9 above the tab plane, 14.1 tall; 8-32 or M4 at 4.7 N*m.
# Littelfuse needs 53.0-54.0 and Mersen 49.9-54.1, so 53.0 suits both.
# Screw pitch is set to 53.0 per Shawn (2026-12-26) so one footprint takes both the
# Mersen and the Littelfuse ISO fuses; 53.0 is inside Littelfuse's 53.5 +/-0.5.
FUSE_PITCH = 53.0
FUSE_L = 64.0
FUSE_BODY = (37.9, 10.31)
FUSE_TAB_W = 13.5

# ---------------------------------------------------------------- outputs
# Each output is a terminal pair for ring-lug jumpers to a TE HVA 280 bulkhead
# header: + on the M5 terminal (SAMZO 91165401D5), - on the M4 terminal (STEIPU
# ST-303-43H2). The different screw sizes are the poka-yoke against swapping
# polarity. Spacing: M5 pads reach 6.65 from centre, M4 pads 6.25, plus the HV
# clearance; 0.6 margin on top.
OUT_PITCH = round(M5_LEG_DX / 2 + M5_PAD[0] / 2 + M4_LEG_DX / 2 + M4_PAD[0] / 2 + HV_CLR + 0.6, 1)
OUT_Y = 12.0             # output terminal row

# ---------------------------------------------------------------- holes
HOLE_D = 4.3             # M4 clearance, non-plated
WASHER_D = 9.0           # M4 DIN 125 washer
HOLE_KEEP_R = WASHER_D / 2 + HV_CLR   # copper-free radius around every screw (7.0)
HOLE_INSET = 6.0

# ---------------------------------------------------------------- floorplan
CH_NAMES = ["A", "B", "C", "D"]
CH_PITCH = 32.0         # M5+ / M4- pads of neighbouring channels keep 2.5 mm
CH_X0 = 20.0             # channel A centre: A- pads clear the top-left perimeter hole
CH_X = [CH_X0 + i * CH_PITCH for i in range(4)]
# Fuses sit directly under their channel's + (M5) terminal, per Shawn 2026-12-26
# ("move fuses to the right to get away from the - terminal").
FUSE_DX = OUT_PITCH / 2
FUSE_X = [x + FUSE_DX for x in CH_X]
# Right edge: channel D's bus-side fuse pads keep HOLE_KEEP_R from the corner screw.
_px = FUSE_X[-1] + M4_LEG_DX / 2 + M4_PAD[0] / 2          # D bus pad right edge
_dy = 0.9                                                  # pad bottom to screw centre, y
BOARD_W = math.ceil((_px + (HOLE_KEEP_R ** 2 - _dy ** 2) ** 0.5 + HOLE_INSET) * 2) / 2

# Copper topology (per Shawn 2026-12-26): HV+ and HV- copper never overlap in plan,
# on either layer, so no + / - pair is separated only by the 1.6 mm laminate. Each
# net is poured identically on both layers. From the top edge down:
#   output terminal row (- M4 / + M5 pairs), labels above it;
#   OUT : per channel, a bar from the + (M5) terminal down to the output-side fuse
#         terminal right below it;
#   HV- : a tooth down from every - (M4) terminal, between the OUT bars, into a
#         band across the middle of the board (under the fuse bodies), which J2
#         feeds from the left. (Was a band over the top of the outputs; moved here
#         to shrink the board, Shawn 2026-12-26.)
#   HV+ : one pour from below the HV- band to the bottom edge, through every
#         bus-side fuse terminal, fed by J1 from the left.
# The HV- band and the HV+ pour get the same height: the current out returns.
CU_W = 10.0                          # minimum bus bar width
OUT_ROT = 90                         # output terminals turned 90 deg: legs run along y, so a
                                     # divider fits between neighbouring terminals
OUT_HX = {"M5": M5_LEG_DY / 2 + M5_PAD[1] / 2, "M4": M4_LEG_DY / 2 + M4_PAD[1] / 2}   # 4.5 / 5.1
OUT_HY = {"M5": M5_LEG_DX / 2 + M5_PAD[0] / 2, "M4": M4_LEG_DX / 2 + M4_PAD[0] / 2}   # 6.95 / 6.25
OUT_Y0 = 13.5                        # top of the + M5 pads: A- pads clear the corner screw keep-out,
                                     # and the labels, warning, name and logo fit above
OUT_Y = OUT_Y0 + OUT_HY["M5"]        # output terminal row
# Each channel's HV- tooth and its OUT bar carry the same current (out and back), so
# they get equal width (Shawn 2026-12-26): tooth + bar + two 2.5 gaps = CH_PITCH.
CH_BAR_W = (CH_PITCH - 2 * HV_CLR) / 2                         # 13.5
NEG_TOOTH = (-8.0 - CH_BAR_W / 2, -8.0 + CH_BAR_W / 2)        # centred on the - terminal (x - 8)
NEG_TOOTH_Y0 = OUT_Y - OUT_HY["M4"] - 0.15                    # tooth top (covers the M4 pads)

_m4_hy = M4_LEG_DY / 2 + M4_PAD[1] / 2                 # unrotated M4 pads reach 5.1 in y
# Output-side fuse terminal: its silk outline clears the + M5 terminal's above it
# (this also keeps the fuse tab, 5.5 past the hole, clear of the M5 body).
_sil = lambda hx, hy: hy + 0.5                         # silk outline half-height from pad reach
FUSE_TOP_Y = math.ceil((OUT_Y + _sil(0, OUT_HY["M5"]) + _sil(0, max(M4_BODY[1] / 2, _m4_hy)) + 0.2) * 2) / 2
FUSE_BOT_Y = FUSE_TOP_Y + FUSE_PITCH # bus-side terminal centre
OUT_X = (NEG_TOOTH[1] + HV_CLR, CH_PITCH + NEG_TOOTH[0] - HV_CLR)   # OUT bar x span rel. to the
                                     # channel centre: 2.5 from the HV- teeth either side
OUT_Y1 = FUSE_TOP_Y + _m4_hy + 0.15  # OUT bottom edge (covers the fuse terminal pads)

BUS_Y0 = FUSE_BOT_Y - _m4_hy         # bus-side fuse pad row
BUS_Y1 = FUSE_BOT_Y + _m4_hy
_PHOLE_CLR = 3.5 + 1.5 + 1.5         # perimeter hole centre inset + hole radius + copper clearance
BOARD_H = math.ceil((BUS_Y1 + _PHOLE_CLR) * 2) / 2   # bottom: bus pads keep 1.5 from the bottom perimeter holes
_e = 2.5                             # EDGE_CLR (defined above)
NEG_BAND_Y0 = OUT_Y1 + HV_CLR        # HV- band top, 2.5 below the OUT bars
_span = (BOARD_H - _e) - NEG_BAND_Y0 - HV_CLR
NEG_BAND_Y1 = NEG_BAND_Y0 + _span / 2 - 1.25   # HV- band vs HV+ pour: equal narrowest
                                     # section (HV+ also loses the fuse-terminal leg holes)
BUS_TOP = NEG_BAND_Y1 + HV_CLR       # HV+ pour top
NEG_X0 = CH_X0 + NEG_TOOTH[0]        # HV- band left end (channel A's tooth)

# Centre screw midway between fuses B and C, on the gap between the HV- band and
# the HV+ pour, so its keep-out takes the same bite out of each.
CENTER_HOLE = ((FUSE_X[1] + FUSE_X[2]) / 2, (NEG_BAND_Y1 + BUS_TOP) / 2)
HOLES = [(HOLE_INSET, HOLE_INSET), (BOARD_W - HOLE_INSET, HOLE_INSET),
         (HOLE_INSET, BOARD_H - HOLE_INSET), (BOARD_W - HOLE_INSET, BOARD_H - HOLE_INSET),
         CENTER_HOLE]

IN_POS_X = 12.0                      # J1 (HV+) and J2 (HV-) in one column (per Shawn 2026-12-26),
IN_X = IN_POS_X                      # right of the left perimeter holes; turned 90 deg, pads +-4.5 in x
IN_ROT = 90
IN_NEG_Y = (NEG_BAND_Y0 + NEG_BAND_Y1) / 2   # J2 in the middle of the HV- band
IN_POS_Y = BUS_TOP + 8.5                     # J1 near the top of the HV+ pour
BUS_X1 = FUSE_X[-1] + M4_LEG_DX / 2 + M4_PAD[0] / 2 + 0.25   # HV+ pour ends at D's bus pads
NEG_X1 = CH_X[-1] + NEG_TOOTH[1]     # HV- band ends at channel D's tooth
BOARD_NAME = "HVBussy"
BOARD_REV = "SAMPLE A"
LOGO_MM = 9.0                        # sad fumo logo size
CU_FILLET = 2.0                      # copper pour corner fillet radius
# Heat-transfer vias between the top and bottom pours (Shawn 2026-12-26): 0.3 drill on
# a 3 mm grid, 0.6 pad (0.15 ring, JLC minimum), tented both sides.
VIA_DRILL = 0.3
VIA_PAD = 0.6
VIA_PITCH = 3.0
VIA_EDGE = 0.3           # via pad edge to the fill edge
VIA_PAD_CLR = 0.5        # via pad edge to any pad

# ---------------------------------------------------------------- divider slots
# Routed slots (Edge.Cuts) for press-fit dielectric divider covers, per Shawn
# 2026-12-26: 3 mm wide x 10 mm long. Copper keeps SLOT_CLR from a slot edge (the
# board's copper-to-edge rule); the outer edge keeps EDGE_CLR by drawing the pours
# inset. A slot is not a conductor, and the divider only lengthens creepage, so
# the net-to-net 2.5 mm is unchanged.
SLOT_W = 3.0
SLOT_L = 10.0
SLOT_CLR = 1.5
PSLOT_IN = 3.5                       # perimeter slot centre from the board edge (2 mm web)
PSLOT_A0 = HOLE_INSET + WASHER_D / 2 + 1.0   # perimeter slot starts just past the corner washer

DIV_RAIL_X0 = 5.6        # divider edge rail centrelines (gen_divider.py): left, inboard of the HV IN labels
DIV_RAIL_Y0 = 12.0       # top, just above the output terminals

def _slots():
    s = []   # (cx, cy, vertical)
    # between every pair of neighbouring output terminals (- / + inside a channel,
    # + / - between channels): centred in the gap between their pads
    xs = []
    for x in CH_X:
        xs += [(x - OUT_PITCH / 2, "M4"), (x + OUT_PITCH / 2, "M5")]
    for (xa, ta), (xb, tb) in zip(xs, xs[1:]):
        s.append(((xa + OUT_HX[ta] + xb - OUT_HX[tb]) / 2, OUT_Y, True))
    # between neighbouring fuses, at mid fuse
    # (B / C has none: the centre screw sits on that line and anchors that divider)
    for xa, xb in zip(FUSE_X, FUSE_X[1:]):
        if abs((xa + xb) / 2 - CENTER_HOLE[0]) > 1:
            s.append(((xa + xb) / 2, (FUSE_TOP_Y + FUSE_BOT_Y) / 2, True))
    # between the HV+ (J1) and HV- (J2) input terminals, across the gap between
    # the HV- strip and the HV+ bus notch (per Shawn 2026-12-26)
    s.append((IN_X, (NEG_BAND_Y1 + BUS_TOP) / 2, False))
    # perimeter: right under the divider's edge rail (per Shawn 2026-12-26: no slim arms
    # out to a peg). Top: on the rail, at the A output fin and the end fin right of D+.
    # Left: on the rail, between A- and J2, and on the J2 / J1 cross wall line.
    # Bottom and right: on the rail beside the corner screws.
    a = PSLOT_A0 + SLOT_L / 2
    s.append((CH_X[0] + 0.3, DIV_RAIL_Y0, False))
    s.append((CH_X[-1] + 15.7, DIV_RAIL_Y0, False))
    for cx in (a, BOARD_W - a):
        s.append((cx, BOARD_H - PSLOT_IN, False))
    s.append((DIV_RAIL_X0, 36.5, True))
    s.append((DIV_RAIL_X0, (NEG_BAND_Y1 + BUS_TOP) / 2, True))
    for cy in (a, BOARD_H - a):
        s.append((BOARD_W - PSLOT_IN, cy, True))
    return s

SLOTS = _slots()          # divider positions (cx, cy, vertical), 10 mm long each

# Each divider is held by one drilled 3 mm NPTH hole for a fir-tree (push-in) peg at
# the divider's centre, in place of a routed slot (cheaper: drilled, not milled;
# Shawn 2026-12-26).
FIRTREE_D = 3.0
# The divider holes are plated (finished 3.0) but tied to no net, per Shawn 2026-12-26:
# the copper barrel and HASL ring give the snap-peg barbs a hard seat that does not
# creep the way bare laminate does. Each ring is a floating conductor; where one sits
# in the gap between two nets, creepage is counted across it as two insulating legs
# (IEC 60664-1 sec. 6.2: each leg >= X = 1.0 mm at pollution degree 2), here
# SLOT_CLR + SLOT_CLR = 3.0 >= HV_CLR.
FIRTREE_PAD = 3.5         # ring 0.25 wide (JLC min annular ring 0.15-0.25)
FIRTREE_HOLES = [(cx, cy) for cx, cy, v in SLOTS]
assert BOARD_H >= BUS_Y1 + SLOT_CLR + PSLOT_IN + SLOT_W / 2, "bottom slots hit the bus pads"
assert abs(BOARD_H - HOLE_INSET - BUS_Y1 - _dy) < 1e-6, "BOARD_W assumes D's bus pad sits _dy above the corner screw"

def summary():
    return {"board": (BOARD_W, BOARD_H), "channels_x": CH_X,
            "fuse_y": (FUSE_TOP_Y, FUSE_BOT_Y), "center_hole": CENTER_HOLE}


if __name__ == "__main__":
    for k, v in summary().items():
        print(f"{k:12s} {v}")
