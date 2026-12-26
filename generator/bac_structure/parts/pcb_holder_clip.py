# SPDX-License-Identifier: CERN-OHL-S-2.0
"""PCB Holder Clip: holds a PCB Holder FDM -selftap on a rail without bolts, for benchtop builds.

A pin goes through the rail's bolt hole into the holder's pilot bore, with clearance all round. A C
band round the rail's outer corner ends in two prongs that hook behind the rail's lips. Relaxed, the prongs sit too
far in: fitted, the band is opened a little and pulls the head onto the counterbore floor. Opening the band also lifts
the prongs by 0.6 and leans them outward by 7 deg, so they are longer than the lip and tilted inward: fitted,
they lie flat on the whole lip end. To fit or remove: push the head, pull the
tabs outward so the prongs clear the lips; the ramp on the head block gives a finger something to pull the clip out by.

Frame: as pcb_clamp.py (Xm/Yp corner, local s along the corner diagonal from the rail's outer corner, u across,
z = 0 on a bolt station); ``place`` turns local into the CubeSat frame. Printed flat on the bed at z = Z0.
"""

from __future__ import annotations

import math

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std
from . import pcb_clamp as pc
from . import pcb_holder_fdm as holder
from . import rail
from .pcb_clamp import place  # noqa: F401  local (s, u, z) -> CubeSat frame; drawings use the local frame

NAME = "pcb-holder-clip"
TITLE = "PCB Holder Clip"
VERSION = "v1r1"
VARIANTS = ["selftap"]  # needs the lead-in cone of a PCB Holder FDM -selftap
MATERIAL = std.PLA

SQ2 = math.sqrt(2)
R, H = rail.P, holder.P
TA = math.tan(math.radians(H["lead_angle"]))
E = std.ENVELOPE_XY / 2  # the rail's outer faces
LIP = E - R["w"]  # its lip end faces, |x| or y

P = {
    "bed": -1.0,  # print bed below the bolt axis: a flat on the round head
    "top": 3.0,  # 4 tall in all (6 was too stiff, Manuel 2026-12-26)
    # core along the bolt axis
    "head_d": 6.0,  # in the Ø6.2 counterbore, on its floor
    "head_chamfer": 0.4,  # 45 deg on the head's end (Manuel 2026-12-20)
    "body_d": 3.3,  # through the rail's bolt hole
    "pin_d": 2.4,  # into the Ø2.7 pilot bore, a loose fit when printed (2.5 felt tight, Manuel 2026-12-26)
    "cone_gap": 0.1,  # body cone to the holder's lead-in cone, square to it: the head seats, not the cone
    "pin_short": 1.0,  # pin end short of the groove floor
    "pin_chamfer": 0.3,
    # head block behind the head, lofted into it
    "head_w": 3.0,  # block half width
    "block_end": -1.5,  # s where the loft starts, past the block's rounds into the band
    "round_at": 1.0,  # round from here: short of the rail's chamfer face (s = 1.06), so the loft stays 0.1 clear
    # band and prongs
    "apex": -3.5,  # band centre line on the diagonal: further out makes a longer band, less strain
    "band": 1.6,  # thickness, four 0.4 lines
    "reach": 3.0,  # prong below the rail face, relaxed; about 2.3 fitted, past the 1.95 lip
    "prong": 1.6,  # prong thickness
    "inset": 0.5,  # prong face inside the lip end face, at the rail face: bending preload in the band
    "tilt": 8.0,  # prong and tab lean inward by this, so they stand straight when fitted
    "tip": 0.4,  # chamfer on the prong's inner tip edge, below the lip when fitted
    "band_clear": 0.9,  # band ends above the rail face
    "tab_w": 1.6,  # pull tab above each prong, round end
    "tab_h": 2.4,
    "pad": 3.7,  # pad beyond the band centre, long enough to pull by (Manuel 2026-12-26)
    "pad_w": 2.6,  # pad half width at the outer end; its sides run straight to the block end
    "pad_r": 1.0,  # its outer corners
    "ramp_h": 3.15,  # pull-out ramp on the pad and block: height at the outer end, before its rounds
    "ramp_r": 0.5,  # rounds on its ridge and sides
    "r_in": 0.4,  # profile rounds: inside corners ...
    "r_out": 0.25,  # ... outside corners
}


