#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of roci-licenses.py on a made up workspace: it writes the text of this repository, of Zephyr and of each module
of the build, with the notices of the Zephyr sources under another license, and stops at a module without a text.
The two texts bac-fprime packs for BacSbc also have to match F Prime and libcsp, where those are checked out."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FILES = os.path.join(ROOT, "large-node", "yocto", "meta-bac", "recipes-bac", "fprime", "files")
COPIES = {
    "NOTICE.fprime": os.path.join(ROOT, "large-node", "fprime", "lib", "fprime", "NOTICE.txt"),
    "LICENSE.libcsp": os.path.join(ROOT, "modules", "lib", "libcsp", "LICENSE"),
}
OWN = ["LICENSES/Apache-2.0.txt", "third-party/semtech/lr20xx/LICENSE.txt"]
WEST = ["zephyr/LICENSE", "modules/hal/cmsis/LICENSE.txt", "modules/lib/libcsp/LICENSE"]
SOURCES = {
    "zephyr/kernel/init.c": "/* Copyright A\n * SPDX-License-Identifier: Apache-2.0 */\n#include <a.h>\n",
    "zephyr/subsys/usb.c": "/* USB */\n\n/* Copyright B, with a notice of its own */\n#include <b.h>\n",
    "modules/lib/libcsp/src/csp.c": "/* Copyright C, as in the text of the module */\n#include <c.h>\n",
}


def run(folder, modules):
    """The exit code, the message and the texts of roci-licenses.py for a build with these modules."""
    lines = [f'"{name}":"{folder}/{path}":"{folder}/{path}/zephyr"\n' for name, path in modules.items()]
    with open(f"{folder}/zephyr_modules.txt", "w", encoding="utf-8") as file:
        file.writelines(lines)
    out = f"{folder}/licenses.txt"
    done = subprocess.run([sys.executable, f"{folder}/scripts/roci-licenses.py", folder, out], capture_output=True, text=True)
    if not os.path.exists(out):
        return done.returncode, done.stderr, ""
    with open(out, encoding="utf-8") as texts:
        return done.returncode, done.stderr, texts.read()


wrong = []
with tempfile.TemporaryDirectory() as tmp:
    for path in OWN + WEST:
        os.makedirs(os.path.dirname(f"{tmp}/{path}"), exist_ok=True)
        with open(f"{tmp}/{path}", "w", encoding="utf-8") as text:
            text.write(f"text of {path}\n")
    for path, source in SOURCES.items():
        os.makedirs(os.path.dirname(f"{tmp}/{path}"), exist_ok=True)
        with open(f"{tmp}/{path}", "w", encoding="utf-8") as text:
            text.write(source)
    with open(f"{tmp}/compile_commands.json", "w", encoding="utf-8") as commands:
        json.dump([{"directory": tmp, "command": "cc", "file": f"{tmp}/{path}"} for path in SOURCES], commands)
    with open(f"{tmp}/CMakeCache.txt", "w", encoding="utf-8") as cache:
        cache.write(f"CMAKE_AR:FILEPATH=ar\nZEPHYR_BASE:PATH={tmp}/zephyr\n")
    os.makedirs(f"{tmp}/scripts")
    shutil.copy(os.path.join(ROOT, "scripts", "roci-licenses.py"), f"{tmp}/scripts")
    modules = {"small-node": "small-node", "cmsis": "modules/hal/cmsis", "libcsp": "modules/lib/libcsp"}
    code, message, _ = run(tmp, {**modules, "new_module": "modules/new"})
    if not code or message != "no license text listed here for new_module\n":
        wrong.append(f"a module without a text must stop the script and be named: exit {code} {message}")
    code, message, texts = run(tmp, modules)
    missing = [path for path in OWN + WEST if f"text of {path}" not in texts]
    if code or missing:
        wrong.append(f"every text must be in the file: exit {code} {message}{missing}")
    if re.findall(r"Copyright \w|#include.*", texts) != ["Copyright B"]:
        wrong.append("of the sources only the notice of the Zephyr one that is not Apache-2.0 must be in the file")

for name, origin in COPIES.items():
    if os.path.exists(origin):
        with open(os.path.join(FILES, name), encoding="utf-8") as copy, open(origin, encoding="utf-8") as text:
            if copy.read() != text.read():
                wrong.append(f"{name} of bac-fprime must be the {os.path.relpath(origin, ROOT)} BacSbc is built from")
    else:
        print(f"SKIP  {name}: {os.path.relpath(origin, ROOT)} is not checked out")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
