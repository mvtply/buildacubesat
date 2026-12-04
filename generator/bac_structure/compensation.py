# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Anodise compensation for parts built from prisms (see bac_cad.finish).

The machining shape comes from shrinking every material prism by g and growing every cut by g. Growing a union
of cuts is exact; material prisms that are fused must overlap, since a face they only share would open by 2 g.
Tap drill holes stay bare.
"""

from __future__ import annotations

import Part
from FreeCAD import Vector as V

Z = V(0, 0, 1)


def offset(shape, d, axis=Z):
    """prism(s) along axis with every face moved d outward: section offset by d (sharp corners stay sharp), ends
    moved by d. d < 0 shrinks material, d > 0 grows a cut; the shape itself for d == 0"""
    if not d:
        return shape
    a = V(axis)
    a.normalize()
    out = []
    for s in shape.Solids:
        s = s.removeSplitter()  # one end face, also after fillets and fuses
        t = [v.Point.dot(a) for v in s.Vertexes]
        lo, hi = min(t), max(t)
        ends = [
            f
            for f in s.Faces
            if f.Surface.TypeId == "Part::GeomPlane"
            and abs(abs(f.Surface.Axis.dot(a)) - 1) < 1e-9
            and abs(f.CenterOfMass.dot(a) - lo) < 1e-7
        ]
        if len(ends) != 1:
            raise ValueError(f"not a prism along {tuple(a)}: {len(ends)} end faces")
        f = ends[0].makeOffset2D(d, 2)
        f.translate(a * -d)
        out.append(f.extrude(a * (hi - lo + 2 * d)))
    return out[0] if len(out) == 1 else Part.makeCompound(out)
