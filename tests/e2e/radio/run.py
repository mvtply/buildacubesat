#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the experimental full radio path. No physical device is accessed."""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
children = []
logs = []
stopping = False
stop_signal = 0


def stop(signum, *unused):
    global stopping, stop_signal
    stopping = True
    stop_signal = signum


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--vcan', default='vcan0')
    parser.add_argument('--seconds', type=int)
    args = parser.parse_args()
    if args.seconds is not None and args.seconds <= 0:
        parser.error('--seconds must be positive')
    state_timeout = os.environ.get('E2E_STATE_TIMEOUT') or '10'
    if not re.fullmatch('[1-9][0-9]*', state_timeout):
        parser.error('E2E_STATE_TIMEOUT must be a positive integer')
    config = json.loads(args.manifest.read_text())
    radio = config['radio']
    args.gds_host = radio['gds_host']
    base = args.out.resolve()
    base.mkdir(parents=True, exist_ok=True)
    out = base / ('run-' + str(time.time_ns()))
    out.mkdir()
    if os.geteuid() == 0:
        owner = ROOT.stat()
        os.chown(out, owner.st_uid, owner.st_gid)
    latest = base / 'latest'
    if latest.exists() and not latest.is_symlink():
        parser.error('latest must be absent or a symlink')
    if latest.is_symlink():
        latest.unlink()
    latest.symlink_to(out.name, target_is_directory=True)
    args.manifest = out / 'scenario.json'
    args.manifest.write_text(json.dumps(config, indent=2) + '\n')
    # Render using the same registry, validation and shared CAN hub as #265.
    sys.path.insert(0, str(ROOT / 'tests/e2e'))
    from harness.scenario import render, ready
    from harness.log_watch import LogErrorWatcher, wait_for_state
    commands = render(config, args.vcan, out)
    scenario = out / 'scenario.resc'
    scenario.write_text(commands)

    def launch(name, command, **kwargs):
        log = (out / (name + '.txt')).open('w')
        logs.append(log)
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                   start_new_session=True, **kwargs)
        children.append((name, process))
        return process

    errors = LogErrorWatcher([out / 'renode.txt', out / 'ground-uart.txt',
                              *[out / (n['slot'] + '-uart.txt') for n in config['nodes']]])

    def healthy():
        for name, process in children:
            if process.poll() is not None:
                raise RuntimeError(f'{name} exited {process.returncode}; inspect {out}')
        errors.check()

    subprocess.run(['ip', 'link', 'add', 'dev', args.vcan, 'type', 'vcan'], check=True)
    subprocess.run(['ip', 'link', 'set', args.vcan, 'up'], check=True)
    launch('candump', ['candump', '-ta', args.vcan])
    checkpoints = out / 'checkpoints.txt'
    checkpoints.touch()
    renode = launch('renode', ['renode', '--console', '--disable-xwt', '--plain',
                             '-e', f'include "{scenario}"',
                             '-e', 'include @../tests/e2e/harness/monitor.py', '-e', 'start'],
                    cwd=ROOT / 'small-node', stdin=subprocess.PIPE,
                    env=dict(os.environ, E2E_CHECKPOINTS=str(checkpoints)))
    deadline = time.monotonic() + 180
    while not all((out / f'{name}-uart.txt').exists() and
                  'FORWARD_READY' in (out / f'{name}-uart.txt').read_text(errors='replace')
                  for name in ('ground', radio['slot'])) or not ready(config, out / 'candump.txt'):
        healthy()
        if stopping:
            return
        if time.monotonic() > deadline:
            raise RuntimeError('Radio link handshake timed out')
        time.sleep(0.1)
    for name in ('sbc', 'ground'):
        launch(name + '-adapter', ['python3', '-u', str(ROOT / 'tests/e2e/radio/stream.py'),
                                  name, '--out', str(out), '--gds-host', args.gds_host,
                                  '--library', radio['adapter'], '--vcan', args.vcan,
                                  '--address', str(next(n['address'] for n in config['nodes']
                                                        if n['slot'] == radio['slot']))])
    (out / 'images').mkdir(exist_ok=True)
    launch('bac-sbc', [config['sbc'], '-c', args.vcan,
                   '-a', '127.0.0.1', '-p', '50010', '-i', str(out / 'images')], cwd=out)
    print('FORWARD_LAB_STARTED: GDS <-> ground UART <-> LR2021 pair <-> CSP/CAN <-> SBC adapter <-> SBC', flush=True)
    def watch():
        if stopping:
            raise SystemExit(128 + stop_signal)
        healthy()

    def checkpoint(label):
        renode.stdin.write(f'mach set "{radio["slot"]}"\ne2e_checkpoint "{label}"\n'.encode())
        renode.stdin.flush()
        line = re.compile(f'E2E_CHECKPOINT {label} [0-9.]+ [0-9.]+')
        limit = time.monotonic() + 10
        while time.monotonic() < limit:
            watch()
            # A last line without its newline may still be in the writing.
            if any(text.endswith('\n') and line.fullmatch(text[:-1])
                   for text in checkpoints.read_text().splitlines(keepends=True)):
                return
            time.sleep(0.05)
        raise RuntimeError('Missing Renode checkpoint ' + label)

    def pause():
        offset = (out / 'renode.txt').stat().st_size
        renode.stdin.write(b'pause\n')
        renode.stdin.flush()
        wait_for_state(out / 'renode.txt', offset, 'paused', int(state_timeout), check=watch)

    # Require native CSP startup before the measured observation window.
    deadline = time.monotonic() + 120
    while f'CspInterface: initialized (interface={args.vcan},' not in (out / 'bac-sbc.txt').read_text(errors='replace'):
        healthy()
        if stopping:
            return
        if time.monotonic() > deadline:
            raise RuntimeError('SBC CAN startup timed out')
        time.sleep(0.1)
    checkpoint('start')
    deadline = None if args.seconds is None else time.monotonic() + args.seconds
    while not stopping:
        healthy()
        if deadline is not None and time.monotonic() >= deadline:
            break
        control = out / 'control.json'
        if control.exists():
            request = json.loads(control.read_text())
            endpoint = request.get('endpoint')
            if request.get('action') != 'drop' or endpoint not in ('ground', radio['slot']):
                raise ValueError('Only drop on ground or the selected radio slot is supported')
            renode.stdin.write(f'mach set "{endpoint}"\nsysbus WriteDoubleWord 0x10010030 1\n'.encode())
            renode.stdin.flush()
            control.replace(out / 'control.done.json')
            print(f'FORWARD_FAULT drop endpoint={endpoint}', flush=True)
        time.sleep(0.1)
    if not stopping and deadline is not None:
        pause()
        checkpoint('end')
        cleanup()
        subprocess.run([sys.executable, str(ROOT / 'tests/e2e/harness/check_protocol.py'),
                        '--candump', str(out / 'candump.txt'), '--sbc-log', str(out / 'bac-sbc.txt'),
                        '--renode-log', str(out / 'renode.txt'), '--checkpoints', str(checkpoints),
                        '--vcan', args.vcan,
                        '--scenario-json', str(args.manifest.resolve())], check=True)


def cleanup():
    for _, process in reversed(children):
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 5
    for _, process in reversed(children):
        try:
            process.wait(timeout=max(0.1, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
    for log in logs:
        log.close()
    children.clear()
    logs.clear()


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        main()
    finally:
        cleanup()
    if stop_signal:
        raise SystemExit(128 + stop_signal)
