# SPDX-License-Identifier: CERN-OHL-S-2.0
"""EPS Bay Insert: holds one end of the four 18650 cells in the EPS Bay. Four per bay, all the same part.

The cells lie along y with their axes at z = 0 and x = +-10, +-30. Each insert takes the cell ends of one half
(top or bottom) at one end of the bay: four cradles, a slot for the battery contact PCB in front of the cell
ends, slots for the contact tabs, and pockets from below for the standoffs that hold it to the bay.

Frame: the bay (z = 0 at the cell axes, cell end faces at y = -+32.5), insert at -y, below the axes. The other
three are this part turned 180 deg about z, about y, or both: the part is mirror-symmetric about x = 0, so the
mirrored positions need no mirrored part.

Port of v4r1 (Fusion; the bay file still had v3r1 at three positions). Modelled edge breaks are left to the
ordering note (DFM 2026-11-29).
"""

from __future__ import annotations

import math

import Part
from bac_cad import chain, geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std

NAME = "eps-bay-insert"
TITLE = "EPS Bay Insert"
VERSION = "v4r2"  # v4r1 in Fusion (repo tag v3r1); every redone part gets a new revision
VARIANTS = ["18650"]
MATERIAL = std.PEEK

SQ2 = math.sqrt(2)

# inside of the EPS Bay walls (eps_bay.py builds from these): square, 22.5 deg facets, 45 deg corner faces,
# distances from the bay axis, all corners rounded
BAY_IN = {"wall": 40.95, "facet_d": 50.825, "corner_d": 53.669, "r": 2.0}
GAP = 0.2  # insert to bay walls

P = {
    # cells (18650, max sizes)
    "cell_x": (10.0, 30.0),  # axes
    "cell_end": 32.5,  # end faces at y = -+32.5 (65 mm cell)
    "cradle_r": 9.45,  # 18.6 cell + 0.15 radial
    "cradle_floor_r": 1.0,  # round between cradle and the cell end face
    "cradle_lead": 0.5,  # 45 deg lead-in at the inner face
    # block
    "x_half": BAY_IN["wall"] - GAP,
    "y_out": BAY_IN["wall"] - GAP,
    "y_in": 25.95,
    "z_bot": -12.475,
    "z_top": -0.2,  # just below the cell axes
    "in_corner_r": 0.5,  # vertical edges at the inner face
    # outer corners: the bay's inside offset by GAP (v4r1: facets on the bay's, R1)
    "corner_d": BAY_IN["corner_d"] - GAP,
    "facet_d": BAY_IN["facet_d"] - GAP,
    "corner_r": BAY_IN["r"] - GAP,
    # hex standoff slot in each outer corner, from below, open to the corner
    "corner_slot_w": 5.7,
    "corner_slot_end": 48.719,  # along the diagonal
    "corner_slot_r": 2.0,
    "corner_slot_mouth_r": 1.0,
    "corner_slot_top": -6.51,
    # pocket from below: centre channel, round standoff pockets (hex outline) under the M3 holes, open to the
    # outer face
    "pocket_top": -6.925,
    "channel_y": 35.5,
    "channel_x": 11.5494,  # centre of the channel's corner round
    "pocket_r": 2.0,
    "standoff": (20.0, 36.95),  # M3 hole axis
    "standoff_af": 8.31,
    "standoff_r": 2.4,
    "foot_x": 24.5359,  # pocket wall beside the standoff
    "foot_r": 3.0,  # where it meets the outer face
    "m3_d": 3.2,  # from the pocket up to the top
    # battery contact PCB in front of the cell ends, from z_pcb up, and the recess above the cells
    "pcb_back": 34.43,
    "pcb_x": 34.75,  # slot end (centre of its R1)
    "pcb_r": 1.0,
    "pcb_end_r": 0.8,  # slot end back into the cell end face, inside the cradle floor (R1 left a 0.09 sliver)
    "pcb_notch": (2.5, 1.5),  # v4r1: notch in the back wall at the centre, half width to its R1 centres, depth
    "recess_z": -5.2,
    # contact tab slots, through from below
    "tab_x": (25.21, 33.21),
    "tab_y": (31.83, 34.43),
    "tab_r": 1.0,
    # centre slot through the outer wall above the pocket
    "slot_x": 11.2,  # end centres
    "slot_y": 38.0,
    "slot_w": 2.0,
    # cable notches at the top of the outer face
    "cable_x": (26.75, 32.45),
    "cable_y": 35.5,
    "cable_z": -3.15,
    "cable_r": 2.0,
    "cable_mouth_r": 0.5,
    # pocket at the top of each corner, along the diagonal
    "corner_pocket_at": 51.97,  # centre of the round end, along the diagonal
    "corner_pocket_w": 3.2,
    "corner_pocket_z": -1.8,
    "corner_pocket_mouth_r": 0.5,
}


