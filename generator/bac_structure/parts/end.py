# SPDX-License-Identifier: CERN-OHL-S-2.0
"""End pieces: one frame between the rail ends, four variants.

    frame          open frame with an inner rim at the top
    cap            frame with the top closed
    plate          bottom plate with a 10 mm grid of M3 holes
    frame-antenna  bottom flange with bosses for a deployable antenna, one bacBus cutout (the cable notch at -y)
    frame-antenna-no-bacbus, frame-antenna-dual-bacbus: the same without the cutout, or with a second one at +y
    antenna-volume reference body: the space for the antenna module in the antenna frame

Frame: the CubeSat frame at the +z end of a 1U (z = 0 at the cube center, rail ends at z = 56.75); other sizes
shift by half the length difference. The piece sits between the rail ends, 0.5 below them, and is held by four
M3 screws along the corner diagonals into the rails' end holes.

Layers, from the bottom: the ring between the rails, the lips of the panel grooves, and the top flange with the
ears. Outlines are written for the +x side and turned four times; every side is mirror-symmetric about its center.
"""

from __future__ import annotations

import math

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std
from ..compensation import offset
from . import rail

NAME = "end"
TITLE = "End"
# repo tags frame v1r1, cap v1r1, plate v1r1, frame-antenna v1r2; every redone part gets a new revision
ANTENNA = {"frame-antenna": (-1,), "frame-antenna-no-bacbus": (), "frame-antenna-dual-bacbus": (-1, 1)}  # notch sides
# the three bacBus variants as in end-frame-antenna-v1r2 (Manuel 2026-12-09), released together under one tag
VERSIONS = {"frame": "v1r2", "cap": "v1r2", "plate": "v2r1", "antenna-volume": "v1r2"} | {a: "v1r3" for a in ANTENNA}
VERSION = "v1r1"  # family default, see VERSIONS
# antenna-volume v1r2: the rail screw head notches cut through the lower body too (v1r1 stuck out up to 1 mm), Manuel
# 2026-12-10


def render_face(variant):
    """release render: the Zm side of the antenna volume to the front (Manuel 2026-12-10)"""
    return "zm" if variant == VOLUME else None


VARIANTS = ["frame", "cap", "plate", *ANTENNA, "antenna-volume"]
VOLUME = "antenna-volume"
PRINTS = ["frame", "cap", "plate", "frame-antenna-no-bacbus"]  # also as print files (sold printed)


def anodise(variant, stage):
    """flight end plates black, everything else clear (Manuel 2026-12-02)"""
    if variant == VOLUME:
        return None
    return "II-black" if stage == "flight" and variant == "plate" else "II-clear"


def material(variant):
    return "Reference volume, not made" if variant == VOLUME else std.AL


def drawing(variant):
    return None if variant == VOLUME else "standard"


SQ2 = math.sqrt(2)
R = rail.P
HALF = std.ENVELOPE_XY / 2
Z_END = std.RAIL_LENGTH["1U"] / 2  # rail end face

