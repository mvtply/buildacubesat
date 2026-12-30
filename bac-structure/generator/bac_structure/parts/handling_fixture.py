# SPDX-License-Identifier: CERN-OHL-S-2.0
"""bac Handling Fixture FDM: holds a structure centred in the dev kit storage box and is what you hold it by.

One fixture per z end, the same part at both ends. An 8 mm plate at the outer face carries the plan contour:
a ring round an opening a Module Volume passes through, arms to the long box walls, ears to the panel and back
walls. Below the plate only a wall along the opening and a block on each rail end. Each block bolts to its rail
(M3 x 30 through the plunger bore into a Deployment Switch Pocket Nut Insert, counterbored from the outer face)
and carries a lip round the outside of the rail corner: the structure drops 1.5 mm into the pocket the lips form.

One base for every structure size (Manuel 2026-12-29). On its own it holds a 2U in the 6F box. A 1.5U in the 5F and
a 1U in the 4F need a spacer between the rails and the base at each end: a ring with the section of the base's walls
and blocks, lips for the rails on one side, and on the other a step that drops into the base's pocket like the rails
do. The step widens to the blocks at 45 deg, so it prints without supports. Spacers go in any way round.

    2U-6F     base                    M3 x 30
    1.5U-5F   base + spacer 4.4 mm    M3 x 35
    1U-4F     base + spacer 8.8 mm    M3 x 40

Labels: the outer face reads right at the +Z end. Turned over about Y for the -Z end, the structure side faces +Z
and its labels read right (Xm and Xp swap). The structure-side labels sit outside the structure.

Box: bac-kit-case v1.0.1 (S3 sustainer module + S3_Roof), interior 154.8 x 141.1 (back wall to panel), floor
5.0, roof plate 7.0 above the wall top (48n - 16): 178.0 inside in the 4F, 226.0 in the 5F, 274.0 in the 6F.
Keep-outs were measured on the 6F parts built from bac-kit-case v1.0.1 (the roof is the same for every height);
mirrored in x and y and taken for both ends. The case needs the short top hinge: S_Hinge_Top_2U with S3_Roof_2U
(Manuel 2026-12-28). The leaf of the standard S_Hinge_Top reaches 42.5 into the box and hits the ring.

Frame: CubeSat frame, at the +z end of the structure (the base: of the 2U), rail end faces at z = z_end(), the part
from there outward (local height h = z - z_end()). Printed on the outward side, lips up, no supports.
"""

from __future__ import annotations

import math
import os

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Matrix
from FreeCAD import Vector as V

from .. import std
from . import deployment_switch_pocket_nut_insert as nut_insert
from . import module_volume, rail

NAME = "handling-fixture"
TITLE = "Handling Fixture"
VERSION = "v2r2"  # v1r1: solid draft, not released; v2r1: 2U-6F only; v2r2: base and spacers
# structure, box height units, spacer, M3 bolt length
SIZES = {"2U-6F": ("2U", 6, 0.0, 30), "1.5U-5F": ("1.5U", 5, 4.4, 35), "1U-4F": ("1U", 4, 8.8, 40)}
SPACERS = {f"spacer-{size}": size for size, v in SIZES.items() if v[2]}  # variant -> size
VARIANTS = ["base", *SPACERS]
RENDER_VARIANT = "base"
MATERIAL = std.PLA

SQ2 = math.sqrt(2)
R = rail.P
FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts", "IBMPlexMono-SemiBold.ttf")

