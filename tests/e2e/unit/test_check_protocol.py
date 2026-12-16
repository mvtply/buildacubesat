# SPDX-License-Identifier: Apache-2.0
"""Regression fixtures for the EPS checker; no Docker or hardware needed."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# unittest discovery starts in unit/; expose its sibling harness package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness import check_protocol as checker


def packet(ts, sender, dst, port, payload, iface="vcan0", source_port=0, packet_id=0):
    ext = ((sender << 18) | (port << 12) | (source_port << 6)).to_bytes(4, "big")
    chunks = [ext + payload[:4]]
    chunks.extend(payload[i:i + 8] for i in range(4, len(payload), 8))
    frames = []
    for i, chunk in enumerate(chunks):
        can_id = (dst << 13) | (sender << 7) | ((packet_id & 3) << 5) | ((i % 8) << 2)
        can_id |= 2 if i == 0 else 0
        can_id |= 1 if i == len(chunks) - 1 else 0
        frames.append(checker.Frame(ts, can_id, chunk, iface))
    return frames


def fixture(virtual_seconds=10, speed=0.5, hk_period=1):
    frames, lines = [], ["CspInterface: initialized", "MCU_TIME_SENT : MCU node EPS (1): time set to epoch 1"]
    for seq in range(int(virtual_seconds * 2)):
        virtual = (seq + 1) / 2
        ts = 1000 + virtual / speed
        frames.extend(packet(ts, checker.NODE_EPS, checker.NODE_SBC, 8, bytes(11)))
        lines.append(f"CspBridge: heartbeat node={checker.NODE_EPS} state=1 uptime={int(virtual)}s seq={seq}")
    for seq in range(int(virtual_seconds / hk_period)):
        hk = bytearray(64)
        hk[54:56] = seq.to_bytes(2, "little")
        ts = 1000 + (seq + 1) * hk_period / speed
        frames.extend(packet(ts, checker.NODE_EPS, checker.NODE_SBC, 11, hk))
    frames.extend(packet(1001, checker.NODE_SBC, checker.NODE_EPS, 10, bytes(10)))
    frames.sort(key=lambda f: f.ts)
    end = 1000 + virtual_seconds / speed
    checkpoints = f"E2E_CHECKPOINT start 1000 0\nE2E_CHECKPOINT end {end} {virtual_seconds}\n"
    return frames, "\n".join(lines), checkpoints


def health(frames, checkpoints, renode_log=""):
    rep = checker.Report()
    checker.check_run_health(rep, frames, renode_log, checkpoints, 500, 1000)
    return rep


def run_checker(frames, sbc, checkpoints, extra=(), renode_log=""):
    """Exercise the CLI routing of full-capture and timed-window checks."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        can_path, sbc_path, renode_path, checkpoint_path = [
            root / name for name in ("can", "sbc", "renode", "checkpoints")]
        can_path.write_text("\n".join(
            f"({f.ts:.6f}) {f.iface} {f.can_id:08X} [{len(f.data)}] {f.data.hex(' ')}"
            for f in frames))
        sbc_path.write_text(sbc)
        renode_path.write_text(renode_log)
        checkpoint_path.write_text(checkpoints)
        return subprocess.run(
            [sys.executable, checker.__file__, "--candump", str(can_path),
             "--sbc-log", str(sbc_path), "--renode-log", str(renode_path),
             "--checkpoints", str(checkpoint_path), *extra],
            capture_output=True, text=True)


FAILOVER_LOG = ("CspInterface: initialized (interface=vcan0, node=24, redundant=vcan1)\n"
                "CspInterface: bus off on vcan0, the default route moves to vcan1\n")


def failover_fixture(sbc_iface="vcan1", eps_iface="vcan0"):
    frames, log, renode = fixture()
    frames = [f for f in frames if f.sender != checker.NODE_SBC]
    for f in frames:
        f.iface = eps_iface
    frames.extend(packet(1001, checker.NODE_SBC, checker.NODE_EPS, 10, bytes(10), sbc_iface))
    frames.sort(key=lambda f: f.ts)
    return frames, FAILOVER_LOG + log, renode


def failover(frames, log):
    rep = checker.Report()
    checker.check_failover(rep, frames, log, "vcan0", "vcan1")
    return {name: ok for _, name, ok, _ in rep.results}


