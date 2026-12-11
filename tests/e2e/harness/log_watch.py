# SPDX-License-Identifier: Apache-2.0
"""Bounded-memory error scanning of long-running E2E logs, and the wait for Renode machines to report a state.

Usage: log_watch.py LOG --offset BYTES --state paused|resumed [--pid PID] [--timeout SECONDS]
"""

import argparse
import os
import re
import sys
import time
from pathlib import Path

MACHINE_STATE = re.compile(rb'\[INFO\] ([^\s:]+): Machine (started|paused|resumed)\.')
# A machine already paused, an aborted one included, logs no new pause.
LEAVES = {'paused': (b'started', b'resumed'), 'resumed': (b'paused',)}


class LogErrorWatcher:
    MARKERS = (b'exception', b'forward_fatal', b'there was an error', b'error while',
               b'[error]', b'[fatal]')
    CHUNK_SIZE = 64 * 1024

    def __init__(self, paths):
        self.paths = tuple(Path(path) for path in paths)
        self.positions = {}
        self.overlap = max(map(len, self.MARKERS)) - 1

    def check(self):
        for path in self.paths:
            try:
                stream = path.open('rb')
            except FileNotFoundError:
                continue
            with stream:
                info = os.fstat(stream.fileno())
                identity = (info.st_dev, info.st_ino)
                old_identity, offset, tail = self.positions.get(path, (None, 0, b''))
                if identity != old_identity or info.st_size < offset:
                    offset, tail = 0, b''
                stream.seek(offset)
                while chunk := stream.read(self.CHUNK_SIZE):
                    data = tail + chunk.lower()
                    if any(marker in data for marker in self.MARKERS):
                        raise RuntimeError(f'Simulator/firmware error in {path}')
                    tail = data[-self.overlap:]
                self.positions[path] = (identity, stream.tell(), tail)


def last_states(path, end):
    """The last state each machine logged before byte `end`."""
    last = {}
    with Path(path).open('rb') as stream:
        while stream.tell() < end and (line := stream.readline(end - stream.tell())):
            last.update(MACHINE_STATE.findall(line))
    return last


def states_after(path, offset):
    """Every (machine, state) logged past byte `offset`, in order."""
    with Path(path).open('rb') as stream:
        stream.seek(offset)
        return MACHINE_STATE.findall(stream.read())


def wait_for_state(path, offset, state, timeout=10.0, check=lambda: None):
    """Wait until each machine in another state at byte `offset` logs `Machine <state>.` past it."""
    before = last_states(path, offset)
    limit = time.monotonic() + timeout
    while True:
        after = states_after(path, offset)
        # A start that reaches the log only after the command still means the machine was running.
        known = {**{name: what for name, what in after if what == b'started'}, **before}
        due = {name for name, last in known.items() if last in LEAVES[state]}
        if known and due <= {name for name, what in after if what == state.encode()}:
            return
        check()
        if time.monotonic() > limit:
            raise TimeoutError(f'Renode did not report every machine {state} within {timeout:g}s')
        time.sleep(0.05)


def main():
    parser = argparse.ArgumentParser(
        description='Wait for the Renode machines to report a state after a monitor command.')
    parser.add_argument('log', type=Path)
    parser.add_argument('--offset', type=int, required=True)
    parser.add_argument('--state', choices=('paused', 'resumed'), required=True)
    parser.add_argument('--pid', type=int)
    parser.add_argument('--timeout', type=float, default=10.0)
    args = parser.parse_args()

    def check():
        if args.pid is None:
            return
        try:
            os.kill(args.pid, 0)
        except ProcessLookupError:
            raise RuntimeError(f'Renode exited before every machine was {args.state}') from None
        except PermissionError:
            pass

    try:
        wait_for_state(args.log, args.offset, args.state, args.timeout, check)
    except (RuntimeError, TimeoutError) as exc:
        sys.exit(str(exc))


if __name__ == '__main__':
    main()
