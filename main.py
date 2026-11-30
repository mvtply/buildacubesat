# SPDX-License-Identifier: MIT
"""Macros for the Build a CubeSat docs site (the mkdocs-macros-plugin format, read by Zensical).

Values that more than one page uses live in data/values.toml and reach the pages as variables –
`{{ links.discord }}`, `{{ repos.hardware.url }}` – or as the tables below. YAML is for mkdocs.yml
and the workflows only (Project & Tooling Guide, Section 2.7), so the data is TOML.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

DATA = Path(__file__).parent / "data" / "values.toml"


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

    @env.macro
    def status(label: str) -> str:
        """A status label as the guide sets it: uppercase, inline code. An unknown label stops the build."""
        if label not in labels:
            raise ValueError(f"{label!r} is not a status label (Project & Tooling Guide, Section 2.11)")
        return f"`{label}`"

    @env.macro
    def stub(holds: str) -> str:
        """The note on a page that is not written yet, with what the page will hold."""
        return f'!!! note "This Page Is Not Written Yet"\n\n    It will hold {holds}'

    @env.macro
    def status_table() -> str:
        return _table(["Label", "Meaning"], [[f"`{e['label']}`", e["meaning"]] for e in values["status_labels"]])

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
