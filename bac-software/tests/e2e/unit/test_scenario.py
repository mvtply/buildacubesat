# SPDX-License-Identifier: Apache-2.0
"""Configuration and independent peer checks for multi-node E2E."""

import contextlib
import io
import itertools
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness.profiles import FirmwareProfile, PROFILES
from harness import scenario
from test_check_protocol import checker, fixture, packet


def multi_fixture():
    frames, log, renode = fixture()
    radio = []
    for frame in frames:
        sender = 8 if frame.sender == checker.NODE_EPS else frame.sender
        dst = 8 if frame.dst == checker.NODE_EPS else frame.dst
        can_id = (frame.can_id & ~((0x3fff << 13) | (0x3f << 7))) | (dst << 13) | (sender << 7)
        data = frame.data
        if frame.begin:
            ext = int.from_bytes(data[:4], 'big')
            ext = (ext & ~(0x3fff << 18)) | (sender << 18)
            data = ext.to_bytes(4, 'big') + data[4:]
        radio.append(checker.Frame(frame.ts, can_id, data))
    config = dict(nodes=[dict(slot=slot, profile=profile, address=address, heartbeat_ms=500, hk_ms=1000)
                         for slot, profile, address in [('eps', 'eps', 1), ('mcu1', 'radio', 8)]])
    radio_log = log.replace('heartbeat node=1 ', 'heartbeat node=8 ').replace('MCU node EPS (1)', 'MCU node MCU1 (8)')
    return config, sorted(frames + radio, key=lambda f: f.ts), log + '\n' + radio_log, renode


