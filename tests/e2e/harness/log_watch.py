# SPDX-License-Identifier: Apache-2.0
"""Incremental, bounded-memory error scanning for long-running E2E logs."""

import os
from pathlib import Path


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
