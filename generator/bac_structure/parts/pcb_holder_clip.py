# SPDX-License-Identifier: CERN-OHL-S-2.0
"""PCB Holder Clip: holds a PCB Holder FDM -selftap on a rail without bolts, for benchtop builds.

A pin goes through the rail's bolt hole into the holder's pilot bore; its cone seats in the holder's lead-in. A C
band round the rail's outer corner ends in two prongs that hook behind the rail's lips. The prongs sit 1 mm too far
in (Manuel 2026-12-20, after the test prints): fitted, the band is opened a little and pulls the head onto the
counterbore floor. To fit or remove: push the head, pull the tabs outward so the prongs clear the lips.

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
VERSION = "v1r1"  # test prints B and C 2026-12-19, C with Manuel's changes 2026-12-20
VARIANTS = ["selftap"]  # needs the lead-in cone of a PCB Holder FDM -selftap
MATERIAL = std.PLA

SQ2 = math.sqrt(2)
R, H = rail.P, holder.P
TA = math.tan(math.radians(H["lead_angle"]))
E = std.ENVELOPE_XY / 2  # the rail's outer faces
LIP = E - R["w"]  # its lip end faces, |x| or y

P = {
    "bed": -1.0,  # print bed below the bolt axis: a flat on the round head
    "top": 3.0,  # 4 tall in all
    # core along the bolt axis
    "head_d": 6.0,  # in the Ø6.2 counterbore, on its floor
    "head_chamfer": 0.4,  # 45 deg on the head's end (Manuel 2026-12-20)
    "body_d": 3.3,  # through the rail's bolt hole
    "pin_d": 2.5,  # into the Ø2.7 pilot bore
    "pin_short": 1.0,  # pin end short of the groove floor
    "pin_chamfer": 0.3,
    # head block behind the head, lofted into it
    "head_w": 3.0,  # block half width
    "block_end": -0.9,  # s where the loft starts, past the block's rounds into the band
    "round_at": 1.0,  # round from here: short of the rail's chamfer face (s = 1.06), so the loft stays 0.1 clear
    # band and prongs
    "apex": -2.5,  # band centre line on the diagonal
    "band": 1.2,  # thickness
    "reach": 1.8,  # prong reach onto the 1.95 lip (first v1r1 print: 1.2, only to the lip edge, Manuel 2026-12-21)
    "prong": 1.2,  # prong thickness
    "play": 0.1,  # prong to the lip end face in the test print ...
    "preload": 1.0,  # ... and moved in by this (Manuel 2026-12-20): bending preload in the band
    "band_clear": 0.9,  # band ends above the rail face
    "tab_w": 1.6,  # pull tab above each prong, round end
    "tab_h": 2.4,
    "pad": 3.2,  # thumb pad beyond the band centre (1.2 in the test print, +2 easier to grab, Manuel 2026-12-20)
    "pad_w": (2.6, 3.2),  # pad half widths, outer and at the band
    "r_in": 0.4,  # profile rounds: inside corners ...
    "r_out": 0.25,  # ... outside corners
}


def axial(p=P):
    """s of the core's steps: counterbore floor, body cone start and end in the lead-in, pin end"""
    sb, r_lead = pc.s_back(H), H["lead_d"] / 2
    c0 = sb + (r_lead - p["body_d"] / 2) / TA  # where the lead-in is as wide as the body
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
    xp = -LIP + p["play"] - p["preload"]
    e = local_pt(xp + p["prong"] / 2, E + p["band_clear"], 0)
    sc = (e.x**2 + e.y**2 - p["apex"] ** 2) / (2 * (e.x - p["apex"]))
    return sc, sc - p["apex"], math.degrees(math.atan2(e.y, e.x - sc))


