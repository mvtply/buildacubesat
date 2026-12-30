# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Assemblies from TOML configs (generator/assemblies/*.toml): placed parts, fit checks, screws, mass report.

    size = "3U"                    # a rail size (std.RAIL_LENGTH)
    stage = "dev"                  # dev | flight: picks the printed or the flight version of a part
    [rails]
    edge = "chamfer"               # rail.EDGES
    [eps_bay]                      # leave the table out for no bay
    offset = 0                     # cell axes from the centre along z, a multiple of the rail pitch; + = Zp
    cells = "dummy"                # none | dummy
    heatsink = "none"              # none | cm5: split heatsink, the upper part and this lower part
    [ends]
    zm = "plate"                   # end.VARIANTS
    zp = "frame-antenna"
    zp_bacbus = "single"           # none | single | dual: the antenna frame's bacBus cutouts (end.ANTENNA)
    [[pcb_holders]]                # optional, any number: a set of four printed holders, one per rail corner
    size = "50mm-nut"              # pcb_holder_fdm.VARIANTS: "<n>mm-nut", or "<n>mm-selftap" (the bolts tap the PLA)
    top = "end zp"                 # top joint: "end zp" (below the Zp end piece), "eps bay" (below the bay), or a z
    [[pcb_clamps]]                 # optional, any number: a set of PCB Clamps (fixed + moving jaw), one per corner
    z = 30                         # a rail bolt station: the 30mm's centre (grooves z - 10 .. z + 10), the 20mm's top
    size = "30mm"                  # 30mm | 20mm (grooves z - 10 to z)
    flip = false                   # optional: turned over about the corner diagonal (20mm: grooves z .. z + 10)
    [[boards]]                     # optional, any number: a board as exported by KiCad (STEP), with its colours
    name = "cm5 carrier"
    step = "bac-sbc-cm5-carrier-board-v2r1-model.step"  # in freecad26/boards/, or in $BOARDS
    at = [-150.0, 100.0, -30.76]   # moves the STEP's origin; then turned by rotate degrees about z
    rotate = 0
    tilt = 0                       # optional: degrees about x, about the STEP's origin, before at (cards on edge)
    [colours]                      # optional: part name prefix = colour token (TOKENS), instead of the material's
    "cell dummy" = "material.pla-white"

Configs in assemblies/ are structure assemblies (bac-<name>-structure-assembly.*); configs in assemblies/full/
add the electronics (bac-<name>-assembly.*). Each table has a slot handler in SLOTS that checks its keys and
returns placed parts, reference bodies and screws. A new table is a new handler.
Frame: the CubeSat frame, z = 0 at the centre of the rails.

