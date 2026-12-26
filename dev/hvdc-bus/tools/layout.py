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
# Input: SAMZO 9118535TD5 (LCSC C47121895). M5 PCB solder terminal, T2 copper,
# tin plated. Body 11.3 x 9.0, 8.5 above the board (12.0 incl. 3.5 pins).
# Four legs 1.2 thick x 1.7 wide; maker layout: legs 10.1 apart (x) and 5.0
# apart (y). 120 A overload rating, screw torque 2.8 N*m.
# Datasheet: lcsc.com/datasheet/C47121895.pdf (drawing 911C-P097 rev A1)
M5_BODY = (11.3, 9.0)
M5_H = 8.5
M5_LEG_DX = 10.1
M5_LEG_DY = 5.0
M5_LEG = (1.2, 1.7)      # leg section, x by y
# A 1.2 x 1.7 tab only clears a round-ended plated slot 1.7 wide if the slot is
# >= 2.3 long (corner check); 2.5 leaves margin for JLC's +/-0.15 slot tolerance.
M5_SLOT = (1.7, 2.5)
M5_PAD = (3.2, 4.0)

# Fuse terminal: STEIPU ST-303-43H2 (LCSC C48687438). M4 PCB terminal, brass,
# matte tin over nickel, 60 A, screw torque 2.8 N*m. Body 10.5 x 8.0, 10.2 tall.
# Four legs 1.0 thick x 1.6 wide, 9.5 apart across (x) and 6.4 apart along (y).
# Datasheet: lcsc.com/datasheet/C48687438.pdf (ST-303, 2022-10-20)
M4_BODY = (10.5, 8.0)
M4_H = 10.2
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
# header: + on the M5 terminal (SAMZO 9118535TD5), - on the M4 terminal (STEIPU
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
CH_X0 = 28.0             # channel A centre: A+ pads clear the corner screw keep-out
CH_X = [CH_X0 + i * CH_PITCH for i in range(4)]
# Centre screw sits midway between B and C; with four equal channels the board is
# then symmetric about it, so the right margin equals CH_X0.
BOARD_W = CH_X[1] + CH_X[2]
BOARD_H = 104.0
CENTER_HOLE = (BOARD_W / 2, BOARD_H / 2)
HOLES = [(HOLE_INSET, HOLE_INSET), (BOARD_W - HOLE_INSET, HOLE_INSET),
         (HOLE_INSET, BOARD_H - HOLE_INSET), (BOARD_W - HOLE_INSET, BOARD_H - HOLE_INSET),
         CENTER_HOLE]

FUSE_BOT_Y = 86.0                    # bus-side terminal centre
FUSE_TOP_Y = FUSE_BOT_Y - FUSE_PITCH # output-side terminal centre (43.5)

BUS_Y0 = 76.0                        # HV+ bus band top edge (both layers)
RET_Y1 = 66.0                        # HV- return pour bottom edge (bottom layer)
OUT_Y1 = FUSE_TOP_Y + 7.0            # output pour bottom edge (top layer)
OUT_HALF = 14.5                      # output pour half width

IN_X = 12.0
IN_POS_Y = 84.0                      # HV+ input terminal centre
IN_NEG_Y = 30.0                      # HV- input terminal centre
NEG_STRIP_X1 = 18.7                  # top-layer HV- strip right edge at the input


def summary():
    return {"board": (BOARD_W, BOARD_H), "channels_x": CH_X,
            "fuse_y": (FUSE_TOP_Y, FUSE_BOT_Y), "center_hole": CENTER_HOLE}


if __name__ == "__main__":
    for k, v in summary().items():
        print(f"{k:12s} {v}")
