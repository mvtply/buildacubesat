# SPDX-License-Identifier: Apache-2.0
"""Exercise runner signals and early exits with lightweight process doubles."""

import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[1] / "run.sh"
RADIO = Path(__file__).resolve().parents[1] / "radio" / "run.py"
MOCK = r'''#!/usr/bin/env python3
import os, signal, subprocess, sys, time
from pathlib import Path
name = Path(sys.argv[0]).name
root = Path(os.environ['E2E_MOCK_DIR'])
(root / (name + '.args')).write_text(' '.join(sys.argv[1:]))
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
    for address in (1, 8):
        ext = ((address << 18) | (8 << 12)).to_bytes(4, 'big')
        for offset, chunk in enumerate((ext + bytes(4), bytes(7))):
            canid = (24 << 13) | (address << 7) | (2 if offset == 0 else 5)
            print(f'({time.time()}) vcan0 {canid:08X} [{len(chunk)}] {chunk.hex(" ")}', flush=True)
elif name == 'BacSbc':
    print('INIT CAN: device: [vcan0]', flush=True)
    print('CspInterface: connected to CAN interface', flush=True)
    time.sleep(float(os.environ.get('E2E_MOCK_STARTUP_DELAY', '0')))
    if '-r' in sys.argv:
        print('CspInterface: initialized (interface=vcan0, node=24, redundant=vcan1)', flush=True)
        print('CspInterface: bus off on vcan0, the default route moves to vcan1', flush=True)
    else:
        print('CspInterface: initialized (interface=vcan0, node=24)', flush=True)
    (root / 'sbc-ready').write_text(str(time.time()))
    if os.environ.get('E2E_MOCK_POST_EXIT'):
        time.sleep(0.3)
        stop(None, None)
if name == 'renode':
    import re, shlex, threading
    script = next((x.split('include ', 1)[1].strip('"') for x in sys.argv if x.startswith('include "')), None)
    machines = re.findall(r'mach create "([^"]+)"', Path(script).read_text()) if script else ['eps']
    if os.environ.get('E2E_MOCK_RADIO'):
        for logfile in re.findall(r'CreateFileBackend "([^"\n]+)"', Path(script).read_text()):
            Path(logfile).write_text('FORWARD_READY endpoint=2\n')
    def state(what, names):
        return ''.join(f'\r00:00:00.0000 [INFO] {m}: Machine {what}.\n' for m in names)
    print('(monitor) ' + '; '.join(v for k, v in zip(sys.argv, sys.argv[1:]) if k == '-e'), flush=True)
    print(state('started', machines), end='', flush=True)
    acks = int(os.environ.get('E2E_MOCK_PAUSE_ACKS', '-1'))
    late, lock = [], threading.Lock()
    def flush_late():
        with lock:
            if late:
                print(late.pop(0), end='', flush=True)
    def report(what, delay):
        with lock:
            print(state(what, machines[:-1]), end='', flush=True)
            late.append(state(what, machines[-1:]))
        timer = threading.Timer(delay, flush_late)
        timer.daemon = True
        timer.start()
    began = time.monotonic()
    for line in sys.stdin:
        with (root / 'renode.commands').open('a') as fh:
            fh.write(line)
        print(f'({machines[-1]}) {line}', end='', flush=True)
        if line.strip() == 'pause' and os.environ.get('E2E_MOCK_RENODE_CRASH'):
            print('System.ArgumentOutOfRangeException: mock RTC failure', flush=True)
            stop(None, None)
        if line.strip() == 'pause' and acks != 0:
            acks -= 1
            report('paused', float(os.environ.get('E2E_MOCK_ACK_DELAY', '0')))
        if line.strip() == 'start':
            report('resumed', float(os.environ.get('E2E_MOCK_RESUME_DELAY', '0')))
        if line.startswith('e2e_checkpoint'):
            label = shlex.split(line)[1]
            text = f'E2E_CHECKPOINT {label} {time.time()} {time.monotonic()-began}'
            with open(os.environ['E2E_CHECKPOINTS'], 'a') as fh:
                fh.write(text + '\n')
            text = f'\r{text}\r\r\n'
            with lock:
                if late:
                    text = text[:-7] + late.pop(0) + text[-7:]
            if os.environ.get('E2E_MOCK_SPLIT_LOG'):
                text = text[:-7] + '\r00:00:00.0000 [INFO] eps: mock line.\n' + text[-7:]
            print(text, end='', flush=True)
            if os.environ.get('E2E_MOCK_INTERACTIVE_EXCEPTION'):
                print(os.environ['E2E_MOCK_INTERACTIVE_EXCEPTION'], flush=True)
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
    def exercise(self, sig=None, early_exit=False, renode_crash=False, startup_delay=0, dual=False, scenario=False, interactive=False, post_exit=False, interactive_exception=False, radio=False,
                 ack_delay=0, pause_acks=None, resume_delay=0, split_log=False, out_name='logs'):
        with tempfile.TemporaryDirectory(prefix='bac-e2e-runner-') as tmp:
            root = Path(tmp)
            for name in ('ip', 'candump', 'renode', 'BacSbc', 'cansend'):
                executable = root / name
                executable.write_text(MOCK)
                executable.chmod(0o755)
            elf = root / 'eps.elf'
            elf.touch()
            (root / 'radio.elf').touch()
            scenario_path = root / 'selected.toml'
            scenario_path.write_text('[sbc]\nbinary="BacSbc"\n[nodes.eps]\nprofile="eps"\nelf="eps.elf"\n'
                                     '[nodes.mcu1]\nprofile="radio"\nelf="radio.elf"\n')
            if radio:
                for name in ('ground.elf', 'adapter.so'):
                    (root / name).touch()
                scenario_path.write_text(scenario_path.read_text().replace('profile="radio"', 'profile="radio-forward"') +
                                         '[radio]\nslot="mcu1"\nground_elf="ground.elf"\nadapter="adapter.so"\n')
                # Only adapter launches are replaced; scenario parsing stays real.
                import sys
                adapter_mock = root / 'python3'
                adapter_mock.write_text('#!' + sys.executable + '\n' + r'''import os,sys,subprocess,signal,time
