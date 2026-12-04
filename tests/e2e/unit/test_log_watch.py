# SPDX-License-Identifier: Apache-2.0
"""Late errors remain visible with incremental and rotated simulator logs."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness.log_watch import LogErrorWatcher


class LogWatchTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'simulator.log'
        self.watcher = LogErrorWatcher([self.path])

    def test_missing_then_created_and_repeated_clean_checks(self):
        self.watcher.check()
        self.path.write_bytes(b'ordinary startup\n')
        self.watcher.check()
        self.watcher.check()

    def test_split_marker_between_polls(self):
        self.path.write_bytes(b'ordinary log\nExc')
        self.watcher.check()
        with self.path.open('ab') as stream:
            stream.write(b'eption: late failure\n')
        with self.assertRaisesRegex(RuntimeError, 'Simulator/firmware error'):
            self.watcher.check()

    def test_split_marker_at_read_boundary(self):
        self.path.write_bytes(b'x' * (LogErrorWatcher.CHUNK_SIZE - 3) + b'EXCEPTION')
        with self.assertRaises(RuntimeError):
            self.watcher.check()

    def test_truncated_log_is_rescanned(self):
        self.path.write_bytes(b'x' * 100)
        self.watcher.check()
        self.path.write_bytes(b'[FATAL]')
        with self.assertRaises(RuntimeError):
            self.watcher.check()

    def test_replaced_log_is_rescanned(self):
        self.path.write_bytes(b'x' * 100)
        self.watcher.check()
        replacement = self.path.with_suffix('.replacement')
        replacement.write_bytes(b'Error while executing command' + b'x' * 100)
        replacement.replace(self.path)
        with self.assertRaises(RuntimeError):
            self.watcher.check()

    def test_oversized_clean_history_then_new_error(self):
        self.path.write_bytes(b'x' * (LogErrorWatcher.CHUNK_SIZE * 3))
        self.watcher.check()
        with self.path.open('ab') as stream:
            stream.write(b'\nFORWARD_FATAL error=-5\n')
        with self.assertRaises(RuntimeError):
            self.watcher.check()
