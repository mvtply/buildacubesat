# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Compare a rebuilt part with its original: volumes, and where the two differ.

    NEW=fabrication/rail-1U-chamfer.step ORIG=/path/to/original.step freecadcmd generator/tools/compare.py

Prints the volume of each, the shared volume, and the solids of (new - original) and (original - new) with
their bounding boxes, largest first. Both files must be in the same frame.
"""

import os
import sys

import Part


def say(*a):
    print(*a)
    sys.stdout.flush()


def pieces(shape, label, n=25):
    sol = sorted(shape.Solids, key=lambda s: -s.Volume)
    say(f"  {label}: {shape.Volume:.3f} mm3 in {len(sol)} pieces")
    for s in sol[:n]:
        bb = s.optimalBoundingBox()
        say(
            f"    {s.Volume:9.4f}  x {bb.XMin:8.3f} {bb.XMax:8.3f}  y {bb.YMin:8.3f} {bb.YMax:8.3f}"
            f"  z {bb.ZMin:8.3f} {bb.ZMax:8.3f}"
        )


def main():
    new, orig = Part.read(os.environ["NEW"]), Part.read(os.environ["ORIG"])
    say(f"new  {os.environ['NEW']}: vol {new.Volume:.3f}")
    say(f"orig {os.environ['ORIG']}: vol {orig.Volume:.3f}")
    # faces that coincide in both models can make OpenCascade's booleans return nothing; a larger fuzzy value helps
    for fuzzy in (1e-4, 1e-3, 1e-2):
        common = new.common(orig, fuzzy)
        if common.Volume > 0.5 * orig.Volume:
            break
    say(f"common {common.Volume:.3f}  ({100 * common.Volume / orig.Volume:.3f} % of the original, fuzzy {fuzzy:g})")
    pieces(new.cut(orig, fuzzy), "new - orig", int(os.environ.get("N", "25")))
    pieces(orig.cut(new, fuzzy), "orig - new", int(os.environ.get("N", "25")))


try:
    main()
except Exception as ex:
    import traceback

    traceback.print_exc()
    say(f"FAILED: {ex}")
    os._exit(1)
os._exit(0)