P = {
    # heights
    "top_gap": 0.5,  # top face below the rail end
    "height": 8.25,
    "flange_t": 2.0,  # top flange: ears and inner rim
    "groove_d": 2.0,  # panel groove under the ears
    # ring between the rails
    "ring_out": HALF - R["channel_at"] - R["channel_w"],  # flush with the inner edge of the rail channels
    "ring_t": 2.0,
    "ring_r": 3.0,  # inside corners and the rounds of the bumps
    "corner_t": 7.5,  # ring corner, from the rail's inner corner face
    # bump under each ear: the inner wall of the panel groove
    "bump_out": 44.55,
    "bump_y": 24.5426,  # center of its lower round
    # ears: the top flange beyond the ring, beside each rail
    "ear_out": 49.4,
    "ear_gap": 0.2,  # to the rail's inner face
    "ear_r": 2.0,  # lower outer corner
    "ear_corner_r": 0.5,  # upper outer corner
    "ear_notch_r": 3.0,  # ear edge into the rail notch
    "lip_in": 47.8,  # outer wall of the panel groove
    "lip_r": 0.5,
    "lip_chamfer": 0.5,  # lead-in for the panel
    # inner rim of the top flange (frame, cap)
    "rim_w": 4.0,
    "rim_r": 2.0,
    # rail notch at each corner
    "relief_r": 0.5,  # at the rail's two inner corner edges (v1: 0.375)
    "relief_round": 0.5,  # where a relief meets the notch face
    "lead_in": 0.35,  # 45 deg, bottom edges of the notch
    # M3 screws into the rail end holes
    "screw_d": 3.2,
    # cap: the screws sit in slots open to the bottom, so the cap goes on over them
    "cap_tri_at": 20.0,  # x = y of the triangular hole ...
    "cap_tri_half": 2.0,  # ... its two base circles across the diagonal ...
    "cap_tri_apex": 3.0,  # ... and the apex circle further out
    "cap_slot_half": 3.419,  # slot across the diagonal, against the corner face
    "cap_hole_r": 1.75,
    "cap_groove_d": 1.0,  # groove under the plate from the triangle to the slot, screw_d wide
    # bottom plate (plate) and bottom flange (frame-antenna)
    "base_t": 2.0,
    "vent_r": 0.879,  # slot across the diagonal at each corner, against the corner face ...
    "vent_half": 1.75,  # ... centers this far from the diagonal
    # plate
    "grid": 10.0,  # M3 holes, 7 x 7 without the corners
    "grid_n": 3,  # holes from the center to each side
    "hole_d": std.M3_CLEARANCE,  # plain: no hex sockets or 5 mm grid marks (Manuel, 2026-12-02)
    "slot_x": 12.81,  # slots at +y and -y
    "slot_y": (35.55, 40.45),
    "slot_r": (2.0, 1.0),  # inner, outer corners
    # frame-antenna: bottom flange with four bosses in a turned pattern
    "flange_w": 4.0,  # from the ring's inner face; corners 4.0 inside the corner face
    "flange_r": 3.0,
    "boss_at": (35.0, 25.0),  # and turned by 90 deg
    "boss_r": 5.0,
    "boss_hole_d": 3.2,
    "socket_af": 5.55,  # hex socket for an M3 standoff, from the bottom
    "socket_d": 1.0,
    "socket_relief_r": 0.6,  # at the hex corners ...
    "socket_round": 1.2,  # ... blended into the flats
    "cable_x": (-12.81, 12.81),  # cable notch at -y (v1r2: -12.81 to 12.51)
    "cable_y": 40.45,
    "cable_r": (1.0, 2.0),  # bottom, mouth corners
    # antenna-volume (Fusion "Antenna Volume", in the antenna frame file)
    "av": {
        "gap": 0.6,  # upper body inside the ring's inner outline
        "top_gap": 0.25,  # below the frame top
        "opening_gap": 0.4,  # lower body inside the flange opening
        "depth": 6.0,  # lower body below the flange top, 4 mm below the frame
        "head_half": 3.45,  # rail screw head notch, half width ...
        "head_depth": 5.4,  # ... floor this far inside the frame's inner corner face
        "head_r": 1.5,  # floor corners (original 1.5 / 1.7)
        "head_mouth_r": 1.5,  # mouth (original 1.3 / 1.5)
        "head_recess": (6.5, 0.5),  # M3 head at each boss: dia, depth from the top
        "slit_at": 23.8,  # bottom slit: where its axis leaves the side, turned like the bosses ...
        "slit_len": 3.1,  # ... to the center of its round end, along the corner diagonal
        "slit_w": 1.0,
        "slit_h": 0.5,
    },
}


def parse(variant):
    if variant not in VARIANTS:
        raise ValueError(f"end piece {variant!r}: choose one of {', '.join(VARIANTS)}")
    return variant


def levels(p=P):
    """z of bottom, groove bottom, flange bottom, top"""
    top = Z_END - p["top_gap"]
    fl = top - p["flange_t"]
    return top - p["height"], fl - p["groove_d"], fl, top


def turned(shape, k):
    return shape.copy().rotate(V(0, 0, 0), V(0, 0, 1), 90 * k) if k else shape


def mirrored_y(pts):
    return [(x, -y) for x, y in reversed(pts)]


