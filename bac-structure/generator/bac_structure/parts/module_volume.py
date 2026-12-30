# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Module Volume: the space a stack of modules may fill between the rails, in 10 mm steps.

A reference body (keep-in), not a part to make. Frame: CubeSat axes, z along the rails; the first module is
centered on z = 0, a rail bolt station, so the volume runs from z = -5 to n x 10 - 5. Joints between modules sit
at the rail slot stations (z = 5 + 10k).

At each corner the volume leaves out the rail section and what the rail puts into the module space: the M3 bolt
tips at the bolt stations, the dowel pins and shims at the joints. The end faces are joints too, so they lose half
a joint. Corner features are written along the corner diagonal, s from the outer corner of the rail (as in
rail.py). A channel at +y and -y stays free along the whole stack.
"""

from __future__ import annotations

import math

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std
from . import rail

NAME = "module-volume"
TITLE = "Module Volume"
VERSION = "v2r1"  # v1: 1.05 mm shim joints (rail v2r1)
SIZES = list(range(10, 101, 10))  # all ten as in v1r1 (Manuel 2026-12-09)
VARIANTS = [f"{n}mm" for n in SIZES]
MATERIAL = "Reference volume, not made"

SQ2 = math.sqrt(2)
R = rail.P

P = {
    "side": 85.0,  # square, between the side panels
    "pitch": R["pitch"],  # module height
    # keep-outs beyond the rail's inner corner face (s_in)
    "bolt_d": 2.529,  # M3 bolt tip at each bolt station (z = 10k) ...
    "bolt_reach": 7.0,  # ... this far out of the rail
    "pin_d": 2.525,  # dowel pin at each joint ...
    "pin_reach": 4.0,  # ... this far out of the rail
    # shims at the joints: a slab as thick as the rail slot
    "joint_t": R["slot_w"],
    "joint_half_w": 5.0,  # across the diagonal
    "joint_reach": 3.8,  # from the slot floor
    # at both ends of the volume: half a joint, full width (the neighbor is unknown)
    "end_reach": 4.0,  # from the slot floor
    # free channel along z at +y and -y, rounded ends
    "channel_y": 38.0,  # center line
    "channel_len": 24.4,
    "channel_w": 2.0,
}


def parse(variant):
    n = variant.removesuffix("mm")
    if not n.isdigit() or int(n) % P["pitch"] or int(n) <= 0:
        raise ValueError(f"module volume {variant!r}: a multiple of {P['pitch']:g} mm, e.g. {', '.join(VARIANTS)}")
    return int(n)


def corner_point(s, z=0.0):
    """point on the +x +y corner diagonal, s from the rail's outer corner (50, 50)"""
    half = std.ENVELOPE_XY / 2
    return V(half - s / SQ2, half - s / SQ2, z)


def diag_slab(s0, s1, half_w, z0, z1):
    """rectangle on the corner diagonal (s0..s1, |u| <= half_w), extruded from z0 to z1"""
    a = V(1, -1, 0) / SQ2
    c0, c1 = corner_point(s0, z0), corner_point(s1, z0)
    pts = [c0 + a * half_w, c1 + a * half_w, c1 - a * half_w, c0 - a * half_w]
    return Part.Face(geom.poly([(q.x, q.y) for q in pts], z0)).extrude(V(0, 0, z1 - z0))


def corner_keepout(z0, z1, p=P):
    """everything left out at the +x +y corner, for a volume from z0 to z1"""
    half = std.ENVELOPE_XY / 2
    face = half - R["w"]  # rail inner faces
    edge = face + R["inner_cut"]  # where the inner corner face meets them
    s_in = (2 * R["w"] - R["inner_cut"]) / SQ2  # rail inner corner face
    far = s_in - 10.0  # well inside the rail
    section = [(face, edge), (edge, face), (half + 1, face), (half + 1, half + 1), (face, half + 1)]
    cuts = [Part.Face(geom.poly(section, z0 - 1)).extrude(V(0, 0, z1 - z0 + 2))]
    end_t = p["joint_t"] / 2
    s_end = R["slot_floor"] + p["end_reach"]
    cuts.append(diag_slab(far, s_end, 20.0, z0 - 1, z0 + end_t))
    cuts.append(diag_slab(far, s_end, 20.0, z1 - end_t, z1 + 1))
    d = V(-1, -1, 0)
    for z in frange(z0 + p["pitch"] / 2, z1, p["pitch"]):  # bolt stations
        cuts.append(geom.bore(corner_point(0, z), d, p["bolt_d"] / 2, far, s_in + p["bolt_reach"]))
    s_joint = R["slot_floor"] + p["joint_reach"]
    for z in frange(z0, z1 + p["pitch"], p["pitch"]):  # joints, end faces included
        cuts.append(geom.bore(corner_point(0, z), d, p["pin_d"] / 2, far, s_in + p["pin_reach"]))
        if z0 < z < z1:
            cuts.append(diag_slab(far, s_joint, p["joint_half_w"], z - p["joint_t"] / 2, z + p["joint_t"] / 2))
    return cuts


def channel(y, z0, z1, p=P):
    r, a = p["channel_w"] / 2, p["channel_len"] / 2 - p["channel_w"] / 2
    ends = [Part.makeCylinder(r, z1 - z0 + 2, V(x, y, z0 - 1)) for x in (-a, a)]
    return Part.makeBox(2 * a, 2 * r, z1 - z0 + 2, V(-a, y - r, z0 - 1)).fuse(ends)


def frange(a, b, step):
    """a, a + step, ... below b"""
    return [a + k * step for k in range(int((b - a) / step - 1e-9) + 1)]


def build(variant, finish: Finish = Finish.NONE, p=P):
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: a reference body has no finish")
    n = parse(variant) // int(p["pitch"])
    z0 = -p["pitch"] / 2
    z1 = z0 + n * p["pitch"]
    h = p["side"] / 2
    vol = Part.makeBox(p["side"], p["side"], z1 - z0, V(-h, -h, z0))
    cuts = corner_keepout(z0, z1, p)
    one = cuts[0].fuse(cuts[1:])
    four = [one.copy().rotate(V(0, 0, 0), V(0, 0, 1), 90 * k) for k in range(4)]
    four += [channel(sy * p["channel_y"], z0, z1, p) for sy in (1, -1)]
    vol = vol.cut(four[0].fuse(four[1:]))
    return geom.solid(vol.removeSplitter(), f"{NAME}-{variant}")


def drawing(variant):
    return None  # reference body


def check(shape, variant, p=P):
    """sanity checks -> list of failures"""
    height = parse(variant)
    bb = shape.optimalBoundingBox(False, False)
    out = []
    if abs(bb.ZLength - height) > 1e-6 or abs(bb.ZMin + p["pitch"] / 2) > 1e-6:
        out.append(f"z {bb.ZMin:.4f}..{bb.ZMax:.4f}, expected {-p['pitch'] / 2:g}..{height - p['pitch'] / 2:g}")
    if abs(bb.XLength - p["side"]) > 1e-6 or abs(bb.YLength - p["side"]) > 1e-6:
        out.append(f"section {bb.XLength:.4f} x {bb.YLength:.4f}, expected {p['side']:g}")
    return out


def docs_url(variant):
    """one release and docs page for all variants: a change to one is made to all"""
    return f"https://bac.page/{NAME}-{VERSION}"
