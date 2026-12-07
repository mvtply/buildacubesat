# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Fingerprints of the released variants, generator/fingerprints/<part>.json, keyed by the file stem
(bac-<part>-<variant>-<vNrM>[-<finish>]). release.py records them (RECORD=yes); from then on a build of the
same stem with other geometry fails, so a geometry change needs a version bump."""

import os

from bac_cad import fingerprint
from bac_cad.geom import BuildError

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fingerprints")


def path(family):
    return os.path.join(FOLDER, f"{family.NAME}.json")


def load(family):
    return fingerprint.load(path(family))


def save(family, prints):
    os.makedirs(FOLDER, exist_ok=True)
    fingerprint.dump(path(family), prints)


def measure(shape, key):
    """fingerprint of the part's one solid (bac-cad 0.1.0 can't measure the compound around it)"""
    if len(shape.Solids) != 1:
        raise BuildError(f"{key}: {len(shape.Solids)} solids, a released part is one solid")
    return fingerprint.measure(shape.Solids[0])


def changes(prints, key, shape):
    """problems if ``key`` is released and ``shape`` differs from it"""
    if key not in prints:
        return []
    diff = fingerprint.compare(prints[key], measure(shape, key))
    return (
        [f"{key}: geometry differs from the released fingerprint, bump the version ({'; '.join(diff)})"] if diff else []
    )
