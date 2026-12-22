# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Text files of a release: the ordering instructions (what to upload and pick on PCBWay's CNC form, from the
same values as the drawings: std.material, std.anodise, std.notes), the DFM report and a draft release summary
after the release summary template in bac-design templates/hardware/ (moved from bac-docs, Design 2026-12-07)."""

import re

from . import std

# PCBWay CNC form wording per material; anything else goes in as "Other" with the name from the drawing
PCBWAY_MATERIAL = {
    std.AL: "Aluminum 6061 (T6)",
    std.CU_OF: "Copper C102 (oxygen-free; C110 accepted)",
    std.CUSN8: "Bronze: Other, CuSn8 (CW453K)",
    "PEEK, unfilled": "PEEK (natural, unfilled)",
}
PCBWAY_FINISH = {
    "II-clear": "Anodizing, Type II, clear (natural)",
    "II-black": "Anodizing, Type II, black",
    "III-black": "Hard anodizing, Type III, black",
}
STAGE = {"dev": "Development", "flight": "Flight"}


def _table(rows):
    head, *body = rows
    lines = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    return lines + ["| " + " | ".join(str(c) for c in r) + " |" for r in body]


def _finish(family, variant, stage, growth):
    """(form choice, sentence on the sizes)"""
    key = std.anodise(family, variant, stage)
    if not key:
        text = std.finish_text(family, variant, stage)
        return ("As machined, no bead blasting" if text == "None" else text), "The STEP has the finished sizes."
    um = std.ANODISE[key][0]
    if getattr(family, "COMPENSATE", True):
        g = growth * um
        sizes = (
            f"The STEP has machining sizes for a {um:g} µm coating that grows {g:g} µm outward per face; "
            "anodized, the part comes out at the sizes of the drawing. Tell the shop if its coating differs."
        )
    else:
        sizes = f"The STEP has machining sizes; the {um:g} µm coating is not compensated (no fit depends on it)."
    return f"{PCBWAY_FINISH[key]}, {um:g} µm", sizes


def cnc(family, variant, stage, model, drawing, growth):
    material = std.material(family, variant, stage)
    choice, sizes = _finish(family, variant, stage, growth)
    notes = std.notes(family, variant, stage)[1:]
    threads = [n for n in notes if "M3-6H" in n or "tap M3" in n]
    out = [f"### {std.title(family)} {variant}, {STAGE[stage].lower()}", ""]
    out += _table(
        [
            ["Field", "Value"],
            ["3D file", f"`{model}`"],
            ["Drawing", f"`{drawing}`" if drawing else "none"],
            ["Material", PCBWAY_MATERIAL.get(material, f"Other: {material}")],
            ["Surface finish", choice],
            ["Tolerance", std.TOLERANCES[stage]],
            ["Threads and tapped holes", "Yes, see the notes" if threads else "No"],
        ]
    )
    out += ["", sizes, "", "Notes to paste into the order:", ""]
    out += [f"> {n}" for n in notes]
    return out + [""]


def printed(family, variant, files):
    out = [f"### {std.title(family)} {variant}, printed", ""]
    out += [f"Print in PLA (FDM) from {' or '.join(f'`{f}`' for f in files)}."]
    out += ["The clearances for printing are in the model: print at 100 %, no scaling or hole compensation.", ""]
    return out


def ordering(tag, family, items, files, date, growth=0.5):
    """ORDERING.md text. items: (variant, stage, process, model file, drawing file or None, print files)"""
    out = [f"# Ordering: {tag}", ""]
    out += [f"Release `{tag}` of [bac-structure](https://codeberg.org/buildacubesat-project/bac-structure), "]
    out[-1] += f"generated {date}. All sizes in mm. The drawings show finished sizes."
    listed = [(n, w) for n, w in files if not n.endswith(".md")]
    out += ["", "## Files", ""] + _table([["File", "What"]] + [[f"`{n}`", what] for n, what in listed]) + [""]
    made = [i for i in items if i[2] == "cnc"]
    if made:
        out += ["## CNC machining (PCBWay)", ""]
        out += ["One order line per part: upload the STEP, attach the drawing, and fill the form as below."]
        out += ["Development parts take the `-dev` files, flight parts the `-flight` files, where both exist.", ""]
        for v, stage, _p, model, drawing, _f in made:
            out += cnc(family, v, stage, model, drawing, growth)
    prints = [i for i in items if i[2] == "print"]
    if prints:
        out += ["## 3D printing", ""]
        for v, _stage, _p, _model, _drawing, pf in prints:
            out += printed(family, v, pf)
    if any(i[2] == "none" for i in items):
        out += ["## Reference bodies", "", "Keep-out volumes for CAD. They are not made.", ""]
    return "\n".join(out).rstrip() + "\n"


def print_notes(tag, family, prints, date):
    """printing notes of machined parts that also come as print files. prints: {variant: print files}"""
    out = [f"# Printing: {tag}", ""]
    out += [f"Release `{tag}` of [bac-structure](https://codeberg.org/buildacubesat-project/bac-structure), "]
    out[-1] += f"print files generated {date}. PLA (FDM), for development only: not for vibration or flight."
    out += ["", "## Files", "", *_table([["Part", "Print files"]] + [
        [f"{std.title(family)} {v}", ", ".join(f"`{f}`" for f in files)] for v, files in prints.items()
    ])]
    out += ["", "## Notes", ""]
    out += ["- The models have the finished sizes of the machined part, with no allowance for printing."]
    out += ["- Print at 100 %. Holes tend to print undersize: check them with the screws and pins before assembly."]
    if family.NAME == "rail" and "3U-chamfer" in prints:
        out += ["- The 3U rail (340.5 mm) fits a 256 × 256 mm bed only on the diagonal."]
    return "\n".join(out) + "\n"


def dfm_report(tag, rows, date):
    """DFM.md text. rows: (part name, findings, accepted {finding: reason})"""
    out = [f"# DFM report: {tag}", "", f"Generated {date}. Rules: cutters of Ø1 mm or more (inside corners "]
    out[-1] += "R ≥ 0.5), no sharp inside edges a cutter can't reach, holes of Ø1 mm or more and at most 10 × Ø deep."
    out += [""]
    for name, found, accepted in rows:
        out += [f"## {name}", ""]
        if not found:
            out += ["Within the rules.", ""]
            continue
        for f in found:
            why = next((r for k, r in accepted.items() if k in f), None)
            out.append(f"- {'Accepted' if why else '**Open**'}: {f}" + (f" ({why})" if why else ""))
        out.append("")
    return "\n".join(out).rstrip() + "\n"


REPO = "https://codeberg.org/buildacubesat-project/bac-structure"


LICENSE = "Licensed under CERN OHL-S 2.0. Source Location: https://codeberg.org/buildacubesat-project/bac-structure"  # last line of every release text (#9)


def summary(tag, family, variants, items, files, date):
    """draft of releases/<tag>.md: everything the build knows filled in, the rest in [brackets]"""
    ver = std.version(family, variants[0])
    m = re.fullmatch(r"v(\d+)r(\d+)", ver)  # the template's [vXrX.X] and [vXrX+1]
    patch, nxt = (f"{ver}.1", f"v{m[1]}r{int(m[2]) + 1}") if m else ("[vXrX.X]", "[vXrX+1]")
    names = [n for n, _w in files]
    hows = {i[2] for i in items}

    def has(ext, what):
        return f"Included ({what})" if any(n.endswith(ext) for n in names) else "Not Included"

    sized = any(n.endswith(("-dev-model.step", "-flight-model.step")) for n in names)
    step = "STEP" + (", -dev and -flight machining sizes" if sized else "")
    order = "Included (PCBWay: MD)" if "cnc" in hows else ("Included (MD)" if "print" in hows else "Not Included")
    out = [
        f"![3D Render]({REPO}/releases/download/{tag}/bac-{tag}-render.webp)",
        "",
        f"## {ver} – {date}",
        "",
        "**Subsystem**: Structure  ",
        "**Status**: `TESTING`  ",
        f"**Docs**: [bac.page/{tag}](https://bac.page/{tag})",
        "",
        "### Overview",
        "",
        f"* [What the {std.title(family)} does. 1–3 sentences.]",
        f"* Variants: {', '.join(variants)}.",
        "",
        f"### Changes in {ver}",
        "",
        "* [First release from the scripted FreeCAD generator; list the changes from the previous release.]",
        "",
        "### Manufacturing / Assembly",
        "",
        f"* Version: {ver}",
        "* Tested: No",
        "* Notes:",
    ]
    for v, stage, how, _m, _d, _f in items:
        if how == "cnc":
            fin = std.finish_text(family, v, stage)
            fin = "" if fin == "None" else f"; {fin}"  # no finish (bronze, PEEK): the material only
            out.append(f"    * {v}, {stage}: {std.material(family, v, stage)}{fin}")
        elif how == "print":
            out.append(f"    * {v}: {std.material(family, v, stage)}")
    out += [f"    * {v}, fdm: {std.PLA}" for v in variants if v in getattr(family, "PRINTS", [])]
    out += [
        "",
        "### Compatibility",
        "",
        "* [Compatible parts, e.g. Rail v3r1 (1.5 mm shim slots).]",
        "",
        "### Files in This Release",
        "",
        f"* 3D Model: {has('.step', step)}",
        f"* Drawings: {has('.pdf', 'PDF')}",
        f"* Print files: {has('.3mf', '3MF, STL')}",
        f"* Ordering instructions: {order}",
        *(["* Printing notes: Included (MD)"] if "cnc" in hows and f"bac-{tag}-printing.md" in names else []),
        f"* 3D Render: {has('.webp', 'WebP')}",
        "",
        "### Version Control",
        "",
        f"* [Repo]({REPO})",
        f"* [Commit `hash`]({REPO}/commit/hash)",
        f"* [Design files at this tag]({REPO}/src/tag/{tag})",
        "",
        "### Notes",
        "",
        "* [Anything a builder should know that fits nowhere else, or delete the bullet.]",
        "",
        "### Testing Progress, Bugs and Future Enhancements",
        "",
        f"### {ver} Test Report",
        "",
        "**Deferred**",
        "",
        "* [Open tests, each with its issue.]",
        "",
        f"### {patch} Hardware Patch",
        "",
        "* [Rework on built parts, or None.]",
        "",
        f"### {nxt} To-Do",
        "",
        "**Bug Fixes**",
        "",
        "* [Each with its issue.]",
        "",
        "**Enhancements**",
        "",
        "* [Each with its issue.]",
        "",
        "### Revision History",
        "",
        "| Version | Date | Summary |",
        "|---|---|---|",
        f"| {ver} | {date} | [Summary] |",
        "",
        LICENSE,
    ]
    return "\n".join(out) + "\n"
