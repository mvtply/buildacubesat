# SPDX-License-Identifier: CERN-OHL-S-2.0
"""PCB Holder FDM: the PCB clamp as one printed piece, 10 to 100 mm tall.

The outline of the Fixed Jaw, closed between the arms. A rail bolt at each bolt station goes into a nut pocket
open to the front; PCB grooves every half pitch run across the full width. No dowels and no shim slots.

Frame: as pcb_clamp.py (Xm/Yp corner, local x = s, y = u, z); the holder starts at the joint z = -15 and runs up
in whole pitches less the joint gap.
"""

from __future__ import annotations

from bac_cad import geom
from bac_cad.finish import Finish

from .. import std
from . import pcb_clamp as pc

NAME = "pcb-holder-fdm"
TITLE = "PCB Holder FDM"
VERSION = "v2r1"  # v1r1: 1.05 mm joints, 10 mm size 5 mm off the bolt stations
RENDER_VARIANT = "30mm"  # release render, as the PCB Clamp 30mm (Manuel 2026-12-10)
SIZES = list(range(10, 101, 10))  # all ten as in v1r1 (Manuel 2026-12-09)
VARIANTS = [f"{n}mm" for n in SIZES]
MATERIAL = std.PLA

P = pc.P
place = pc.place  # local (s, u, z) -> CubeSat frame; drawings use the local frame


def parse(variant):
    n = variant.removesuffix("mm")
    if not n.isdigit() or int(n) % P["pitch"] or int(n) <= 0:
        raise ValueError(f"{NAME} {variant!r}: a multiple of {P['pitch']:g} mm, e.g. {', '.join(VARIANTS)}")
    return int(n) // int(P["pitch"])


def holder(n, p=P):
    z0, z1 = pc.z_range(n, p)
    name = f"holder {n}"
    body = pc.prism(pc.outline(p, open_center=False), z0, z1)
    sb, sf = pc.s_back(p), pc.s_floor(p)
    bolts = pc.stations(z0, z1, p["pitch"], 0.0, p)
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
    return geom.solid(pc.place(holder(parse(variant), p)), f"{NAME}-{variant}")


def check(shape, variant, p=P):
    return pc.check(shape, variant, p)


def docs_url(variant):
    """one release and docs page for all variants: a change to one is made to all"""
    return f"https://bac.page/{NAME}-{VERSION}"