# ---------------- 2D helpers ----------------
def unit(a):
    L = math.hypot(*a)
    return (a[0] / L, a[1] / L)


def path(start, ops, z):
    """closed wire from start through ops: ("L", p) line, ("A", p, c) arc about c (the shorter one), ("C", segs)
    segments from chain.segments; closes back to start"""
    es, cur = [], start
    for op in ops:
        if op[0] == "C":
            for s in op[1]:
                if s[0] == "L":
                    es.append(geom.seg(s[1], s[2], z))
                else:
                    es.append(Part.Arc(*[V(q[0], q[1], z) for q in s[1:4]]).toShape())
                cur = s[-1] if s[0] == "L" else s[3]
            continue
        p = op[1]
        if op[0] == "L":
            if math.hypot(p[0] - cur[0], p[1] - cur[1]) > 1e-9:
                es.append(geom.seg(cur, p, z))
        else:
            c = op[2]
            r = math.hypot(p[0] - c[0], p[1] - c[1])
            m = unit((cur[0] + p[0] - 2 * c[0], cur[1] + p[1] - 2 * c[1]))
            es.append(Part.Arc(V(*cur, z), V(c[0] + m[0] * r, c[1] + m[1] * r, z), V(*p, z)).toShape())
        cur = p
    if math.hypot(cur[0] - start[0], cur[1] - start[1]) > 1e-9:
        es.append(geom.seg(cur, start, z))
    return Part.Wire(es)


def prism(wire, z1):
    z0 = wire.BoundBox.ZMin
    return Part.Face(wire).extrude(V(0, 0, z1 - z0))


def mirrored(shape):
    """shape fused with its mirror about x = 0"""
    return shape.fuse(shape.mirror(V(0, 0, 0), V(1, 0, 0))).removeSplitter()


def s_curve(c0, r0, y1, r1, side):
    """two tangent arcs: the first around c0 (radius r0), the second tangent to the line y = y1 with its centre
    on side (-1 below, +1 above) of the line; second centre beyond the first in +x. -> (centre 2, tangent point,
    point on y1)"""
    yc = y1 + side * r1
    dx = math.sqrt((r0 + r1) ** 2 - (yc - c0[1]) ** 2)
    c1 = (c0[0] + dx, yc)
    t = (c0[0] + dx * r0 / (r0 + r1), c0[1] + (yc - c0[1]) * r0 / (r0 + r1))
    return c1, t, (c1[0], y1)


def corner_xy(d, w):
    """diagonal coordinates of the +x -y corner -> (x, y): d along (1, -1), w along (1, 1)"""
    return ((d + w) / SQ2, (w - d) / SQ2)


def line_cross(n1, d1, n2, d2):
    det = n1[0] * n2[1] - n1[1] * n2[0]
    return ((d1 * n2[1] - d2 * n1[1]) / det, (n1[0] * d2 - n2[0] * d1) / det)


# ---------------- features ----------------
def outline(p, z0, z1, slots=False):
    """block section with the outer corners and the inner corner rounds. With slots: the hex standoff slot in
    each outer corner, R1 at its mouth into the 22.5 deg facets (the slot takes the whole 45 deg face)"""
    xh, yo, yi = p["x_half"], p["y_out"], p["y_in"]
    a = math.radians(22.5)
    nf1, nc, nf2 = (math.cos(a), -math.sin(a)), (1 / SQ2, -1 / SQ2), (math.sin(a), -math.cos(a))
    cr = p["corner_r"]
    v0, v3 = line_cross((1, 0), xh, nf1, p["facet_d"]), line_cross(nf2, p["facet_d"], (0, -1), yo)
    if slots:
        hw, e = p["corner_slot_w"] / 2, p["corner_slot_end"]
        nw = (1 / SQ2, 1 / SQ2)  # w = (x + y) / sqrt 2
        mid = [
            line_cross(nf1, p["facet_d"], nw, hw),
            corner_xy(e, hw),
            corner_xy(e, -hw),
            line_cross(nw, -hw, nf2, p["facet_d"]),
        ]
        mr, sr = p["corner_slot_mouth_r"], p["corner_slot_r"]
        mid_r = [mr, sr, sr, mr]
    else:
        mid = [line_cross(nf1, p["facet_d"], nc, p["corner_d"]), line_cross(nc, p["corner_d"], nf2, p["facet_d"])]
        mid_r = [cr, cr]
    v = [v0, *mid, v3]
    pts = [(-xh, -yi), (xh, -yi), *v, *[(-x, y) for x, y in reversed(v)]]
    rv = [cr, *mid_r, cr]
    radii = [p["in_corner_r"]] * 2 + rv + list(reversed(rv))
    return geom.chain_prism(pts, radii, z0, z1)


