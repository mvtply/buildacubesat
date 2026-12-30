#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of the user's options for config.txt: the line that ends config.txt, the bundle's hook and what it copies."""

import os
import re
import subprocess
import sys
import tempfile

META = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "large-node", "yocto", "meta-bac")
HOOK = os.path.join(META, "recipes-bac", "rauc-rpi", "files", "bac-bundle-hooks.sh")


def read(*parts):
    with open(os.path.join(META, *parts), encoding="utf-8") as text:
        return text.read()


def hook(args, slot_class, source):
    with tempfile.TemporaryDirectory() as work:
        mount = os.path.join(work, "slot")
        os.mkdir(mount)
        src = os.path.join(work, "config-user.txt")
        if source is not None:
            with open(src, "w", encoding="utf-8", newline="\n") as out:
                out.write(source)
        env = dict(os.environ, RAUC_SLOT_CLASS=slot_class, RAUC_SLOT_MOUNT_POINT=mount, BAC_CONFIG_USER=src)
        code = subprocess.run(["sh", HOOK] + args, env=env).returncode
        copied = os.path.join(mount, "config-user.txt")
        if not os.path.exists(copied):
            return code, None
        with open(copied, encoding="utf-8", newline="") as back:
            return code, back.read()


wrong = []
appends = re.findall(r'^RPI_EXTRA_CONFIG:append = "(.*)"$', read("conf", "machine", "bac-cm5-carrier.conf"), re.M)
if len(appends) < 2 or not appends[-2].endswith(r"\n[all]") or appends[-1] != r"\ndtoverlay=\ninclude config-user.txt":
    wrong.append("config.txt must end with [all], a bare dtoverlay= and the include of config-user.txt")
bundle = read("recipes-bac", "rauc-rpi", "bac-update-bundle.bb").splitlines()
for line in ('SRC_URI += "file://bac-bundle-hooks.sh"', 'RAUC_BUNDLE_HOOKS[file] = "bac-bundle-hooks.sh"',
             'RAUC_SLOT_firmware[hooks] = "post-install"'):
    if line not in bundle:
        wrong.append(f"bac-update-bundle.bb lacks: {line}")
option = "dtparam=rtc_bbat_vchg=0\n"
for args, slot_class, source, expected in (
        (["slot-post-install"], "firmware", option, (0, option)),
        (["slot-post-install"], "rootfs", option, (0, None)),
        (["slot-post-install"], "firmware", None, (0, None)),
        (["slot-pre-install"], "firmware", option, (0, None))):
    got = hook(args, slot_class, source)
    if got != expected:
        wrong.append(f"hook {args[0]} on {slot_class} with {source!r}: {got}, expected {expected}")
for line in wrong:
    print(f"config-user-test: {line}")
sys.exit(1 if wrong else 0)
