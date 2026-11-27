# SPDX-License-Identifier: Apache-2.0
"""Build the portable forwarding core and run its sanitizer-backed cases."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(sys.platform.startswith('linux'), 'Native forwarding checks currently target Linux')
class RadioLinkTests(unittest.TestCase):
    def test_native_protocol_cases(self):
        source = Path(__file__).resolve().parents[3] / 'small-node/tests/radio_link'
        with tempfile.TemporaryDirectory(prefix='bac-radio-link-') as build:
            commands = [
                ['cmake', '-S', str(source), '-B', build],
                ['cmake', '--build', build, '-j2'],
                ['ctest', '--test-dir', build, '--output-on-failure', '-j2'],
            ]
            for command in commands:
                result = subprocess.run(command, capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