P = {
    # box (bac-kit-case v1.0.1)
    "box_x": 154.8,  # side walls 5.0 at W 164.8
    "box_y": 141.1,  # back wall 5.0 to the panel at D 146.1
    "box_play_z": 0.25,  # per fixture with a 2U: 0.5 total along z (1U 0.2, 1.5U 0.25)
    "box_clearance": 0.5,  # per side to every wall and keep-out (FDM part in an FDM box)
    # plan (first quadrant; mirrored in x and y)
    "ring_x": 56.0,  # ring outside, x sides
    "ring_y": 51.0,  # ring outside, y sides: leaves a 2 mm edge under the roof hook slope (53 ran out sharp)
    "arm": 20.0,  # half width of the arms to the x walls
    "ear": (38.0, 56.0),  # ears to the y walls: x from, to (outboard of the roof lock hook)
    "window": (66.0, 5.0, 4.0),  # arm window: centre x, end radius, half straight length
    "opening_clearance": 0.5,  # module volume to the opening
    # below the plate
    "plate": 8.0,
    "wall": 3.0,  # along the opening
    "block": 53.0,  # corner blocks and lips reach out to here
    "block_ch": 2.5,  # outer corner of blocks and lips: chamfer, then R2
    "join_ch": 2.0,  # chamfer where the walls and blocks meet the plate
    "pocket": 50.15,  # half width: 100.0 rails + 0.15 per side (FDM)
    "pocket_d": 1.5,
    "lead": 0.6,  # lead-in chamfer on the pocket side of the lips
    # bolts through the end block into the nut insert, lengths in SIZES. The floor under the head sets how deep the
    # tips go: M3 x 30 ends 0.2 before the nut's far side, M3 x 40 (1U) 0.5 before the pocket end, see check_bolts()
    "bolt_d": 3.4,
    "cbore_d": 6.5,
    "clamp": 11.9,  # under the bolt head (v2r1: 11.5)
    # spacers
    "step_gap": 0.2,  # step to the pocket, per side (printed in printed)
    "step_ch": 0.4,  # edge of the step on the print bed
    # outer face edges along the walls: chamfer, then R3
    "wall_ch_y": 7.0,  # 45 deg roof slope at the panel (a round would bulge into it)
    "wall_ch_x": 5.0,  # box floor rounds R6.5
    # keep-outs (roof side, local h)
    "hook": (14.56, 45.5, 34.6),  # roof lock hook: depth below the roof, |y| and |x| where its 45 deg flanks start
    "roof_pad": (1.9, 28.55, 35.95, 65.45),  # roof hinge pad: depth, |x| <=, |y| from..to (45 deg ends here)
    # labels (IBM Plex Mono SemiBold, BAC Identity Guide: labels in mono)
    "text": (4.0, 0.6),  # cap height, depth
    "label_x": (65.0, 15.0),  # on the arms beside the windows (both faces)
    "label_y": (47.0, 56.5, 62.0),  # on the ears: x, y outer face, y structure side
    "label_margin": 1.0,  # checked: clear of every edge, chamfer, window and bore by this much
}


def z_end(size="2U-6F"):
    return std.RAIL_LENGTH[SIZES[size][0]] / 2


def room(size):
    """rail end face to the box floor or roof: half the inside height left by the structure"""
    return (48.0 * SIZES[size][1] - 16.0 + 7.0 - 5.0 - std.RAIL_LENGTH[SIZES[size][0]]) / 2


def height(p=P):
    """base, rail seat to outer face: what a 2U leaves in the 6F, less the play"""
    return room("2U-6F") - p["box_play_z"]


def walls(p=P):
    return p["box_x"] / 2 - p["box_clearance"], p["box_y"] / 2 - p["box_clearance"]


def expand(q):
    """[(point, spec)]: spec 0 sharp, r fillet, (c, r) chamfer c then fillet r -> corners, radii for chain_wire"""
    n = len(q)
    corners, radii = [], []
    for i, (pt, s) in enumerate(q):
        if isinstance(s, tuple):
            c, r = s
            for nb in (q[i - 1][0], q[(i + 1) % n][0]):
                d = math.dist(pt, nb)
                corners.append((pt[0] + (nb[0] - pt[0]) * c / d, pt[1] + (nb[1] - pt[1]) * c / d))
                radii.append(r)
        else:
            corners.append(pt)
            radii.append(s)
    return corners, radii


def full(q):
    """first-quadrant outline (CCW from the +x axis to the +y axis) -> closed outline mirrored in x and y"""
    out = list(q)
    out += [((-x, y), s) for (x, y), s in reversed(q)]
    out += [((-x, -y), s) for (x, y), s in q]
    out += [((x, -y), s) for (x, y), s in reversed(q)]
    clean = []
    for pt, s in out:
        if clean and math.dist(clean[-1][0], pt) < 1e-9:
            continue
        clean.append((pt, s))
    if math.dist(clean[0][0], clean[-1][0]) < 1e-9:
        clean.pop()
    return clean


def face(q, holes=()):
    f = Part.Face(geom.chain_wire(*expand(q)))
    for h in holes:
        f = f.cut(Part.Face(geom.chain_wire(*expand(h))))
    return f


def mirrored4(s):
    out = [s]
    for n in (V(1, 0, 0), V(0, 1, 0)):
        out += [x.mirror(V(0, 0, 0), n) for x in out]
    return out