def s_jog(p=P):
    """the S-curve from the ring face to the bump: (inflection point, unit direction there)"""
    r = p["ring_r"]
    cv = (p["bump_out"] - r, p["bump_y"])  # convex round
    dx = cv[0] - (p["ring_out"] + r)
    cc = (p["ring_out"] + r, cv[1] - math.sqrt(4 * r * r - dx * dx))  # concave round, tangent to it
    infl = ((cc[0] + cv[0]) / 2, (cc[1] + cv[1]) / 2)
    n = ((cv[0] - cc[0]) / (2 * r), (cv[1] - cc[1]) / (2 * r))  # from the concave to the convex center
    return infl, (n[1], -n[0])


def outer_ring(p=P):
    """closed corner list and radii of the ring's outer outline (all four sides)"""
    r = p["ring_r"]
    k = HALF - R["w"] + HALF - R["channel_at"] - R["channel_w"]  # corner chamfer x + y = k, through the channel edges
    infl, d = s_jog(p)
    t = (p["bump_out"] - p["ring_out"]) / 2 / d[0]  # inflection to either corner of the jog
    lo = (infl[0] - d[0] * t, infl[1] - d[1] * t)
    hi = (infl[0] + d[0] * t, infl[1] + d[1] * t)
    half = [lo, hi, (p["bump_out"], k - p["bump_out"])]
    side = mirrored_y(half) + half
    pts, rad = [], []
    for j in range(4):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][j]
        pts += [(x * c - y * s, x * s + y * c) for x, y in side]
        rad += [r] * len(side)
    return pts, rad


def inner_ring(inset, r, p=P):
    """corner list and radii of an inner outline: square at ring_out - inset, corners cut corner_t from the rail"""
    a = p["ring_out"] - inset
    k = 2 * (HALF - R["w"]) + R["inner_cut"] - p["corner_t"] * SQ2
    side = [(a, -(k - a)), (a, k - a)]
    pts = []
    for j in range(4):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][j]
        pts += [(x * c - y * s, x * s + y * c) for x, y in side]
    return pts, [r] * len(pts)


def ear(p=P):
    """corner list and radii of the ear at +x, +y (overlaps the ring and the notch; both are dealt with later)"""
    infl, d = s_jog(p)
    x1 = p["ear_out"]
    c1 = (x1, infl[1] + d[1] / d[0] * (x1 - infl[0]))
    y2 = HALF - R["w"] - p["ear_gap"]
    rn = p["ear_notch_r"]
    # the round into the notch ends on the notch corner at the channel edge (x = ring_out, y = rail face)
    face = HALF - R["w"]
    x3 = p["ring_out"] + math.sqrt(rn * rn - (rn - (face - y2)) ** 2) - rn
    pts = [infl, c1, (x1, y2), (x3, y2), (x3, face + 3.5), (face, face + 3.5), (face, infl[1])]
    rad = [0, p["ear_r"], p["ear_corner_r"], rn, 0, 0, 0]
    return pts, rad


def lip(p=P):
    """corner list and radii of the groove lip under the ear at +x, +y"""
    infl, d = s_jog(p)
    x0, x1 = p["lip_in"], p["ear_out"]
    y2 = HALF - R["w"] - p["ear_gap"]

    def on_side(x):
        return (x, infl[1] + d[1] / d[0] * (x - infl[0]))

    pts = [on_side(x0), on_side(x1), (x1, y2), (x0, y2)]
    return pts, [p["lip_r"], p["ear_r"], p["ear_corner_r"], p["lip_r"]]


def prism(pts, rad, z0, z1):
    return geom.chain_prism(pts, rad, z0, z1)


