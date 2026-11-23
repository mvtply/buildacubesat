#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise Git's actual autocrlf checkout against the pinned vendor manifest, then the check's refusals."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CHECK = [sys.executable, str(ROOT / "scripts/check-lr20xx-vendor.py")]
# Hooks inherit GIT_DIR and GIT_INDEX_FILE, which would aim these git calls at the repository being committed.
GIT_ENV = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
with tempfile.TemporaryDirectory(prefix="roci-vendor-checkout-") as directory:
    work = Path(directory)
    vendor = work / "third-party/semtech/lr20xx"
    shutil.copytree(ROOT / "third-party/semtech/lr20xx", vendor)
    shutil.copy(ROOT / ".gitattributes", work)
    subprocess.run(["git", "init", "-q", str(work)], check=True, env=GIT_ENV)
    subprocess.run(["git", "-C", str(work), "-c", "core.autocrlf=false", "add", "."], check=True, env=GIT_ENV)
    shutil.rmtree(vendor)
    subprocess.run(["git", "-C", str(work), "-c", "core.autocrlf=true",
                    "checkout-index", "--all", "--force"], check=True, env=GIT_ENV)
    subprocess.run(CHECK + [str(vendor)], check=True, stdout=subprocess.DEVNULL)
    assert b"\r\n" not in (vendor / "SHA256SUMS").read_bytes()
    first = (vendor / "SHA256SUMS").read_text(encoding="utf-8").splitlines()[0]
    listed = vendor / first.split(maxsplit=1)[1].removeprefix("*")
    with open(listed, "ab") as out:
        out.write(b"\n")
    assert subprocess.run(CHECK + [str(vendor)], stdout=subprocess.DEVNULL).returncode != 0, "a modified file passed"
    listed.unlink()
    assert subprocess.run(CHECK + [str(vendor)], stdout=subprocess.DEVNULL).returncode != 0, "a missing file passed"
print("Git core.autocrlf=true vendor checkout, and a modified or missing file refused: PASS")
