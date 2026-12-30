# SPDX-License-Identifier: CERN-OHL-S-2.0
"""bac Deployment Switch: the parts that sit in a rail end pocket and the rail's end block.

    housing       fills the pocket; the actuator slides in it, the cover clamp closes it from the inner side
    actuator      spring-loaded, pushed down by the plunger; carries the switch lever
    plunger       Ø1.8 pin with a head, stands 1.7 above the rail end when the CubeSat is out of the deployer
    peek-bushing  slit PEEK sleeve for the plunger in the end block, held by the M3 screw in the rail end tap
    cover-clamp   closes the pocket from the inner side: tongue snaps into the housing, windows hold the switch
    volume        reference body: housing and clamp envelope

Frame: as the rail (Xm/Yp corner, rail coordinates s, u as in rail.py), at the +z end of a 1U rail, end face
z = 56.75. Parts are written in a local frame x = s, y = u and placed. Positions are the assembled ones with the
actuator up (switch released).

The modelled chamfers are functional (pocket end radii, housing cavity rounds); edge breaks go in the ordering note.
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

NAME = "deployment-switch"
TITLE = "Deployment Switch"
VERSION = "v1r2"  # repo tag v1r1 (pre-release); every redone part gets a new revision
VARIANTS = ["housing", "actuator", "plunger", "peek-bushing", "cover-clamp", "volume"]


def anodise(variant, stage):
    return "II-clear" if variant in ("housing", "cover-clamp") else None


COMPENSATE = False  # sets no outside dimension: machined to finished sizes (Manuel 2026-12-02)


def material(variant):
    return {"actuator": std.PEEK, "plunger": std.CUSN8, "peek-bushing": std.PEEK.split(" (")[0]}.get(variant, std.AL)


SQ2 = math.sqrt(2)
R = rail.P
Z_END = std.RAIL_LENGTH["1U"] / 2
AXIS = R["plunger_at"] * SQ2  # s of the plunger axis

P = {
    # housing: walls around the actuator cavity, in the pocket with clearance
    "floor": 2.7441,  # s; 0.059 off the pocket floor
    "wall": 1.0,  # 45 deg walls and sides: 0.053 off the pocket walls
    "gap_z": 0.075,  # to the pocket ends
    "back": 10.3212,  # s of the back face, under the cover clamp
    "side_chamfer": 1.0,  # u side edges at both ends: clear the pocket's R1 corners
    "end_chamfer": 0.25,  # 45 deg wall edges at both ends, floor edge at the bottom
    # actuator cavity: the actuator outline + clearance, from the window in the floor to the back recess
    "cav_gap": 0.1,
    "cav_z": (39.0, 47.5),
    "cav_r": 0.5,  # vertical corner between the 45 deg wall and the side
    "cav_side_r": 0.79,  # rounds at floor and ceiling (walls and sides), and the window
    "spring_d": 2.2,  # spring seat under the actuator
    "spring_seat": 1.0,
    # back recess for the cover clamp tongue, slots through bottom and top behind it
    "recess_s": 7.8104,
    "recess_z": (38.0, 48.5),
    "back_slot": 0.775,  # |u|
    "snap_s": 8.3212,  # snap grooves in the recess sides, from here to the back
    "snap_z": 44.5246,
    "snap_r": 0.5,
    # top: bore for the actuator boss, slot to the floor side for the plunger head
    "top_bore_d": 3.1,
    "top_slot": 1.55,  # |u|
    "top_slot_z": 48.5,
    "top_slot_r": 0.25,
    # actuator (up position)
    "act_z": (40.9, 47.4),
    "nose": (2.8855, 0.6984),  # front s, |u|: tongue in the window, round ends
    "nose_len": 0.9,
    "act_half": 2.6502,
    "act_back": 7.7104,
    "act_corner": 0.3,  # 22.5 deg facet between the 45 deg wall and the side
    "act_chamfer": 0.4,  # top and bottom edges but front and back; clears the cavity rounds (Fusion 0.3 touched R0.79)
    "act_clearance": 0.03,  # to the housing, checked
    "act_spring_d": 2.2,
    "act_spring_top": 45.55,
    "boss_d": 3.0,
    "boss_h": 1.25,
    "boss_chamfer": 0.25,
    "notch": (1.3502, 6.7104, 44.9),  # lever notches at the back: |u| from, s from, z of the round's centre
    "notch_r": 0.5,
    "notch_flat": 7.4773,  # end of the flat after the round
    "notch_top": 45.9,  # the slope reaches the back face here
    # cover clamp: tongue in the housing's back recess, body in the pocket up to the rail's inner faces
    "clamp_gap": 0.05,  # to the rail faces (the lips the bolted clamp straddles below the pocket)
    "tongue_len": 2.4,  # in front of the housing back
    "tongue_clr": 0.1,  # to the recess
    "hook": (0.75, 0.25, 0.5),  # snap hook into the housing's back slots: |u|, nose round, groove round
    "flange_top": 39.84,  # tongue flanges below/above the neck (mirrored about the clamp's mid plane)
    "flange_notch": (2.3002, 38.84),  # |u| from, z
    "neck": 1.0,  # |u| of the neck and the body web
    "neck_r": 1.0,
    "shoulder": 3.2,  # |u| of the body behind the housing
    "window": (13.3062, 38.84),  # windows beside the web, from the housing back: s end, z (mirrored)
    "window_r": 1.0,
    "block": (11.7712, 41.5, 2.7),  # block between the windows: s from, z, |u|
    "block_r": 0.5,
    # switch volume: housing and cover clamp envelope (reference body)
    "volume_recess": (3.0, 0.5),  # dia, depth on the plunger axis at the top
    # plunger
    "head_d": 2.8,
    "head_h": 1.0,
    "pin_d": 1.8,
    "tip_above": 1.712,  # tip above the rail end
    # PEEK bushing: in the end block, short of both faces
    "bush_d": (3.3, 1.9),
    "bush_inset": 0.0875,
    "bush_slit": 0.6,  # towards +s
    "bush_flat": 1.4,  # from the axis, +s side, for the M3 screw in the rail end tap
    "bush_flat_len": 3.1,
}


# ---------------- frame ----------------
def place(shape):
    """local (x = s, y = u, z) -> CubeSat frame"""
    o, d, a = rail.pt(0, 0, 0), rail.DIAG, rail.ACROSS
    m = Matrix(d.x, a.x, 0, o.x, d.y, a.y, 0, o.y, 0, 0, 1, 0, 0, 0, 0, 1)
    out = shape.copy()
    out.transformShape(m, True)
    return out


def pocket_z():
    z_out = Z_END - R["end_block"]
    return z_out - R["pocket_len"], z_out


def mirror_u(pts):
    return [(s, -u) for s, u in reversed(pts)]


def uz_prism(pts, radii, s0, s1):
    """(u, z) outline extruded along s"""
    w = geom.chain_wire(pts, radii, s0, "YZ")
    return Part.Face(w).extrude(V(s1 - s0, 0, 0))


def path_prism(ops, plane, t0, t1):
    """closed 2D path extruded from t0 to t1; plane "uz" (along s) or "sz" (along u).
    ops: ("L", end), ("A", end, mid), ("C", end, centre) for the shorter arc around centre, "CL" the longer"""

    def v(q, t):
        return V(t, q[0], q[1]) if plane == "uz" else V(q[0], t, q[1])

    prev, es = ops[-1][1], []
    for op in ops:
        end = op[1]
        if op[0] == "L":
            es.append(Part.LineSegment(v(prev, t0), v(end, t0)).toShape())
        else:
            mid = op[2]
            if op[0] in ("C", "CL"):
                c = op[2]
                a0 = math.atan2(prev[1] - c[1], prev[0] - c[0])
                a1 = math.atan2(end[1] - c[1], end[0] - c[0])
                da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
                if op[0] == "CL":
                    da -= math.copysign(2 * math.pi, da)
                r = math.hypot(prev[0] - c[0], prev[1] - c[1])
                mid = (c[0] + r * math.cos(a0 + da / 2), c[1] + r * math.sin(a0 + da / 2))
            es.append(Part.Arc(v(prev, t0), v(mid, t0), v(end, t0)).toShape())
        prev = end
    d = V(1, 0, 0) if plane == "uz" else V(0, 1, 0)
    return Part.Face(Part.Wire(es)).extrude(d * (t1 - t0))


def sz_prism(ops, u0, u1):
    return path_prism(ops, "sz", u0, u1)


def mirror_path(quarter, zm):
    """quarter path (u >= 0, z <= zm, from u = 0 to the mid plane) -> closed path symmetric in u and about zm"""

    def flip_z(op):
        q = [(x, 2 * zm - y) for x, y in op[1:]]
        return (op[0], *q)

    def flip_u(op):
        return (op[0], *[(-x, y) for x, y in op[1:]])

    def reverse(ops, start):
        """same path backwards; start = the first point of ops"""
        pts = [start] + [op[1] for op in ops]
        return [(op[0], pts[i], *op[2:]) for i, op in reversed(list(enumerate(ops)))]

    start = quarter[0]
    q = quarter[1:]
    up = [flip_z(op) for op in reverse(q, start)]  # back up from the mid plane to the top
    half = q + up  # u >= 0, bottom to top
    other = [flip_u(op) for op in reverse(half, start)]
    return half + other


def edges_at(shape, test):
    return [e for e in shape.Edges if test(e)]


def horizontal(e, z):
    b = e.BoundBox
    return abs(b.ZMin - z) < 1e-6 and abs(b.ZMax - z) < 1e-6


def straight(e):
    return isinstance(e.Curve, Part.Line | Part.LineSegment)


def diagonal(e):
    b = e.BoundBox
    return straight(e) and abs(b.XLength - b.YLength) < 1e-3 and b.XLength > 0.1


def stadium_s(hu, z0, z1, s0, s1):
    """(u, z) slot |u| <= hu with full round ends, along s"""
    L = s1 - s0
    box = Part.makeBox(L, 2 * hu, z1 - z0 - 2 * hu, V(s0, -hu, z0 + hu))
    ends = [Part.makeCylinder(hu, L, V(s0, 0, z), V(1, 0, 0)) for z in (z0 + hu, z1 - hu)]
    return box.fuse(ends).removeSplitter()


# ---------------- housing ----------------
def cav_k(p=P):
    """cavity 45 deg walls: s - |u| = cav_k (actuator + cav_gap)"""
    ns, nu = p["nose"]
    return ns + p["nose_len"] - nu - p["cav_gap"] * SQ2


def wall_k(p=P):
    """housing 45 deg walls: s - |u| = wall_k"""
    return cav_k(p) - p["wall"] * SQ2


def housing_half(p=P):
    return p["act_half"] + p["cav_gap"] + p["wall"]


def housing_outline(p=P):
    floor, wall, h = p["floor"], wall_k(p), housing_half(p)
    half = [(floor, floor - wall), (wall + h, h), (p["back"], h)]
    return mirror_u(half) + half


def cavity(p=P):
    """actuator outline + cav_gap: R0.79 window through the floor, R0.5 vertical corners, R0.79 rounds along
    the 45 deg walls and the sides at floor and ceiling (Fusion: R0.5 along the walls, blended into the sides)"""
    g = p["cav_gap"]
    z0, z1 = p["cav_z"]
    ns, nu = p["nose"]
    kc = cav_k(p)
    h, r, rs = p["act_half"] + g, p["cav_r"], p["cav_side_r"]
    sc = kc + h + r * math.tan(math.radians(22.5))  # end of the vertical corner round
    rect = [(-h, z0), (h, z0), (h, z1), (-h, z1)]
    wu = nu + g
    window = uz_prism([(-wu, z0), (wu, z0), (wu, z1), (-wu, z1)], [rs] * 4, R["pocket_floor"] - 1, kc + h)
    sides = uz_prism(rect, [rs] * 4, sc, p["recess_s"] + 0.5)
    front = geom.chain_prism([(kc, 0), (kc + h, -h), (sc + 1, -h), (sc + 1, h), (kc + h, h)], [0, r, 0, 0, r], z0, z1)
    rounds = edges_at(front, lambda e: (horizontal(e, z0) or horizontal(e, z1)) and e.BoundBox.XMin < sc + 1 - 1e-3)
    front = geom.fillet(front, rs, rounds, "switch housing cavity rounds")
    front = front.common(Part.makeBox(sc - kc + 1, 2 * h + 2, z1 - z0 + 2, V(kc - 1, -h - 1, z0 - 1)))
    return window.fuse([front, sides]).removeSplitter()


def housing(p=P):
    pz0, pz1 = pocket_z()
    z0, z1 = pz0 + p["gap_z"], pz1 - p["gap_z"]
    h, c, floor = housing_half(p), p["side_chamfer"], p["floor"]
    body = geom.chain_prism(housing_outline(p), [0] * 6, z0, z1)
    oct_ = [(-h, z0 + c), (-h + c, z0), (h - c, z0), (h, z0 + c), (h, z1 - c), (h - c, z1), (-h + c, z1), (-h, z1 - c)]
    body = body.common(uz_prism(oct_, [0] * 8, -1, p["back"] + 1))
    # bottom: floor and 45 deg edges; top: 45 deg edges (the floor side is slotted)
    floor_e = edges_at(body, lambda e: horizontal(e, z0) and straight(e) and e.BoundBox.XMax < floor + 1e-6)
    walls_e = edges_at(body, lambda e: (horizontal(e, z0) or horizontal(e, z1)) and diagonal(e))
    body = geom.chamfer(body, p["end_chamfer"], floor_e + walls_e, "switch housing end chamfers")
    cz0, cz1 = p["cav_z"]
    # back recess for the cover clamp, slots in the bottom and top
    rz0, rz1 = p["recess_z"]
    ha, r = p["act_half"] + p["cav_gap"], p["cav_side_r"]
    recess = uz_prism([(-ha, rz0), (ha, rz0), (ha, rz1), (-ha, rz1)], [r] * 4, p["recess_s"], p["back"] + 1)
    bs, end = p["back_slot"], p["back"] + 1
    slots = [
        Part.makeBox(end - p["recess_s"], 2 * bs, rz0 - z0 + 1, V(p["recess_s"], -bs, z0 - 1)),
        Part.makeBox(end - p["recess_s"], 2 * bs, z1 + 1 - rz1, V(p["recess_s"], -bs, rz1)),
    ]
    spring = Part.makeCylinder(p["spring_d"] / 2, p["spring_seat"] + 0.5, V(AXIS, 0, cz0 - p["spring_seat"]))
    bore = Part.makeCylinder(p["top_bore_d"] / 2, z1 + 1 - cz1 + 0.5, V(AXIS, 0, cz1 - 0.5))
    return body.cut([cavity(p), recess, *slots, spring, bore, top_slot(z1, p), *snaps(p)]).removeSplitter()


def top_slot(z1, p=P):
    """|u| <= top_slot from the bore out through the floor side, rounds where it meets the 45 deg walls"""
    hu, mr, zs = p["top_slot"], p["top_slot_r"], p["top_slot_z"]
    wall, hz = wall_k(p), z1 + 1 - zs
    out = [Part.makeBox(AXIS - R["pocket_floor"] + 1, 2 * hu, hz, V(R["pocket_floor"] - 1, -hu, zs))]
    uc = hu + mr
    sc = wall + uc + mr * SQ2  # round centre, tangent to the slot side and the wall
    tw = (sc - mr / SQ2, uc + mr / SQ2)  # tangent point on the wall
    for sg in (1, -1):
        q = [(sc, sg * hu), (sc - 5, sg * hu), (tw[0] - 5, sg * tw[1]), (tw[0], sg * tw[1])]
        tool = Part.Face(geom.poly(q, zs)).extrude(V(0, 0, hz))
        out.append(tool.cut(Part.makeCylinder(mr, hz, V(sc, sg * uc, zs))))
    return out[0].fuse(out[1:]).removeSplitter()


def snaps(p=P):
    """snap grooves in the recess sides: R groove, R blends into the side"""
    r, zc, ha = p["snap_r"], p["snap_z"], p["act_half"] + p["cav_gap"]
    dz = 2 * r * math.sin(math.radians(60))  # blend centres, tangent to the groove
    s0, L = p["snap_s"], p["back"] + 1 - p["snap_s"]
    out = []
    for sg in (1, -1):
        g = Part.makeCylinder(r, L, V(s0, sg * ha, zc), V(1, 0, 0))
        band = Part.makeBox(L, r / 2, 2 * dz, V(s0, sg * ha - (r / 2 if sg < 0 else 0), zc - dz))
        blends = [Part.makeCylinder(r, L, V(s0, sg * (ha + r), zc + d), V(1, 0, 0)) for d in (-dz, dz)]
        out.append(g.fuse(band.cut(blends)).removeSplitter())
    return out


# ---------------- actuator ----------------
def actuator_outline(p=P):
    ns, nu = p["nose"]
    s1 = ns + p["nose_len"]
    h, c = p["act_half"], p["act_corner"]
    corner = (s1 - nu + h, h)
    half = [(s1, nu), (corner[0] - c / SQ2, corner[1] - c / SQ2), (corner[0] + c, h), (p["act_back"], h)]
    return mirror_u(half) + half


def actuator(p=P):
    z0, z1 = p["act_z"]
    ns, nu = p["nose"]
    s1, back = ns + p["nose_len"], p["act_back"]
    body = geom.chain_prism(actuator_outline(p), [0] * 8, z0, z1)
    # chamfers clear the housing cavity rounds; not on the back edge
    ends = [e for e in body.Edges if horizontal(e, z0) or horizontal(e, z1)]
    sel = [e for e in ends if e.BoundBox.XLength > 1e-6]  # not the front and back edges
    body = geom.chamfer(body, p["act_chamfer"], sel, "switch actuator chamfers")
    body = body.fuse(stadium_s(nu, z0, z1, ns, s1 + 0.5)).removeSplitter()
    # lever notches at the back
    nu0, ns0, nz = p["notch"]
    r = p["notch_r"]
    slope = (p["notch_top"] - nz - r) / (back - p["notch_flat"])
    sb = back + 0.2
    m = (ns0 + r - r / SQ2, nz + r / SQ2)
    ops = [
        ("L", (ns0, nz)),
        ("A", (ns0 + r, nz + r), m),
        ("L", (p["notch_flat"], nz + r)),
        ("L", (sb, p["notch_top"] + (sb - back) * slope)),
        ("L", (sb, z0 - 1)),
        ("L", (ns0, z0 - 1)),
    ]
    h = p["act_half"]
    cuts = [sz_prism(ops, nu0, h + 1), sz_prism(ops, -h - 1, -nu0)]
    spring = Part.makeCylinder(p["act_spring_d"] / 2, p["act_spring_top"] - z0 + 1, V(AXIS, 0, z0 - 1))
    body = body.cut([*cuts, spring])
    boss = Part.makeCylinder(p["boss_d"] / 2, p["boss_h"], V(AXIS, 0, z1))
    top = edges_at(boss, lambda e: isinstance(e.Curve, Part.Circle) and e.BoundBox.ZMin > z1 + 1e-3)
    boss = geom.chamfer(boss, p["boss_chamfer"], top, "switch actuator boss chamfer")
    return body.fuse(boss).removeSplitter()


# ---------------- cover clamp ----------------
def clamp_z(p=P):
    pz0, pz1 = pocket_z()
    return pz0 + p["gap_z"], pz1 - p["gap_z"]


def clamp_outline(p=P):
    """body in (s, u), from the rail section: lips a, b >= channel floor, inner faces, inner corner, less clamp_gap"""
    g, w = p["clamp_gap"], R["w"]
    lip_a = w - R["channel_d"] - g  # body faces beside the lips (a = lip_a, u > 0)
    lip_b = R["channel_at"] + R["channel_w"] + g  # behind the lips (b = lip_b)
    face = w - g  # rail inner faces
    s_in = (2 * w - R["inner_cut"]) / SQ2 - g
    sh = p["shoulder"]

    def su(a, b):
        return ((a + b) / SQ2, (a - b) / SQ2)

    apex = su(lip_a, lip_b)
    tip = su(face, lip_b)
    back = (s_in, face * SQ2 - s_in)  # on a = face
    half = [(p["back"], sh), (lip_a * SQ2 - sh, sh), apex, tip, back]
    return mirror_u(half) + half


def tongue(p=P):
    """(u, z) profile: the recess less tongue_clr, snap hooks into the back slots, neck between the flanges"""
    z0, z1 = clamp_z(p)
    zm = (z0 + z1) / 2
    c = p["tongue_clr"]
    rz0 = p["recess_z"][0] + c
    ha = p["act_half"] + p["cav_gap"] - c
    rr = p["cav_side_r"] - c
    hu, r1, r2 = p["hook"]
    zn = z0 + c  # hook nose
    g0 = (hu, rz0)  # groove centre: around the slot edge of the housing's bottom plate
    n0 = (hu - r1, g0[1] - math.sqrt((r1 + r2) ** 2 - r1**2))  # nose round centre, tangent to |u| = hu
    q0 = (hu + math.sqrt((r1 + r2) ** 2 - (rz0 + r1 - g0[1]) ** 2), rz0 + r1)  # round onto the flange bottom
    nu, nz = p["flange_notch"]
    ft, ne, nr = p["flange_top"], p["neck"], p["neck_r"]
    t_n = (n0[0] + (g0[0] - n0[0]) * r1 / (r1 + r2), n0[1] + (g0[1] - n0[1]) * r1 / (r1 + r2))
    t_q = (q0[0] + (g0[0] - q0[0]) * r1 / (r1 + r2), q0[1] + (g0[1] - q0[1]) * r1 / (r1 + r2))
    quarter = [
        (0.0, zn),
        ("L", (hu, zn)),
        ("L", (hu, n0[1])),
        ("C", t_n, n0),
        ("CL", t_q, g0),  # groove: takes the housing's slot edge
        ("C", (q0[0], rz0), q0),
        ("L", (ha - rr, rz0)),
        ("C", (ha, rz0 + rr), (ha - rr, rz0 + rr)),
        ("L", (ha, nz)),
        ("L", (nu, nz)),
        ("L", (nu, ft)),
        ("L", (ne + nr, ft)),
        ("C", (ne, ft + nr), (ne + nr, ft + nr)),
        ("L", (ne, zm)),
    ]
    s0 = p["back"] - p["tongue_len"]
    return path_prism(mirror_path(quarter, zm), "uz", s0, p["back"])


def windows(p=P):
    """voids beside the web: C-shaped around the block (|u| <= block), plain beyond it"""
    z0, z1 = clamp_z(p)
    zm = (z0 + z1) / 2
    se, wz = p["window"]
    bs, bz, bu = p["block"]
    r, rb, ne, nu = p["window_r"], p["block_r"], p["neck"], p["flange_notch"][0]
    s0 = p["back"]

    def c_shape(front_r):
        pts = [(s0, wz), (se, wz), (se, bz), (bs, bz), (bs, 2 * zm - bz), (se, 2 * zm - bz), (se, 2 * zm - wz)]
        pts.append((s0, 2 * zm - wz))
        rad = [front_r, r, r, rb, rb, r, r, front_r]
        return pts, rad

    def prism(pts, rad, u0, u1):
        if rad[0] == 0:  # square front: start in front of the tongue/body joint
            pts = [(s0 - 1, pts[0][1])] + pts[1:-1] + [(s0 - 1, pts[-1][1])]
        return geom.chain_prism(pts, rad, u0, u1, "XZ")

    out = []
    for sg in (1, -1):
        bands = [
            (*c_shape(r), ne, nu),
            (*c_shape(0), nu, bu),
            ([(s0, wz), (se, wz), (se, 2 * zm - wz), (s0, 2 * zm - wz)], [0, r, r, 0], bu, 10),
        ]
        for pts, rad, u0, u1 in bands:
            a, b = (u0, u1) if sg > 0 else (-u1, -u0)
            out.append(prism(pts, rad, a, b))
    return out


def cover_clamp(p=P):
    z0, z1 = clamp_z(p)
    body = geom.chain_prism(clamp_outline(p), [0] * 10, z0, z1)
    # the front part clears the pocket's end radii like the housing
    h, c = housing_half(p), p["side_chamfer"]
    oct_ = [(-h, z0 + c), (-h + c, z0), (h - c, z0), (h, z0 + c), (h, z1 - c), (h - c, z1), (-h + c, z1), (-h, z1 - c)]
    apex_s = clamp_outline(p)[2][0]
    front = Part.makeBox(apex_s - p["back"], 2 * h + 2, z1 - z0 + 2, V(p["back"], -h - 1, z0 - 1))
    body = body.cut(front.cut(uz_prism(oct_, [0] * 8, p["back"] - 1, apex_s + 1)))
    # the block between the windows is wider than the lip notches
    bs, bz, bu = p["block"]
    zm, r = (z0 + z1) / 2, p["window_r"]
    block = Part.makeBox(p["window"][0] - bs, 2 * bu, 2 * (zm - bz + r), V(bs, -bu, bz - r))
    return body.fuse([tongue(p), block]).cut(windows(p)).removeSplitter()


# ---------------- switch volume ----------------
def volume(p=P):
    """housing outline joined to the clamp's lip faces, same end chamfers as the housing"""
    z0, z1 = clamp_z(p)
    h, c = housing_half(p), p["side_chamfer"]
    hs = housing_outline(p)
    cl = clamp_outline(p)
    pts = hs[3:] + cl[7:] + cl[:3] + hs[:3]  # floor, +u side, clamp back, -u side
    body = geom.chain_prism(pts, [0] * len(pts), z0, z1)
    oct_ = [(-h, z0 + c), (-h + c, z0), (h - c, z0), (h, z0 + c), (h, z1 - c), (h - c, z1), (-h + c, z1), (-h, z1 - c)]
    apex_s = cl[2][0]
    front = Part.makeBox(apex_s + 1, 2 * h + 2, z1 - z0 + 2, V(-1, -h - 1, z0 - 1))
    body = body.cut(front.cut(uz_prism(oct_, [0] * 8, -2, apex_s + 1)))
    floor = p["floor"]
    sel = edges_at(
        body,
        lambda e: (
            (horizontal(e, z0) or horizontal(e, z1))
            and (diagonal(e) and e.BoundBox.XMax < apex_s - 1 or straight(e) and e.BoundBox.XMax < floor + 1e-6)
        ),
    )
    body = geom.chamfer(body, p["end_chamfer"], sel, "switch volume end chamfers")
    d, depth = p["volume_recess"]
    return body.cut(Part.makeCylinder(d / 2, depth + 1, V(AXIS, 0, z1 - depth))).removeSplitter()


