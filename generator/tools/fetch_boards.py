# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Fill boards/ (gitignored) for the full assemblies, from generator/boards.toml:

    freecadcmd generator/tools/fetch_boards.py

1. Download each board STEP from its bac-hardware release (skipped if boards/ already holds it with the same
   sha256), check the sha256.
2. Split the panels into their halves (entries with ``split``).
3. Convert every STEP into a FreeCAD file, boards/<stem>.FCStd, with the KiCad colours; the linked assemblies point
   at these. The colours need the FreeCAD GUI importer, which this starts offscreen (FREECAD_GUI if it isn't next
   to freecadcmd); CONVERT=no stops after step 2.

BOARDS    folder (default ./boards)
FORCE     yes: convert again even if the FreeCAD file is newer than its STEP
"""

import hashlib
import os
import sys
import tomllib
import urllib.request

_here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()
for _p in (_here, os.path.join(_here, "vendor")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bac_cad import settings  # noqa: E402
from bac_cad.geom import BuildError  # noqa: E402
from bac_cad.run import guarded, say  # noqa: E402

from bac_structure import assembly, files  # noqa: E402

MANIFEST = os.path.join(_here, "boards.toml")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(entry, url, folder):
    path = os.path.join(folder, entry["file"])
    if os.path.isfile(path) and sha256(path) == entry["sha256"]:
        return path, False
    tmp = path + ".part"
    say(f"GET {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "bac-structure fetch_boards"})
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    got = sha256(tmp)
    if got != entry["sha256"]:
        os.remove(tmp)
        raise BuildError(f"{entry['file']}: sha256 {got} is not the one in boards.toml ({entry['sha256']})")
    os.replace(tmp, path)
    return path, True


def split(entry, folder):
    """one half of a panel: the solids on its side of the snap line (y in the board STEP), the solids across it
    to the half named in ``pins``; the PCB itself is cut at the snap line"""
    import FreeCAD as App
    import Import
    import Part

    sp = entry["split"]
    src = os.path.join(folder, sp["from"])
    out = os.path.join(folder, entry["file"])
    if os.path.isfile(out) and os.path.getmtime(out) >= os.path.getmtime(src):
        return out, False
    y0 = sp["snap_y"]
    doc = App.newDocument("panel")
    keep = []
    try:
        Import.insert(src, doc.Name)
        for o in doc.Objects:
            if o.TypeId == "App::Part" or not hasattr(o, "Shape") or not o.Shape.Solids:
                continue
            sh = o.Shape.copy()
            sh.Placement = o.getGlobalPlacement()
            g = sh.copy()
            g.transformShape(sh.Placement.toMatrix(), True)
            g.Placement = App.Placement()
            bb = g.BoundBox
            if o.Label.endswith("_PCB"):
                lo = Part.makeBox(1000, 500, 100, App.Vector(-500, y0 - 500, -50))
                hi = Part.makeBox(1000, 500, 100, App.Vector(-500, y0, -50))
                keep.append((o.Label, g.common(lo if sp["half"] == "ym" else hi)))
                continue
            if bb.YMin < y0 < bb.YMax:
                side = sp["pins"]
            else:
                side = "ym" if bb.Center.y < y0 else "yp"
            if side == sp["half"]:
                keep.append((o.Label, g))
    finally:
        App.closeDocument(doc.Name)
    d = App.newDocument("half")
    try:
        objs = []
        for lab, sh in keep:
            o = d.addObject("Part::Feature", "P")
            o.Label = lab
            o.Shape = sh
            objs.append(o)
        Import.export(objs, out)
    finally:
        App.closeDocument(d.Name)
    return out, True


def main():
    with open(MANIFEST, "rb") as f:
        man = tomllib.load(f)
    folder = files.BOARDS
    os.makedirs(folder, exist_ok=True)
    steps = []
    for e in man["board"]:
        if "split" in e:
            continue
        path, new = fetch(e, man["source"].format(**e), folder)
        say(f"BOARD {e['file']:60s} {'downloaded' if new else 'ok'}")
        steps.append(path)
    for e in man["board"]:
        if "split" in e:
            path, new = split(e, folder)
            say(f"SPLIT {e['file']:60s} {'written' if new else 'ok'}")
            steps.append(path)
    force = settings.env_bool("FORCE", False)
    jobs = []
    for step in steps:
        out = files.board_file(step)
        if force or not os.path.isfile(out) or os.path.getmtime(out) < os.path.getmtime(step):
            jobs.append({"convert": step, "fcstd": out})
    if jobs and settings.env_bool("CONVERT", True):
        assembly.paint(jobs, say)
    skipped = "" if settings.env_bool("CONVERT", True) else " (skipped)"
    say(f"DONE {len(steps)} board STEP(s), {len(jobs)} to convert{skipped}")


guarded(main)
