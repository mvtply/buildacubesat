# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Where the generator writes (Manuel 2026-12-08, like bac-hardware's kicad10/):

    freecad26/<part>/<stem>.FCStd                     part files (tracked, git LFS), one per variant, finished sizes
    freecad26/<part>/deviation.md                     deviations from the originals (gitignored)
    freecad26/<part>/releases/<vNrM>.md               release summary (tracked) = Codeberg release text, docs source
    freecad26/<part>/releases/<vNrM>/artifacts/       exactly the files attached to the release (gitignored)
    freecad26/<part>/releases/<vNrM>/dfm-report.md    and sha256sums: local only (gitignored)
    freecad26/assembly-<config>/                      linked assembly FCStd and report.md (tracked), STEP (gitignored);
                                                      structure-only configs in assembly-<config>-structure/
    freecad26/boards/                                 board STEPs and FCStds from tools/fetch_boards.py (gitignored)

<part> is the part's release tag without its version (std.folder).
"""

from __future__ import annotations

import os

from bac_cad import fingerprint

from . import std

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FREECAD = os.path.join(ROOT, f"freecad{std.FREECAD_MAJOR}")
BOARDS = os.environ.get("BOARDS") or os.path.join(FREECAD, "boards")


def part_dir(family, variant):
    return os.path.join(FREECAD, std.folder(family, variant))


def part_file(family, variant):
    """the part's FreeCAD file: finished sizes, no anodise allowance"""
    return os.path.join(part_dir(family, variant), std.stem(family, variant) + ".FCStd")


def release_dir(family, variant):
    """freecad26/<part>/releases/<vNrM>/ of the release the variant belongs to"""
    tag = std.release(family, variant)
    return os.path.join(part_dir(family, variant), "releases", std.tag_version(tag))


def summary_file(family, variant):
    return release_dir(family, variant) + ".md"


def assembly_dir(config):
    return os.path.join(FREECAD, f"assembly-{config}")


def board_file(step):
    """the FCStd that tools/fetch_boards.py converts a board STEP into"""
    return os.path.join(BOARDS, os.path.splitext(os.path.basename(step))[0] + ".FCStd")


def write_part(family, variant, shape=None):
    """write the part file unless it already holds this geometry (FCStd files are zips with dates in them: an
    unchanged part must not show up as a change in git); returns (path, written)"""
    import FreeCAD as App
    from bac_cad import export

    path = part_file(family, variant)
    shape = shape if shape is not None else family.build(variant)
    if os.path.isfile(path):
        doc = App.openDocument(path, True)
        try:
            old = next((o.Shape for o in doc.Objects if o.TypeId == "Part::Feature"), None)
        finally:
            App.closeDocument(doc.Name)
        if old is not None and not fingerprint.compare(fingerprint.measure(old), fingerprint.measure(shape)):
            return path, False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    export.document(path, [(std.stem(family, variant), shape)])
    return path, True


def check_step(path):
    """a part STEP must read back as exactly one solid: the STEP writer drops faces it cannot write (C0 surfaces)
    and leaves an open shell that still looks fine in a viewer (End Frame for Antenna v1r3, 2026-12-09)"""
    import Part
    from bac_cad.geom import BuildError

    shape = Part.read(path)
    if len(shape.Solids) != 1 or shape.Shells and len(shape.Shells) != len(shape.Solids):
        kind = f"{len(shape.Solids)} solid(s), {len(shape.Shells)} shell(s), {len(shape.Faces)} faces"
        raise BuildError(f"{os.path.basename(path)} reads back as {kind}, not one solid")
