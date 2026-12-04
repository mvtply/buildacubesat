# SPDX-License-Identifier: Apache-2.0
"""Validated E2E slot/profile configuration and Renode script generation.

Paths in TOML are relative to the scenario file, not the caller's directory.
The address is an expectation: it does not reconfigure the supplied firmware.
"""

import argparse
import json
import re
import tomllib
from pathlib import Path

if __package__:
    from .profiles import get_profile
else:
    from profiles import get_profile

ROOT = Path(__file__).resolve().parents[3]
IDS = dict(re.findall(r"^#define\s+BAC_NODE_(\w+)\s+(\d+)",
                      (ROOT / "shared/include/bac/node_ids.h").read_text(), re.M))
SLOTS = {name.lower(): int(IDS[name]) for name in ("EPS", "MCU1", "MCU2")}


def positive(value, name):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def artifact(value, base, executable=False):
    if not isinstance(value, str) or not value:
        raise ValueError("artifact path must be a nonempty string")
    path = (base / value).resolve()
    # Renode monitor input must never contain additional commands.
    if any(c in str(path) for c in '\n\r\t\\"'):
        raise ValueError("artifact paths cannot contain quotes, backslashes or control characters")
    if not path.is_file():
        raise ValueError(f"no such artifact: {path}")
    if executable and not path.stat().st_mode & 0o111:
        raise ValueError(f"not executable: {path}")
    return str(path)


def keys(table, allowed, name):
    if not isinstance(table, dict) or set(table) - set(allowed):
        raise ValueError(f"unknown fields or invalid table in {name}")


def load(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        raw = tomllib.load(stream)
    keys(raw, ("sbc", "nodes", "radio"), "scenario")
    sbc = raw.get("sbc", {})
    keys(sbc, ("binary",), "sbc")
    binary = artifact(sbc.get("binary"), path.parent, executable=True)
    nodes = raw.get("nodes", {})
    keys(nodes, SLOTS, "nodes")
    if not nodes:
        raise ValueError("select at least one node")
    result = []
    used = {int(IDS['SBC'])}
    images = {}
    for slot, config in nodes.items():
        keys(config, ("profile", "elf", "address", "heartbeat_ms", "hk_ms"), slot)
        profile = config.get("profile")
        get_profile(profile, slot)
        address = positive(config.get("address", SLOTS[slot]), f"{slot}.address")
        if address > 62 or address in used:
            raise ValueError(f"duplicate or reserved address {address} for {slot}")
        used.add(address)
        elf = artifact(config.get("elf"), path.parent)
        if elf in images:
            previous = images[elf]
            raise ValueError(f"same firmware artifact for {previous} and {slot}: {elf}; "
                             "build separate images with the matching slot addresses")
        images[elf] = slot
        result.append(dict(slot=slot, profile=profile, address=address,
                           elf=elf,
                           heartbeat_ms=positive(config.get("heartbeat_ms", 500), f"{slot}.heartbeat_ms"),
                           hk_ms=positive(config.get("hk_ms", 1000), f"{slot}.hk_ms")))
    resolved = dict(sbc=binary, nodes=result)
    if "radio" in raw:
        if 26 in used:
            raise ValueError("radio adapter address 26 is reserved in radio scenarios")
        radio = raw["radio"]
        keys(radio, ("slot", "ground_elf", "adapter", "gds_host"), "radio")
        slot = radio.get("slot")
        selected = [n for n in result if n['slot'] == slot and n['profile'] == 'radio-forward']
        if len(selected) != 1 or sum(n['profile'] == 'radio-forward' for n in result) != 1:
            raise ValueError("radio.slot must select the only radio-forward node")
        host = radio.get("gds_host", "bac-gds")
        if not isinstance(host, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]+", host):
            raise ValueError("invalid GDS hostname")
        ground = artifact(radio.get("ground_elf"), path.parent)
        if ground in images:
            raise ValueError("ground and spacecraft require distinct firmware artifacts")
        resolved['radio'] = dict(slot=slot, ground_elf=ground,
                                adapter=artifact(radio.get("adapter"), path.parent), gds_host=host)
    elif any(n['profile'] == 'radio-forward' for n in result):
        raise ValueError("radio-forward requires a radio table with a ground modem")
    return resolved


def render(config, vcan, out=None):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,15}", vcan):
        raise ValueError("invalid vCAN interface name")
    lines = ['using sysbus', 'include @renode/peripherals/BacStmCan.cs',
             'emulation CreateCANHub "canHub"']
    if 'radio' in config:
        lines[1:1] = ['include @renode/peripherals/Lr2021TestControl.cs',
                      'include @renode/peripherals/Lr2021Subset.cs']
    for node in config['nodes']:
        profile = get_profile(node['profile'], node['slot'])
        lines.extend([
            f'mach create "{node["slot"]}"',
            f'machine LoadPlatformDescription @renode/platforms/{profile.platform}.repl',
            'sysbus Unregister sysbus.can2', 'sysbus Unregister sysbus.can1',
            'machine LoadPlatformDescription @renode/platforms/bac_stmcan.repl',
            f'sysbus LoadELF "{node["elf"]}"',
            'connector Connect sysbus.can1 canHub',
            f'cpu PerformanceInMips {profile.performance_mips}',
        ])
        if node['profile'] == 'radio-forward':
            lines.extend(['machine LoadPlatformDescription @renode/platforms/lr2021-smoke-2.repl',
                          'sysbus.spi1.lr2021 SetTxDelayMicroseconds 5000',
                          'sysbus.gpioPortA OnGPIO 3 true'])
            if out is not None:
                trace = str(Path(out).resolve() / 'packets.txt')
                if any(c in trace for c in '\\"\n\r\t'):
                    raise ValueError('unsafe radio trace path')
                lines.append(f'sysbus.radio SetTraceFile "{trace}"')
        if out is not None:
            log_path = str(Path(out).resolve() / (node['slot'] + '-uart.txt'))
            if any(c in log_path for c in '\n\r\t\\"'):
                raise ValueError('output paths cannot contain quotes, backslashes or control characters')
            lines.append(f'sysbus.{profile.uart} CreateFileBackend "{log_path}" true')
    # One bridge for the shared hub. Keep the last machine selected for the
    # checkpoint command; Renode advances all machines in one emulation.
    lines.extend([f'machine CreateSocketCANBridge "socketcan" "{vcan}"',
                  'connector Connect socketcan canHub',
                  'emulation SetGlobalQuantum "0.000005"'])
    if 'radio' in config:
        ground = config['radio']['ground_elf']
        lines.extend(['mach create "ground"',
                      'machine LoadPlatformDescription @renode/platforms/micromod_stm32f405.repl',
                      'machine LoadPlatformDescription @renode/platforms/lr2021-ground.repl',
                      f'sysbus LoadELF "{ground}"',
                      'sysbus.spi1.lr2021 SetTxDelayMicroseconds 5000',
                      'cpu PerformanceInMips 168',
                      'sysbus.gpioPortA OnGPIO 0 true',
                      'emulation CreateServerSocketTerminal 3462 "groundData" false',
                      'connector Connect sysbus.usart2 groundData'])
        if out is not None:
            lines.extend([f'sysbus.usart1 CreateFileBackend "{Path(out).resolve() / "ground-uart.txt"}" true',
                          f'sysbus.radio SetTraceFile "{Path(out).resolve() / "packets.txt"}"'])
        # Checkpoints use the spacecraft clock after adding the separate modem.
        lines.append(f'mach set "{config["radio"]["slot"]}"')
        lines.append('emulation SetGlobalQuantum "0.0001"')
    return '\n'.join(lines) + '\n'


