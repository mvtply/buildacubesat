#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise Git's actual autocrlf checkout against the pinned vendor manifest."""

from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="roci-vendor-checkout-") as directory:
    work = Path(directory)
    vendor = work / "third-party/semtech/lr20xx"
    shutil.copytree(ROOT / "third-party/semtech/lr20xx", vendor)
    shutil.copy(ROOT / ".gitattributes", work)
    subprocess.run(["git", "init", "-q", str(work)], check=True)
    subprocess.run(["git", "-C", str(work), "-c", "core.autocrlf=false", "add", "."], check=True)
    shutil.rmtree(vendor)
    subprocess.run(["git", "-C", str(work), "-c", "core.autocrlf=true",
                    "checkout-index", "--all", "--force"], check=True)
    subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=vendor, check=True)
    assert b"\r\n" not in (vendor / "SHA256SUMS").read_bytes()
print("Git core.autocrlf=true vendor checkout: PASS")