def axial(p=P):
    """s of the core's steps: counterbore floor, body cone start and end in the lead-in, pin end"""
    sb, r_lead = pc.s_back(H), H["lead_d"] / 2
    c0 = sb + (r_lead - p["body_d"] / 2) / TA  # where the lead-in is as wide as the body ...
    c0 -= p["cone_gap"] / math.sin(math.radians(H["lead_angle"]))  # ... less the gap
    c1 = c0 + (p["body_d"] - p["pin_d"]) / 2 / TA
    return R["bolt_cbore_to"], c0, c1, pc.s_groove(H) - p["pin_short"]


def local_pt(x, y, z):
    """CubeSat XY of the Xm/Yp rail corner -> local (s, u, z)"""
    dx, dy = x + E, y - E  # outer corner at (-E, E)
    return V((dx - dy) / SQ2, (dx + dy) / SQ2, z)


def poly(pts):
    return Part.Face(Part.makePolygon(list(pts) + [pts[0]]))


def biggest(shape):
    return max(shape.Faces, key=lambda f: f.Area)


def band_circle(p=P):
    """(centre s, radius, end angle in degrees) of the band's centre line: through the apex and over both prongs"""
    xp = -LIP - p["inset"]
    e = local_pt(xp + p["prong"] / 2, E + p["band_clear"], 0)
    sc = (e.x**2 + e.y**2 - p["apex"] ** 2) / (2 * (e.x - p["apex"]))
    return sc, sc - p["apex"], math.degrees(math.atan2(e.y, e.x - sc))


def _outer_corners(shape, s0):
    """upright edges at the pad's outer end"""
    at_end = [e for e in shape.Edges if all(abs(v.X - s0) < 1e-6 for v in e.Vertexes)]
    return [e for e in at_end if abs(e.Vertexes[0].Z - e.Vertexes[-1].Z) > 0.5]


def profile(p=P):
    """the band, prongs, tabs, pad and head block: one face on the bed, rounded"""
    z = p["bed"]
    sc, rc, a = band_circle(p)
    c = V(sc, 0, z)
    outer = Part.makeCircle(rc + p["band"] / 2, c, V(0, 0, 1), a, 360 - a)
    inner = Part.makeCircle(rc - p["band"] / 2, c, V(0, 0, 1), a, 360 - a)
    ends = [Part.makeLine(outer.Vertexes[i].Point, inner.Vertexes[i].Point) for i in (0, 1)]
    band = Part.Face(Part.Wire(Part.__sortEdges__([outer, inner] + ends)))
    xp = -LIP - p["inset"]  # prong inner face at the rail face, before the tilt
    xe, ye, yl = xp + p["prong"] / 2, E + p["band_clear"], E - p["reach"]
    prong = poly([local_pt(xp, yl + p["tip"], z), local_pt(xp + p["tip"], yl, z), local_pt(xp + p["prong"], yl, z),
                  local_pt(xp + p["prong"], ye, z), local_pt(xp, ye, z)])
    tw, th = p["tab_w"] / 2, p["tab_h"]
    tab = [(xe - tw, ye), (xe + tw, ye), (xe + tw, ye + th), (xe - tw, ye + th)]
    tab = poly([local_pt(x, y, z) for x, y in tab])
    cap = Part.Face(Part.Wire(Part.makeCircle(tw, local_pt(xe, ye + th, z), V(0, 0, 1))))
    hook = [prong, tab, cap]
    for g in hook:
        g.rotate(local_pt(xp, E, z), V(0, 0, 1), -p["tilt"])
    hook = hook[0].fuse(hook[1:])
    s0, s1 = p["apex"] - p["pad"], p["block_end"] + 1
    w0, w1 = half_width(s0, p), half_width(s1, p)
    pad = poly([V(s0, w0, z), V(s0, -w0, z), V(s1, -w1, z), V(s1, w1, z)])
    slabs = [f.extrude(V(0, 0, 1)) for f in (band, hook, hook.mirror(V(0, 0, 0), V(0, 1, 0)), pad)]
    f = min(slabs[0].fuse(slabs[1:]).removeSplitter().Faces, key=lambda x: x.CenterOfMass.z)  # fused as solids
    for d in (p["r_in"], -p["r_in"], -p["r_out"], p["r_out"]):  # round inside corners, then outside corners
        f = biggest(f.makeOffset2D(d, join=0, fill=False, openResult=False, intersection=False))
    w = p["head_w"] + 0.5  # the block ends square where the loft takes over
    f = biggest(f.cut(poly([V(p["block_end"], w, z), V(s1 + 1, w, z), V(s1 + 1, -w, z), V(p["block_end"], -w, z)])))
    sp = s0 + p["pad_r"] + 0.4  # the pad's outer end comes from ramp(), corners and all
    return biggest(f.cut(poly([V(s0 - 1, 9, z), V(sp, 9, z), V(sp, -9, z), V(s0 - 1, -9, z)])))


