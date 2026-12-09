# SPDX-License-Identifier: CERN-OHL-S-2.0
"""bac Handling Fixture 2U FDM: holds a 2U structure centred in the dev kit storage box and is what you hold it by.

One fixture per z end, the same part at both ends. An 8 mm plate at the outer face carries the plan contour:
a ring round an opening a Module Volume passes through, arms to the long box walls, ears to the panel and back
walls. Below the plate only a wall along the opening and a block on each rail end. Each block bolts to its rail
(M3 x 30 through the plunger bore into a Deployment Switch Pocket Nut Insert, counterbored from the outer face)
and carries a lip round the outside of the rail corner: the structure drops 1.5 mm into the pocket the lips form.

Labels: the outer face reads right at the +Z end. Turned over about Y for the -Z end, the structure side faces +Z
and its labels read right (Xm and Xp swap). The structure-side labels sit outside the structure.

Box: bac-kit-case v1.0.1 (S3 sustainer module + S3_Roof), interior 154.8 x 141.1 (back wall to panel), floor
5.0, roof plate 7.0 above the wall top (48n - 16). A 2U (227.0) needs the 6F module: 274.0 inside. Keep-outs were
measured on the 6F parts built from bac-kit-case v1.0.1; mirrored in x and y and taken for both ends.

Frame: CubeSat frame, at the +z end of the 2U, rail end faces at z = 113.5, the fixture from there outward
(local height h = z - 113.5). Printed on its outer face (h = height()), no supports.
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
from . import module_volume, rail

NAME = "handling-fixture"
TITLE = "Handling Fixture"
VERSION = "v2r1"  # v1r1: solid draft, not released
VARIANTS = ["2U-6F"]
MATERIAL = std.PLA

SQ2 = math.sqrt(2)
R = rail.P
Z_END = std.RAIL_LENGTH["2U"] / 2
FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts", "IBMPlexMono-SemiBold.ttf")

P = {
    # box (bac-kit-case v1.0.1, 6F)
    "box_units": 6,
    "box_x": 154.8,  # side walls 5.0 at W 164.8
    "box_y": 141.1,  # back wall 5.0 to the panel at D 146.1
    "box_play_z": 0.25,  # per fixture: 0.5 total along z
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
    # bolts: M3 x 30 through the end block into the nut insert: tip 0.2 past the nut, 1.3 short of the pocket end
    "bolt_d": 3.4,
    "cbore_d": 6.5,
    "clamp": 11.5,  # under the bolt head (Manuel 2026-12-03, was 5)
    # outer face edges along the walls: chamfer, then R3
    "wall_ch_y": 7.0,  # 45 deg roof slope at the panel (a round would bulge into it)
    "wall_ch_x": 5.0,  # box floor rounds R6.5
    # keep-outs (6F, roof side, local h)
    "hook": (14.56, 45.5, 34.6),  # roof lock hook: depth below the roof, |y| and |x| where its 45 deg flanks start
    "roof_pad": (1.9, 28.55, 35.95, 65.45),  # roof hinge pad: depth, |x| <=, |y| from..to (45 deg ends here)
    # labels (IBM Plex Mono SemiBold, BAC Identity Guide: labels in mono)
    "text": (4.0, 0.6),  # cap height, depth
    "label_x": (65.0, 15.0),  # on the arms beside the windows (both faces)
    "label_y": (47.0, 56.5, 62.0),  # on the ears: x, y outer face, y structure side
    "label_margin": 1.0,  # checked: clear of every edge, chamfer, window and bore by this much
}


def height(p=P):
    """rail end face to outer face: half the box inside height left by the 2U, less the play"""
    inside = 48.0 * p["box_units"] - 16.0 + 7.0 - 5.0
    return (inside - std.RAIL_LENGTH["2U"]) / 2 - p["box_play_z"]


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


def lip(p=P):
    """the +x +y corner block outline less the pocket; the pocket corner keeps the lip width round the corner"""
    face_ = std.ENVELOPE_XY / 2 - R["w"]
    b, pk = p["block"], p["pocket"]
    corner = 2 * pk - (2 * b - p["block_ch"] - (b - pk) * SQ2)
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


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: a printed part has no finish")
    shape = build_local(p)
    m = Matrix()
    m.move(V(0, 0, Z_END))
    shape.transformShape(m, True)  # baked in: a bare placement is lost on STEP export
    return geom.solid(shape, f"{NAME}-{variant}")


def rails(edge="chamfer"):
    one = rail.build(f"2U-{edge}")
    return [one.copy().rotate(V(0, 0, 0), V(0, 0, 1), 90 * k) for k in range(4)]


def check(shape, variant, p=P):
    """on the 2U rails, in the box, module volume passes, labels clear -> list of failures"""
    out = []
    for edge in rail.EDGES:
        for i, r in enumerate(rails(edge)):
            v = shape.common(r).Volume
            if v > 1e-3:
                out.append(f"overlaps {edge} rail {i} by {v:.3f} mm3")
            if edge == "chamfer" and i == 0:
                # the rail end face carries the fixture: it touches, the lips stand clear
                d = shape.distToShape(r)[0]
                if d > 1e-6:
                    out.append(f"not seated on the rail ends ({d:.3f} gap)")
    # a module volume passes the opening: its section between a bolt station and a joint, run through the fixture
    wires = module_volume.build("10mm").slice(V(0, 0, 1), 2.5)
    outer = max(wires, key=lambda w: w.BoundBox.DiagonalLength)
    z0 = Z_END - p["pocket_d"] - 1
    column = Part.Face(outer).translated(V(0, 0, z0 - 2.5)).extrude(V(0, 0, height(p) + p["pocket_d"] + 2))
    v = shape.common(column).Volume
    if v > 1e-3:
        out.append(f"module volume does not pass the opening: {v:.3f} mm3 in the way")
    # footprint, height
    bb = shape.BoundBox
    wx, wy = walls(p)
    if bb.XMax > wx + 1e-6 or -bb.XMin > wx + 1e-6 or bb.YMax > wy + 1e-6 or -bb.YMin > wy + 1e-6:
        out.append(f"footprint {bb.XLength:.2f} x {bb.YLength:.2f} exceeds the box less clearance")
    if abs(bb.ZMax - Z_END - height(p)) > 1e-6:
        out.append(f"height {bb.ZMax - Z_END:.3f}, expected {height(p):.3f}")
    for k in keepouts(p):
        v = shape.common(k.translated(V(0, 0, Z_END))).Volume
        if v > 1e-3:
            out.append(f"in a roof keep-out by {v:.2f} mm3")
    # labels: solid plate under each, nothing below the structure-side ones, those outside the structure
    H, zp, m = height(p), height(p) - p["plate"], p["label_margin"]
    for lab, top, cut in labels(p):
        lb = cut.BoundBox
        x0, y0, x1, y1 = lb.XMin - m, lb.YMin - m, lb.XMax + m, lb.YMax + m

        def slab_at(h0, h1, x0=x0, y0=y0, x1=x1, y1=y1):
            return Part.makeBox(x1 - x0, y1 - y0, h1 - h0, V(x0, y0, Z_END + h0))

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
    return f"https://bac.page/handling-fixture-{VERSION}"  # short tag (bac.page 24 characters)
