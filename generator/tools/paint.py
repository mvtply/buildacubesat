# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Colour assembly files: needs the FreeCAD GUI, as colours live in the view providers (FCStd) and the STEP writer
takes them from there. build.py starts it after the assemblies are built:

    PAINT_JOBS=jobs.json QT_QPA_PLATFORM=offscreen freecad generator/tools/paint.py

jobs.json: [{"fcstd": path, "step": path or null, "colours": {label: [r, g, b, transparency]}, "skip": [label],
"boards": {label: {"step": path, "at": [x, y, z], "rotate": degrees, "tilt": degrees}}, "save": true,
"export_root": object name (a linked assembly: export its App::Part)}, or {"convert": board STEP, "fcstd": path}]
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


def convert(job):
    """board STEP -> FreeCAD file with the KiCad colours (GUI importer), its parts in one App::Part "Board" """
    doc = FreeCAD.newDocument("board")
    try:
        ImportGui.insert(job["convert"], doc.Name)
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


def paint(job):
    if "convert" in job:
        return convert(job)
    doc = FreeCAD.openDocument(job["fcstd"])
    tmp = None
    try:
        objs, boards = [], []
        for o in list(doc.Objects):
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
