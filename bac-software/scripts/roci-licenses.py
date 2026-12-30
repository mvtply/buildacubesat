#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Writes the license texts that go out with a small node firmware: roci-licenses.py BUILD_DIR OUT.

They are those of this repository, of Zephyr and of every module the build found, so a module without a text here
stops the script. The Zephyr sources of the build that are not Apache-2.0 add the notice at their top."""

import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODULES = {
    "cmsis": "LICENSE.txt",
    "libcsp": "LICENSE",
    "mbedtls": "LICENSE",
    "picolibc": "COPYING.picolibc",
    "stm32": "LICENSE",
}


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as file:
        return file.read()


def main(build, out):
    zephyr = os.path.realpath(re.search(r"^ZEPHYR_BASE:\w+=(.+)$", read(build, "CMakeCache.txt"), flags=re.M).group(1))
    found = dict(re.findall(r'^"([^"]+)":"([^"]+)"', read(build, "zephyr_modules.txt"), flags=re.M))
    found.pop("small-node", None)
    missing = found.keys() - MODULES.keys()
    if missing:
        sys.exit(f"no license text listed here for {', '.join(sorted(missing))}")
    texts = {
        "bac-software": read(ROOT, "LICENSES", "Apache-2.0.txt"),
        "Semtech LR20xx driver": read(ROOT, "third-party", "semtech", "lr20xx", "LICENSE.txt"),
        "Zephyr": read(zephyr, "LICENSE"),
        **{name: read(path, MODULES[name]) for name, path in sorted(found.items())},
    }
    for path in sorted({os.path.realpath(entry["file"]) for entry in json.loads(read(build, "compile_commands.json"))}):
        source = read(path) if path.startswith(zephyr + os.sep) else ""
        if "opyright" in source and "Identifier: Apache-2.0" not in source:
            texts[f"Zephyr, {os.path.relpath(path, zephyr)}"] = re.split("^#", source, maxsplit=1, flags=re.M)[0]
    with open(out, "w", encoding="utf-8", newline="\n") as file:
        for name, text in texts.items():
            file.write(f"{'=' * 80}\n{name}\n{'=' * 80}\n\n{text.strip()}\n\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
