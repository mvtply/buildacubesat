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
unknown status label, a relative link – stops the build with a message. A board that has no release yet
needs its status (and revision) in data/boards.toml instead; its page says so until the first summary is there.

The Hardware Index takes the board index of the bac-hardware README the same way: a copy in ext/, with
each status cell drawn as a chip and each board that has a page here linked to it.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "values.toml"
BOARDS = ROOT / "data" / "boards.toml"
KIT = ROOT / "data" / "dev-kit.toml"
HARDWARE = ROOT / "ext" / "bac-hardware"
PULLED = ROOT / "ext" / "boards"
INDEX = ROOT / "ext" / "hardware-index.md"
INDEX_START = "<!-- --8<-- [start:board-index] -->"
INDEX_END = "<!-- --8<-- [end:board-index] -->"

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
        if "status" not in entry:
            raise ValueError(
                f"{entry['name']}: no release summary (releases/vXrX.md) in {folder}, and no status in "
                "data/boards.toml for a board that has no release yet"
            )
        return _read_unreleased(entry, labels, repo)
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


def _read_unreleased(entry: dict, labels: list[str], repo: str) -> dict:
    """A board of data/boards.toml without a release summary yet: status, revision and the rest come from its
    entry there. Once a releases/vXrX.md is in its folder, the summary is used and these keys are ignored."""
    if entry["status"] not in labels:
        raise ValueError(f"data/boards.toml: {entry['name']} has the status {entry['status']!r}, not a status label")
    files = f"{repo}/src/branch/main/{entry['folder']}"
    text = (
        "This board has no release summary yet. Its design files and README are in "
        f"[its folder in bac-hardware]({files}); the summary of its first release will show here."
    )
    _write_if_changed(PULLED / f"{entry['page']}.md", text + "\n")
    return {
        **entry,
        "release": "",
        "heading": f"{entry.get('revision', 'not released')}, no release summary yet",
        "subsystem": entry.get("subsystem", ""),
        "superseded_by": "",
        "successor": "",
        "image": f"![3D Render]({entry['render']})" if "render" in entry else "",
        "summary_url": "",
        "files_url": files,
        "release_url": entry.get("release_url", ""),
        "earlier": [],
    }


_INDEX_ROW = re.compile(
    r"^\| (?:!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)\))? *\| \[(?P<name>[^\]]+)\]\((?P<url>[^)\s]+)\) \|", re.M
)


