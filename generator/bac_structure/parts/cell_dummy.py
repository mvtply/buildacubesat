# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Cell Dummy: printed stand-in for an 18650 cell, for fit and assembly practice in the EPS Bay.

Frame: local, axis along z, bottom face at z = 0. positions() gives the four cells in the bay frame (eps_bay.py):
axes along y at z = 0, x = +-10, +-30, centered on y = 0.
"""

from __future__ import annotations

import Part
from bac_cad import geom
from bac_cad.finish import Finish
from FreeCAD import Vector as V

from .. import std
from . import eps_bay
from . import eps_bay_insert as ins

NAME = "cell-dummy"
TITLE = "Cell Dummy"
VERSION = "v1r2"
VARIANTS = ["18650"]
MATERIAL = std.PLA

P = {"18650": {"d": 18.3, "length": 65.0, "chamfer": 1.0}}  # middle of the MJ1 range 18.1-18.4, Manuel 2026-12-08


def dummy(variant, p=P):
    c = p[variant]
    body = Part.makeCylinder(c["d"] / 2, c["length"])
    ends = [e for e in body.Edges if e.Curve.TypeId == "Part::GeomCircle"]
    return geom.chamfer(body, c["chamfer"], ends, "cell dummy end chamfers")


def positions(shape, variant, p=P):
    """the four cells in the bay frame"""
    out = []
    for x in ins.P["cell_x"]:
        for sx in (1, -1):
            s = shape.copy()
            s.translate(V(0, 0, -p[variant]["length"] / 2))
            s.rotate(V(0, 0, 0), V(1, 0, 0), -90)  # z -> y
            s.translate(V(sx * x, 0, 0))
            out.append(s)
    return out


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    if not finish.is_nominal:
        raise geom.BuildError(f"{NAME}: printed, build with FINISH=none")
    return geom.solid(dummy(variant, p), f"{NAME}-{variant}")


def check(shape, variant, p=P):
    """the four dummies sit in the bay clear of the bay and the inserts"""
    bay, its = eps_bay.build("18650"), eps_bay.inserts()
    out = []
    for s in positions(shape, variant, p):
        if s.common(bay).Volume > 1e-6 or any(s.common(i).Volume > 1e-6 for i in its):
            out.append(f"dummy at x = {s.BoundBox.Center.x:g} overlaps the bay or an insert")
    return out


def extra_notes(variant):
    return [f"End edges chamfered {P[variant]['chamfer']:g} x 45°."]


def docs_url(variant):
    return f"https://bac.page/{NAME}-{variant}-{VERSION}"