# ---------------- plunger, bushing ----------------
def bushing_z(p=P):
    return Z_END - R["end_block"] + p["bush_inset"], Z_END - p["bush_inset"]


def plunger(p=P):
    top = Z_END + p["tip_above"]
    z_head = bushing_z(p)[0] - p["head_h"]
    rp = p["pin_d"] / 2
    head = Part.makeCylinder(p["head_d"] / 2, p["head_h"], V(AXIS, 0, z_head))
    pin = Part.makeCylinder(rp, top - rp - z_head - p["head_h"] + 0.01, V(AXIS, 0, z_head + p["head_h"] - 0.01))
    tip = Part.makeSphere(rp, V(AXIS, 0, top - rp))
    return head.fuse([pin, tip]).removeSplitter()


def bushing(p=P):
    z0, z1 = bushing_z(p)
    ro, ri = p["bush_d"][0] / 2, p["bush_d"][1] / 2
    b = Part.makeCylinder(ro, z1 - z0, V(AXIS, 0, z0)).cut(Part.makeCylinder(ri, z1 - z0, V(AXIS, 0, z0)))
    w, fl = p["bush_slit"], p["bush_flat_len"]
    slit = Part.makeBox(ro + 1, w, z1 - z0 + 2, V(AXIS, -w / 2, z0 - 1))
    zc = z1 - R["end_tap_z"]  # the flat faces the M3 screw in the rail end tap
    flat = Part.makeBox(1, 2 * ro + 2, fl, V(AXIS + p["bush_flat"], -ro - 1, zc - fl / 2))
    return b.cut([slit, flat]).removeSplitter()