def outline(p=P):
    wx, wy = walls(p)
    e0, e1 = p["ear"]
    return full(
        [
            ((wx, 0), 0),
            ((wx, p["arm"]), (3.0, 3.0)),
            ((p["ring_x"], p["arm"]), 12.0),
            ((e1, wy), (5.0, 3.0)),
            ((e0, wy), 3.0),
            ((e0, p["ring_y"]), 8.0),
            ((0, p["ring_y"]), 0),
        ]
    )


def opening(p=P):
    """module volume section (85 square less the rail corners) grown by the clearance; R3 on the fixture corners"""
    face_ = std.ENVELOPE_XY / 2 - R["w"]  # rail inner faces
    c = p["opening_clearance"]
    e = module_volume.P["side"] / 2 + c
    k = 2 * face_ + R["inner_cut"] + c * SQ2  # x + y of the rail inner corner face, grown
    a = face_ + c
    return full([((e, 0), 0), ((e, a), c), ((k - a, a), 3.0), ((a, k - a), 3.0), ((a, e), c), ((0, e), 0)])


def window(sx, p=P):
    x, r, half = p["window"]
    x *= sx
    pts = [(x - r, -half - r), (x + r, -half - r), (x + r, half + r), (x - r, half + r)]
    return [(q, r) for q in pts]  # stadium: the end arcs meet


def down(p=P):
    """wall along the opening and the corner blocks, below the plate"""
    face_ = std.ENVELOPE_XY / 2 - R["w"]
    e = module_volume.P["side"] / 2 + p["opening_clearance"] + p["wall"]
    b = p["block"]
    return full(
        [
            ((e, 0), 0),
            ((e, face_), 5.0),
            ((b, face_), 2.0),
            ((b, b), (p["block_ch"], 2.0)),
            ((face_, b), 2.0),
            ((face_, e), 5.0),
            ((0, e), 0),
        ]
    )


def pocket_corner(p=P):
    """chamfer of the pocket corner that keeps the lip width round the block's corner"""
    b, pk = p["block"], p["pocket"]
    return 2 * pk - (2 * b - p["block_ch"] - (b - pk) * SQ2)


def lip(p=P):
    """the +x +y corner block outline less the pocket; the pocket corner keeps the lip width round the corner"""
    face_ = std.ENVELOPE_XY / 2 - R["w"]
    b, pk = p["block"], p["pocket"]
    corner = pocket_corner(p)
    block = [((face_, face_), 0), ((b, face_), 2.0), ((b, b), (p["block_ch"], 2.0)), ((face_, b), 2.0)]
    pocket = [((face_ - 1, face_ - 1), 0), ((pk, face_ - 1), 0), ((pk, pk), (corner, 0)), ((face_ - 1, pk), 0)]
    d = p["pocket_d"]
    s = face(block, [pocket]).extrude(V(0, 0, d)).translated(V(0, 0, -d))
    lead = []
    for ed in s.Edges:
        m = ed.CenterOfMass
        if abs(m.z + d) > 1e-6:
            continue
        if (abs(max(m.x, m.y) - pk) < 1e-6 and min(m.x, m.y) < pk - 1e-6) or abs(m.x + m.y - (2 * pk - corner)) < 1e-6:
            lead.append(ed)
    return geom.chamfer(s, p["lead"], lead, f"{NAME} lip lead-in")


def profile_prism(pts, plane, a0, a1):
    """polygon in (u, h) on plane XZ (extruded along y) or YZ (along x), from a0 to a1; local heights"""
    if plane == "XZ":
        w = Part.makePolygon([V(u, a0, h) for u, h in pts] + [V(pts[0][0], a0, pts[0][1])])
        return Part.Face(w).extrude(V(0, a1 - a0, 0))
    w = Part.makePolygon([V(a0, u, h) for u, h in pts] + [V(a0, pts[0][0], pts[0][1])])
    return Part.Face(w).extrude(V(a1 - a0, 0, 0))


def edge_cuts(p=P):
    """outer face edges along the walls: chamfer, then R3 (local heights)"""
    H = height(p)
    out = []
    for w, ch, axis in ((walls(p)[0], p["wall_ch_x"], "x"), (walls(p)[1], p["wall_ch_y"], "y")):
        kept = Part.Face(
            geom.chain_wire(*expand([((w - 20, H - 20), 0), ((w, H - 20), 0), ((w, H), (ch, 3.0)), ((w - 20, H), 0)]))
        )
        f = Part.Face(geom.poly([(w - 15, H - 15), (w + 5, H - 15), (w + 5, H + 5), (w - 15, H + 5)])).cut(kept)
        f.rotate(V(0, 0, 0), V(1, 0, 0), 90)  # (u, h, 0) -> (u, 0, h)
        c = f.extrude(V(0, 200, 0)).translated(V(0, -100, 0))
        if axis == "y":
            c.rotate(V(0, 0, 0), V(0, 0, 1), 90)
        out += [c, c.mirror(V(0, 0, 0), V(1, 0, 0) if axis == "x" else V(0, 1, 0))]
    return out


