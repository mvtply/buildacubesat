#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of the GDS port of the CM5 image: a file in sysctl.d keeps the port of bac-sbc.service and of its example
out of the source ports."""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FPRIME = os.path.join(HERE, "..", "large-node/yocto/meta-bac/recipes-bac/fprime")
NAME = "50-bac-gds-port.conf"


def read(path):
    with open(os.path.join(FPRIME, path), encoding="utf-8") as text:
        return text.read()


wrong = []
reserved = re.findall(r"^net\.ipv4\.ip_local_reserved_ports *= *(.+)$", read(f"files/{NAME}"), flags=re.M)
for name in ("bac-sbc.service", "bac-sbc.env.example"):
    port = re.findall(r"^(?:Environment=)?BAC_GDS_PORT=(.+)$", read(f"files/{name}"), flags=re.M)
    if len(port) != 1 or port != reserved:
        wrong.append(f"{NAME} must reserve the port of {name}, {port}, not {reserved}")
if not re.search(rf"^ +install .*/{re.escape(NAME)} +\$\{{D\}}\$\{{nonarch_libdir\}}/sysctl\.d/$", read("bac-fprime_0.1.0.bb"),
                 flags=re.M):
    wrong.append(f"the recipe must install {NAME} in /usr/lib/sysctl.d")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
