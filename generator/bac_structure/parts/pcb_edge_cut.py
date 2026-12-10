# SPDX-License-Identifier: CERN-OHL-S-2.0
"""PCB Edge Cuts: board outlines as bodies, for CAD and for designing boards that fit the structure. Not made here
(the boards are ordered from their KiCad files); each release holds the STEP body and a DXF of the outline.

    panel-1U ... panel-4U   side panel board, 79.2 wide, the outline of Panel PV 2U v1r1: R2 corners, the small
                            half-hole notches at both short ends, no magnetorquer aperture; M3 holes in two columns
                            59.2 apart and rows every 55 mm, centred (Manuel 2026-12-09). 4U by the same rule.
    switch                  deployment switch PCB (0.4 mm)
    micromod-processor      MicroMod processor board, 22 x 22 (0.8 mm)
    micromod-function       MicroMod function board, 38 x 65 (0.8 mm)
    carrier                 85 x 85 carrier, the outline of bac-hardware's blank KiCad template
    battery-contact         EPS battery contact PCB 18650: one board, the +y half of the 2S2P panel (68.7 x 18.2),
                            turned 180 deg about z so the prongs point to +y (v1r2)
    z-end-breadboard        Utility Z-End Breadboard, 81.1 x 81.1, with its M3 holes

The outlines come from bac-hardware's KiCad files through tools/import_edge_cuts.py (data/edge_cuts/*.json: the
source file and commit are in each file), so they match the boards. Frame: board centred on the origin, bottom face
on z = 0, y along the long side of the panels.
"""

from __future__ import annotations

import json
import os

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

NAME = "pcb-edge-cut"
TITLE = "PCB Edge Cut"
VERSION = "v1r1"
VERSIONS = {"battery-contact": "v1r2"}  # v1r2: turned 180 deg, prongs up (Manuel 2026-12-10)
RENDER_VARIANT = "panel-2U"
PANELS = {"1U": 108.4, "1.5U": 163.4, "2U": 218.4, "3U": 328.4, "4U": 438.4}  # length; the 4U by the rule (Manuel)
ROWS = {"1U": 1, "1.5U": 2, "2U": 3, "3U": 5, "4U": 7}  # rows of M3 holes, 55 apart
VARIANTS = [f"panel-{s}" for s in PANELS] + ["switch", "micromod-processor", "micromod-function", "carrier"]
VARIANTS += ["battery-contact", "z-end-breadboard"]  # Manuel 2026-12-10
HALF = {"battery-contact": "battery-contact-panel"}  # variant: panel it is the +y half of (snap line at y = 0)
MATERIAL = "FR-4, board (not made here)"
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "edge_cuts")
P = {"hole_pitch": 55.0, "hole_cols": 59.2, "hole_d": 3.2}
# short tags (bac.page 24 characters)
TAGS = {
    "panel": "panel-edge-cut",
    "switch": "switch-edge-cut",
    "micromod-processor": "mm-proc-edge-cut",
    "micromod-function": "mm-func-edge-cut",
    "carrier": "carrier-edge-cut",
    "battery-contact": "battery-edge-cut",
    "z-end-breadboard": "z-end-edge-cut",
}


