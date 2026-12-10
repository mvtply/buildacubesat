# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Render the parts of an illustration folder (parts/*.step + legend.json, from bac_structure.illustration or
tools/illustrate.py) as one picture, like a bac-cad-preview release render: transparent background with the scale
gizmo, or a solid background with a soft drop shadow; no callouts.

    ~/.local/share/uv/tools/bac-cad-preview/bin/python generator/tools/render_parts.py <folder>

Runs in bac-cad-preview's Python, like tools/callouts.py. Each part in its legend colour; items with
"own_colours" (boards from KiCad) keep the colours of their STEP.

OUT_FILE    output WebP (default <folder>/render.webp)
SIZE        px (default 720, as the release renders)
BACKGROUND  "none" (default: transparent, with the scale gizmo) or a hex colour (drop shadow, no gizmo)
FACE        axis toward the viewer before the rotation (default ym)
"""

import json
import os
import sys
from pathlib import Path

import numpy as np
from bac_cad_preview.camera import view_rotation
from bac_cad_preview.gizmo import GizmoSpec, choose_unit, draw_gizmo
from bac_cad_preview.image import write_webp
from bac_cad_preview.mesh import hex_to_rgb, load
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import callouts  # noqa: E402  (framed, merge)


def main(folder):
    folder = Path(folder)
    leg = json.loads((folder / "legend.json").read_text(encoding="utf-8"))
    rot = view_rotation(tuple(leg.get("view") or (22.5, -22.5, 0)), os.environ.get("FACE", "ym"))
    meshes = []
    for it in leg["items"]:
        rgb = hex_to_rgb(it["colour"].lstrip("#"))
        m = load(folder / it["step"], rgb)
        if not it.get("own_colours"):
            m.colors[:] = rgb
        meshes.append(m)
    size = int(os.environ.get("SIZE", "720"))
    img, px_per_mm = callouts.framed(callouts.merge(meshes), rot, size)
    bg_hex = os.environ.get("BACKGROUND", "none").lstrip("#")
    out = os.environ.get("OUT_FILE") or str(folder / "render.webp")
    if bg_hex == "none":
        img = draw_gizmo(img, GizmoSpec(unit_mm=choose_unit(px_per_mm), px_per_mm=px_per_mm, rot=rot, size=size))
        write_webp(img, Path(out))  # lossless, as bac-cad-preview
    else:
        alpha = Image.fromarray(np.array(img)[:, :, 3])
        shadow = alpha.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.55))
        bg = Image.new("RGBA", img.size, (*(int(bg_hex[i : i + 2], 16) for i in (0, 2, 4)), 255))
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sh.putalpha(shadow)
        bg.alpha_composite(sh, (10, 14))
        bg.alpha_composite(img)
        bg.convert("RGB").save(out, quality=92)
    print(f"WROTE {out}")


if __name__ == "__main__":
    main(sys.argv[1])
