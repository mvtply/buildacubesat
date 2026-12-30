# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Numbered callouts for an illustration from tools/illustrate.py, rendered like bac-cad-preview:

    ~/.local/share/uv/tools/bac-cad-preview/bin/python generator/tools/callouts.py freecad26/assembly-<config>

Runs in bac-cad-preview's Python (its renderer and STEP loader), not in FreeCAD. Writes into that folder:

    <name>.webp           the plain render (scale gizmo, no callouts)
    <name>-callouts.webp  the render with numbered callouts
    <name>-callouts.svg   the same, callouts as vectors over the embedded render
    legend.md             a table: the image on the left, the numbered legend on the right

Each callout points at the most interior pixel of what is visible of its part (one render per legend item with
only that part lit, so a hidden part is reported, not pointed at); the numbers run top to bottom.

ROTATE   kicad-cli --rotate angles (default: the config's view, else 22.5,-22.5,0 as bac-cad-preview)
FACE     axis toward the viewer before the rotation (default ym)
SIZE     output size in px (default 1440)
COLOR    one colour for all parts, e.g. B8BCC2 (default: each part's material colour from legend.json)
IMAGE    image path written into legend.md (default the callouts WebP's file name)
"""

from __future__ import annotations

import base64
import io
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from bac_cad_preview.camera import parse_rotate, view_rotation
from bac_cad_preview.gizmo import GizmoSpec, choose_unit, draw_gizmo
from bac_cad_preview.image import crop_pad_square_resize_rgba
from bac_cad_preview.mesh import Mesh, hex_to_rgb, load
from bac_cad_preview.raster import Lighting, render
from PIL import Image, ImageDraw, ImageFont

INK = "#1d2430"
R_LABEL = 0.018  # label circle radius, share of the image size
FONT = ("IBMPlexMono-SemiBold.ttf", "IBM Plex Mono 600.ttf", "DejaVuSansMono-Bold.ttf")


def font(px):
    for name in FONT:
        for d in (Path.home() / ".local/share/fonts", Path("/usr/share/fonts/truetype/dejavu")):
            if (d / name).is_file():
                return ImageFont.truetype(str(d / name), px)
    return ImageFont.load_default(px)


def merge(meshes):
    off, faces = 0, []
    for m in meshes:
        faces.append(m.faces + off)
        off += len(m.vertices)
    return Mesh(
        np.concatenate([m.vertices for m in meshes]),
        np.concatenate(faces),
        np.concatenate([m.normals for m in meshes]),
        np.concatenate([m.colors for m in meshes]),
        {"format": "step"},
    )


def framed(mesh, rot, size, edges=True):
    r = render(mesh, rot, lighting=Lighting(), edges=edges)
    f = crop_pad_square_resize_rgba(Image.fromarray(r.image, "RGBA"), size)
    return f.image, r.px_per_mm * f.scale


def erode_depth(mask):
    """per pixel: how many 4-neighbour erosions it survives (a cheap distance to the mask's edge)"""
    depth = np.zeros(mask.shape, np.int32)
    m = mask.copy()
    k = 0
    while m.any():
        k += 1
        depth[m] = k
        e = m.copy()
        e[1:, :] &= m[:-1, :]
        e[:-1, :] &= m[1:, :]
        e[:, 1:] &= m[:, :-1]
        e[:, :-1] &= m[:, 1:]
        m = e
    return depth


def dilate(mask, n):
    m = mask.copy()
    for _ in range(n):
        e = m.copy()
        e[1:, :] |= m[:-1, :]
        e[:-1, :] |= m[1:, :]
        e[:, 1:] |= m[:, :-1]
        e[:, :-1] |= m[:, 1:]
        m = e
    return m


def line_cost(occ, own, a, b):
    """model pixels of other parts the leader crosses"""
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
    xs = np.linspace(a[0], b[0], n).astype(int)
    ys = np.linspace(a[1], b[1], n).astype(int)
    return int((occ[ys, xs] & ~own[ys, xs]).sum())


def place(anchor, own, occ, taken, size, r):
    """label centre: free of the model and other labels, close, with a leader that crosses little"""
    best = None
    h, w = occ.shape
    for dist in range(int(3 * r), int(size * 0.45), int(r)):
        for k in range(36):
            ang = 2 * math.pi * k / 36
            c = (anchor[0] + dist * math.cos(ang), anchor[1] + dist * math.sin(ang))
            if not (2 * r < c[0] < w - 2 * r and 2 * r < c[1] < h - 2 * r):
                continue
            x0, x1, y0, y1 = int(c[0] - r), int(c[0] + r), int(c[1] - r), int(c[1] + r)
            if occ[y0:y1, x0:x1].any():
                continue
            if any(math.dist(c, t) < 2.6 * r for t in taken):
                continue
            score = dist + 4 * line_cost(occ, own, anchor, c)
            if best is None or score < best[0]:
                best = (score, c)
        if best and best[0] < dist:  # nothing further out can beat it
            break
    return best[1] if best else None


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    legend = json.loads((folder / "legend.json").read_text(encoding="utf-8"))
    name = folder.name.removeprefix("assembly-")
    size = int(os.environ.get("SIZE", "1440"))
    view = ",".join(f"{a:g}" for a in legend.get("view") or (22.5, -22.5, 0))
    rot = view_rotation(parse_rotate(os.environ.get("ROTATE", view)), os.environ.get("FACE", "ym"))
    items = legend["items"]
    one = os.environ.get("COLOR")
    meshes = [load(folder / it["step"], hex_to_rgb((one or it.get("colour", "B8BCC2")).lstrip("#"))) for it in items]
    whole = merge(meshes)

    base, px_per_mm = framed(whole, rot, size)
    base = draw_gizmo(base, GizmoSpec(unit_mm=choose_unit(px_per_mm), px_per_mm=px_per_mm, rot=rot, size=size))
    occ = np.array(base)[:, :, 3] > 0  # model and gizmo
    r = R_LABEL * size
    occ_d = dilate(occ, int(r * 0.4))

    anchors = []
    for k, it in enumerate(items):
        lit = [Mesh(m.vertices, m.faces, m.normals, np.full_like(m.colors, j == k)) for j, m in enumerate(meshes)]
        img, _ = framed(merge(lit), rot, size, edges=False)
        own = np.array(img)[:, :, 0] > 12
        if not own.any():
            print(f"HIDDEN {it['stem']}: not visible in this view, no callout")
            anchors.append(None)
            continue
        depth = erode_depth(own)
        y, x = np.unravel_index(np.argmax(depth), depth.shape)
        anchors.append(((float(x), float(y)), own, int(depth.max()), int(own.sum())))

    # number top to bottom, place in that order
    order = sorted((i for i, a in enumerate(anchors) if a), key=lambda i: anchors[i][0][1])
    labels, taken = {}, []
    for n, i in enumerate(order, 1):
        anchor, own, depth, area = anchors[i]
        c = place(anchor, own, occ_d, taken, size, r)
        if c is None:
            print(f"NO ROOM {items[i]['stem']}: no free spot for its callout")
            continue
        taken.append(c)
        labels[i] = (n, anchor, c)
        print(f"{n:2d} {items[i]['stem']:44s} visible {area:7d} px, depth {depth:3d}")

    out = base.copy()
    d = ImageDraw.Draw(out)
    lw = max(2, round(size / 720 * 1.5))
    f = font(round(r * 1.15))
    svg = []
    for n, a, c in labels.values():
        dx, dy = c[0] - a[0], c[1] - a[1]
        L = math.hypot(dx, dy)
        e = (c[0] - dx / L * r, c[1] - dy / L * r)
        d.line([a, e], fill=INK, width=lw)
        d.ellipse([a[0] - 2 * lw, a[1] - 2 * lw, a[0] + 2 * lw, a[1] + 2 * lw], fill=INK)
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill="white", outline=INK, width=lw)
        d.text(c, str(n), fill=INK, font=f, anchor="mm")
        svg.append(
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{e[0]:.1f}" y2="{e[1]:.1f}" '
            f'stroke="{INK}" stroke-width="{lw}"/>'
            f'<circle cx="{a[0]:.1f}" cy="{a[1]:.1f}" r="{2 * lw}" fill="{INK}"/>'
            f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r:.1f}" fill="white" stroke="{INK}" stroke-width="{lw}"/>'
            f'<text x="{c[0]:.1f}" y="{c[1]:.1f}" font-family="IBM Plex Mono, monospace" font-weight="600" '
            f'font-size="{r * 1.15:.1f}" fill="{INK}" text-anchor="middle" dominant-baseline="central">{n}</text>'
        )

    plain = folder / f"{name}.webp"
    calls = folder / f"{name}-callouts.webp"
    base.save(plain, format="WEBP", lossless=True, method=6)
    out.save(calls, format="WEBP", lossless=True, method=6)
    buf = io.BytesIO()
    base.save(buf, format="WEBP", lossless=True, method=6)
    href = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
    (folder / f"{name}-callouts.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">'
        f'<image href="{href}" width="{size}" height="{size}"/>' + "".join(svg) + "</svg>\n",
        encoding="utf-8",
    )

    rows = []
    for i in sorted(labels, key=lambda i: labels[i][0]):
        it = items[i]
        qty = f"{it['qty']} × " if it["qty"] > 1 else ""
        rows.append(f"**{labels[i][0]}** {qty}{it['name']} {it['version']}")
    image = os.environ.get("IMAGE", calls.name)
    md = [
        "| Exploded view | Parts |",
        "| :-- | :-- |",
        f'| <img src="{image}" alt="Exploded view, {name}" width="480"> | ' + "<br>".join(rows) + " |",
    ]
    (folder / "legend.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"WROTE {calls} ({calls.stat().st_size // 1024} KB, {size} px), {plain.name}, {name}-callouts.svg, legend.md")


if __name__ == "__main__":
    main()
