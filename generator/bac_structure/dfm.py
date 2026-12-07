# SPDX-License-Identifier: CERN-OHL-S-2.0
"""DFM findings on a finished CNC part: features outside the shop rules, for the release report.

Rules (architecture 2026-12-02): cutters of 1 mm diameter or more, so inside corners R >= 0.5; no sharp inside
edges a cutter can't reach; drilled holes of 1 mm or more, no deeper than 10 diameters. Findings are
reported, never fixed silently; a family lists the ones it accepts in DFM_ACCEPTED (text fragments).
"""

import math

TOOL_D_MIN = 1.0  # smallest cutter
HOLE_D_MIN = 1.0
HOLE_DEPTH_RATIO = 10.0
ANGLE_TOL = 1e-3
PROBE = 0.01  # mm off the edge, where the reach test starts


def _mid(face):
    u0, u1, v0, v1 = face.ParameterRange
    return (u0 + u1) / 2, (v0 + v1) / 2


def concave_cylinders(shape):
    """{(axis key, radius): [arc angle, length, a point]} of the cylinder faces that curve around empty space"""
    out = {}
    for f in shape.Faces:
        s = f.Surface
        if type(s).__name__ != "Cylinder":
            continue
        u, v = _mid(f)
        p, n = f.valueAt(u, v), f.normalAt(u, v)
        radial = p - s.Center
        radial = radial - s.Axis * radial.dot(s.Axis)
        if n.dot(radial) > 0:
            continue  # convex: material inside the cylinder
        a = s.Axis if (s.Axis.x, s.Axis.y, s.Axis.z) > (-s.Axis.x, -s.Axis.y, -s.Axis.z) else s.Axis * -1
        foot = s.Center - a * s.Center.dot(a)
        key = (round(a.x, 4), round(a.y, 4), round(a.z, 4), round(foot.x, 3), round(foot.y, 3), round(foot.z, 3))
        u0, u1, v0, v1 = f.ParameterRange
        e = out.setdefault((key, round(s.Radius, 4)), [0.0, 0.0, p])
        e[0] += u1 - u0
        e[1] = max(e[1], abs(v1 - v0))
    return out


def _into_face(face, mid, tangent):
    """unit vector in the face, across the edge, pointing into the face"""
    u, v = face.Surface.parameter(mid)
    d = face.normalAt(u, v).cross(tangent)
    if d.Length < 1e-9:
        return None
    d.normalize()
    return d if face.isInside(mid + d * 1e-3, 1e-6, True) else d * -1


def blocked_edges(shape):
    """midpoints of the sharp concave edges between two flat faces that no cutter reaches: with either face
    as the floor, the way in along its normal is blocked (the upright corners of a square pocket or window)"""
    import Part

    faces_of = {}
    for f in shape.Faces:
        if type(f.Surface).__name__ != "Plane":
            continue
        for e in f.Edges:
            faces_of.setdefault(e.hashCode(), []).append(f)
    reach = shape.BoundBox.DiagonalLength + 1.0
    out = []
    for e in shape.Edges:
        fs = faces_of.get(e.hashCode(), [])
        if len(fs) != 2 or type(e.Curve).__name__ != "Line":
            continue
        at = (e.FirstParameter + e.LastParameter) / 2
        mid, t = e.valueAt(at), e.tangentAt(at)
        n = [f.normalAt(*f.Surface.parameter(mid)) for f in fs]
        d1 = _into_face(fs[1], mid, t)
        if d1 is None or n[0].dot(d1) < math.sin(ANGLE_TOL):
            continue  # convex or flat
        start = mid + (n[0] + n[1]) * PROBE
        if all(shape.distToShape(Part.makeLine(start, start + k * reach))[0] < PROBE / 10 for k in n):
            out.append(mid)
    return out


def findings(shape):
    """list of texts, empty if the part is within the rules"""
    out = []
    corners, holes = {}, {}
    for (_key, r), (angle, length, p) in concave_cylinders(shape).items():
        if angle > 2 * math.pi - 0.01:
            d = 2 * r
            if d < HOLE_D_MIN - 1e-6 or length > HOLE_DEPTH_RATIO * d + 1e-6:
                holes.setdefault((d, round(length, 2)), []).append(p)
        elif 2 * r < TOOL_D_MIN - 1e-6:
            corners.setdefault(r, []).append(p)
    for r, pts in sorted(corners.items()):
        p = pts[0]
        out.append(
            f"{len(pts)} inside corner(s) R{r:g}: needs a cutter of Ø{2 * r:g} or less "
            f"(rule Ø{TOOL_D_MIN:g}), first at ({p.x:.2f}, {p.y:.2f}, {p.z:.2f})"
        )
    for (d, length), pts in sorted(holes.items()):
        p = pts[0]
        why = f"under Ø{HOLE_D_MIN:g}" if d < HOLE_D_MIN else f"deeper than {HOLE_DEPTH_RATIO:g} x Ø"
        out.append(f"{len(pts)} hole(s) Ø{d:g} x {length:g}: {why}, first at ({p.x:.2f}, {p.y:.2f}, {p.z:.2f})")
    sharp = blocked_edges(shape)
    if sharp:
        p = sharp[0]
        out.append(
            f"{len(sharp)} sharp inside edge(s) between flat faces that a cutter can't reach, "
            f"first at ({p.x:.2f}, {p.y:.2f}, {p.z:.2f})"
        )
    return out
