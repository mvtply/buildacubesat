# SPDX-License-Identifier: Apache-2.0
"""Renode monitor command for independent host/virtual observation times.

Loaded by Renode's IronPython interpreter, not by the host Python checker.
"""

import time

from System import Environment


def mc_e2e_checkpoint(label):
    line = "E2E_CHECKPOINT {0} {1:.9f} {2:.9f}".format(
        label, time.time(), self.Machine.ElapsedVirtualTime.TimeElapsed.TotalSeconds)
    path = Environment.GetEnvironmentVariable("E2E_CHECKPOINTS")
    # Renode's logging thread writes to the monitor output too, and can split a line there.
    if path:
        with open(path, "a") as stream:
            stream.write(line + "\n")
    else:
        print("E2E_CHECKPOINTS unset, checkpoint not written")
    print(line)