class FailoverTests(unittest.TestCase):
    def test_route_on_can2_passes(self):
        frames, log, _ = failover_fixture()
        self.assertTrue(all(failover(frames, log).values()))

    def test_sbc_left_on_can1_fails(self):
        frames, log, _ = failover_fixture(sbc_iface="vcan0")
        results = failover(frames, log)
        self.assertFalse(results["SBC transmitted on CAN 2 only"])
        self.assertFalse(results["time message sent on CAN 2"])

    def test_eps_heard_on_can2_fails(self):
        frames, log, _ = failover_fixture(eps_iface="vcan1")
        self.assertFalse(failover(frames, log)["EPS stayed on CAN 1"])

    def test_no_failover_line_fails(self):
        frames, log, _ = failover_fixture()
        results = failover(frames, log.replace("bus off on vcan0", "bus on"))
        self.assertFalse(results["deployment failed over to CAN 2"])
        self.assertTrue(results["deployment opened CAN 2"])

    def test_silent_sbc_fails(self):
        frames, log, _ = failover_fixture()
        frames = [f for f in frames if f.sender != checker.NODE_SBC]
        self.assertFalse(failover(frames, log)["SBC transmitted on CAN 2 only"])

    def test_packets_interleaved_across_buses_reassemble(self):
        hk = packet(1000.0, checker.NODE_EPS, checker.NODE_SBC, 11, bytes(range(64)))
        time_msg = packet(1000.0, checker.NODE_SBC, checker.NODE_EPS, 10, bytes(10), "vcan1")
        frames = hk[:3] + time_msg + hk[3:]
        self.assertEqual(checker._reassemble(frames, 11), [bytes(range(64))])
        self.assertEqual(checker._fragment_runs(frames, 11), [9])
        self.assertEqual(checker._reassemble(frames, 10), [bytes(10)])

    def test_cli_runs_the_failover_checks_with_vcan2(self):
        frames, log, renode = failover_fixture()
        result = run_checker(frames, log, renode, ("--vcan2", "vcan1"))
        self.assertIn("Failover, CAN 1 bus off to CAN 2:", result.stdout)
        self.assertIn("PASS  SBC transmitted on CAN 2 only", result.stdout)
        self.assertNotIn("Failover", run_checker(frames, log, renode).stdout)


