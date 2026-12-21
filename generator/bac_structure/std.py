# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Standards and bought parts shared by the part families.

CDS = CubeSat Design Specification Rev. 14.1 (2022-02-09). Section numbers are given where a value comes
from the text; page references still to be checked against the PDF.
"""

import re

from bac_cad.finish import Finish

# ---------------- CDS 14.1 ----------------
# Rail length per size (mm), tolerance +-0.1. A table, not a formula: 1.5U is 170.2 in CDS 14.1, and 4U
# (not covered by CDS 14.1) is BAC's 4 x 113.5.
RAIL_LENGTH = {"1U": 113.5, "1.5U": 170.2, "2U": 227.0, "3U": 340.5, "4U": 454.0}
RAIL_LENGTH_TOL = 0.1
RAIL_EDGE_R_MIN = 1.0  # CDS 14.1: rail edges rounded to R >= 1 mm (the fillet variant meets it)
RAIL_CONTACT_MIN = 8.5  # CDS 14.1: minimum rail width in contact with the deployer
ENVELOPE_XY = 100.0  # CDS 14.1: 100.0 +-0.1 across the rails
# CDS 14.1 mass limit (kg) and centre of gravity: within 2 cm of the geometric centre in x and y, and within
# this many cm in z. 4U is not covered by CDS 14.1. To be checked against the PDF.
MASS_MAX = {"1U": 2.00, "1.5U": 3.00, "2U": 4.00, "3U": 6.00}
COG_XY = 2.0
COG_Z = {"1U": 2.0, "1.5U": 3.0, "2U": 4.5, "3U": 7.0}

# ---------------- fasteners and pins ----------------
M3_CLEARANCE = 3.5  # through hole for M3 (ISO 273 medium is 3.4; BAC uses 3.5)
M3_TAP_DRILL = 2.5  # ISO 261 coarse thread, 0.5 pitch
DOWEL_2_5 = 2.515  # ISO 2338 h8 dia 2.5 pin: finished hole for a light press fit
M3_LENGTHS = (4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 35, 40)  # stock lengths, ISO 4762 / ISO 7380
M3_ENGAGE_MIN = 4.5  # thread engagement in aluminium, 1.5 d (provisional rule)
M3_NUT_H = 2.4  # ISO 4032
WASHER_H = 0.5  # ISO 7092 M3 (6 mm OD, fits the rail counterbores): one under a head or a nut adds this to the grip
M3_PITCH = 0.5
TIP_CLEAR = 0.5  # screw tip to the end of a thread or a face behind it
NUT_TIP_OUT = 2.0  # EPS bay standoff bolts (30 mm): the tip may stand this far below the bay (Manuel 2026-12-05)
HEATSINK_TIP_OUT = 4.0  # standoff bolts through the split heatsink: M3 x 40, 3.15 past the nut (Manuel 2026-12-06)
END_PIECE_BOLT = 14  # rail to end frame / cap / plate, as in the README: proven on 102 v2r1 rails (Manuel 2026-12-09)

# ---------------- drawings ----------------
# Title block values; the field rule follows the Project & Tooling Guide (company = legal entity).
DRAWING = {
    "company": "nihil.space GmbH",
    "designer": "Manuel Imboden",
    "license": "CERN-OHL-S 2.0",
    "url": "buildacubesat.space",
}
# General tolerances per build stage (Manuel 2026-12-02)
TOLERANCES = {"dev": "ISO 2768-m", "flight": "ISO 2768-f"}

# ---------------- materials and finishes ----------------
# Names as ISO / EN give them (Manuel 2026-12-02): EN 573-3 / ISO 209 aluminium with ISO 2107 temper,
# ISO 1190-1 / EN 1652 copper alloys, ISO 1043-1 plastics.
AL = "EN AW-6061-T6 (AlMg1SiCu)"
CUSN8 = "CuSn8 (CW453K)"
CU_OF = "Cu-OF (CW008A)"
PEEK = "PEEK, unfilled (dev: PLA, FDM)"
PLA = "PLA, FDM"
# g/cm³ for the mass report; printed parts as solid PLA (an upper bound)
DENSITY = {
    AL: 2.70,
    CUSN8: 8.8,
    CU_OF: 8.94,
    "PEEK, unfilled": 1.30,
    PLA: 1.24,
}
# Anodise (MIL-A-8625): coating in µm and the drawing note. Dev parts are all Type II clear; flight rails are
# Type III black, flight end plates Type II black, every other flight part Type II clear (Manuel 2026-12-02).
ANODISE = {
    "II-clear": (15.0, "Anodized Type II, clear, 15 µm; sizes after anodizing"),
    "II-black": (15.0, "Anodized Type II, black, 15 µm; sizes after anodizing"),
    "III-black": (25.0, "Hard anodized Type III, black, 25 µm; sizes after anodizing"),
}
ALL_TYPE_II = {"dev": "II-clear", "flight": "II-clear"}


def _per_variant(family, attr, variant, *args, default=None):
    """a family's attribute, or the result of its function of the same name in lower case"""
    fn = getattr(family, attr.lower(), None)
    if callable(fn):
        return fn(variant, *args)
    return getattr(family, attr, default)


def anodise(family, variant, stage):
    """ANODISE key for a part at stage dev | flight, or None if the part is not anodised"""
    a = _per_variant(family, "ANODISE", variant, stage)
    return a.get(stage) if isinstance(a, dict) else a


