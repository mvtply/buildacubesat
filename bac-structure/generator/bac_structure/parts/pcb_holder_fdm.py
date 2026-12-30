# SPDX-License-Identifier: CERN-OHL-S-2.0
"""PCB Holder FDM: the PCB clamp as one printed piece, 10 to 100 mm tall.

The outline of the Fixed Jaw, closed between the arms. A rail bolt at each bolt station goes into a nut pocket
open to the front; PCB grooves every half pitch run across the full width. No dowels and no shim slots.

-selftap (Manuel 2026-12-16, for builders who don't want to fiddle with nuts): no nut pocket; the rail bolt cuts its
own thread in a plain pilot bore right through from the back face to the front, with a wide lead-in cone at the back
and a small chamfer at the front. Same M3 x 14 rail bolts: the tip stops 1.13 short of the groove floor and has
4.5 of thread.

Frame: as pcb_clamp.py (Xm/Yp corner, local x = s, y = u, z); the holder starts at the joint z = -15 and runs up
in whole pitches less the joint gap.
"""

from __future__ import annotations

import math

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std
from . import pcb_clamp as pc

NAME = "pcb-holder-fdm"
TITLE = "PCB Holder FDM"
VERSION = "v2r2"  # v2r2: adds -selftap, -nut names, 2.75 grooves; v1r1: 1.05 mm joints, 10 mm off the bolt stations
RENDER_VARIANT = "30mm-nut"  # release render, as the PCB Clamp 30mm (Manuel 2026-12-10)
SIZES = list(range(10, 101, 10))  # all ten as in v1r1 (Manuel 2026-12-09)
NUT, SELFTAP = "-nut", "-selftap"  # variant suffixes (Manuel 2026-12-16): a nut in a pocket | the bolt taps the PLA
VARIANTS = [f"{n}mm{NUT}" for n in SIZES] + [f"{n}mm{SELFTAP}" for n in SIZES]
MATERIAL = std.PLA

P = dict(
    pc.P,
    groove_d=2.75,  # shallower than the clamp (Manuel 2026-12-18 test prints): board corner gap 1.27 -> 0.52
    tap_d=2.7,  # M3 pilot bore for a self-cut thread in PLA (Manuel's test prints 2026-12-18/19: 2.6 tight, 2.8 loose)
    lead_d=5.0,  # lead-in cone on the back face, as wide as the face: runs out into the faces beside it
    lead_angle=35.0,  # its half angle from the bore axis: 4.5 thread (1.5 d) left for an M3 x 14 (30 printed fine)
    tap_chamfer=0.4,  # 45 deg at the pilot bore's front end
)
place = pc.place  # local (s, u, z) -> CubeSat frame; drawings use the local frame


def selftap(variant):
    return variant.endswith(SELFTAP)


def parse(variant):
    n = variant.removesuffix(NUT).removesuffix(SELFTAP).removesuffix("mm")
    if not variant.endswith((NUT, SELFTAP)):
        raise ValueError(f"{NAME} {variant!r}: ends in {NUT} or {SELFTAP}, e.g. 50mm{NUT}")
    if not n.isdigit() or int(n) % P["pitch"] or int(n) <= 0:
        raise ValueError(f"{NAME} {variant!r}: a multiple of {P['pitch']:g} mm, e.g. {', '.join(VARIANTS)}")
    return int(n) // int(P["pitch"])


def holder(n, p=P, tap=False):
    z0, z1 = pc.z_range(n, p)
    name = f"holder {n}" + (SELFTAP if tap else "")
    body = pc.prism(pc.outline(p, open_center=False), z0, z1)
    sb, sf = pc.s_back(p), pc.s_floor(p)
    bolts = pc.stations(z0, z1, p["pitch"], 0.0, p)
    if tap:  # pilot bore right through to the front (Manuel 2026-12-17), lead-in cone at the back
        r, c = p["tap_d"] / 2, p["tap_chamfer"]
        cuts = [pc.along_s(r, sb - 1, p["front"] + 1, 0, zb) for zb in bolts]
        rl, ta = p["lead_d"] / 2, math.tan(math.radians(p["lead_angle"]))
        h = (rl - r) / ta
        cuts += [Part.makeCone(rl + 0.5 * (rl - r) / h, r, h + 0.5, V(sb - 0.5, 0, zb), V(1, 0, 0)) for zb in bolts]
        fr = p["front"]
        cuts += [Part.makeCone(r + c + 0.5, r, c + 0.5, V(fr + 0.5, 0, zb), V(-1, 0, 0)) for zb in bolts]
    else:
        cuts = [pc.hexagon(zb, sf, p["front"] + 1, p) for zb in bolts]
        cuts += [pc.along_s(p["bolt_d"] / 2, sb - 1, sf + 0.5, 0, zb) for zb in bolts]
    gcuts, walls = pc.grooves([(z, p["groove_w"]) for z in pc.stations(z0, z1, p["pitch"] / 2, 0.0, p)], p)
    body = body.cut(cuts + gcuts).removeSplitter()
    body = pc.groove_rounds(body, walls, name, p)
    body = body.cut(pc.mouth_chamfers(walls, p)).removeSplitter()
    return geom.solid(body, name)


def build(variant, finish: Finish = Finish.NONE, p=P):
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: a printed part has no finish")
    return geom.solid(pc.place(holder(parse(variant), p, selftap(variant))), f"{NAME}-{variant}")


def check(shape, variant, p=P):
    return pc.check(shape, variant, p)


def extra_notes(variant):
    if not selftap(variant):
        return []
    return [
        f"Rail bolts M3 × 14 cut their own thread in the Ø{P['tap_d']:g} pilot bores; no nuts. Longer bolts reach "
        "into the PCB groove."
    ]


def docs_url(variant):
    """one release and docs page for all variants: a change to one is made to all"""
    return f"https://bac.page/{NAME}-{VERSION}"
