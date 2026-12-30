# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Fill freecad26/boards/ (gitignored) for the full assemblies, from generator/boards.toml:

    freecadcmd generator/tools/fetch_boards.py

1. Download each board STEP from its bac-hardware release (skipped if freecad26/boards/ already holds it with the
   same sha256), check the sha256. A vendor model with no download (``local``, e.g. the Raspberry Pi CM5) has to be
   copied into the folder by hand; its sha256 is checked the same way.
2. Split the panels into their halves (entries with ``split``) and derive the variants of a board without some of its
   components (entries with ``derive``; this too needs the GUI, for the colours).
3. Convert every STEP into a FreeCAD file, freecad26/boards/<stem>.FCStd, with the KiCad colours; the linked
   assemblies point at these. The colours need the FreeCAD GUI importer, which this starts offscreen (FREECAD_GUI if
   it isn't next to freecadcmd); CONVERT=no stops after step 2. A vendor model with ``recolour`` gets the BAC material
   colours (assembly.TOKENS, Identity Guide 4.6) instead of its own; a change to boards.toml converts it again.

BOARDS    folder (default freecad26/boards)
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
    if "local" in entry:
        state = "has another sha256" if os.path.isfile(path) else "is missing"
        raise BuildError(f"{path} {state}: copy it there by hand ({entry['local']})")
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


def derive(entry, folder):
    """tools/paint.py job for a board variant: without the components in ``drop``, with bare ``pins``"""
    dv = entry["derive"]
    return {
        "derive": os.path.join(folder, dv["from"]),
        "step": os.path.join(folder, entry["file"]),
        "fcstd": os.path.join(folder, entry["file"]),  # only for the folder of the jobs file
        "drop": dv["drop"],
        "pins": dv.get("pins"),
        "pin_rgb": assembly.token_rgb("material.gold"),
    }


def stale(job):
    """the derived STEP is missing or older than its source or boards.toml"""
    out = job["step"]
    newest = max(os.path.getmtime(job["derive"]), os.path.getmtime(MANIFEST))
    return not os.path.isfile(out) or os.path.getmtime(out) < newest


def recolour(entry):
    """the entry's recolour table with the tokens resolved to RGB, for tools/paint.py"""
    rc = entry["recolour"]
    for tok in [*rc.get("labels", {}).values(), *rc.get("colours", {}).values()]:
        if tok not in assembly.TOKENS:
            raise BuildError(f"{entry['file']}: recolour token {tok!r} is not in assembly.TOKENS")
    return {
        "labels": [[rx, assembly.token_rgb(t)] for rx, t in rc.get("labels", {}).items()],
        "colours": {k: assembly.token_rgb(t) for k, t in rc.get("colours", {}).items()},
        "palette": [assembly.token_rgb(t) for t in assembly.BOARD_TOKENS],
    }


def main():
    with open(MANIFEST, "rb") as f:
        man = tomllib.load(f)
    folder = files.BOARDS
    os.makedirs(folder, exist_ok=True)
    steps = []
    for e in man["board"]:
        if "split" in e or "derive" in e:
            continue
        path, new = fetch(e, None if "local" in e else man["source"].format(**e), folder)
        say(f"BOARD {e['file']:60s} {'downloaded' if new else 'ok'}")
        steps.append(path)
    for e in man["board"]:
        if "split" in e:
            path, new = split(e, folder)
            say(f"SPLIT {e['file']:60s} {'written' if new else 'ok'}")
            steps.append(path)
    force = settings.env_bool("FORCE", False)
    derived = [derive(e, folder) for e in man["board"] if "derive" in e]
    jobs = [j for j in derived if force or stale(j)]
    if jobs:
        assembly.paint(jobs, say)
    for j in derived:
        say(f"DERIVE {os.path.basename(j['step']):60s} {'written' if j in jobs else 'ok'}")
        steps.append(j["step"])
    recolours = {os.path.join(folder, e["file"]): recolour(e) for e in man["board"] if "recolour" in e}
    jobs = []
    for step in steps:
        out = files.board_file(step)
        newer = max(os.path.getmtime(step), os.path.getmtime(MANIFEST) if step in recolours else 0)
        if force or not os.path.isfile(out) or os.path.getmtime(out) < newer:
            jobs.append({"convert": step, "fcstd": out, "recolour": recolours.get(step)})
    if jobs and settings.env_bool("CONVERT", True):
        assembly.paint(jobs, say)
    skipped = "" if settings.env_bool("CONVERT", True) else " (skipped)"
    say(f"DONE {len(steps)} board STEP(s), {len(jobs)} to convert{skipped}")


guarded(main)
