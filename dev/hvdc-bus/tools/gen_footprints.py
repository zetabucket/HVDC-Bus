"""Write the custom footprints to kicad/HVDCBus.pretty (KiCad 7 s-expression text)."""
import os
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "kicad", "HVDCBus.pretty"))


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def rect(layer, x0, y0, x1, y1, w=0.12):
    return (f'  (fp_rect (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) '
            f'(stroke (width {f(w)}) (type default)) (fill none) (layer "{layer}"))\n')


def line(layer, x0, y0, x1, y1, w=0.12):
    return (f'  (fp_line (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) '
            f'(stroke (width {f(w)}) (type default)) (layer "{layer}"))\n')


def circle(layer, cx, cy, r, w=0.12):
    return (f'  (fp_circle (center {f(cx)} {f(cy)}) (end {f(cx + r)} {f(cy)}) '
            f'(stroke (width {f(w)}) (type default)) (fill none) (layer "{layer}"))\n')


def text(kind, s, x, y, layer, size=1.0, hide=False):
    h = " hide" if hide else ""
    return (f'  (fp_text {kind} "{s}" (at {f(x)} {f(y)}) (layer "{layer}"){h}\n'
            f'    (effects (font (size {f(size)} {f(size)}) (thickness {f(size * 0.15)}))))\n')


def slot_pad(num, x, y, slot, pad):
    return (f'  (pad "{num}" thru_hole oval (at {f(x)} {f(y)}) (size {f(pad[0])} {f(pad[1])}) '
            f'(drill oval {f(slot[0])} {f(slot[1])}) (layers "*.Cu" "*.Mask"))\n')


def head(name, descr, attr="through_hole"):
    return (f'(footprint "{name}" (version 20221018) (generator pcbnew)\n  (layer "F.Cu")\n'
            f'  (descr "{descr}")\n  (attr {attr})\n')


def save(name, body):
    with open(os.path.join(OUT, name + ".kicad_mod"), "w") as fh:
        fh.write(body + ")\n")


def four_leg(name, descr, dx, dy, slot, pad, body, h_note):
    s = head(name, descr)
    s += text("reference", "REF**", 0, -body[1] / 2 - 1.5, "F.Fab")
    s += text("value", name, 0, body[1] / 2 + 1.5, "F.Fab")
    n = 1
    for sy in (-1, 1):
        for sx in (-1, 1):
            s += slot_pad(n, sx * dx / 2, sy * dy / 2, slot, pad)
            n += 1
    bx, by = body[0] / 2, body[1] / 2
    s += rect("F.Fab", -bx, -by, bx, by, 0.1)
    cx = max(bx, dx / 2 + pad[0] / 2) + 0.5
    cy = max(by, dy / 2 + pad[1] / 2) + 0.5
    s += rect("F.SilkS", -cx + 0.1, -cy + 0.1, cx - 0.1, cy - 0.1, 0.15)
    s += rect("F.CrtYd", -cx, -cy, cx, cy, 0.05)
    s += text("user", h_note, 0, 0, "F.Fab", 0.8)
    return s


def main():
    os.makedirs(OUT, exist_ok=True)
    save("SAMZO_9118535TD5_M5", four_leg(
        "SAMZO_9118535TD5_M5", "SAMZO 9118535TD5 M5 PCB terminal, 11.3x9.0, LCSC C47121895",
        L.M5_LEG_DX, L.M5_LEG_DY, L.M5_SLOT, L.M5_PAD, L.M5_BODY, "M5"))
    save("STEIPU_ST-303_M4", four_leg(
        "STEIPU_ST-303_M4", "STEIPU ST-303-43H2 M4 PCB terminal, 10.5x8.0, LCSC C48687438",
        L.M4_LEG_DX, L.M4_LEG_DY, L.M4_SLOT, L.M4_PAD, L.M4_BODY, "M4"))

    # ISO fuse outline: no pads, origin at the bus-side hole, fuse runs toward -y.
    s = head("ISO_Fuse_53.5", "Littelfuse 10EV ZXPISO bolt-down fuse outline, holes 53.5 apart",
             "board_only exclude_from_pos_files exclude_from_bom")
    p = L.FUSE_PITCH
    s += text("reference", "REF**", 7.5, -p / 2 - 3, "F.SilkS", 1.2)
    s += text("value", "fuse", 7.5, -p / 2 + 3, "F.Fab", 1.0)
    bl, bd = L.FUSE_BODY
    s += rect("F.SilkS", -bd / 2, -p / 2 - bl / 2, bd / 2, -p / 2 + bl / 2, 0.15)
    s += rect("F.Fab", -L.FUSE_TAB_W / 2, -p / 2 - L.FUSE_L / 2, L.FUSE_TAB_W / 2, -p / 2 + L.FUSE_L / 2, 0.1)
    s += circle("F.Fab", 0, 0, 2.65, 0.1) + circle("F.Fab", 0, -p, 2.65, 0.1)
    save("ISO_Fuse_53.5", s)

    # Output jumper pads: pad 1 = fused +, pad 2 = HV-. Origin between the pads.
    s = head("HVA280_Jumper_Pads", "Wire pads for jumpers to a TE HVA 280 2-position bulkhead header")
    d = L.OUT_PITCH / 2
    for n, x in ((1, -d), (2, d)):
        s += (f'  (pad "{n}" thru_hole circle (at {f(x)} 0) (size {f(L.OUT_PAD)} {f(L.OUT_PAD)}) '
              f'(drill {f(L.OUT_DRILL)}) (layers "*.Cu" "*.Mask"))\n')
    s += text("reference", "REF**", 0, 5.0, "F.Fab", 1.0)
    s += text("value", "HVA280", 0, 6.5, "F.Fab", 1.0, hide=True)
    s += text("user", "+", -d, -4.8, "F.SilkS", 2.5)
    s += text("user", "-", d, -4.8, "F.SilkS", 2.5)
    s += rect("F.CrtYd", -d - 3.2, -3.2, d + 3.2, 3.2, 0.05)
    save("HVA280_Jumper_Pads", s)

    # M4 mounting hole, non-plated, with the copper-free ring drawn on Fab/silk.
    s = head("MountingHole_M4_HV", "M4 NPTH, 9 mm washer + 5 mm HV clearance ring",
             "exclude_from_pos_files exclude_from_bom")
    s += (f'  (pad "" np_thru_hole circle (at 0 0) (size {f(L.HOLE_D)} {f(L.HOLE_D)}) '
          f'(drill {f(L.HOLE_D)}) (layers "*.Cu" "*.Mask"))\n')
    s += text("reference", "REF**", 0, -6, "F.Fab", 1.0, hide=True)
    s += text("value", "M4", 0, 6, "F.Fab", 1.0, hide=True)
    s += circle("F.SilkS", 0, 0, L.WASHER_D / 2 + 0.3, 0.15)
    s += circle("F.Fab", 0, 0, L.HOLE_KEEP_R, 0.1)
    s += circle("F.CrtYd", 0, 0, L.WASHER_D / 2 + 0.5, 0.05)
    save("MountingHole_M4_HV", s)
    print("footprints ->", OUT)


if __name__ == "__main__":
    main()
