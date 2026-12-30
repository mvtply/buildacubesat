# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Copy board outlines from bac-hardware into generator/bac_structure/data/edge_cuts/ (plain Python, no FreeCAD):

    python3 generator/tools/import_edge_cuts.py [path to the bac-hardware checkout, default ../bac-hardware]
    ONLY=name,name python3 generator/tools/import_edge_cuts.py   (only these entries of SOURCES)

Reads the Edge.Cuts lines, arcs, circles, rectangles and polygons of each board in SOURCES, its board thickness
and its mounting hole footprints, and writes <name>.json: the primitives in mm, y up (KiCad's y points down), the
origin at the middle of the outline's bounding box, with the source file and the bac-hardware commit.
pcb_edge_cut.py builds the bodies from these files, so the generator does not need bac-hardware to build.
"""

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "bac_structure", "data", "edge_cuts")
SOURCES = {  # name: board file in bac-hardware (current boards only)
    "switch": "inhibit/deployment-switch/kicad10/bac-deployment-switch-v1.kicad_pcb",
    "micromod-processor": "mcu/micromod-processor-stm32f405/kicad10/bac-mcu-micromod-processor-stm32f405-v1.kicad_pcb",
    "micromod-function": "rf/micromod-function-lr2021/kicad10/bac-rf-micromod-function-lr2021-v1.kicad_pcb",
    "carrier": "resources/kicad-templates/blank/bac-kicad-template-blank-v2.kicad_pcb",
    "panel-pv-2u": "panel/pv-2u/kicad10/bac-panel-pv-2u-v1.kicad_pcb",  # the reference for the side panels
    # the 2S2P panel of two battery contact boards, snap line at its middle; pcb_edge_cut keeps one half
    "battery-contact-panel": "eps/battery-contact/battery-contact-pcb-18650-2s2p/kicad10/"
    "bac-eps-battery-contact-18650-2s2p-v2.kicad_pcb",
    "z-end-breadboard": "utilities/z-end-breadboard/kicad10/bac-utilities-z-end-breadboard-v1.kicad_pcb",
}


def sexp(text):
    tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', text)
    stack = [[]]
    for t in tokens:
        if t == "(":
            stack.append([])
        elif t == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t.strip('"'))
    return stack[0][0]


def find(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def point(node, name):
    n = find(node, name)
    return [float(n[0][1]), float(n[0][2])] if n else None


def layer(node):
    n = find(node, "layer")
    return n[0][1] if n else None


def read(path):
    pcb = sexp(open(path, encoding="utf-8").read())
    prims, holes = [], []
    for c in pcb:
        if not (isinstance(c, list) and c and c[0] in ("gr_line", "gr_arc", "gr_circle", "gr_rect", "gr_poly")):
            continue
        if layer(c) != "Edge.Cuts":
            continue
        kind = c[0][3:]
        if kind == "poly":
            pts = [[float(q[1]), float(q[2])] for q in find(find(c, "pts")[0], "xy")]
        elif kind == "arc":
            pts = [point(c, "start"), point(c, "mid"), point(c, "end")]
        elif kind == "circle":
            pts = [point(c, "center"), point(c, "end")]
        else:  # line, rect
            pts = [point(c, "start"), point(c, "end")]
        prims.append({"kind": kind, "pts": pts})
    for fp in find(pcb, "footprint"):
        m = re.search(r"MountingHole_(\d+(?:\.\d+)?)mm", fp[1])
        if m:
            holes.append({"at": point(fp, "at"), "d": float(m.group(1))})
        if any(isinstance(c, list) and c and c[0].startswith("fp_") and layer(c) == "Edge.Cuts" for c in fp):
            raise SystemExit(f"{path}: Edge.Cuts inside a footprint is not supported")
    xs = [p[0] for q in prims for p in q["pts"]]
    ys = [p[1] for q in prims for p in q["pts"]]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

    def tr(p):
        return [round(p[0] - cx, 4), round(cy - p[1], 4)]

    for q in prims:
        q["pts"] = [tr(p) for p in q["pts"]]
    for h in holes:
        h["at"] = tr(h["at"])
    general = find(pcb, "general")
    thick = find(general[0], "thickness") if general else []
    thickness = float(thick[0][1]) if thick else 1.6
    size = [round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4)]
    return {"size": size, "thickness": thickness, "prims": prims, "holes": holes}


def main(argv):
    hw = os.path.abspath(argv[0] if argv else os.path.join(HERE, "..", "..", "bac-hardware"))
    commit = subprocess.run(["git", "-C", hw, "rev-parse", "--short=10", "HEAD"], capture_output=True, text=True)
    os.makedirs(OUT, exist_ok=True)
    only = [n for n in os.environ.get("ONLY", "").split(",") if n]
    for name, rel in SOURCES.items():
        if only and name not in only:
            continue
        data = read(os.path.join(hw, rel))
        data = {"source": f"bac-hardware/{rel}", "commit": commit.stdout.strip()} | data
        with open(os.path.join(OUT, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
            f.write("\n")
        w, h = data["size"]
        print(
            f"{name:20s} {w:7.2f} x {h:7.2f} x {data['thickness']:g}  {len(data['prims'])} edges, "
            f"{len(data['holes'])} holes  <- {rel}"
        )


if __name__ == "__main__":
    main(sys.argv[1:])
