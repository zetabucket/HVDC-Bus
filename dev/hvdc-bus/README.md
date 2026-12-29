# HVDC-Bus v0.1: PCBA design notes

A passive HV expansion board for the aux branches that the BMW SME no longer
feeds once it is reused: OBC in, DC-DC out, e-compressor, PTC heater. One HV+
and HV- input, four individually fused outputs, nothing active.

> **Safety-critical: HV isolation.** This board carries pack voltage. The
> spacings below are a starting point, not a certification. Hipot-test every
> built board (see "Bring-up") before it sees a pack.

![top](docs/hvdc_bus_top.png)

## Floorplan
| Item | Choice |
|---|---|
| Board | 149.9 x 99 mm (5 mm extra margin on the left only; the right edge is set by the 1 kV screw keep-out, Shawn 2026-12-27), corners R6 concentric with the corner screws, 2 layers, 2 oz, 1.6 mm FR4 |
| Input (left edge) | J1 HV+ and J2 HV-: SAMZO 91165401D5 M5 PCB terminals (LCSC C54451086), 60 A, 2.5 N*m, 6.5 mm above the board |
| Outputs (top edge) | A, B, C, D, left to right. Each is a terminal pair for ring-lug jumpers to a TE HVA 280 bulkhead header: + on an M5 terminal (J3/5/7/9, SAMZO 91165401D5), - on an M4 terminal (J4/6/8/10, STEIPU ST-303-43H2, 6.2 mm above the board, so the M4 and M5 tops are level within 0.3 mm) 16 mm apart. The different screw sizes are the poka-yoke against crossing polarity |
| Fuses | F1-F4: ISO bolt-down fuses (Littelfuse 10EV ZXPISO or the Mersen equivalent), screw pitch 53.0 mm, each held by two STEIPU ST-303-43H2 M4 PCB terminals (XT1-XT8, LCSC C48687438) |
| Mounting | Five M3 screws: four corners and the board centre. Copper keeps 2.5 mm from the washer pad (6.0 mm radius); the two right-hand screws keep 5.0 mm (8.5 mm radius), 1 kV creepage per IEC 60664-1, pollution degree 2, material group III |

| Output | Load (RX-7 plan) | Suggested fuse |
|---|---|---|
| A | OBC in, Volt Gen2 3.6 kW, about 9.4 A | 10EV020.ZXPISO |
| B | DC-DC out, Volt Gen2, about 8 A | 10EV020.ZXPISO |
| C | Compressor, Denso ES34C, about 17 A | 10EV030.ZXPISO |
| D | PTC heater, 5-7 kW, about 23 A | 10EV040.ZXPISO |

## Copper
Every net is poured identically on both layers, and HV+ and HV- copper never overlap in plan, so no + / - pair is separated only by the 1.6 mm laminate.
Copper is 2 oz on both layers; `tools/gen_xsection.py` measures the real fills and writes `docs/hvdc_bus_xsection.png`. Ampacity is IPC-2221 (outer layers) applied once to the combined section of both layers, not rated per layer and summed (that ignores the layers heating each other and overstates by about 20 %); 155 Tg FR4 allows a 40 C rise. The 60 A input terminals, not the copper, set the board's rating.
- **HV- return:** a 13.5 mm tooth down from every - (M4) terminal, between the output bars, into a band across the middle of the board under the fuse bodies, fed by J2 from the left. Narrowest about 25.6 mm (at the centre screw), about 126 A at a 40 C rise.
- **HV+ bus:** one pour from below the HV- band to the bottom edge, through every bus-side fuse terminal, fed by J1. Narrowest about 22.9 mm, through fuse A's terminal holes (B+C+D loads), about 117 A at a 40 C rise.
- **Fused outputs:** per channel, a 13.5 mm bar from the + (M5) terminal down to the output-side fuse terminal (one channel, 30 A max in use), about 80 A at 40 C.
- The centre screw sits on the gap between the HV- band and the HV+ pour, midway between fuses B and C, so its keep-out takes the same bite from each; it also anchors the B/C divider (no divider hole there).
- **Spacing (500 V design):** 2.5 mm between nets on any layer and from copper to any screw washer (IPC-2221B B2, 301-500 V: 2.5 mm; IEC 60664-1 table F.4, printed wiring, pollution degree 2, 500 V: 2.5 mm). Copper is 2.5 mm from the board edge. The RX-7 pack peaks at 454 V.

