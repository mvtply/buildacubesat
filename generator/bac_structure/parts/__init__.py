# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Part families. Each module has NAME, VERSION, VARIANTS, build(variant, finish) and check(shape, variant)."""

import importlib

FAMILIES = [
    "rail",
    "module-volume",
    "end",
    "deployment-switch",
    "deployment-switch-pocket-nut-insert",
    "pcb-clamp",
    "pcb-holder-fdm",
    "pcb-holder-clip",
    "eps-bay",
    "eps-bay-insert",
    "eps-bay-insert-standoff",
    "cell-dummy",
    "eps-heatsink-upper",
    "eps-heatsink-lower",
    "handling-fixture",
    "bench-eps-holder",
    "pcb-edge-cut",
]


def get(name):
    if name not in FAMILIES:
        raise ValueError(f"unknown part family {name!r}: choose one of {', '.join(FAMILIES)}")
    return importlib.import_module(f"{__name__}.{name.replace('-', '_')}")
