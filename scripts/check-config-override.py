#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail if an fprime config override differs from upstream beyond its intended lines, listed here or in a
file of them next to the override."""

import difflib
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FPRIME = REPO / "large-node/fprime/lib/fprime"
CI = bool(os.environ.get("CI"))

OVERRIDES = [
    (
        "large-node/fprime/BacSbc/RociConfig/ComCcsdsConfig.fpp",
        "Svc/Subtopologies/ComCcsds/ComCcsdsConfig/ComCcsdsConfig.fpp",
        ["-        constant tlm         = 2", "+        constant tlm         = 1"],
    ),
    (
        "large-node/fprime/BacSbc/RociConfig/CdhCoreTlmConfig.fpp",
        "Svc/Subtopologies/CdhCore/CdhCoreConfig/CdhCoreTlmConfig.fpp",
        "large-node/fprime/BacSbc/RociConfig/CdhCoreTlmConfig.fpp.intended",
    ),
    (
        "large-node/fprime/BacSbc/Os/Linux/Memory.cpp",
        "Os/Linux/Memory.cpp",
        [
            "-    memory_usage.used = info.freeram * info.mem_unit;",
            "+    memory_usage.used = (info.totalram - info.freeram) * info.mem_unit;",
        ],
    ),
    ("large-node/fprime/BacSbc/Os/Linux/DefaultMemory.cpp", "Os/Linux/DefaultMemory.cpp", []),
]


def lines(path):
    return [line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()]


def main():
    status = 0
    for override, upstream, intended in OVERRIDES:
        if isinstance(intended, str):
            intended = lines(REPO / intended)
        if not (FPRIME / upstream).exists():
            if CI:
                print(f"FAIL  {override}: fprime submodule not initialised", file=sys.stderr)
                status = 1
            else:
                print(f"SKIP  {override}: fprime submodule not initialised")
            continue
        diff = difflib.unified_diff(lines(FPRIME / upstream), lines(REPO / override), lineterm="", n=0)
        changed = [line for line in list(diff)[2:] if not line.startswith("@@")]
        if changed == intended:
            print(f"OK    {override}")
        else:
            status = 1
            print(f"FAIL  {override}: expected {intended}, got {changed}", file=sys.stderr)
    return status


if __name__ == "__main__":
    sys.exit(main())
