#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of the CAN interface names of the CM5 image: the .link files, their .network files, the recipe, the
defaults of bac-sbc.service, and its migration of a /data/bac-sbc.env seeded with the kernel's names."""

import glob
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
YOCTO = os.path.join(HERE, "..", "large-node/yocto/meta-bac/recipes-bac")
FILES = os.path.join(YOCTO, "network", "files")
# The carrier's wiring: CAN 1 is U1002 on SPI0 CE0, CAN 2 is U1003 on SPI0 CE1.
WIRING = {"bac-can1": "platform-1f00050000.spi-cs-0", "bac-can2": "platform-1f00050000.spi-cs-1"}
OLD_ENV = "BAC_GDS_PORT=50000\nBAC_CAN_IF=can0\nBAC_IMAGE_DIR=/data/images\nBAC_CAN_IF2=can1\n"
MIGRATED = "BAC_GDS_PORT=50000\n#BAC_CAN_IF=can0\nBAC_IMAGE_DIR=/data/images\n#BAC_CAN_IF2=can1\n"
KEPT = ["BAC_CAN_IF=vcan0\nBAC_CAN_IF2=\n", "BAC_CAN_IF=can01\n", "#BAC_CAN_IF=can0\n"]


def sections(path):
    """Section, key and value of each setting of a systemd file, in order."""
    found, section = [], ""
    with open(path, encoding="utf-8") as text:
        for line in text:
            line = line.strip()
            if line.startswith("["):
                section = line.strip("[]")
            elif line and line[0] not in "#;" and "=" in line:
                key, value = line.split("=", 1)
                found.append((section, key, value))
    return found


def value(path, section, key):
    return [v for s, k, v in sections(path) if s == section and k == key]


def migrate(command, text):
    if subprocess.run(["sed", "--version"], capture_output=True).returncode != 0:
        # BSD sed, as on the macOS CI runner, takes the in-place suffix as an argument of its own.
        command = command.replace("sed -i ", "sed -i '' ", 1)
    with tempfile.TemporaryDirectory() as work:
        env = os.path.join(work, "bac sbc.env")
        with open(env, "w", encoding="utf-8", newline="\n") as out:
            out.write(text)
        # A Windows path has no slash, and sed -i then writes its temporary file in the working directory.
        subprocess.run(["sh", "-c", command.replace("/data/bac-sbc.env", "'bac sbc.env'")], check=True, cwd=work)
        with open(env, encoding="utf-8", newline="") as back:
            return back.read()


wrong = []
links = {}
for path in sorted(glob.glob(os.path.join(FILES, "*.link"))):
    names, paths = value(path, "Link", "Name"), value(path, "Match", "Path")
    if len(names) != 1 or len(paths) != 1:
        wrong.append(f"{os.path.basename(path)} must name one interface for one path")
        continue
    links[names[0]] = paths[0]
if links != WIRING:
    wrong.append(f"the .link files must follow the carrier's chip selects {WIRING}, not {links}")
for name in links:
    if re.fullmatch(r"can\d+", name) or len(name) > 15:
        wrong.append(f"{name} must stay outside the kernel's canN names and within 15 characters")
    networks = [p for p in glob.glob(os.path.join(FILES, "*.network")) if value(p, "Match", "Name") == [name]]
    if len(networks) != 1 or value(networks[0], "CAN", "BitRate") != ["500000"]:
        wrong.append(f"{name} must have one .network that brings it up at 500 kbit/s")

with open(os.path.join(YOCTO, "network", "bac-net_1.0.bb"), encoding="utf-8") as text:
    recipe = text.read()
for path in glob.glob(os.path.join(FILES, "*.link")) + glob.glob(os.path.join(FILES, "*.network")):
    name = os.path.basename(path)
    if f"file://{name} " not in recipe or not re.search(rf"\$\{{WORKDIR\}}/{re.escape(name)} +\$\{{D\}}\$\{{nonarch_libdir\}}/systemd/network/", recipe):
        wrong.append(f"the recipe must fetch {name} and install it in /usr/lib/systemd/network")

service = os.path.join(YOCTO, "fprime", "files", "bac-sbc.service")
environment = value(service, "Service", "Environment")
for setting in ("BAC_CAN_IF=bac-can1", "BAC_CAN_IF2=bac-can2"):
    if setting not in environment:
        wrong.append(f"bac-sbc.service must default to {setting}")
with open(os.path.join(YOCTO, "fprime", "files", "bac-sbc.env.example"), encoding="utf-8") as text:
    if re.search(r"^BAC_CAN_IF2?=", text.read(), flags=re.M):
        wrong.append("the example must not pin the CAN interfaces, so a new board follows the image's names")

pre = [v for v in value(service, "Service", "ExecStartPre") if "/data/bac-sbc.env" in v]
prefixes = re.match(r"[-+@:!]*", pre[0]).group(0) if pre else ""
if len(pre) != 1 or "-" not in prefixes:
    wrong.append("bac-sbc.service must migrate /data/bac-sbc.env once per start, ignoring a missing file")
else:
    command = pre[0][len(prefixes):].replace("$$", "$")
    if migrate(command, OLD_ENV) != MIGRATED:
        wrong.append("the migration must comment out the kernel names an old example seeded")
    for text in KEPT:
        if migrate(command, text) != text:
            wrong.append(f"the migration must leave {text!r} as it is")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
