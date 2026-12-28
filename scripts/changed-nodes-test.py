#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of changed-nodes.sh, which picks the nodes that the CI builds: each rule, a branch behind its base, an unknown
base, and that no build of a node reads a folder that its rule leaves out."""

import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "changed-nodes.sh").replace(os.sep, "/")
# Hooks inherit GIT_DIR and GIT_INDEX_FILE, which would aim these git calls at the repository being committed.
ENV = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
CASES = (
    ("small-node/app/src/eps_node.c", "small"),
    ("small-node/boards/bac/eps_stm32f405/eps_stm32f405.dts", "small"),
    ("small-node/west.yml", "small large"),
    ("small-node/zephyr/patches.yml", "small large"),
    ("small-node/docs/BAC-FSW-SDD-001.md", ""),
    ("small-node/docs/figure.svg", ""),
    ("small-node/app/README.md", ""),
    ("third-party/semtech/lr20xx/src/lr20xx_system.c", "small"),
    ("shared/include/bac/msg_defs.h", "small large"),
    ("large-node/fprime/BacSbc/Components/CspBridge/CspBridge.cpp", "large"),
    ("large-node/yocto/meta-bac/conf/layer.conf", ""),
    ("large-node/docs/BAC-SBC-SDD-001.md", ""),
    ("sim/model.py", ""),
    ("tests/e2e/run.sh", ""),
    (".pre-commit-config.yaml", ""),
    (".forgejo/workflows/ci.yaml", "small large"),
    (".forgejo/workflows/dco.yaml", ""),
    ("scripts/changed-nodes.sh", "small large"),
    ("scripts/check-coverage.py", "small large"),
    ("scripts/coverage.sh", "small large"),
)
BUILD_FILES = re.compile(r"(CMakeLists\.txt|Kconfig.*|\.(cmake|conf|dtsi?|overlay|ya?ml))$")


def git(repo, *args):
    done = subprocess.run(["git", "-C", repo, *args], check=True, env=ENV, stdout=subprocess.PIPE, text=True)
    return done.stdout.strip()


def commit(repo, path):
    full = os.path.join(repo, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "a", newline="\n") as out:
        out.write("new\n")
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", path)


def nodes(repo, *base):
    done = subprocess.run(["sh", SCRIPT, *base], cwd=repo, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True)
    return " ".join(done.stdout.split()) if done.returncode == 0 else f"exit {done.returncode}"


def read_outside(folder):
    """Files and folders of the repository that the build files in FOLDER take from outside of it."""
    found = set()
    for path in git(ROOT, "ls-files", folder).splitlines():
        full = os.path.join(ROOT, path)
        if BUILD_FILES.search(path) and os.path.isfile(full):
            for up in re.findall(r"(?:\.\./)+[\w./-]+", open(full, encoding="utf-8").read()):
                for start in (os.path.dirname(path), "large-node/fprime"):
                    target = os.path.normpath(os.path.join(start, up)).replace(os.sep, "/")
                    if not target.startswith((folder, "..")) and git(ROOT, "ls-files", target):
                        found.add(target)
    return found


wrong = []


def check(name, got, want):
    if got != want:
        wrong.append(f"{name}: {got!r}, not {want!r}")


with tempfile.TemporaryDirectory() as repo:
    git(repo, "init", "-q", "-b", "main")
    for name, value in (("user.name", "test"), ("user.email", "test@example.org"), ("commit.gpgsign", "false"),
                        ("core.autocrlf", "false")):
        git(repo, "config", name, value)
    commit(repo, "README.md")
    for path, want in CASES:
        commit(repo, path)
        check(path, nodes(repo, "HEAD~1"), want)
    for node, folder in (("small", "small-node"), ("large", "large-node/fprime")):
        outside = read_outside(folder)
        check(f"{folder} reads shared/include", "shared/include" in outside, True)
        for path in sorted(outside):
            commit(repo, path + "/file")
            check(f"{folder} reads {path}", node in nodes(repo, "HEAD~1").split(), True)

    git(repo, "checkout", "-q", "-b", "topic")
    commit(repo, "sim/model.py")
    git(repo, "checkout", "-q", "main")
    commit(repo, "small-node/app/src/eps_node.c")
    git(repo, "checkout", "-q", "topic")
    check("a change on main after the branch began", nodes(repo, "main"), "")
    git(repo, "rm", "-q", "third-party/semtech/lr20xx/src/lr20xx_system.c")
    git(repo, "commit", "-q", "-m", "gone")
    check("a deleted file", nodes(repo, "main"), "small")
    for name, args in (("no base", ()), ("an empty base", ("",)), ("a new branch", ("0" * 40,)), ("a lost base", ("1" * 40,))):
        check(name, nodes(repo, *args), "small large")

for line in wrong:
    print(line)
sys.exit(bool(wrong))
