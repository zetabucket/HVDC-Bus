"""Copper cross-section map -> docs/hvdc_bus_xsection.png, plus a table on stdout.

Measures the real zone fills (and pads, less their drill holes) of kicad/hvdc_bus.kicad_pcb
along cut lines through every bus bar, and finds the narrowest neck through each bend
by casting rays from the bend's inner corner. Ampacity is IPC-2221 for outer layers,
applied once to the combined cross-section of both 2 oz layers (every net is poured the
same on F.Cu and B.Cu). Rating each layer alone and adding the two would ignore the two
layers heating each other through 1.6 mm of FR4, and overstates by about 20 %.
Run after gen_pcb.py.
"""
import math
import os

import numpy as np
import pcbnew
from PIL import Image, ImageDraw, ImageFont

import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.normpath(os.path.join(HERE, "..", "kicad", "hvdc_bus.kicad_pcb"))
OUT = os.path.normpath(os.path.join(HERE, "..", "docs", "hvdc_bus_xsection.png"))
S = 20                       # raster px/mm for measuring
CU_MIL = 2.76                # 2 oz = 70 um
CRIT = ("HV+", "HV- band")   # shared input/return paths: target >= TARGET_A
TARGET_A = 100   # Shawn 2026-12-26; per-channel paths see <= 30 A
RISES = (20, 30, 40)         # C rise; 155 Tg FR4 lets Shawn run 40 C (2026-12-26)
NETS = ["HV_P", "HV_N", "OUT_A", "OUT_B", "OUT_C", "OUT_D"]


def amps(w_mm, dt):
    a = w_mm / 0.0254 * CU_MIL
    return 0.048 * dt ** 0.44 * (2 * a) ** 0.725     # both layers as one section (not summed)


def raster(b):
    W, H = int(L.BOARD_W * S) + 1, int(L.BOARD_H * S) + 1
    masks = {}
    for net in NETS:
        img = Image.new("1", (W, H), 0)
        d = ImageDraw.Draw(img)
        for z in b.Zones():
            if z.GetNetname() != net or not z.IsOnLayer(pcbnew.F_Cu):
                continue
            ps = z.GetFilledPolysList(pcbnew.F_Cu)
            for i in range(ps.OutlineCount()):
                o = ps.Outline(i)
                d.polygon([(o.CPoint(j).x / 1e6 * S, o.CPoint(j).y / 1e6 * S) for j in range(o.PointCount())], fill=1)
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() != net:
                    continue
                sh = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(sh, pcbnew.F_Cu, 0, pcbnew.FromMM(0.01))
                for i in range(sh.OutlineCount()):
                    o = sh.Outline(i)
                    d.polygon([(o.CPoint(j).x / 1e6 * S, o.CPoint(j).y / 1e6 * S) for j in range(o.PointCount())], fill=1)
        for fp in b.GetFootprints():          # drill holes carry no plane current
            for p in fp.Pads():
                if p.GetNetname() != net:
                    continue
                c, ds = p.GetPosition(), p.GetDrillSize()
                rx, ry = ds.x / 2e6 * S, ds.y / 2e6 * S
                if abs(p.GetOrientationDegrees()) % 180 == 90:
                    rx, ry = ry, rx
                cx, cy = c.x / 1e6 * S, c.y / 1e6 * S
                d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=0)
        masks[net] = np.array(img, bool)
    return masks


def cut(m, p0, p1):
    """Copper length (mm) of net mask m along segment p0-p1."""
    n = int(math.dist(p0, p1) * S * 2) + 1
    xs = np.linspace(p0[0], p1[0], n) * S
    ys = np.linspace(p0[1], p1[1], n) * S
    hit = m[ys.round().astype(int).clip(0, m.shape[0] - 1), xs.round().astype(int).clip(0, m.shape[1] - 1)]
    return hit.sum() / (n - 1) * math.dist(p0, p1)


def neck(m, corner, a0, a1, r=25.0):
    """Narrowest ray from a bend's inner corner to the far edge of the copper, over angles
    a0..a1 (deg, y down). Returns (width, end point)."""
    best = (1e9, None)
    for a in np.arange(a0, a1 + 0.1, 1.0):
        dx, dy = math.cos(math.radians(a)), math.sin(math.radians(a))
        n = int(r * S * 2)
        run = 0.0
        end = corner
        started = False
        for k in range(1, n):
            x, y = corner[0] + dx * k / (2 * S), corner[1] + dy * k / (2 * S)
            xi, yi = int(round(x * S)), int(round(y * S))
            inside = 0 <= yi < m.shape[0] and 0 <= xi < m.shape[1] and m[yi, xi]
            if inside:
                started = True
                end = (x, y)
            elif started:
                break
        w = math.dist(corner, end)
        if started and w < best[0]:
            best = (w, end)
    return best


