#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run west patch apply and the CMake check of the patches in a small workspace. Needs west, git and cmake."""

import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

SMALL_NODE = Path(__file__).resolve().parents[1] / "small-node"
# Hooks inherit GIT_DIR and GIT_INDEX_FILE, which would aim these git calls at the repository being committed.
ENV = {key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "ZEPHYR_"))}
LINES = [f"line {n}\n" for n in range(40)]


class Workspace(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="roci-west-patch-")
        self.addCleanup(directory.cleanup)
        self.top = Path(directory.name).resolve()
        self.zephyr = self.top / "zephyr"
        self.node = self.top / "small-node"
        (self.node / "zephyr/patches/zephyr").mkdir(parents=True)
        shutil.copytree(SMALL_NODE / "scripts", self.node / "scripts")
        shutil.copy(SMALL_NODE / "west.yml", self.node)
        shutil.copy(SMALL_NODE / "zephyr/patches.cmake", self.node / "zephyr")
        self.zephyr.mkdir()
        (self.zephyr / "west.yml").write_text("manifest:\n  projects: []\n")
        for name in ("one.c", "two.c"):
            (self.zephyr / name).write_text("".join(LINES))
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-qm", "base")
        self.git("update-ref", "refs/heads/manifest-rev", "HEAD")
        self.entries = []
        self.add_patch("one.c")
        self.add_patch("two.c")
        subprocess.run(["west", "init", "-l", str(self.node)], cwd=self.top, env=ENV, check=True, capture_output=True)

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.zephyr), *args], env=ENV, check=True, capture_output=True).stdout

    def add_patch(self, name):
        """A patch that changes line 20 of a file, and its entry in patches.yml."""
        source = self.zephyr / name
        source.write_text("".join(LINES[:20] + ["patched\n"] + LINES[21:]))
        patch = self.node / f"zephyr/patches/zephyr/{name}.patch"
        patch.write_bytes(self.git("diff", "--", name))
        self.git("checkout", "--", name)
        self.entries.append(f"""  - path: zephyr/{name}.patch
    sha256sum: {hashlib.sha256(patch.read_bytes()).hexdigest()}
    module: zephyr
    author: t
    email: t@t
    date: 2026-12-24
""")
        self.write_entries(self.entries)
        return patch

    def write_entries(self, entries):
        (self.node / "zephyr/patches.yml").write_text("patches:\n" + "".join(entries))

    def apply(self, *args):
        run = subprocess.run(["west", "patch", "apply", *args], cwd=self.top, env=ENV, capture_output=True, text=True)
        return run.returncode, run.stdout + run.stderr

    def check(self):
        run = subprocess.run(["cmake", f"-DZEPHYR_BASE={self.zephyr}", "-P", str(self.node / "zephyr/patches.cmake")],
                             env=ENV, capture_output=True, text=True)
        return run.returncode, run.stderr

    def patched(self):
        return [name for name in ("one.c", "two.c") if "patched\n" in (self.zephyr / name).read_text()]

    def test_second_run_skips_what_is_in(self):
        code, out = self.apply()
        self.assertEqual((code, self.patched()), (0, ["one.c", "two.c"]), out)
        self.git("checkout", "--", "two.c")
        code, out = self.apply()
        self.assertEqual((code, self.patched()), (0, ["one.c", "two.c"]), out)
        self.assertIn("zephyr/one.c.patch is already in", out)
        self.assertNotIn("zephyr/two.c.patch is already in", out)

    def test_patch_that_no_longer_applies_stops_the_run(self):
        (self.zephyr / "one.c").write_text("rewritten\n")
        code, out = self.apply()
        self.assertNotEqual(code, 0)
        self.assertIn("failed to apply patch zephyr/one.c.patch", out)

    def test_entry_of_an_unknown_module_stops_the_run(self):
        (self.zephyr / "scripts").mkdir()
        (self.zephyr / "scripts/zephyr_module.py").write_text("def parse_modules(base, manifest):\n    return []\n")
        self.write_entries([self.entries[0].replace("module: zephyr", "module: nowhere"), self.entries[1]])
        code, out = self.apply()
        self.assertNotEqual(code, 0)
        self.assertIn("there is no module nowhere", out)

    def test_changed_patch_file_stops_the_run(self):
        with open(self.node / "zephyr/patches/zephyr/one.c.patch", "a") as patch:
            patch.write("\n")
        (self.zephyr / "two.c").write_text("not committed\n")
        code, out = self.apply("--roll-back")
        self.assertNotEqual(code, 0)
        self.assertIn("sha256 mismatch for zephyr/one.c.patch", out)
        self.assertEqual((self.zephyr / "two.c").read_text(), "not committed\n")

    def test_build_stops_on_a_missing_patch(self):
        code, err = self.check()
        self.assertNotEqual(code, 0)
        self.assertIn("zephyr/one.c.patch is not in", " ".join(err.split()))
        self.apply()
        self.assertEqual(self.check(), (0, ""))
        self.git("checkout", "--", "two.c")
        code, err = self.check()
        self.assertNotEqual(code, 0)
        self.assertIn("zephyr/two.c.patch is not in", " ".join(err.split()))

    def test_build_stops_on_a_patch_without_an_entry(self):
        self.write_entries(self.entries[:1])
        self.assertEqual(self.apply()[0], 0)
        code, err = self.check()
        self.assertNotEqual(code, 0)
        self.assertIn("zephyr/two.c.patch is not in", " ".join(err.split()))

    def test_build_check_of_a_zephyr_without_git_inside_a_repository(self):
        shutil.rmtree(self.zephyr / ".git")
        subprocess.run(["git", "init", "-q", str(self.top)], env=ENV, check=True)
        self.assertNotEqual(self.check()[0], 0)


class Entries(unittest.TestCase):
    def test_each_patch_file_has_its_entry(self):
        """The CI names its cached workspace after patches.yml, so it would miss a patch file that changes alone."""
        base = SMALL_NODE / "zephyr"
        entries = re.findall(r"- path: (\S+)\n +sha256sum: (\S+)", (base / "patches.yml").read_text(encoding="utf-8"))
        files = [(path.relative_to(base / "patches").as_posix(), hashlib.sha256(path.read_bytes()).hexdigest())
                 for path in (base / "patches").rglob("*.patch")]
        self.assertEqual(sorted(entries), sorted(files))


if __name__ == "__main__":
    unittest.main()