def keepouts(p=P):
    """roof features over the top fixture, local heights, mirrored in x and y, grown by the clearance"""
    c = p["box_clearance"]
    roof = height(p) + p["box_play_z"]
    depth, y0, x0 = p["hook"]
    depth, y0, x0 = depth + c, y0 - c * SQ2, x0 + c * SQ2
    hy = profile_prism(
        [(y0, roof + 1), (y0, roof), (y0 + depth, roof - depth), (100, roof - depth), (100, roof + 1)], "YZ", -100, 100
    )
    hx = profile_prism(
        [
            (-x0, roof),
            (-x0 + depth, roof - depth),
            (x0 - depth, roof - depth),
            (x0, roof),
            (x0, roof + 1),
            (-x0, roof + 1),
        ],
        "XZ",
        0,
        100,
    )
    hook = hy.common(hx)
    d, px, py0, py1 = p["roof_pad"]
    a, dd = px + c, d + c
    pad = profile_prism(
        [(-a, roof - dd), (a, roof - dd), (a + dd + 1, roof + 1), (-a - dd - 1, roof + 1)], "XZ", py0 - c, py1 + c
    )
    return [hook, hook.mirror(V(0, 0, 0), V(0, 1, 0)), pad, pad.mirror(V(0, 0, 0), V(0, 1, 0))]


def _cap_per_size():
    return Part.makeCompound([e for ch in Part.makeWireString("X", FONT, 10.0) for e in ch]).BoundBox.YLength / 10.0


def text(s, cx, cy, h0, mirror=False, p=P):
    """label cut, upright (tops toward +y) seen from the face it is on, centred at (cx, cy); h0 = cut bottom"""
    cap, depth = p["text"]
    chars = Part.makeWireString(s, FONT, cap / _cap_per_size())
    comp = Part.makeCompound([Part.makeFace(ch, "Part::FaceMakerBullseye") for ch in chars])
    bb = comp.BoundBox
    comp.translate(V(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, 0))
    if mirror:  # read from below
        comp = comp.mirror(V(0, 0, 0), V(1, 0, 0))
    comp.translate(V(cx, cy, h0))
    return Part.makeCompound([f.extrude(V(0, 0, depth + 0.4)) for f in comp.Faces])


def labels(p=P):
    """[(text, top, cut solid)] in local heights"""
    H, depth = height(p), p["text"][1]
    zp = H - p["plate"]
    lx, ly = p["label_x"]
    ex, ey_top, ey_bot = p["label_y"]
    out = []
    for s, top, bot in ((1, "Xp", "Xm"), (-1, "Xm", "Xp")):
        out.append((top, True, text(top, s * lx, ly, H - depth, p=p)))
        out.append((bot, False, text(bot, s * lx, ly, zp - 0.4, True, p)))
    for s, lab in ((1, "Yp"), (-1, "Ym")):
        for sx in (1, -1):
            out.append((lab, True, text(lab, sx * ex, s * ey_top, H - depth, p=p)))
            out.append((lab, False, text(lab, sx * ex, s * ey_bot, zp - 0.4, True, p)))
    return out


def bolt_xy():
    """bolt axis on the rail plunger bore, +x +y corner"""
    return std.ENVELOPE_XY / 2 - R["plunger_at"]


