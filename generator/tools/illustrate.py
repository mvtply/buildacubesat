# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Parts of an assembly config for an illustration, one STEP per legend item:

    CONFIG=illustrations/devkit-v1r2-2U-exploded freecadcmd generator/tools/illustrate.py

Writes OUT/parts/<nn>.step (all instances of one part file, uncoloured) and OUT/legend.json (display name,
material colour, title, variant, version, stem, quantity per item, in assembly order; the config's view, if any);
generator/tools/callouts.py renders them with numbered callouts. Reference bodies and screws are left out.
[explode] in the config moves the parts (assembly.explode).

CONFIG    config in generator/assemblies, without .toml
OUT       output folder (default freecad26/assembly-<config name>/)
"""

import json
import os
import sys
import tomllib

_here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()
for _p in (_here, os.path.join(_here, "vendor")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bac_cad import settings  # noqa: E402
from bac_cad.geom import BuildError  # noqa: E402
from bac_cad.run import guarded, say  # noqa: E402

from bac_structure import assembly, files, std  # noqa: E402


def main():
    import FreeCAD as App
    import Import

    name = settings.env_str("CONFIG", "")
    path = os.path.join(_here, "assemblies", f"{name}.toml")
    if not name or not os.path.isfile(path):
        raise BuildError(f"CONFIG={name!r}: no such config in generator/assemblies")
    with open(path, "rb") as f:
        cfg = tomllib.load(f)
    b = assembly.assemble(cfg)
    out = settings.env_str("OUT", files.assembly_dir(os.path.basename(name)))
    os.makedirs(os.path.join(out, "parts"), exist_ok=True)
    groups = {}
    for p in b.parts:
        if p.ref or p.board:
            continue
        groups.setdefault(std.stem(p.family, p.variant), []).append(p)
    legend = []
    for k, (stem, ps) in enumerate(groups.items(), 1):
        doc = App.newDocument("illustrate")
        try:
            objs = []
            for p in ps:
                o = doc.addObject("Part::Feature", "P")
                o.Label = p.name
                o.Shape = p.shape
                objs.append(o)
            step = os.path.join("parts", f"{k:02d}.step")
            Import.export(objs, os.path.join(out, step))
        finally:
            App.closeDocument(doc.Name)
        f = ps[0].family
        legend.append(
            {
                "step": step,
                "name": std.display_name(f, ps[0].variant),
                "colour": assembly.TOKENS[assembly.colour(ps[0], b)][0],
                "title": f.TITLE,
                "variant": ps[0].variant,
                "version": std.version(f, ps[0].variant),
                "stem": stem,
                "qty": len(ps),
                "instances": [p.name for p in ps],
            }
        )
        say(f"PART {k:2d} {stem:50s} x{len(ps)}")
    with open(os.path.join(out, "legend.json"), "w", encoding="utf-8") as f:
        json.dump({"config": name, "view": cfg.get("view"), "items": legend}, f, indent=2)
        f.write("\n")
    say(f"DONE {len(legend)} legend items in {out}")


guarded(main)
