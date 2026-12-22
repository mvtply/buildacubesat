# SPDX-License-Identifier: CERN-OHL-S-2.0
"""EPS Bay: 30 mm frame between the rails that holds four 18650 cells in four EPS Bay Inserts.

Frame: the CubeSat frame, z = 0 at the cell axes and at a rail bolt station; the bay spans three rail pitches,
its joints at z = -+15 on the rail slot stations. Cells along y (eps_bay_insert.py).

Layers: a bottom flange the inserts sit on, with bosses that reach up into the inserts' standoff pockets (a nut
pocket from below, M3 through); the walls up to the top inserts' top face; the corner brackets up to the joint.
The outer outline is the end frame's ring (the panel grooves line up); each corner takes the rail's inner corner.

Outlines are written for the +x +y quadrant and mirrored, or for one side and turned. Modelled edge breaks are
left to the ordering note (DFM 2026-11-29).
"""

from __future__ import annotations

import math

import Part
from bac_cad import chain, geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std
from ..compensation import offset
from . import end, rail
from . import eps_bay_insert as ins
from .eps_bay_insert import line_cross, path, unit

NAME = "eps-bay"
TITLE = "EPS Bay"
VERSION = "v5r5"  # v5r4 in Fusion (repo tag v4r3); every redone part gets a new revision
VARIANTS = ["18650"]
PRINTS = ["18650"]  # also as print files (sold printed)
ANODISE = std.ALL_TYPE_II

SQ2 = math.sqrt(2)
R = rail.P
E = end.P
HALF = std.ENVELOPE_XY / 2

P = {
    # heights
    "pitches": 3,  # joints at z = -+1.5 pitches
    "gap": R["slot_w"],  # shim at each joint (v5r4: 1.05)
    "slot_w": R["slot_w"],  # shim recesses at the slot stations inside the bay (v5r4: 1.05)
    "ledge_z": ins.P["z_bot"],  # flange top, the bottom inserts sit on it
    "wall_top": -ins.P["z_bot"],  # top of the walls = top of the top inserts
    # walls
    "wall_in": ins.BAY_IN["wall"],  # inner faces
    "facet_d": ins.BAY_IN["facet_d"],  # inner 22.5 deg facets, distance from the axis
    "corner_d": ins.BAY_IN["corner_d"],  # inner 45 deg face
    "in_r": ins.BAY_IN["r"],
    # flange (y walls: around the bosses; x walls and corners: plain)
    "flange_in": 36.95,
    "flange_mid": 39.5,  # between the bosses
    "flange_corner_d": 47.669,
    "flange_r": 2.0,
    "flange_mid_x": 11.3514,  # centre of the round at the end of flange_mid
    # bosses under the inserts' standoff pockets
    "boss": ins.P["standoff"],
    "boss_af": 7.91,  # hexagon, flats along x
    "boss_r": 2.2,
    "boss_pad_x": 4.336,  # half width of the pad to the wall
    "boss_pad_r": 2.0,  # pad side into the hexagon
    "boss_wall_r": 3.0,
    "boss_top": -6.975,
    "nut_af": 5.91,  # M3 nut pocket from below
    "nut_r": 1.0,
    "nut_top": -9.475,
    "boss_hole_d": 3.2,
    # slot through the flange in each corner, across the diagonal, outer side on the inner 45 deg face
    "corner_slot_w": 3.6,
    "corner_slot_half": 1.75,  # end centres
    # bracket ends at the top, at the end frame's S-jog inflection
    "bracket_r": 1.75,
    # shim recess at the rail slot stations inside the bay: 3 mm shim from the slot floor + clearance
    "shim_w": 3.0,
    "shim_gap": 0.2,
    # holes: (z, diameter) in the y walls and x walls at -+hole_at, and on the diagonals
    "hole_at": 29.6,
    "holes_y": ((0.0, 3.2), (-10.0, std.M3_TAP_DRILL), (10.0, std.M3_TAP_DRILL)),
    "holes_x": ((0.0, std.M3_TAP_DRILL), (-10.0, std.M3_TAP_DRILL), (10.0, std.M3_TAP_DRILL)),
    # dowel holes at the rail dowel stations (v5r4: 2.45)
    "holes_diag": ((0.0, std.M3_TAP_DRILL), (-10.0, 3.2), (10.0, 3.2), (-5.0, std.DOWEL_2_5), (5.0, std.DOWEL_2_5)),
}


def z_range(p=P):
    h = p["pitches"] * R["pitch"] / 2
    return -h + p["gap"] / 2, h - p["gap"] / 2


def turned(shape, k):
    return end.turned(shape, k)


def all_turns(shape):
    return shape.fuse([turned(shape, k) for k in (1, 2, 3)]).removeSplitter()