def relief_patch(rr, rf):
    """canonical patch for a round of radius rf where a relief circle (radius rr, center at the origin) meets a
    face along y = 0 running towards -x, with material at y > 0: points t1, k, mid, t2, mid of a closed outline
    (line t1-k, arc k-t2 on the relief, arc t2-t1 on the round)"""
    xc = math.sqrt((rr + rf) ** 2 - rf**2)
    a = math.atan2(rf, xc)  # round center seen from the relief center, above -x
    t2 = (-rr * math.cos(a), rr * math.sin(a))
    m1 = (-rr * math.cos(a / 2), rr * math.sin(a / 2))
    am = -math.pi / 2 + (math.pi / 2 - a) / 2  # on the round, between t1 (straight down) and t2
    m2 = (-xc + rf * math.cos(am), rf + rf * math.sin(am))
    return [(-xc, 0.0), (-rr, 0.0), m1, t2, m2]


def patch_prism(pts, z0, z1):
    q = [V(x, y, z0) for x, y in pts]
    w = Part.Wire(
        [
            Part.LineSegment(q[0], q[1]).toShape(),
            Part.Arc(q[1], q[2], q[3]).toShape(),
            Part.Arc(q[3], q[4], q[0]).toShape(),
        ]
    )
    return Part.Face(w).extrude(V(0, 0, z1 - z0))


def rot(pts, ang, c=(0.0, 0.0)):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca) for x, y in pts]


def notch(z0, z1, p=P, g=0.0):
    """cut for the rail at the +x +y corner: rail section, reliefs and their rounds, lead-in chamfer at z0.
    g: anodise growth"""
    a = HALF - R["w"]
    k = 2 * a + R["inner_cut"]
    far = HALF + 1

    def section(d, z):
        return geom.poly(
            [(a - d, k - a - d * (SQ2 - 1)), (k - a - d * (SQ2 - 1), a - d), (far, a - d), (far, far), (a - d, far)], z
        )

    cut = Part.Face(section(0, z0 - 1)).extrude(V(0, 0, z1 - z0 + 2))
    # reliefs at the rail's inner corner edges, with a round where each meets the notch face: the relief at
    # (k - a, a) on the face y = a (material below, face towards +x), mirrored about x = y for the other
    rr = p["relief_r"]
    patch = rot(relief_patch(rr, p["relief_round"]), math.pi, (k - a, a))
    for flip in (False, True):
        pts = [(y, x) for x, y in patch] if flip else patch
        c = (a, k - a) if flip else (k - a, a)
        cut = cut.fuse([Part.makeCylinder(rr, z1 - z0 + 2, V(c[0], c[1], z0 - 1)), patch_prism(pts, z0 - 1, z1 + 1)])
    cut = offset(cut.removeSplitter(), g)
    return cut.fuse(lead_in(section, p["lead_in"], z0, g))


def lead_in(section, li, z0, g=0.0):
    """45 deg lead-in of leg li on the bottom edges of a cut; section(d, z): its section grown by d at z. Grown by
    g, the 45 deg faces move g * sqrt(2) across"""
    e = g * SQ2
    return geom.ruled(section(2 * li + e, z0 - li), section(0, z0 + li + e))


def socket(cx, cy, ang, z0, z1, p=P):
    """hex socket (flats across p['socket_af'], flats normal to ang + 90 deg) with relieved corners"""
    af, rr = p["socket_af"], p["socket_relief_r"]
    rc = af / math.sqrt(3)
    corners = [(rc * math.cos(i * math.pi / 3), rc * math.sin(i * math.pi / 3)) for i in range(6)]
    parts = [Part.Face(geom.poly(rot(corners, ang, (cx, cy)), z0)).extrude(V(0, 0, z1 - z0))]
    one = relief_patch(rr, p["socket_round"])  # for the corner at 60 deg on the flat y = af / 2
    a = [(x + rc / 2, y + af / 2) for x, y in one]
    b = rot([(x, -y) for x, y in rot(a, -math.pi / 3)], math.pi / 3)  # mirrored about the 60 deg radius
    for i in range(6):
        c = rot([corners[1]], i * math.pi / 3 + ang, (cx, cy))[0]
        parts.append(Part.makeCylinder(rr, z1 - z0, V(c[0], c[1], z0)))
        for pts in (a, b):
            parts.append(patch_prism(rot(pts, i * math.pi / 3 + ang, (cx, cy)), z0, z1))
    return parts[0].fuse(parts[1:]).removeSplitter()