def load(name):
    with open(os.path.join(DATA, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


def drawing(variant):
    return None  # an outline, no drawing and no ordering: the release holds the STEP and the DXF


def panel_size(variant):
    return variant.removeprefix("panel-")


def outline_data(variant, p=P):
    """(primitives, holes, thickness); the side panels: the outline of Panel PV 2U with its ends moved to the length
    (R2 corners and the small half-hole notches at both short ends kept, Manuel 2026-12-09), the M3 holes of the
    magnetorquer placeholders"""
    if not variant.startswith("panel-"):
        d = load(HALF.get(variant, variant))
        # the carrier template's stackup adds up to 1.515; the boards are ordered 1.6 thick (Manuel 2026-12-09)
        return d["prims"], d["holes"], 1.6 if variant == "carrier" else d["thickness"]
    d = load("panel-pv-2u")
    size = panel_size(variant)
    dy = (PANELS[size] - PANELS["2U"]) / 2
    prims = [{"kind": q["kind"], "pts": [[x, y + (dy if y > 0 else -dy)] for x, y in q["pts"]]} for q in d["prims"]]
    n = ROWS[size]
    ys = [(k - (n - 1) / 2) * p["hole_pitch"] for k in range(n)]
    holes = [{"at": [sx * p["hole_cols"] / 2, y], "d": p["hole_d"]} for y in ys for sx in (-1, 1)]
    return prims, holes, d["thickness"]


def snap(prims, tol=2e-3):
    """end points that KiCad keeps a few µm apart (rounding of arcs) made identical, so the outline closes"""
    seen = []

    def one(x, y):
        for sx, sy in seen:
            if abs(sx - x) < tol and abs(sy - y) < tol:
                return [sx, sy]
        seen.append((x, y))
        return [x, y]

    out = []
    for q in prims:
        pts = [list(p) for p in q["pts"]]
        if q["kind"] in ("line", "arc"):
            pts[0], pts[-1] = one(*pts[0]), one(*pts[-1])
        out.append({"kind": q["kind"], "pts": pts})
    return out


def edges(prims):
    out = []
    for q in snap(prims):
        pts = [V(x, y, 0) for x, y in q["pts"]]
        if q["kind"] == "line":
            if (pts[1] - pts[0]).Length > 1e-6:  # KiCad files can hold zero-length lines
                out.append(Part.LineSegment(pts[0], pts[1]).toShape())
        elif q["kind"] == "arc":
            out.append(Part.Arc(pts[0], pts[1], pts[2]).toShape())
        elif q["kind"] == "circle":
            out.append(Part.Circle(pts[0], V(0, 0, 1), (pts[1] - pts[0]).Length).toShape())
        elif q["kind"] == "rect":
            a, b = pts
            c = [a, V(b.x, a.y, 0), b, V(a.x, b.y, 0), a]
            out += [Part.LineSegment(c[i], c[i + 1]).toShape() for i in range(4)]
        elif q["kind"] == "poly":
            out += [Part.LineSegment(pts[i], pts[(i + 1) % len(pts)]).toShape() for i in range(len(pts))]
    return out


def wires(variant, p=P):
    """(outer wire, inner wires) of the outline and holes, in the board plane z = 0"""
    prims, holes, _t = outline_data(variant, p)
    loops = [Part.Wire(es) for es in Part.sortEdges(edges(prims))]
    loops += [Part.Wire(Part.Circle(V(x, y, 0), V(0, 0, 1), h["d"] / 2).toShape()) for h in holes for x, y in [h["at"]]]
    loops.sort(key=lambda w: -Part.Face(w).Area)
    return loops[0], loops[1:]


def thickness(variant, p=P):
    return outline_data(variant, p)[2]


def face(variant, p=P):
    """the board outline with its holes as a face in the plane z = 0"""
    outer, inner = wires(variant, p)
    f = Part.Face(outer)
    for w in inner:
        f = f.cut(Part.Face(w))
    if variant in HALF:  # one board of a panel: its +y half, cut at the snap line
        bb = f.BoundBox
        f = f.common(Part.makePlane(bb.XLength + 2, bb.YMax + 1, V(bb.XMin - 1, 0, 0)))
        f = Part.Face(f.Faces[0]) if len(f.Faces) == 1 else f
        bb = f.BoundBox  # centred on the origin, turned so the prongs point up (+y), Manuel 2026-12-10
        f = f.translated(V(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, 0))
        f.rotate(V(0, 0, 0), V(0, 0, 1), 180)
    return f


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    return geom.solid(face(variant, p).extrude(V(0, 0, thickness(variant, p))), f"{NAME}-{variant}")


def dxf_shapes(variant, p=P):
    """the outline and the holes for the DXF, board plane z = 0"""
    return list(face(variant, p).Wires)


def check(shape, variant, p=P):
    out = []
    if len(shape.Solids) != 1:
        out.append(f"{len(shape.Solids)} solids")
    bb = shape.BoundBox
    if variant.startswith("panel-"):
        want = (79.2, PANELS[panel_size(variant)])
    elif variant in HALF:
        w, h = load(HALF[variant])["size"]
        want = (w, h / 2)
    else:
        want = tuple(load(variant)["size"])
    if abs(bb.XLength - want[0]) > 1e-3 or abs(bb.YLength - want[1]) > 1e-3:
        out.append(f"outline {bb.XLength:.3f} x {bb.YLength:.3f}, expected {want[0]:g} x {want[1]:g}")
    return out


def extra_notes(variant):
    return []


def docs_url(variant):
    key = "panel" if variant.startswith("panel-") else variant
    return f"https://bac.page/{TAGS[key]}-{VERSIONS.get(variant, VERSION)}"
