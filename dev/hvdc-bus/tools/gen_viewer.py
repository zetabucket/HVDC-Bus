"""Interactive 3D preview (docs/hvdc_bus_3d.html): three.js scene built from the
generated board. Board faces are textures drawn from the real copper fills, pads
and silk; terminals and fuses are simple solids at their real sizes. The moulded
base, divider and compression limiters come from gen_mech.py's STEPs (mech/),
tessellated and packed as int16 (0.01 mm) meshes. Run this after gen_pcb.py AND after
gen_mech.py, so the viewer always matches the design (Shawn 2026-12-27).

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
# HVDC_SNAP=1: the snap-fit draft (mech/snap/, docs/hvdc_bus_snap_3d.html)
SNAP = os.environ.get("HVDC_SNAP") == "1"
MECH_DIR = os.path.join(DEV, "mech", "snap") if SNAP else os.path.join(DEV, "mech")
OUT = os.path.join(DEV, "docs", "hvdc_bus_snap_3d.html" if SNAP else "hvdc_bus_3d.html")
S_OUT = 12  # px per mm in the texture
SS = 4      # drawn at SS x and filtered down: smooth (anti-aliased) copper and pad edges
S = S_OUT * SS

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


def poly_mask(W, H, shape, flip):
    """L-mode mask of a SHAPE_POLY_SET, holes cut out (drawn at S px/mm)"""
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    def px(chain):
        return [((L.BOARD_W - pcbnew.ToMM(p.x)) * S if flip else pcbnew.ToMM(p.x) * S, pcbnew.ToMM(p.y) * S)
                for p in (chain.CPoint(k) for k in range(chain.PointCount()))]
    for i in range(shape.OutlineCount()):
        o = px(shape.Outline(i))
        if len(o) > 2:
            d.polygon(o, fill=255)
        for h in range(shape.HoleCount(i)):
            hp = px(shape.Hole(i, h))
            if len(hp) > 2:
                d.polygon(hp, fill=0)
    return m


def face(b, cu, silk, flip):
    W, H = int(L.BOARD_W * S), int(L.BOARD_H * S)
    img = Image.new("RGB", (W, H), MASK)
    d = ImageDraw.Draw(img)
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(cu):
            continue
        img.paste(Image.new("RGB", (W, H), MASK_CU), (0, 0), poly_mask(W, H, z.GetFilledPolysList(cu), flip))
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
    # silk straight from the board in board coordinates (the old kicad-cli SVG route sat
    # 1.5 mm off in x once the board was narrowed)
    sk = pcbnew.SHAPE_POLY_SET()
    b.ConvertBrdLayerToPolygonalContours(silk, sk)
    img.paste(Image.new("RGB", (W, H), SILK), (0, 0), poly_mask(W, H, sk, flip))
    buf = io.BytesIO()
    img = img.resize((int(L.BOARD_W * S_OUT), int(L.BOARD_H * S_OUT)), Image.LANCZOS)
    img.save(buf, "JPEG", quality=92)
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


MECH_PARTS = [("base", "#3a3b40"), ("divider", "#e8640c"), ("limiters", "#c8cacc")]


def mech_mesh(name):
    """STEP -> base64 int16 xyz (0.01 mm, viewer axes) + uint32 triangle indices"""
    import array
    import cadquery as cq
    path = os.path.join(MECH_DIR, f"hvdc_bus_{name}.step")
    if not os.path.exists(path):
        return None
    shape = cq.importers.importStep(path).val()
    verts, tris = shape.tessellate(0.05, 0.3)
    pos = array.array("h")
    for v in verts:     # model (x right, y up = -board y, z up) -> viewer (x, y up, z = board y), centred
        pos.extend((round((v.x - L.BOARD_W / 2) * 100), round(v.z * 100), round((-v.y - L.BOARD_H / 2) * 100)))
    idx = array.array("I", [i for t in tris for i in t])
    return dict(p=base64.b64encode(pos.tobytes()).decode(), i=base64.b64encode(idx.tobytes()).decode())


def main():
    b = pcbnew.LoadBoard(PCB)
    data = dict(W=L.BOARD_W, H=L.BOARD_H, T=L.BOARD_T, R=L.BOARD_R, top=face(b, pcbnew.F_Cu, pcbnew.F_SilkS, False),
                bot=face(b, pcbnew.B_Cu, pcbnew.B_SilkS, True), parts=parts(b),
                mech=[dict(n=n, c=c, **m) for n, c in MECH_PARTS if (m := mech_mesh(n))])
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    with open(OUT, "w") as fh:
        fh.write(tpl.replace("{W}", f"{L.BOARD_W:g}").replace("{H}", f"{L.BOARD_H:g}").replace("/*DATA*/null", json.dumps(data)))
    print("viewer ->", OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
