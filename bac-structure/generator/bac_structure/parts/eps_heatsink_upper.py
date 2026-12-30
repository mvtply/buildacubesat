# SPDX-License-Identifier: CERN-OHL-S-2.0
"""EPS Heatsink Upper: copper plate on the underside of the EPS Bay with an island that reaches up between the
bottom inserts to the four cells. The payload-specific EPS Heatsink Lower bolts on below it, with copper shim
sheet between the two to set the height (Manuel 2026-12-06).

Both parts hang on the bay's four M3 x 40 standoff bolts: plain holes, the nuts under the lower part. The plate
follows the bay outline at the panel grooves with chamfered corners; a half slot in each corner keeps the bay's
nut slots open. Two through slots at y = +-38 let the bacBus interconnect pass from the EPS main board to the board
below (v1r3, 2026-12-08); the pair keeps the plate symmetric, so it can't go in the wrong way round.

The cradles carry 1.5 mm gap pad strips (Bergquist TGP 3500ULM) for cells Ø18.1–18.4; the pad lifts each cell
against the top halves of the insert bores (Manuel 2026-12-08, v1r2; v1r1 had R9.35 cradles for grease).

Frame: the bay (eps_bay.py): z = 0 at the cell axes, cells along y at x = +-10, +-30; plate top on the bay bottom.
"""

from __future__ import annotations

import math

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std
from . import eps_bay
from . import eps_bay_insert as ins

NAME = "eps-heatsink-upper"
TITLE = "EPS Heatsink Upper"
VERSION = "v1r3"  # v1r3: bacBus card slots; v1r2: cradles for gap pads (Manuel 2026-12-08); v1r1 replaced the
# one-piece EPS Heatsink cm5 v1r1 (Fusion v9), never released
VARIANTS = ["18650"]
MATERIAL = std.CU_OF
SQ2 = math.sqrt(2)

BAY_BOTTOM = eps_bay.z_range()[0]
P = {
    "plate_t": 3.0,
    "half": 42.95,  # bay outline at the panel grooves
    "chamfer": 74.0,  # corners at |x| + |y| = 74, 0.7 inside the rails' inner corners
    "outline_r": 2.0,
    "hole_d": 3.4,  # M3 clearance, on the bay's standoff bolts
    "slot_gap": 0.2,  # around the bay's corner nut slots
    "slot_edge_r": 1.0,  # where the half slot meets the chamfer
    # bacBus interconnect slots (v1r3): the card (22 x 0.71) stands at y = -38 under the boards' bacBus sockets
    # (0, -38); obround through slots at both y = +-38, 1.0 / 0.9 round the card
    "card_slot": (24.0, 2.5, 38.0),  # length along x, width, |y| of the centre line
    # island: the cradle block of the one-piece heatsink
    "x_half": eps_bay.P["flange_in"] - 0.4,  # 0.4 to the bay flange (Manuel 2026-12-06)
    "y_half": ins.P["y_in"] - 0.1,  # 0.1 from the inserts' inner faces
    # cradles carry gap pad strips (Manuel 2026-12-08). The insert bores locate the cell; the pad lifts it against
    # their top halves, so the cell centre sits insert cradle_r - cell radius above the cradle axis.
    "cradle_r": 9.95,  # 1.5 mm gap pad for cells 18.1-18.4 (v1r1: 9.35, 18.6 cell + 0.05 radial, grease)
    "cells": (18.1, 18.4),  # LG MJ1: measured 18.2 (Manuel 2026-12-08), datasheet maximum 18.4
    "pad_t": 1.5,
    "pad_c_range": (0.10, 0.45),  # checked along the cradle arc up to the ridge tangent points
    "ridge_r": 1.5,  # between the cradles and at the sides
    "end_r": 2.0,  # cradle edges at both ends and the vertical corners
}


