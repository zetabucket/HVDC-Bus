"""Fab outputs: Gerbers + drill (fab/), JLC BOM and CPL, PNG previews (docs/).

Usage: python3 gen_outputs.py   (after gen_pcb.py). Needs kicad-cli; the PNG
previews also need node with playwright (skipped if missing).
"""
import csv
import os
import shutil
import subprocess
import zipfile
from collections import OrderedDict

import pcbnew
import layout as L
import netlist as N

HERE = os.path.dirname(os.path.abspath(__file__))
DEV = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(DEV, "kicad", "hvdc_bus.kicad_pcb")
FAB = os.path.join(DEV, "fab")
UP = os.path.join(FAB, "JLCPCB_upload")
DOCS = os.path.join(DEV, "docs")


def run(*args, soft=False):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
        if not soft:
            raise SystemExit(r.returncode)
    return r.returncode == 0


def gerbers():
    g = os.path.join(FAB, "gerbers")
    shutil.rmtree(g, ignore_errors=True)
    os.makedirs(g)
    run("kicad-cli", "pcb", "export", "gerbers", "--use-drill-file-origin", "-o", g + "/",
        "-l", "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts", PCB)
    run("kicad-cli", "pcb", "export", "drill", "--drill-origin", "plot", "--excellon-separate-th",
        "--generate-map", "--map-format", "gerberx2", "-o", g + "/", PCB)
    os.makedirs(UP, exist_ok=True)
    with zipfile.ZipFile(os.path.join(UP, "hvdc_bus_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(g)):
            z.write(os.path.join(g, f), f)
    print("gerbers ->", g)


def jlc():
    """Assembly files. Only fitted parts with an LCSC number go in; the CPL origin is
    the board's bottom-left corner (the aux origin), y up."""
    b = pcbnew.LoadBoard(PCB)
    fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
    comps = [c for c in N.components() if c.get("lcsc")]
    groups = OrderedDict()
    for c in comps:
        groups.setdefault((c["mpn"], c["lcsc"], c["footprint"]), []).append(c["ref"])
    with open(os.path.join(UP, "hvdc_bus_BOM_JLCPCB.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (mpn, lcsc, fpn), refs in groups.items():
            w.writerow([mpn, ",".join(refs), fpn.split(":")[1], lcsc])
    with open(os.path.join(UP, "hvdc_bus_CPL_JLCPCB.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            fp = fps[c["ref"]]
            p = fp.GetPosition()
            x, y = pcbnew.ToMM(p.x), L.BOARD_H - pcbnew.ToMM(p.y)
            w.writerow([c["ref"], f"{x:.3f}mm", f"{y:.3f}mm", "Top", int(fp.GetOrientationDegrees()) % 360])
    # Human BOM including hand-fit parts
    allg = OrderedDict()
    for c in N.components():
        allg.setdefault((c["mpn"], c["footprint"].split(":")[1]), []).append(c["ref"])
    with open(os.path.join(FAB, "hvdc_bus_BOM.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Qty", "References", "MPN / description", "Footprint"])
        for (mpn, fpn), refs in allg.items():
            w.writerow([len(refs), " ".join(refs), mpn, fpn])
    print("jlc ->", UP)


def renders():
    os.makedirs(DOCS, exist_ok=True)
    js = os.path.join(HERE, "svg2png.js")
    # 2D layout views: copper + silkscreen + holes (actual drill size) + board edge;
    # the bottom is mirrored, as seen from below
    for name, layers, extra in (("top", "F.Cu,F.SilkS,Edge.Cuts", []), ("bottom", "B.Cu,B.SilkS,Edge.Cuts", ["--mirror"])):
        svg = os.path.join(DOCS, f"hvdc_bus_{name}.svg")
        run("kicad-cli", "pcb", "export", "svg", "--page-size-mode", "2", "--exclude-drawing-sheet", "--drill-shape-opt", "2",
            *extra, "-l", layers, "-o", svg, PCB)
        if run("node", js, svg, os.path.join(DOCS, f"hvdc_bus_{name}.png"), soft=True):
            os.remove(svg)
    print("renders ->", DOCS)


VIEWS = {"3d_iso": "-50,0,25", "3d_top": "0,0,0", "3d_bottom": "0,180,0"}


def renders_3d():
    """KiCad 3D renders (raytraced) -> docs/hvdc_bus_3d_*.png. Needs kicad-cli 9+
    ('pcb render'); falls back to the kicad/kicad:9.0 Docker image when the local
    kicad-cli is older (this cloud box has KiCad 7)."""
    local = subprocess.run(["kicad-cli", "pcb", "render", "--help"], capture_output=True).returncode == 0
    kdir = os.path.dirname(PCB)
    tmp = None
    if not local:
        if not shutil.which("docker"):
            print("3d renders skipped: needs kicad-cli 9+ or docker")
            return
        tmp = "/tmp/_hvdc_render"
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.copytree(kdir, tmp)
        os.chmod(tmp, 0o777)
    for name, rot in VIEWS.items():
        args = ["pcb", "render", "--quality", "high", "--perspective", "--rotate", rot, "--zoom", "0.9",
                "-w", "1600", "-h", "1100", "--background", "opaque"]
        if local:
            run("kicad-cli", *args, "-o", os.path.join(DOCS, f"hvdc_bus_{name}.png"), PCB)
        else:
            run("docker", "run", "--rm", "-v", f"{tmp}:/w", "-w", "/w", "kicad/kicad:9.0", "kicad-cli", *args,
                "-o", f"/w/{name}.png", os.path.basename(PCB))
            shutil.copy(os.path.join(tmp, f"{name}.png"), os.path.join(DOCS, f"hvdc_bus_{name}.png"))
    print("3d renders ->", DOCS)


if __name__ == "__main__":
    gerbers()
    jlc()
    renders()
    renders_3d()
    import gen_viewer           # keep the interactive viewer in step with the board (Shawn 2026-12-27)
    gen_viewer.main()
