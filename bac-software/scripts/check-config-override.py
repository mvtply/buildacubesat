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
        [
            "-        constant comQueue    = 50",
            "+        constant comQueue    = 2000",
            "-        constant comQueue   = 64 * 1024",
            "-        constant aggregator = 64 * 1024",
            "+        constant comQueue   = 256 * 1024",
            "+        constant aggregator = 256 * 1024",
            "-        constant tlm         = 2",
            "+        constant tlm         = 1",
        ],
    ),
    (
        "large-node/fprime/BacSbc/RociConfig/CdhCoreTlmConfig.fpp",
        "Svc/Subtopologies/CdhCore/CdhCoreConfig/CdhCoreTlmConfig.fpp",
        "large-node/fprime/BacSbc/RociConfig/CdhCoreTlmConfig.fpp.intended",
    ),
    (
        "large-node/fprime/BacSbc/RociConfig/CdhCoreConfig.fpp",
        "Svc/Subtopologies/CdhCore/CdhCoreConfig/CdhCoreConfig.fpp",
        [
            "-        constant events      = 10",
            "+        constant events      = 2000",
            "-        constant cmdDisp     = 64 * 1024",
            "-        constant events      = 64 * 1024",
            "-        constant tlmSend     = 64 * 1024",
            "+        constant cmdDisp     = 256 * 1024",
            "+        constant events      = 256 * 1024",
            "+        constant tlmSend     = 256 * 1024",
        ],
    ),
    (
        "large-node/fprime/BacSbc/RociConfig/ComLoggerTeeConfig.fpp",
        "Svc/Subtopologies/ComLoggerTee/ComLoggerTeeConfig/ComLoggerTeeConfig.fpp",
        [
            "-        constant comLog = 10",
            "+        constant comLog = 2000",
            "-        constant comLog = 64 * 1024",
            "+        constant comLog = 256 * 1024",
        ],
    ),
    (
        "large-node/fprime/BacSbc/RociConfig/FileHandlingConfig.fpp",
        "Svc/Subtopologies/FileHandling/FileHandlingConfig/FileHandlingConfig.fpp",
        [
            "-        constant fileUplink    = 64 * 1024",
            "-        constant fileDownlink  = 64 * 1024",
            "-        constant fileManager   = 64 * 1024",
            "-        constant prmDb         = 64 * 1024",
            "+        constant fileUplink    = 256 * 1024",
            "+        constant fileDownlink  = 256 * 1024",
            "+        constant fileManager   = 256 * 1024",
            "+        constant prmDb         = 256 * 1024",
        ],
    ),
    (
        "large-node/fprime/BacSbc/RociConfig/DataProductsConfig.fpp",
        "Svc/Subtopologies/DataProducts/DataProductsConfig/DataProductsConfig.fpp",
        [
            "-        constant dpCat    = 64 * 1024",
            "-        constant dpMgr  = 64 * 1024",
            "-        constant dpWriter   = 64 * 1024",
            "-        constant dpBufferManager   = 64 * 1024",
            "+        constant dpCat    = 256 * 1024",
            "+        constant dpMgr  = 256 * 1024",
            "+        constant dpWriter   = 256 * 1024",
            "+        constant dpBufferManager   = 256 * 1024",
        ],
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
