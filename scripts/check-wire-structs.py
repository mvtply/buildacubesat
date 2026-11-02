#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail on any packed that is not on a named struct with a size assertion in the same file."""

import re
import sys

NOISE = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|/\*.*?\*/|//[^\n]*', re.DOTALL)
PACKED = re.compile(r"\b_*packed_*\b|\b__PACKED(?:_STRUCT|_UNION)?\b|\bpragma\s+pack\b")
ATTRIBUTE = r"(__packed\b|__attribute__\s*\(\((?:[^()]|\([^()]*\))*\)\))"
PREFIX = re.compile(rf"\bstruct\s+{ATTRIBUTE}\s*(\w+)\s*\{{")
SUFFIX = re.compile(rf"\}}\s*{ATTRIBUTE}")
OPENING = re.compile(r"\bstruct\s+(\w+)\s*\Z")
ASSERT = r"(?:static_assert|_Static_assert|BUILD_ASSERT)\s*\(\s*sizeof\s*\(\s*struct\s+{}\s*\)"


def blank(match):
    return "\n" * match.group().count("\n") or " "


def opening_brace(code, closing):
    depth = 0
    for position in range(closing, -1, -1):
        depth += {"}": 1, "{": -1}.get(code[position], 0)
        if depth == 0:
            return position
    return 0


def attributes_on_named_structs(code):
    for match in PREFIX.finditer(code):
        yield match.span(1), match.group(2)
    for match in SUFFIX.finditer(code):
        opening = OPENING.search(code, 0, opening_brace(code, match.start()))
        if opening:
            yield match.span(1), opening.group(1)


def problems(source):
    code = NOISE.sub(blank, source)
    attributes = list(attributes_on_named_structs(code))
    found = []
    for match in PACKED.finditer(code):
        name = next((name for (start, end), name in attributes if start <= match.start() < end), None)
        if name is None:
            line = code.count("\n", 0, match.start()) + 1
            found.append(f"line {line}: packed is not on a named struct")
        elif not re.search(ASSERT.format(name), code):
            found.append(f"packed struct {name} has no size assertion")
    return found


def main():
    status = 0
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8", errors="replace") as source:
            for problem in problems(source.read()):
                print(f"{path}: {problem}")
                status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