@unittest.skipUnless(os.name == 'posix', 'scenario artifacts require POSIX paths and executable permissions')
class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.binary = self.root / 'Bac Sbc'
        self.binary.touch()
        self.binary.chmod(0o755)
        (self.root / 'radio.elf').touch()
        self.path = self.root / 'scenario.toml'
        self.text = '[sbc]\nbinary="Bac Sbc"\n[nodes.mcu1]\nprofile="radio"\nelf="radio.elf"\n'

    def load(self, text=None):
        self.path.write_text(text or self.text)
        return scenario.load(self.path)

    def test_presets_cover_all_seven_mcu_combinations(self):
        presets = Path(scenario.__file__).parents[1] / 'scenarios'
        expected = {frozenset(slots) for size in range(1, 4)
                    for slots in itertools.combinations(('eps', 'mcu1', 'mcu2'), size)}
        seen = set()
        for path in sorted(presets.glob('*.toml')):
            if path.stem.startswith('radio-gds'):
                continue  # Radio transport is checked separately below.
            with self.subTest(preset=path.name), patch.object(
                    scenario, 'artifact', side_effect=lambda value, base, **kwargs: str((base / value).resolve())):
                config = scenario.load(path)
                selected = frozenset(node['slot'] for node in config['nodes'])
                self.assertNotIn(selected, seen)
                seen.add(selected)
                self.assertTrue(config['sbc'].endswith('/build/native/bin/Linux/BacSbc'))
                self.assertEqual({node['address'] for node in config['nodes']},
                                 {scenario.SLOTS[slot] for slot in selected})
                for node in config['nodes']:
                    artifact = 'eps' if node['slot'] == 'eps' else 'radio-' + node['slot']
                    self.assertTrue(node['elf'].endswith(f'/build/{artifact}/zephyr/zephyr.elf'))
                script = scenario.render(config, 'vcan0')
                self.assertEqual(script.count('mach create '), len(selected))
                self.assertEqual(script.count('CreateSocketCANBridge'), 1)
        self.assertEqual(seen, expected)

    def test_radio_presets_add_one_ground_modem_and_one_bridge(self):
        presets = Path(scenario.__file__).parents[1] / 'scenarios'
        for path in sorted(presets.glob('radio-gds*.toml')):
            with self.subTest(preset=path.name), patch.object(
                    scenario, 'artifact', side_effect=lambda value, base, **kwargs: str((base / value).resolve())):
                config = scenario.load(path)
                script = scenario.render(config, 'vcan0')
                self.assertEqual(script.count('CreateSocketCANBridge'), 1)
                self.assertEqual(script.count('mach create '), len(config['nodes']) + 1)
                self.assertEqual(config['radio']['slot'], 'mcu1')
                self.assertEqual(sum(n['profile'] == 'radio-forward' for n in config['nodes']), 1)

    def radio_text(self):
        for name in ('ground.elf', 'adapter.so', 'eps.elf'):
            (self.root / name).touch()
        return self.text.replace('profile="radio"', 'profile="radio-forward"') + (
            '[radio]\nslot="mcu1"\nground_elf="ground.elf"\nadapter="adapter.so"\n')

    def test_radio_transport_keeps_shared_can_hub_and_selected_nodes(self):
        text = self.radio_text() + '[nodes.eps]\nprofile="eps"\nelf="eps.elf"\n'
        config = self.load(text)
        script = scenario.render(config, 'vcan0', self.root)
        self.assertEqual(script.count('CreateCANHub'), 1)
        self.assertEqual(script.count('CreateSocketCANBridge'), 1)
        self.assertEqual(script.count('mach create '), 3)
        self.assertIn('lr2021-ground.repl', script)
        self.assertIn('lr2021-smoke-2.repl', script)
        self.assertIn('connector Connect sysbus.can1 canHub', script)
        self.assertTrue(script.rstrip().endswith('emulation SetGlobalQuantum "0.0001"'))
        self.assertEqual(config['radio']['slot'], 'mcu1')

    def test_radio_transport_rejects_missing_wrong_or_aliased_endpoints(self):
        text = self.radio_text()
        cases = [text.replace('slot="mcu1"', 'slot="eps"'),
                 text.replace('profile="radio-forward"', 'profile="radio"'),
                 text.replace('ground.elf', 'radio.elf'),
                 text.replace('adapter.so', 'missing.so'),
                 text.replace('[radio]', 'address=26\n[radio]'),
                 text + 'gds_host="bad;host"\n',
                 text.split('[radio]')[0]]
        for value in cases:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.load(value)

    def test_radio_mcu2_and_other_three_node_presets_remain_selectable(self):
        text = self.radio_text().replace('mcu1', 'mcu2')
        config = self.load(text)
        self.assertEqual(config['nodes'][0]['address'], scenario.SLOTS['mcu2'])
        self.assertIn('mach set "mcu2"', scenario.render(config, 'vcan0'))

    def test_relative_artifacts_and_shared_address_defaults(self):
        config = self.load()
        self.assertEqual(config['sbc'], str(self.binary))
        self.assertEqual(config['nodes'][0]['address'], 8)
        script = scenario.render(config, 'vcan0')
        self.assertEqual(script.count('CreateSocketCANBridge'), 1)
        self.assertIn('mach create "mcu1"', script)
        self.assertIn('"' + str(self.root / 'radio.elf') + '"', script)

    def test_duplicate_reserved_and_sbc_addresses_rejected(self):
        for address in (0, 63, 64, 24, -1, True):
            with self.subTest(address=address), self.assertRaises(ValueError):
                self.load(self.text + f'address={str(address).lower()}\n')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.load(self.text + '[nodes.mcu2]\nprofile="radio"\nelf="radio.elf"\naddress=8\n')

    def test_future_address_and_custom_intervals(self):
        node = self.load(self.text + 'address=16\nheartbeat_ms=750\nhk_ms=2000\n')['nodes'][0]
        self.assertEqual((node['address'], node['heartbeat_ms'], node['hk_ms']), (16, 750, 2000))

    def test_invalid_profiles_fields_and_artifacts(self):
        cases = [self.text.replace('"radio"', '"poc"'), self.text.replace('mcu1', 'other'),
                 self.text.replace('mcu1', 'eps'), self.text + 'hk_ms=0\n',
                 self.text + 'heartbeat_ms=true\n', self.text + 'typo=1\n',
                 self.text.replace('radio.elf', 'missing.elf'), '[sbc]\nbinary="Bac Sbc"\n']
        for text in cases:
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.load(text)
        self.binary.chmod(0o644)
        with self.assertRaisesRegex(ValueError, 'not executable'):
            self.load()

    def test_duplicate_firmware_artifact_rejected_before_startup(self):
        # A symlink must not disguise the same slot-specific firmware image.
        alias = self.root / 'alias.elf'
        alias.symlink_to(self.root / 'radio.elf')
        for filename in ('radio.elf', 'alias.elf'):
            with self.subTest(filename=filename), self.assertRaisesRegex(
                    ValueError, 'same firmware artifact for mcu1 and mcu2'):
                self.load(self.text + f'[nodes.mcu2]\nprofile="radio"\nelf="{filename}"\n')

    def test_monitor_injection_in_artifact_and_output_paths_rejected(self):
        config = self.load()
        for char in ('"', '\\', '\n', '\r', '\t'):
            with self.subTest(character=repr(char)):
                with self.assertRaisesRegex(ValueError, 'artifact paths cannot contain'):
                    scenario.artifact('radio' + char + '.elf', self.root)
                with self.assertRaisesRegex(ValueError, 'output paths cannot contain'):
                    scenario.render(config, 'vcan0', self.root / ('out' + char))

    def test_monitor_injection_in_interface_rejected(self):
        with self.assertRaises(ValueError):
            scenario.render(self.load(), 'vcan0";quit')

    def test_new_profile_supplies_platform_speed_and_console_without_renderer_changes(self):
        profile = FirmwareProfile(
            slots=('mcu2',), platform='test_platform', performance_mips=80,
            uart='uart4', checks=frozenset({'heartbeat'}))
        with patch.dict(PROFILES, {'test-heartbeat': profile}):
            config = self.load(self.text.replace('mcu1', 'mcu2').replace('"radio"', '"test-heartbeat"'))
            script = scenario.render(config, 'vcan0', self.root)
        self.assertIn('platforms/test_platform.repl', script)
        self.assertIn('cpu PerformanceInMips 80', script)
        self.assertIn('sysbus.uart4 CreateFileBackend', script)

    def test_current_eps_profile_keeps_its_platform_and_console(self):
        config = self.load(self.text.replace('mcu1', 'eps').replace('"radio"', '"eps"'))
        script = scenario.render(config, 'vcan0', self.root)
        self.assertIn('platforms/eps_stm32f405.repl', script)
        self.assertIn('cpu PerformanceInMips 72', script)
        self.assertIn('sysbus.uart4 CreateFileBackend', script)

    def test_profiles_require_heartbeat_readiness_and_known_capabilities(self):
        for checks in (frozenset(), frozenset({'heartbeat', 'unknown'})):
            with self.subTest(checks=checks), self.assertRaises(ValueError):
                FirmwareProfile(('mcu1',), 'test', 80, 'uart4', checks)