def diag_place(shape, k):
    """local frame (x along the corner diagonal from the center, y across it) -> corner k (0 = +x +y)"""
    return turned(shape.copy().rotate(V(0, 0, 0), V(0, 0, 1), 45), k)


def stadium(x0, x1, half_y, r, z0, z1):
    """local stadium: circles at (x0..x1, +-half_y)"""
    out = []
    for x in (x0, x1) if x1 != x0 else (x0,):
        for y in (half_y, -half_y) if half_y else (0.0,):
            out.append(Part.makeCylinder(r, z1 - z0, V(x, y, z0)))
    if half_y:
        out.append(Part.makeBox(x1 - x0 + 2 * r, 2 * half_y, z1 - z0, V(x0 - r, -half_y, z0)))
    return out[0].fuse(out[1:]).removeSplitter()


def t_inner(p=P):
    """distance from the center to the frame's inner corner face, along the diagonal"""
    return HALF * SQ2 - (2 * R["w"] - R["inner_cut"]) / SQ2 - p["corner_t"]


def cap_cuts(z0, zf, z1, p=P, g=0.0):
    ti = t_inner(p)
    rs, li, r = p["screw_d"] / 2, p["lead_in"], p["cap_hole_r"]
    zs = Z_END - R["end_tap_z"]

    def rect(h, z):
        return geom.poly([(ti - 0.5, -h), (ti + 12, -h), (ti + 12, h), (ti - 0.5, h)], z)

    slot = offset(Part.makeBox(12.5, 2 * rs, zs - z0 + 1, V(ti - 0.5, -rs, z0 - 1)), g)
    slot = slot.fuse(lead_in(lambda d, z: rect(rs + d, z), li, z0, g))
    ta = p["cap_tri_at"] * SQ2
    # triangular hole: hull of three circles, i.e. the triangle of their centers grown by r
    ta, th, tp = p["cap_tri_at"] * SQ2, p["cap_tri_half"], p["cap_tri_at"] * SQ2 + p["cap_tri_apex"]
    centers = [(ta, th), (ta, -th), (tp, 0.0)]
    h = z1 - zf + 2
    tri = [Part.makeCylinder(r, h, V(x, y, zf - 1)) for x, y in centers]
    tri.append(Part.Face(geom.poly(centers, zf - 1)).extrude(V(0, 0, h)))
    for (x0, y0), (x1, y1) in zip(centers, centers[1:] + centers[:1], strict=True):
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y1 - y0) / L * r, -(x1 - x0) / L * r
        band = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
        tri.append(Part.Face(geom.poly(band, zf - 1)).extrude(V(0, 0, h)))
    tx = ti - r
    cross = stadium(tx, tx, p["cap_slot_half"], r, zf - 1, z1 + 1)
    groove = Part.makeBox(tx - tp, 2 * rs, p["cap_groove_d"] + 1, V(tp, -rs, zf - 1))
    tri = tri[0].fuse(tri[1:]).removeSplitter()
    one = slot.fuse([offset(c, g) for c in (tri, cross, groove)])
    return [diag_place(one, k) for k in range(4)]


def vents(z0, z1, p=P):
    tv = t_inner(p) - p["vent_r"]
    one = stadium(tv, tv, p["vent_half"], p["vent_r"], z0 - 1, z1 + 1)
    return [diag_place(one, k) for k in range(4)]


def plate_cuts(z0, z1, p=P):
    g, n = p["grid"], p["grid_n"]
    holes = [
        (i * g, j * g)
        for i in range(-n, n + 1)
        for j in range(-n, n + 1)
        if max(abs(i), abs(j)) < n or min(abs(i), abs(j)) < n
    ]
    cuts = [Part.makeCylinder(p["hole_d"] / 2, z1 - z0 + 2, V(x, y, z0 - 1)) for x, y in holes]
    x, (y0, y1), (ri, ro) = p["slot_x"], p["slot_y"], p["slot_r"]
    for sy in (1, -1):
        pts = [(-x, y0), (x, y0), (x, y1), (-x, y1)]
        rad = [ri, ri, ro, ro]
        if sy < 0:
            pts, rad = [(a, -b) for a, b in reversed(pts)], list(reversed(rad))
        cuts.append(geom.chain_prism(pts, rad, z0 - 1, z1 + 1))
    return cuts + vents(z0, z1, p)


