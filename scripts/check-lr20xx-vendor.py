#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the pinned vendor checksum check from its manifest directory."""

from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[1] / "third-party/semtech/lr20xx"
    return subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=root, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