def profile(p=P):
    """the band, prongs, tabs, pad and head block: one face on the bed, rounded"""
    z = p["bed"]
    sc, rc, a = band_circle(p)
    c = V(sc, 0, z)
    outer = Part.makeCircle(rc + p["band"] / 2, c, V(0, 0, 1), a, 360 - a)
    inner = Part.makeCircle(rc - p["band"] / 2, c, V(0, 0, 1), a, 360 - a)
    ends = [Part.makeLine(outer.Vertexes[i].Point, inner.Vertexes[i].Point) for i in (0, 1)]
    band = Part.Face(Part.Wire(Part.__sortEdges__([outer, inner] + ends)))
    xp = -LIP + p["play"] - p["preload"]  # prong inner face
    xe, ye, yl = xp + p["prong"] / 2, E + p["band_clear"], E - p["reach"]
    prong = poly([local_pt(xp, yl + 0.3, z), local_pt(xp + 0.3, yl, z), local_pt(xp + p["prong"], yl, z),
                  local_pt(xp + p["prong"], ye, z), local_pt(xp, ye, z)])
    tw, th = p["tab_w"] / 2, p["tab_h"]
    tab = poly([local_pt(xe - tw, ye, z), local_pt(xe + tw, ye, z), local_pt(xe + tw, ye + th, z), local_pt(xe - tw, ye + th, z)])
    cap = Part.Face(Part.Wire(Part.makeCircle(tw, local_pt(xe, ye + th, z), V(0, 0, 1))))
    hook = prong.fuse([tab, cap])
    s0, (w0, w1) = p["apex"] - p["pad"], p["pad_w"]
    pad = poly([V(s0, w0, z), V(s0, -w0, z), V(p["apex"], -w1, z), V(p["apex"], w1, z)])
    hw, s1 = p["head_w"], p["block_end"] + 2
    block = poly([V(p["apex"], hw, z), V(s1, hw, z), V(s1, -hw, z), V(p["apex"], -hw, z)])
    slabs = [f.extrude(V(0, 0, 1)) for f in (band, hook, hook.mirror(V(0, 0, 0), V(0, 1, 0)), pad, block)]
    f = min(slabs[0].fuse(slabs[1:]).removeSplitter().Faces, key=lambda x: x.CenterOfMass.z)  # fused as solids
    for d in (p["r_in"], -p["r_in"], -p["r_out"], p["r_out"]):  # round inside corners, then outside corners
        f = biggest(f.makeOffset2D(d, join=0, fill=False, openResult=False, intersection=False))
    w = hw + 0.5  # the block ends square where the loft takes over
    return biggest(f.cut(poly([V(p["block_end"], w, z), V(s1 + 1, w, z), V(s1 + 1, -w, z), V(p["block_end"], -w, z)])))


def section(s, t, p=P):
    """loft section at s: t = 0 the block's square, t = 1 the head's circle, blended along the radius; four edges
    from corner to corner, so the loft has four faces"""
    a, rh = p["head_w"], p["head_d"] / 2

    def pt(th):
        r = (1 - t) * a / max(abs(math.cos(th)), abs(math.sin(th))) + t * rh
        return V(s, r * math.cos(th), r * math.sin(th))

    edges = []
    for k in range(4):
        pts = [pt(math.radians(45 + 90 * k + 90 * i / 12)) for i in range(13)]
        if t == 0:
            edges.append(Part.makeLine(pts[0], pts[-1]))
        elif t == 1:
            edges.append(Part.Arc(pts[0], pts[6], pts[-1]).toShape())
        else:
            bs = Part.BSplineCurve()
            bs.interpolate(pts)
            edges.append(bs.toShape())
    return Part.Wire(edges)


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
    smooth = [t * t * (3 - 2 * t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1)]
    s0, s1 = p["block_end"], p["round_at"]
    loft = Part.makeLoft([section(s0 + (s1 - s0) * t, t, p) for t in smooth], True, False)
    hd, ch, pc_ = p["head_d"], p["head_chamfer"], p["pin_chamfer"]
    core = [
        loft,
        cyl(hd, s1, s_cb - ch),
        cone(hd, hd - 2 * ch, s_cb - ch, s_cb),
        cyl(p["body_d"], s_cb, c0),
        cone(p["body_d"], p["pin_d"], c0, c1),
        cyl(p["pin_d"], c1, s_pin - pc_),
        cone(p["pin_d"], p["pin_d"] - 2 * pc_, s_pin - pc_, s_pin),
    ]
    body = profile(p).extrude(V(0, 0, p["top"] - p["bed"])).fuse(core)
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
    lap = shape.common(r)  # only the prongs, preloaded against the lip end faces
    stray = [s for s in lap.Solids if min(abs(s.CenterOfMass.x + LIP), abs(s.CenterOfMass.y - LIP)) > p["preload"]]
    if len(lap.Solids) != 2 or stray:
        out.append(f"rail overlap {lap.Volume:.3f} mm³ in {len(lap.Solids)} piece(s), not just the two prongs")
    if shape.common(h).Volume > 0.01:
        out.append(f"overlaps the holder by {shape.common(h).Volume:.3f} mm³")
    sc, rc, a = band_circle(p)
    arm = rc * math.radians(180 - a)
    strain = 3 * p["band"] * (p["preload"] - p["play"]) / (2 * arm**2)
    if strain > 0.015:
        out.append(f"band bending strain {strain:.1%} when fitted, PLA takes about 1.5 %")
    return out


def extra_notes(variant):
    return [
        "For a PCB Holder FDM -selftap: the cone seats in its lead-in. The prongs sit 0.9 inside the rail's lip "
        "end faces: fitted, the band is preloaded and pulls the head onto the counterbore floor.",
        "Print flat, as in the 3MF; the flat on the head on the bed.",
    ]


def docs_url(variant):
    return f"https://bac.page/{NAME}-{VERSION}"