Checks that fail the build: unknown or wrong config values, parts outside the CDS envelope or past the rail ends,
overlaps between parts or with a reference body. Boards are not checked against each other (mated connectors) and
not weighed. Screws whose stock lengths don't fit are reported as warnings.
STEP and FCStd are coloured by material (TOKENS) in a run of the FreeCAD GUI, see paint().
"""

from __future__ import annotations

import math
import os
import re
import tomllib
from dataclasses import dataclass, field

import FreeCAD as App
import Part
from bac_cad.geom import BuildError
from FreeCAD import Vector as V

from . import files, std
from .parts import cell_dummy, end, eps_bay, pcb_clamp, pcb_holder_fdm, rail
from .parts import eps_bay_insert as ins
from .parts import eps_bay_insert_standoff as standoff
from .parts import eps_heatsink_lower as hs_lower
from .parts import eps_heatsink_upper as hs_upper

SQ2 = math.sqrt(2)
HALF = std.ENVELOPE_XY / 2
STAGES = ("dev", "flight")
CORNERS = ["Xm-Yp", "Xm-Ym", "Xp-Ym", "Xp-Yp"]  # rail.py builds Xm-Yp, then turned by 90 deg


@dataclass
class Placed:
    name: str  # instance in this assembly
    family: object
    variant: str
    shape: Part.Shape
    material: str | None = None  # None: from the family at the stage
    ref: bool = False  # reference body: checked for overlaps, not built or weighed
    plate_bottom: float | None = None  # heatsink plates: reach the rails' inner corners down to here
    board: dict | None = None  # boards: {"step": path, "at": [x, y, z], "rotate": degrees, "tilt": degrees}


@dataclass
class Screw:
    name: str
    start: V  # in the open space before the head
    direction: V  # towards the tip
    kind: str = "tap"  # tap: into a thread in a part | nut: into a nut pocket | through: nut on the last part
    tip_out: float = -std.TIP_CLEAR  # how far the tip may pass the far face of a nut pocket
    short_thread_ok: str = ""  # why a thread shorter than M3_ENGAGE_MIN is fine
    prefer: int | None = None  # stock length to use where it fits (else the shortest that fits)
    thread: float | None = None  # tap: usable thread from where it starts, if shorter than the drilled hole
    runout: float | None = None  # tap: the tip may run this far past the thread's end into open space (not further)
    washer_head: int = 0  # washers under the head (std.WASHER_H each): the Dev Kit assembly guide's washer pattern
    washer_nut: int = 0  # washers under the nut


@dataclass
class Build:
    size: str
    stage: str
    length: float
    parts: list = field(default_factory=list)
    screws: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    colours: dict = field(default_factory=dict)  # part name prefix -> TOKENS key, from [colours]


class ConfigError(BuildError):
    pass


def corner(d):
    return f"X{'p' if d.x > 0 else 'm'}-Y{'p' if d.y > 0 else 'm'}"


def turned(shape, k):
    return shape.copy().rotate(V(0, 0, 0), V(0, 0, 1), 90 * k) if k else shape.copy()


def take(table, name, allowed, default=None, hint=""):
    """table[name] checked against allowed (a list, or a test with a hint); missing -> default"""
    if name not in table:
        if default is None:
            raise ConfigError(f"missing {name!r}")
        return default
    v = table[name]
    ok = allowed(v) if callable(allowed) else v in allowed
    if not ok:
        choices = f": {hint}" if callable(allowed) else f": choose one of {', '.join(map(str, allowed))}"
        raise ConfigError(f"{name} = {v!r} not allowed{choices}")
    return v


def no_extra(table, keys):
    extra = sorted(set(table) - set(keys))
    if extra:
        raise ConfigError(f"unknown key(s) {', '.join(extra)}: allowed {', '.join(keys)}")


# ---------------- slot handlers ----------------
def rails(t, b):
    no_extra(t, ["edge"])
    variant = f"{b.size}-{take(t, 'edge', rail.EDGES, 'chamfer')}"
    r = rail.build(variant)
    for k, c in enumerate(CORNERS):
        b.parts.append(Placed(f"rail {c}", rail, variant, turned(r, k)))
    bolts, _slots = rail.stations(b.length)
    for k, c in enumerate(CORNERS):
        for z in bolts:  # from the outer corner along the diagonal
            p0 = turned(Part.Vertex(V(-HALF, HALF, z)), k).Point
            d = turned(Part.Vertex(V(1, -1, 0) / SQ2), k).Point
            b.screws.append(Screw(f"rail {c} z {z:+g}", p0 - d, d, washer_head=1))  # guide: washer outside


def ends(t, b):
    keys = ["zm", "zp", "zm_bacbus", "zp_bacbus"]
    no_extra(t, keys)
    variants = [v for v in end.VARIANTS if v not in (end.VOLUME, *end.ANTENNA)] + ["frame-antenna"]
    shift = (b.length - std.RAIL_LENGTH["1U"]) / 2
    zs = end.Z_END - rail.P["end_tap_z"]
    for side in ("zm", "zp"):
        v = take(t, side, variants)
        if f"{side}_bacbus" in t:
            if v != "frame-antenna":
                raise ConfigError(f"{side}_bacbus is for the antenna frame, not {v!r}")
            bus = take(t, f"{side}_bacbus", ["none", "single", "dual"])
            v = {"none": "frame-antenna-no-bacbus", "single": "frame-antenna", "dual": "frame-antenna-dual-bacbus"}[bus]

        def place(sh, side=side):
            sh = sh.copy()
            sh.translate(V(0, 0, shift))
            if side == "zm":
                sh.rotate(V(0, 0, 0), V(0, 1, 0), 180)
            return sh

        b.parts.append(Placed(f"end {side}", end, v, place(end.build(v))))
        if end.ANTENNA.get(v):  # the volume fills the bacBus notch: none for the frame without it (Manuel 2026-12-26)
            b.parts.append(Placed(f"antenna volume {side}", end, end.VOLUME, place(end.build(end.VOLUME)), ref=True))
        for k in range(4):
            d = turned(Part.Vertex(V(-1, 1, 0) / SQ2), k).Point
            p0 = place(Part.Vertex(d * (end.t_inner() - 3) + V(0, 0, zs))).Point
            d = place(Part.Vertex(d)).Point - place(Part.Vertex(V())).Point
            thread = rail.P["end_thread_depth"]
            b.screws.append(
                Screw(f"end {side} {corner(d)}", p0, d, prefer=std.END_PIECE_BOLT, thread=thread, washer_head=1)
            )


def bay(t, b):
    no_extra(t, ["offset", "cells", "heatsink"])
    pitch = rail.P["pitch"]
    _bolts, slots = rail.stations(b.length)
    lo, hi = min(slots) + 1.5 * pitch, max(slots) - 1.5 * pitch  # the bay's joints sit on rail slot stations
    hint = f"a multiple of {pitch:g} from {lo:g} to {hi:g} for {b.size}"
    off = take(t, "offset", lambda v: isinstance(v, int) and v % pitch == 0 and lo <= v <= hi, hint=hint)
    cells = take(t, "cells", ["none", "dummy"], "dummy")
    hs = take(t, "heatsink", ["none", *hs_lower.VARIANTS], "none")

    def at(sh):
        sh = sh.copy()
        sh.translate(V(0, 0, off))
        return sh

    b.parts.append(Placed("eps bay", eps_bay, "18650", at(eps_bay.build("18650"))))
    names = ["-y bottom", "+y bottom", "-y top", "+y top"]  # eps_bay.inserts() order
    for n, i in zip(names, eps_bay.inserts(), strict=True):
        b.parts.append(Placed(f"eps bay insert {n}", ins, "18650", at(i)))
    for s in b.screws:  # rail bolts into the bay's corner at its centre station
        if s.name.startswith("rail ") and abs(s.start.z - off) < 1e-6:
            s.short_thread_ok = ": holds the rails during assembly only (proven, Manuel 2026-12-05)"
            s.prefer = 10  # M3 x 10 with its washer, the thread shorter still (Manuel 2026-12-22)
        if s.name.startswith("rail ") and abs(abs(s.start.z - off) - pitch) < 1e-6:
            s.washer_nut = 1  # through holes: a washer inside the bay under the nut too (assembly guide)
    sv = "peek" if b.stage == "flight" else "fdm"
    for k, s in enumerate(standoff.positions(standoff.build(sv))):
        b.parts.append(Placed(f"eps bay standoff {k + 1}", standoff, sv, at(s)))
        c = s.BoundBox.Center
        b.screws.append(
            Screw(
                f"eps bay standoff {k + 1}",
                V(c.x, c.y, off + eps_bay.z_range()[1] + 1),
                V(0, 0, -1),
                "through" if hs != "none" else "nut",
                tip_out=std.HEATSINK_TIP_OUT if hs != "none" else std.NUT_TIP_OUT,
                washer_head=1,
            )
        )
    # no alignment shims: they come out once the rails are bolted (Manuel 2026-12-05)
    if hs != "none":
        b.parts.append(Placed("eps heatsink upper", hs_upper, "18650", at(hs_upper.build("18650"))))
        b.parts.append(Placed("eps heatsink lower", hs_lower, hs, at(hs_lower.build(hs))))
        b.parts[-1].plate_bottom = off + hs_lower.z_range()[0]  # the plates reach the rails' inner corners
        z0, z1 = b.parts[-1].plate_bottom, off + eps_bay.z_range()[0]
        # no rail bolts beside the plates: the tip would run into the copper
        b.screws = [s for s in b.screws if not (s.name.startswith("rail ") and z0 < s.start.z < z1)]
    if cells == "dummy":
        for k, c in enumerate(cell_dummy.positions(cell_dummy.build("18650"), "18650")):
            b.parts.append(Placed(f"cell dummy {k + 1}", cell_dummy, "18650", at(c)))


def holders(t, b):
    """sets of four PCB holders; the top joint on a rail slot station"""
    if not isinstance(t, list):
        raise ConfigError("use [[pcb_holders]], one table per set")
    _bolts, slots = rail.stations(b.length)
    gap = rail.P["slot_w"]
    for i, h in enumerate(t):
        no_extra(h, ["size", "top"])
        v = take(h, "size", pcb_holder_fdm.VARIANTS)
        top = take(
            h, "top", lambda x: x in ("end zp", "eps bay") or isinstance(x, int | float), hint="end zp, eps bay or a z"
        )
        if top == "end zp":
            zmin = next(p.shape.BoundBox.ZMin for p in b.parts if p.name == "end zp")
            top = max(z for z in slots if z <= zmin + gap)
        elif top == "eps bay":
            zb = next((p.shape.BoundBox.ZMin for p in b.parts if p.name == "eps bay"), None)
            if zb is None:
                raise ConfigError(f"set {i + 1}: top = 'eps bay' but there is no [eps_bay]")
            zb = min([zb, *(p.plate_bottom for p in b.parts if p.plate_bottom is not None)])
            top = max(z for z in slots if z <= zb - gap / 2 + 1e-6)  # below the bay or its heatsink plates
        if not any(abs(top - z) < 1e-6 for z in slots):
            raise ConfigError(f"set {i + 1}: top {top:g} is not a rail slot station")
        n = pcb_holder_fdm.parse(v)
        sh = pcb_holder_fdm.build(v)
        sh.translate(V(0, 0, top - n * rail.P["pitch"] + 15.0))  # built with its bottom joint at z = -15
        for k, c in enumerate(CORNERS):
            b.parts.append(Placed(f"pcb holder {i + 1} {c}", pcb_holder_fdm, v, turned(sh, k)))
        z0, z1 = sh.BoundBox.ZMin, sh.BoundBox.ZMax
        at = sorted(s.start.z for s in b.screws if s.name.startswith("rail ") and z0 < s.start.z < z1)
        ends_ = (at[0], at[-1]) if at else ()
        # two rail bolts per holder and rail, at its top and bottom bolt stations, the holes between stay empty
        # (Manuel 2026-12-21, Dev Kit BOM rev 79: 16 per kit)
        b.screws = [
            s
            for s in b.screws
            if not (s.name.startswith("rail ") and z0 < s.start.z < z1 and all(abs(s.start.z - e) > 1e-6 for e in ends_))
        ]
        for s in b.screws:  # rail bolts at the holder's bolt stations: into a nut in its pocket, or self-tapping
            if s.name.startswith("rail ") and z0 < s.start.z < z1:
                s.kind = "nut"
                if pcb_holder_fdm.selftap(v):  # the tip may reach the PCB groove's floor, not into the groove
                    s.kind, s.runout = "tap", 0.0
                    s.prefer = 14  # with its washer, about 4 of thread
                    s.short_thread_ok = ": self-tapping in the PLA holder, fine for the dev kit (Manuel 2026-12-24)"


def clamps(t, b):
    """sets of four PCB Clamps 30mm, each a fixed and a moving jaw, centred on a rail bolt station"""
    if not isinstance(t, list):
        raise ConfigError("use [[pcb_clamps]], one table per set")
    bolts, _slots = rail.stations(b.length)
    for i, h in enumerate(t):
        no_extra(h, ["z", "size", "flip"])
        flip = take(h, "flip", [True, False], False)
        size = take(h, "size", ["30mm", "20mm"], "30mm")
        vs = [v for v in pcb_clamp.VARIANTS if v.endswith("-20mm") == (size == "20mm")]
        z = take(
            h,
            "z",
            lambda x: isinstance(x, int | float) and any(abs(x - s) < 1e-6 for s in bolts),
            hint=f"a rail bolt station: {', '.join(f'{s:g}' for s in bolts)}",
        )
        for v in vs:
            sh = pcb_clamp.build(v)
            if flip:  # the same part upside down: a turn about the diagonal through the rail's corner (Xm/Yp)
                sh.rotate(rail.pt(0, 0, 0), rail.DIAG, 180)
            sh.translate(V(0, 0, z))
            for k, c in enumerate(CORNERS):
                b.parts.append(Placed(f"pcb clamp {i + 1} {v} {c}", pcb_clamp, v, turned(sh, k)))
        z0, z1 = sh.BoundBox.ZMin, sh.BoundBox.ZMax
        for s in b.screws:  # rail bolts at the clamp's bolt stations: through both jaws into the moving jaw's nut
            if s.name.startswith("rail ") and z0 < s.start.z < z1:
                s.kind, s.washer_head = "nut", 0  # not a Dev Kit joint: the assembly guide sets no washers here


BOARDS = files.BOARDS
_board_cache = {}


def board_placement(at, rot, tilt=0):
    """turned by tilt about x, moved by at, then turned by rot about z"""
    p = App.Placement(V(), App.Rotation(V(0, 0, 1), rot)).multiply(App.Placement(V(*at), App.Rotation()))
    return p.multiply(App.Placement(V(), App.Rotation(V(1, 0, 0), tilt)))


def boards(t, b):
    """boards from their KiCad STEP exports, placed by hand (at, rotate)"""
    if not isinstance(t, list):
        raise ConfigError("use [[boards]], one table per board")
    for i, h in enumerate(t):
        no_extra(h, ["name", "step", "at", "rotate", "tilt"])
        name = take(h, "name", lambda x: isinstance(x, str) and x, hint="a name")
        step = take(h, "step", lambda x: isinstance(x, str) and x.lower().endswith((".step", ".stp")), hint="a .step")
        at = take(
            h,
            "at",
            lambda x: isinstance(x, list) and len(x) == 3 and all(isinstance(v, int | float) for v in x),
            hint="[x, y, z]",
        )
        rot = take(h, "rotate", lambda x: isinstance(x, int | float), 0, hint="degrees about z")
        tilt = take(h, "tilt", lambda x: isinstance(x, int | float), 0, hint="degrees about x")
        path = os.path.join(BOARDS, os.path.expanduser(step))
        if not os.path.isfile(path):
            raise ConfigError(f"board {i + 1} ({name}): {path} not found (export it from KiCad, set BOARDS)")
        if path not in _board_cache:
            _board_cache[path] = Part.read(path)
        sh = _board_cache[path].copy()
        sh.transformShape(board_placement(at, rot, tilt).toMatrix(), True)  # baked in, not a location
        b.parts.append(
            Placed(
                f"board {name}",
                None,
                os.path.basename(step),
                sh,
                material="board",
                board={"step": path, "at": at, "rotate": rot, "tilt": tilt},
            )
        )


SLOTS = {"rails": rails, "ends": ends, "eps_bay": bay, "pcb_holders": holders, "pcb_clamps": clamps, "boards": boards}
TOP = ["size", "stage", "colours", "explode", "view"]  # view: illustrations only (tools/callouts.py)


def assemble(cfg):
    no_extra(cfg, TOP + list(SLOTS))
    size = take(cfg, "size", list(std.RAIL_LENGTH))
    b = Build(size, take(cfg, "stage", STAGES, "dev"), std.RAIL_LENGTH[size])
    for name, handler in SLOTS.items():
        if name in cfg:
            try:
                handler(cfg[name], b)
            except ConfigError as ex:
                raise ConfigError(f"[{name}] {ex}") from ex
        elif name in ("rails",):
            handler({}, b)
    for prefix, tok in cfg.get("colours", {}).items():
        if tok not in TOKENS:
            raise ConfigError(f"[colours] {prefix!r}: {tok!r} is not one of {', '.join(TOKENS)}")
        if not any(p.name.startswith(prefix) for p in b.parts):
            raise ConfigError(f"[colours] {prefix!r} matches no part")
        b.colours[prefix] = tok
    explode(cfg.get("explode", {}), b)
    return b


def explode(t, b):
    """[explode]: illustrations only. Part name prefix = [dx, dy, dz] moves those parts, or = {radial = r, z = dz}
    moves them r outwards from the z axis (along their own centre's direction in plan) and dz along z. Screws stay."""
    for prefix, move in t.items():
        ps = [p for p in b.parts if p.name.startswith(prefix)]
        if not ps:
            raise ConfigError(f"[explode] {prefix!r} matches no part")
        for p in ps:
            if isinstance(move, list) and len(move) == 3:
                d = V(*move)
            elif isinstance(move, dict) and set(move) <= {"radial", "z"}:
                c = p.shape.BoundBox.Center
                plan = V(c.x, c.y, 0)
                out = plan.normalize() * move.get("radial", 0) if plan.Length > 1e-6 else V()
                d = out + V(0, 0, move.get("z", 0))
            else:
                raise ConfigError(f"[explode] {prefix!r}: [dx, dy, dz] or {{radial = r, z = dz}}")
            p.shape = p.shape.copy()
            p.shape.transformShape(App.Placement(d, App.Rotation()).toMatrix(), True)  # baked in, not a location


# ---------------- checks ----------------
def material(p, stage):
    if p.material:
        return p.material
    return std.material(p.family, p.variant, stage)


def fit(b):
    """envelope, rail ends and overlaps -> list of failures"""
    out = []
    real = [p for p in b.parts if not p.ref]
    for p in real:
        bb = p.shape.optimalBoundingBox(False, False)
        if max(bb.XMax, bb.YMax, -bb.XMin, -bb.YMin) > HALF + 1e-6:
            out.append(f"{p.name} outside the {std.ENVELOPE_XY:g} mm envelope")
        if max(bb.ZMax, -bb.ZMin) > b.length / 2 + 1e-6:
            out.append(f"{p.name} past the rail ends")
    for i, a in enumerate(b.parts):
        for c in b.parts[i + 1 :]:
            if a.ref and c.ref or a.board and c.board or not a.shape.BoundBox.intersect(c.shape.BoundBox):
                continue
            v = overlap(a, c)
            if v > 1e-3:
                out.append(f"{a.name} and {c.name} overlap ({v:.3f} mm³)")
    return out


def overlap(a, c):
    """common volume; a board solid by solid (KiCad exports hold hundreds of small solids)"""
    if not (a.board or c.board):
        return a.shape.common(c.shape).Volume
    brd, other = (a, c) if a.board else (c, a)
    bb = other.shape.BoundBox
    return sum(s.common(other.shape).Volume for s in brd.shape.Solids if s.BoundBox.intersect(bb))


def intervals(shape, p0, d, r, n, length, union):
    """material along the axis p0 + t d, at radius r: union or intersection over n rays -> sorted (t0, t1)"""
    u = d.cross(V(0, 0, 1) if abs(d.z) < 0.9 else V(1, 0, 0))
    u.normalize()
    w = d.cross(u)
    sets = []
    for k in range(n):
        a = 2 * math.pi * k / n
        o = p0 + u * (r * math.cos(a)) + w * (r * math.sin(a))
        seg = Part.LineSegment(o, o + d * length).toShape()
        iv = []
        for e in seg.common(shape).Edges:
            t = sorted((v.Point - o).dot(d) for v in e.Vertexes)
            iv.append((t[0], t[-1]))
        sets.append(sorted(iv))
    out = sets[0]
    for s in sets[1:]:
        out = (
            merge(out + s)
            if union
            else [(max(a0, b0), min(a1, b1)) for a0, a1 in out for b0, b1 in s if min(a1, b1) - max(a0, b0) > 1e-6]
        )
    return merge(out)


def merge(iv, gap=1e-4):
    out = []
    for a, c in sorted(iv):
        if out and a <= out[-1][1] + gap:
            out[-1] = (out[-1][0], max(out[-1][1], c))
        else:
            out.append((a, c))
    return out


def minus(iv, cut):
    """intervals iv less the intervals cut"""
    out = []
    for a, c in iv:
        pieces = [(a, c)]
        for x0, x1 in cut:
            pieces = [q for p0, p1 in pieces for q in ((p0, min(p1, x0)), (max(p0, x1), p1)) if q[1] - q[0] > 1e-6]
        out += pieces
    return out


def screw(s, b, length=60.0):
    """what an M3 screw meets along its axis -> dict, or None where it meets fewer than two parts.

    Each part is probed with rays parallel to the axis: on the axis (no hole: the screw can't pass), at r 1.4
    (material there with a hole on the axis is a tapped hole) and at r 2.1 (under the head; void in a clearance
    hole, a counterbore or a nut pocket)."""
    d = V(s.direction)
    d.normalize()
    reach = Part.LineSegment(s.start, s.start + d * length).toShape().BoundBox
    reach.enlarge(3.0)
    near = [p for p in b.parts if not p.ref and p.family is not None and reach.intersect(p.shape.BoundBox)]
    if len(near) < 2:
        return None  # nothing to fasten here
    hits = []
    for p in near:
        axis = intervals(p.shape, s.start, d, 0.0, 1, length, True)
        core = intervals(p.shape, s.start, d, 1.4, 6, length, False)
        body = intervals(p.shape, s.start, d, 2.1, 6, length, True)
        if body or core or axis:
            hits.append((p, axis, minus(core, axis), body))
    if len(hits) < 2:
        return None  # nothing to fasten here
    head = min(body[0][0] for _p, _a, _t, body in hits if body)
    head -= s.washer_head * std.WASHER_H  # the head stands on its washers
    wn = s.washer_nut * std.WASHER_H
    blocks = sorted((iv[0], p.name) for p, axis, _t, _b in hits for iv in axis if iv[1] > head)
    res = {"name": s.name, "kind": s.kind}
    if s.kind == "tap":
        taps = sorted((iv[0], iv[1], p.name) for p, _a, thread, _b in hits for iv in thread if iv[0] > head)
        if taps and not (blocks and blocks[0][0] < taps[0][0]):
            t0, t1, into = taps[0]
            stop = next((t for t, _n in blocks if t > t1), t1 + 20.0)
            if s.runout is not None:
                stop = min(stop, t1 + s.runout + std.TIP_CLEAR)
            if s.thread is not None and t0 + s.thread < t1:  # drilled deeper than tapped: the thread end stops the tip
                t1 = stop = t0 + s.thread
            room = t1 - t0
            eng = min(std.M3_ENGAGE_MIN, room)
            lmin = t0 - head + eng
            if s.short_thread_ok and s.prefer and t0 - head < s.prefer < lmin:  # accepted: less than the thread
                lmin, eng = s.prefer, s.prefer - (t0 - head)
            if eng < std.M3_ENGAGE_MIN:
                res["note" if s.short_thread_ok else "warning"] = f"thread only {eng:.2f} engaged{s.short_thread_ok}"
        else:  # a gap before the part that blocks the axis takes a nut or a hex standoff
            stop = blocks[0][0] if blocks else length
            chain = merge([iv for _p, _a, _t, body in hits for iv in body if head < iv[1] <= stop + 1e-6])
            t0 = chain[-1][1] if chain else head
            room = stop - t0
            if not blocks or room < std.M3_NUT_H + wn:
                where = f"blocked by {blocks[0][1]}" if blocks else "nothing to screw into"
                return res | {"clamped": clamped(hits, head, stop), "error": where}
            into = f"nut held by {blocks[0][1]}"
            lmin = t0 - head + wn + std.M3_NUT_H + 2 * std.M3_PITCH
            # the tip may reach the face: the insert's corner slot is a runout (Manuel 2026-12-05)
            stop += std.TIP_CLEAR
        lmax = stop - head - std.TIP_CLEAR
    elif s.kind == "through":  # nut on the far face of the last part with material round the axis
        t0 = max(iv[1] for _p, _a, _t, body in hits for iv in body)
        owner = next(p for p, _a, _t, body in hits if any(abs(iv[1] - t0) < 1e-6 for iv in body))
        into, room = f"nut under {owner.name}", std.M3_NUT_H + s.tip_out
        lmin = t0 - head + wn + std.M3_NUT_H + 2 * std.M3_PITCH
        lmax = t0 - head + wn + std.M3_NUT_H + s.tip_out
    else:  # nut in the first pocket at least a nut high after the head, open to the far face of its part
        chain = merge([iv for _p, _a, _t, body in hits for iv in body if iv[1] > head], std.M3_NUT_H)
        t0 = chain[0][1]
        owner = next(p for p, _a, _t, body in hits if any(abs(iv[1] - t0) < 1e-6 for iv in body))
        stop = max((v.Point - s.start).dot(d) for v in owner.shape.Vertexes)
        into, room = f"nut in {owner.name}", stop - t0
        lmin = t0 - head + wn + std.M3_NUT_H + 2 * std.M3_PITCH
        lmax = stop - head + s.tip_out
    fits = [n for n in std.M3_LENGTHS if lmin - 1e-6 <= n <= lmax + 1e-6]
    res |= {"clamped": clamped(hits, head, t0), "thread_in": into, "grip": t0 - head, "room": room}
    pick = s.prefer if s.prefer in fits else (fits[0] if fits else None)
    res |= {"lmin": lmin, "lmax": lmax, "length": pick, "washers": (s.washer_head, s.washer_nut)}
    if not fits:
        res.setdefault("warning", "no stock length fits")
    return res


def clamped(hits, t0, t1):
    """parts with material under the head between t0 and t1"""
    return [p.name for p, _a, _t, body in hits if any(a < t1 - 1e-6 and c > t0 + 1e-6 for a, c in body)]


def centre(shape):
    vol = sum(s.Volume for s in shape.Solids)
    return sum((s.CenterOfMass * s.Volume for s in shape.Solids), V()) / vol


def mass(b):
    """(rows, total g, centre of gravity) of the built parts"""
    rows, total, m = [], 0.0, V()
    for p in b.parts:
        if p.ref or p.board:
            continue
        mat = material(p, b.stage)
        rho = std.DENSITY.get(mat.split(" (dev: ")[0])
        if rho is None:
            raise BuildError(f"no density for {mat!r} ({p.name})")
        g = p.shape.Volume * rho / 1000
        rows.append((p, mat, g))
        total += g
        m += centre(p.shape) * g
    return rows, total, m / total


# ---------------- outputs ----------------
def stem_of(p, stage):
    return os.path.splitext(p.variant)[0] if p.board else std.stem(p.family, p.variant)


def report(cfg_name, b, failures, screws, rows, total, cog, full=False):
    L = [
        f"# {'Assembly' if full else 'Structure Assembly'} {cfg_name}",
        "",
        f"Size {b.size}, stage {b.stage}, rails {b.length:g} mm.",
        "",
    ]
    L += ["## Checks", ""]
    L += [f"- FAILED: {f}" for f in failures] or ["- Envelope, rail ends and overlaps: pass."]
    L += [f"- Note: {n}" for n in b.notes]
    L += ["", "## Parts", "", "| Part file | Qty | Material | Mass each (g) |", "| :-- | --: | :-- | --: |"]
    groups = {}
    for p, mat, g in rows:
        groups.setdefault((stem_of(p, b.stage), mat, round(g, 2)), []).append(p)
    for (stem, mat, g), ps in groups.items():
        L.append(f"| {stem} | {len(ps)} | {mat} | {g:.2f} |")
    brd = [p for p in b.parts if p.board]
    if brd:
        L += ["", "| Board | STEP | Placement |", "| :-- | :-- | :-- |"]
        for p in brd:
            at = ", ".join(f"{v:g}" for v in p.board["at"])
            tilt = f", tilt {p.board['tilt']:g}" if p.board.get("tilt") else ""
            L.append(f"| {p.name[6:]} | {p.variant} | at ({at}), rotate {p.board['rotate']:g}{tilt} |")
        L += ["", "Boards are not weighed and not checked against each other."]
    refs = sorted({std.stem(p.family, p.variant) for p in b.parts if p.ref})
    if refs:
        L += ["", f"Reference bodies in the overlap check: {', '.join(refs)}."]
    L += ["", "## Screws (M3)", "", "| Screw | Clamps | Into | Washers | Grip | Room | Length range | Stock |"]
    L += ["| :-- | :-- | :-- | :-- | --: | --: | :-- | --: |"]
    for r in screws:
        if "error" in r:
            L.append(f"| {r['name']} | {', '.join(r['clamped'])} | {r['error']} | | | | | |")
            continue
        stock = f"{r['length']}" if r["length"] else "**none**"
        if "warning" in r or "note" in r:
            stock += f" ({r.get('warning') or r['note']})"
        L.append(
            f"| {r['name']} | {', '.join(r['clamped'])} | {r['thread_in']} | {washer_text(r)} | {r['grip']:.2f} | "
            f"{r['room']:.2f} | "
            f"{r['lmin']:.1f}–{r['lmax']:.1f} | {stock} |"
        )
    L += [
        "",
        f"Grip: head to the thread or nut, with the washers ({std.WASHER_H:g} each). Room: thread length, the gap for a nut or hex standoff, or nut pocket to "
        f"the far face. Length range: from {std.M3_ENGAGE_MIN:g} engagement (thread in a part) or a nut + 2 pitches, "
        f"up to {std.TIP_CLEAR:g} short of the next face (standoff bolts: up to {std.NUT_TIP_OUT:g} past the bay's "
        "bottom face).",
    ]
    L += fastener_totals(b, screws)
    mmax, cz = std.MASS_MAX.get(b.size), std.COG_Z.get(b.size)
    L += ["", "## Mass", "", f"Structure: {total:.1f} g (printed parts as solid PLA)."]
    L.append(f"Centre of gravity: x {cog.x:+.2f}, y {cog.y:+.2f}, z {cog.z:+.2f} mm.")
    if mmax:
        L.append(
            f"CDS 14.1 for the whole CubeSat: at most {mmax:.2f} kg, centre of gravity within {std.COG_XY:g} cm in "
            f"x and y and {cz:g} cm in z."
        )
    else:
        L.append(f"CDS 14.1 does not cover {b.size}.")
    return "\n".join(L) + "\n"


def washer_text(r):
    head, nut = r.get("washers", (0, 0))
    return " + ".join([w for n, w in ((head, "head"), (nut, "nut")) for _ in range(n)]) or "–"


# Fasteners of the boards, not modelled: by board STEP name prefix, per board (Dev Kit assembly guide and BOM rev 79,
# Dev Kits 2026-12-21). MCU carrier: processor board 1, function board 2 (MP101, MP201, MP202); CM5 carrier: the
# M.2 card (the CM5's own M2.5 x 8 come with its heat sink); Z-End breadboard: 4 x M3 x 10 to the end frame bosses.
BOARD_FASTENERS = {
    "bac-mcu-micromod-carrier": {"M2.5 × 5": 3, "M2.5 washer": 3},
    "bac-sbc-cm5-carrier": {"M2.5 × 5": 1, "M2.5 washer": 1},
    "bac-utilities-z-end-breadboard": {"M3 × 10": 4, "M3 washer": 4, "M3 nut": 4},
}


def fastener_totals(b, screws):
    """report lines: bolts, nuts and washers of one build, the M3 joints from the screw check plus the boards'"""
    n = {}

    def add(k, q):
        n[k] = n.get(k, 0) + q

    for r in screws:
        if r.get("length"):
            add(f"M3 × {r['length']}", 1)
        if "nut" in r.get("thread_in", ""):
            add("M3 nut", 1)
        add("M3 washer", sum(r.get("washers", (0, 0))))
    unset = [r["name"] for r in screws if not r.get("length")]
    boards_ = []
    for p in b.parts:
        if p.board:
            for prefix, qs in BOARD_FASTENERS.items():
                if p.variant.startswith(prefix):
                    boards_.append(p.name[6:])
                    for k, q in qs.items():
                        add(k, q)

    def key(k):
        size, _, rest = k.partition(" ")
        return (size, rest[0] != "×", float(rest[2:]) if rest.startswith("×") else 0, rest)

    L = ["", "## Fasteners per Build", "", "| Fastener | Qty |", "| :-- | --: |"]
    L += [f"| {k} | {n[k]} |" for k in sorted(n, key=key) if n[k]]
    L += ["", "M3 joints from the screw check, washers as in the Dev Kit assembly guide."]
    if boards_:
        L[-1] += f" Board fasteners (not modelled) for: {', '.join(boards_)}."
    if unset:
        L += [f"Not counted, no stock length fits: {', '.join(unset)}."]
    if any(r.get("length") == 40 for r in screws):
        L += ["M3 × 40: the standoff bolts through the split heatsink; no Dev Kit BOM has them yet."]
    return L


# ---------------- colours ----------------
# Material colours, sRGB hex and transparency: BAC Identity Guide 1.8 section 4.6 (design, 2026-12-05). To be
# read from the "material" group of bac-utils tokens.json once utils has added it; until then this copy.
TOKENS = {
    "material.aluminum-clear": ("#BDC1C6", 0.0),
    "material.aluminum-black": ("#303236", 0.0),
    "material.peek": ("#C6B48E", 0.0),
    "material.pla": ("#DA291C", 0.0),
    "material.steel": ("#A6A5A0", 0.0),
    "material.copper": ("#B87333", 0.0),  # Identity Guide 1.8 §4.6 (design 2026-12-07)
    "material.bronze": ("#B08D57", 0.0),
    "material.reference-volume": ("#8A8A8A", 0.7),
    "material.pla-white": ("#F2F2F0", 0.0),  # local placeholder, v1r1 one-off, no design token
    "material.board-mask-green": ("#1F5C3A", 0.0),  # Identity Guide §4.6 --material-board-mask-green
    # the rest of §4.6, for vendor board models recoloured in boards.toml (tools/fetch_boards.py)
    "material.board-silk-white": ("#F0F0EC", 0.0),
    "material.board-substrate": ("#6D744B", 0.0),
    "material.epoxy-black": ("#2B2B2B", 0.0),
    "material.plastic-black": ("#161616", 0.0),
    "material.plastic-gray": ("#787878", 0.0),
    "material.white": ("#F4F3EE", 0.0),
    "material.ceramic": ("#A68B6B", 0.0),
    "material.ferrite": ("#4A4846", 0.0),
    "material.glass": ("#CBDCDC", 0.0),
    "material.tin": ("#C4C6C8", 0.0),
    "material.gold": ("#C9A55A", 0.0),
}

BOARD_TOKENS = [  # what a recoloured board model may fall back to (nearest colour): §4.6 without the structure ones
    "material.board-mask-green",
    "material.board-silk-white",
    "material.board-substrate",
    "material.epoxy-black",
    "material.plastic-black",
    "material.plastic-gray",
    "material.white",
    "material.ceramic",
    "material.ferrite",
    "material.glass",
    "material.tin",
    "material.steel",
    "material.gold",
    "material.copper",
]


def token_rgb(tok):
    """[r, g, b] 0..255 of a TOKENS key"""
    hexa = TOKENS[tok][0]
    return [int(hexa[i : i + 2], 16) for i in (1, 3, 5)]


def material_token(family, variant, stage, m=None):
    """colour token of a part family's variant at the stage, from its material and anodise (also the release
    renders' colour)"""
    m = m or std.material(family, variant, stage)
    if m.startswith("Reference volume"):
        return "material.reference-volume"
    if m.startswith("FR-4"):
        return "material.board-mask-green"
    if m == std.AL:
        black = "black" in (std.anodise(family, variant, stage) or "")
        return "material.aluminum-black" if black else "material.aluminum-clear"
    for prefix, t in (("PEEK", "peek"), (std.PLA, "pla"), (std.CU_OF, "copper"), (std.CUSN8, "bronze")):
        if m.startswith(prefix):
            return f"material.{t}"
    raise BuildError(f"{family.NAME} {variant}: no colour for material {m!r}")


def token(p, stage):
    """colour token of a placed part at the stage"""
    if p.ref:
        return "material.reference-volume"
    if p.board:
        return None  # keeps the colours of its STEP
    return material_token(p.family, p.variant, stage, material(p, stage))


def colour(p, b):
    """colour token in this assembly: [colours] in the config wins over the material's"""
    return next((t for prefix, t in b.colours.items() if p.name.startswith(prefix)), None) or token(p, b.stage)


def rgbt(p, b):
    """[r, g, b, transparency], 0..1 (STEP value = hex / 255); None for a board"""
    if p.board:
        return None
    hexa, t = TOKENS[colour(p, b)]
    return [int(hexa[i : i + 2], 16) / 255 for i in (1, 3, 5)] + [t]


def label(p, b):
    return f"{p.name} ({stem_of(p, b.stage)})"


GROUPS = [
    ("rail", "Rails"),
    ("end", "Ends"),
    ("antenna volume", "Reference"),
    ("pcb holder", "PCB holders"),
    ("pcb clamp", "PCB clamps"),
    ("board", "Boards"),
    ("", "EPS bay"),
]


def document(path, stem, b):
    """FreeCAD file: one App::Part per group, a Part::Feature per placed part labelled with its part file"""
    doc = App.newDocument(stem.replace("-", "_").replace(".", "_"))
    try:
        top = doc.addObject("App::Part", "Assembly")
        top.Label = stem
        groups = {}
        for p in b.parts:
            title = next(t for key, t in GROUPS if p.name.startswith(key))
            if title not in groups:
                groups[title] = doc.addObject("App::Part", title.replace(" ", "_"))
                groups[title].Label = title
                top.addObject(groups[title])
            o = doc.addObject("Part::Feature", "P")
            o.Label = label(p, b)
            o.Label2 = colour(p, b) or "board"
            o.Shape = p.shape
            groups[title].addObject(o)
        doc.recompute()
        if os.path.exists(path):
            os.remove(path)  # saveAs over a file leaves an .FCBak backup
        doc.saveAs(path)
    finally:
        App.closeDocument(doc.Name)


# ---------------- linked FreeCAD file ----------------
_ROTS = []  # the 24 axis-aligned rotations, for finding where a part file's shape sits in the assembly


def _rotations():
    import itertools

    from FreeCAD import Matrix

    if not _ROTS:
        for perm in itertools.permutations(range(3)):
            for signs in itertools.product((1, -1), repeat=3):
                rows = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
                for i in range(3):
                    rows[i][perm[i]] = signs[i]
                m = Matrix()
                m.A11, m.A12, m.A13 = rows[0]
                m.A21, m.A22, m.A23 = rows[1]
                m.A31, m.A32, m.A33 = rows[2]
                if abs(m.determinant() - 1) < 1e-9:
                    _ROTS.append(m)
    return _ROTS


def link_placement(canon, inst, tol=1e-3):
    """placement that moves the part file's shape onto the placed instance (axis-aligned turns and a move: all the
    slot handlers place parts that way), checked on the instance's vertices; None if there is none"""
    from FreeCAD import Matrix, Placement

    bi = inst.BoundBox
    pts = [v.Point for v in inst.Vertexes]
    for m in _rotations():
        t = canon.copy()
        t.transformShape(m, True)
        tb = t.BoundBox
        if max(abs(tb.XLength - bi.XLength), abs(tb.YLength - bi.YLength), abs(tb.ZLength - bi.ZLength)) > tol:
            continue
        d = V(bi.XMin - tb.XMin, bi.YMin - tb.YMin, bi.ZMin - tb.ZMin)
        t.translate(d)
        tv = [v.Point for v in t.Vertexes]
        if all(min((p - q).Length for q in tv) < tol for p in pts[:: max(1, len(pts) // 80)]):
            mm = Matrix(m)
            mm.move(d)
            return Placement(mm)
    return None


def _feature_name(path):
    """internal name of the part file's Part::Feature (export.document names it after the file)"""
    doc = App.openDocument(path, True)
    try:
        return next(o.Name for o in doc.Objects if o.TypeId == "Part::Feature")
    finally:
        App.closeDocument(doc.Name)


def _manifest(entries):
    import json

    return json.dumps(entries, separators=(",", ":"), sort_keys=True)


def linked(path, stem, b, say):
    """the assembly as a FreeCAD file of App::Links to the part files (freecad26/<part>/) and the board files
    (freecad26/boards/), relative paths; a part with a [colours] override goes in as its own copy (colours live in the
    GUI view providers, so a link can't carry one headless). Written only when the links change. Returns (written, new
    part files)."""
    canon, entries, new_parts = {}, [], []
    for p in b.parts:
        if p.board:
            target = files.board_file(p.board["step"])
            if not os.path.isfile(target):
                raise BuildError(f"{p.name}: {target} missing: run generator/tools/fetch_boards.py")
            pl = board_placement(p.board["at"], p.board["rotate"], p.board.get("tilt", 0))
            entries.append({"label": label(p, b), "file": target, "object": "Board", "placement": _pl(pl)})
            continue
        if any(p.name.startswith(k) for k in b.colours):
            entries.append({"label": label(p, b), "copy": True, "volume": round(p.shape.Volume, 4)})
            continue
        key = (p.family.NAME, p.variant)
        if key not in canon:
            fpath, written = files.write_part(p.family, p.variant)
            if written or os.environ.get("REPAINT", "").lower() in ("1", "yes", "true"):
                new_parts.append((fpath, p.family, p.variant))
            canon[key] = (fpath, p.family.build(p.variant), _feature_name(fpath))
        fpath, shape, _name = canon[key]
        pl = link_placement(shape, p.shape)
        if pl is None:
            raise BuildError(f"{p.name}: no axis-aligned placement maps its part file onto it")
        entries.append(
            {"label": label(p, b), "file": fpath, "object": canon[key][2], "placement": _pl(pl), "ref": bool(p.ref)}
        )
    rel = [dict(e, file=os.path.relpath(e["file"], os.path.dirname(path))) if "file" in e else e for e in entries]
    manifest = _manifest(rel)
    if os.path.isfile(path):
        doc = App.openDocument(path, True)
        try:
            top = doc.getObject("Assembly")
            same = top is not None and getattr(top, "Manifest", None) == manifest
        finally:
            App.closeDocument(doc.Name)
        if same:
            return False, new_parts
        os.remove(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc = App.newDocument(stem.replace("-", "_").replace(".", "_"))
    try:
        doc.saveAs(path)  # links to other files need a saved owner, for the relative paths
        top = doc.addObject("App::Part", "Assembly")
        top.Label = stem
        top.addProperty("App::PropertyString", "Manifest", "bac", "links of this file, to skip unchanged rewrites")
        top.Manifest = manifest
        refs = doc.addObject("App::Part", "Reference")
        refs.Label = "Reference bodies (not made)"
        docs = {}
        for e, p in zip(entries, [q for q in b.parts], strict=True):
            if e.get("copy"):
                o = doc.addObject("Part::Feature", "P")
                o.Label = e["label"]
                o.Shape = p.shape
                top.addObject(o)
                continue
            if e["file"] not in docs:
                docs[e["file"]] = App.openDocument(e["file"], True)
            o = doc.addObject("App::Link", "L")
            o.Label = e["label"]
            target = docs[e["file"]].getObject(e["object"])
            if target is None:
                raise BuildError(f"{e['label']}: no object {e['object']} in {e['file']}")
            o.LinkedObject = target
            o.Placement = _placement(e["placement"])
            (refs if e.get("ref") else top).addObject(o)
        doc.recompute()
        doc.save()
    finally:
        App.closeDocument(doc.Name)
        for d in list(App.listDocuments().values()):
            App.closeDocument(d.Name)
    return True, new_parts


def _pl(pl):
    return [round(v, 6) for v in pl.toMatrix().A]


def _placement(a):
    from FreeCAD import Matrix, Placement

    return Placement(Matrix(*a))


def part_job(path, family, variant):
    """paint job for a part file: its material colour in the development finish (clear anodized), as the release
    renders and the demo assemblies (Manuel 2026-12-10); an assembly sets other colours in [colours]"""
    st = "dev" if "dev" in std.stages(family, variant) else std.stages(family, variant)[0]
    hexa, t = TOKENS[material_token(family, variant, st)]
    rgb = [int(hexa[i : i + 2], 16) / 255 for i in (1, 3, 5)] + [t]
    return {"fcstd": path, "keep": True, "step": None, "colours": {std.stem(family, variant): rgb}, "skip": []}


def write(cfg_path, out, formats, say):
    """build, check and report one config into freecad26/assembly-<config>/ (or OUT/assembly-<config>/): the linked
    FreeCAD file and report.md (tracked), the STEP (gitignored). Returns (failures, paint jobs): the colours and the
    STEP need the FreeCAD GUI (paint())."""
    name = os.path.splitext(os.path.basename(cfg_path))[0]
    with open(cfg_path, "rb") as f:
        cfg = tomllib.load(f)
    try:
        b = assemble(cfg)
    except ConfigError as ex:
        raise BuildError(f"{os.path.basename(cfg_path)}: {ex}") from ex
    failures = fit(b)
    screws = [r for r in (screw(s, b) for s in b.screws) if r]
    rows, total, cog = mass(b)
    full = os.path.basename(os.path.dirname(os.path.abspath(cfg_path))) == "full"
    stem = f"bac-{name}-assembly" if full else f"bac-{name}-structure-assembly"
    folder = os.path.join(out, f"assembly-{name}" if full else f"assembly-{name}-structure")  # same config names
    os.makedirs(folder, exist_ok=True)
    real = [p for p in b.parts if not p.ref]
    jobs = []
    if "fcstd" in formats or "step" in formats:
        path = os.path.join(folder, f"{stem}.FCStd")
        written, new_parts = linked(path, stem, b, say)
        jobs += [part_job(*np) for np in new_parts]
        overrides = {label(p, b): rgbt(p, b) for p in b.parts if any(p.name.startswith(k) for k in b.colours)}
        step = os.path.join(folder, f"{stem}.step") if "step" in formats else None
        if written or step:
            jobs.append(
                {
                    "fcstd": path,
                    "keep": True,
                    "save": written and bool(overrides),
                    "step": step,
                    "colours": overrides,
                    "skip": [],
                    "export_root": "Assembly",
                }
            )
    with open(os.path.join(folder, "report.md"), "w", encoding="utf-8") as f:
        f.write(report(name, b, failures, screws, rows, total, cog, full))
    warn = [r for r in screws if "error" in r or "warning" in r]
    say(
        f"ASSEMBLY {stem:40s} {len(real)} parts  {total:8.1f} g  {len(failures)} failure(s)  "
        f"{len(warn)} screw warning(s)"
    )
    for msg in failures:
        say(f"  CHECK FAILED {msg}")
    for r in warn:
        say(f"  SCREW {r['name']}: {r.get('error') or r['warning']}")
    return failures, jobs


def gui_binary():
    """the FreeCAD GUI next to this freecadcmd, or $FREECAD_GUI"""
    if os.environ.get("FREECAD_GUI"):
        return os.environ["FREECAD_GUI"]
    home = App.getHomePath()
    for rel in ("bin/freecad", "bin/FreeCAD", "bin/FreeCAD.exe", "MacOS/FreeCAD", "../MacOS/FreeCAD"):
        path = os.path.normpath(os.path.join(home, rel))
        if os.path.isfile(path):
            return path
    raise BuildError(f"no FreeCAD GUI found under {home} to colour the assemblies; set FREECAD_GUI")


def paint(jobs, say):
    """colour the FCStd files and write the STEPs in one run of the FreeCAD GUI (offscreen)"""
    import json
    import subprocess

    if not jobs:
        return
    tool = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "paint.py")
    path = os.path.join(os.path.dirname(jobs[0]["fcstd"]), ".paint-jobs.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(jobs, f)
    env = dict(os.environ, PAINT_JOBS=path, QT_QPA_PLATFORM=os.environ.get("QT_QPA_PLATFORM", "offscreen"))
    run = subprocess.run([gui_binary(), tool], env=env, capture_output=True, text=True, errors="replace")
    for line in re.findall(r"(?:PAINT|DERIVE|BUILD FAILED)[^\n]*", run.stdout):  # GUI output may share the line
        say(line)
    os.remove(path)
    for job in jobs:
        if not job.get("keep", True):
            os.remove(job["fcstd"])
    if run.returncode:
        raise BuildError(f"colouring failed (exit {run.returncode}):\n{run.stderr[-2000:]}")
