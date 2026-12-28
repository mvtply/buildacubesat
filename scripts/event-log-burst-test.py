#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sends the longest sequence that cmdSeq takes, CMD_NO_OP without a pause, to a native BacSbc and looks for each
command in its event log. Needs the F Prime environment and no other GDS on port 50000.

Usage: event-log-burst-test.py BACSBC DICTIONARY FOLDER
The log goes into a temporary folder in FOLDER, which has to be on a disk: an fsync takes no time in RAM.
"""

import json
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

COMMANDS = 269  # one more does not fit into the buffer of cmdSeq


def records(folder):
    for path in folder.glob("*.com"):
        data, at = path.read_bytes(), 0
        while at + 2 <= len(data):
            size = int.from_bytes(data[at:at + 2], "big")
            yield data[at + 2:at + 2 + size]
            at += 2 + size


def wait(condition, seconds):
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        time.sleep(0.2)
    return condition()


def burst(binary, dictionary, work, log):
    """What went wrong, or None."""
    events = {e["name"]: e["id"] for e in json.loads(dictionary.read_text(encoding="utf-8"))["events"]}
    received = events["CdhCore.cmdDisp.NoOpReceived"].to_bytes(4, "big")
    use = ["--dictionary", str(dictionary)]
    console = work / "sbc.txt"
    running = []

    def run(*command):
        subprocess.run([*command, *use], check=True, stdout=subprocess.DEVNULL, cwd=work)

    def start(output, *command):
        with open(output, "wb") as out:
            running.append(subprocess.Popen(command, stdout=out, stderr=out, cwd=work))
        return running[-1]

    def logged():
        return sum(packet[2:6] == received for packet in records(log))

    (work / "s.seq").write_text("R00:00:00 CdhCore.cmdDisp.CMD_NO_OP\n" * COMMANDS, encoding="utf-8")
    run("fprime-seqgen", "s.seq", "s.bin")
    try:
        start(work / "gds.txt", "fprime-gds", "-n", "--gui", "none", *use, "--ip-address", "127.0.0.1", "--logs", "gds")
        sbc = start(console, str(binary), "-a", "127.0.0.1", "-p", "50000", "-l", str(log))
        if not wait(lambda: b"Connected to 127.0.0.1:50000" in console.read_bytes(), 60):
            return "BacSbc does not reach the GDS"
        for _ in range(20):  # fprime-cli can send before its link to the GDS is up, and the command gets lost
            run("fprime-cli", "command-send", "BacSbc.cmdSeq.CS_RUN", "--arguments", "s.bin", "NO_BLOCK")
            if wait(lambda: b"OpCodeDispatched" in console.read_bytes(), 2):
                break
        else:
            return "no command reaches BacSbc"
        wait(lambda: logged() == COMMANDS or sbc.poll() is not None, 60)
        sbc.send_signal(signal.SIGINT)
        code = sbc.wait(20)  # an assert ends BacSbc a second later, when the log may be complete already
        asserts = [x for x in console.read_text(errors="replace").splitlines() if "Assert" in x]
        if code != 0 or logged() != COMMANDS:
            return f"BacSbc ended with {code}, {logged()} of {COMMANDS} commands in the log {''.join(asserts[:1])}"
        return None
    finally:
        for process in running:
            process.send_signal(signal.SIGINT)  # the GDS leaves its own processes behind on any other
            process.wait(20)


def main():
    binary, dictionary, folder = (Path(arg).resolve() for arg in sys.argv[1:4])
    with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory(dir=folder) as log:
        problem = burst(binary, dictionary, Path(work), Path(log))
    print(f"FAIL  {problem}" if problem else f"ok  all {COMMANDS} commands are in the log")
    return 1 if problem else 0


if __name__ == "__main__":
    sys.exit(main())