def antenna_opening(z0, z1, p=P, g=0.0, notches=(-1,)):
    """opening of the antenna frame's bottom flange, with the bosses and the cable notch, z0..z1, its outline
    moved g inwards (g < 0 grows it, for the anodise compensation); a bacBus cable notch on each side in notches
    (-1: -y, 1: +y) -> (prism, boss centers)"""
    a = p["ring_out"] - p["ring_t"] - p["flange_w"] - g
    k = (t_inner(p) - p["flange_w"]) * SQ2 - g * SQ2
    side = [(a, -(k - a)), (a, k - a)]
    pts = [q for j in range(4) for q in rot(side, j * math.pi / 2)]
    hole = geom.chain_prism(pts, [p["flange_r"] - g] * 8, z0, z1)
    centers = [rot([p["boss_at"]], j * math.pi / 2)[0] for j in range(4)]
    bosses = [Part.makeCylinder(p["boss_r"] + g, z1 - z0 + 2, V(cx, cy, z0 - 1)) for cx, cy in centers]
    (xa, xb), yb, (rb, rm) = p["cable_x"], p["cable_y"], p["cable_r"]
    xa, xb, yb, rb, rm = xa + g, xb - g, yb - g, rb - g, rm + g
    hole = hole.cut(bosses)
    for sy in notches:
        y0 = -yb if sy < 0 else a - 1
        hole = hole.fuse(Part.makeBox(xb - xa, yb - a + 1, z1 - z0, V(xa, y0, z0)))
    hole = hole.removeSplitter()

    def vertical_at(test):
        """vertical line edges of the opening whose (x, y) passes test"""
        out = []
        for e in hole.Edges:
            v0, v1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
            if len(e.Vertexes) == 2 and abs(v0.x - v1.x) < 1e-7 and abs(v0.y - v1.y) < 1e-7 and test(v0.x, v0.y):
                out.append(e)
        return out

    def near(pts):
        return lambda x, y: any(abs(x - px) < 1e-6 and abs(y - py) < 1e-6 for px, py in pts)

    rc = p["boss_r"] + g
    on_boss = vertical_at(lambda x, y: any(abs(math.hypot(x - cx, y - cy) - rc) < 1e-6 for cx, cy in centers))
    hole = geom.fillet(hole, p["flange_r"] - g, on_boss, "antenna flange bosses")
    if notches:
        bottoms = [(x, sy * yb) for sy in notches for x in (xa, xb)]
        mouths = [(x, sy * a) for sy in notches for x in (xa, xb)]
        hole = geom.fillet(hole, rb, vertical_at(near(bottoms)), "antenna cable notch")
        hole = geom.fillet(hole, rm, vertical_at(near(mouths)), "antenna cable notch mouth")
    return hole, centers


def antenna_flange(z0, z1, p=P, g=0.0, notches=(-1,)):
    """bottom flange of the antenna frame: the ring's outline (the ring's inner one is the I1 outline), minus the
    opening. g: anodise growth"""
    # the opening grown by g from its own outline: compensation.offset() turns its fillets into extrusions of
    # offset curves, whose C0 faces the STEP writer drops (open shell, 2026-12-09); the result is the same solid
    hole, centers = antenna_opening(z0 - 1, z1 + 1, p, -g, notches)
    o_pts, o_rad = outer_ring(p)
    flange = offset(prism(o_pts, o_rad, z0, z1), -g).cut(hole)
    cuts = vents(z0, z1, p)
    for j, (cx, cy) in enumerate(centers):
        cuts.append(Part.makeCylinder(p["boss_hole_d"] / 2, z1 - z0 + 2, V(cx, cy, z0 - 1)))
        cuts.append(socket(cx, cy, j * math.pi / 2 + math.pi / 2, z0 - 1, z0 + p["socket_d"], p))
    return flange.cut([offset(c, g) for c in cuts])


def slab(shape, z0, z1):
    return shape.common(Part.makeBox(2 * HALF, 2 * HALF, z1 - z0, V(-HALF, -HALF, z0)))


