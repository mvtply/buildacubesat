# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Bench EPS and PCB Holder: a printed post that stacks 85 mm boards on a bare EPS board, without rails or EPS Bay.

Four identical posts, one per corner. The EPS board sits in the pocket, the other boards in grooves on the rails'
5 mm grid, from 10 mm above it (center to center) and, on the two-sided posts, from 10 mm below it. Each pocket and
groove follows the board's corner, so a post slides on along the corner diagonal and only comes off that way.

Ported from the Fusion part "bac Bench EPS and PCB holder v1r2". v1r3 differs in two places, both for the EPS main
board v2r4: longer feet and a shorter lip on top of the EPS board (see P).

Frame: CubeSat, Xm/Yp corner, z = 0 at the EPS Bay's center plane, so the EPS board is where the bay holds it.
Written in the corner's diagonal coordinates: s from the board center along the diagonal, u across it, and built in
a local frame (x = s, y = u, z) that ``place`` turns into the CubeSat frame.
"""

from __future__ import annotations

import math

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Matrix
from FreeCAD import Vector as V

from .. import std

NAME = "bench-eps-holder"
TITLE = "Bench EPS and PCB Holder"
VERSION = "v1r3"  # v1r2: the Fusion original, never released
# grooves above / below the EPS board; the outermost is 5 (n + 1) mm away
GROOVES = {
    "short": (5, 0),  # to +30
    "long": (11, 0),  # to +60
    "short-two-sided": (5, 5),  # -30 to +30
    "long-two-sided": (11, 7),  # -40 to +60
}
VARIANTS = list(GROOVES)
MATERIAL = std.PLA

SQ2 = math.sqrt(2)

P = {
    # section (s, u): flat back, widest at "side", tapering to the front
    "back": 57.343,
    "back_half": 7.0,
    "side": (54.432, 9.2723),
    "taper": 0.25,  # du/ds of the flanks from "side" to the front
    "edge_r": 1.0,
    "end_chamfer": 0.5,
    # s of the front faces, bottom to top
    "foot_front": 41.598,
    "ledge_front": 46.943,  # under the EPS board
    "lip_front": 50.5,  # on top of it; v1r2: 46.943, ran into parts of the EPS main board v2r4 (up to s = 50.06)
    "column_front": 43.343,
    # EPS board
    "eps_z": 15.0,  # center plane
    "eps_notch": 40.55,  # |x| and |y| of the corner notch's sides
    "eps_flat": 53.2694,  # s of the flat across the corner
    "eps_r": 2.6,
    "eps_recess": 1.7,  # height of the ledge and lip recesses, below and above the slot
    "foot": 7.0,  # lowest slot to the table; v1r2: 4.7, less than the EPS board's lower bacBus connector (5.59)
    # boards above and below it
    "slot_w": 1.65,  # 1.6 mm boards
    "pitch": 5.0,
    "first": 2,  # pitches from the EPS board to the nearest groove
    "top": 3.65,  # above the highest slot
    # corner of the 85 mm boards (PCB v3r1), and the gap to it
    "pcb_edge": 49.0005,
    "pcb_floor": 47.5,
    "pcb_step": 7.25,  # |u|
    "pcb_corner_r": 0.5,
    "pcb_nose": 46.957,  # s of the nose center
    "pcb_nose_r": 1.6,
    "pcb_nose_fillet": 1.0,
    "gap": 0.134,
}
# EPS main board v2r4, from its STEP: heights over its faces, and how far its parts reach into the corners
EPS_BELOW = 5.59  # lower bacBus connector
EPS_CORNER_H = 1.2  # tallest part within the lip recess
EPS_CORNER_S = 50.06


# ---------------- frame ----------------
def place(shape):
    """local (x = s, y = u, z) -> CubeSat frame"""
    q = 1 / SQ2
    out = shape.copy()
    out.transformShape(Matrix(-q, -q, 0, 0, q, -q, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1), True)
    return out


# ---------------- layout ----------------
def slots(variant, p=P):
    """z of the board center planes, bottom to top, without the EPS board"""
    above, below = GROOVES[variant]
    steps = [-(p["first"] + k) for k in reversed(range(below))] + [p["first"] + k for k in range(above)]
    return [p["eps_z"] + n * p["pitch"] for n in steps]


def z_range(variant, p=P):
    h, zs = p["slot_w"] / 2, slots(variant, p)
    return min(p["eps_z"], zs[0]) - h - p["foot"], zs[-1] + h + p["top"]


def section(front, z0, z1, p=P):
    """the post's section up to ``front``, from z0 to z1"""
    s, u = p["side"]
    half = [(p["back"], p["back_half"]), (s, u), (front, u - p["taper"] * (s - front))]
    pts = half + [(a, -b) for a, b in reversed(half)]
    r = p["edge_r"]
    return geom.chain_prism(pts, [0, r, r, r, r, 0], z0, z1)


def eps_cut(z0, z1, p=P):
    """the EPS board's corner, open to the board side"""
    a, f = p["eps_notch"] * SQ2, p["eps_flat"]
    far = 30.0
    pts = [(far, a - far), (f, a - f), (f, f - a), (far, far - a)]
    return geom.chain_prism(pts, [0, p["eps_r"], p["eps_r"], 0], z0, z1)