def _link_index(section: str, boards: dict, repo: str) -> str:
    """The Hardware Index rows with the render and the board name both linking to the board's page on this
    site where it has one (the page is found by the board's folder, as data/boards.toml gives it), else to
    its folder on Codeberg as in the README. A board with a page shows the render of its release summary,
    the one its page shows too; the README's file name can differ from the release's."""
    pages = {f"{repo}/src/branch/main/{b['folder']}": b for b in boards.values()}

    def row(m: re.Match) -> str:
        board = pages.get(m["url"])
        target = f"boards/{board['page']}.md" if board else m["url"]
        src = m["src"]
        if board and (own := re.match(r"!\[[^\]]*\]\(([^)\s]+)\)", board["image"])):
            src = own[1]
        render = f"[![{m['alt'] or 'render'}]({src})]({target})" if src else ""
        return f"| {render} | [{m['name']}]({target}) |"

    return _INDEX_ROW.sub(row, section)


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

    def chip(label: str) -> str:
        return f'<span class="bac-chip bac-chip--{states[label]}"><span class="bac-chip__shape"></span>{label}</span>'

    # The board index of the bac-hardware README, with its status cells as chips and dates that do not wrap.
    readme = (HARDWARE / "README.md").read_text(encoding="utf-8")
    if INDEX_START not in readme or INDEX_END not in readme:
        raise ValueError("bac-hardware README.md: the board-index markers are missing")
    section = readme.split(INDEX_START, 1)[1].split(INDEX_END, 1)[0]
    cells = re.compile(r"\| `(" + "|".join(re.escape(label) for label in labels) + r")` (?=\|)")
    dates = re.compile(r"\| (\d{4}-\d{2}-\d{2}) (?=\|)")
    section = dates.sub(r'| <span class="bac-nowrap">\1</span> ', cells.sub(lambda m: f"| {chip(m[1])} ", section))
    _write_if_changed(INDEX, _link_index(section, boards, values["repos"]["hardware"]["url"]).strip() + "\n")

    @env.macro
    def status(label: str) -> str:
        """A status label as a chip: the shape and fill of its state and the word (Interface Design Guide,
        Section 2.1). An unknown label stops the build."""
        if label not in labels:
            raise ValueError(f"{label!r} is not a status label (Project & Tooling Guide, Section 2.11)")
        return chip(label)

    @env.macro
    def stub(holds: str) -> str:
        """The note on a page that is not written yet, with what the page will hold."""
        return f'!!! note "This Page Is Not Written Yet"\n\n    It will hold {holds}'

    @env.macro
    def placeholder(holds: str, kind: str = "Drawing", ratio: str = "4:3") -> str:
        """A picture that is still to come: an inline SVG that says what will be shown there."""
        import html
        import textwrap

        across, down = (int(n) for n in ratio.split(":"))
        width, height = 800, round(800 * down / across)
        lines = textwrap.wrap(holds, 46)
        top = height / 2 - (len(lines) - 1) * 17 + 14
        text = "".join(
            f'<tspan x="{width / 2}" y="{top + 34 * n:.0f}">{html.escape(line)}</tspan>'
            for n, line in enumerate(lines)
        )
        ink = "fill:var(--md-default-fg-color--light);text-anchor:middle"
        return (
            f'<svg class="bac-placeholder" viewBox="0 0 {width} {height}" role="img" '
            f'aria-label="Placeholder: {html.escape(holds, quote=True)}" '
            f'style="display:block;width:100%;max-width:38rem;margin:1.2em 0">'
            f'<rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="6" '
            f'style="fill:var(--md-code-bg-color);stroke:var(--md-default-fg-color--lighter);'
            f'stroke-width:2;stroke-dasharray:10 8"/>'
            f'<text x="{width / 2}" y="{top - 44:.0f}" style="{ink};font-family:var(--font-mono);'
            f'font-size:18px;letter-spacing:0.08em;text-transform:uppercase">'
            f"{html.escape(kind)} to come</text>"
            f'<text style="{ink};font-size:26px">{text}</text></svg>'
        )

    @env.macro
    def status_table() -> str:
        return _table(["Label", "Meaning"], [[status(e["label"]), e["meaning"]] for e in values["status_labels"]])

    @env.macro
    def repo_table() -> str:
        rows = [[f"[{r['name']}]({r['url']})", r["holds"], r["license"]] for r in values["repos"].values()]
        return _table(["Repository", "Holds", "License"], rows)

    @env.macro
    def fastener_table() -> str:
        def flight(f: dict) -> str:
            value = f.get("flight", f["development"])
            return "Not for flight" if value == "none" else value

        rows = [[f["joint"], f["development"], flight(f)] for f in values["fasteners"]]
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
        if board["release"]:
            files = f"[release {board['release']} with all files]({board['release_url']}) · "
        elif board["release_url"]:
            files = f"[pre-release with all files]({board['release_url']}) · "
        else:
            files = ""
        rows.append(f"- **Files**: {files}[design files and README]({board['files_url']})")
        if board["earlier"]:
            links = ", ".join(f"[{name}]({url})" for name, url in board["earlier"])
            rows.append(f"- **Earlier revisions**: {links}")
        note = (
            f"The summary below is [`releases/{board['release']}.md`]({board['summary_url']}) from the board's "
            "folder in bac-hardware, pulled in when this site is built. To change it, change that file."
            if board["release"]
            else ""
        )
        return "\n\n".join(part for part in (board["image"], "\n".join(rows), note) if part)

    @env.macro
    def board_table() -> str:
        rows = [
            [f"[{b['name']}]({b['page']}.md)", f"`{b['release'] or b.get('revision', '')}`", status(b["status"]), b["subsystem"]]
            for b in boards.values()
        ]
        return _table(["Board", "Revision", "Status", "Subsystem"], rows)

    with KIT.open("rb") as handle:
        kit = tomllib.load(handle)
    groups = {group["id"]: group for group in kit["groups"]}
    for item in kit["items"]:
        if item["group"] not in groups:
            raise ValueError(f"data/dev-kit.toml: {item.get('name') or item.get('board')!r} is in an unknown group")
        if "board" in item and item["board"] not in boards:
            raise ValueError(f"data/dev-kit.toml: {item['board']!r} is not a board of data/boards.toml")
        if "status" in item and item["status"] not in labels:
            raise ValueError(f"data/dev-kit.toml: {item['name']!r} has the status {item['status']!r}, not a label")
    env.variables["kit"] = kit

    @env.macro
    def kit_table(group: str, boards_at: str = "../reference/boards/") -> str:
        """One group of data/dev-kit.toml as a table. A board links to its page and takes revision, status
        and release from its newest release summary; `boards_at` is the path from the page to the boards."""
        rows = []
        for item in (i for i in kit["items"] if i["group"] == group):
            if "board" in item:
                b = boards[item["board"]]
                name = f"[{b['name']}]({boards_at}{b['page']}.md)"
                revision, label, link = b["release"], b["status"], f"[release]({b['release_url']})"
            else:
                name, revision, label = item["name"], item.get("revision", ""), item.get("status", "")
                link = f"[{item.get('link', 'release')}]({item['url']})" if "url" in item else ""
            rows.append({
                "Item": name,
                "Qty": str(item["quantity"]),
                "Revision": f"`{revision}`" if revision else "",
                "Status": status(label) if label else "",
                "Files": link,
                "Note": item.get("note", ""),
            })
        if not rows:
            raise ValueError(f"data/dev-kit.toml has no items in the group {group!r}")
        # A column that no item of the group fills is left out; Qty is a figure, so it is right-aligned.
        header = [key for key in rows[0] if key in ("Item", "Qty") or any(row[key] for row in rows)]
        lines = ["| " + " | ".join(header) + " |", "|" + "".join(" ---: |" if key == "Qty" else " --- |" for key in header)]
        lines += ["| " + " | ".join(row[key] or "–" for key in header) + " |" for row in rows]
        return "\n".join(lines)

    @env.macro
    def kit_section(group: str) -> str:
        """A group's heading, its one-line introduction and its table."""
        g = groups[group]
        intro = f"{g['intro']}\n\n" if g.get("intro") else ""
        return f"## {g['title']}\n\n{intro}{kit_table(group)}"
