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
CH_X0 = 30.0             # channel A centre: 5 mm more room between fuse A and the input
                         # terminals (Shawn 2026-12-26); was 20.0 (A- pads vs the top-left slot)
CH_X = [CH_X0 + i * CH_PITCH for i in range(4)]
# Fuses sit directly under their channel's + (M5) terminal, per Shawn 2026-12-26
# ("move fuses to the right to get away from the - terminal"): the output-side
# fuse terminal is then 16 mm from the - terminal and the OUT pour runs straight.
FUSE_DX = OUT_PITCH / 2
FUSE_X = [x + FUSE_DX for x in CH_X]
# Right edge: channel D's bus-side fuse pads keep HOLE_KEEP_R from the corner screw.
_px = FUSE_X[-1] + M4_LEG_DX / 2 + M4_PAD[0] / 2          # D bus pad right edge
_dy = 0.9                                                  # pad bottom to screw centre, y
BOARD_W = math.ceil((_px + (HOLE_KEEP_R ** 2 - _dy ** 2) ** 0.5 + HOLE_INSET) * 2) / 2
BOARD_H = 109.5                      # bus-side fuse pads + 1.5 mm to the bottom perimeter slots
CENTER_HOLE = ((FUSE_X[1] + FUSE_X[2]) / 2, BOARD_H / 2)   # centre screw midway between fuses B and C
HOLES = [(HOLE_INSET, HOLE_INSET), (BOARD_W - HOLE_INSET, HOLE_INSET),
         (HOLE_INSET, BOARD_H - HOLE_INSET), (BOARD_W - HOLE_INSET, BOARD_H - HOLE_INSET),
         CENTER_HOLE]

# Copper topology (per Shawn 2026-12-26): HV+ and HV- copper never overlap in plan,
# on either layer, so no + / - pair is separated only by the 1.6 mm laminate. Each
# net is poured identically on both layers (the board is a stack of two identical
# planar layouts):
# Every conductor is a bus bar of about CU_W wide (per Shawn 2026-12-26: "maintain
# a more constant current carrying cross-section"), widened only where it has to
# cover a terminal's pads:
#   HV- : a CU_W band along the top (below the perimeter slots), a tooth down onto
#         every - (M4) output terminal, and a CU_W strip down the left edge to J2.
#   OUT : per channel, a straight bar from the + (M5) output terminal down to the
#         output-side fuse terminal right below it.
#   HV+ : a CU_W band through the bus-side fuse terminals, and a CU_W leg up to J1.
CU_W = 10.0                          # target bus bar width, both layers (2 oz)
OUT_ROT = 90                         # output terminals turned 90 deg: legs run along y, so a
                                     # divider slot fits between neighbouring terminals
OUT_HX = {"M5": M5_LEG_DY / 2 + M5_PAD[1] / 2, "M4": M4_LEG_DY / 2 + M4_PAD[1] / 2}   # 4.5 / 5.1
OUT_HY = {"M5": M5_LEG_DX / 2 + M5_PAD[0] / 2, "M4": M4_LEG_DX / 2 + M4_PAD[0] / 2}   # 6.95 / 6.25
NEG_BAND_Y0 = 6.5                    # HV- band top: 1.5 below the top perimeter slots (2.0..5.0)
NEG_W = CU_W + 5.0                   # HV- return (band + strip) widened 5 mm (Shawn 2026-12-26)
NEG_BAND_Y1 = NEG_BAND_Y0 + NEG_W    # HV- band bottom edge
OUT_Y0 = NEG_BAND_Y1 + HV_CLR        # OUT top edge, 2.5 below the HV- band
OUT_Y = OUT_Y0 + OUT_HY["M5"]        # output terminal row: + M5 pads start at OUT_Y0 (26.0)
NEG_TOOTH_Y1 = OUT_Y + OUT_HY["M4"] + 0.15   # HV- tooth bottom edge (covers the M4 pads)
# Each channel's HV- tooth and its OUT bar carry the same current (out and back), so
# they get equal width (Shawn 2026-12-26): tooth + bar + two 2.5 gaps = CH_PITCH.
CH_BAR_W = (CH_PITCH - 2 * HV_CLR) / 2                         # 13.5
NEG_TOOTH = (-8.0 - CH_BAR_W / 2, -8.0 + CH_BAR_W / 2)        # centred on the - terminal (x - 8)
NEG_STRIP_X0 = 7.0                   # HV- strip x span: from the left of J2's pads, NEG_W wide
NEG_STRIP_X1 = NEG_STRIP_X0 + NEG_W