def ridge_angle(p=P):
    """angle from the cradle bottom to the tangent point of the ridge round between two cradles"""
    pitch = ins.P["cell_x"][1] - ins.P["cell_x"][0]
    return math.asin(pitch / 2 / (p["cradle_r"] + p["ridge_r"]))


def pad_compression(d, p=P, steps=60):
    """(min, max) pad compression along the cradle arc, bottom to the ridge tangent point, for a cell of diameter
    d lifted against the insert bores' top halves"""
    r, rc = d / 2, p["cradle_r"]
    e = ins.P["cradle_r"] - r  # cell centre above the cradle axis
    phis = [ridge_angle(p) * k / steps for k in range(steps + 1)]
    cs = [1 - (math.hypot(rc * math.sin(f), rc * math.cos(f) + e) - r) / p["pad_t"] for f in phis]
    return min(cs), max(cs)


def z_range(p=P):
    return BAY_BOTTOM - p["plate_t"], BAY_BOTTOM


def bolts():
    bx, by = ins.P["standoff"]
    return [(sx * bx, sy * by) for sx in (1, -1) for sy in (1, -1)]


def outline(z0, z1, p=P):
    """chamfered square with a half slot round each of the bay's corner nut slots, holes for the bolts"""
    h, c = p["half"], p["chamfer"]
    bp = eps_bay.P
    hw = bp["corner_slot_w"] / 2 + p["slot_gap"]
    s_in = bp["corner_d"] - bp["corner_slot_w"] - p["slot_gap"]  # inner side of the slot, along the diagonal
    u = bp["corner_slot_half"] + hw  # half width of the half slot
    s_e = c / SQ2  # chamfer face

    def xy(s, v):
        return ((s + v) / SQ2, (s - v) / SQ2)

    quarter = [(h, c - h), xy(s_e, u), xy(s_in, u), xy(s_in, -u), xy(s_e, -u), (c - h, h)]
    radii = [p["outline_r"], p["slot_edge_r"], hw, hw, p["slot_edge_r"], p["outline_r"]]
    pts, rr = [], []
    for k in range(4):
        cs, sn = round(math.cos(k * math.pi / 2)), round(math.sin(k * math.pi / 2))
        pts += [(x * cs - y * sn, x * sn + y * cs) for x, y in quarter]
        rr += radii
    plate = geom.chain_prism(pts, rr, z0, z1)
    cuts = [Part.makeCylinder(p["hole_d"] / 2, z1 - z0 + 2, V(x, y, z0 - 1)) for x, y in bolts()]
    return plate.cut(cuts + card_slots(z0, z1, p)).removeSplitter()


def card_slots(z0, z1, p=P):
    """obround through slots for the bacBus interconnect at y = +-card_slot[2]"""
    ln, w, ys = p["card_slot"]
    a, r = ln / 2, w / 2
    return [
        geom.chain_prism(
            [(-a, sy * ys - r), (a, sy * ys - r), (a, sy * ys + r), (-a, sy * ys + r)], [r - 1e-3] * 4, z0 - 1, z1 + 1
        )
        for sy in (1, -1)
    ]


