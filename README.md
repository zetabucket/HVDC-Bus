# HVDC-Bus

<img width="640" height="480" alt="image" src="https://github.com/user-attachments/assets/cf10c1cc-61e2-4364-a6f5-4257e49523a8" />

I am used to reusing and hijacking BMW 61278873464 SME modules
- Low cost salvage, ~$300. Less than the cost for us to buy AEVA or rincon 250A contactors on their own.
- Mildly integrated: tight packaging, all COTS, discretely harnessed
- Overbuilt, 80sqmm+ current xsection AND cooled with 8mm SAE J2044 fittings!
- Easy to modify: COTS molex duraclik, 1.25 board connects, TE BCon HV connects primary bus control.

I use it for DCFC, Pyros, main thermal fusing, and dcfc contacts. It also has a second set of downstream precharged terminals that are used for ancillaries. BMW has this as a separate module in the iX, i4 engine bay. Since we ain't using that, I have to redesign the same features in the aggregate. 

This HV expansion module is a dumb 500V capable bus with ISO fuses and return circuit for the following:
- OBC charge current in
- DCDC charge current out
- Compressor out
- PTC heater

Core components consist of:
- M5 threaded HV+ and - connects. Terminal: C47121895
- ISO surface mount fuses. Mersen MEV55C-S, Littlefuse 10EV030.ZXPISO, and equivalent footprint fuses. Terminal: C48687438 ^^
- 2oz copper and 155Tg FR4 to squeeze the most ampacity out of easy to procure pcb stacks
