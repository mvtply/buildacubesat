# SPDX-License-Identifier: CERN-OHL-S-2.0
"""TechDraw PDF drawings of part variants (finished sizes), one per build stage.

TechDraw needs the GUI to export PDFs, so run the full FreeCAD app headless from the repository root:

    PART=end VARIANT=all QT_QPA_PLATFORM=offscreen freecad generator/tools/drawing.py

PART     part family
VARIANT  one variant, a comma-separated list, or "all" (default)
FINISH   dev | flight | all (default): the stages to draw; FDM-only parts have a dev drawing only
OUT      output folder (default ./fabrication)

Layout: a family's drawing(variant) gives its own views (see rail.py), or None for a reference body. Otherwise
the part is drawn in its local frame (the inverse of its place(), if it has one) in first-angle projection:
front, top below it, left view to the right, and an isometric view, at the largest standard scale that fits.
"""

import os
import re
import shutil
import sys
import tempfile
import time
from fractions import Fraction

_here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()
for _p in (_here, os.path.join(_here, "vendor")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import FreeCAD  # noqa: E402
import FreeCADGui  # noqa: E402
import Part  # noqa: E402
import TechDraw  # noqa: E402
import TechDrawGui  # noqa: E402
from bac_cad import geom, settings  # noqa: E402
from bac_cad.finish import Finish  # noqa: E402
from bac_cad.run import guarded, say  # noqa: E402
from FreeCAD import Matrix  # noqa: E402
from FreeCAD import Vector as V  # noqa: E402
from PySide import QtCore  # noqa: E402

from bac_structure import parts, std  # noqa: E402

TEMPLATE = os.path.join(_here, "tools", "templates", "bac-drawing-a3-v1r1.svg")  # tools/make_template.py
AREA = (15.0, 62.0, 405.0, 285.0)  # page region for views: x0, y0, x1, y1 (A3, title block and notes below)
GAP = 22.0  # between views, room for a dimension
SCALES = (10, 5, 4, 3, 2, 1.5, 1, 0.75, 0.5, 0.4, 0.25, 0.2)
ISO = V(1, -1, 1)
FIT = {  # field: font size, width mm, char width / size
    "title": (5.0, 120.0, 0.56),  # 0.5 let "Deployment Switch actuator v1r2" run into the border
    "drawing_number": (3.2, 67.0, 0.47),
    "docs": (2.6, 52.0, 0.5),  # 0.42 let the pocket nut insert link run out of its cell
}


# notes block below the views, left of the title block (page mm, origin bottom left); measured in the PDFs at
# text size 3: 6.95 mm line pitch, up to 1.93 mm per character (Nunito Sans)
NOTES_BOX = (14.0, 13.0, 226.0, 60.0)  # x0, y0, x1, y1
NOTES_SIZE = (3.0, 2.0)  # largest, smallest text size
PITCH, CHAR = 6.95 / 3.0, 1.93 / 3.0  # per unit text size


def wrap(line, width):
    """break a note at spaces to ``width`` characters, continuation lines indented under the text"""
    indent = " " * (len(line.split(" ", 1)[0]) + 1) if line[:1].isdigit() else ""
    out, cur = [], ""
    for word in line.split(" "):
        if cur and len(cur) + 1 + len(word) > width:
            out.append(cur)
            cur = indent + word
        else:
            cur = f"{cur} {word}" if cur else word
    return out + [cur]


def notes_layout(lines):
    """(wrapped lines, text size, centre x, centre y) so that the block stays inside NOTES_BOX"""
    x0, y0, x1, y1 = NOTES_BOX
    size = NOTES_SIZE[0]
    while True:
        width = int((x1 - x0) / (CHAR * size))
        text = [w for line in lines for w in wrap(line, width)]
        h = len(text) * PITCH * size
        if h <= y1 - y0 or size <= NOTES_SIZE[1]:
            break
        size = round(size - 0.1, 2)
    w = max(len(s) for s in text) * CHAR * size
    return text, size, x0 + w / 2, y1 - h / 2


def template(texts, folder):
    """copy of TEMPLATE with the font of long title and docs texts shrunk to fit their cells"""
    svg = open(TEMPLATE, encoding="utf-8").read()
    for k, (size, width, ratio) in FIT.items():
        fit = min(size, width / (ratio * max(1, len(texts.get(k, "")))))
        old = re.search(rf'font-size:[0-9.]+px[^>]*freecad:editable="{k}"', svg).group(0)
        svg = svg.replace(old, old.replace(f"font-size:{size:g}px", f"font-size:{fit:.2f}px"))
    path = os.path.join(folder, "template.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    return path


def settle(doc, seconds=240.0):
    """recompute and let TechDraw finish its background hidden-line removal: no object touched and every view
    with edges"""
    t = time.time()
    doc.recompute()
    views = [o for o in doc.Objects if o.isDerivedFrom("TechDraw::DrawViewPart")]
    while time.time() - t < seconds:
        FreeCADGui.updateGui()
        time.sleep(0.2)
        if not any("Touched" in o.State for o in doc.Objects) and all(v.getVisibleEdges() for v in views):
            FreeCADGui.updateGui()
            time.sleep(1.0)
            break
    else:
        missing = [v.Name for v in views if not v.getVisibleEdges()]
        raise RuntimeError(f"views not ready after {seconds:.0f} s: {missing}")
    say(f"  settled in {time.time() - t:.0f} s")


def local(family, shape):
    """shape in the family's local frame: the inverse of place() when the family has one"""
    place = getattr(family, "place", None)
    if not callable(place):
        return shape
    o = place(Part.Vertex(0, 0, 0)).Point
    e = [place(Part.Vertex(*u)).Point - o for u in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    m = Matrix(e[0].x, e[1].x, e[2].x, o.x, e[0].y, e[1].y, e[2].y, o.y, e[0].z, e[1].z, e[2].z, o.z, 0, 0, 0, 1)
    out = shape.copy()
    out.transformShape(m.inverse(), True)
    return out


def iso_size(shape):
    """width and height of the isometric view per unit scale"""
    bb = shape.BoundBox
    d = V(ISO)
    d.normalize()
    xd = V(0, 0, 1).cross(d)
    xd.normalize()
    yd = d.cross(xd)
    pts = [V(x, y, z) for x in (bb.XMin, bb.XMax) for y in (bb.YMin, bb.YMax) for z in (bb.ZMin, bb.ZMax)]
    us, vs = [q.dot(xd) for q in pts], [q.dot(yd) for q in pts]
    return max(us) - min(us), max(vs) - min(vs)


def standard(shape):
    """first-angle layout: (scale, views); view = dict(name, dir, xdir, x, y, scale, label, dims)"""
    bb = shape.BoundBox
    X, Y, Z = bb.XLength, bb.YLength, bb.ZLength
    x0, y0, x1, y1 = AREA
    iw, ih = iso_size(shape)

    def fits(k):
        return (X + Y) * k + 3 * GAP + 0.4 * iw * k <= x1 - x0 and (Z + Y) * k + 3 * GAP <= y1 - y0

    s = next((k for k in SCALES if fits(k)), SCALES[-1])
    bw, bh = (X + Y) * s + GAP, (Z + Y) * s + GAP  # the three views
    left = x0 + GAP
    top = y1 - GAP - max(0.0, (y1 - y0 - 2 * GAP - bh) / 2)
    cx0, cx1 = left + X * s / 2, left + X * s + GAP + Y * s / 2
    cy0, cy1 = top - Z * s / 2, top - Z * s - GAP - Y * s / 2
    # isometric view right of the left view or below it, wherever it gets the larger standard scale up to s
    regions = [
        (left + bw + GAP, x1 - GAP, y0 + GAP, y1 - GAP),
        (left + X * s + GAP, x1 - GAP, y0 + GAP, top - Z * s - GAP),
    ]
    k, iso = None, None
    for rx0, rx1, ry0, ry1 in regions:
        kk = next((k for k in SCALES if k <= s and iw * k <= rx1 - rx0 and ih * k <= ry1 - ry0), None)
        if kk and (k is None or kk > k):
            k, iso = kk, ((rx0 + rx1) / 2, (ry0 + ry1) / 2)
    views = [
        dict(name="Front", dir=V(0, -1, 0), xdir=V(1, 0, 0), x=cx0, y=cy0, scale=s, dims=[(0, 1), (1, -1)]),
        dict(name="Top", dir=V(0, 0, 1), xdir=V(1, 0, 0), x=cx0, y=cy1, scale=s, dims=[]),
        dict(name="Left", dir=V(-1, 0, 0), xdir=V(0, -1, 0), x=cx1, y=cy0, scale=s, dims=[(0, 1)]),
    ]
    if k:
        views.append(dict(name="Iso", dir=ISO, xdir=None, x=iso[0], y=iso[1], scale=k, dims=[]))
    return s, views


def add_view(doc, page, src, v):
    o = doc.addObject("TechDraw::DrawViewPart", v["name"])
    page.addView(o)
    o.Source = [src]
    o.Direction = v["dir"]
    if v.get("xdir") is not None:
        o.XDirection = v["xdir"]
    o.ScaleType = "Custom"
    o.Scale = v["scale"]
    o.X, o.Y = v["x"], v["y"]
    o.Caption = v.get("label", "")
    return o


def half_size(o):
    """half width and half height of view o on the page, mm"""
    bb = Part.Compound(o.getVisibleEdges()).BoundBox
    return bb.XLength / 2, bb.YLength / 2  # visible edges come scaled


def extent_dim(doc, o, direction, side, tol=0.0):
    """overall extent of view o, horizontal (0, above: side 1) or vertical (1, left: side -1), optionally +-tol"""
    before = {x.Name for x in doc.Objects}
    TechDraw.makeExtentDim(o, [], direction)
    hw, hh = half_size(o)
    for d in doc.Objects:
        if d.Name not in before and d.isDerivedFrom("TechDraw::DrawViewDimension"):
            d.X, d.Y = (0.0, side * (hh + 7.0)) if direction == 0 else (side * (hw + 7.0), 0.0)
            if tol:
                d.EqualTolerance = True
                d.OverTolerance = tol
                d.FormatSpecOverTolerance = "%.1f"


def draw(family, variant, stage, out):
    spec = family.drawing(variant) if hasattr(family, "drawing") else "standard"
    if spec is None:
        say(f"{family.NAME} {variant}: reference body, no drawing")
        return None
    stem = std.stem(family, variant)
    ver = std.version(family, variant)
    shape = family.build(variant, Finish.NONE)
    if spec == "standard":
        shape = local(family, shape)
        scale, views = standard(shape)
        tol = 0.0
    else:
        scale, views, tol = spec["scale"], spec["views"], spec.get("tol", 0.0)

    tmp = tempfile.mkdtemp()
    doc = FreeCAD.newDocument("drawing")
    src = geom.add(doc, stem, shape)
    page = doc.addObject("TechDraw::DrawPage", "Page")
    tpl = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    tpl.Template = TEMPLATE
    page.Template = tpl
    say(f"{stem} {stage}: scale {scale:g}, " + ", ".join(f"{v['name']} {v['scale']:g}" for v in views))
    objs = [(add_view(doc, page, src, v), v) for v in views]
    settle(doc)
    for o, v in objs:
        for direction, side in v.get("dims", []):
            extent_dim(doc, o, direction, side, tol if v.get("tol") else 0.0)

    note = doc.addObject("TechDraw::DrawViewAnnotation", "Notes")
    page.addView(note)
    text, size, nx, ny = notes_layout(std.notes(family, variant, stage))
    note.Text = text
    note.TextSize = size
    note.Font = "Nunito Sans"
    note.TextStyle = "Normal"
    note.LineSpace = 120
    note.X, note.Y = nx, ny  # centre of the text block: its top left corner at NOTES_BOX's
    values = dict(std.DRAWING)
    values.update(
        {
            "title": f"Build a CubeSat {std.title(family)} {variant} {ver}",
            "drawing_number": f"{stem}-{stage}",
            "revision": ver,
            "scale": "{0.numerator}:{0.denominator}".format(Fraction(scale).limit_denominator(10)),
            "date": time.strftime("%Y-%m-%d"),
            "sheet": "1 / 1",
            "material": std.material(family, variant, stage),
            "finish": std.finish_text(family, variant, stage),
            "tolerances": std.TOLERANCES[stage],
            "docs": family.docs_url(variant).removeprefix("https://") if hasattr(family, "docs_url") else "",
        }
    )
    tpl.Template = template(values, tmp)
    texts = dict(tpl.EditableTexts)
    for k in texts:
        texts[k] = values.get(k, texts[k])
    tpl.EditableTexts = texts
    settle(doc)
    page.ViewObject.doubleClicked()  # the PDF printer needs the page's scene, which opening the page creates
    settle(doc)
    path = os.path.join(out, f"{stem}-{stage}-drawing.pdf")
    TechDrawGui.exportPageAsPdf(page, path)
    FreeCAD.closeDocument(doc.Name)
    shutil.rmtree(tmp, ignore_errors=True)
    say(f"PDF {path}  scale {scale:g}")
    return path


def main():
    # offscreen, a warning's notification popup deadlocks updateGui (FreeCAD 1.1): its raise() logs a Qt warning,
    # which pushes another notification under the same lock. Mute Qt warnings and the popups.
    QtCore.QLoggingCategory.setFilterRules("*.warning=false")
    n = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/NotificationArea")
    n.SetBool("NotificationAreaEnabled", False)
    n.SetBool("NonIntrusiveNotificationsEnabled", False)
    family = parts.get(settings.env_str("PART", "rail"))
    wanted = settings.env_list("VARIANT", ["all"])
    stage = settings.env_choice("FINISH", ["dev", "flight", "all"], "all")
    out = settings.env_str("OUT", os.path.normpath(os.path.join(_here, "..", "fabrication")))
    os.makedirs(out, exist_ok=True)
    for v in family.VARIANTS if wanted == ["all"] else wanted:
        for st in std.stages(family, v):
            if stage in ("all", st):
                draw(family, v, st, out)


guarded(main)