def finish(family, variant, stage, growth=0.5):
    """machining finish for stage none | dev | flight | a coating in µm; Finish.NONE for a family with
    COMPENSATE = False (anodised, but machined to finished sizes)"""
    if not getattr(family, "COMPENSATE", True):
        return Finish.NONE
    if stage in ("dev", "flight"):
        key = anodise(family, variant, stage)
        return Finish(ANODISE[key][0], growth, stage) if key else Finish.NONE
    return Finish.parse(stage, growth)


def material(family, variant, stage=None):
    """material name; at a stage, "X (dev: Y)" gives Y for dev and X for flight"""
    m = _per_variant(family, "MATERIAL", variant, default=AL)
    if stage and " (dev: " in m:
        base, dev = m.rstrip(")").split(" (dev: ")
        return dev if stage == "dev" else base
    return m


def stages(family, variant):
    """build stages with their own drawing: printed-only parts have a dev drawing only"""
    fn = getattr(family, "stages", None)
    if callable(fn):
        return fn(variant)
    return ["dev"] if material(family, variant) == PLA else ["dev", "flight"]


def title(family):
    return getattr(family, "TITLE", family.NAME.replace("-", " ").title())


ACRONYMS = {"cm5", "eps", "fdm", "mcu", "pcb", "peek", "sbc"}
DISPLAY = {  # family NAME, variant -> name; as in the README's parts tables
    ("end", "frame"): "End Frame",
    ("end", "cap"): "End Cap",
    ("end", "plate"): "End Plate",
    ("end", "frame-antenna"): "End Frame for Antenna",
}


def display_name(family, variant):
    """part name for people (legends, tables): the title and the variant in words, acronyms in capitals, e.g.
    Rail 2U Chamfer, EPS Bay Insert Standoff FDM, EPS Heatsink Lower CM5; no version"""
    if (family.NAME, variant) in DISPLAY:
        return DISPLAY[family.NAME, variant]
    words = [w.upper() if w in ACRONYMS else w[:1].upper() + w[1:] for w in variant.split("-")]
    return " ".join([title(family), *words])


def notes(family, variant, stage):
    """drawing notes: the family's notes(variant, stage), or general ones with its extra_notes(variant)"""
    if hasattr(family, "notes"):
        return family.notes(variant, stage)
    key = anodise(family, variant, stage)
    printed = material(family, variant, stage) == PLA
    if printed:
        lines = ["All sizes are finished sizes; the FDM clearances are in the model. Print from the 3MF or STEP."]
    elif key and getattr(family, "COMPENSATE", True):
        lines = ["All sizes are finished sizes, after anodizing. Machine from the matching -dev or -flight STEP."]
    elif key:
        lines = ["Machine to the sizes of the STEP; the anodize layer is not compensated."]
    else:
        lines = ["Machine from the STEP."]
    lines += family.extra_notes(variant) if hasattr(family, "extra_notes") else []
    if key:
        lines.append(f"{ANODISE[key][1].split(';')[0]} after machining. Break sharp edges 0.1–0.3.")
    elif not printed:
        lines.append("Break sharp edges 0.1–0.3.")
    return ["NOTES"] + [f"{i}. {t}" for i, t in enumerate(lines, 1)]


def finish_text(family, variant, stage):
    """title block finish: the anodize, and whether the sizes include it"""
    if hasattr(family, "finish_text"):
        return family.finish_text(variant, stage)
    key = anodise(family, variant, stage)
    if not key:
        return "None"
    text = ANODISE[key][1]
    return text if getattr(family, "COMPENSATE", True) else text.split(";")[0] + "; not compensated"


def version(family, variant):
    vs = getattr(family, "VERSIONS", None)
    return vs[variant] if vs and variant in vs else family.VERSION


FREECAD_MAJOR = 26  # the FreeCAD version the files are written with: folder freecad26/ (FreeCAD 26.3)


def folder(family, variant):
    """the part's folder under freecad26/: its release tag without the version"""
    return re.sub(r"-v\d+r\d+$", "", release(family, variant))


def tag_version(tag):
    """vNrM at the end of a release tag"""
    m = re.search(r"-(v\d+r\d+)$", tag)
    if not m:
        raise ValueError(f"release tag {tag!r} ends in no vNrM")
    return m[1]


def release(family, variant):
    """release tag of a variant: the name of its docs page, which variants released together share"""
    if hasattr(family, "docs_url"):
        return family.docs_url(variant).rsplit("/", 1)[1]
    return f"{family.NAME}-{variant}-{version(family, variant)}"


def is_reference(family, variant):
    """a reference body for CAD (keep-out volume), never made"""
    return hasattr(family, "drawing") and family.drawing(variant) is None


def process(family, variant, stage):
    """how the part is made at a stage: print | cnc | none (reference body)"""
    if is_reference(family, variant):
        return "none"
    return "print" if material(family, variant, stage) == PLA else "cnc"


def stem(family, variant, fin=None):
    """file name stem like the hardware releases: bac-<part>-<variant>-<vNrM>[-<finish>]"""
    tag = "" if fin is None or fin.is_nominal else f"-{fin.tag()}"
    return f"bac-{family.NAME}-{variant}-{version(family, variant)}{tag}"
