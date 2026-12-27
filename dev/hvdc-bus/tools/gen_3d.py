"""STEP models for the custom footprints -> kicad/HVDCBus.3dshapes (cadquery).

Model axes follow KiCad's 3D convention: x right, y UP the page (footprint -y),
z up from the board top surface. Dimensions come from layout.py.
"""
import os

import cadquery as cq

import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "kicad", "HVDCBus.3dshapes"))


def terminal(body, h, leg_dx, leg_dy, leg, thread_d, t=1.0, pin_l=4.0):
    """Bent-strap PCB screw terminal: top plate, two side walls, four legs, threaded
    hole and a square gasket under the plate."""
    bx, by = body
    top = cq.Workplane("XY").box(bx, by, t, centered=(True, True, False)).translate((0, 0, h - t))
    top = top.cut(cq.Workplane("XY").circle(thread_d / 2).extrude(h + 1))
    for sx in (-1, 1):
        wall = cq.Workplane("XY").box(t, by, h - t, centered=(True, True, False)).translate(
            (sx * (leg_dx / 2), 0, 0))
        # notch the wall between the legs so only the legs reach the board
        notch = cq.Workplane("XY").box(t + 0.2, leg_dy - leg[1], 1.2, centered=(True, True, False)).translate(
            (sx * (leg_dx / 2), 0, 0))
        top = top.union(wall.cut(notch))
        for sy in (-1, 1):
            top = top.union(cq.Workplane("XY").box(leg[0], leg[1], pin_l, centered=(True, True, False)).translate(
                (sx * (leg_dx / 2), sy * leg_dy / 2, -pin_l)))
    g = min(bx, by) * 0.62
    gasket = cq.Workplane("XY").box(g, g, 1.2, centered=(True, True, False)).translate((0, 0, h - t - 1.2))
    gasket = gasket.cut(cq.Workplane("XY").circle(thread_d / 2).extrude(h + 1))
    return top.union(gasket)


def iso_fuse():
    """Bolt-down ISO fuse sitting on the two M4 terminals (origin at the bus-side
    hole, the fuse runs toward +y in model axes)."""
    p, tl, tw, tt = L.FUSE_PITCH, L.FUSE_L, L.FUSE_TAB_W, 0.8
    bl, bd = L.FUSE_BODY
    z0 = L.M4_H
    cy = p / 2
    tab = cq.Workplane("XY").box(tw, tl, tt, centered=(True, True, False)).translate((0, cy, z0))
    for y in (0, p):
        tab = tab.cut(cq.Workplane("XY").circle(2.65).extrude(20).translate((0, y, z0 - 5)))
    # leave only the two end tabs (the body bridges the middle)
    gap = cq.Workplane("XY").box(tw + 2, bl - 6, tt + 2, centered=(True, True, False)).translate((0, cy, z0 - 1))
    tab = tab.cut(gap)
    zc = z0 + tt + 2.9 + bd / 2 - 2.9   # body tangent to the tab plane + Mersen 2.9 stand-off, roughly
    body = cq.Workplane("XZ").circle(bd / 2).extrude(bl / 2, both=True).translate((0, cy, zc))
    caps = cq.Workplane("XZ").circle(bd / 2 + 0.4).extrude(3.5, both=True)
    end = []
    for s in (-1, 1):
        end.append(caps.translate((0, cy + s * (bl / 2 - 3.5), zc)))
    # risers from tab to body
    riser = cq.Workplane("XY").box(tw * 0.6, 4, zc - z0, centered=(True, True, False))
    metal = tab
    for e in end:
        metal = metal.union(e)
    for s in (-1, 1):
        metal = metal.union(riser.translate((0, cy + s * (bl / 2 - 2), z0)))
    a = cq.Assembly()
    a.add(body.cut(metal), name="body", color=cq.Color(0.93, 0.92, 0.88))
    a.add(metal, name="metal", color=cq.Color(0.75, 0.75, 0.72))
    return a


def main():
    os.makedirs(OUT, exist_ok=True)
    models = {
        "SAMZO_91165401D5_M5": terminal(L.M5_BODY, L.M5_H, L.M5_LEG_DX, L.M5_LEG_DY, L.M5_LEG, 5.0),
        "STEIPU_ST-303_M4": terminal(L.M4_BODY, L.M4_H, L.M4_LEG_DX, L.M4_LEG_DY, L.M4_LEG, 4.0),
        "ISO_Fuse_53": iso_fuse(),
    }
    for name, m in models.items():
        path = os.path.join(OUT, name + ".step")
        if isinstance(m, cq.Assembly):
            m.save(path, "STEP")
        else:
            a = cq.Assembly()
            a.add(m, name=name, color=cq.Color(0.82, 0.82, 0.78))   # tin-plated brass
            a.save(path, "STEP")
        print("3d ->", name)


if __name__ == "__main__":
    main()