def island(z_bot, p=P):
    """block less the cradles, rounds where the cradles meet and at the sides; R2 at the cradle ends and corners"""
    xh, yh, r, rr = p["x_half"], p["y_half"], p["cradle_r"], p["ridge_r"]
    cx = ins.P["cell_x"]
    L = 2 * yh + 2
    block = Part.makeBox(2 * xh, 2 * yh, -z_bot, V(-xh, -yh, z_bot))
    body = block.cut([Part.makeCylinder(r, L, V(sx * x, -yh - 1, 0), V(0, 1, 0)) for x in cx for sx in (1, -1)])
    # convex rounds of rr tangent to the neighbouring cradles (ridges) or to a cradle and the side wall: cut the
    # material above the centre, between the tangent points, that lies outside the round
    pitch = cx[1] - cx[0]
    zr = -(((r + rr) ** 2 - (pitch / 2) ** 2) ** 0.5)
    xs = (cx[0] + cx[1]) / 2
    xw = xh - rr
    zw = -(((r + rr) ** 2 - (xw - cx[1]) ** 2) ** 0.5)
    tr = rr * (pitch / 2) / (r + rr)  # ridge tangent points, +- from the centre
    tw = rr * (xw - cx[1]) / (r + rr)
    spans = [(0.0, zr, -tr, tr), (xs, zr, xs - tr, xs + tr), (-xs, zr, -xs - tr, -xs + tr)]
    spans += [(xw, zw, xw - tw, xh + 1), (-xw, zw, -xh - 1, -xw + tw)]
    cut = []
    for x, z, x0, x1 in spans:
        box = Part.makeBox(x1 - x0, L, -z + 1, V(x0, -yh - 1, z))
        cut.append(box.cut(Part.makeCylinder(rr, L + 2, V(x, -yh - 2, z), V(0, 1, 0))))
    body = body.cut(cut).removeSplitter()

    def vert(e):
        a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
        return len(e.Vertexes) == 2 and abs(a.x - b.x) < 1e-7 and abs(a.y - b.y) < 1e-7

    ends = [
        e
        for e in body.Edges
        if abs(abs(e.BoundBox.YMin) - yh) < 1e-6 and e.BoundBox.YLength < 1e-6 and e.BoundBox.ZMin > z_bot + 3
    ]
    corners = [e for e in body.Edges if vert(e) and abs(abs(e.Vertexes[0].Point.x) - xh) < 1e-6]
    return geom.fillet(body, p["end_r"], ends + corners, "heatsink cradle ends and corners")


def upper(p=P):
    z0, z1 = z_range(p)
    return outline(z0, z1, p).fuse(island(z0 + 0.5, p)).removeSplitter()


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: nickel plated, not anodised; build with FINISH=none")
    return geom.solid(upper(p), f"{NAME}-{variant}")


def neighbours():
    from . import eps_bay_insert_standoff as so

    return [
        ("bay", [eps_bay.build("18650")]),
        ("insert", eps_bay.inserts()),
        ("cell", eps_bay.cells()),
        ("standoff", so.positions(so.build("peek"))),
    ]


def slots_clear(shape):
    """the bay's corner nut slots stay open below the bay"""
    z0 = shape.BoundBox.ZMin - 1
    slot = eps_bay.all_turns(eps_bay.corner_slot(z0, BAY_BOTTOM))
    return slot.common(shape).Volume < 1e-3


def check(shape, variant, p=P):
    out = [f"overlaps a {n}" for n, others in neighbours() if any(shape.common(o).Volume > 1e-3 for o in others)]
    if not slots_clear(shape):
        out.append("covers a corner nut slot of the bay")
    lo, hi = p["pad_c_range"]
    for d in p["cells"]:
        cmin, cmax = pad_compression(d, p)
        if cmin < lo or cmax > hi:
            out.append(f"gap pad compression {cmin:.0%}-{cmax:.0%} at cell Ø{d:g}, outside {lo:.0%}-{hi:.0%}")
    return out


def notes(variant, stage):
    return [
        "NOTES",
        "1. All sizes are finished sizes, after plating.",
        f"2. {len(bolts())} × Ø{P['hole_d']:g} through for M3; "
        f"2 × {P['card_slot'][0]:g} × {P['card_slot'][1]:g} slots through.",
        f"3. Cradles carry {P['pad_t']:g} mm gap pad strips (Bergquist TGP 3500ULM) "
        f"for cells Ø{P['cells'][0]:g}–{P['cells'][1]:g}; top face in contact; bottom face lapped flat. "
        "Break sharp edges 0.1–0.3.",
        "4. Electroless nickel 5 µm after machining; gold flash optional.",
    ]


def finish_text(variant, stage):
    return "Electroless nickel 5 µm"


def docs_url(variant):
    return f"https://bac.page/eps-hs-upper-{variant}-{VERSION}"  # short tag (bac.page 24 characters)
