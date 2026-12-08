# SPDX-License-Identifier: CERN-OHL-S-2.0
"""PCB Clamp 30mm and 20mm: a Fixed Jaw and a Moving Jaw that hold the board corners in a rail's inner corner.

The Fixed Jaw sits against the rail, held by the rail bolts and dowels. Its two arms carry PCB grooves every half
pitch; between them, a window at each bolt station takes a cone on the back of the Moving Jaw. The bolt runs
through both into a nut in the Moving Jaw. The Moving Jaw's grooves sit a little lower, so tightening the nut
pulls it in along the corner diagonal and the cones push it down onto the boards.

20mm (Manuel 2026-12-08, for the TVAC 1U): the same section, grooves, bolts, dowels and nuts, two pitches tall instead
of three, so one bolt station less: bolt stations at z = -10 and 0, a dowel station at -5, grooves at -10, -5 and 0.

Frame: as the rail (Xm/Yp corner), z = 0 on a bolt station: the middle one of the 30mm, the upper one of the 20mm.
Everything is written in the rail's diagonal coordinates: s from the rail's outer corner along the diagonal, u
across it (rail.py), and built in a local frame (x = s, y = u, z) that ``place`` turns into the CubeSat frame.
pcb_holder_fdm.py builds the one-piece printed holder from the same outline.
"""

from __future__ import annotations

import math

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Matrix
from FreeCAD import Vector as V

from .. import std
from . import rail

NAME = "pcb-clamp"
TITLE = "PCB Clamp"
VERSION = "v2r1"  # v1r6: 1.05 mm joints (the Fusion file has Fixed Jaw v1r7, Moving Jaw v1r6)
VARIANTS = ["fixed-jaw", "moving-jaw", "fixed-jaw-20mm", "moving-jaw-20mm"]
MODULES = {"": 3, "20mm": 2}  # height in pitches per size suffix
ANODISE = std.ALL_TYPE_II
COMPENSATE = False  # sets no outside dimension: machined to finished sizes (Manuel 2026-12-02)

SQ2 = math.sqrt(2)
R = rail.P

P = {
    "pitch": R["pitch"],
    "gap": R["slot_w"],  # between neighbors at a joint: the shim (v1: 1.05)
    "modules": 3,  # height in pitches; centered on a bolt station
    # outline
    "back_gap": 0.2,  # to the rail's inner corner face
    "back_half": 2.5,  # |u| of the back face; the faces beside it run parallel to the rail's inner faces ...
    "panel_gap": 0.2,  # ... up to this gap from the panel channel's inner wall
    "arm_out": 7.0,  # |u| of the arms
    "arm_in": 4.75,
    "front": 25.378,  # s of the front faces
    "plate": 1.725,  # back plate, back face to window floor
    # windows for the cones, one per bolt station: a stadium in (u, z) that widens at 45 deg from the floor until
    # it meets the arms (the step); the end windows run out through the end faces
    "win_u": 0.75,  # half distance of the arc centers
    "win_z": 0.6,
    "win_r": 2.0,  # at the floor
    "bolt_d": 3.9,
    "dowel_d": 2.525,
    "joint_reach": 4.0,  # shim slots through the back, to this far beyond the rail slot floor (as module volume)
    # PCB grooves, every half pitch
    "groove_w": 1.65,
    "groove_d": 3.5,
    "groove_chamfer": 0.25,  # at the mouth
    "groove_round": 0.25,  # where the groove walls meet the sides
    "end_chamfer": 0.5,
    # moving jaw
    "mj_half": 4.6,  # |u|, between the arms
    "mj_drop": 0.325,  # its grooves sit lower by this
    "mj_groove_w_joint": 1.70,  # at the dowel stations (as found; elsewhere groove_w)
    "mj_vent_d": 1.5,  # from the back face into the grooves at the dowel stations
    "nut_af": 5.9,  # M3 nut pocket, open to the front ...
    "nut_r": 1.0,  # ... corner radius
    "mj_nut_len": 6.5,  # ... from the front
}


# ---------------- frame ----------------
def place(shape):
    """local (x = s, y = u, z) -> CubeSat frame"""
    o, d, a = rail.pt(0, 0, 0), rail.DIAG, rail.ACROSS
    m = Matrix(d.x, a.x, 0, o.x, d.y, a.y, 0, o.y, 0, 0, 1, 0, 0, 0, 0, 1)
    out = shape.copy()
    out.transformShape(m, True)  # copy: bake into the geometry, a bare location gets lost on export
    return out


def box(s0, s1, u0, u1, z0, z1):
    return Part.makeBox(s1 - s0, u1 - u0, z1 - z0, V(s0, u0, z0))


def along_s(r, s0, s1, u, z):
    return Part.makeCylinder(r, s1 - s0, V(s0, u, z), V(1, 0, 0))


