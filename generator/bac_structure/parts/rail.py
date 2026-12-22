# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Rails: 1U, 1.5U, 2U, 3U and 4U, each with a chamfered or a filleted outer edge.

Frame: the rail stands in the CubeSat frame at the Xm/Yp corner, x from -50 to -37.5, y from 37.5 to 50, z along
the rail from its center. The section is written in rail coordinates: a from the Xm outer face inward, b from the
Yp outer face inward (0 to 12.5), so x = a - 50 and y = 50 - b. "Diagonal" means along a = b, with s the distance
from the outer corner point; u runs across the diagonal, (a - b) / sqrt(2).

All values in P are finished (anodized) sizes; ``finish`` turns them into machining sizes.
"""

from __future__ import annotations

import math

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std

NAME = "rail"
TITLE = "Rail"
VERSION = "v3r1"  # next release after v2r1 (slot 1.5 mm, 9 mm dowel holes, end tap drill 2.5 at a set depth)
RENDER_VARIANT, RENDER_STAGE = "2U-chamfer", "dev"  # release render: 2U, clear anodized (Manuel 2026-12-10)
SIZES = list(std.RAIL_LENGTH)
EDGES = ["chamfer", "fillet"]
VARIANTS = [f"{s}-{e}" for s in SIZES for e in EDGES]
PRINTS = ["1U-chamfer", "1.5U-chamfer", "2U-chamfer", "3U-chamfer"]  # also as print files; 4U is too long for the X2D
ANODISE = {"dev": "II-clear", "flight": "III-black"}  # CDS 14.1 2.2.13: hard anodise against the deployer
# release.py DFM findings accepted: {text fragment: reason}
DFM_ACCEPTED = {
    "8 sharp inside edge(s)": "switch pocket side walls into the end walls; 102 rails made with this pocket, no "
    "issues (Manuel 2026-12-08)",
}

SQ2 = math.sqrt(2)

P = {
    # section
    "w": 12.5,  # square section
    "edge_fillet_r": 1.5,  # outer longitudinal edge, fillet variant (CDS: R >= 1)
    "edge_chamfer": 1.5,  # outer longitudinal edge, chamfer variant, 45 deg
    "channel_at": 1.95,  # channel in both inner faces: starts this far from the outer face
    "channel_w": 5.1,
    "channel_d": 2.5,
    "inner_cut": 3.5,  # inner corner, 45 deg (12.5 -> 9.0)
    # stations: bolt holes at z = 10k, slot + dowel hole at z = 5 + 10k
    "pitch": 10.0,
    "station_end_min": 22.0,  # a station is kept if its center is at least this far from the end face
    "bolt_d": std.M3_CLEARANCE,  # diagonal M3 clearance hole
    "bolt_cbore_d": 6.2,  # counterbore from the outer corner ...
    "bolt_cbore_to": 7.5,  # ... to this s
    "slot_w": 1.55,  # for 1.5 mm shims
    "slot_floor": 12.056,  # s of the slot floor (the channel floor line)
    "slot_blend_r": 1.0,  # rounds where the slot walls meet the dowel hole
    "dowel_d": std.DOWEL_2_5,
    "dowel_depth": 9.0,  # from the slot floor
    # ends
    "end_block": 7.175,  # end face to switch pocket
    "pocket_len": 12.65,
    "pocket_wall": 1.03,  # wall left to the outer faces
    "pocket_w": 7.708,  # across the diagonal (|a - b| <= 5.45)
    "pocket_floor": 2.685,  # s of the pocket floor
    "pocket_tool_r": 1.0,  # corner radius of the pocket ends
    "plunger_d": 3.4,  # deployment switch plunger bore, end face into the pocket
    "plunger_at": 4.25,  # a = b of its axis
    "end_tap_z": 3.5,  # M3 tapped hole on the diagonal, this far from each end face (tapped in v2r1 too: Ø2.529 tap
    # drill into the plunger bore, thread not modelled; Manuel 2026-12-09)
    "end_tap_d": std.M3_TAP_DRILL,
    "end_tap_depth": 8.0,  # from the inner face; breaks into the plunger bore
    "end_thread_depth": 7.0,  # from the inner face, 1 short of the plunger bore as on v2r1 (Manuel 2026-12-09)
    # marks and edges
    "center_mark_w": 1.5,  # groove across the inner face at z = 0
    "center_mark_d": 0.2,
    "end_chamfer": 0.5,  # end face edges; every other edge: order note "break sharp edges 0.1–0.3"
}


def parse(variant):
    size, _, edge = variant.rpartition("-")
    if size not in std.RAIL_LENGTH or edge not in EDGES:
        raise ValueError(f"rail variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    return size, edge


# ---------------- rail coordinates -> CubeSat frame ----------------
def pt(a, b, z=0.0):
    return V(a - 50.0, 50.0 - b, z)


def vec(da, db, dz=0.0):
    return V(da, -db, dz)


DIAG = vec(1, 1).normalize()  # along s
ACROSS = vec(1, -1).normalize()  # along u
Z = V(0, 0, 1)


def box(a0, a1, b0, b1, z0, z1):
    return Part.makeBox(a1 - a0, b1 - b0, z1 - z0, pt(a0, b1, z0))


def plane_cut(k, side):
    """half space beyond the plane a + b = k; side = +1 towards the inner corner, -1 towards the outer corner"""
    return geom.halfspace(pt(k / 2, k / 2), vec(side, side))


def diag_prism(profile_uz, z0, s0, s1):
    """closed (u, z) outline at station z0, extruded along the diagonal from s0 to s1"""
    edges = []
    for item in profile_uz:
        q = [pt(0, 0, z0) + DIAG * s0 + ACROSS * u + Z * z for u, z in item[1:]]
        edges.append(Part.LineSegment(*q).toShape() if item[0] == "L" else Part.Arc(*q).toShape())
    return Part.Face(Part.Wire(edges)).extrude(DIAG * (s1 - s0))


def rounded_rect_uz(u0, u1, z0, z1, r):
    """(u, z) outline of a rectangle with corner radius r, for diag_prism"""
    c = r * (1 - 1 / SQ2)
    return [
        ("L", (u0 + r, z0), (u1 - r, z0)),
        ("A", (u1 - r, z0), (u1 - c, z0 + c), (u1, z0 + r)),
        ("L", (u1, z0 + r), (u1, z1 - r)),
        ("A", (u1, z1 - r), (u1 - c, z1 - c), (u1 - r, z1)),
        ("L", (u1 - r, z1), (u0 + r, z1)),
        ("A", (u0 + r, z1), (u0 + c, z1 - c), (u0, z1 - r)),
        ("L", (u0, z1 - r), (u0, z0 + r)),
        ("A", (u0, z0 + r), (u0 + c, z0 + c), (u0 + r, z0)),
    ]


def slot_profile_uz(hs, R, r, U):
    """(u, z) outline of the shim slot (half width hs, out to |u| = U) joined to the dowel hole (radius R) by
    rounds of radius r on both walls"""
    uc = math.sqrt((R + r) ** 2 - (hs + r) ** 2)

    def blend(sx, sz):
        """round at (sx * uc, sz * (hs + r)): wall tangent point, middle point, tangent point on the hole"""
        cu, cz = sx * uc, sz * (hs + r)
        t = (cu * R / (R + r), cz * R / (R + r))
        a0 = math.atan2(-sz, 0.0)  # towards the wall
        a1 = math.atan2(t[1] - cz, t[0] - cu)
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        am = a0 + da / 2
        return (cu, sz * hs), (cu + r * math.cos(am), cz + r * math.sin(am)), t

    wr_lo, mr_lo, tr_lo = blend(1, -1)
    wl_lo, ml_lo, tl_lo = blend(-1, -1)
    wl_hi, ml_hi, tl_hi = blend(-1, 1)
    wr_hi, mr_hi, tr_hi = blend(1, 1)
    return [
        ("L", (U, -hs), wr_lo),
        ("A", wr_lo, mr_lo, tr_lo),
        ("A", tr_lo, (0.0, -R), tl_lo),
        ("A", tl_lo, ml_lo, wl_lo),
        ("L", wl_lo, (-U, -hs)),
        ("L", (-U, -hs), (-U, hs)),
        ("L", (-U, hs), wl_hi),
        ("A", wl_hi, ml_hi, tl_hi),
        ("A", tl_hi, (0.0, R), tr_hi),
        ("A", tr_hi, mr_hi, wr_hi),
        ("L", wr_hi, (U, hs)),
        ("L", (U, hs), (U, -hs)),
    ]


def stations(length, p=P):
    """(bolt z list, slot z list) of the stations kept on a rail of this length"""
    zmax = length / 2 - p["station_end_min"] + 1e-9
    n = int(length / p["pitch"]) + 1
    bolts = [k * p["pitch"] for k in range(-n, n + 1) if abs(k * p["pitch"]) <= zmax]
    slots = [(k + 0.5) * p["pitch"] for k in range(-n, n) if abs((k + 0.5) * p["pitch"]) <= zmax]
    return bolts, slots


def build(variant, finish: Finish = Finish.NONE, p=P):
    size, edge = parse(variant)
    f = finish
    g = f.g
    length = std.RAIL_LENGTH[size]
    h = length / 2
    hm = f.face(h, -1)  # end faces
    w = p["w"]
    name = f"rail-{variant}"

    # ---- prismatic section ----
    lo, hi = f.face(0.0, +1), f.face(w, -1)  # outer and inner faces
    rail = box(lo, hi, lo, hi, -hm, hm)
    if edge == "chamfer":
        rail = rail.cut(plane_cut(p["edge_chamfer"] + SQ2 * g, -1))
    else:
        r = p["edge_fillet_r"]
        corner = box(lo - 1, r, lo - 1, r, -hm - 1, hm + 1)
        corner = corner.cut(Part.makeCylinder(f.convex(r), length + 4, pt(r, r, -h - 2), Z))
        rail = rail.cut(corner)
    c0 = f.face(p["channel_at"], -1)
    c1 = f.face(p["channel_at"] + p["channel_w"], +1)
    cf = f.face(w - p["channel_d"], -1)
    rail = rail.cut(box(cf, w + 1, c0, c1, -h - 1, h + 1)).cut(box(c0, c1, cf, w + 1, -h - 1, h + 1))
    rail = rail.cut(plane_cut(2 * w - p["inner_cut"] - SQ2 * g, +1))
    rail = geom.solid(rail.removeSplitter(), name + " section")
    ends = [e for e in rail.Edges if any(all(abs(v.Point.z - zf) < 1e-6 for v in e.Vertexes) for zf in (hm, -hm))]
    rail = geom.chamfer(rail, f.chamfer(p["end_chamfer"]), ends, name + " end")

    cuts = []
    s_far = 2 * w  # beyond the inner corner
    bolts, slots = stations(length, p)
    for z in bolts:
        floor = f.face(p["bolt_cbore_to"], +1)
        cuts.append(geom.bore(pt(0, 0, z), DIAG, f.cut(p["bolt_d"]) / 2, floor - 0.01, s_far))
        cuts.append(geom.bore(pt(0, 0, z), DIAG, f.cut(p["bolt_cbore_d"]) / 2, -2.0, floor))
    hs, R = f.cut(p["slot_w"]) / 2, f.cut(p["dowel_d"]) / 2
    slot_floor = f.face(p["slot_floor"], -1)
    dowel_bottom = f.face(p["slot_floor"] - p["dowel_depth"], -1)
    for z in slots:
        profile = slot_profile_uz(hs, R, f.convex(p["slot_blend_r"]), 2 * w)
        cuts.append(diag_prism(profile, z, slot_floor, s_far))
        cuts.append(geom.bore(pt(0, 0, z), DIAG, R, dowel_bottom, slot_floor + 0.01))

    wall = f.face(p["pocket_wall"], -1)
    uw = f.cut(p["pocket_w"]) / 2
    for sign in (1, -1):
        z_in = f.face(h - p["end_block"] - p["pocket_len"], -1)  # pocket end towards the rail center
        z_out = f.face(h - p["end_block"], +1)  # pocket end towards the end face
        pocket = diag_prism(
            rounded_rect_uz(-uw, uw, z_in, z_out, f.concave(p["pocket_tool_r"])),
            0.0,
            f.face(p["pocket_floor"], -1),
            s_far,
        )
        pocket = pocket.common(box(wall, s_far, wall, s_far, -h - 1, h + 1))
        # the pocket sides pass through the outer edges of the lips between channel and inner corner; without
        # these cuts the end rounds leave slivers of lip standing at the pocket ends
        lips = [box(c1 - 1, s_far, cf, s_far, z_in, z_out), box(cf, s_far, c1 - 1, s_far, z_in, z_out)]
        bore_ = Part.makeCylinder(
            f.cut(p["plunger_d"]) / 2, p["end_block"] + 2, pt(p["plunger_at"], p["plunger_at"], z_out - 1), Z
        )
        tap_s = (2 * w - p["inner_cut"]) / SQ2 - p["end_tap_depth"]
        tap = geom.bore(pt(0, 0, h - p["end_tap_z"]), DIAG, p["end_tap_d"] / 2, tap_s, s_far)  # tap drill: no offset
        for c in (pocket, *lips, bore_, tap):
            if sign < 0:
                c = c.mirror(V(0, 0, 0), Z)
            cuts.append(c)

    mark_floor = f.face((2 * w - p["inner_cut"]) / SQ2 - p["center_mark_d"], -1)
    mw = f.cut(p["center_mark_w"]) / 2
    cuts.append(diag_prism(rect_uz(-w, w, -mw, mw), 0.0, mark_floor, s_far))

    rail = rail.cut(cuts).removeSplitter()
    return geom.solid(rail, name)


def rect_uz(u0, u1, z0, z1):
    return [
        ("L", (u0, z0), (u1, z0)),
        ("L", (u1, z0), (u1, z1)),
        ("L", (u1, z1), (u0, z1)),
        ("L", (u0, z1), (u0, z0)),
    ]


def check(shape, variant, p=P):
    """CDS and sanity checks on the finished (Finish.NONE) geometry -> list of failures"""
    size, edge = parse(variant)
    length = std.RAIL_LENGTH[size]
    bb = shape.optimalBoundingBox(False, False)  # exact, ignoring any mesh
    out = []
    if abs(bb.ZLength - length) > 1e-6:
        out.append(f"length {bb.ZLength:.4f}, table {length}")
    if abs(bb.XLength - p["w"]) > 1e-6 or abs(bb.YLength - p["w"]) > 1e-6:
        out.append(f"section {bb.XLength:.4f} x {bb.YLength:.4f}, expected {p['w']}")
    if edge == "fillet" and p["edge_fillet_r"] < std.RAIL_EDGE_R_MIN:
        out.append(f"edge radius {p['edge_fillet_r']} < CDS minimum {std.RAIL_EDGE_R_MIN}")
    edge_w = p["edge_chamfer"] if edge == "chamfer" else p["edge_fillet_r"]
    if p["w"] - edge_w < std.RAIL_CONTACT_MIN:
        out.append(f"outer face {p['w'] - edge_w} wide, CDS minimum {std.RAIL_CONTACT_MIN}")
    return out


def docs_url(variant):
    """one release and docs page for all sizes and edges: a change to one is made to all"""
    return f"https://bac.page/{NAME}-{VERSION}"


def drawing(variant):
    """views for tools/drawing.py: three long faces across the sheet (scale by length), the end at 4:1 below,
    length +-tolerance"""
    from FreeCAD import Vector as V

    s = next(k for k in (2.0, 1.5, 1.0, 0.75, 0.5) if std.RAIL_LENGTH[parse(variant)[0]] * k <= 370)
    z = V(0, 0, 1)
    long = dict(xdir=z, x=210, scale=s, dims=[(0, 1)], tol=True)  # length +-tol
    return {
        "scale": s,
        "tol": std.RAIL_LENGTH_TOL,
        "views": [
            dict(long, name="Outer", dir=V(-1, 0, 0), y=258, label="outer face"),
            dict(long, name="Inner", dir=V(1, 0, 0), y=209, label="inner face"),
            dict(long, name="Diag", dir=V(1, -1, 0), y=157, label="inner corner"),
            dict(name="End", dir=z, xdir=V(1, 0, 0), x=210, y=92, scale=4.0, label="end 4:1", dims=[(0, 1), (1, -1)]),
        ],
    }


def notes(variant, finish_name, p=P):
    """drawing notes for a CNC order (finish_name: dev | flight)"""
    size, _edge = parse(variant)
    surface = std.ANODISE[ANODISE[finish_name]][1].split(";")[0]
    return [
        "NOTES",
        "1. All sizes are finished sizes, after anodizing. Machine from the matching -dev or -flight STEP.",
        f"2. Rail length {std.RAIL_LENGTH[size]:g} ±{std.RAIL_LENGTH_TOL:g} (CDS 14.1).",
        f"3. Shim slots {p['slot_w']:g} +0.05/0 wide.",
        f"4. Dowel holes Ø{p['dowel_d']:g} ±0.005, {p['dowel_depth']:g} deep: ISO 2338 Ø2.5 dowels, light press fit.",
        f"5. End holes M3-6H, thread depth {p['end_thread_depth']:g} from the inner face, short of the plunger bore.",
        "6. Rail faces in contact with the deployer: Ra ≤ 1.6 µm (CDS 14.1); other faces Ra ≤ 3.2 µm.",
        f"7. {surface} after machining. Break sharp edges 0.1–0.3.",
    ]
