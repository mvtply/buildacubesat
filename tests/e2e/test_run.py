# SPDX-License-Identifier: Apache-2.0
"""Exercise runner signals and early exits with lightweight process doubles."""

import os
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

RUNNER = Path(__file__).with_name("run.sh").resolve()
MOCK = r'''#!/usr/bin/env python3
import os, signal, subprocess, sys, time
from pathlib import Path
name = Path(sys.argv[0]).name
root = Path(os.environ['E2E_MOCK_DIR'])
if name == 'ip':
    sys.exit(0)
if name == 'cansend':
    (root / 'cansend.args').write_text(' '.join(sys.argv[1:]))
    sys.exit(0)
if name == 'BacSbc' and os.environ.get('E2E_MOCK_EXIT'):
    print('INIT CAN: device: [vcan0]', flush=True)
    print('mock deployment exited', flush=True)
    sys.exit(0)
child = subprocess.Popen(['sleep', '1000'])
(root / (name + '.pids')).write_text(f'{os.getpid()} {child.pid}')
def stop(signum, frame):
    child.terminate()
    child.wait()
    sys.exit(0)
signal.signal(signal.SIGTERM, stop)
if name == 'candump':
    print(f'({time.time()}) vcan0 08030082 [1] 00', flush=True)
elif name == 'BacSbc':
    print('INIT CAN: device: [vcan0]', flush=True)
    time.sleep(float(os.environ.get('E2E_MOCK_STARTUP_DELAY', '0')))
    if '-r' in sys.argv:
        print('CspInterface: initialized (interface=vcan0, node=24, redundant=vcan1)', flush=True)
        print('CspInterface: bus off on vcan0, the default route moves to vcan1', flush=True)
    else:
        print('CspInterface: initialized (interface=vcan0, node=24)', flush=True)
    (root / 'sbc-ready').write_text(str(time.time()))
if name == 'renode':
    began = time.monotonic()
    for line in sys.stdin:
        with (root / 'renode.commands').open('a') as fh:
            fh.write(line)
        if line.strip() == 'pause' and os.environ.get('E2E_MOCK_RENODE_CRASH'):
            print('System.ArgumentOutOfRangeException: mock RTC failure', flush=True)
            stop(None, None)
        if line.startswith('e2e_checkpoint'):
            label = line.split()[1].strip('"')
            print(f'E2E_CHECKPOINT {label} {time.time()} {time.monotonic()-began}', flush=True)
else:
    child.wait()
'''


def running(pid):
    try:
        # A killed orphan can remain a zombie until the container's init reaps
        # it. It consumes no CPU and must not be mistaken for a running job.
        return Path(f"/proc/{pid}/stat").read_text().split(') ')[1][0] != 'Z'
    except FileNotFoundError:
        return False


@unittest.skipUnless(os.name == 'posix' and Path('/proc').exists(), 'Linux runner lifecycle checks')
class RunnerTests(unittest.TestCase):
    def exercise(self, sig=None, early_exit=False, renode_crash=False, startup_delay=0, dual=False):
        with tempfile.TemporaryDirectory(prefix='bac-e2e-runner-') as tmp:
            root = Path(tmp)
            for name in ('ip', 'candump', 'renode', 'BacSbc', 'cansend'):
                executable = root / name
                executable.write_text(MOCK)
                executable.chmod(0o755)
            elf = root / 'eps.elf'
            elf.touch()
            env = dict(os.environ, E2E_MOCK_DIR=str(root), PATH=f'{root}:{os.environ["PATH"]}')
            if early_exit:
                env['E2E_MOCK_EXIT'] = '1'
            if renode_crash:
                env['E2E_MOCK_RENODE_CRASH'] = '1'
            env['E2E_MOCK_STARTUP_DELAY'] = str(startup_delay)
            with (root / 'output').open('w+') as output:
                proc = subprocess.Popen(
                    ['bash', str(RUNNER), '--eps-elf', str(elf), '--sbc-bin', str(root / 'BacSbc'),
                     '--out', str(root / 'logs'), '--seconds',
                     '1' if early_exit or renode_crash or startup_delay or dual else '120',
                     *(('--vcan2', 'vcan1') if dual else ())],
                    env=env, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
                try:
                    if sig is not None:
                        deadline = time.monotonic() + 10
                        while not (root / 'sbc-ready').exists():
                            if proc.poll() is not None or time.monotonic() > deadline:
                                self.fail('runner did not reach observation')
                            time.sleep(0.02)
                        began = time.monotonic()
                        proc.send_signal(sig)
                        self.assertEqual(proc.wait(timeout=10), 128 + sig)
                        self.assertLess(time.monotonic() - began, 10)
                    else:
                        self.assertNotEqual(proc.wait(timeout=15), 0)
                        output.seek(0)
                        text = output.read()
                        if early_exit:
                            self.assertIn('SBC exited before opening its CAN interface', text)
                            self.assertNotIn('E2E_CHECKPOINT start',
                                             (root / 'logs/renode.txt').read_text())
                        if renode_crash:
                            self.assertIn('== 6. checks ==', text)
                            self.assertIn('FAIL  Renode reported no exceptions', text)
                            self.assertIn('expected exactly one start and end monitor checkpoint', text)
                        if startup_delay:
                            renode_log = (root / 'logs/renode.txt').read_text()
                            start_line = next(line for line in renode_log.splitlines()
                                              if line.startswith('E2E_CHECKPOINT start '))
                            start_host = float(start_line.split()[2])
                            self.assertGreaterEqual(start_host, float((root / 'sbc-ready').read_text()))
                            self.assertIn('== 5. running for 1s ==', text)
                        if dual:
                            self.assertEqual((root / 'cansend.args').read_text(),
                                             'vcan0 20000040#0000000000000000')
                            commands = [line.split()[0] for line in
                                        (root / 'renode.commands').read_text().splitlines()]
                            self.assertEqual(commands[:3], ['pause', 'start', 'e2e_checkpoint'])
                            self.assertIn('== 6. checks ==', text)
                    self.assertEqual(list((root / 'logs').glob('monitor.*')), [])
                    for pid_file in root.glob('*.pids'):
                        for pid in map(int, pid_file.read_text().split()):
                            self.assertFalse(running(pid), f'left process {pid} running')
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                        try:
                            proc.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            proc.wait()
                    # Also contain leaks when a regression makes an assertion
                    # fail: child jobs deliberately have their own sessions.
                    for pid_file in root.glob('*.pids'):
                        for pid in map(int, pid_file.read_text().split()):
                            if running(pid):
                                os.kill(pid, signal.SIGKILL)

    def test_sigterm_cleans_up_all_children(self):
        self.exercise(signal.SIGTERM)

    def test_sigint_cleans_up_all_children(self):
        self.exercise(signal.SIGINT)

    def test_early_deployment_exit_fails_and_cleans_up(self):
        self.exercise(early_exit=True)

    def test_simulator_crash_still_runs_checker_and_cleans_up(self):
        self.exercise(renode_crash=True)

    def test_observation_waits_for_delayed_interface_readiness(self):
        self.exercise(startup_delay=1.2)

    def test_dual_bus_injects_bus_off_before_observation(self):
        self.exercise(dual=True)


if __name__ == '__main__':
    unittest.main()