def lower_pocket(p):
    """pocket from below, x >= 0 half mirrored: channel, standoff pocket, foot wall"""
    z0, yo = p["z_bot"] - 1, p["y_out"]
    sx, sy = p["standoff"][0], -p["standoff"][1]
    a = p["standoff_af"] / 2
    pr = p["pocket_r"]
    s60, c60 = math.sin(math.radians(60)), 0.5
    n_ul, t_ul, n_ur = (-s60, c60), (c60, s60), (s60, c60)
    # channel corner round, then a round tangent to the standoff pocket's upper left flat
    c1 = (p["channel_x"], -p["channel_y"] - pr)
    base = (sx + n_ul[0] * (a + pr), sy + n_ul[1] * (a + pr))  # on the flat offset by pr
    fx, fy = base[0] - c1[0], base[1] - c1[1]
    b = fx * t_ul[0] + fy * t_ul[1]
    s = -b + math.sqrt(b * b - (fx * fx + fy * fy - (2 * pr) ** 2))
    c2 = (base[0] + t_ul[0] * s, base[1] + t_ul[1] * s)
    t12 = ((c1[0] + c2[0]) / 2, (c1[1] + c2[1]) / 2)
    t2 = (c2[0] - n_ul[0] * pr, c2[1] - n_ul[1] * pr)
    # standoff pocket top corners, its upper right flat into the foot wall, foot round at the outer face
    tl = line_cross(n_ul, n_ul[0] * sx + n_ul[1] * sy + a, (0, 1), sy + a)
    tr = line_cross(n_ur, n_ur[0] * sx + n_ur[1] * sy + a, (0, 1), sy + a)
    fw = line_cross(n_ur, n_ur[0] * sx + n_ur[1] * sy + a, (1, 0), p["foot_x"])
    fo = (p["foot_x"], -yo)
    g = (p["foot_x"] + p["foot_r"] + 0.5, -yo)
    sr = p["standoff_r"]
    segs = chain.segments([t2, tl, tr, fw, fo, g, (g[0], -yo - 1)], [0, sr, sr, pr, p["foot_r"], 0, 0], False)
    w = path(
        (0, -yo - 1),
        [("L", (0, -p["channel_y"])), ("L", (c1[0], -p["channel_y"])), ("A", t12, c1), ("A", t2, c2), ("C", segs)],
        z0,
    )
    return mirrored(prism(w, p["pocket_top"]))


def recess(p):
    """above the contact PCB floor: everything inside the outer wall, the PCB slot, the v4r1 centre notch"""
    yi, yb, ye = p["y_in"] - 1, -p["pcb_back"], -p["cell_end"]
    r = p["pcb_r"]
    nx, nd = p["pcb_notch"]
    cn = (nx, yb - nd + r)
    cn2, tn, mn = s_curve(cn, r, yb, r, -1)
    ce = (p["pcb_x"], yb + r)
    ce2, te, me = s_curve(ce, r, ye, p["pcb_end_r"], -1)
    ops = [
        ("L", (0, yb - nd)),
        ("L", (nx, yb - nd)),
        ("A", tn, cn),
        ("A", mn, cn2),
        ("L", (ce[0], yb)),
        ("A", te, ce),
        ("A", me, ce2),
        ("L", (p["pcb_x"], ye)),
        ("L", (p["pcb_x"], -yi)),
    ]
    w = path((0, -yi), ops, p["recess_z"])
    return mirrored(prism(w, p["z_top"] + 1))


