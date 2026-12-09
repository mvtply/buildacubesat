# SPDX-License-Identifier: CERN-OHL-S-2.0
"""bac Deployment Switch Pocket Nut Insert M3 FDM: holds an M3 nut in a rail end pocket without a switch.

A bolt from outside passes the rail's plunger bore and the insert and threads into the nut at the insert's inner
end: the nut pulls the insert against the inside of the end block, so it never clamps on the rail (no marks). The
nut sits with a flat parallel to the pocket floor, its slot open towards the floor. Every size comes from the
rail's pocket parameters, with an FDM clearance all round.

Frame: as the rail (Xm/Yp corner, rail coordinates a, b, s, u as in rail.py), at the +z end of a 1U rail, end face
z = 56.75. Printed standing on its z_out face, nut slot up.

Bolt length: fixture + end block + insert to the nut + nut, e.g. M3 x 30 for the handling fixture (11.5 under the head).
"""

from __future__ import annotations

import math

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std
from . import rail
from .pcb_clamp import place  # noqa: F401  local (s, u, z) -> CubeSat frame; drawings use the local frame

NAME = "deployment-switch-pocket-nut-insert"
TITLE = "Switch Pocket Nut Insert"
VERSION = "v1r2"  # after the v1r1 test print: nut slot at the inner end, 1 mm deeper (Manuel 2026-12-03)
VARIANTS = ["m3-fdm"]
MATERIAL = std.PLA

SQ2 = math.sqrt(2)
R = rail.P
Z_END = std.RAIL_LENGTH["1U"] / 2

P = {
    "clearance": 0.15,  # FDM, per side to the pocket
    "nut_af": 5.5,  # ISO 4032 M3, max sizes
    "nut_m": 2.4,
    "slot_af": 5.7,  # nut slot
    "slot_d": 3.6,  # nut 1.2 inside the inner end: wiggle room (Manuel 2026-12-03)
    "bolt_bore_d": 3.4,  # bolt runout, through
    "end_chamfer": 0.9,  # both z faces, 45 deg: clears the pocket's tool radius at the sides (check)
}


def to_xy(u, s):
    """rail diagonal coordinates -> CubeSat x, y"""
    return rail.pt((s + u) / SQ2, (s - u) / SQ2)


def section(p=P):
    """(u, s) corners of the insert section: pocket walls, floor and sides moved in by the clearance; the inner
    end lies where the sides meet the channel floors, so the insert stays inside the rail section"""
    c = p["clearance"]
    wall = (R["pocket_wall"] + c) * SQ2  # a = const or b = const, as s -+ u
    floor = R["pocket_floor"] + c
    side = R["pocket_w"] / 2 - c
    end = (R["w"] - R["channel_d"]) * SQ2 - side
    corner = wall + side  # s where the walls meet the sides
    edge = floor - wall  # |u| where the walls meet the floor
    if not 0 < edge < side or not floor < corner < end:
        raise geom.BuildError(f"{NAME}: pocket parameters give no valid section")
    return [(edge, floor), (side, corner), (side, end), (-side, end), (-side, corner), (-edge, floor)]


def z_range(p=P):
    z_out = Z_END - R["end_block"]
    return z_out - R["pocket_len"] + p["clearance"], z_out - p["clearance"]


def hexagon(af, center, z0, z1):
    """hexagonal prism with flats facing +-s (one parallel to the pocket floor)"""
    r = af / math.sqrt(3)
    pts = []
    for k in range(6):
        ang = math.radians(30 + 60 * k)
        pts.append(center + rail.DIAG * (r * math.cos(ang)) + rail.ACROSS * (r * math.sin(ang)))
    return Part.Face(geom.poly([(q.x, q.y) for q in pts], z0)).extrude(V(0, 0, z1 - z0))


def axis():
    return rail.pt(R["plunger_at"], R["plunger_at"])


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: a printed part has no finish")
    z0, z1 = z_range(p)
    pts = [to_xy(u, s) for u, s in section(p)]
    body = Part.Face(geom.poly([(q.x, q.y) for q in pts], z0)).extrude(V(0, 0, z1 - z0))
    ends = [e for e in body.Edges if all(abs(v.Point.z - z0) < 1e-6 for v in e.Vertexes)]
    ends += [e for e in body.Edges if all(abs(v.Point.z - z1) < 1e-6 for v in e.Vertexes)]
    body = geom.chamfer(body, p["end_chamfer"], ends, NAME)

    zs = z0 + p["slot_d"]  # nut bearing face
    cuts = [hexagon(p["slot_af"], axis(), z0 - 1, zs)]
    # behind the nut axis the slot would leave slivers against the walls and floor: open it there, the rail
    # walls and floor trap the nut
    s_axis = (axis() - rail.pt(0, 0, 0)).dot(rail.DIAG)
    out = geom.halfspace(rail.pt(0, 0, 0) + rail.DIAG * s_axis, -rail.DIAG)
    cuts.append(out.common(Part.makeBox(40, 40, zs - z0 + 1, V(-60, 30, z0 - 1))))
    cuts.append(Part.makeCylinder(p["bolt_bore_d"] / 2, z1 - z0 + 2, axis() + V(0, 0, z0 - 1)))
    body = body.cut(cuts).removeSplitter()
    return geom.solid(body, f"{NAME}-{variant}")


def nut(p=P, gap=0.0):
    """the nut on the slot floor (or gap below it)"""
    zs = z_range(p)[0] + p["slot_d"] - gap
    return hexagon(p["nut_af"], axis(), zs - p["nut_m"], zs)


def check(shape, variant, p=P):
    """fit in the 1U rail end -> list of failures"""
    out = []
    r = rail.build("1U-chamfer")
    # measure the nut's side clearance 0.2 below its seat
    for name, part, need in (("insert", shape, p["clearance"]), ("nut", nut(p, 0.2), 0.1)):
        d = part.distToShape(r)[0]
        if d < need - 1e-6:
            out.append(f"{name} {d:.3f} from the rail, needs {need:g}")
    if shape.common(nut(p)).Volume > 1e-6:
        out.append("nut does not fit the slot")
    # a 45 deg chamfer keeps the clearance to the pocket's tool radius if its legs reach the radius' tangent points
    r_in = R["pocket_tool_r"] - p["clearance"]
    if p["end_chamfer"] < r_in - 1e-9:
        out.append(f"end chamfer {p['end_chamfer']} < {r_in:.3f} needed at the pocket radius")
    return out


def docs_url(variant):
    return f"https://bac.page/pocket-nut-insert-{VERSION}"  # short tag (bac.page 24 characters)