# ---------------- layout ----------------
def s_back(p=P):
    return (2 * R["w"] - R["inner_cut"]) / SQ2 + p["back_gap"]


def s_floor(p=P):
    return s_back(p) + p["plate"]


def s_step(p=P):
    """where the windows, widening at 45 deg, reach the arms"""
    return s_floor(p) + p["arm_in"] - p["win_u"] - p["win_r"]


def s_groove(p=P):
    return p["front"] - p["groove_d"]


def z_range(height, p=P):
    """(z0, z1) of a piece ``height`` pitches tall, its first joint at z = -1.5 pitches"""
    z0 = -1.5 * p["pitch"]
    return z0 + p["gap"] / 2, z0 + height * p["pitch"] - p["gap"] / 2


def stations(z0, z1, step, offset, p=P):
    """z = offset + k * step strictly inside z0..z1"""
    k0 = math.floor((z0 - offset) / step) + 1
    return [offset + k * step for k in range(k0, k0 + 1000) if offset + k * step < z1 - 1e-6]


def outline(p=P, open_center=True):
    """(s, u) corners of the section, from the back around the +u side and back"""
    sb, hb = s_back(p), p["back_half"]
    b_side = R["channel_at"] + R["channel_w"] + p["panel_gap"]  # b of the faces beside the arms
    a_side = (sb + hb) / SQ2  # a of the faces beside the back face
    q2 = ((a_side + b_side) / SQ2, (a_side - b_side) / SQ2)
    q3 = (b_side * SQ2 + p["arm_out"], p["arm_out"])
    half = [(sb, hb), q2, q3, (p["front"], p["arm_out"])]
    if open_center:
        half += [(p["front"], p["arm_in"]), (s_step(p), p["arm_in"])]
    return half + [(s, -u) for s, u in reversed(half)]


def prism(pts, z0, z1):
    return Part.Face(geom.poly(pts, z0)).extrude(V(0, 0, z1 - z0))


def window(zb, z0, z1, p=P):
    """cone window at bolt station zb; an end station's window runs out through the nearer end face"""
    zl, zh = zb - p["win_z"], zb + p["win_z"]
    if zb - p["pitch"] < z0:
        zl = z0 - 3
    if zb + p["pitch"] > z1:
        zh = z1 + 3
    sf, ss = s_floor(p), s_step(p)
    uw = p["win_u"]
    rings = []
    for s, r in ((sf, p["win_r"]), (ss, p["win_r"] + ss - sf), (p["front"] + 1, p["win_r"] + ss - sf)):
        rings.append(geom.rrect(-uw - r, uw + r, zl - r, zh + r, r, s, "YZ"))
    return geom.ruled_stack(rings)


def hexagon(zb, s0, s1, p=P):
    """nut pocket, flats across z, rounded corners"""
    ra = p["nut_af"] / math.sqrt(3)
    pts = [(ra * math.cos(math.radians(60 * k)), zb + ra * math.sin(math.radians(60 * k))) for k in range(6)]
    return geom.chain_prism(pts, [p["nut_r"]] * 6, s0, s1, "YZ")


def grooves(zs, p=P):
    """[(z, width)] -> (cutters, [(wall z, side of the material)])"""
    cuts, walls = [], []
    for zg, w in zs:
        lo, hi = zg - w / 2, zg + w / 2
        cuts.append(box(s_groove(p), p["front"] + 1, -20, 20, lo, hi))
        walls += [(lo, -1), (hi, +1)]
    return cuts, walls


def groove_rounds(shape, walls, name, p=P):
    """R0.25 on the side edges of the groove walls (before the mouth chamfers, which cut through them)"""
    zs = [z for z, _ in walls]
    sg, fr = s_groove(p), p["front"]
    edges = []
    for e in shape.Edges:
        if not isinstance(e.Curve, Part.Line) or len(e.Vertexes) != 2:
            continue
        a, b = e.Vertexes[0].Point, e.Vertexes[1].Point
        if abs(a.y - b.y) > 1e-6 or abs(a.z - b.z) > 1e-6 or abs(a.x - b.x) < 1e-6:
            continue  # not along s
        if min(a.x, b.x) < sg - 1e-6 or max(a.x, b.x) > fr + 1e-6:
            continue
        if any(abs(a.z - z) < 1e-6 for z in zs):
            edges.append(e)
    return geom.fillet(shape, p["groove_round"], edges, name + " groove rounds")


def mouth_chamfers(walls, p=P):
    """45 deg cutters where the groove walls meet the front face; side: where the material is (-1 below)"""
    c, fr = p["groove_chamfer"], p["front"]
    out = []
    for z, side in walls:
        pts = [(fr - c, z), (fr + 1, z + side * (1 + c)), (fr + 1, z - side)]
        out.append(Part.Face(geom.poly(pts, -20, "XZ")).extrude(V(0, 40, 0)))
    return out