def tab_slots(p):
    """contact tab slots, through from below to the PCB floor. Where they run into the cradles the edge stays
    sharp (Fusion had an R1 blend over the cradle surface there)"""
    (x0, x1), (y0, y1), r = p["tab_x"], p["tab_y"], p["tab_r"]
    z0 = p["z_bot"] - 1
    s = Part.Face(geom.rrect(x0, x1, -y1, -y0, r, z0)).extrude(V(0, 0, p["recess_z"] - z0))
    return mirrored(s)


def cradles(p):
    """revolved: floor at the cell end face, R1 round, bore, lead-in at the inner face"""
    r, rf, ld = p["cradle_r"], p["cradle_floor_r"], p["cradle_lead"]
    ye, yi = -p["cell_end"], -p["y_in"]
    out = []
    for xc in p["cell_x"]:
        for x in (xc, -xc):

            def q(rr, y, x=x):
                return V(x + rr, y, 0)

            es = [
                Part.LineSegment(q(0, ye), q(r - rf, ye)).toShape(),
                Part.Arc(
                    q(r - rf, ye),
                    q(r - rf + rf * math.sin(math.pi / 4), ye + rf - rf * math.cos(math.pi / 4)),
                    q(r, ye + rf),
                ).toShape(),
                Part.LineSegment(q(r, ye + rf), q(r, yi - ld)).toShape(),
                Part.LineSegment(q(r, yi - ld), q(r + ld + 1, yi + 1)).toShape(),
                Part.LineSegment(q(r + ld + 1, yi + 1), q(0, yi + 1)).toShape(),
                Part.LineSegment(q(0, yi + 1), q(0, ye)).toShape(),
            ]
            out.append(Part.Face(Part.Wire(es)).revolve(V(x, 0, 0), V(0, 1, 0), 360))
    return out


def top_cuts(p):
    """centre slot, M3 holes, cable notches, corner pockets"""
    ztop = p["z_top"] + 1
    cuts = []
    sx, sy, hw = p["slot_x"], -p["slot_y"], p["slot_w"] / 2
    zp = p["pocket_top"] - 0.5
    ends = [(-sx - hw, sy - hw), (sx + hw, sy - hw), (sx + hw, sy + hw), (-sx - hw, sy + hw)]
    cuts.append(geom.chain_prism(ends, [hw] * 4, zp, ztop))
    for x in (p["standoff"][0], -p["standoff"][0]):
        cuts.append(Part.makeCylinder(p["m3_d"] / 2, ztop - zp, V(x, -p["standoff"][1], zp)))
    (x0, x1), yo = p["cable_x"], -p["y_out"]
    cr, mr = p["cable_r"], p["cable_mouth_r"]
    pts = [
        (x0 - 1, yo),
        (x0, yo),
        (x0, -p["cable_y"]),
        (x1, -p["cable_y"]),
        (x1, yo),
        (x1 + 1, yo),
        (x1 + 1, yo - 1),
        (x0 - 1, yo - 1),
    ]
    cuts.append(mirrored(geom.chain_prism(pts, [0, mr, cr, cr, mr, 0, 0, 0], p["cable_z"], ztop)))
    hw, dc, e, mr = (
        p["corner_pocket_w"] / 2,
        p["corner_d"],
        p["corner_pocket_at"] - p["corner_pocket_w"] / 2,
        p["corner_pocket_mouth_r"],
    )
    dw = [(60, -hw - 2), (dc, -hw - 2), (dc, -hw), (e, -hw), (e, hw), (dc, hw), (dc, hw + 2), (60, hw + 2)]
    cuts.append(
        mirrored(
            geom.chain_prism([corner_xy(d, w) for d, w in dw], [0, 0, mr, hw, hw, mr, 0, 0], p["corner_pocket_z"], ztop)
        )
    )
    return cuts


def insert(p=P):
    name = NAME
    zs = p["corner_slot_top"]
    body = outline(p, p["z_bot"], zs, True).fuse(outline(p, zs, p["z_top"])).removeSplitter()
    cuts = [lower_pocket(p), recess(p), tab_slots(p), *cradles(p), *top_cuts(p)]
    body = body.cut(cuts).removeSplitter()
    return geom.solid(body, name)


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME} {variant}: anodise compensation not implemented yet, build with FINISH=none")
    return insert(p)


def check(shape, variant, p=P):
    return []


def docs_url(variant):
    return f"https://bac.page/eps-bay-insert-{VERSION}"  # short tag (bac.page 24 characters)