def antenna_volume(p=P):
    """space for the antenna module: a body on the flange inside the ring, and one through the flange opening that
    reaches below the frame. The upper body leaves out the rail screw heads at the corners and the M3 screws at
    the bosses; the lower one has a short slit at the bottom on each side (as in the original)"""
    v = p["av"]
    z0, _zg, _zf, z1 = levels(p)
    zt = z0 + p["base_t"]  # flange top
    top, bot = z1 - v["top_gap"], zt - v["depth"]
    i_pts, i_rad = inner_ring(p["ring_t"], p["ring_r"], p)
    upper = slab(offset(prism(i_pts, i_rad, zt - 1, top + 1), -v["gap"]), zt, top)
    lower, centers = antenna_opening(bot, zt + 0.5, p, v["opening_gap"])  # overlaps the upper body
    # rail screw head at each corner (screws at z = Z_END - end_tap_z), out to the frame's inner corner face
    w, f, rf, rm = v["head_half"], t_inner(p) - v["head_depth"], v["head_r"], v["head_mouth_r"]
    tf = t_inner(p) - v["gap"]
    ext = rm + 0.5
    head = [(f, -w), (tf, -w), (tf, -w - ext), (tf + 5, -w - ext), (tf + 5, w + ext), (tf, w + ext), (tf, w), (f, w)]
    # through both bodies: seen from above, the lower body stays inside the upper one (v1r2, Manuel 2026-12-10)
    one = geom.chain_prism(head, [rf, rm, 0, 0, 0, 0, rm, rf], bot - 1, top + 1)
    cuts = [diag_place(one, k) for k in range(4)]
    dh, (dc, hc) = p["boss_hole_d"], v["head_recess"]
    for cx, cy in centers:
        cuts.append(Part.makeCylinder(dh / 2, top - zt + 2, V(cx, cy, zt - 1)))
        cuts.append(Part.makeCylinder(dc / 2, hc + 1, V(cx, cy, top - hc)))
    # slit: along the corner diagonal, from the side at x = slit_at (+y side) inwards, round end
    sw, sl, sh = v["slit_w"], v["slit_len"], v["slit_h"]
    a = p["ring_out"] - p["ring_t"] - p["flange_w"] - v["opening_gap"]
    sx = v["slit_at"]
    d = V(-1, -1, 0) / SQ2
    n = V(1, -1, 0) / SQ2
    q0, q1 = V(sx, a, 0) - d * 2, V(sx, a, 0) + d * sl
    slit = Part.Face(
        geom.poly([(q.x, q.y) for q in (q0 + n * sw / 2, q1 + n * sw / 2, q1 - n * sw / 2, q0 - n * sw / 2)], bot - 1)
    ).extrude(V(0, 0, sh + 1))
    slit = slit.fuse(Part.makeCylinder(sw / 2, sh + 1, V(q1.x, q1.y, bot - 1)))
    cuts += [turned(slit, k) for k in range(4)]
    return upper.fuse(lower).cut(cuts).removeSplitter()


def frame(top_inset, p=P, g=0.0):
    """the shared frame; top_inset: inner outline of the top flange as an inset from ring_out (None = closed).
    g: anodise growth: material prisms shrink by it, cuts grow. Fused prisms overlap, so no seam opens"""
    z0, zg, zf, z1 = levels(p)
    o_pts, o_rad = outer_ring(p)
    i_pts, i_rad = inner_ring(p["ring_t"], p["ring_r"], p)
    body = offset(prism(o_pts, o_rad, z0, z1), -g).cut(offset(prism(i_pts, i_rad, z0 - 1, zf), g))
    e_pts, e_rad = ear(p)
    l_pts, l_rad = lip(p)
    ears, lips = [], []
    for k in range(4):
        # the lips reach 1 mm up into the ears
        for pts, rad, out, za, zb in ((e_pts, e_rad, ears, zf, z1), (l_pts, l_rad, lips, zg, zf + 1)):
            out.append(turned(offset(prism(pts, rad, za, zb), -g), k))
            out.append(turned(offset(prism(mirrored_y(pts), list(reversed(rad)), za, zb), -g), k))
    body = body.fuse(ears)
    if top_inset is not None:  # inside the ring's inner outline
        t_pts, t_rad = inner_ring(top_inset, p["rim_r"] if top_inset > p["ring_t"] else p["ring_r"], p)
        body = body.cut(offset(prism(t_pts, t_rad, zf - 1, z1 + 1), g))
    # lead-in chamfer on the inner bottom edge of each lip
    c = p["lip_chamfer"]
    x0 = p["lip_in"]
    tri = Part.Face(geom.poly([(x0 - 0.1, zg + c + 0.1), (x0 - 0.1, zg - 0.1), (x0 + c + 0.1, zg - 0.1)], 0, "XZ"))
    tri = offset(tri.extrude(V(0, 2 * HALF, 0)).translate(V(0, -HALF, 0)), g, V(0, 1, 0))
    chamfers = [turned(tri, k) for k in range(4)]
    return body.fuse([lp.cut(chamfers) for lp in lips])