def mirror_xy(shape):
    s = ins.mirrored(shape)
    return s.fuse(s.mirror(V(0, 0, 0), V(0, 1, 0))).removeSplitter()


def diag_xy(s, u):
    """+x +y corner: s along (1, 1), u along (1, -1) -> (x, y)"""
    return ((s + u) / SQ2, (s - u) / SQ2)


# ---------------- outlines ----------------
def outer(z0, z1):
    """the end frame's ring outline, with the rail notches"""
    body = geom.chain_prism(*end.outer_ring(E), z0, z1)
    return body.cut(all_turns(rail_notch(z0 - 1, z1 + 1))).removeSplitter()


def rail_notch(z0, z1):
    """rail section at the +x +y corner. Its inside corners stay sharp: each face is cut with the tool's end on
    5 axes, from the open rail side (Manuel 2026-12-02)"""
    a = HALF - R["w"]
    k = 2 * a + R["inner_cut"]
    far = HALF + 1
    pts = [(a, k - a), (k - a, a), (far, a), (far, far), (a, far)]
    return Part.Face(geom.poly(pts, z0)).extrude(V(0, 0, z1 - z0))


def wall_void(z0, z1, p=P):
    """inside of the walls: square, 22.5 deg facets, 45 deg corner faces, all corners rounded"""
    a = math.radians(22.5)
    n1, nc, n2 = (math.sin(a), math.cos(a)), (1 / SQ2, 1 / SQ2), (math.cos(a), math.sin(a))
    w, f, c = p["wall_in"], p["facet_d"], p["corner_d"]
    quad = [  # x wall to y wall
        line_cross(n2, f, (1, 0), w),
        line_cross(nc, c, n2, f),
        line_cross(n1, f, nc, c),
        line_cross((0, 1), w, n1, f),
    ]
    pts = []
    for k in range(4):
        ca, sa = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
        pts += [(x * ca - y * sa, x * sa + y * ca) for x, y in quad]
    return geom.chain_prism(pts, [p["in_r"]] * len(pts), z0, z1)


def hexagon(c, af):
    """corners of a hexagon with flats along x, from the lower left corner on, counter-clockwise"""
    rc = af / math.sqrt(3)
    return [(c[0] + rc * math.cos(math.radians(a)), c[1] + rc * math.sin(math.radians(a))) for a in range(240, 600, 60)]


def flange_void(z0, z1, p=P):
    """inside of the flange, +x +y quadrant (mirrored): flange_mid between the bosses, an S of three rounds into
    the boss hexagon's lower left flank, round the hexagon, flange_in to the corner face and down the x wall"""
    r, fr = p["flange_r"], p["boss_r"]
    bc, ap = p["boss"], p["boss_af"] / 2
    s60 = math.sin(math.radians(60))
    n_ll, n_lr = (-s60, -0.5), (s60, -0.5)  # outward normals of the lower flanks
    hx = hexagon(bc, p["boss_af"])  # lower left, lower right, ...
    fi, fm = p["flange_in"], p["flange_mid"]
    # round between the lower right flank and flange_in; the one on the left is its mirror about the boss axis
    d_r = line_cross(n_lr, n_lr[0] * bc[0] + n_lr[1] * bc[1] + ap, (0, 1), fi)
    c4x = bc[0] + (ap + r - n_lr[1] * (fi - r - bc[1])) / n_lr[0]
    c3 = (2 * bc[0] - c4x, fi - r)
    t3 = (c3[0] - n_ll[0] * r, c3[1] - n_ll[1] * r)
    c1 = (p["flange_mid_x"], fm - r)
    # convex round between c1 and c3, tangent to both
    dx, dy = c3[0] - c1[0], c3[1] - c1[1]
    d = math.hypot(dx, dy)
    h = math.sqrt((2 * r) ** 2 - (d / 2) ** 2)
    c2 = (c1[0] + dx / 2 - dy / d * h, c1[1] + dy / 2 + dx / d * h)
    t12 = ((c1[0] + c2[0]) / 2, (c1[1] + c2[1]) / 2)
    t23 = ((c2[0] + c3[0]) / 2, (c2[1] + c3[1]) / 2)
    nc = (1 / SQ2, 1 / SQ2)
    e1 = line_cross((0, 1), fi, nc, p["flange_corner_d"])
    e2 = line_cross(nc, p["flange_corner_d"], (1, 0), fi)
    segs = chain.segments([t3, hx[0], hx[1], d_r, e1, e2, (fi, 0)], [0, fr, fr, r, r, r, 0], False)
    ops = [("L", (0, fm)), ("L", (c1[0], fm)), ("A", t12, c1), ("A", t23, c2), ("A", t3, c3), ("C", segs)]
    return mirror_xy(ins.prism(path((0, 0), ops, z0), z1))


