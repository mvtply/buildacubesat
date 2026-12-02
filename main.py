# SPDX-License-Identifier: MIT
"""Macros for the Build a CubeSat docs site (the mkdocs-macros-plugin format, read by Zensical).

Values that more than one page uses live in data/values.toml and reach the pages as variables –
`{{ links.discord }}`, `{{ repos.hardware.url }}` – or as the tables below. YAML is for mkdocs.yml
and the workflows only (Project & Tooling Guide, Section 2.7), so the data is TOML.

The board pages (data/boards.toml) show release summaries that live in bac-hardware, checked out
or linked at ext/bac-hardware. This module finds each board's newest summary, reads its first lines
for the top of the page and writes the rest to ext/boards/, where the page's snippet line picks it
up. The copy differs from the file in one way: nested list items are indented by four spaces, which
this site's Markdown needs and Codeberg's does not. Anything that does not fit – no summary, an
unknown status label, a relative link – stops the build with a message.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "values.toml"
BOARDS = ROOT / "data" / "boards.toml"
HARDWARE = ROOT / "ext" / "bac-hardware"
PULLED = ROOT / "ext" / "boards"

_REVISION = re.compile(r"v(\d+)r(\d+)(?:\.(\d+))?")
_FIELD = re.compile(r"\*\*(?P<key>[^*]+)\*\*:\s*(?P<value>.+?)\s*")
_RELATIVE_LINK = re.compile(r"\]\((?!https?://|mailto:|#)[^)]*\)")
_LIST_ITEM = re.compile(r"(?P<indent>[ \t]*)(?P<item>(?:[*+-]|\d+[.)])\s+\S.*)")


def _revision_key(name: str) -> tuple[int, int, int] | None:
    """`v2r4` as (2, 4, 0) and `v2r3.1` as (2, 3, 1), so revisions sort by number, not by text."""
    match = _REVISION.fullmatch(name)
    return (int(match[1]), int(match[2]), int(match[3] or 0)) if match else None


def _nest_by_four(lines: list[str]) -> list[str]:
    """List items re-indented to four spaces per level; whatever is inside a code fence stays.

    Codeberg nests an item that is indented to its parent's text (two or three spaces); the Markdown
    of this site wants four, and shows anything less as one flat list.
    """
    out: list[str] = []
    levels: list[int] = []
    fenced = False
    for line in lines:
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        item = None if fenced else _LIST_ITEM.fullmatch(line)
        if item:
            indent = len(item["indent"].expandtabs(4))
            while levels and indent < levels[-1]:
                levels.pop()
            if not levels or indent > levels[-1]:
                levels.append(indent)
            out.append("    " * (len(levels) - 1) + item["item"])
            continue
        if line.strip() and not line[0].isspace():
            levels.clear()
        out.append(line)
    return out


def _write_if_changed(path: Path, text: str) -> None:
    """Leaves an unchanged file alone, so a preview that watches the folder does not rebuild in a loop."""
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _read_board(entry: dict, labels: list[str], repo: str) -> dict:
    """One board of data/boards.toml with its newest release summary, as the pages need it."""
    folder = HARDWARE / entry["folder"] / "releases"
    found = sorted((key, path) for path in folder.glob("v*.md") if (key := _revision_key(path.stem)))
    if not found:
        raise ValueError(f"{entry['name']}: no release summary (releases/vXrX.md) in {folder}")
    path = found[-1][1]
    where = f"{entry['folder']}/releases/{path.name}"
    lines = path.read_text(encoding="utf-8").splitlines()
    starts = [number for number, line in enumerate(lines, start=1) if line.startswith("### ")]
    if not starts:
        raise ValueError(f"{where}: no '### ' heading, so the page cannot tell where the summary starts")
    head = lines[: starts[0] - 1]
    for number, line in enumerate(lines, start=1):
        if _RELATIVE_LINK.search(line):
            raise ValueError(f"{where}, line {number}: a relative link breaks on the docs site; use the full URL")
    fields = {m["key"]: m["value"] for line in head if (m := _FIELD.fullmatch(line))}
    status = fields.get("Status", "").strip("`")
    if status not in labels:
        raise ValueError(f"{where}: Status is {fields.get('Status')!r}, not a status label")
    heading = next((line[3:].strip() for line in head if line.startswith("## ")), path.stem)
    files = f"{repo}/src/branch/main/{entry['folder']}"
    _write_if_changed(PULLED / f"{entry['page']}.md", "\n".join(_nest_by_four(lines[starts[0] - 1 :])) + "\n")
    return {
        **entry,
        "release": path.stem,
        "heading": heading,
        "status": status,
        "subsystem": fields.get("Subsystem", ""),
        "superseded_by": fields.get("Superseded by", ""),
        "successor": fields.get("Successor", ""),
        "image": next((line for line in head if line.startswith("![")), ""),
        "summary_url": f"{files}/releases/{path.name}",
        "files_url": files,
        "release_url": f"{repo}/releases/tag/{entry['tag']}-{path.stem}",
        "earlier": [(p.stem, f"{files}/releases/{p.name}") for _, p in reversed(found[:-1])],
    }


def _table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def define_env(env) -> None:
    with DATA.open("rb") as handle:
        values = tomllib.load(handle)
    for name, table in values.items():
        env.variables[name] = table
    labels = [entry["label"] for entry in values["status_labels"]]
    states = {entry["label"]: entry["state"] for entry in values["status_labels"]}
    with BOARDS.open("rb") as handle:
        entries = tomllib.load(handle)["boards"]
    if not HARDWARE.is_dir():
        raise FileNotFoundError(f"{HARDWARE} is missing: link or clone bac-hardware there (README, Building the Site)")
    boards = {entry["page"]: _read_board(entry, labels, values["repos"]["hardware"]["url"]) for entry in entries}
    env.variables["boards"] = boards

    @env.macro
    def status(label: str) -> str:
        """A status label as a chip: the shape and fill of its state and the word (Interface Design Guide,
        Section 2.1). An unknown label stops the build."""
        if label not in labels:
            raise ValueError(f"{label!r} is not a status label (Project & Tooling Guide, Section 2.11)")
        return f'<span class="bac-chip bac-chip--{states[label]}"><span class="bac-chip__shape"></span>{label}</span>'

    @env.macro
    def stub(holds: str) -> str:
        """The note on a page that is not written yet, with what the page will hold."""
        return f'!!! note "This Page Is Not Written Yet"\n\n    It will hold {holds}'

    @env.macro
    def status_table() -> str:
        return _table(["Label", "Meaning"], [[status(e["label"]), e["meaning"]] for e in values["status_labels"]])

    @env.macro
    def repo_table() -> str:
        rows = [[f"[{r['name']}]({r['url']})", r["holds"], r["license"]] for r in values["repos"].values()]
        return _table(["Repository", "Holds", "License"], rows)

    @env.macro
    def fastener_table() -> str:
        rows = [[f["joint"], f["development"], f.get("flight", f["development"])] for f in values["fasteners"]]
        return _table(["Joint", "Development", "Flight"], rows)

    @env.macro
    def torque_table() -> str:
        return _table(["Joint", "Torque"], [[t["joint"], t["torque"]] for t in values["torques"]])

    @env.macro
    def board_header(page: str) -> str:
        """The top of a board page: render, revision, status and where the files are."""
        board = boards[page]
        rows = [
            f"- **Revision**: {board['heading']}",
            f"- **Status**: {status(board['status'])}",
        ]
        if board["subsystem"]:
            rows.append(f"- **Subsystem**: {board['subsystem']}")
        if board["superseded_by"]:
            rows.append(f"- **Superseded by**: {board['superseded_by']}")
        if board["successor"]:
            rows.append(f"- **Successor**: {board['successor']}")
        rows.append(
            f"- **Files**: [release {board['release']} with all files]({board['release_url']}) · "
            f"[design files and README]({board['files_url']})"
        )
        if board["earlier"]:
            links = ", ".join(f"[{name}]({url})" for name, url in board["earlier"])
            rows.append(f"- **Earlier revisions**: {links}")
        note = (
            f"The summary below is [`releases/{board['release']}.md`]({board['summary_url']}) from the board's "
            "folder in bac-hardware, pulled in when this site is built. To change it, change that file."
        )
        return "\n\n".join(part for part in (board["image"], "\n".join(rows), note) if part)

    @env.macro
    def board_table() -> str:
        rows = [
            [f"[{b['name']}]({b['page']}.md)", f"`{b['release']}`", status(b["status"]), b["subsystem"]]
            for b in boards.values()
        ]
        return _table(["Board", "Revision", "Status", "Subsystem"], rows)