from pathlib import Path
args = sys.argv[1:]
if args and args[0] == '-u':
    args = args[1:]
if len(args) < 2 or args[1] not in ('sbc', 'ground') or not args[0].endswith('/radio/stream.py'):
    os.execv(sys.executable, [sys.executable, *sys.argv[1:]])
name = args[1] + '-adapter'
root = Path(os.environ['E2E_MOCK_DIR'])
child = subprocess.Popen(['sleep','1000'])
(root / (name + '.pids')).write_text(f'{os.getpid()} {child.pid}')
def stop(*args):
    child.terminate(); child.wait(); sys.exit(0)
signal.signal(signal.SIGTERM, stop)
while True: time.sleep(1)
''')
                adapter_mock.chmod(0o755)
            artifact_args = (['--scenario', str(scenario_path)] if scenario else
                             ['--eps-elf', str(elf), '--sbc-bin', str(root / 'BacSbc')])
            env = dict(os.environ, E2E_MOCK_DIR=str(root), PATH=f'{root}:{os.environ["PATH"]}')
            if radio:
                env['E2E_MOCK_RADIO'] = '1'
            if early_exit:
                env['E2E_MOCK_EXIT'] = '1'
            if renode_crash:
                env['E2E_MOCK_RENODE_CRASH'] = '1'
            if interactive_exception:
                env['E2E_MOCK_INTERACTIVE_EXCEPTION'] = (interactive_exception if isinstance(interactive_exception, str)
                                                         else 'System.ArgumentOutOfRangeException: mock RTC failure')
            if post_exit:
                env['E2E_MOCK_POST_EXIT'] = '1'
            env['E2E_MOCK_STARTUP_DELAY'] = str(startup_delay)
            env['E2E_MOCK_ACK_DELAY'] = str(ack_delay)
            env['E2E_MOCK_RESUME_DELAY'] = str(resume_delay)
            env.pop('E2E_STATE_TIMEOUT', None)
            if pause_acks is not None:
                env['E2E_MOCK_PAUSE_ACKS'] = str(pause_acks)
                env['E2E_STATE_TIMEOUT'] = '1'
            if split_log:
                env['E2E_MOCK_SPLIT_LOG'] = '1'
            timed = (early_exit or renode_crash or startup_delay or dual or ack_delay or pause_acks is not None
                     or split_log or out_name != 'logs')
            mode_args = ['--interactive'] if interactive else ['--seconds', '1' if timed else '120']
            renode_txt = root / out_name / ('latest/renode.txt' if radio else 'renode.txt')
            checkpoints_txt = renode_txt.with_name('checkpoints.txt')
            with (root / 'output').open('w+') as output:
                proc = subprocess.Popen(
                    ['bash', str(RUNNER), *artifact_args,
                     '--out', str(root / out_name), *mode_args,
                     *(('--vcan2', 'vcan1') if dual else ())],
                    env=env, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
                try:
                    if sig is not None:
                        deadline = time.monotonic() + 10
                        while not (root / 'sbc-ready').exists():
                            if proc.poll() is not None or time.monotonic() > deadline:
                                self.fail('runner did not reach observation')
                            time.sleep(0.02)
                        if interactive:
                            while ('FORWARD_LAB_STARTED' if radio else '== interactive session:') not in (root / 'output').read_text():
                                if proc.poll() is not None or time.monotonic() > deadline:
                                    self.fail('runner did not enter interactive mode')
                                time.sleep(0.02)
                        began = time.monotonic()
                        proc.send_signal(sig)
                        self.assertEqual(proc.wait(timeout=10), 128 + sig)
                        self.assertLess(time.monotonic() - began, 10)
                    else:
                        self.assertNotEqual(proc.wait(timeout=15), 0)
                        output.seek(0)
                        text = output.read()
                        lines = renode_txt.read_bytes().replace(b'\r', b'').decode().split('\n')
                        for label, state, delay in (('end', 'paused', ack_delay), ('start', 'resumed', resume_delay)):
                            if delay:
                                found = [i for i, line in enumerate(lines) if f'E2E_CHECKPOINT {label}' in line]
                                logged = [i for i, line in enumerate(lines) if line.endswith(f'Machine {state}.')]
                                self.assertEqual(len(found), 1, lines)
                                self.assertRegex(lines[found[0]], rf'^E2E_CHECKPOINT {label} [0-9.]+ [0-9.]+$')
                                self.assertLess(max(logged), found[0])
                        if pause_acks is not None:
                            self.assertIn('did not report every machine paused within 1s', text)
                            self.assertNotIn('e2e_checkpoint "end"', (root / 'renode.commands').read_text())
                            self.assertNotIn('E2E_CHECKPOINT end', renode_txt.read_text())
                            self.assertNotIn('E2E_CHECKPOINT end', checkpoints_txt.read_text())
                            if not radio:
                                self.assertIn('expected exactly one start and end monitor checkpoint', text)
                        if out_name != 'logs':
                            echoed = [line for line in renode_txt.read_bytes().decode(errors='replace').splitlines()
                                      if 'e2e_checkpoint' in line]
                            self.assertEqual(len(echoed), 2, echoed)
                            self.assertEqual([line for line in echoed if out_name in line], [])
                        if 'exception' in out_name:
                            self.assertIn('PASS  Renode reported no exceptions', text)
                            self.assertNotIn('FAIL  Renode reported no exceptions', text)
                        if split_log:
                            self.assertNotIn('independent observation window recorded', text)
                            self.assertIn('observation covers at least three publication periods', text)
                            for label in ('start', 'end'):
                                self.assertRegex(checkpoints_txt.read_text(),
                                                 rf'(?m)^E2E_CHECKPOINT {label} [0-9.]+ [0-9.]+$')
                                self.assertEqual(checkpoints_txt.read_text().count(f'E2E_CHECKPOINT {label} '), 1)
                        if interactive_exception:
                            self.assertIn('Simulator/firmware error' if radio else 'Renode reported an error during the interactive session', text)
                        if post_exit:
                            self.assertIn('exited unexpectedly', text)
                            self.assertNotIn('== 6. checks ==', text)
                        if early_exit:
                            self.assertIn('SBC exited before opening its CAN interface', text)
                            self.assertNotIn('E2E_CHECKPOINT start',
                                             (root / out_name / 'renode.txt').read_text())
                            self.assertEqual(checkpoints_txt.read_text(), '')
                        if renode_crash:
                            self.assertIn('== 6. checks ==', text)
                            self.assertRegex(text, r'FAIL  Renode reported no exceptions')
                            self.assertIn('expected exactly one start and end monitor checkpoint', text)
                        if startup_delay:
                            start_line = next(line for line in checkpoints_txt.read_text().splitlines()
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
                    if radio:
                        self.assertIn('-a 127.0.0.1 -p 50010', (root / 'BacSbc.args').read_text())
                        if interactive_exception:
                            for role in ('sbc', 'ground'):
                                self.assertTrue((root / (role + '-adapter.pids')).exists(),
                                                f'{role} adapter escaped the interpreter mock')
                    else:
                        self.assertEqual((root / 'BacSbc.args').read_text(),
                                         '-c vcan0' + (' -r vcan1' if dual else ''))
                    if interactive:
                        self.assertNotIn('== 6. checks ==', (root / 'output').read_text())
                    if scenario:
                        script = (root / out_name / 'scenario.resc').read_text()
                        self.assertIn('mach create "eps"', script)
                        self.assertIn('mach create "mcu1"', script)
                        self.assertEqual(script.count('CreateSocketCANBridge'), 1)
                    self.assertEqual(list((root / out_name).glob('monitor.*')), [])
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

    def test_radio_simulator_failure_cleans_up_adapters(self):
        self.exercise(scenario=True, interactive=True, radio=True, interactive_exception=True)

    def test_radio_sigterm_cleans_up_adapters_and_process_groups(self):
        self.exercise(sig=signal.SIGTERM, scenario=True, interactive=True, radio=True)

    def test_radio_sigint_cleans_up_adapters_and_process_groups(self):
        self.exercise(sig=signal.SIGINT, scenario=True, interactive=True, radio=True)

    def test_interactive_sigterm_and_satellite_arguments(self):
        self.exercise(signal.SIGTERM, scenario=True, interactive=True)

    def test_interactive_sigint_cleans_up_all_children(self):
        self.exercise(signal.SIGINT, scenario=True, interactive=True)

    def test_interactive_detects_simulator_exception_and_cleans_up(self):
        self.exercise(scenario=True, interactive=True, interactive_exception=True)

    def test_interactive_detects_monitor_error_and_cleans_up(self):
        self.exercise(scenario=True, interactive=True,
                      interactive_exception='Error while executing monitor command')

    def test_interactive_detects_sbc_exit_and_cleans_up(self):
        self.exercise(scenario=True, interactive=True, post_exit=True)

    def test_invalid_state_timeout_fails_before_starting_processes(self):
        for value in ('0', '-1', '1.5', 'x'):
            with self.subTest(value=value):
                env = dict(os.environ, E2E_STATE_TIMEOUT=value)
                for command in (['bash', str(RUNNER), '--seconds', '1'],
                                [sys.executable, str(RADIO), '--manifest', 'unused', '--out', 'unused']):
                    result = subprocess.run(command, capture_output=True, text=True, env=env)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn('E2E_STATE_TIMEOUT must be a positive integer', result.stderr)
                    self.assertNotIn('== 1. virtual bus ==', result.stdout)

    def test_invalid_mode_and_unsupported_options_fail_before_starting_processes(self):
        # GDS flags are deferred to the forwarding integration.
        for args in (['--interactive', '--seconds', '20'],
                     ['--gds-port', '50000'], ['--gds-host', 'localhost']):
            with self.subTest(args=args):
                result = subprocess.run(['bash', str(RUNNER), *args], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn('== 1. virtual bus ==', result.stdout)

    def test_scenario_sigterm_cleans_up_all_children(self):
        self.exercise(signal.SIGTERM, scenario=True)

    def test_scenario_early_sbc_exit_cleans_up_all_children(self):
        self.exercise(early_exit=True, scenario=True)

    def test_scenario_crash_still_runs_per_node_checks(self):
        self.exercise(renode_crash=True, scenario=True)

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

    def test_end_checkpoint_waits_for_a_late_pause(self):
        self.exercise(ack_delay=1.5)

    def test_scenario_end_checkpoint_waits_for_every_machine_paused(self):
        self.exercise(scenario=True, ack_delay=1.5)

    def test_radio_end_checkpoint_waits_for_a_late_pause(self):
        self.exercise(scenario=True, radio=True, ack_delay=1.5)

    def test_missing_pause_leaves_no_end_checkpoint(self):
        self.exercise(scenario=True, pause_acks=0)

    def test_radio_missing_pause_leaves_no_end_checkpoint(self):
        self.exercise(scenario=True, radio=True, pause_acks=0)

    def test_failover_end_needs_a_pause_after_the_first_one(self):
        self.exercise(dual=True, pause_acks=1)

    def test_failover_start_checkpoint_waits_for_a_late_resume(self):
        self.exercise(dual=True, resume_delay=1.5)

    def test_checkpoints_split_in_the_renode_log_still_give_the_window(self):
        self.exercise(scenario=True, split_log=True)

    def test_radio_checkpoints_split_in_the_renode_log_still_give_the_window(self):
        self.exercise(scenario=True, radio=True, split_log=True)

    def test_the_monitor_lines_carry_no_output_path(self):
        self.exercise(scenario=True, out_name='out-marker')

    def test_radio_monitor_lines_carry_no_output_path(self):
        self.exercise(scenario=True, radio=True, out_name='out-marker')

    def test_a_legacy_run_in_a_folder_named_exception_passes_its_exception_check(self):
        self.exercise(out_name='rtc-exception')


if __name__ == '__main__':
    unittest.main()
