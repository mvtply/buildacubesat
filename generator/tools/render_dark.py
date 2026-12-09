# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Render the parts of an illustration folder (parts/*.step + legend.json, from bac_structure.illustration or
tools/illustrate.py) as one picture on a dark background with a soft drop shadow, no callouts or gizmo:

    ~/.local/share/uv/tools/bac-cad-preview/bin/python generator/tools/render_dark.py <folder>

Runs in bac-cad-preview's Python, like tools/callouts.py. Each part in its legend colour; items with
"own_colours" (boards from KiCad) keep the colours of their STEP.

OUT_FILE    output WebP (default <folder>/render.webp)
SIZE        px (default 1600)
BACKGROUND  hex (default 2A2A2A)
"""

import json
import os
import sys
from pathlib import Path

import numpy as np
from bac_cad_preview.camera import view_rotation
from bac_cad_preview.mesh import hex_to_rgb, load
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import callouts  # noqa: E402  (framed, merge)


def main(folder):
    folder = Path(folder)
    leg = json.loads((folder / "legend.json").read_text(encoding="utf-8"))
    rot = view_rotation(tuple(leg.get("view") or (22.5, -22.5, 0)), "ym")
    meshes = []
    for it in leg["items"]:
        rgb = hex_to_rgb(it["colour"].lstrip("#"))
        m = load(folder / it["step"], rgb)
        if not it.get("own_colours"):
            m.colors[:] = rgb
        meshes.append(m)
    img, _ = callouts.framed(callouts.merge(meshes), rot, int(os.environ.get("SIZE", "1600")))
    alpha = Image.fromarray(np.array(img)[:, :, 3])
    shadow = alpha.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.55))
    hexbg = os.environ.get("BACKGROUND", "2A2A2A").lstrip("#")
    bg = Image.new("RGBA", img.size, (*(int(hexbg[i : i + 2], 16) for i in (0, 2, 4)), 255))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(shadow)
    bg.alpha_composite(sh, (10, 14))
    bg.alpha_composite(img)
    out = os.environ.get("OUT_FILE") or str(folder / "render.webp")
    bg.convert("RGB").save(out, quality=92)
    print(f"WROTE {out}")


if __name__ == "__main__":
    main(sys.argv[1])