def boss(z0, z1, p=P):
    """+x +y boss: hexagon (lower half) and the pad up to the wall"""
    bc, af = p["boss"], p["boss_af"]
    hx = hexagon(bc, af)
    s3 = math.sqrt(3)
    xl, xr = bc[0] - p["boss_pad_x"], bc[0] + p["boss_pad_x"]
    yl = hx[0][1] + (hx[0][0] - xl) * s3  # pad side meets the lower flank
    yr = hx[1][1] + (xr - hx[1][0]) * s3
    w = p["wall_in"]
    pts = [
        (xl, yl),
        hx[0],
        hx[1],
        (xr, yr),
        (xr, w),
        (xr + 5, w),
        (xr + 5, w + 0.5),
        (xl - 5, w + 0.5),
        (xl - 5, w),
        (xl, w),
    ]
    pr, br, wr = p["boss_pad_r"], p["boss_r"], p["boss_wall_r"]
    return geom.chain_prism(pts, [pr, br, br, pr, wr, 0, 0, 0, 0, wr], z0, z1)


def boss_cuts(z0, p=P):
    bc = p["boss"]
    nut = geom.chain_prism(hexagon(bc, p["nut_af"]), [p["nut_r"]] * 6, z0, p["nut_top"])
    hole = Part.makeCylinder(p["boss_hole_d"] / 2, p["boss_top"] + 1 - p["nut_top"] + 0.5, V(*bc, p["nut_top"] - 0.5))
    return [nut, hole]


def corner_slot(z0, z1, p=P):
    so = p["corner_d"] - p["corner_slot_w"] / 2
    hu, hw = p["corner_slot_half"], p["corner_slot_w"] / 2
    pts = [diag_xy(so - hw, -hu - hw), diag_xy(so - hw, hu + hw), diag_xy(so + hw, hu + hw), diag_xy(so + hw, -hu - hw)]
    return geom.chain_prism(pts, [hw] * 4, z0, z1)


def top_cut(z0, z1, p=P):
    """above the walls, between the corner brackets: +y side, turned. The bracket ends at the S-jog inflection
    with rounds into the inner face and the outer round"""
    infl, _ = end.s_jog(E)
    e, rr = infl[1], p["bracket_r"]
    w = p["wall_in"]
    ci = (e + rr, w + rr)
    cv = (end.P["bump_y"], E["bump_out"] - E["ring_r"])  # outer convex round of the jog, on the +y side
    dx = cv[0] - ci[0]
    co = (ci[0], cv[1] + math.sqrt((E["ring_r"] - rr) ** 2 - dx * dx))
    u = unit((co[0] - cv[0], co[1] - cv[1]))
    to = (cv[0] + u[0] * E["ring_r"], cv[1] + u[1] * E["ring_r"])
    top = HALF + 1
    ops = [
        ("L", (ci[0], 0)),
        ("L", (ci[0], w)),
        ("A", (e, ci[1]), ci),
        ("L", (e, co[1])),
        ("A", to, co),
        ("L", (to[0], top)),
        ("L", (0, top)),
    ]
    s = ins.mirrored(ins.prism(path((0, 0), ops, z0), z1))
    return all_turns(s)


def shim_recesses(z0, z1, p=P):
    """at each rail slot station inside the bay: everything beyond the shim, at all four corners"""
    s_floor = HALF * SQ2 - R["slot_floor"]
    sr = s_floor - p["shim_w"] - p["shim_gap"]
    hw = p["slot_w"] / 2
    pitch = R["pitch"]
    cuts = []
    k = math.ceil((z0 - pitch / 2) / pitch)
    while (zs := pitch / 2 + k * pitch) < z1:
        if zs - hw > z0 and zs + hw < z1:
            pts = [diag_xy(sr, -40), diag_xy(sr, 40), diag_xy(90, 40), diag_xy(90, -40)]
            cuts.append(Part.Face(geom.poly(pts, zs - hw)).extrude(V(0, 0, 2 * hw)))
        k += 1
    return [turned(c, k) for c in cuts for k in range(4)]


def holes(p=P, g=0.0):
    """g: anodise growth; tap drill holes stay bare"""
    a, L = p["hole_at"], 8.0
    cuts = []

    def r(d):
        return d / 2 if d == std.M3_TAP_DRILL else d / 2 + g

    for sx in (1, -1):
        for sy in (1, -1):
            for z, d in p["holes_y"]:
                cuts.append(Part.makeCylinder(r(d), L, V(sx * a, sy * (p["wall_in"] - 1), z), V(0, sy, 0)))
            for z, d in p["holes_x"]:
                cuts.append(Part.makeCylinder(r(d), L, V(sx * (p["wall_in"] - 1), sy * a, z), V(sx, 0, 0)))
            n = V(sx, sy, 0).normalize()
            for z, d in p["holes_diag"]:
                o = n * (p["corner_d"] - 1.5)
                cuts.append(Part.makeCylinder(r(d), L, V(o.x, o.y, z), n))
    return cuts


