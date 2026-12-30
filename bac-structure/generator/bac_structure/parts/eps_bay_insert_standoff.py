# SPDX-License-Identifier: CERN-OHL-S-2.0
"""EPS Bay Insert Standoff: spacer tube in the standoff pocket of each top EPS Bay Insert, four per bay.

The M3 bolt runs from the top through the standoff, both inserts and into the nut in the bay boss, so the standoff
presses the top insert onto the cells and the bottom insert. Machined PEEK for flight; the printed dev version has
a larger bore. Both 7.30 x 7.30 (Manuel 2026-12-06; v3r1 was 7.11 dia., the dev one 0.25 shorter).

Frame: local, axis along z, bottom face at z = 0. positions() gives the four places in the bay frame (eps_bay.py):
on the M3 axes at x = +-20, y = +-36.95, from the top inserts' pocket ceiling up.
"""

from __future__ import annotations

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std
from . import eps_bay
from . import eps_bay_insert as ins

NAME = "eps-bay-insert-standoff"
TITLE = "EPS Bay Insert Standoff"
VERSION = "v3r2"  # v3r1: bottom 0.05 into the v4r1 insert's pocket ceiling
RENDER_VARIANT = "fdm"  # release render: the printed one, red like the insert (Manuel 2026-12-10)
VARIANTS = ["peek", "fdm"]

BAY_TOP = eps_bay.z_range()[1]  # 14.225: joint at z = 15 less half the shim gap
P = {
    "d": 7.3,  # Manuel 2026-12-06 (was 7.11)
    "h": 7.3,  # Manuel 2026-12-06; top flush with the bay top (was 0.025 below for PEEK, 0.275 for FDM)
    "bore": {"peek": 3.2, "fdm": 3.6},  # M3 clearance; printed bores come out small
    "z0": -ins.P["pocket_top"],  # top insert's pocket ceiling
}


def material(variant):
    return std.PLA if variant == "fdm" else "PEEK, unfilled"


def stages(variant):
    """the printed version is the dev part, the PEEK one the flight part"""
    return ["dev"] if variant == "fdm" else ["flight"]


def height(variant, p=P):
    return p["h"]


def standoff(variant, p=P):
    h = height(variant, p)
    tube = Part.makeCylinder(p["d"] / 2, h).cut(Part.makeCylinder(p["bore"][variant] / 2, h + 2, V(0, 0, -1)))
    return geom.solid(tube.removeSplitter(), f"{NAME}-{variant}")


def positions(shape, p=P):
    """the four standoffs in the bay frame"""
    sx, sy = ins.P["standoff"]
    out = []
    for x in (sx, -sx):
        for y in (sy, -sy):
            s = shape.copy()
            s.translate(V(x, y, p["z0"]))
            out.append(s)
    return out


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: not anodised, build with FINISH=none")
    return standoff(variant, p)


def check(shape, variant, p=P):
    """seated on the top inserts' pocket ceiling, clear of the bay and the inserts, below the bay top"""
    out = []
    bay, its = eps_bay.build("18650"), eps_bay.inserts()
    for s in positions(shape, p):
        if s.common(bay).Volume > 1e-6 or any(s.common(i).Volume > 1e-6 for i in its):
            out.append(f"standoff at {s.BoundBox.Center} overlaps the bay or an insert")
        if min(s.distToShape(i)[0] for i in its) > 1e-6:
            out.append(f"standoff at {s.BoundBox.Center} does not touch its insert")
        if s.BoundBox.ZMax > BAY_TOP + 1e-6:
            out.append("standoff above the bay top")
    return out


def docs_url(variant):
    """one release and docs page for all variants: a change to one is made to all"""
    return f"https://bac.page/eps-bay-standoff-{VERSION}"  # short tag (bac.page 24 characters)
