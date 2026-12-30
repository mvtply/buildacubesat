#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the pinned vendor files against their SHA256SUMS manifest, with no sha256sum tool needed."""

import hashlib
from pathlib import Path
import sys


def check(root):
    failed = 0
    for line in (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split(maxsplit=1)
        name = name.removeprefix("*")
        path = root / name
        ok = path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest.lower()
        print(f"{name}: {'OK' if ok else 'FAILED'}")
        failed += not ok
    return 1 if failed else 0


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "third-party/semtech/lr20xx"
    return check(root)


if __name__ == "__main__":
    sys.exit(main())
