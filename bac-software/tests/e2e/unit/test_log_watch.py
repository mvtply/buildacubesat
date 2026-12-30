# SPDX-License-Identifier: Apache-2.0
"""Late errors remain visible with incremental and rotated simulator logs."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness.log_watch import LogErrorWatcher, wait_for_state

SCRIPT = Path(__file__).resolve().parents[1] / 'harness' / 'log_watch.py'
STARTED = b'04:52:20.1000 [INFO] eps: Machine started.\n04:52:20.1001 [INFO] mcu1: Machine started.\n'
EPS_PAUSED = b'\r04:52:34.4123 [INFO] eps: Machine paused.\n'
MCU1_PAUSED = b'\r04:52:34.4124 [INFO] mcu1: Machine paused.\n'
PAUSED = EPS_PAUSED + MCU1_PAUSED
EPS_RESUMED, MCU1_RESUMED = (line.replace(b'paused', b'resumed') for line in (EPS_PAUSED, MCU1_PAUSED))
RESUMED = EPS_RESUMED + MCU1_RESUMED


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


class MachineStateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'renode.txt'
        self.path.write_bytes(STARTED + b'pause\nPausing emulation...\n')

    def append(self, data):
        with self.path.open('ab') as stream:
            stream.write(data)

    def command_line(self, offset, *extra):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.path), '--offset', str(offset),
                               '--state', 'paused', *extra], capture_output=True, text=True)

    def test_every_running_machine_must_report(self):
        self.append(EPS_PAUSED)
        with self.assertRaisesRegex(TimeoutError, 'did not report every machine paused'):
            wait_for_state(self.path, len(STARTED), 'paused', timeout=0.2)
        self.append(MCU1_PAUSED)
        wait_for_state(self.path, len(STARTED), 'paused', timeout=0.2)

    def test_a_pause_logged_before_the_command_does_not_count(self):
        self.append(PAUSED + b'start\n' + RESUMED + b'pause\n')
        with self.assertRaises(TimeoutError):
            wait_for_state(self.path, self.path.stat().st_size, 'paused', timeout=0.2)

    def test_a_machine_already_paused_is_not_waited_for(self):
        self.append(EPS_PAUSED)
        offset = self.path.stat().st_size
        with self.assertRaises(TimeoutError):
            wait_for_state(self.path, offset, 'paused', timeout=0.2)
        self.append(MCU1_PAUSED)
        wait_for_state(self.path, offset, 'paused', timeout=0.2)

    def test_a_resume_is_waited_for_from_the_paused_machines(self):
        self.append(PAUSED + b'start\n')
        offset = self.path.stat().st_size
        self.append(EPS_RESUMED)
        with self.assertRaises(TimeoutError):
            wait_for_state(self.path, offset, 'resumed', timeout=0.2)
        self.append(MCU1_RESUMED)
        wait_for_state(self.path, offset, 'resumed', timeout=0.2)

    def test_a_resume_does_not_count_as_a_pause(self):
        offset = self.path.stat().st_size
        self.append(RESUMED)
        with self.assertRaises(TimeoutError):
            wait_for_state(self.path, offset, 'paused', timeout=0.2)

    def test_a_late_pause_is_waited_for(self):
        offset = self.path.stat().st_size
        timer = threading.Timer(0.3, self.append, (PAUSED,))
        timer.start()
        self.addCleanup(timer.join)
        began = time.monotonic()
        wait_for_state(self.path, offset, 'paused', timeout=5)
        self.assertGreaterEqual(time.monotonic() - began, 0.25)

    def test_a_start_logged_after_the_command_is_waited_for(self):
        self.path.write_bytes(b'')
        self.append(b'pause\n' + STARTED + EPS_PAUSED)
        with self.assertRaises(TimeoutError):
            wait_for_state(self.path, 0, 'paused', timeout=0.2)
        self.append(MCU1_PAUSED)
        wait_for_state(self.path, 0, 'paused', timeout=0.2)

    def test_no_started_machine_never_counts_as_paused(self):
        self.path.write_bytes(b'pause\n')
        self.append(PAUSED)
        with self.assertRaises(TimeoutError):
            wait_for_state(self.path, 0, 'paused', timeout=0.2)

    def test_check_ends_the_wait(self):
        def gone():
            raise RuntimeError('Renode exited')
        with self.assertRaisesRegex(RuntimeError, 'Renode exited'):
            wait_for_state(self.path, 0, 'paused', timeout=5, check=gone)

    def test_command_line_exit_status(self):
        offset = self.path.stat().st_size
        missing = self.command_line(offset, '--timeout', '0.2')
        self.assertEqual(missing.returncode, 1)
        self.assertIn('did not report every machine paused within 0.2s', missing.stderr)
        self.append(PAUSED)
        self.assertEqual(self.command_line(offset).returncode, 0)

    @unittest.skipUnless(os.name == 'posix', 'signal 0 probes a process only on POSIX')
    def test_command_line_stops_once_renode_is_gone(self):
        gone = subprocess.Popen([sys.executable, '-c', 'pass'])
        gone.wait()
        began = time.monotonic()
        result = self.command_line(self.path.stat().st_size, '--pid', str(gone.pid))
        self.assertEqual(result.returncode, 1)
        self.assertIn('Renode exited before every machine was paused', result.stderr)
        self.assertLess(time.monotonic() - began, 5)


if __name__ == '__main__':
    unittest.main()