def build_local(p=P, with_labels=True):
    H, T = height(p), p["plate"]
    zp = H - T
    holes = [opening(p), window(1, p), window(-1, p)]
    body = face(outline(p), holes).extrude(V(0, 0, T)).translated(V(0, 0, zp))
    below = face(down(p), [opening(p)]).extrude(V(0, 0, zp))
    body = body.fuse([below] + mirrored4(lip(p))).removeSplitter()
    join = []
    for ed in body.Edges:
        bb = ed.BoundBox
        if abs(bb.ZMin - zp) < 1e-6 and abs(bb.ZMax - zp) < 1e-6:
            if any(f.BoundBox.ZMin < zp - 0.5 for f in body.ancestorsOfType(ed, Part.Face)):
                join.append(ed)
    body = geom.chamfer(body, p["join_ch"], join, f"{NAME} plate joint")
    cuts = edge_cuts(p) + keepouts(p)
    b = bolt_xy()
    for sx in (1, -1):
        for sy in (1, -1):
            cuts.append(Part.makeCylinder(p["bolt_d"] / 2, H + 10, V(sx * b, sy * b, -5)))
            cuts.append(Part.makeCylinder(p["cbore_d"] / 2, H, V(sx * b, sy * b, p["clamp"])))
    if with_labels:
        cuts += [c for _, _, c in labels(p)]
    return body.cut(cuts).removeSplitter()


def spacer_local(length, p=P):
    """ring between the rail ends (h = 0) and the base's rail seat (h = length)"""
    g, c, b = p["step_gap"], p["step_ch"], p["block"]

    def square(d, h):
        """pocket outline moved outward by d"""
        a = p["pocket"] + d
        ch = pocket_corner(p) + d * (2 - SQ2)  # the corner face moves out by d too
        return geom.poly([(q[0], q[1]) for q in expand(full([((a, a), (ch, 0))]))[0]], h)

    top = length - p["pocket_d"]  # tips of the base's lips
    slope = b + 0.1 - (p["pocket"] - g)  # past the blocks
    if top - slope < -p["pocket_d"]:
        raise geom.BuildError(f"{NAME}: a {length:g} mm spacer is too short for the 45 deg step")
    # from the print bed (h = length) to the lip tips
    lims = [square(-g - c, length), square(-g, length - c), square(-g, top), square(-g + slope, top - slope)]
    lims.append(square(-g + slope, -p["pocket_d"] - 1))
    envelope = geom.ruled_stack(lims)
    body = face(down(p), [opening(p)]).extrude(V(0, 0, length))
    body = body.fuse(mirrored4(lip(p))).removeSplitter()
    keep = body.common(envelope)
    k = bolt_xy()
    holes = [Part.makeCylinder(p["bolt_d"] / 2, length + 10, V(x * k, y * k, -5)) for x in (1, -1) for y in (1, -1)]
    return keep.cut(holes).removeSplitter()


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: a printed part has no finish")
    size = SPACERS.get(variant, "2U-6F")
    shape = spacer_local(SIZES[size][2], p) if variant in SPACERS else build_local(p)
    m = Matrix()
    m.move(V(0, 0, z_end(size)))
    shape.transformShape(m, True)  # baked in: a bare placement is lost on STEP export
    return geom.solid(shape, f"{NAME}-{variant}")


def rails(size, edge="chamfer"):
    one = rail.build(f"{size}-{edge}")
    return [one.copy().rotate(V(0, 0, 0), V(0, 0, 1), 90 * k) for k in range(4)]


def seated(a, b, what):
    """a sits on b: touching, not overlapping -> list of failures"""
    v, d = a.common(b).Volume, a.distToShape(b)[0]
    return ([f"{what}: overlap {v:.3f} mm3"] if v > 1e-3 else []) + ([f"{what}: {d:.3f} gap"] if d > 1e-6 else [])


def check_bolts(size, p=P):
    """the bolt fills the nut (to half a pitch) and stops TIP_CLEAR before the pocket end -> list of failures"""
    _s, _u, spacer, length = SIZES[size]
    tip = length - p["clamp"] - spacer  # below the rail end face
    n = nut_insert.P
    pocket_end = R["end_block"] + R["pocket_len"]
    nut_end = pocket_end - 2 * n["clearance"] - n["slot_d"] + n["nut_m"]  # insert pulled against the end block
    out = []
    if tip < nut_end - std.M3_PITCH / 2:
        out.append(f"{size}: M3 x {length} ends {nut_end - tip:.2f} before the nut's far side")
    if tip > pocket_end - std.TIP_CLEAR:
        out.append(f"{size}: M3 x {length} ends {pocket_end - tip:.2f} before the pocket end")
    return out


def check(shape, variant):
    """each size the part is for: on the rails, in the box, module volume passes, bolt length; the base's labels"""
    out = [] if variant in SPACERS else check_labels(shape)
    for size in [SPACERS[variant]] if variant in SPACERS else SIZES:
        spacer = shape if variant in SPACERS else (build(f"spacer-{size}") if SIZES[size][2] else None)
        base = build("base") if variant in SPACERS else shape
        out += [f"{size}: {m}" for m in check_size(size, base, spacer)] + check_bolts(size)
    return out