_m4_hy = M4_LEG_DY / 2 + M4_PAD[1] / 2                 # unrotated M4 pads reach 5.1 in y
# Output-side fuse terminal: its silk outline clears the + M5 terminal's above it
# (this also keeps the fuse tab, 5.5 past the hole, clear of the M5 body).
_sil = lambda hx, hy: hy + 0.5                         # silk outline half-height from pad reach
FUSE_TOP_Y = math.ceil((OUT_Y + _sil(0, OUT_HY["M5"]) + _sil(0, max(M4_BODY[1] / 2, _m4_hy)) + 0.2) * 2) / 2
FUSE_BOT_Y = FUSE_TOP_Y + FUSE_PITCH # bus-side terminal centre
OUT_X = (NEG_TOOTH[1] + HV_CLR, CH_PITCH + NEG_TOOTH[0] - HV_CLR)   # OUT bar x span rel. to the
                                     # channel centre: 2.5 from the HV- teeth either side (16.4 wide)
OUT_Y1 = FUSE_TOP_Y + _m4_hy + 0.15  # OUT bottom edge (covers the fuse terminal pads)

BUS_Y0 = FUSE_BOT_Y - _m4_hy         # HV+ band: the bus-side fuse pad row (10.2 wide)
BUS_Y1 = FUSE_BOT_Y + _m4_hy

IN_POS_X = 12.0                      # J1 (HV+) and J2 (HV-) in one column (per Shawn 2026-12-26),
IN_X = IN_POS_X                      # right of the left perimeter slots; turned 90 deg, pads +-4.5 in x
IN_ROT = 90
IN_POS_Y = BUS_Y0 - 7.5              # J1 sits just above the HV+ band
IN_NEG_Y = 47.5                      # HV- input terminal centre, in the left strip
NEG_STRIP_Y1 = IN_NEG_Y + 8.5        # HV- left strip stops just below J2's pads (no copper past the last load)
BUS_JY = IN_POS_Y - 8.5              # HV+ leg top, just above J1's pads
BUS_LEG = (IN_POS_X - CU_W / 2, IN_POS_X + CU_W / 2)   # HV+ leg x span
BUS_X1 = FUSE_X[-1] + M4_LEG_DX / 2 + M4_PAD[0] / 2 + 0.25   # HV+ band ends at D's bus pads
NEG_X1 = CH_X[-1] + NEG_TOOTH[1]     # HV- band ends at channel D's tooth
BOARD_NAME = "HVBussy"
BOARD_REV = "SAMPLE A"
LOGO_MM = 9.0                        # sad fumo logo size on the HV- band
CU_FILLET = 2.0                      # copper pour corner fillet radius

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
    for xa, xb in zip(FUSE_X, FUSE_X[1:]):
        s.append(((xa + xb) / 2, (FUSE_TOP_Y + FUSE_BOT_Y) / 2, True))
    # between the HV+ (J1) and HV- (J2) input terminals, across the gap between
    # the HV- strip and the HV+ bus notch (per Shawn 2026-12-26)
    s.append((IN_X, (NEG_STRIP_Y1 + BUS_JY) / 2, False))
    # perimeter, both edges beside every corner screw
    a = PSLOT_A0 + SLOT_L / 2
    for cx in (a, BOARD_W - a):
        for cy in (PSLOT_IN, BOARD_H - PSLOT_IN):
            s.append((cx, cy, False))
    for cx in (PSLOT_IN, BOARD_W - PSLOT_IN):
        for cy in (a, BOARD_H - a):
            s.append((cx, cy, True))
    return s

SLOTS = _slots()          # divider positions (cx, cy, vertical), 10 mm long each

# Each divider is held by one drilled 3.3 mm NPTH hole (M3 Plastite screw) at
# the divider's centre, in place of a routed slot (cheaper: drilled, not milled;
# Shawn 2026-12-26).
FIRTREE_D = 3.3                      # M3 Plastite (thread-forming) screw clearance, Shawn 2026-12-26
# HV+ is one big pour (per Shawn 2026-12-26: "make that copper big for a 120A
# ampacity"): from below the HV- strip and the centre screw keep-out down to the
# bottom edge, J1 to channel D. IPC-2221 needs ~28 mm of 2 x 2 oz for 120 A at a
# 20 C rise; this gives ~42 mm (less the fuse-terminal leg holes).
BUS_TOP = math.ceil(max(NEG_STRIP_Y1 + HV_CLR, CENTER_HOLE[1] + HOLE_KEEP_R) * 2) / 2
FIRTREE_HOLES = [(cx, cy) for cx, cy, v in SLOTS]
assert BOARD_H >= BUS_Y1 + SLOT_CLR + PSLOT_IN + SLOT_W / 2, "bottom slots hit the bus pads"
assert abs(BOARD_H - HOLE_INSET - BUS_Y1 - _dy) < 1e-6, "BOARD_W assumes D's bus pad sits _dy above the corner screw"

def summary():
    return {"board": (BOARD_W, BOARD_H), "channels_x": CH_X,
            "fuse_y": (FUSE_TOP_Y, FUSE_BOT_Y), "center_hole": CENTER_HOLE}


if __name__ == "__main__":
    for k, v in summary().items():
        print(f"{k:12s} {v}")
