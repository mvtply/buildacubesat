# SPDX-License-Identifier: CERN-OHL-S-2.0
"""EPS Heatsink Lower: payload-specific aluminium plate under the copper EPS Heatsink Upper, on the same four
M3 x 40 bolts (nuts on its bottom face), with the upper part's outline and bacBus card slots. Copper shim sheet
between the two sets the height to the payload (Manuel 2026-12-06). Aluminium, not copper: a short path close to
the source, a third of the mass; anodized, so no galvanic couple with the upper part (Manuel 2026-12-07).

cm5: three pads, one each on the BCM2712 (SoC), the LPDDR4X (RAM) and the PMIC of the CM5 on the SBC CM5 Carrier
Board v2r1, with 0.5 mm low-outgassing gap pads (Bergquist TGP 3500ULM) between, compressed to 0.4 (Manuel
2026-12-07). The carrier sits in the top groove of the PCB holders under the bay (groove centre 30 below the cell
axes). Stack from the STEPs (CM5 R5, carrier v2r1): CM5 centred on the carrier's 48 x 33 holes, carrier and CM5
solder mask tops 2.54 apart (Manuel 2026-12-06, measured), carrier 1.52 thick centred in the groove.

Frame: the bay (eps_bay.py), top face on the upper part's bottom face (no shim).
"""

from __future__ import annotations

from bac_cad import geom
from bac_cad.finish import Finish

from .. import std
from . import eps_heatsink_upper as up

NAME = "eps-heatsink-lower"
TITLE = "EPS Heatsink Lower"
VERSION = "v1r2"  # v1r2: the upper part's bacBus card slots (2026-12-08)
VARIANTS = ["cm5"]
MATERIAL = std.AL
ANODISE = std.ALL_TYPE_II
COMPENSATE = False  # sets no outside dimension: machined to finished sizes

GAP = 0.4  # gap pad 0.5 compressed by 20 %
# component tops in the bay frame (CM5 R5 STEP placed as above)
SOC = {"box": (-4.01, 12.99, -11.52, 5.48), "top": -24.30}  # BCM2712 lid 17 x 17
RAM = {"box": (-2.76, 11.74, 6.53, 16.53), "top": -25.89}  # LPDDR4X, 200-ball VFBGA 14.5 x 10
PMIC = {"box": (-20.46, -14.46, -13.57, -7.57), "top": -25.89}  # 6 x 6
P = {
    "plate_t": 3.0,
    "margin": 0.5,  # pad face beyond the component on each side
    "pad_r": 1.0,
    # pads: x0, x1, y0, y1, face z. SoC and RAM pads share one outline in plan, the width step blended with an R0.5
    # and an R0.7 each side; a step between the faces, which clears the SoC lid's edge by 0.55.
    "pads": {
        "cm5": [
            (SOC["box"][0] - 0.5, SOC["box"][1] + 0.5, SOC["box"][2] - 0.5, RAM["box"][2] - 0.5, SOC["top"] + GAP),
            (RAM["box"][0] - 0.5, RAM["box"][1] + 0.5, RAM["box"][2] - 0.5, RAM["box"][3] + 0.5, RAM["top"] + GAP),
            (PMIC["box"][0] - 0.5, PMIC["box"][1] + 0.5, PMIC["box"][2] - 0.5, PMIC["box"][3] + 0.5, PMIC["top"] + GAP),
        ]
    },
}


def z_range(p=P):
    top = up.z_range()[0]
    return top - p["plate_t"], top


def lower(variant, p=P):
    z0, z1 = z_range(p)
    r = p["pad_r"]
    soc, ram, *rest = p["pads"][variant]
    # SoC and RAM: one rounded outline down to the SoC face, the RAM part on down to its face
    x0, x1, y0, _y, zs = soc
    u0, u1, ym, y1, zr = ram
    outline = [(x0, y0), (x1, y0), (x1, ym), (u1, ym), (u1, y1), (u0, y1), (u0, ym), (x0, ym)]
    pads = [geom.chain_prism(outline, [r, r, 0.5, 0.7, r, r, 0.7, 0.5], zs, z0 + 0.5)]
    pads.append(geom.chain_prism([(u0, ym), (u1, ym), (u1, y1), (u0, y1)], [r] * 4, zr, zs + 0.5))
    pads += [
        geom.chain_prism([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], [r] * 4, zf, z0 + 0.5) for a0, a1, b0, b1, zf in rest
    ]
    return up.outline(z0, z1).fuse(pads).removeSplitter()


def build(variant, finish: Finish = Finish.NONE, p=P):
    if variant not in VARIANTS:
        raise ValueError(f"{NAME} variant {variant!r}: choose one of {', '.join(VARIANTS)}")
    return geom.solid(lower(variant, p), f"{NAME}-{variant}")


def check(shape, variant, p=P):
    out = [f"overlaps a {n}" for n, others in up.neighbours() if any(shape.common(o).Volume > 1e-3 for o in others)]
    if shape.common(up.build("18650")).Volume > 1e-3:
        out.append("overlaps the upper part")
    if not up.slots_clear(shape):
        out.append("covers a corner nut slot of the bay")
    return out


def notes(variant, stage):
    return [
        "NOTES",
        "1. Machine to the sizes of the STEP; the anodize layer is not compensated.",
        f"2. {len(up.bolts())} × Ø{up.P['hole_d']:g} through for M3; "
        f"2 × {up.P['card_slot'][0]:g} × {up.P['card_slot'][1]:g} slots through.",
        "3. Top face and pad faces flat within 0.05. Break sharp edges 0.1–0.3.",
        f"4. {std.ANODISE[ANODISE[stage]][1].split(';')[0]} after machining.",
        f"5. Pads take 0.5 mm gap pads (Bergquist TGP 3500ULM), compressed to {GAP:g}.",
    ]


def docs_url(variant):
    return f"https://bac.page/eps-hs-lower-{variant}-{VERSION}"  # short tag (bac.page 24 characters)