def half_width(s, p=P):
    """of the pad and block at s: straight from the pad's outer end to the loft"""
    s0, s1 = p["apex"] - p["pad"], p["block_end"]
    return p["pad_w"] + (p["head_w"] - p["pad_w"]) * (s - s0) / (s1 - s0)


def ramp_top(s, p=P):
    """height of the ramp: a straight slope down to the loft, then a parabola that runs out level at the round head"""
    s0, sb, s1 = p["apex"] - p["pad"], p["block_end"], p["round_at"]
    slope = p["ramp_h"] / ((s1 - sb) / 2 + sb - s0)
    return p["top"] + (slope * ((s1 - sb) / 2 + sb - s) if s < sb else slope * (s1 - s) ** 2 / (2 * (s1 - sb)))


def ramp(p=P):
    """pull-out ramp: the pad and block with the sloped top, rounded; below the bed too, as the head (cut later)"""
    s0, s1, z0 = p["apex"] - p["pad"], p["block_end"], -p["head_d"] / 2
    w0, w1 = half_width(s0, p), half_width(s1, p)
    plan = poly([V(s0, w0, z0), V(s0, -w0, z0), V(s1, -w1, z0), V(s1, w1, z0)]).extrude(V(0, 0, 20))
    z1, z2 = ramp_top(s0, p), ramp_top(s1, p)
    side = poly([V(s0, -9, z0), V(s0, -9, z1), V(s1, -9, z2), V(s1, -9, z0)]).extrude(V(0, 18, 0))
    w = plan.common(side).removeSplitter()
    w = w.makeFillet(p["pad_r"], _outer_corners(w, s0))
    top = [f for f in w.Faces if 0.5 < f.normalAt(0, 0).z < 0.999]
    edges = [e for e in max(top, key=lambda f: f.Area).Edges if not all(abs(v.X - s1) < 1e-6 for v in e.Vertexes)]
    return geom.fillet(w, p["ramp_r"], edges, "ramp rounds")


def loft(block, p=P):
    """from the ramp's end face to the round head: the end face's outline follows the ramp's top and sides on and blends
    along the radius into the circle; one face per edge, tangent to the ramp and to the head"""
    s0, s1, rh = p["block_end"], p["round_at"], p["head_d"] / 2
    end = [f for f in block.Faces if all(abs(v.X - s0) < 1e-6 for v in f.Vertexes)][0]
    outline = [e.discretize(7) for e in Part.__sortEdges__(end.OuterWire.Edges)]
    for k, q in enumerate(outline):  # all the same way round
        following = outline[(k + 1) % len(outline)]
        if min(math.dist(q[-1], following[0]), math.dist(q[-1], following[-1])) > 1e-6:
            outline[k] = q[::-1]
    wires = []
    for i in range(7):
        x = i / 6
        s, t = s0 + (s1 - s0) * x, x * x * (3 - 2 * x)
        dw, dz = half_width(s, p) - half_width(s0, p), ramp_top(s, p) - ramp_top(s0, p)

        def pt(v):
            q = V(0, v.y + math.copysign(dw, v.y) * min(1, abs(v.y)), v.z + (dz if v.z > 0 else 0) * min(1, abs(v.z)))
            q = q * (1 - t) + q * (t * rh / q.Length)
            return V(s, q.y, q.z)

        edges = []
        for q in outline:
            pts = [pt(v) for v in q]
            if i == 6:
                edges.append(Part.Arc(pts[0], pts[3], pts[-1]).toShape())
            else:
                bs = Part.BSplineCurve()
                bs.interpolate(pts)
                edges.append(bs.toShape())
        wires.append(Part.Wire(edges))
    return Part.makeLoft(wires, True, False)


