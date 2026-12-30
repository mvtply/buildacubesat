# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Check a part's anodise compensation against its finished geometry, both ways.

    PART=end VARIANT=all FINISH=dev freecadcmd generator/tools/anodise_check.py

Samples points inside every face of the finished (FINISH=none) part: each must lie the growth g outside the
machined part, and each point on a machined face g inside the finished part. Tap drill holes must not move.
Also prints the volume taken off against area x g. Takes a few minutes per variant.
"""

import os
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
for _p in (os.path.dirname(_here), os.path.join(os.path.dirname(_here), "vendor")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import Part  # noqa: E402
from bac_cad import settings  # noqa: E402
from bac_cad.geom import BuildError  # noqa: E402
from bac_cad.run import guarded, say  # noqa: E402

from bac_structure import parts, std  # noqa: E402

TOL = 2e-4  # mm
EDGE = 0.02  # samples keep this far from the face's edges


def bare(f):
    """tap drill hole"""
    return f.Surface.TypeId == "Part::GeomCylinder" and abs(f.Surface.Radius - std.M3_TAP_DRILL / 2) < 1e-6


def samples(f, n=3):
    u0, u1, v0, v1 = f.ParameterRange
    out = []
    for i in range(n):
        for j in range(n):
            p = f.valueAt(u0 + (u1 - u0) * (0.15 + 0.35 * i), v0 + (v1 - v0) * (0.15 + 0.35 * j))
            if f.isInside(p, 1e-7, True) and min(e.distToShape(Part.Vertex(p))[0] for e in f.Edges) > EDGE:
                out.append(p)
    return out


def side(src, dst, g, inside):
    """points on src's faces against dst: (samples, failures)"""
    shell, n, bad = dst.Shells[0], 0, []
    for f in src.Faces:
        want = 0.0 if bare(f) else g
        for p in samples(f):
            n += 1
            d = shell.distToShape(Part.Vertex(p))[0]
            if abs(d - want) > TOL or (want and dst.isInside(p, 1e-9, False) != inside):
                bad.append(f"{f.Surface.TypeId[6:]} at ({p.x:.3f}, {p.y:.3f}, {p.z:.3f}): {d * 1000:.1f} µm")
    return n, bad


def main():
    family = parts.get(settings.env_str("PART", "end"))
    wanted = settings.env_list("VARIANT", ["all"])
    stage = settings.env_str("FINISH", "dev")
    failed = 0
    for v in family.VARIANTS if wanted == ["all"] else wanted:
        t = time.time()
        fin = std.finish(family, v, stage)
        if fin.is_nominal:
            say(f"{family.NAME} {v}: not compensated at {stage}")
            continue
        nom, mach = family.build(v).Solids[0], family.build(v, fin).Solids[0]
        n1, b1 = side(nom, mach, fin.g, False)
        n2, b2 = side(mach, nom, fin.g, True)
        dv = nom.Volume - mach.Volume
        ratio = dv / (fin.g * sum(f.Area for f in nom.Faces if not bare(f)))
        say(
            f"{family.NAME} {v} {stage} (g {fin.g * 1000:g} µm): valid {mach.isValid()}, {n1 + n2} points,"
            f" {len(b1) + len(b2)} off; volume off {dv:.3f} mm3 = {ratio:.4f} area x g  ({time.time() - t:.0f} s)"
        )
        for b in (b1 + b2)[:10]:
            say(f"  {b}")
        failed += len(b1) + len(b2) + (not mach.isValid())
    if failed:
        raise BuildError(f"{failed} failure(s)")


guarded(main)
