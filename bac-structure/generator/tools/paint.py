# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Colour assembly files: needs the FreeCAD GUI, as colours live in the view providers (FCStd) and the STEP writer
takes them from there. build.py starts it after the assemblies are built:

    PAINT_JOBS=jobs.json QT_QPA_PLATFORM=offscreen freecad generator/tools/paint.py

jobs.json: [{"fcstd": path, "step": path or null, "colours": {label: [r, g, b, transparency]}, "skip": [label],
"boards": {label: {"step": path, "at": [x, y, z], "rotate": degrees, "tilt": degrees}}, "save": true,
"export_root": object name (a linked assembly: export its App::Part)}, or {"convert": board STEP, "fcstd": path,
"recolour": optional {"labels": [[regex, rgb]], "colours": {"#RRGGBB": rgb}, "palette": [rgb]}}, or {"derive": source
board STEP, "step": path, "drop": {component name: count}, "pins": optional table of boards.toml, "pin_rgb": rgb}]
Saves each FCStd with the colours and writes the STEP from it, without the "skip" objects (reference bodies). A board
is read again from its STEP with the GUI importer, which keeps the KiCad colours, and replaces its plain solid.
"""

import json
import os
import re
import shutil
import sys
import tempfile

_here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (_here, os.path.join(_here, "vendor")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import FreeCAD  # noqa: E402
import ImportGui  # noqa: E402
import Part  # noqa: E402
from bac_cad.run import guarded, say  # noqa: E402
from PySide import QtCore  # noqa: E402


def edge_colours(path):
    """Give each solid's edges its face colour: OCC writes them black, and some viewers show that for the whole part."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    ent = {m[1]: m[2] for m in re.finditer(r"(#\d+)\s*=\s*([A-Z_]+\([^;]*\));", text)}

    def ref(i, kind):
        e = ent[i]
        if not e.startswith(kind):
            raise KeyError(i)
        return re.findall(r"#\d+", e)

    rgb = {}  # curve style -> its solid's face colour
    for m in re.finditer(r"PRESENTATION_STYLE_ASSIGNMENT\(\(\s*(#\d+)\s*,\s*(#\d+)\s*\)\)", text):
        try:
            side = ref(m[1], "SURFACE_STYLE_USAGE")[0]
            fill = next(r for r in ref(side, "SURFACE_SIDE_STYLE") if ent[r].startswith("SURFACE_STYLE_FILL_AREA"))
            area = ref(ref(fill, "SURFACE_STYLE_FILL_AREA")[0], "FILL_AREA_STYLE")[0]
            rgb[m[2]] = ref(area, "FILL_AREA_STYLE_COLOUR")[0]
            ref(m[2], "CURVE_STYLE")
        except (KeyError, StopIteration):
            rgb.pop(m[2], None)  # another layout: leave it as written

    def fix(m):
        if m[1] not in rgb:
            return m[0]
        font = ref(m[1], "CURVE_STYLE")[0]
        return f"{m[1]} = CURVE_STYLE('',{font},POSITIVE_LENGTH_MEASURE(0.1),{rgb[m[1]]});"

    text = re.sub(r"(#\d+)\s*=\s*CURVE_STYLE\([^;]*\);", fix, text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return len(rgb)


def board(doc, o, b):
    """replace the plain solid o by the board's STEP as imported by the GUI (with colours) -> its App::Part"""
    group = o.getParentGeoFeatureGroup()
    label = o.Label
    doc.removeObject(o.Name)
    before = set(doc.Objects)
    ImportGui.insert(b["step"], doc.Name)
    new = [n for n in doc.Objects if n not in before]
    roots = [n for n in new if not any(p in new for p in n.InList)]
    part = doc.addObject("App::Part", "Board")
    part.Label = label
    for n in roots:
        part.addObject(n)
    rot = FreeCAD.Rotation(FreeCAD.Vector(0, 0, 1), b["rotate"])
    tilt = FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), b.get("tilt", 0))  # about x, before at (cards on edge)
    part.Placement = (
        FreeCAD.Placement(FreeCAD.Vector(), rot)
        .multiply(FreeCAD.Placement(FreeCAD.Vector(*b["at"]), FreeCAD.Rotation()))
        .multiply(FreeCAD.Placement(FreeCAD.Vector(), tilt))
    )
    if group:
        group.addObject(part)
    return part


def recolour(doc, rc):
    """vendor model -> BAC material colours (Identity Guide 4.6: every face gets a material): a label rule colours the
    whole solid, else each face's vendor colour is looked up in "colours", else it takes the nearest palette colour.
    Returns the number of faces that fell back to the nearest colour."""
    rules = [(re.compile(rx), rgb) for rx, rgb in rc.get("labels", [])]
    table = {k.upper(): v for k, v in rc.get("colours", {}).items()}
    fallback = 0

    def nearest(c):
        return min(rc["palette"], key=lambda p: sum((a - b) ** 2 for a, b in zip(p, c, strict=False)))

    for o in doc.Objects:
        if o.TypeId != "Part::Feature" or not o.Shape.Faces:
            continue
        rgb = next((v for rx, v in rules if rx.search(o.Label)), None)
        old = o.ViewObject.ShapeAppearance
        faces = []
        for i in range(len(o.Shape.Faces)):
            if rgb:
                faces.append(rgb)
                continue
            c = old[i if len(old) > i else 0].DiffuseColor[:3]
            key = "#" + "".join(f"{round(255 * v):02X}" for v in c)
            if key not in table:
                fallback += 1
            faces.append(table.get(key) or nearest([round(255 * v) for v in c]))
        mats = []
        for f in faces:
            m = FreeCAD.Material()
            m.DiffuseColor = tuple(v / 255 for v in f)
            mats.append(m)
        o.ViewObject.ShapeAppearance = mats
    return fallback


