# SPDX-License-Identifier: Apache-2.0
"""Build the portable forwarding core and run its sanitizer-backed cases."""
import subprocess
import platform
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(sys.platform.startswith('linux'), 'Native forwarding checks currently target Linux')
class RadioLinkTests(unittest.TestCase):
    def test_native_protocol_cases(self):
        required = ('cmake', 'ctest', 'cc', 'setarch')
        missing = [name for name in required if shutil.which(name) is None]
        if missing:
            self.skipTest('Sanitizer checks need: ' + ', '.join(missing))
        if shutil.which('ninja'):
            generator = 'Ninja'
        elif shutil.which('make'):
            generator = 'Unix Makefiles'
        else:
            self.skipTest('Sanitizer checks need Ninja or Make')
        # Match coverage.sh: older ASan runtimes can collide with Linux ASLR.
        # A restricted container may forbid personality(ADDR_NO_RANDOMIZE).
        runner = ['setarch', platform.machine(), '-R']
        probe = subprocess.run([*runner, sys.executable, '-c', 'pass'],
                               capture_output=True, text=True, timeout=10)
        if probe.returncode:
            self.skipTest('Sanitizer checks require permission for setarch -R: ' +
                          probe.stderr.strip())
        source = Path(__file__).resolve().parents[3] / 'small-node/tests/radio_link'
        with tempfile.TemporaryDirectory(prefix='bac-radio-link-') as build:
            commands = [
                ['cmake', '-S', str(source), '-B', build, '-G', generator],
                ['cmake', '--build', build, '-j2'],
                [*runner, 'ctest', '--test-dir', build, '--output-on-failure', '-j2'],
            ]
            for command in commands:
                result = subprocess.run(command, capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
