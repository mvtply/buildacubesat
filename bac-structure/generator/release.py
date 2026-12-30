# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Build the files of a release, one folder per tag: models, drawings, ordering instructions and a render to
upload (artifacts/), plus the draft of releases/<vNrM>.md, and dfm-report.md and sha256sums, which stay local.

Run from the repository root with FreeCAD's command-line interpreter:

    PART=rail VARIANT=2U-chamfer freecadcmd generator/release.py
    PART=eps-bay RECORD=only freecadcmd generator/release.py

PART      part family
VARIANT   variants, or "all" (default); the variants that share a release tag are always built together
OUT       output folder (default ./freecad26); files go to OUT/<part>/releases/<vNrM>/: the release files in
          artifacts/ (attach exactly these to the Codeberg release), dfm-report.md and sha256sums next to it, and the
          summary draft as OUT/<part>/releases/<vNrM>.md (kept if it exists: then releases/<vNrM>/summary-draft.md)
RECORD    no (default) | yes | only: store the geometry fingerprints in generator/fingerprints/<part>.json; do
          this when you tag, one tag per run. "only" writes no files: it checks that the models already in
          the release's artifacts/ have this geometry and records it, so the files you checked are the ones you upload.
          A recorded variant whose geometry differs fails the build: bump its version instead
DRAWINGS  yes (default) | no; drawings start the FreeCAD GUI offscreen (FREECAD_GUI if it isn't next to freecadcmd)
RENDERS   auto (default: if bac-cad-preview is on the PATH) | yes | no | only; one render per tag, of its first
          variant or the family's RENDER_VARIANT (in RENDER_STAGE's colours, default dev; render_face(variant): the
          side to the front; render_rotate(variant): bac-cad-preview --rotate); printed parts from the 3MF; a tag with assemblies/illustrations/<tag>-render.toml gets
          that render of several parts instead (bac_structure.illustration). "only": just the render of an existing
          release, and its line in sha256sums (models, drawings and summary untouched)
PRINTS    yes (default) | no | only; 3MF and STL (finished sizes) and printing notes of the machined variants in the
          family's PRINTS list. "only": just these files into an existing release, and their lines in sha256sums; fails
          if the geometry is not the released one (fingerprints)
GROWTH    share of the anodise coating that grows outward (default 0.5)

Tags: a family whose variants always change together has one tag for all of them (docs_url without the
variant); see the release checklist in bac-design. A part with open DFM findings still builds; dfm-report.md
lists them, and the run ends with their count.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

