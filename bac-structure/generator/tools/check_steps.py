# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Check that every part STEP in the release folders reads back as exactly one solid:

    freecadcmd generator/tools/check_steps.py

Looks at freecad26/*/releases/*/artifacts/*.step (release.py checks each file it writes since 2026-12-09; this
covers files written before). Fails with a list of the files that do not.
"""

import glob
import os
import sys

_here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()
for _p in (_here, os.path.join(_here, "vendor")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bac_cad.geom import BuildError  # noqa: E402
from bac_cad.run import guarded, say  # noqa: E402

from bac_structure import files  # noqa: E402


def main():
    paths = sorted(glob.glob(os.path.join(files.FREECAD, "*", "releases", "*", "artifacts", "*.step")))
    bad = []
    for path in paths:
        try:
            files.check_step(path)
        except BuildError as ex:
            bad.append(str(ex))
            say(f"BAD  {os.path.relpath(path, files.ROOT)}: {ex}")
    say(f"DONE {len(paths)} STEP file(s), {len(bad)} not one solid")
    if bad:
        raise BuildError(f"{len(bad)} STEP file(s) are not one solid")


guarded(main)
