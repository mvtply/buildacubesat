# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Build the files of a release: models, drawings, ORDERING.md, DFM.md and checksums, one folder per tag.

Run from the repository root with FreeCAD's command-line interpreter:

    PART=rail VARIANT=2U-chamfer freecadcmd generator/release.py
    PART=eps-bay RECORD=yes freecadcmd generator/release.py

PART      part family
VARIANT   variants, or "all" (default); the variants that share a release tag are always built together
OUT       output folder (default ./fabrication/release); files go to OUT/<tag>/
RECORD    yes: store the geometry fingerprints in generator/fingerprints/<part>.json; do this when you tag.
          A recorded variant whose geometry differs fails the build: bump its version instead
DRAWINGS  yes (default) | no; drawings start the FreeCAD GUI offscreen (FREECAD_GUI if it isn't next to freecadcmd)
GROWTH    share of the anodise coating that grows outward (default 0.5)

A part with open DFM findings still builds; DFM.md lists them, and the run ends with their count.
"""

import hashlib
import os
import subprocess
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
for _p in (_here, os.path.join(_here, "vendor")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bac_cad import export, settings  # noqa: E402
from bac_cad.geom import BuildError  # noqa: E402
from bac_cad.run import guarded, say  # noqa: E402

from bac_structure import dfm, ordering, parts, released, std  # noqa: E402

WHAT = {"step": "3D model", "3mf": "print file", "stl": "print file (mesh)"}


def drawings(family, variants, out):
    from bac_structure.assembly import gui_binary

    tool = os.path.join(_here, "tools", "drawing.py")
    env = dict(os.environ, PART=family.NAME, VARIANT=",".join(variants), FINISH="all", OUT=out)
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    run = subprocess.run([gui_binary(), tool], env=env, capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise BuildError(f"drawings failed (exit {run.returncode}):\n{run.stdout[-1500:]}\n{run.stderr[-1500:]}")


def write(fmt, shape, path, stem):
    if fmt == "step":
        export.step(shape, path, stem)
    elif fmt == "3mf":
        export.threemf(shape, path)
    else:
        export.stl(shape, path)


def release(family, tag, variants, out, growth, prints, record):
    """build one tag into ``out``; returns (problems, open DFM findings)"""
    os.makedirs(out, exist_ok=True)
    problems, items, files, dfm_rows, drawn = [], [], [], [], []
    accepted = getattr(family, "DFM_ACCEPTED", {})
    for v in variants:
        nominal = family.build(v, std.Finish.NONE)
        problems += [f"{v}: {m}" for m in family.check(nominal, v)]
        title = f"{std.title(family)} {v}"
        done = set()
        for stage in std.stages(family, v):
            how = std.process(family, v, stage)
            fin = std.finish(family, v, stage, growth) if how == "cnc" else std.Finish.NONE
            stem = std.stem(family, v, fin) + "-model"
            shape = nominal if fin.is_nominal else family.build(v, fin)
            made = []
            for fmt in ["step"] + (["3mf", "stl"] if how == "print" else []):
                name = f"{stem}.{fmt}"
                made.append(name)
                if name in done:
                    continue
                done.add(name)
                write(fmt, shape, os.path.join(out, name), stem)
                note = {"dev": ", for Type II", "flight": ", for flight"}.get(fin.tag(), "") if fmt == "step" else ""
                files.append((name, f"{title}: {WHAT[fmt]}{note}"))
                if fmt == "step":
                    key = stem.removesuffix("-model")
                    problems += released.changes(prints, key, shape)
                    if key not in prints and record:
                        prints[key] = released.measure(shape, key)
                    say(
                        f"PART {name:56s} vol {shape.Volume:10.2f}  {'recorded' if key in prints else 'no fingerprint'}"
                    )
            pdf = None
            if how != "none":
                pdf = f"{std.stem(family, v)}-{stage}-drawing.pdf"
                files.append((pdf, f"{title}: drawing, {ordering.STAGE[stage].lower()}"))
                drawn.append(v)
            items.append((v, stage, how, made[0], pdf, made[1:] or made))
        if any(i[0] == v and i[2] == "cnc" for i in items):
            dfm_rows.append((title, dfm.findings(nominal), accepted))
    if drawn and settings.env_bool("DRAWINGS", True):
        drawings(family, list(dict.fromkeys(drawn)), out)
        missing = [n for n, _w in files if n.endswith(".pdf") and not os.path.isfile(os.path.join(out, n))]
        problems += [f"drawing {n} was not written" for n in missing]
    date = time.strftime("%Y-%m-%d")
    docs = {"ORDERING.md": ordering.ordering(tag, family, items, files, date, growth)}
    if dfm_rows:
        docs["DFM.md"] = ordering.dfm_report(tag, dfm_rows, date)
    for name, text in docs.items():
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(text)
    sums = []
    for name in sorted([n for n, _w in files] + list(docs)):
        path = os.path.join(out, name)
        if os.path.isfile(path):
            with open(path, "rb") as f:
                sums.append(f"{hashlib.sha256(f.read()).hexdigest()}  {name}")
    with open(os.path.join(out, "SHA256SUMS"), "w", encoding="utf-8") as f:
        f.write("\n".join(sums) + "\n")
    opened = [f"{n}: {f}" for n, found, acc in dfm_rows for f in found if not any(k in f for k in acc)]
    return problems, opened


def main():
    t0 = time.time()
    family = parts.get(settings.env_str("PART", "rail"))
    wanted = settings.env_list("VARIANT", ["all"])
    root = settings.env_str("OUT", os.path.normpath(os.path.join(_here, "..", "fabrication", "release")))
    record = settings.env_bool("RECORD", False)
    growth = settings.env_float("GROWTH", 0.5)
    prints = released.load(family)
    tags = {}
    for v in family.VARIANTS:
        tags.setdefault(std.release(family, v), []).append(v)
    picked = [t for t, vs in tags.items() if wanted == ["all"] or set(vs) & set(wanted)]
    unknown = set(wanted) - set(family.VARIANTS) - {"all"}
    if unknown:
        raise BuildError(f"unknown variant(s) {', '.join(sorted(unknown))}")
    failed, opened = [], 0
    for tag in picked:
        say(f"RELEASE {tag}  -> {os.path.join(root, tag)}")
        problems, found = release(family, tag, tags[tag], os.path.join(root, tag), growth, prints, record)
        for msg in problems:
            say(f"  CHECK FAILED {msg}")
        for msg in found:
            say(f"  DFM {msg}")
        failed += problems
        opened += len(found)
    if failed:
        raise BuildError(f"{len(failed)} check(s) failed")
    if record:
        released.save(family, prints)
        say(f"FINGERPRINTS {released.path(family)}")
    say(f"DONE {len(picked)} release(s), {opened} open DFM finding(s), in {time.time() - t0:.0f} s")


guarded(main)