def pcb_cut(z0, z1, p=P, gap=None):
    """the 85 mm board's corner grown by the gap, open to the board side"""
    g = p["gap"] if gap is None else gap
    edge, floor, step = p["pcb_edge"] + g, p["pcb_floor"] + g, p["pcb_step"] - g
    r_in, r_out = p["pcb_corner_r"] - g, p["pcb_corner_r"] + g
    rn, rf, c = p["pcb_nose_r"] - g, p["pcb_nose_fillet"] + g, p["pcb_nose"]
    far, wide = 30.0, 20.0
    # nose fillet: tangent to the floor and to the nose
    fs = floor - rf
    fu = math.sqrt((rn + rf) ** 2 - (c - fs) ** 2)
    k = rn / (rn + rf)
    t = (c + (fs - c) * k, fu * k)
    a = math.atan2(t[1] - fu, t[0] - fs) / 2
    mid = (fs + rf * math.cos(a), fu + rf * math.sin(a))
    w = 1 / SQ2
    # +u half, from the outside to the nose: ("L", end) or ("A", through, end)
    ro, ri = (1 - w) * r_out, (1 - w) * r_in
    half = [
        ("L", (edge, step + r_out)),
        ("A", (edge - ro, step + ro), (edge - r_out, step)),
        ("L", (floor + r_in, step)),
        ("A", (floor + ri, step - ri), (floor, step - r_in)),
        ("L", (floor, fu)),
        ("A", mid, t),
    ]
    start = (edge, wide)
    ends = [start] + [h[-1] for h in half]
    v = lambda q, m=1: V(q[0], m * q[1], z0)  # noqa: E731
    es = []
    for m in (1, -1):
        for i, h in enumerate(half):
            if h[0] == "L":
                es.append(Part.LineSegment(v(ends[i], m), v(h[1], m)).toShape())
            else:
                es.append(Part.Arc(v(ends[i], m), v(h[1], m), v(h[2], m)).toShape())
    es.append(Part.Arc(v(t), v((c - rn, 0)), v(t, -1)).toShape())
    out = [start, (far, wide), (far, -wide), (edge, -wide)]
    es += [Part.LineSegment(v(a), v(b)).toShape() for a, b in zip(out[:-1], out[1:], strict=True)]
    return geom.face(es).extrude(V(0, 0, z1 - z0))


# ---------------- part ----------------
def post(variant, p=P):
    z0, z1 = z_range(variant, p)
    h, e = p["slot_w"] / 2, p["eps_z"]
    lo, hi = e - h, e + h  # EPS slot
    foot_front = p["column_front"] if GROOVES[variant][1] else p["foot_front"]
    levels = [
        (foot_front, z0, lo - p["eps_recess"]),
        (p["ledge_front"], lo - p["eps_recess"], hi),
        (p["lip_front"], hi, hi + p["eps_recess"]),
        (p["column_front"], hi + p["eps_recess"], z1),
    ]
    parts = [section(*lv, p) for lv in levels]
    body = parts[0].fuse(parts[1:]).removeSplitter()
    ends = [x for x in body.Edges if all(min(abs(q.Point.z - z0), abs(q.Point.z - z1)) < 1e-6 for q in x.Vertexes)]
    back = lambda x: all(abs(q.Point.x - p["back"]) < 1e-6 for q in x.Vertexes)  # noqa: E731
    body = geom.chamfer(body, p["end_chamfer"], [x for x in ends if not back(x)], NAME)
    cuts = [eps_cut(lo, hi, p)] + [pcb_cut(z - h, z + h, p) for z in slots(variant, p)]
    return geom.solid(body.cut(cuts).removeSplitter(), NAME)


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: a printed part has no finish")
    return geom.solid(place(post(variant, p)), f"{NAME}-{variant}")


def check(shape, variant, p=P):
    """1.6 mm boards go into every slot; the EPS main board v2r4 clears the table and the lip -> list of failures"""
    out = []
    t, outer = 0.8, Part.makeBox(60, 60, 200, V(0, -30, -100))
    for z in slots(variant, p):
        board = place(pcb_cut(z - t, z + t, p, gap=0.0).common(outer))
        if shape.common(board).Volume > 1e-6:
            out.append(f"the board at z = {z:g} overlaps the post")
    if shape.common(place(eps_cut(p["eps_z"] - t, p["eps_z"] + t, p))).Volume > 1e-6:
        out.append("the EPS board overlaps the post")
    if p["foot"] < EPS_BELOW + 1.0:
        out.append(f"foot {p['foot']:g}: under 1 mm of air below the EPS board's lower connector ({EPS_BELOW:g})")
    if p["lip_front"] < EPS_CORNER_S + 0.3 or p["eps_recess"] < EPS_CORNER_H + 0.3:
        out.append(f"the lip reaches s = {p['lip_front']:g}: too close to the EPS board's parts ({EPS_CORNER_S:g})")
    return out


def extra_notes(variant):
    return ["4 per stack, all of the same variant. Print lying on the flat back face, slots upward; no supports."]


def docs_url(variant):
    return f"https://bac.page/{NAME}-{VERSION}"  # short tag (bac.page 24 characters)