## Open items (v0.1)
1. **HVA 280 PCB header footprint.** Outputs are M5/M4 terminal pairs for jumpers to bulkhead HVA 280 headers (TE 2103124 family, panel-mounted on four M4 holes). A PCB-mount HVA 280 header option still needs its part number and drawing.
2. **Key C.** The 2103124 drawing lists keys A, B, D, E and F, with no C. Pick the fourth key (E?) or confirm a C variant exists.
3. **Fuse hole vs screw.** The 10EV ZXPISO holes are 5.3 mm (M5 size), but ST-303-43H2 is an M4 terminal. An M4 screw with a washer works; ST-303-53H2 is the M5 version of the same terminal if you'd rather match. The 13.5 mm tab width came from datasheet text, not the drawing.
4. **Voltage rating.** The board is laid out for 500 V DC, which matches the fuses (10EV 500 V, MEV55C 550 V) and the 454 V RX-7 pack. It is not suitable for an 800 V system.
5. **Fuse pitch 53.0 mm** so one footprint takes both the Mersen MEV55C-S and the Littelfuse 10EV ZXPISO. Mersen's slotted tabs take any pitch from 49.9 to 54.1 mm; Littelfuse gives 53.5 ±0.5 mm, so 53.0 suits both. The Mersen datasheet calls for an 8-32 or M4 bolt at 4.7 N*m, which is above the ST-303's 2.8 N*m rating: tighten to the terminal's limit, or find a terminal rated for 4.7 N*m.
6. **Base and divider screws.** Check the boss pilots against the chosen screw and resin before tooling (EJOT PT K40 / K30 in PC: pilot 0.8 d, boss 2 d).
7. **HVIL.** The bulkhead headers carry HVIL; it is harnessed off-board, not routed on this board.
8. **Schematic.** None yet; the board is generated straight from `tools/netlist.py`.

## Bring-up
1. Visually check the solder fillets on all eight fuse-terminal legs and both input terminals.
2. Hipot each net pair (HV+ to HV-, each output to HV-, every net to the mounting screws), with no fuses fitted. A typical level for a 450 V system is 1.5 to 2 kV DC for 60 s, leakage under 1 mA, with no breakdown.
3. Torque the fuse screws (M4, 2.8 N*m) and the input and + output terminals (M5, 2.5 N*m).

## Building
Needs KiCad 7+ (`pcbnew` Python module and `kicad-cli`); the PNG previews need node and playwright.
```
cd dev/hvdc-bus/tools
python3 gen_3d.py       # STEP models (cadquery), only when a part changes
python3 gen_footprints.py
python3 gen_pcb.py      # must print 0 / 0 / 0 for violations, unconnected and footprint errors
python3 gen_outputs.py  # fab/gerbers, fab/JLCPCB_upload (zip, BOM, CPL), docs/*.png incl. KiCad 3D renders
python3 gen_viewer.py   # optional: docs/hvdc_bus_3d.html, three.js preview
```
JLCPCB: upload the three files in `fab/JLCPCB_upload/`. Order 2 layers, 2 oz outer copper. The CPL origin is the board's bottom-left corner. The fuses are hand-fit and not in the JLC BOM.

## Sources
- SAMZO 91165401D5 drawing: lcsc.com/datasheet/C54451086.pdf (91165-P025)
- STEIPU ST-303 drawing: lcsc.com/datasheet/C48687438.pdf
- Littelfuse 10EV+ datasheet (ZXPISO outline values)
- TE 2103124 customer drawing (HVA 280 2P header assembly with HVIL)

## Base and divider (moulded, 3 deg draft)

`tools/gen_mech.py` -> `mech/hvdc_bus_base.*` and `mech/hvdc_bus_divider.*` (STEP + STL), copies in
`kicad/HVDCBus.3dshapes/` for the renders `docs/hvdc_bus_mech_{iso,top,under}.png`. Run after `gen_pcb.py`; it checks
both parts against the parts' envelopes and the board (must be 0).

