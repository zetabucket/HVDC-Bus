"""Interactive 3D preview (docs/hvdc_bus_3d.html): three.js scene built from the
generated board. Board faces are textures drawn from the real copper fills, pads
and silk; terminals and fuses are simple solids at their real sizes.

Usage: python3 gen_viewer.py   (after gen_pcb.py). Needs pcbnew and Pillow.
"""
import base64
import io
import json
import os
import subprocess
import pcbnew
from PIL import Image, ImageDraw, ImageFont
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
DEV = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(DEV, "kicad", "hvdc_bus.kicad_pcb")
OUT = os.path.join(DEV, "docs", "hvdc_bus_3d.html")
S = 8  # px per mm

MASK = (24, 92, 52)
MASK_CU = (40, 128, 70)
TIN = (205, 205, 200)
SILK = (245, 245, 240)
HOLE = (20, 20, 20)
FR4 = (190, 170, 110)


def poly_px(shape, layer_flip=False):
    out = []
    for i in range(shape.OutlineCount()):
        o = shape.Outline(i)
        pts = []
        for k in range(o.PointCount()):
            p = o.CPoint(k)
            x, y = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            pts.append(((L.BOARD_W - x) * S if layer_flip else x * S, y * S))
        out.append(pts)
    return out


def face(b, cu, silk, flip):
    W, H = int(L.BOARD_W * S), int(L.BOARD_H * S)
    img = Image.new("RGB", (W, H), MASK)
    d = ImageDraw.Draw(img)
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(cu):
            continue
        for pts in poly_px(z.GetFilledPolysList(cu), flip):
            d.polygon(pts, fill=MASK_CU)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if not p.IsOnLayer(cu) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                continue
            sh = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(sh, cu, 0, pcbnew.FromMM(0.01))
            col = HOLE if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else TIN
            for pts in poly_px(sh, flip):
                d.polygon(pts, fill=col)
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                c = p.GetPosition()
                cx, cy = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
                if flip:
                    cx = L.BOARD_W - cx
                ds = p.GetDrillSize()
                rx, ry = pcbnew.ToMM(ds.x) / 2 * S, pcbnew.ToMM(ds.y) / 2 * S
                if abs(p.GetOrientationDegrees()) % 180 == 90:
                    rx, ry = ry, rx
                d.ellipse([cx * S - rx, cy * S - ry, cx * S + rx, cy * S + ry], fill=HOLE)
    # silk: kicad-cli SVG of the silk layer, rendered to a mask and painted on
    svg, png = f"/tmp/_silk_{silk}.svg", f"/tmp/_silk_{silk}.png"
    lname = "F.SilkS" if silk == pcbnew.F_SilkS else "B.SilkS"
    subprocess.run(["kicad-cli", "pcb", "export", "svg", "--page-size-mode", "2", "--exclude-drawing-sheet",
                    "--black-and-white", "-l", lname, "-o", svg, PCB], check=True, capture_output=True)
    subprocess.run(["node", os.path.join(HERE, "svg_mask.js"), svg, png, str(L.BOARD_W), str(L.BOARD_H)], check=True)
    m = Image.open(png).convert("L").resize((W, H))
    if flip:
        m = m.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(Image.new("RGB", (W, H), SILK), (0, 0), m.point(lambda v: 255 if v < 128 else 0))
    for cx, cy, vert in L.SLOTS:      # routed divider slots, painted as through-holes
        if flip:
            cx = L.BOARD_W - cx
        hw, hl = L.SLOT_W / 2 * S, L.SLOT_L / 2 * S
        rx, ry = (hw, hl) if vert else (hl, hw)
        d.rounded_rectangle([cx * S - rx, cy * S - ry, cx * S + rx, cy * S + ry], radius=hw, fill=HOLE)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def parts(b):
    out = []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        p = fp.GetPosition()
        x, y = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
        name = fp.GetFPID().GetLibItemName().wx_str()
        turned = abs(fp.GetOrientationDegrees()) % 180 == 90
        if name.startswith("SAMZO"):
            w, dd = L.M5_BODY[::-1] if turned else L.M5_BODY
            out.append(dict(t="term", x=x, y=y, w=w, d=dd, h=L.M5_H, m=5, ref=ref))
        elif name.startswith("STEIPU"):
            w, dd = L.M4_BODY[::-1] if turned else L.M4_BODY
            out.append(dict(t="term", x=x, y=y, w=w, d=dd, h=L.M4_H, m=4, ref=ref))
        elif name.startswith("ISO_Fuse"):
            out.append(dict(t="fuse", x=x, y=y - L.FUSE_PITCH / 2, pitch=L.FUSE_PITCH, z=L.M4_H,
                            body=38.1, dia=10.3, tab=10.0, len=L.FUSE_L, ref=ref, val=fp.GetValue()))
    return out


def main():
    b = pcbnew.LoadBoard(PCB)
    data = dict(W=L.BOARD_W, H=L.BOARD_H, T=L.BOARD_T, top=face(b, pcbnew.F_Cu, pcbnew.F_SilkS, False),
                bot=face(b, pcbnew.B_Cu, pcbnew.B_SilkS, True), parts=parts(b))
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    with open(OUT, "w") as fh:
        fh.write(tpl.replace("{W}", f"{L.BOARD_W:g}").replace("{H}", f"{L.BOARD_H:g}").replace("/*DATA*/null", json.dumps(data)))
    print("viewer ->", OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