def frame_cuts(p=P, g=0.0):
    """rail notches and the M3 screw holes"""
    z0, _zg, _zf, z1 = levels(p)
    one = notch(z0, z1, p, g)
    cuts = [turned(one, k) for k in range(4)]
    zs = Z_END - R["end_tap_z"]
    s_in = HALF * SQ2 - t_inner(p)
    for k in range(4):
        cuts.append(turned(geom.bore(V(HALF, HALF, zs), V(-1, -1, 0), p["screw_d"] / 2 + g, 0.0, s_in + 0.5), k))
    return cuts


def build(variant, finish: Finish = Finish.NONE, p=P):
    parse(variant)
    g = finish.g
    z0, _zg, zf, z1 = levels(p)
    cuts = frame_cuts(p, g)
    if variant == "frame":
        shape = frame(p["ring_t"] + p["rim_w"], p, g)
    elif variant == "cap":
        shape = frame(None, p, g)
        cuts += cap_cuts(z0, zf, z1, p, g)
    elif variant == "plate":
        # the plate spans the ring's outline, so no seam opens at the ring when it shrinks
        o_pts, o_rad = outer_ring(p)
        base = offset(prism(o_pts, o_rad, z0, z0 + p["base_t"]), -g)
        base = base.cut([offset(c, g) for c in plate_cuts(z0, z0 + p["base_t"], p)])
        shape = frame(p["ring_t"], p, g).fuse(base)
    elif variant == VOLUME:
        return geom.solid(antenna_volume(p), f"{NAME}-{variant}")
    else:  # the antenna frames
        flange = antenna_flange(z0, z0 + p["base_t"], p, g, ANTENNA[variant])
        shape = frame(p["ring_t"], p, g).fuse(flange)
    return geom.solid(shape.cut(cuts).removeSplitter(), f"{NAME}-{variant}")


def check(shape, variant, p=P):
    """sanity checks -> list of failures"""
    z0, _zg, _zf, z1 = levels(p)
    bb = shape.optimalBoundingBox(False, False)
    out = []
    if variant == VOLUME:
        if shape.common(build("frame-antenna", p=p)).Volume > 1e-6:
            out.append("antenna volume overlaps the antenna frame")
        z0, z1 = z0 + p["base_t"] - p["av"]["depth"], z1 - p["av"]["top_gap"]
    if abs(bb.ZMin - z0) > 1e-6 or abs(bb.ZMax - z1) > 1e-6:
        out.append(f"z {bb.ZMin:.4f}..{bb.ZMax:.4f}, expected {z0:g}..{z1:g}")
    if bb.XMax > HALF or bb.YMax > HALF:
        out.append(f"outside the {std.ENVELOPE_XY:g} mm envelope")
    return out


def extra_notes(variant):
    if variant not in ANTENNA:
        return []
    return ["Hex sockets for M3 standoffs from the bottom face, corners relieved."]


def docs_url(variant):
    tag = "frame-antenna" if parse(variant) in ANTENNA else variant  # one tag for the three bacBus variants
    return f"https://bac.page/{NAME}-{tag}-{VERSIONS[variant]}"