def check_size(size, base, spacer, p=P):
    """base and spacer on the structure and in the box -> list of failures"""
    ze, add = z_end(size), SIZES[size][2]
    base = base.translated(V(0, 0, ze + add - z_end()))
    out = seated(base, spacer, "spacer on the base") if spacer else []
    first = spacer or base
    for edge in rail.EDGES:
        for i, r in enumerate(rails(SIZES[size][0], edge)):
            # the rail end faces carry the fixture, the lips stand clear
            out += seated(first, r, f"{edge} rail {i}")
            if spacer and base.common(r).Volume > 1e-3:
                out.append(f"{edge} rail {i} overlaps the base")
    # a module volume passes the opening: its section between a bolt station and a joint, run through the fixture
    wires = module_volume.build("10mm").slice(V(0, 0, 1), 2.5)
    outer = max(wires, key=lambda w: w.BoundBox.DiagonalLength)
    z0 = ze - p["pocket_d"] - 1
    column = Part.Face(outer).translated(V(0, 0, z0 - 2.5)).extrude(V(0, 0, add + height(p) + p["pocket_d"] + 2))
    wx, wy = walls(p)
    play = room(size) - add - height(p)
    if play < 0.2 - 1e-6:
        out.append(f"only {play:.3f} to the box floor and roof")
    for part in [q for q in (spacer, base) if q]:
        v = part.common(column).Volume
        if v > 1e-3:
            out.append(f"module volume does not pass the opening: {v:.3f} mm3 in the way")
        bb = part.BoundBox
        if max(bb.XMax, -bb.XMin) > wx + 1e-6 or max(bb.YMax, -bb.YMin) > wy + 1e-6:
            out.append(f"footprint {bb.XLength:.2f} x {bb.YLength:.2f} exceeds the box less clearance")
        # the roof features sit relative to the roof, so as far above the base as the play says
        for k in keepouts(dict(p, box_clearance=p["box_clearance"] - 0.05)):
            v = part.common(k.translated(V(0, 0, ze + add + play - p["box_play_z"]))).Volume
            if v > 1e-3:
                out.append(f"in a roof keep-out by {v:.2f} mm3")
    if abs(base.BoundBox.ZMax - ze - add - height(p)) > 1e-6:
        out.append(f"height {base.BoundBox.ZMax - ze - add:.3f}, expected {height(p):.3f}")
    return out


def check_labels(shape, p=P):
    """solid plate under each label, nothing below the structure-side ones, those outside the structure"""
    out = []
    ze = z_end()
    H, zp, m = height(p), height(p) - p["plate"], p["label_margin"]
    for lab, top, cut in labels(p):
        lb = cut.BoundBox
        x0, y0, x1, y1 = lb.XMin - m, lb.YMin - m, lb.XMax + m, lb.YMax + m

        def slab_at(h0, h1, x0=x0, y0=y0, x1=x1, y1=y1):
            return Part.makeBox(x1 - x0, y1 - y0, h1 - h0, V(x0, y0, ze + h0))

        d = p["text"][1]
        if top:
            s = slab_at(H - d - 0.2, H - d - 0.1)
            ok = abs(shape.common(s).Volume - s.Volume) < 1e-6
        else:
            s, under = slab_at(zp + d + 0.1, zp + d + 0.2), slab_at(zp - 0.3, zp - 0.2)
            ok = abs(shape.common(s).Volume - s.Volume) < 1e-6 and shape.common(under).Volume < 1e-9
            ok = ok and (min(abs(x0), abs(x1)) > p["block"] or min(abs(y0), abs(y1)) > p["block"])
        if not ok:
            side = "outer face" if top else "structure side"
            out.append(f"label {lab} on the {side} at ({(x0 + x1) / 2:.1f}, {(y0 + y1) / 2:.1f}) not clear")
    return out


def docs_url(variant):
    return f"https://bac.page/{NAME}-{VERSION}"  # short tag (bac.page 24 characters)


def extra_notes(variant):
    if variant in SPACERS:
        size = SPACERS[variant]
        s, u, _l, bolt = SIZES[size]
        return [f"For a {s} in the {u}F case: one per end, between the rails and the base, M3 x {bolt} bolts."]
    return ["One per end. Bolts: M3 x 30 for a 2U; with a spacer M3 x 35 for a 1.5U, M3 x 40 for a 1U."]