def convert(job):
    """board STEP -> FreeCAD file with the KiCad colours (GUI importer), its parts in one App::Part "Board"; a vendor
    model (job "recolour") gets the BAC material colours instead"""
    doc = FreeCAD.newDocument("board")
    try:
        ImportGui.insert(job["convert"], doc.Name)
        if job.get("recolour"):
            n = recolour(doc, job["recolour"])
            say(f"RECOLOUR {os.path.basename(job['convert'])}" + (f" ({n} face(s) by nearest colour)" if n else ""))
        roots = [o for o in doc.Objects if not o.InList]
        part = doc.addObject("App::Part", "Board")
        part.Label = os.path.splitext(os.path.basename(job["convert"]))[0]
        for o in roots:
            part.addObject(o)
        doc.recompute()
        tmp = os.path.join(tempfile.mkdtemp(), os.path.basename(job["fcstd"]))
        doc.saveAs(tmp)
    finally:
        FreeCAD.closeDocument(doc.Name)
    shutil.move(tmp, job["fcstd"])
    os.rmdir(os.path.dirname(tmp))
    say(f"CONVERT {os.path.basename(job['fcstd'])}")


def derive(job):
    """board STEP without some of its components, and with bare pins in place of its pin headers (boards.toml
    ``derive``) -> STEP. "drop" is checked against the number of components found, by name (the start of the label)"""
    doc = FreeCAD.newDocument("derive")
    try:
        ImportGui.insert(job["derive"], doc.Name)
        parts = [o for o in doc.Objects if o.TypeId == "App::Part"]
        gone, spots = [], []
        for name, count in job["drop"].items():
            hits = [o for o in parts if o.Label.startswith(name)]
            if len(hits) != count:
                raise ValueError(f"{os.path.basename(job['derive'])}: {len(hits)} x {name}, expected {count}")
            gone += hits
            if job.get("pins") and name == job["pins"]["of"]:
                spots = [o.Shape.BoundBox if hasattr(o, "Shape") else Part.getShape(o).BoundBox for o in hits]
        board = gone[0].getParentGeoFeatureGroup()
        for o in gone:
            for c in list(o.Group):
                doc.removeObject(c.Name)
            doc.removeObject(o.Name)
        if spots:
            n, pitch, w, (z0, z1) = (job["pins"][k] for k in ("n", "pitch", "w", "z"))
            pins = []
            for bb in spots:  # one row per header, along its longer side
                along_x = bb.XLength > bb.YLength
                for i in range(n):
                    d = (i - (n - 1) / 2) * pitch
                    x, y = (bb.Center.x + d, bb.Center.y) if along_x else (bb.Center.x, bb.Center.y + d)
                    pins.append(Part.makeBox(w, w, z1 - z0, FreeCAD.Vector(x - w / 2, y - w / 2, z0)))
            o = doc.addObject("Part::Feature", "Pins")
            o.Label = "Bare pins"
            o.Shape = Part.makeCompound(pins)
            o.ViewObject.ShapeColor = tuple(job["pin_rgb"])
            board.addObject(o)
        doc.recompute()
        ImportGui.export([o for o in doc.Objects if not o.InList and o.TypeId == "App::Part"], job["step"])
        edge_colours(job["step"])
    finally:
        FreeCAD.closeDocument(doc.Name)
    say(f"DERIVE {os.path.basename(job['step'])}")


def paint(job):
    if "convert" in job:
        return convert(job)
    if "derive" in job:
        return derive(job)
    doc = FreeCAD.openDocument(job["fcstd"])
    tmp = None
    try:
        objs, boards = [], []
        for o in list(doc.Objects):
            if o.TypeId == "App::Link":
                o.ViewObject.Visibility = True  # written headless they are hidden, and the STEP marks them invisible
            if o.TypeId != "Part::Feature":
                continue
            if o.Label in job.get("boards", {}):
                boards.append(o)
                continue
            r, g, b, t = job["colours"][o.Label]
            o.ViewObject.ShapeColor = (r, g, b)
            o.ViewObject.Transparency = round(100 * t)
            if o.Label not in job["skip"]:
                objs.append(o)
        objs += [board(doc, o, job["boards"][o.Label]) for o in boards]
        doc.recompute()
        if job.get("export_root"):  # a linked assembly: its App::Part with the links (reference bodies sit outside it)
            objs = [doc.getObject(job["export_root"])]
        if job["step"]:
            ImportGui.export(objs, job["step"])
            edge_colours(job["step"])
        if job.get("save", True):
            # save() over the file would leave an .FCBak backup: save under the same name in a temporary folder
            tmp = os.path.join(tempfile.mkdtemp(), os.path.basename(job["fcstd"]))
            doc.saveAs(tmp)
    finally:
        for d in list(FreeCAD.listDocuments().values()):
            FreeCAD.closeDocument(d.Name)
    if tmp:
        shutil.move(tmp, job["fcstd"])
        os.rmdir(os.path.dirname(tmp))
    say(f"PAINT {os.path.basename(job['fcstd'])}" + (f" -> {os.path.basename(job['step'])}" if job["step"] else ""))


def main():
    # same offscreen deadlock guard as tools/drawing.py
    QtCore.QLoggingCategory.setFilterRules("*.warning=false")
    n = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/NotificationArea")
    n.SetBool("NotificationAreaEnabled", False)
    n.SetBool("NonIntrusiveNotificationsEnabled", False)
    with open(os.environ["PAINT_JOBS"], encoding="utf-8") as f:
        for job in json.load(f):
            paint(job)


guarded(main)