def ready(config, capture):
    if __package__:
        from . import check_protocol as checker
    else:
        import check_protocol as checker
    frames = checker.parse_candump(capture)
    return all(any(len(p) == checker.SIZEOF_HEARTBEAT for p in checker._reassemble(
        [f for f in frames if f.sender == n['address'] and f.dst == checker.NODE_SBC],
        checker.PORT_HEARTBEAT)) for n in config['nodes'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario', nargs='?')
    parser.add_argument('--manifest')
    parser.add_argument('--legacy-eps')
    parser.add_argument('--legacy-sbc')
    parser.add_argument('--heartbeat-ms', type=int, default=500)
    parser.add_argument('--hk-ms', type=int, default=1000)
    parser.add_argument('--ready-capture')
    parser.add_argument('--out')
    parser.add_argument('--vcan', default='vcan0')
    args = parser.parse_args()
    try:
        if args.ready_capture:
            config = json.loads(Path(args.manifest).read_text())
            raise SystemExit(0 if ready(config, args.ready_capture) else 1)
        if args.legacy_eps:
            # Deprecated compatibility path: remove with the legacy EPS-only
            # CLI once scenario mode also covers the dual-CAN failover run.
            # EPS-only scenarios remain supported after that removal.
            config = dict(sbc=artifact(args.legacy_sbc, Path.cwd(), executable=True),
                          nodes=[dict(slot='eps', profile='eps', address=SLOTS['eps'],
                                      elf=artifact(args.legacy_eps, Path.cwd()),
                                      heartbeat_ms=positive(args.heartbeat_ms, 'heartbeat_ms'),
                                      hk_ms=positive(args.hk_ms, 'hk_ms'))])
        elif args.scenario:
            config = load(args.scenario)
        else:
            parser.error('scenario or --legacy-eps is required')
        if not args.out:
            parser.error('scenario and --out are required')
        script = render(config, args.vcan, args.out)
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / 'scenario.json').write_text(json.dumps(config, indent=2) + '\n')
        (out / 'scenario.resc').write_text(script)
        print(config['sbc'])
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
