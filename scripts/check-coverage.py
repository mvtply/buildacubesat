#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare uncovered lines per file from a gcovr JSON summary with the ceilings on a git ref.

Usage: check-coverage.py --report cov.json --baseline path/coverage.toml [--ref origin/main] [--strict]
"""

import argparse
import json
import math
import subprocess
import sys
import tomllib
from pathlib import Path

HEADERS = (".h", ".hpp")


def uncovered(entry):
    return entry["line_total"] - entry["line_covered"]


def percent(entry):
    total = entry["line_total"]
    return math.floor(1000 * entry["line_covered"] / total) / 10 if total else 100.0


def ceilings(path, ref):
    if ref:
        shown = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True)
        if shown.returncode == 0:
            return tomllib.loads(shown.stdout).get("uncovered", {}), ref
    return tomllib.loads(Path(path).read_text(encoding="utf-8")).get("uncovered", {}), "working tree"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", required=True, help="gcovr --json-summary output")
    parser.add_argument("--baseline", required=True, help="coverage.toml, relative to the repository root")
    parser.add_argument("--ref", default="origin/main", help="ref whose ceilings apply; empty for the working tree")
    parser.add_argument("--strict", action="store_true", help="exit 1 when a file is over its ceiling")
    args = parser.parse_args()

    limits, source = ceilings(args.baseline, args.ref)
    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    measured = {entry["filename"]: entry for entry in report["files"]}

    over = 0
    print(f"uncovered line ceilings from {args.baseline} at {source}")
    for name, ceiling in sorted(limits.items()):
        entry = measured.get(name)
        if entry is None:
            over += 1
            print(f"MISSING    {name}: no coverage data, ceiling {ceiling}")
            continue
        count = uncovered(entry)
        if count > ceiling:
            over += 1
            print(f"OVER       {name}: {count} uncovered, over the ceiling of {ceiling} ({percent(entry):.1f}%)")
        elif count < ceiling:
            print(f"UNDER      {name}: {count} uncovered, under {ceiling}, lower the ceiling ({percent(entry):.1f}%)")
        else:
            print(f"OK         {name}: {count} uncovered ({percent(entry):.1f}%)")
    for name in sorted(set(measured) - set(limits)):
        if not name.endswith(HEADERS):
            print(f"NO CEILING {name}: {uncovered(measured[name])} uncovered ({percent(measured[name]):.1f}%)")
    print(f"lines {report['line_percent']:.1f}%, branches {report['branch_percent']:.1f}% (informational)")

    if over:
        print(f"{over} file(s) over the ceiling or missing" + ("" if args.strict else ", reported as a warning"))
    return 1 if (over and args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