class MultiNodeChecks(unittest.TestCase):
    def check(self, config, frames, log, renode):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = checker.check_scenario(config, frames, log, '', renode)
        return result, output.getvalue()

    def test_empty_manifest_cannot_pass(self):
        result, output = self.check(dict(nodes=[]), [], '', '')
        self.assertEqual(result, 1, output)

    def test_unknown_manifest_profile_cannot_fall_back_to_radio(self):
        config, frames, log, renode = multi_fixture()
        config['nodes'][1]['profile'] = 'typo'
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('unsupported firmware profile', output)

    def test_heartbeat_only_profile_does_not_require_hk_or_time(self):
        _, log, renode = fixture()
        log = log.replace('heartbeat node=1 ', 'heartbeat node=8 ').replace('MCU_TIME_SENT', '')
        frames = [f for seq in range(20)
                  for f in packet(1001 + seq, 8, 24, 8, bytes(11))]
        config = dict(nodes=[dict(slot='mcu1', profile='test-heartbeat', address=8,
                                 heartbeat_ms=500, hk_ms=100000)])
        profile = FirmwareProfile(('mcu1',), 'test', 80, 'uart4', frozenset({'heartbeat'}))
        with patch.dict(PROFILES, {'test-heartbeat': profile}):
            result, output = self.check(config, frames, log, renode)
            self.assertEqual(result, 0, output)
            # Capabilities do not relax shared health checks or permit malformed
            # optional traffic: only the service's presence/cadence is optional.
            result, output = self.check(config, frames, log + '\nstub mode: libcsp not available - stub mode', renode)
            self.assertEqual(result, 1, output)
            malformed = frames + packet(1003, 8, 24, 11, bytes(10))
            result, output = self.check(config, malformed, log, renode)
            self.assertEqual(result, 1, output)
            self.assertIn('housekeeping spans 9 frames', output)
        config['nodes'][0]['profile'] = 'radio'
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('housekeeping seen on port 11', output)

    def test_two_interleaved_nodes_pass_independently(self):
        result, output = self.check(*multi_fixture())
        self.assertEqual(result, 0, output)
        self.assertIn('mcu1 (radio, address 8)', output)

    def test_time_event_must_name_the_selected_node(self):
        config, frames, log, renode = multi_fixture()
        log = '\n'.join(line for line in log.splitlines()
                        if not ('MCU_TIME_SENT' in line and 'MCU1 (8)' in line))
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('FAIL  deployment sent the clock to the mcu1', output)
        self.assertIn('PASS  deployment sent the clock to the eps', output)
        # Address 18 must not satisfy the clock event for address 8.
        result, output = self.check(config, frames, log + '\nMCU_TIME_SENT : MCU node 18: time set to epoch 1', renode)
        self.assertEqual(result, 1, output)
        result, output = self.check(config, frames, log + '\nMCU_TIME_SENT : MCU node 8: time set to epoch 1', renode)
        self.assertEqual(result, 0, output)

    def test_shared_checks_are_reported_once_without_prefiltered_claims(self):
        result, output = self.check(*multi_fixture())
        self.assertEqual(result, 0, output)
        for label in ('deployment opened the interface', 'deployment is not in stub mode',
                      'no decode errors reported', 'no unhandled ports'):
            self.assertEqual(output.count(label), 1, output)
        for label in ('no traffic from a third address', 'SBC addressed the mcu1',
                      'heartbeats attributed to the mcu1'):
            self.assertNotIn(label, output)

    def test_healthy_eps_does_not_hide_missing_radio(self):
        config, frames, log, renode = multi_fixture()
        frames = [f for f in frames if f.sender != 8]
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('FAIL', output.split('mcu1 (radio, address 8):')[1])

    def test_eps_decode_does_not_satisfy_radio_decode(self):
        config, frames, log, renode = multi_fixture()
        log = '\n'.join(line for line in log.splitlines() if 'heartbeat node=8 ' not in line)
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('0 decoded', output)

    def test_eps_clock_distribution_does_not_satisfy_radio(self):
        config, frames, log, renode = multi_fixture()
        frames = [f for f in frames if not (f.sender == 24 and f.dst == 8)]
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('time distribution seen on port 10', output)

    def test_unknown_source_and_early_radio_silence_fail(self):
        config, frames, log, renode = multi_fixture()
        frames.extend(packet(1005, 9, 24, 8, bytes(11)))
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('unexpected sources [9]', output)
        frames = [f for f in frames if f.sender != 9 and not (f.sender == 8 and f.ts > 1010)]
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('FAIL', output.split('mcu1 (radio, address 8):')[1])

    def test_named_enum_alert_is_attributed_only_to_its_node(self):
        config, frames, log, renode = multi_fixture()
        frames.extend(packet(1010, 1, 24, 17, bytes(12)))
        log += '\nCspBridge: FDIR from node EPS (1), level WARNING (1)'
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 0, output)
        # The same decode cannot acknowledge an alert transmitted by MCU1.
        frames.extend(packet(1011, 8, 24, 17, bytes(12)))
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('FAIL', output.split('mcu1 (radio, address 8):')[1])

    def test_sbc_traffic_to_unselected_peer_fails(self):
        config, frames, log, renode = multi_fixture()
        frames.extend(packet(1010, 24, 9, 10, bytes(10)))
        result, output = self.check(config, frames, log, renode)
        self.assertEqual(result, 1, output)
        self.assertIn('FAIL  SBC addressed selected nodes', output)

    def test_readiness_requires_complete_heartbeat_from_every_node(self):
        config, frames, _, _ = multi_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'capture'
            def capture(subset):
                path.write_text('\n'.join(f'({f.ts}) vcan0 {f.can_id:X} [{len(f.data)}] {f.data.hex(" ")}' for f in subset))
                return scenario.ready(config, path)
            self.assertTrue(capture(frames))
            self.assertFalse(capture([f for f in frames if f.sender != 8 or not f.end]))
