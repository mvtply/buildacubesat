# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Write the BAC TechDraw sheet template (A3 landscape) with the logo from bac-design.

    python3 generator/tools/make_template.py            # logo from ../bac-design/assets
    LOGO=path/to/bac-logo-black-v4r1.svg python3 generator/tools/make_template.py

The title block carries the same fields as the KiCad sheets of the boards: title, company, designer, license,
URL and docs link, plus what a mechanical drawing needs (material, finish, general tolerances, scale).
"""

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.environ.get("LOGO", os.path.join(HERE, "..", "..", "..", "bac-design", "assets", "bac-logo-black-v4r1.svg"))
OUT = os.path.join(HERE, "templates", "bac-drawing-a3-v1r1.svg")

W, H = 420, 297
M = 10  # frame margin
TB_X, TB_Y, TB_W, TB_H = 230, 243, 180, 44  # title block, bottom right inside the frame
LOGO_W = 55  # logo column of the title block
LABEL = "font-family:'IBM Plex Mono',monospace;font-size:2.2px;fill:#000"
LINK = "font-family:'IBM Plex Mono',monospace;font-size:2.6px;fill:#000"
VALUE = "font-family:'Nunito Sans',sans-serif;font-size:3.2px;fill:#000"
TITLE = "font-family:'Nunito Sans',sans-serif;font-size:5px;fill:#000"
LINE = "fill:none;stroke:#000;stroke-width:0.35"
FRAME = "fill:none;stroke:#000;stroke-width:0.7"

# (label, editable name, x0, x1, row, default, style); rows are 8.8 mm from the top of the title block
X0 = TB_X + LOGO_W
CELLS = [
    ("Title", "title", X0, TB_X + TB_W, 0, "", TITLE),
    ("Drawing number", "drawing_number", X0, 355, 1, "", VALUE),
    ("Rev", "revision", 355, 380, 1, "", VALUE),
    ("Sheet", "sheet", 380, 410, 1, "1 / 1", VALUE),
    ("Material", "material", X0, 355, 2, "", VALUE),
    ("Scale", "scale", 355, 380, 2, "", VALUE),
    ("Date", "date", 380, 410, 2, "", VALUE),
    ("Finish", "finish", X0, 380, 3, "", VALUE),
    ("Tolerances", "tolerances", 380, 410, 3, "", VALUE),
    ("Designer", "designer", X0, 335, 4, "", VALUE),
    ("Company", "company", 335, 380, 4, "nihil.space GmbH", VALUE),
    ("License", "license", 380, 410, 4, "CERN-OHL-S 2.0", VALUE),
]
ROW = TB_H / 5


def logo_group(x, y, width):
    """the logo's own elements, scaled to width mm with the top left corner at (x, y)"""
    svg = open(LOGO, encoding="utf-8").read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    body = svg[svg.index("</metadata>") + len("</metadata>") : svg.rindex("</svg>")]
    s = width / vb[2]
    return f'<g id="bac_logo" transform="translate({x:g},{y:g}) scale({s:.6g})">{body}</g>', vb[3] * s


def text(x, y, value, style, editable=None, anchor="start"):
    attr = f' freecad:editable="{editable}"' if editable else ""
    return f'<text x="{x:g}" y="{y:g}" style="{style};text-anchor:{anchor}"{attr}><tspan>{value}</tspan></text>'


def main():
    out = [
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:freecad="https://www.freecad.org/wiki/index.php?title=Svg_Namespace" '
        f'width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" version="1.1">',
        "<title>Build a CubeSat Drawing Sheet A3 v1r1</title>",
        f'<rect x="{M}" y="{M}" width="{W - 2 * M}" height="{H - 2 * M}" style="{FRAME}"/>',
        f'<rect x="{TB_X}" y="{TB_Y}" width="{TB_W}" height="{TB_H}" style="{FRAME}"/>',
        f'<path d="M{X0},{TB_Y}V{TB_Y + TB_H}" style="{LINE}"/>',
    ]
    for k in range(1, 5):
        out.append(f'<path d="M{X0},{TB_Y + k * ROW:g}H{TB_X + TB_W}" style="{LINE}"/>')
    for label, name, x0, _x1, row, default, style in CELLS:
        y = TB_Y + row * ROW
        if x0 > X0:
            out.append(f'<path d="M{x0},{y:g}V{y + ROW:g}" style="{LINE}"/>')
        out.append(text(x0 + 1, y + 2.7, label, LABEL))
        out.append(text(x0 + 1, y + ROW - 1.6, default, style, name))
    logo, logo_h = logo_group(TB_X + 5, TB_Y + 5, LOGO_W - 10)
    out.append(logo)
    out.append(text(TB_X + LOGO_W / 2, TB_Y + TB_H - 7, "buildacubesat.space", LINK, "url", "middle"))
    out.append(text(TB_X + LOGO_W / 2, TB_Y + TB_H - 3, "", LINK, "docs", "middle"))
    out.append("</svg>")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"wrote {OUT} (logo {LOGO_W - 10} x {logo_h:.1f} mm)")


if __name__ == "__main__":
    main()
