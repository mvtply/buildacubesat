# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Release renders of several parts of one family, exploded or assembled: assemblies/illustrations/<tag>-render.toml.

release.py uses the config of a tag, if there is one, instead of rendering a single variant:

    family = "deployment-switch"
    view = [25, 30, 0]            # kicad-cli --rotate angles (as tools/callouts.py)
    face = "ym"                   # axis toward the viewer before the rotation (default ym)
    background = "none"           # transparent with the scale gizmo, like the release renders; or a hex colour
    size = 720                    # px, as the release renders
    [[part]]
    variant = "actuator"
    move = [6.22, -6.22, 0]       # mm, baked into the geometry
    stage = "dev"                 # optional: the colours of this stage (default flight if the part has one)
    [board]                       # optional: a board from its KiCad file in bac-hardware, in its own colours
    kicad = "inhibit/deployment-switch/kicad10/bac-deployment-switch-v1.kicad_pcb"
    rotate = [[0, 1, 0, 90], [0, 0, 1, -45]]   # axis and angle (deg), in order, about the board's centre
    next_to = "cover-clamp"       # the board's centre goes to that part's (moved) centre ...
    offset = [19.52, -19.52, 0]   # ... plus this

The parts are written to OUT/parts/<nn>.step with OUT/legend.json (the format of tools/illustrate.py), then
tools/render_parts.py renders them in bac-cad-preview's Python. The board needs kicad-cli and a bac-hardware
checkout (BAC_HARDWARE, default ../bac-hardware next to this repository).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import tomllib

from bac_cad.geom import BuildError

from . import files, parts, std

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # generator/
PREVIEW_PY = os.path.expanduser("~/.local/share/uv/tools/bac-cad-preview/bin/python")


def config_path(tag):
    return os.path.join(HERE, "assemblies", "illustrations", f"{tag}-render.toml")


def _export(shape, path):
    import FreeCAD as App
    import Import

    doc = App.newDocument("illustration")
    try:
        o = doc.addObject("Part::Feature", "P")
        o.Shape = shape
        Import.export([o], path)
    finally:
        App.closeDocument(doc.Name)


def _board(b, placed, tmp):
    import FreeCAD as App
    import Part
    from FreeCAD import Vector as V

    hw = os.environ.get("BAC_HARDWARE") or os.path.join(os.path.dirname(files.ROOT), "bac-hardware")
    src = os.path.join(hw, b["kicad"])
    if not os.path.isfile(src):
        raise BuildError(f"illustration board: {src} not found (set BAC_HARDWARE)")
    if not shutil.which("kicad-cli"):
        raise BuildError("illustration board: kicad-cli is not on the PATH")
    step = os.path.join(tmp, "board.step")
    run = subprocess.run(["kicad-cli", "pcb", "export", "step", "--subst-models", "-f", "-o", step, src],
                         capture_output=True, text=True, errors="replace")
    if run.returncode or not os.path.isfile(step):
        raise BuildError(f"kicad-cli failed on {src}:\n{run.stderr[-1500:]}")
    sh = Part.read(step)
    for x, y, z, a in b.get("rotate", []):
        sh.transformShape(App.Placement(V(), App.Rotation(V(x, y, z), a)).toMatrix(), True)
    target = placed[b["next_to"]].BoundBox.Center + V(*b.get("offset", [0, 0, 0]))
    sh.transformShape(App.Placement(target - sh.BoundBox.Center, App.Rotation()).toMatrix(), True)
    return step, sh


def render(tag, out_path, say=print):
    """the exploded render of a tag into out_path (WebP); False if bac-cad-preview's Python is missing"""
    import FreeCAD as App
    from FreeCAD import Vector as V

    from .assembly import TOKENS, material_token

    with open(config_path(tag), "rb") as f:
        cfg = tomllib.load(f)
    if not os.path.isfile(PREVIEW_PY):
        return False
    family = parts.get(cfg["family"])
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "parts"))
        items, placed = [], {}
        for k, p in enumerate(cfg["part"]):
            v = p["variant"]
            sh = family.build(v).copy()
            sh.transformShape(App.Placement(V(*p.get("move", [0, 0, 0])), App.Rotation()).toMatrix(), True)
            placed[v] = sh
            step = os.path.join("parts", f"{k:02d}.step")
            _export(sh, os.path.join(tmp, step))
            stage = p.get("stage") or ("flight" if "flight" in std.stages(family, v) else "dev")
            items.append({"step": step, "name": std.display_name(family, v),
                          "colour": TOKENS[material_token(family, v, stage)][0]})
        if "board" in cfg:
            _src, sh = _board(cfg["board"], placed, tmp)
            step = os.path.join("parts", f"{len(items):02d}.step")
            _export(sh, os.path.join(tmp, step))
            items.append({"step": step, "name": "board", "colour": "#1F5C3A", "own_colours": True})
        with open(os.path.join(tmp, "legend.json"), "w", encoding="utf-8") as f:
            json.dump({"config": f"{tag}-render", "view": cfg.get("view"), "items": items}, f, indent=1)
        env = dict(os.environ, SIZE=str(cfg.get("size", 720)), BACKGROUND=cfg.get("background", "none"),
                   FACE=cfg.get("face", "ym"), OUT_FILE=out_path)
        tool = os.path.join(HERE, "tools", "render_parts.py")
        run = subprocess.run([PREVIEW_PY, tool, tmp], env=env, capture_output=True, text=True, errors="replace")
        if run.returncode or not os.path.isfile(out_path):
            raise BuildError(f"render_parts.py failed:\n{run.stdout[-800:]}\n{run.stderr[-1500:]}")
        say(f"  render from {os.path.relpath(config_path(tag), files.ROOT)}")
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
