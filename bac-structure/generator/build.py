# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Build part variants and export them.

Run from the repository root with FreeCAD's command-line interpreter; settings come from the environment:

    PART=rail VARIANT=3U-chamfer freecadcmd generator/build.py
    PART=rail VARIANT=all FINISH=dev FORMATS=step,stl freecadcmd generator/build.py
    PART=assembly CONFIG=devkit-v1r1-3U freecadcmd generator/build.py

PART      part family (rail), or assembly
CONFIG    assembly configs in generator/assemblies, by name (full/<name> for full assemblies) or "all" (default);
          see bac_structure/assembly.py
VARIANT   one variant, a comma-separated list, or "all" (default)
FINISH    none (finished sizes, default) | dev | flight (anodise per part, see std.ANODISE) | a coating in µm
GROWTH    share of the coating that grows outward, 0..1 (default 0.5)
FORMATS   step, stl, 3mf, fcstd (default step,fcstd). fcstd: the part file freecad26/<part>/<stem>.FCStd (finished
          sizes, the solid only, no parameters, coloured by material; written only if its geometry changed); the
          others go to OUT as bac-<part>-<variant>-<vNrM>[-<finish>]-model.<ext>. Assemblies: step,fcstd into
          freecad26/assembly-<config>/: a FreeCAD file of links to the part files and freecad26/boards/ (tracked),
          report.md, the STEP (gitignored). Colours and STEP of assemblies start the FreeCAD GUI offscreen
          (FREECAD_GUI if it isn't next to freecadcmd); PAINT=no skips that, REPAINT=yes colours unchanged part
          files too
OUT       output folder for step/stl/3mf (default ./fabrication); assemblies: the folder above assembly-<config>/
          (default ./freecad26)
CHECK     run the part checks on the finished geometry (default yes); a variant that is released (see
          release.py) must also match its fingerprint in generator/fingerprints
"""

import os
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
for _p in (_here, os.path.join(_here, "vendor")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bac_cad import export, settings  # noqa: E402
from bac_cad.geom import BuildError  # noqa: E402
from bac_cad.run import guarded, say  # noqa: E402

from bac_structure import files, parts, released, std  # noqa: E402


def assemblies(out, formats):
    from bac_structure import assembly

    folder = os.path.join(_here, "assemblies")
    wanted = settings.env_list("CONFIG", ["all"])
    if wanted == ["all"]:
        full = os.path.join(folder, "full")
        wanted = sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".toml"))
        wanted += (
            sorted(f"full/{f[:-5]}" for f in os.listdir(full) if f.endswith(".toml")) if os.path.isdir(full) else []
        )
    names = wanted
    failed, jobs = [], []
    for n in names:
        problems, js = assembly.write(os.path.join(folder, f"{n}.toml"), out, formats, say)
        failed += [f"{n}: {m}" for m in problems]
        jobs += js
    jobs = sorted(jobs, key=lambda j: "export_root" in j)  # part files first: the assemblies show their colours
    if settings.env_bool("PAINT", True):
        assembly.paint(jobs, say)
    if failed:
        raise BuildError(f"{len(failed)} assembly check(s) failed")
    return len(names)


def main():
    t0 = time.time()
    if settings.env_str("PART", "rail") == "assembly":
        formats = settings.env_list("FORMATS", ["step", "fcstd"])
        out = settings.env_str("OUT", files.FREECAD)
        os.makedirs(out, exist_ok=True)
        n = assemblies(out, formats)
        say(f"DONE {n} assembly config(s) in {time.time() - t0:.0f} s")
        return
    family = parts.get(settings.env_str("PART", "rail"))
    wanted = settings.env_list("VARIANT", ["all"])
    variants = family.VARIANTS if wanted == ["all"] else wanted
    stage = settings.env_str("FINISH", "none").strip().lower()
    growth = settings.env_float("GROWTH", 0.5)
    formats = settings.env_list("FORMATS", ["step", "fcstd"])
    out = settings.env_str("OUT", os.path.normpath(os.path.join(_here, "..", "fabrication")))
    os.makedirs(out, exist_ok=True)
    say(f"BUILD {family.NAME}  finish {stage}  -> {out}")
    failed, jobs = [], []
    prints = released.load(family)
    for v in variants:
        t = time.time()
        finish = std.finish(family, v, stage, growth)
        shape = family.build(v, finish)
        stem = std.stem(family, v, finish) + "-model"
        for fmt in formats:
            path = os.path.join(out, f"{stem}.{fmt}")
            if fmt == "step":
                export.step(shape, path, stem)
                files.check_step(path)
            elif fmt == "stl":
                export.stl(shape, path)
            elif fmt == "3mf":
                export.threemf(shape, path)
            elif fmt == "fcstd":
                if not finish.is_nominal:
                    continue  # the part file holds the finished sizes only
                fpath, written = files.write_part(family, v, shape)
                say(f"  {os.path.relpath(fpath, files.ROOT)} {'written' if written else 'unchanged'}")
                if written or settings.env_bool("REPAINT", False):
                    from bac_structure import assembly

                    jobs.append(assembly.part_job(fpath, family, v))
            else:
                raise BuildError(f"unknown format {fmt!r}")
        problems = []
        if settings.env_bool("CHECK", True):
            ref = shape if finish.is_nominal else family.build(v, std.Finish.NONE)
            problems = family.check(ref, v) + released.changes(prints, std.stem(family, v, finish), shape)
        say(f"PART {stem:48s} vol {shape.Volume:10.2f}  faces {len(shape.Faces):4d}  {time.time() - t:5.1f} s")
        for msg in problems:
            say(f"  CHECK FAILED {msg}")
        failed += [f"{v}: {m}" for m in problems]
    if jobs and settings.env_bool("PAINT", True):
        from bac_structure import assembly

        assembly.paint(jobs, say)
    if failed:
        raise BuildError(f"{len(failed)} check(s) failed")
    say(f"DONE {len(variants)} variant(s) in {time.time() - t0:.0f} s")


guarded(main)