_here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
for _p in (_here, os.path.join(_here, "vendor")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import Part  # noqa: E402
from bac_cad import export, fingerprint, settings  # noqa: E402
from bac_cad.geom import BuildError  # noqa: E402
from bac_cad.run import guarded, say  # noqa: E402

from bac_structure import dfm, files, ordering, parts, released, std  # noqa: E402

_root = files.ROOT

WHAT = {"step": "3D model", "3mf": "print file", "stl": "print file (mesh)"}


def drawings(family, variants, out):
    from bac_structure.assembly import gui_binary

    tool = os.path.join(_here, "tools", "drawing.py")
    env = dict(os.environ, PART=family.NAME, VARIANT=",".join(variants), FINISH="all", OUT=out)
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    run = subprocess.run([gui_binary(), tool], env=env, capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise BuildError(f"drawings failed (exit {run.returncode}):\n{run.stdout[-1500:]}\n{run.stderr[-1500:]}")


def render(step, path, colour=None, face=None, rotate=None):
    """WebP render of a STEP with bac-cad-preview (bac-utils); False if the tool is missing. STEP files from
    export.step carry no colours, so ``colour`` (hex) paints the part in its material's colour; ``face``: the axis
    toward the viewer (bac-cad-preview --face); ``rotate``: "x,y,z" (--rotate, default 22.5,-22.5,0)"""
    mode = settings.env_choice("RENDERS", ["auto", "yes", "no", "only"], "auto")
    tool = shutil.which("bac-cad-preview")
    if mode == "no" or (mode == "auto" and not tool):
        return False
    if not tool:
        raise BuildError("RENDERS=yes, but bac-cad-preview is not on the PATH (bac-utils tools/bac-cad-preview)")
    tmp = tempfile.mkdtemp()
    try:
        cmd = [tool, step, "--out-dir", tmp] + (["--color", colour] if colour else []) + (["--face", face] if face else [])
        cmd += [f"--rotate={rotate}"] if rotate else []
        run = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        made = [f for f in os.listdir(tmp) if f.endswith(".webp")]
        if run.returncode or not made:
            raise BuildError(f"bac-cad-preview failed on {os.path.basename(step)}:\n{run.stderr[-1500:]}")
        shutil.move(os.path.join(tmp, made[0]), path)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return True


def step_header(path, stem):
    """author and organization in the STEP header (Project & Tooling Guide §2.3); FreeCAD writes 'Author'"""
    with open(path, encoding="latin-1") as f:
        text = f.read()
    who, org = std.DRAWING["designer"], std.DRAWING["company"]
    text, n = re.subn(
        r"FILE_NAME\('[^']*','([^']*)',\(.*?\),\(.*?\),",
        lambda m: f"FILE_NAME('{stem}','{m.group(1)}',('{who}'),('{org}'),",
        text,
        count=1,
        flags=re.S,
    )
    if not n:
        raise BuildError(f"{path}: no FILE_NAME in the STEP header")
    with open(path, "w", encoding="latin-1") as f:
        f.write(text)


def threemf_meta(path, stem):
    """title, designer, copyright and licence in the 3MF model (Project & Tooling Guide §2.3)"""
    meta = {
        "Title": stem,
        "Designer": std.DRAWING["designer"],
        "Copyright": std.DRAWING["company"],
        "LicenseTerms": std.DRAWING["license"],
    }
    tags = "".join(f'\n <metadata name="{k}">{v}</metadata>' for k, v in meta.items())
    with zipfile.ZipFile(path) as z:
        entries = [(i, z.read(i.filename)) for i in z.infolist()]
    with zipfile.ZipFile(path + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in entries:
            if info.filename.endswith(".model"):
                text = data.decode("utf-8")
                text = re.sub(r'\s*<metadata name="(Title|Designer|Copyright|LicenseTerms)">.*?</metadata>', "", text)
                data = re.sub(r"(<model[^>]*>)", lambda m: m.group(1) + tags, text, count=1).encode("utf-8")
            z.writestr(info, data)
    os.replace(path + ".tmp", path)


def write(fmt, shape, path, stem):
    if fmt == "step":
        export.step(shape, path, stem)
        step_header(path, stem)
        files.check_step(path)
    elif fmt == "3mf":
        export.threemf(shape, path)
        threemf_meta(path, stem)
    else:
        export.stl(shape, path)


def models(family, variants, growth):
    """(file stem, shape) of every STEP a release holds, as release() names them"""
    out = {}
    for v in variants:
        for stage in std.stages(family, v):
            how = std.process(family, v, stage)
            fin = std.finish(family, v, stage, growth) if how == "cnc" else std.Finish.NONE
            stem = std.stem(family, v, fin)
            if stem not in out:
                out[stem] = (v, fin)
    return [(stem, family.build(v, fin)) for stem, (v, fin) in out.items()]


def record_only(family, variants, out, growth, prints):
    """fingerprints of the models already in ``out``, after checking that they have the current geometry"""
    problems = []
    for v in variants:
        problems += [f"{v}: {m}" for m in family.check(family.build(v, std.Finish.NONE), v)]
    for stem, shape in models(family, variants, growth):
        path = os.path.join(out, "artifacts", f"{stem}-model.step")
        if not os.path.isfile(path):
            problems.append(f"{stem}: {path} is missing, run release.py without RECORD first")
            continue
        new = released.measure(shape, stem)
        diff = fingerprint.compare(released.measure(Part.read(path), stem), new)
        if diff:
            problems.append(f"{stem}: the STEP in {out} is not the current geometry, rebuild it ({'; '.join(diff)})")
        problems += released.changes(prints, stem, shape)
        prints.setdefault(stem, new)
        say(f"PART {stem:56s} vol {shape.Volume:10.2f}  recorded")
    return problems


def make_render(family, tag, variants, art, items):
    """the release render into ``art``: an illustration config of the tag (several parts), else one variant (the
    family's RENDER_VARIANT, RENDER_STAGE, render_face); printed parts from the 3MF; -> [(file, description)]"""
    from bac_structure import illustration
    from bac_structure.assembly import TOKENS, material_token

    pic = f"bac-{tag}-render.webp"
    if os.path.isfile(illustration.config_path(tag)):
        if settings.env_choice("RENDERS", ["auto", "yes", "no", "only"], "auto") != "no" and illustration.render(
            tag, os.path.join(art, pic), say
        ):
            return [(pic, f"{std.title(family)}: render")]
        say(f"  no render for {tag} (bac-cad-preview's Python not found, or RENDERS=no)")
        return []
    first = getattr(family, "RENDER_VARIANT", variants[0])
    first = first if first in variants else variants[0]
    it = next(i for i in items if i[0] == first)
    src = it[5][0] if it[2] == "print" else it[3]  # print file renders in the printed-part red
    colour = None
    if it[2] != "print":
        stages = [i[1] for i in items if i[0] == first]
        # default: the development colours, clear anodized (Manuel 2026-12-10: no black rails or end plates)
        stage = getattr(family, "RENDER_STAGE", "dev")
        stage = stage if stage in stages else stages[0]
        it = next(i for i in items if i[0] == first and i[1] == stage)
        src = it[3]
        colour = TOKENS[material_token(family, first, stage)][0]
    face = family.render_face(first) if hasattr(family, "render_face") else None
    rotate = family.render_rotate(first) if hasattr(family, "render_rotate") else None
    if render(os.path.join(art, src), os.path.join(art, pic), colour, face, rotate):
        return [(pic, f"{std.title(family)} {first}: render")]
    say(f"  no render for {tag} (bac-cad-preview not on the PATH)")
    return []


def render_items(family, variants, growth):
    """the items release() lists, by name only (no build): (variant, stage, how, model, drawing, print files)"""
    items = []
    for v in variants:
        for stage in std.stages(family, v):
            how = std.process(family, v, stage)
            fin = std.finish(family, v, stage, growth) if how == "cnc" else std.Finish.NONE
            stem = std.stem(family, v, fin) + "-model"
            made = [f"{stem}.{fmt}" for fmt in ["step"] + (["3mf", "stl"] if how == "print" else [])]
            items.append((v, stage, how, made[0], None, made[1:] or made))
    return items


def render_only(family, tag, variants, out, growth):
    """RENDERS=only: a new render into the release's artifacts/ (models unchanged), and its line in sha256sums"""
    art = os.path.join(out, "artifacts")
    sums = os.path.join(out, "sha256sums")
    if not os.path.isfile(sums):
        return [f"{out} has no release files yet: build it without RENDERS=only first"]
    made = make_render(family, tag, variants, art, render_items(family, variants, growth))
    if not made:
        return [f"no render written for {tag}"]
    pic = made[0][0]
    with open(os.path.join(art, pic), "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    with open(sums, encoding="utf-8") as f:
        lines = f.read().splitlines()
    new = f"{digest}  {pic}"
    lines = [new if ln.endswith(f"  {pic}") else ln for ln in lines] + ([] if any(ln.endswith(f"  {pic}") for ln in lines) else [new])
    with open(sums, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    say(f"  render {pic} and its sha256sums line")
    return []


def print_files(family, tag, variants, art, date, shapes=None):
    """3MF, STL and printing notes of the variants in the family's PRINTS list; -> [(file, description)]"""
    files, made = [], {}
    for v in [v for v in variants if v in getattr(family, "PRINTS", [])]:
        shape = (shapes or {}).get(v) or family.build(v, std.Finish.NONE)
        stem = std.stem(family, v) + "-model"
        made[v] = [f"{stem}.3mf", f"{stem}.stl"]
        for fmt, name in zip(("3mf", "stl"), made[v], strict=True):
            write(fmt, shape, os.path.join(art, name), stem)
            files.append((name, f"{std.title(family)} {v}: {WHAT[fmt]}, PLA"))
        say(f"PRINT {stem:55s} vol {shape.Volume:10.2f}")
    if made:
        name = f"bac-{tag}-printing.md"
        with open(os.path.join(art, name), "w", encoding="utf-8") as f:
            f.write(ordering.print_notes(tag, family, made, date))
        files.append((name, "Printing notes"))
    return files


def prints_only(family, tag, variants, out, growth, prints):
    """PRINTS=only: the print files into the release's artifacts/ (the rest unchanged), and their sha256sums lines"""
    art, sums = os.path.join(out, "artifacts"), os.path.join(out, "sha256sums")
    if not os.path.isfile(sums):
        return [f"{out} has no release files yet: build it without PRINTS=only first"]
    wanted = [v for v in variants if v in getattr(family, "PRINTS", [])]
    if not wanted:
        return [f"{tag}: no variant in the family's PRINTS list"]
    problems = []
    for stem, shape in models(family, wanted, growth):
        problems += released.changes(prints, stem, shape) if stem in prints else [f"{stem}: no fingerprint"]
    if problems:
        return problems
    os.makedirs(art, exist_ok=True)
    made = [n for n, _w in print_files(family, tag, wanted, art, time.strftime("%Y-%m-%d"))]
    with open(sums, encoding="utf-8") as f:
        lines = {ln.split(maxsplit=1)[1]: ln for ln in f.read().splitlines() if ln}
    for name in made:
        with open(os.path.join(art, name), "rb") as f:
            lines[name] = f"{hashlib.sha256(f.read()).hexdigest()}  {name}"
    with open(sums, "w", encoding="utf-8") as f:
        f.write("\n".join(lines[n] for n in sorted(lines)) + "\n")
    say(f"  {len(made)} print file(s) and their sha256sums lines")
    return []


def release(family, tag, variants, out, growth, prints, record):
    """build one tag into ``out`` (freecad26/<part>/releases/<vNrM>/); returns (problems, open DFM findings)"""
    art = os.path.join(out, "artifacts")
    os.makedirs(art, exist_ok=True)
    problems, items, files, dfm_rows, drawn, nominals = [], [], [], [], [], {}
    accepted = getattr(family, "DFM_ACCEPTED", {})
    for v in variants:
        nominal = nominals[v] = family.build(v, std.Finish.NONE)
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
                write(fmt, shape, os.path.join(art, name), stem)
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
        if hasattr(family, "dxf_shapes"):  # board outlines: the outline and holes as a DXF next to the STEP
            import Import

            name = f"{std.stem(family, v)}-edge-cuts.dxf"
            Import.writeDXFShape(family.dxf_shapes(v), os.path.join(art, name))
            files.append((name, f"{title}: outline and holes, DXF"))
    if drawn and settings.env_bool("DRAWINGS", True):
        drawings(family, list(dict.fromkeys(drawn)), art)
        missing = [n for n, _w in files if n.endswith(".pdf") and not os.path.isfile(os.path.join(art, n))]
        problems += [f"drawing {n} was not written" for n in missing]
    files += make_render(family, tag, variants, art, items)
    date = time.strftime("%Y-%m-%d")
    if settings.env_choice("PRINTS", ["yes", "no", "only"], "yes") == "yes":
        files += print_files(family, tag, variants, art, date, nominals)
    hows = {i[2] for i in items}
    docs = {}  # path -> text
    if hows - {"none"}:
        name = f"bac-{tag}-{'pcbway-ordering' if 'cnc' in hows else 'printing'}.md"
        files.append((name, "Ordering instructions" if "cnc" in hows else "Printing instructions"))
        docs[os.path.join(art, name)] = ordering.ordering(tag, family, items, files, date, growth)
    if dfm_rows:
        docs[os.path.join(out, "dfm-report.md")] = ordering.dfm_report(tag, dfm_rows, date)
    summary = out + ".md"  # releases/<vNrM>.md, tracked: never overwrite a summary that is being filled in
    if os.path.isfile(summary):
        summary = os.path.join(out, "summary-draft.md")
        say(f"  {os.path.relpath(out + '.md', _root)} exists: draft in {os.path.relpath(summary, _root)}")
    docs[summary] = ordering.summary(tag, family, variants, items, files, date)
    for path, text in docs.items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    sums = []
    for name in sorted(n for n, _w in files):
        path = os.path.join(art, name)
        if os.path.isfile(path):
            with open(path, "rb") as f:
                sums.append(f"{hashlib.sha256(f.read()).hexdigest()}  {name}")
    with open(os.path.join(out, "sha256sums"), "w", encoding="utf-8") as f:
        f.write("\n".join(sums) + "\n")
    opened = [f"{n}: {f}" for n, found, acc in dfm_rows for f in found if not any(k in f for k in acc)]
    return problems, opened


def main():
    t0 = time.time()
    family = parts.get(settings.env_str("PART", "rail"))
    wanted = settings.env_list("VARIANT", ["all"])
    root = settings.env_str("OUT", files.FREECAD)
    record = settings.env_choice("RECORD", ["no", "yes", "only"], "no")
    growth = settings.env_float("GROWTH", 0.5)
    prints = released.load(family)
    tags = {}
    for v in family.VARIANTS:
        tags.setdefault(std.release(family, v), []).append(v)
    picked = [t for t, vs in tags.items() if wanted == ["all"] or set(vs) & set(wanted)]
    unknown = set(wanted) - set(family.VARIANTS) - {"all"}
    if unknown:
        raise BuildError(f"unknown variant(s) {', '.join(sorted(unknown))}")
    if record != "no" and len(picked) > 1:
        which = "; ".join(f"{t}: {','.join(tags[t])}" for t in picked)
        raise BuildError(f"RECORD takes one tag per run, set VARIANT to the variants of one tag ({which})")
    failed, opened = [], 0
    for tag in picked:
        v0 = tags[tag][0]
        out = os.path.join(root, std.folder(family, v0), "releases", std.tag_version(tag))
        say(f"RELEASE {tag}  -> {os.path.relpath(out, _root) if out.startswith(_root) else out}")
        if record == "only":
            problems, found = record_only(family, tags[tag], out, growth, prints), []
        elif settings.env_choice("RENDERS", ["auto", "yes", "no", "only"], "auto") == "only":
            problems, found = render_only(family, tag, tags[tag], out, growth), []
        elif settings.env_choice("PRINTS", ["yes", "no", "only"], "yes") == "only":
            problems, found = prints_only(family, tag, tags[tag], out, growth, prints), []
        else:
            problems, found = release(family, tag, tags[tag], out, growth, prints, record == "yes")
        for msg in problems:
            say(f"  CHECK FAILED {msg}")
        for msg in found:
            say(f"  DFM {msg}")
        failed += problems
        opened += len(found)
    if failed:
        raise BuildError(f"{len(failed)} check(s) failed")
    if record != "no":
        released.save(family, prints)
        say(f"FINGERPRINTS {released.path(family)}")
    say(f"DONE {len(picked)} release(s), {opened} open DFM finding(s), in {time.time() - t0:.0f} s")


guarded(main)