class RunHealthTests(unittest.TestCase):
    def test_healthy_simulation_at_different_speeds(self):
        for speed in (0.1, 0.5, 1, 2):
            with self.subTest(speed=speed):
                frames, _, log = fixture(speed=speed)
                self.assertEqual(health(frames, log).failed(), [])

    def test_exception_fails_despite_healthy_traffic(self):
        frames, _, log = fixture()
        for exception in ("System.ArgumentOutOfRangeException: bad date",
                          "Unhandled exception", "RecoverableException: bad peripheral"):
            with self.subTest(exception=exception):
                failures = health(frames, log, exception).failed()
                self.assertEqual([r[1] for r in failures], ["Renode reported no exceptions"])

    def test_early_burst_does_not_carry_dead_node(self):
        frames, _, log = fixture()
        # Enough packets to satisfy counts, but all arrive in the first half.
        for f in frames:
            f.ts = 1000 + (f.ts - 1000) / 2
        self.assertEqual([r[1] for r in health(frames, log).failed()],
                         ["EPS heartbeat near observation end", "EPS housekeeping near observation end"])

    def test_counts_scale_with_duration(self):
        frames, _, _ = fixture()
        _, _, longer = fixture(virtual_seconds=40)
        failures = [r[1] for r in health(frames, longer).failed()]
        self.assertIn("heartbeat count scales with observation", failures)
        self.assertIn("housekeeping count scales with observation", failures)

    def test_minimum_counts_at_period_boundaries(self):
        for seconds, period, expected in ((3, 1000, 2), (4.999, 1000, 2),
                                          (5, 1000, 3), (10, 500, 18), (10, 2000, 3)):
            with self.subTest(seconds=seconds, period=period):
                self.assertEqual(checker.required_packets(seconds, period), expected)

    def test_last_heartbeat_at_and_after_grace_boundary(self):
        frames, _, log = fixture()
        # The allowance is four host seconds for this fixture. Keep every
        # packet in sequence, moving the last heartbeat to the exact boundary.
        for f in frames:
            f.ts = 1000 + (f.ts - 1000) * 0.8
        self.assertEqual(health(frames, log).failed(), [])
        for f in frames:
            f.ts -= 0.001
        self.assertIn("EPS heartbeat near observation end", [r[1] for r in health(frames, log).failed()])

    def test_empty_bus_fails_both_counts_and_liveness(self):
        _, _, log = fixture()
        self.assertEqual(len(health([], log).failed()), 4)

    def test_each_publication_stream_is_required_independently(self):
        for omitted_port, expected in ((8, "heartbeat"), (11, "housekeeping")):
            with self.subTest(port=omitted_port):
                frames, _, log = fixture()
                kept, omit = [], False
                for frame in frames:
                    if frame.begin:
                        omit = frame.header_extension['dport'] == omitted_port
                    if not omit:
                        kept.append(frame)
                self.assertIn(f"{expected} count scales with observation",
                              [r[1] for r in health(kept, log).failed()])

    def test_packets_after_observation_do_not_count(self):
        frames, _, log = fixture()
        for f in frames:
            f.ts += 100
        self.assertEqual(len(health(frames, log).failed()), 4)

    def test_nondefault_firmware_intervals_change_thresholds(self):
        frames, _, log = fixture()
        rep = checker.Report()
        checker.check_run_health(rep, frames, "", log, 100, 200)
        names = [r[1] for r in rep.failed()]
        self.assertIn("heartbeat count scales with observation", names)
        self.assertIn("housekeeping count scales with observation", names)

    def test_one_packet_per_port_is_insufficient(self):
        frames, _, log = fixture()
        frames = [f for f in frames if f.ts == 1020]
        failures = [r[1] for r in health(frames, log).failed()]
        self.assertIn("heartbeat count scales with observation", failures)
        self.assertIn("housekeeping count scales with observation", failures)

    def test_pre_observation_traffic_is_excluded(self):
        frames, _, log = fixture()
        for f in frames:
            f.ts -= 100
        self.assertEqual(len(health(frames, log).failed()), 4)

    def test_truncated_packets_do_not_satisfy_counts(self):
        frames, _, log = fixture()
        frames = [f for f in frames if not f.end]
        self.assertEqual(len(health(frames, log).failed()), 4)

    def test_missing_duplicate_and_invalid_checkpoints(self):
        frames, _, log = fixture()
        for invalid in ("", log.splitlines()[0], log + log,
                        "E2E_CHECKPOINT start 1000 2\nE2E_CHECKPOINT end 1020 2\n",
                        "E2E_CHECKPOINT start 1020 0\nE2E_CHECKPOINT end 1000 10\n"):
            with self.subTest(log=invalid):
                self.assertEqual([r[1] for r in health(frames, invalid).failed()],
                                 ["independent observation window recorded"])

    def test_malformed_checkpoint_line_records_no_window(self):
        frames, _, _ = fixture()
        for broken in ('E2E_CHECKPOINT start 1000 0\nE2E_CHECKPOINT end 1020 1004:52:34.4123 [INFO] eps: '
                       'Machine paused.\n.000000000\n',
                       'E2E_CHECKPOINT start 1000 0\n04:52:34.4123 [INFO] eps: E2E_CHECKPOINT end 1020 10\n'):
            with self.subTest(checkpoints=broken):
                with self.assertRaisesRegex(ValueError, 'malformed'):
                    checker.observation_window(broken)
                self.assertEqual([r[1] for r in health(frames, broken).failed()],
                                 ["independent observation window recorded"])

    def test_window_comes_from_the_checkpoint_file_and_not_the_renode_log(self):
        frames, sbc, checkpoints = fixture()
        split = ("\rE2E_CHECKPOINT start 1000 0\r\r\n"
                 "\rE2E_CHECKPOINT end 1020 10\r04:52:34.4123 [INFO] eps: Machine paused.\n.304120000\r\r\n")
        self.assertEqual(health(frames, checkpoints, split).failed(), [])
        result = run_checker(frames, sbc, checkpoints, renode_log=split)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([r[1] for r in health(frames, "", checkpoints).failed()],
                         ["independent observation window recorded"])
        result = run_checker(frames, sbc, "", renode_log=checkpoints)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("expected exactly one start and end monitor checkpoint", result.stdout)

    def test_renode_log_of_an_older_run_as_the_checkpoint_file(self):
        frames, sbc, _ = fixture()
        start, log = "\rE2E_CHECKPOINT start 1000 0\r\r\n", "04:52:34.4123 [INFO] eps: Machine paused.\n"
        for name, end, code in (("wrapped", "\rE2E_CHECKPOINT end 1020 10\r\r\n", 0),
                                ("log line before", "\r" + log + "E2E_CHECKPOINT end 1020 10\r\r\n", 0),
                                ("split inside", "\rE2E_CHECKPOINT end 1020 9" + log + ".304120000\r\r\n", 1),
                                ("log line after", "\rE2E_CHECKPOINT end 1020 10\r" + log + "\r\n", 0)):
            with self.subTest(shape=name):
                result = run_checker(frames, sbc, start + end)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                self.assertIn("malformed checkpoint line" if code else "10.000s virtual / 20.000s host", result.stdout)

    def test_too_short_virtual_run_fails(self):
        frames, _, log = fixture(virtual_seconds=2)
        self.assertIn("observation covers at least three publication periods",
                      [r[1] for r in health(frames, log).failed()])

    def test_three_period_minimum_is_inclusive(self):
        frames, _, log = fixture(virtual_seconds=3)
        self.assertEqual(health(frames, log).failed(), [])

    def test_invalid_or_nonfinite_timestamps_are_rejected(self):
        for stamp in ('NaN', 'inf', '-1', str(10**400)):
            with self.subTest(stamp=stamp):
                with self.assertRaises(ValueError):
                    checker.observation_window(
                        f'E2E_CHECKPOINT start 1000 0\nE2E_CHECKPOINT end {stamp} 10\n')

    def test_cli_rejects_disabled_or_negative_publication_intervals(self):
        for flag in ('--heartbeat-ms', '--hk-ms'):
            for value in ('0', '-1'):
                with self.subTest(flag=flag, value=value):
                    result = subprocess.run(
                        [sys.executable, checker.__file__, '--candump', 'unused',
                         '--sbc-log', 'unused', '--renode-log', 'unused', '--checkpoints', 'unused',
                         flag, value],
                        capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn('publication intervals must be positive', result.stderr)

    def test_absolute_capture_timestamps_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "can.txt"
            path.write_text("(1000.100000) vcan0 00030082 [2] 01 02\n"
                            "(1010.250000) vcan0 00030081 [1] 03\n")
            self.assertEqual([f.ts for f in checker.parse_candump(path)], [1000.1, 1010.25])

    def test_deployment_stops_decoding_while_bus_stays_healthy(self):
        _, sbc, _ = fixture()
        sbc = "\n".join(sbc.splitlines()[:3])
        rep = checker.Report()
        checker.check_deployment(rep, sbc, checker.required_packets(10, 500))
        self.assertEqual([r[1] for r in rep.failed()],
                         ["decoded EPS heartbeat count scales with observation"])

    def test_existing_wrong_address_and_stub_mode_checks(self):
        frames, sbc, _ = fixture()
        rep = checker.Report()
        checker.check_deployment(rep, sbc + "\nlibcsp not available - stub mode")
        self.assertIn("deployment is not in stub mode", [r[1] for r in rep.failed()])
        for f in frames:
            if f.sender == checker.NODE_EPS:
                f.dst = 7
        rep = checker.Report()
        checker.check_bus(rep, frames)
        self.assertIn("EPS addressed the SBC", [r[1] for r in rep.failed()])

    def test_checker_exit_status_and_existing_protocol_checks(self):
        frames, sbc, renode = fixture()
        healthy = run_checker(frames, sbc, renode)
        self.assertEqual(healthy.returncode, 0, healthy.stdout + healthy.stderr)
        broken = run_checker(frames, sbc, renode, renode_log="System.ArgumentOutOfRangeException: bad date")
        self.assertEqual(broken.returncode, 1, broken.stdout + broken.stderr)
        self.assertIn("FAIL  Renode reported no exceptions", broken.stdout)

    def test_cli_checks_bad_boot_traffic_outside_observation(self):
        for kind in ('address', 'port', 'size'):
            with self.subTest(kind=kind):
                frames, sbc, renode = fixture()
                boot = packet(999, checker.NODE_EPS,
                              7 if kind == 'address' else checker.NODE_SBC,
                              63 if kind == 'port' else checker.PORT_HEARTBEAT,
                              bytes(20 if kind == 'size' else 11))
                broken = run_checker(boot + frames, sbc, renode)
                self.assertEqual(broken.returncode, 1, broken.stdout + broken.stderr)
                names = {'address': 'EPS addressed the SBC', 'port': 'all observed ports are bindable',
                         'size': 'heartbeat spans 2 frames'}
                self.assertIn('FAIL  ' + names[kind], broken.stdout)

    def test_cli_boot_alert_does_not_require_delivery_before_listener(self):
        frames, sbc, renode = fixture()
        boot = packet(999, checker.NODE_EPS, checker.NODE_SBC, checker.PORT_FDIR, bytes(12))
        result = run_checker(boot + frames, sbc, renode)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('FDIR alert: none emitted', result.stdout)

    def test_cli_delayed_listener_starts_its_own_observation(self):
        frames, sbc, _ = fixture(virtual_seconds=20)
        # Six virtual seconds of startup are not charged to decoded traffic.
        # EPS boot frames stay in the capture for protocol checks.
        lines = sbc.splitlines()
        sbc = '\n'.join(lines[:2] + lines[2 + 12:])
        renode = 'E2E_CHECKPOINT start 1012 6\nE2E_CHECKPOINT end 1040 20\n'
        result = run_checker(frames, sbc, renode)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('28 decoded, need >= 26', result.stdout)

    def test_long_runs_allow_sensor_collection_between_hk_sleeps(self):
        # The real publisher adds ~0.5 s of sensor time to its 1 s sleep.
        # Exercise both the reviewer's 7-packet/10.8 s case and longer runs,
        # including a host on which the simulation keeps real time.
        for seconds in (10.8, 20, 60):
            for speed in (1 / 3, 1, 2):
                with self.subTest(seconds=seconds, speed=speed):
                    frames, sbc, renode = fixture(seconds, speed, hk_period=1.5)
                    result = run_checker(frames, sbc, renode)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_hk_stops_while_heartbeats_continue(self):
        frames, sbc, renode = fixture(virtual_seconds=20, hk_period=1.5)
        stopped, in_hk = [], False
        for f in frames:
            if f.begin:
                in_hk = f.header_extension['dport'] == checker.PORT_HK
            if in_hk:
                f.ts = 1000 + (f.ts - 1000) / 2
            stopped.append(f)
        stopped.sort(key=lambda f: f.ts)
        result = run_checker(stopped, sbc, renode)
        self.assertEqual(result.returncode, 1)
        self.assertIn('FAIL  EPS housekeeping near observation end', result.stdout)
        self.assertIn('PASS  EPS heartbeat near observation end', result.stdout)
        self.assertIn('PASS  housekeeping count scales with observation', result.stdout)


if __name__ == "__main__":
    unittest.main()


class RadioTrafficTests(unittest.TestCase):
    def test_same_sender_interleaved_packets_keep_cfp2_identity(self):
        hk = packet(1001, 8, 24, 11, bytes(range(64)), packet_id=0)
        reply = packet(1001, 8, 26, 32, bytes(207), source_port=19, packet_id=1)
        frames = [hk[0], *reply, *hk[1:]]
        self.assertEqual(checker._reassemble(frames, 11), [bytes(range(64))])
        self.assertEqual(checker._fragment_runs(frames, 11), [9])
        self.assertEqual(checker._reassemble(frames, 32), [bytes(207)])
        # Destination alone is insufficient: simultaneous same-peer packets
        # also have distinct sender counters.
        other = packet(1001, 8, 24, 11, bytes(64), packet_id=1)
        interleaved = [f for pair in zip(hk, other) for f in pair]
        self.assertEqual(checker._reassemble(interleaved, 11), [bytes(range(64)), bytes(64)])

    def test_missing_or_reordered_fragment_is_not_a_complete_packet(self):
        frames = packet(1001, 8, 24, 11, bytes(64))
        self.assertEqual(checker._reassemble(frames[:1] + frames[2:], 11), [])
        self.assertEqual(checker._reassemble(frames[:1] + [frames[2], frames[1]] + frames[3:], 11), [])

    def traffic(self, request_dst=8, request_port=19, reply_source_port=19, request_payload=bytes(5), reply_error=0):
        return (packet(1001, 26, request_dst, request_port, request_payload, source_port=32) +
                packet(1002, 8, 26, 32, bytes(5) + reply_error.to_bytes(2, 'little', signed=True), source_port=reply_source_port))

    def config(self):
        return dict(nodes=[dict(slot='mcu1', profile='radio-forward', address=8)], radio=dict(slot='mcu1'))

    def test_radio_rpc_is_checked_before_normal_peer_filtering(self):
        rep = checker.Report()
        self.assertEqual(checker.check_radio_bus(rep, self.config(), self.traffic()), 8)
        self.assertFalse(rep.failed(), rep.results)
        for kwargs in (dict(request_dst=9), dict(request_port=20), dict(reply_source_port=18), dict(reply_error=-110),
                       dict(request_payload=bytes([0, 0, 0, 0, 200]))):
            with self.subTest(kwargs=kwargs):
                rep = checker.Report()
                checker.check_radio_bus(rep, self.config(), self.traffic(**kwargs))
                self.assertTrue(rep.failed(), 'incorrect radio traffic must not be ignored')