- **Base:** 8 mm overall, the length of the SPIROL M5 limiter (Shawn 2026-12-28): 2 mm floor 2.9 mm under the board
  (the terminal legs reach 2.4 mm below it, 0.5 mm clear), 1.5 mm ribs under the floor, screw bosses run to the rib tips, the board inset in a pocket (Shawn 2026-12-28): a 2 mm pocket wall rises to a 2 mm deck
  level with the board's top face, so the divider's flange and web seat plane to plane on z = 0 (about 5400 mm2 of deck);
  the deck is open and ribbed underneath, the divider screw bosses run from the floor level up to it, and four
  corner ears for M5 bolts into the outer IP67 enclosure on a 168 x 117 mm pattern (whole mm, centred on the board); the outline is a straight-sided rectangle through the ears, each corner radiused concentric with its ear (no lobes). Under the floor,
  5 mm deep, 1.5 mm drafted ribs laid on the load paths for vibration stiffness: a rim, a star from the centre screw
  through each corner PCB screw to each ear and to each edge midpoint, a diamond joining the edge midpoints, and stubs
  from the divider screw bosses to the rim. Each ear is a 13.7 mm column (2.5 mm wall) from the rib tips (the face on
  the enclosure) up 8 mm, with a SPIROL CL600 knurled aluminium press-in compression limiter, CMPL 5 X 8 AK CL600, in
  an 8.69 mm hole (SPIROL CL600 table: hole 8.64-8.74, any taper inside that band, so the hole has 0.3 deg, not 3).
  PCB bosses 6.4 mm OD (2 mm wall). Every face is drafted: 3 deg on walls and ribs, 1 deg on the screw pilots.
  R1.2 in plan wherever a rib meets a rib, the rim or an ear column. Drawing note for the toolmaker: R1.2 at every
  rib root (rib to floor); the generator's CAD kernel can't fillet these on the faceted geometry, so they are not in
  the STEP. About 187 x 139 x 11 mm, 72 g in PC. The rib layout follows the load paths but has not had a modal (FE) check.
- **Divider cover and flange:** the board margin between the divider's rail and its skirt is filled with a 1.5 mm
  web on the board face, with windows only over the silkscreen (fuse labels, + / -, HV IN; 0.6 mm round each item,
  read from the board) and the corner screws. A 2 mm flange at the lug level runs out to the base's outline, notched
  R8 round each M5 ear for the washer and a socket. The lug screw holes have 1 deg draft. Divider about 99 g in PC.
  Walls and full-height ribs are 30 mm tall and 3 mm thick at mid height (4.6 mm at the foot after draft), with a 0.5 mm x 2 mm
  solder relief in the foot wherever one passes a terminal pad; every full-height wall, rib, corner arc and the bottom rail is the same
  3 mm (Shawn 2026-12-28); the centre screw tube is a 3 mm ring tangent to the B/C walls (bore 5.0 at the board). The walls round HV- IN and HV+ IN (HV+ IN label centred on J1) and the walls between
  output channels run on over the margin to the skirt; the wall under J1 stops at the bottom-left screw ring. The centre label window has a wall at the top; the screw tube closes it below. Walls run straight rail to rail (no jogs); the cross ribs in the - channels are evenly spaced (about 13.6 mm; the centre channel only below the screw), and only
  those under the fuse bodies run low across the fuse channels. The input strip has a cell per terminal (walls
  under the A- pocket, hugging J2 above and below, between J2 and J1, under J1). A rail-height ring sits concentric round each corner screw, blended into the skirt with R2 fillets.
  Label windows: one per channel (convex hull of its labels), R1 on every cutout corner. Margin bridges sit in line with the walls
  and ribs inside the frame, dropped where they would cross a window.
- **Cover screws / tie-downs:** eight, two per edge (Shawn 2026-12-28). Top: on the walls between channels A/B
  and C/D, each able to carry a screw-mount cable-tie base for two channels' cables; left: at J2 and J1 for the input
  cables; bottom 40 mm and right 30 mm in from the corners.
- **PCB to base:** five M3 class thread-forming screws for plastic (EJOT PT K30 or Plastite #4, ~M3 x 8) through the
  plated M3 holes into bosses (OD 6.4, pilot 2.4, blind).
- **Divider:** the barrier fins, web and ribs (one potential per cell, two walls per fuse), tied by low bridges over
  the board margin (between the labels) to a skirt just outside the board edge that stands on the base floor. Eleven
  lugs (4 top, 3 left, 2 right, 2 bottom) take M3 class plastites (EJOT PT K30, ~M3 x 8) into base bosses (OD 6, pilot 2.4). No holes in the board.
- 3 deg draft on every moulded side wall; the base's under-floor ribs draft downward.

## Thermal vias

741 vias, 0.3 mm drill / 0.6 mm pad, tented, on a 3 mm grid, stitching the top and bottom pour of every net
(HV- 370, HV+ 303, OUT_x 14-18 each). `gen_pcb.add_thermal_vias()` places one wherever both layers' fill of its net
cover it with 0.3 mm to spare and it keeps 0.5 mm from every pad.

## Mounting holes

The five M3 holes are plated (3.4 finished) with a 7 mm pad on both faces, the size of the DIN 125 washer, for a hard
clamp face that won't creep like bare laminate. No net: the pad is at chassis potential through the screw. HV copper
keeps 2.5 mm from the pad (the 6.0 mm keep-out radius); 5.0 mm (8.5 mm) at the two right-hand screws.
