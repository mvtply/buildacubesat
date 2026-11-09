# SPDX-License-Identifier: Apache-2.0
"""Renode monitor command for independent host/virtual observation times.

Loaded by Renode's IronPython interpreter, not by the host Python checker.
"""

import time


def mc_e2e_checkpoint(label):
    print("E2E_CHECKPOINT {0} {1:.9f} {2:.9f}".format(
        label, time.time(), self.Machine.ElapsedVirtualTime.TimeElapsed.TotalSeconds))
