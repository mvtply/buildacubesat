#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Require executed GDS commands, radio traffic and preserved stream bytes."""
import argparse
import json
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request
import uuid


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:5000')
    parser.add_argument('--out', type=Path, default=Path('build/runs/radio/latest'))
    parser.add_argument('--slot', choices=('mcu1', 'mcu2'), default='mcu1')
    parser.add_argument('--timeout', type=int, default=240, help='Host seconds per command')
    args = parser.parse_args()
    global SPACE_LOG
    SPACE_LOG = args.slot + '-uart.txt'
    startup_deadline = time.monotonic() + 180
    while True:
        out = args.out.resolve()
        if all((out / f'{name}-status.json').exists() for name in ('sbc', 'ground')):
            break
        if time.monotonic() > startup_deadline:
            raise RuntimeError('Forwarding adapters did not become ready; inspect Compose logs')
        time.sleep(0.2)
    def healthy():
        for name in ('ground-uart.txt', SPACE_LOG, 'ground-adapter.txt',
                     'sbc-adapter.txt', 'renode.txt'):
            text = (out / name).read_text(errors='replace') if (out / name).exists() else ''
            require(not any(marker in text for marker in ('FORWARD_FATAL', 'Traceback', 'Exception')),
                    f'Bench failed in {name}; inspect {out}')
    def get(path):
        with urllib.request.urlopen(args.url + path, timeout=5) as response:
            return json.load(response)
    session = get('/session')['session']
    query = urllib.parse.urlencode(dict(session=session, limit=2000))
    get('/events?' + query)
    get('/channels?' + query)
    marker = 'radio-' + uuid.uuid4().hex[:12]
    cases = [
        ('CdhCore.cmdDisp.CMD_NO_OP_STRING', [marker], marker),
        ('BacSbc.camCapture.SET_AUTO_CAPTURE', ['0'], 'automatic capture period set to 0 ticks'),
        ('BacSbc.cspBridge.RESET_COUNTERS', [], 'Opcode 0x10005000 completed'),
    ]
    results = []
    samples = 0
    # Deliberately lose one TX. It may carry DATA, ACK or BUSY; the stream must
    # still recover. Use a unique string to reject an old command event.
    marker = 'drop-' + uuid.uuid4().hex[:12]
    previous_drops = (out / 'packets.txt').read_text().count('reason=injected')
    temporary = out / 'control.tmp'
    temporary.write_text(json.dumps(dict(action='drop', endpoint='ground')))
    temporary.replace(out / 'control.json')
    request = urllib.request.Request(args.url + '/commands/CdhCore.cmdDisp.CMD_NO_OP_STRING',
                                     data=json.dumps(dict(key='0xfeedcafe', arguments=[marker])).encode(),
                                     headers={'Content-Type': 'application/json'}, method='PUT')
    with urllib.request.urlopen(request, timeout=5) as response:
        require(response.status == 200, 'Radio E2E check failed: response.status == 200')
    deadline = time.monotonic() + args.timeout
    while time.monotonic() < deadline:
        time.sleep(0.5)
        healthy()
        events = get('/events?' + query)
        if any(marker in item['display_text'] for item in events['history']):
            break
    else:
        raise RuntimeError('Command did not recover after injected loss')
    require(marker in (out / 'bac-sbc.txt').read_text(errors='replace'), "Radio E2E check failed: marker in (out / 'bac-sbc.txt').read_text(errors='replace')")
    print('PASS GDS round trip after injected packet loss', flush=True)
    for command, arguments, expected in cases:
        previous_events = {json.dumps(item, sort_keys=True) for item in get('/events?' + query)['history']}
        previous_count = (out / 'bac-sbc.txt').read_text(errors='replace').count(expected)
        request = urllib.request.Request(args.url + '/commands/' + command,
                                         data=json.dumps(dict(key='0xfeedcafe', arguments=arguments)).encode(),
                                         headers={'Content-Type': 'application/json'}, method='PUT')
        with urllib.request.urlopen(request, timeout=5) as response:
            require(response.status == 200, 'Radio E2E check failed: response.status == 200')
        deadline = time.monotonic() + args.timeout
        returned = False
        while time.monotonic() < deadline:
            time.sleep(0.5)
            healthy()
            events = get('/events?' + query)
            channels = get('/channels?' + query)
            if events['errors'] or channels['errors']:
                raise RuntimeError('GDS decode errors')
            samples += len(channels['history'])
            if any(expected in item['display_text'] and json.dumps(item, sort_keys=True) not in previous_events
                   for item in events['history']):
                returned = True
                break
        if not returned:
            raise RuntimeError(f'No execution event returned for {command}; inspect {out}')
        # A GDS submission response alone does not count as command execution.
        if (out / 'bac-sbc.txt').read_text(errors='replace').count(expected) <= previous_count:
            raise RuntimeError(f'{command}: execution event missing in SBC log')
        print('PASS GDS round trip:', command, flush=True)
        results.append(command)
    trace = (out / 'packets.txt').read_text()
    require(trace.count('reason=injected') > previous_drops, 'Fault injection was not exercised')
    require(all(f'node={node} event=RX' in trace for node in (1, 2)), 'No bidirectional model RX')
    fragments = []
    for hex_data in re.findall(r'event=TX_START.*hex=([0-9A-F ]+)', trace):
        frame = bytes.fromhex(hex_data)
        if len(frame) >= 28 and frame[:3] == b'RL\x01' and frame[3] & 1 and frame[15] > 1:
            fragments.append(frame)
    require(fragments, 'Multi-fragment messages were not exercised')
    checks = []
    histories = {name: [json.loads(line) for line in (out / f'{name}-checkpoints.jsonl').read_text().splitlines()]
                 for name in ('sbc', 'ground')}
    for source, destination in (('sbc', 'ground'), ('ground', 'sbc')):
        sent = {p['count']: p['sha256'] for p in histories[source] if p['direction'] == 'source'}
        received = {p['count']: p['sha256'] for p in histories[destination] if p['direction'] == 'received'}
        common = sent.keys() & received.keys()
        require(common, f'No comparable byte checkpoints: {source} -> {destination}')
        require(all(sent[n] == received[n] for n in common), 'Byte stream changed in transit')
        checks.append(dict(source=source, destination=destination, compared_bytes=max(common)))
    require(samples > 0, 'No telemetry decoded by GDS')
    for name in ('ground', args.slot):
        log = (out / f'{name}-uart.txt').read_text(errors='replace')
        require('FORWARD_READY' in log and 'FORWARD_FATAL' not in log, "Radio E2E check failed: 'FORWARD_READY' in log and 'FORWARD_FATAL' not in log")
    require('stub mode' not in (out / 'bac-sbc.txt').read_text(errors='replace'), "Radio E2E check failed: 'stub mode' not in (out / 'bac-sbc.txt').read_text(errors='replace')")
    result = dict(commands=results + ['NO_OP_STRING after injected loss'],
                  telemetry_samples=samples, fragmented_frames=len(fragments),
                  stream_checks=checks, result='PASS')
    (out / 'smoke-result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