def end_edges(shape, zs, pick):
    """edges with both ends at one of zs that pass pick(p0, p1)"""
    out = []
    for e in shape.Edges:
        a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
        if any(abs(a.z - z) < 1e-6 and abs(b.z - z) < 1e-6 for z in zs) and pick(a, b):
            out.append(e)
    return out


# ---------------- parts ----------------
def fixed_jaw(p=P):
    z0, z1 = z_range(p["modules"], p)
    name = "fixed jaw"
    body = prism(outline(p), z0, z1)
    sb, fr, c = s_back(p), p["front"], p["end_chamfer"]
    edges = end_edges(body, (z0, z1), lambda a, b: max(a.x, b.x) < sb + 1e-6 or min(a.x, b.x) > fr - 1e-6)
    body = geom.chamfer(body, c, edges, name)
    bolts = stations(z0, z1, p["pitch"], 0.0, p)
    dowels = stations(z0, z1, p["pitch"], p["pitch"] / 2, p)
    cuts = [window(zb, z0, z1, p) for zb in bolts]
    cuts += [along_s(p["bolt_d"] / 2, sb - 1, s_floor(p) + 0.5, 0, zb) for zb in bolts]
    reach = R["slot_floor"] + p["joint_reach"]
    for zd in dowels:
        cuts.append(along_s(p["dowel_d"] / 2, sb - 1, s_step(p) + 0.5, 0, zd))
        cuts.append(box(0, reach, -20, 20, zd - p["gap"] / 2, zd + p["gap"] / 2))
    gcuts, walls = grooves([(z, p["groove_w"]) for z in stations(z0, z1, p["pitch"] / 2, 0.0, p)], p)
    body = body.cut(cuts + gcuts).removeSplitter()
    body = groove_rounds(body, walls, name, p)
    body = body.cut(mouth_chamfers(walls, p)).removeSplitter()
    return geom.solid(body, name)


def moving_jaw(p=P):
    z0, z1 = z_range(p["modules"], p)
    name = "moving jaw"
    h, fr, ss = p["mj_half"], p["front"], s_step(p)
    body = box(ss, fr, -h, h, z0, z1)
    c = p["end_chamfer"]  # top front edge only (as found)
    body = geom.chamfer(body, c, end_edges(body, (z1,), lambda a, b: min(a.x, b.x) > fr - 1e-6), name)
    bolts = stations(z0, z1, p["pitch"], 0.0, p)
    dowels = stations(z0, z1, p["pitch"], p["pitch"] / 2, p)
    clip = box(s_floor(p), ss + 0.01, -h, h, z0, z1)
    body = body.fuse([window(zb, z0, z1, p).common(clip) for zb in bolts]).removeSplitter()
    s_nut = fr - p["mj_nut_len"]
    cuts = [hexagon(zb, s_nut, fr + 1, p) for zb in bolts]
    cuts += [along_s(p["bolt_d"] / 2, s_floor(p) - 1, s_nut + 0.5, 0, zb) for zb in bolts]
    zs = []
    for zg in stations(z0, z1, p["pitch"] / 2, 0.0, p):
        if any(abs(zg - zd) < 1e-6 for zd in dowels):
            w = p["mj_groove_w_joint"]
            lo = zg - p["groove_w"] / 2 - p["mj_drop"]  # the lower wall keeps the pattern
            zs.append((lo + w / 2, w))
            cuts.append(along_s(p["mj_vent_d"] / 2, ss, s_groove(p) + 0.5, 0, lo + w / 2))
        else:
            zs.append((zg - p["mj_drop"], p["groove_w"]))
    gcuts, walls = grooves(zs, p)
    body = body.cut(cuts + gcuts).removeSplitter()
    body = groove_rounds(body, walls, name, p)
    body = body.cut(mouth_chamfers(walls, p)).removeSplitter()
    return geom.solid(body, name)


def modules(variant):
    """height in pitches: 3 for the 30mm (no suffix), 2 for -20mm"""
    return MODULES[variant.split("-jaw")[1].lstrip("-")]


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME} {variant}: machined to finished sizes, no anodise compensation")
    p = dict(p, modules=modules(variant))
    shape = fixed_jaw(p) if variant.startswith("fixed-jaw") else moving_jaw(p)
    return geom.solid(place(shape), f"{NAME}-{variant}")


def check(shape, variant, p=P):
    """fit in the 1U rail -> list of failures"""
    r = rail.build("1U-chamfer")
    out = []
    d = shape.distToShape(r)[0]
    if d < p["back_gap"] - 0.05:
        out.append(f"{d:.3f} from the rail")
    h = shape.BoundBox.ZLength
    n = round((h + p["gap"]) / p["pitch"])
    if abs(h - (n * p["pitch"] - p["gap"])) > 1e-6:
        out.append(f"height {h:.3f} is not whole pitches less the joint gap {p['gap']:g}")
    return out


def docs_url(variant):
    return f"https://bac.page/{NAME}-{VERSION}"