def bay(p=P, g=0.0):
    """g: anodise growth (bac_cad.finish); material prisms shrink by it, cuts grow"""
    z0, z1 = z_range(p)
    lz, wt = p["ledge_z"], p["wall_top"]
    body = offset(outer(z0, z1), -g)
    body = body.cut([offset(wall_void(lz, z1 + 1, p), g), offset(flange_void(z0 - 1, lz, p), g)]).removeSplitter()
    # the bosses reach 0.5 into the flange, so no seam opens at the ledge
    bosses = mirror_xy(offset(boss(lz - 0.5, p["boss_top"], p), -g))
    body = body.fuse(bosses).removeSplitter()
    cuts = [mirror_xy(offset(c, g)) for c in boss_cuts(z0 - 1, p)]
    cuts.append(all_turns(offset(corner_slot(z0 - 1, lz + 1, p), g)))
    cuts.append(offset(top_cut(wt, z1 + 1, p), g))
    cuts += [offset(c, g) for c in shim_recesses(z0, z1, p)]
    cuts += holes(p, g)
    body = body.cut(cuts).removeSplitter()
    return geom.solid(body, NAME)


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    return bay(p, finish.g)


def cells():
    """18650 cells at their largest (18.6 x 65), end edges R1 like the cradle floor"""
    c, out = ins.P, []
    for x in c["cell_x"]:
        for sx in (1, -1):
            cyl = Part.makeCylinder(9.3, 2 * c["cell_end"], V(sx * x, -c["cell_end"], 0), V(0, 1, 0))
            out.append(
                cyl.makeFillet(c["cradle_floor_r"], [e for e in cyl.Edges if e.Curve.TypeId == "Part::GeomCircle"])
            )
    return out


def inserts():
    """the insert at its four places: as built (-y bottom), turned about z, y and x"""
    i = ins.build(ins.VARIANTS[0])
    return [i] + [i.copy().rotate(V(0, 0, 0), ax, 180) for ax in (V(0, 0, 1), V(0, 1, 0), V(1, 0, 0))]


def shims(p=P):
    """1.5 x 3 x 20 shims in the rail slots at every slot station from joint to joint, +x +y corner, turned"""
    s0 = HALF * SQ2 - R["slot_floor"]
    z0, z1 = z_range(p)
    out = []
    for zs in (-15.0, -5.0, 5.0, 15.0):
        pts = [diag_xy(s0 - p["shim_w"], -10), diag_xy(s0 - p["shim_w"], 10), diag_xy(s0, 10), diag_xy(s0, -10)]
        out.append(Part.Face(geom.poly(pts, zs - 0.75)).extrude(V(0, 0, 1.5)))
    return [turned(s, k) for s in out for k in range(4)]


def check(shape, variant, p=P):
    """fit with the rails (1U, centred), the shims, the four inserts and the cells -> list of failures"""
    out = []
    bb = shape.BoundBox
    z0, z1 = z_range(p)
    if abs(bb.ZMin - z0) > 1e-6 or abs(bb.ZMax - z1) > 1e-6:
        out.append(f"height {bb.ZMin:.3f}..{bb.ZMax:.3f}, expected {z0:g}..{z1:g}")
    if max(bb.XMax, bb.YMax, -bb.XMin, -bb.YMin) > HALF - R["w"] + R["channel_at"] + R["channel_w"] + 1e-6:
        out.append("wider than the rails' channels")
    r = rail.build("1U-chamfer")
    rails = [turned(r, k) for k in range(4)]
    its = inserts()

    def clash(a, b):
        return a.common(b).Volume > 1e-3

    for name, group in (("rail", rails), ("shim", shims(p)), ("insert", its)):
        n = sum(clash(shape, g) for g in group)
        if n:
            out.append(f"{n} {name}(s) overlap the bay")
    for c in cells():
        if any(clash(c, g) for g in [shape, *its]):
            out.append("a cell overlaps the bay or an insert")
    return out


def extra_notes(variant):
    return [
        f"Holes Ø{std.M3_TAP_DRILL:g}: tap M3-6H.",
        f"Holes Ø{std.DOWEL_2_5:g}: light press fit for ISO 2338 Ø2.5 dowel pins.",
        "M3 nut pockets from below in the flange bosses.",
    ]


def docs_url(variant):
    return f"https://bac.page/{NAME}-{variant}-{VERSION}"