def _turned(shape):
    """seam of a turned face to the bed, where it is cut away"""
    shape.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    return shape


def cyl(d, s0, s1):
    return _turned(Part.makeCylinder(d / 2, s1 - s0, V(s0, 0, 0), V(1, 0, 0)))


def cone(d0, d1, s0, s1):
    return _turned(Part.makeCone(d0 / 2, d1 / 2, s1 - s0, V(s0, 0, 0), V(1, 0, 0)))


def clip(p=P):
    """the clip in its local frame"""
    s_cb, c0, c1, s_pin = axial(p)
    s1, block = p["round_at"], ramp(p)
    hd, ch, pc_ = p["head_d"], p["head_chamfer"], p["pin_chamfer"]
    core = [
        block,
        loft(block, p),
        cyl(hd, s1, s_cb - ch),
        cone(hd, hd - 2 * ch, s_cb - ch, s_cb),
        cyl(p["body_d"], s_cb, c0),
        cone(p["body_d"], p["pin_d"], c0, c1),
        cyl(p["pin_d"], c1, s_pin - pc_),
        cone(p["pin_d"], p["pin_d"] - 2 * pc_, s_pin - pc_, s_pin),
    ]
    body = profile(p).extrude(V(0, 0, p["top"] - p["bed"])).fuse(core, 1e-4)
    body = body.cut(Part.makeBox(60, 60, 10, V(-20, -30, p["bed"] - 10)))  # the bed
    return body.removeSplitter()


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: a printed part has no finish")
    return geom.solid(place(clip(p)), f"{NAME}-{variant}")


def check(shape, variant, p=P):
    """fit on a 1U rail with a 30mm-selftap holder at the z = 0 bolt station -> list of failures"""
    out = []
    r = rail.build("1U-chamfer")
    h = holder.build("30mm-selftap")
    core = shape.common(place(Part.makeBox(R["bolt_cbore_to"] - 0.3 + 1, 9, 8, V(-1, -4.5, -3))))  # up to the floor
    d = core.distToShape(r)[0]
    if d < 0.1 - 1e-3:
        out.append(f"head {d:.3f} from the rail, needs 0.1")
    lean = p["inset"] + p["reach"] * math.tan(math.radians(p["tilt"]))  # relaxed prong tip inside the lip end face
    lap = shape.common(r)  # only the prongs, preloaded against the lip end faces
    stray = [s for s in lap.Solids if min(abs(s.CenterOfMass.x + LIP), abs(s.CenterOfMass.y - LIP)) > lean]
    if len(lap.Solids) != 2 or stray:
        out.append(f"rail overlap {lap.Volume:.3f} mm³ in {len(lap.Solids)} piece(s), not just the two prongs")
    if shape.common(h).Volume > 0.01:
        out.append(f"overlaps the holder by {shape.common(h).Volume:.3f} mm³")
    sc, rc, a = band_circle(p)
    arm = rc * math.radians(180 - a)
    opened = p["inset"] + R["channel_at"] / 2 * math.tan(math.radians(p["tilt"]))  # at mid lip
    strain = 3 * p["band"] * opened / (2 * arm**2)
    if strain > 0.015:
        out.append(f"band bending strain {strain:.1%} when fitted, PLA takes about 1.5 %")
    return out


def extra_notes(variant):
    return [
        "For a PCB Holder FDM -selftap: the pin fits its pilot bore with clearance. Relaxed, the prongs lean inward, "
        "inside the rail's lip end faces: fitted, the band is preloaded and pulls the head onto the counterbore floor.",
        "Print flat, as in the 3MF; the flat on the head on the bed.",
    ]


def docs_url(variant):
    return f"https://bac.page/{NAME}-{VERSION}"
