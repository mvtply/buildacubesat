# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Release files of the demo assemblies: one zip per assembly config with its STEP and report.

    python3 generator/tools/demo_assemblies.py [vNrM]     (default v1r3)

Plain Python, no FreeCAD. Takes the STEP and report.md that `PART=assembly CONFIG=<name> freecadcmd
generator/build.py` wrote into freecad26/assembly-<name>/ (build them first; the STEP is git-ignored) and writes
freecad26/demo-assemblies/releases/<vNrM>/artifacts/bac-<name>-assembly.zip, the render (the README's exploded 2U)
and sha256sums, like release.py does
for a part. The summary freecad26/demo-assemblies/releases/<vNrM>.md is written by hand. Configs in CONFIGS.
"""

import hashlib
import os
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FREECAD = os.path.join(ROOT, "freecad26")
# Dev Kit v1r2 and the two TVAC articles (Manuel 2026-12-10); not the Dev Kit v1r1 configs (that kit ships the
# Fusion parts)
CONFIGS = [
    "devkit-v1r2-1U-structure",
    "devkit-v1r2-1.5U-structure",
    "devkit-v1r2-2U-structure",
    "devkit-v1r2-3U-structure",
    "devkit-v1r2-4U-structure",
    "devkit-v1r2-2U",
    "devkit-v1r2-2U-cm5",
    "devkit-v1r1-1U",
    "devkit-v1r1-1U-cm5",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv):
    version = argv[0] if argv else "v1r3"
    out = os.path.join(FREECAD, "demo-assemblies", "releases", version)
    art = os.path.join(out, "artifacts")
    os.makedirs(art, exist_ok=True)
    sums = []
    for name in CONFIGS:
        folder = os.path.join(FREECAD, f"assembly-{name}")
        step = os.path.join(folder, f"bac-{name}-assembly.step")
        report = os.path.join(folder, "report.md")
        missing = [p for p in (step, report) if not os.path.isfile(p)]
        if missing:
            sys.exit(f"{name}: missing {', '.join(missing)}; build it: PART=assembly CONFIG=<name> freecadcmd generator/build.py")
        zname = f"bac-{name}-assembly.zip"
        with zipfile.ZipFile(os.path.join(art, zname), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            z.write(step, os.path.basename(step))
            z.write(report, f"bac-{name}-assembly-report.md")
        sums.append(f"{sha256(os.path.join(art, zname))}  {zname}")
        print(f"{zname:48s} {os.path.getsize(os.path.join(art, zname)) / 1e6:6.1f} MB")
    # the render: the exploded 2U of the README (tools/illustrate.py and tools/callouts.py)
    pic = f"bac-demo-assemblies-{version}-render.webp"
    shutil.copyfile(os.path.join(FREECAD, "assembly-devkit-v1r2-2U-exploded", "devkit-v1r2-2U-exploded-callouts.webp"),
                    os.path.join(art, pic))
    sums.append(f"{sha256(os.path.join(art, pic))}  {pic}")
    with open(os.path.join(out, "sha256sums"), "w", encoding="utf-8") as f:
        f.write("\n".join(sums) + "\n")
    print(f"DONE {len(CONFIGS)} zips in {os.path.relpath(art, ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
