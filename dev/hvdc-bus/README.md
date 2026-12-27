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
| Board | 148.5 x 104.5 mm, 2 layers, 2 oz, 1.6 mm FR4 |
| Input (left edge) | J1 HV+ and J2 HV-: SAMZO 91165401D5 M5 PCB terminals (LCSC C54451086), 60 A, 2.5 N*m, 6.5 mm above the board |
| Outputs (top edge) | A, B, C, D, left to right. Each is a terminal pair for ring-lug jumpers to a TE HVA 280 bulkhead header: + on an M5 terminal (J3/5/7/9, SAMZO 91165401D5), - on an M4 terminal (J4/6/8/10, STEIPU ST-303-43H2, 6.2 mm above the board, so the M4 and M5 tops are level within 0.3 mm) 16 mm apart. The different screw sizes are the poka-yoke against crossing polarity |
| Fuses | F1-F4: ISO bolt-down fuses (Littelfuse 10EV ZXPISO or the Mersen equivalent), screw pitch 53.0 mm, each held by two STEIPU ST-303-43H2 M4 PCB terminals (XT1-XT8, LCSC C48687438) |
| Mounting | Five M4 screws: four corners and the board centre. Every hole has a 7.0 mm copper-free radius on both layers (9 mm washer + 2.5 mm) |

| Output | Load (RX-7 plan) | Suggested fuse |
|---|---|---|
| A | OBC in, Volt Gen2 3.6 kW, about 9.4 A | 10EV020.ZXPISO |
| B | DC-DC out, Volt Gen2, about 8 A | 10EV020.ZXPISO |
| C | Compressor, Denso ES34C, about 17 A | 10EV030.ZXPISO |
| D | PTC heater, 5-7 kW, about 23 A | 10EV040.ZXPISO |

## Copper
Every net is poured identically on both layers, and HV+ and HV- copper never overlap in plan, so no + / - pair is separated only by the 1.6 mm laminate.
Each conductor is a bus bar about 10 mm wide (`layout.CU_W`) on both layers of 2 oz copper, widened only where it covers a terminal. By IPC-2221 (outer layers, both layers together) that is about 40 / 55 / 66 A at a 10 / 20 / 30 C rise.
- **HV+ bus:** a 10.2 mm band through the bus-side fuse terminals, and a 10 mm leg up to J1.
- **Fused outputs:** per channel, a straight 9.4 mm bar from the + (M5) terminal down to the output-side fuse terminal right below it.
- **HV- return:** a 10 mm band along the top below the perimeter slots, a 10.6 mm tooth down onto every - (M4) terminal, and a 10 mm strip down the left edge to J2.
- **Spacing (500 V design):** 2.5 mm between nets on any layer and from copper to any screw washer (IPC-2221B B2, 301-500 V: 2.5 mm; IEC 60664-1 table F.4, printed wiring, pollution degree 2, 500 V: 2.5 mm). Copper is 2.5 mm from the board edge. The RX-7 pack peaks at 454 V.

## Open items (v0.1)
1. **HVA 280 PCB header footprint.** Outputs are M5/M4 terminal pairs for jumpers to bulkhead HVA 280 headers (TE 2103124 family, panel-mounted on four M4 holes). A PCB-mount HVA 280 header option still needs its part number and drawing.
2. **Key C.** The 2103124 drawing lists keys A, B, D, E and F, with no C. Pick the fourth key (E?) or confirm a C variant exists.
3. **Fuse hole vs screw.** The 10EV ZXPISO holes are 5.3 mm (M5 size), but ST-303-43H2 is an M4 terminal. An M4 screw with a washer works; ST-303-53H2 is the M5 version of the same terminal if you'd rather match. The 13.5 mm tab width came from datasheet text, not the drawing.
4. **Voltage rating.** The board is laid out for 500 V DC, which matches the fuses (10EV 500 V, MEV55C 550 V) and the 454 V RX-7 pack. It is not suitable for an 800 V system.
5. **Fuse pitch 53.0 mm** so one footprint takes both the Mersen MEV55C-S and the Littelfuse 10EV ZXPISO. Mersen's slotted tabs take any pitch from 49.9 to 54.1 mm; Littelfuse gives 53.5 ±0.5 mm, so 53.0 suits both. The Mersen datasheet calls for an 8-32 or M4 bolt at 4.7 N*m, which is above the ST-303's 2.8 N*m rating: tighten to the terminal's limit, or find a terminal rated for 4.7 N*m.
6. **Press-fit divider covers.** 19 routed slots, each 3 x 10 mm, take press-fit dielectric dividers: 7 between neighbouring output terminals (between + and - in each channel, and between channels), 3 between the fuses, 8 around the perimeter, two beside each corner screw, and 1 between the HV+ and HV- input terminals. Positions are in `layout.SLOTS`. Copper stays 1.5 mm from a slot edge (the board's copper-to-edge rule); the outer edge keeps 2.5 mm. The output terminals are turned 90 deg so a slot fits between them. Check the divider design against these positions before ordering.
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
