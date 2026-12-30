#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of the version the small node firmware prints at boot: roci_version.cmake writes what `git describe` says of
the checkout, a lightweight tag and the dirty mark included, keeps the header while nothing changes, and says unknown
outside git, where the build shows the reason."""

import os
import re
import shutil
import subprocess
import sys
import tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "small-node", "app", "roci_version.cmake")

work = tempfile.TemporaryDirectory()
tmp = os.path.realpath(work.name)
app, out = os.path.join(tmp, "app"), os.path.join(tmp, "out", "roci_version.h")
# A commit hook runs with GIT_DIR and GIT_INDEX_FILE set, which would point git at the real checkout.
env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
env.update(GIT_CEILING_DIRECTORIES=tmp, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", LC_ALL="C")


def git(*args):
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    return subprocess.run(["git", *identity, *args], cwd=app, env=env, check=True, capture_output=True,
                          text=True).stdout.strip()


def version():
    run = subprocess.run(["cmake", f"-DOUT={out}", "-P", os.path.join(app, "roci_version.cmake")], env=env,
                         stderr=subprocess.PIPE, text=True)
    with open(out, encoding="utf-8") as header:
        found = re.fullmatch(r'#define ROCI_VERSION "(.*)"\n', header.read()).group(1)
    if run.returncode or "CMake" in run.stderr or ("fatal:" in run.stderr) != (found == "unknown"):
        sys.exit(f"cmake must run clean and show git's reason for an unknown version only:\n{run.stderr}")
    return found


def commit(text):
    with open(os.path.join(app, "file"), "w", encoding="utf-8") as file:
        file.write(text)
    git("add", ".")
    git("commit", "-q", "-m", text)


wrong = []


def expect(case, expected):
    found = version()
    if found != expected:
        wrong.append(f"{case} must give {expected}, not {found}")


try:
    os.mkdir(app)
    shutil.copy(SCRIPT, app)
    expect("a tree outside git", "unknown")
    git("init", "-q")
    commit("one")
    expect("a commit without a tag", git("rev-parse", "--short", "HEAD"))
    git("tag", "v1.0.0-rc1")
    expect("a lightweight tag", "v1.0.0-rc1")
    os.utime(out, (1, 1))
    expect("a second build", "v1.0.0-rc1")
    if os.stat(out).st_mtime != 1:
        wrong.append("a build with the same version must leave the header alone")
    commit("two")
    expect("a commit after the tag", f"v1.0.0-rc1-1-g{git('rev-parse', '--short', 'HEAD')}")
    git("tag", "-a", "-m", "v1.0.0", "v1.0.0")
    expect("an annotated tag", "v1.0.0")
    os.utime(os.path.join(app, "file"), (1, 1))
    expect("a file with a new time stamp only", "v1.0.0")
    with open(os.path.join(app, "file"), "a", encoding="utf-8") as changed:
        changed.write("changed")
    expect("a changed file", "v1.0.0-dirty")
finally:
    work.cleanup()

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