def cuts():
    fx, cx = L.FUSE_X, L.CH_X
    c = []   # (label, net, kind, geometry, current path)
    bl, bu = L.NEG_BAND_Y0, L.NEG_BAND_Y1
    ch = L.CENTER_HOLE
    c.append(("HV- band beside J2", "HV_N", "line", ((L.IN_X + 6.5, bl - 3), (L.IN_X + 6.5, bu + 1)), "all returns"))
    c.append(("HV- band between fuses A and B", "HV_N", "line", (((fx[0] + fx[1]) / 2, bl - 3), ((fx[0] + fx[1]) / 2, bu + 1)), "B+C+D returns"))
    c.append(("HV- band at centre screw", "HV_N", "line", ((ch[0], bl - 3), (ch[0], bu + 1)), "C+D returns"))
    c.append(("HV- tooth", "HV_N", "line", ((cx[1] - 16, (L.OUT_Y1 + bl) / 2 - 3), (cx[1], (L.OUT_Y1 + bl) / 2 - 3)), "one channel"))
    c.append(("Output bar", "OUT_B", "line", ((cx[1] - 2, (L.OUT_Y + L.OUT_HY["M5"] + L.FUSE_TOP_Y - 5.1) / 2), (cx[1] + 18, (L.OUT_Y + L.OUT_HY["M5"] + L.FUSE_TOP_Y - 5.1) / 2)), "one channel"))
    c.append(("HV+ beside J1", "HV_P", "line", ((L.IN_POS_X + 6.5, L.BUS_TOP - 1), (L.IN_POS_X + 6.5, L.BOARD_H)), "all loads"))
    c.append(("HV+ through fuse A's terminal holes", "HV_P", "line",
              ((fx[0] + L.M4_LEG_DX / 2, L.BUS_TOP - 1), (fx[0] + L.M4_LEG_DX / 2, L.BOARD_H)), "B+C+D loads (legs carry some)"))
    c.append(("HV+ at centre screw", "HV_P", "line", ((ch[0], L.BUS_TOP - 1), (ch[0], L.BOARD_H)), "C+D loads"))
    return c


def main():
    b = pcbnew.LoadBoard(PCB)
    masks = raster(b)
    rows = []
    for label, net, kind, geo, path in cuts():
        m = masks[net]
        if kind == "line":
            p0, p1 = geo
            w = cut(m, p0, p1)
            seg = (p0, p1)
        else:
            corner, a0, a1 = geo
            w, end = neck(m, corner, a0, a1)
            seg = (corner, end)
        rows.append((label, net, w, [amps(w, t) for t in RISES], path, seg, kind))

    print(f"{'Section':42s} {'width mm':>8s}  " + " ".join(f"{str(t) + 'C':>5s}" for t in RISES) + "  carries")
    for label, net, w, a, path, _, _ in sorted(rows, key=lambda r: r[2]):
        print(f"{label:42s} {w:8.1f}  {a[0]:5.0f} {a[1]:5.0f} {a[2]:5.0f}  {path}")

    # ---- picture: copper by net, cut lines coloured by width
    P = 8
    W, H = int(L.BOARD_W * P), int(L.BOARD_H * P)
    pad = 40
    img = Image.new("RGB", (W + 2 * pad, H + 2 * pad + 150), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([pad, pad, pad + W, pad + H], fill=(232, 236, 228), outline=(90, 90, 90), width=2)
    col = {"HV_P": (205, 120, 110), "HV_N": (120, 140, 200)}
    for net, m in masks.items():
        small = Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        layer = Image.new("RGB", (W, H), col.get(net, (190, 170, 120)))
        img.paste(layer, (pad, pad), small.point(lambda v: 255 if v > 127 else 0))
    for x, y in L.HOLES:
        r = L.HOLE_D / 2 * P
        d.ellipse([pad + x * P - r, pad + y * P - r, pad + x * P + r, pad + y * P + r], fill=(60, 60, 60))
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 15)
        small_f = ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        font = small_f = ImageFont.load_default()
    wmin = min(r[2] for r in rows)
    for i, (label, net, w, a, path, seg, kind) in enumerate(rows):
        hot = label.startswith(CRIT)
        c = (220, 20, 20) if hot else (20, 120, 40)
        (x0, y0), (x1, y1) = seg
        d.line([pad + x0 * P, pad + y0 * P, pad + x1 * P, pad + y1 * P], fill=c, width=5)
        tx, ty = pad + (x0 + x1) / 2 * P, pad + (y0 + y1) / 2 * P
        d.ellipse([tx - 13, ty - 13, tx + 13, ty + 13], fill=c, outline=(255, 255, 255), width=2)
        d.text((tx, ty), str(i + 1), fill=(255, 255, 255), font=font, anchor="mm")
    y = pad + H + 18
    d.text((pad, y), f"Red: shared input / return paths, target >= {TARGET_A} A. Green: per-channel paths (<= 30 A). "
           "Narrowest copper, both layers 2 oz as one section; IPC-2221 outer layers at 20 / 30 / 40 C rise.",
           fill=(0, 0, 0), font=small_f)
    for i, (label, net, w, a, path, seg, kind) in enumerate(rows):
        hot = label.startswith(CRIT)
        yy = y + 24 + (i % 5) * 22
        xx = pad + (i // 5) * (W // 2)
        d.text((xx, yy), f"{i+1}. {label}: {w:.1f} mm, {a[0]:.0f}/{a[1]:.0f}/{a[2]:.0f} A" + ((" OK" if a[-1] >= TARGET_A else f" < {TARGET_A} A") if hot else ""),
               fill=(200, 0, 0) if hot else (0, 0, 0), font=font if hot else small_f)
    img.save(OUT)
    print("xsection ->", OUT)


if __name__ == "__main__":
    main()