BUILDERS = {
    "housing": housing,
    "actuator": actuator,
    "plunger": plunger,
    "peek-bushing": bushing,
    "cover-clamp": cover_clamp,
    "volume": volume,
}


def drawing(variant):
    return None if variant == "volume" else "standard"  # the volume is a reference body


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME} {variant}: machined to finished sizes, no anodise compensation")
    return geom.solid(place(BUILDERS[variant](p)), f"{NAME}-{variant}")


def check(shape, variant, p=P):
    """no overlap with the 1U rail end or the other switch parts (the volume: the rail only) -> list of failures"""
    parts = {v: (shape if v == variant else place(BUILDERS[v](p))) for v in VARIANTS if v != "volume"}
    parts["rail"] = rail.build("1U-chamfer")
    if variant == "volume":
        parts = {"rail": parts["rail"]}
    out = []
    for name, other in parts.items():
        if name != variant and shape.common(other).Volume > 1e-6:
            out.append(f"{variant} overlaps {name}")
    if variant in ("housing", "actuator"):
        down = parts["actuator"].translated(V(0, 0, -p["tip_above"]))  # plunger pushed in flush
        for pos, act in (("up", parts["actuator"]), ("down", down)):
            d = parts["housing"].distToShape(act)[0]
            if d < p["act_clearance"]:
                out.append(f"actuator {pos} {d:.3f} from the housing, needs {p['act_clearance']}")
    return out


def docs_url(variant):
    """one release and docs page for all variants: a change to one is made to all"""
    return f"https://bac.page/{NAME}-{VERSION}"
