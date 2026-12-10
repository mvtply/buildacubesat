#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Tests of eps_sensors.py and the EPS sensor platform against the EPS devicetree, power.c and msg_defs.h."""

import os
import re
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eps_sensors as es  # noqa: E402

REPL = (HERE.parent / "platforms/bac_eps_sensors.repl").read_text("utf-8")
RESC = (HERE.parent / "scripts/eps-sensors.resc").read_text("utf-8")
POWER_C = (es.SMALL_NODE / "app/src/services/power.c").read_text("utf-8")
NOMINAL_HK = {"vbus_mV": 7599, "ibus_mA": 349, "power_mW": 2658, "mcu_temp_dC": 250, "node_state": 1}


def candump(sender, port, payload, ts):
    """candump -ta lines of one CSP packet in CFP2 frames."""
    ext = ((sender << 18) | (port << 12)).to_bytes(4, "big")
    chunks = [ext + payload[:4]] + [payload[i:i + 8] for i in range(4, len(payload), 8)]
    lines = []
    for i, chunk in enumerate(chunks):
        can_id = (es.cp.NODE_SBC << 13) | (sender << 7) | ((i % 8) << 2) | (2 if i == 0 else 0)
        can_id |= 1 if i == len(chunks) - 1 else 0
        lines.append(f"({ts + i * 1e-4:.6f}) vcan0 {can_id:08X} [{len(chunk)}] {' '.join(f'{b:02X}' for b in chunk)}")
    return lines


def ideal_run():
    """decoded packets, steps and outputs of a run where the firmware does everything the sequence asks."""
    steps = [{"step": i + 1, "label": name} for i, (name, _, _, _) in enumerate(es.SEQUENCE)]
    step = {s["label"]: s["step"] for s in steps}
    hk = [{"step": 1, "seq": n, **NOMINAL_HK} for n in range(4)]
    hk += [{"step": s["step"], "seq": 2 + s["step"], **NOMINAL_HK} for s in steps[1:]]
    alerts = [("battery 7.19 V", "BAC_PWR_UNDER_VOLTAGE", "BAC_RAIL_VBAT", 7190),
              ("3V3 at 3.65 V", "BAC_PWR_OVER_VOLTAGE", "BAC_RAIL_3V3_MAIN", 3652),
              ("5V at 4.40 V", "BAC_PWR_UNDER_VOLTAGE", "BAC_RAIL_5V_MAIN", 4400),
              ("75 C", "BAC_PWR_OVER_TEMP", "BAC_RAIL_3V3_BKP", 750)]
    decoded = {
        "hk": hk,
        "pwr_alert": [{"step": step[s], "alert_type": es.ENUM[k], "rail_id": es.ENUM[r], "measured": m}
                      for s, k, r, m in alerts],
        "fdir": [{"step": 1, "severity": es.ENUM["BAC_FDIR_WARNING"]},
                 {"step": step["5V PGOOD low"], "severity": es.ENUM["BAC_FDIR_ERROR"]}],
        "heartbeat": [{"step": 1, "node_state": 1}, {"step": step["5V PGOOD low"], "node_state": es.ENUM["BAC_STATE_SAFE"]}],
    }
    outputs = {"nominal": dict.fromkeys(es.RAILS, True), "5V PGOOD low": {"VREG_1_EN": False, "VREG_2_EN": True, "EPS_OK": True}}
    return decoded, steps, outputs


def failed(decoded, steps, outputs):
    return [name for name, passed, _ in es.checks(decoded, steps, outputs) if not passed]


class Layouts(unittest.TestCase):
    def test_sizes_match_the_static_asserts(self):
        for name in ("bac_heartbeat_msg", "bac_mcu_hk_pkt", "bac_pwr_alert", "bac_fdir_alert"):
            size = int(re.search(r"sizeof\(struct %s\) == (\d+)" % name, es.MSG_DEFS).group(1))
            self.assertEqual(es.layout(name)[0].size, size, name)

    def test_hk_offsets_match_the_e2e_checker(self):
        shape, fields = es.layout("bac_mcu_hk_pkt")
        codes = shape.format[1:]
        self.assertEqual(struct.calcsize("<" + codes[:fields.index("error_count")]), es.cp.HK_OFF_ERROR_COUNT)
        self.assertEqual(struct.calcsize("<" + codes[:fields.index("seq")]), es.cp.HK_OFF_SEQ)


class Expectations(unittest.TestCase):
    def test_readings(self):
        self.assertEqual(es.expect_battery_mv(7.60), 7599)
        self.assertEqual(es.expect_battery_mv(7.19), 7190)
        self.assertEqual(es.expect_ina("inaChg", 7.60, 0.35), {"bus_mV": 7600, "current_mA": 349, "power_mW": 2658})
        self.assertEqual(es.expect_ina("ina3v3", 3.65, 0.12)["bus_mV"], 3652)
        self.assertEqual(es.expect_ina("ina5v", 5.05, 4.5)["current_mA"], 3999)
        self.assertEqual(es.expect_temp_mc(25.0), 25000)
        self.assertEqual(es.expect_temp_mc(-11.94), -11937)
        self.assertEqual(es.expect_temp_dc(25.0), 250)
        self.assertEqual(es.expect_temp_dc(-11.94), -119)

    def test_script_defaults_are_the_nominal_inputs(self):
        ain = int(es.dts_node("zephyr,user")["bat-vsns-ain"])
        volts = float(re.search(r"ads1115 AIN%d ([0-9.]+)" % ain, RESC).group(1))
        self.assertAlmostEqual(volts, es.battery_input(es.NOMINAL["battery"]), places=6)
        for key, value in es.NOMINAL.items():
            if "." in key:
                sensor, prop = key.split(".")
                self.assertIn(f"{es.SENSORS[sensor]} {prop} {value:.2f}", RESC)


class Wiring(unittest.TestCase):
    def test_repl_matches_the_devicetree(self):
        found = re.findall(r"^(\w+): Sensors\.\w+ @ (i2c\d) 0x([0-9a-f]+)(?:\n\s+shuntOhms: ([0-9.]+))?", REPL, re.M)
        self.assertEqual(sorted(f[0] for f in found), sorted(es.SENSORS))
        for name, bus, address, shunt in found:
            label = es.INA_LABELS.get(name, name)
            node = re.search(r"\b%s: \w+@%s \{" % (label, address), es.DTS)
            self.assertIsNotNone(node, name)
            self.assertEqual(re.findall(r"&(i2c\d) \{", es.DTS[:node.start()])[-1], bus, name)
            self.assertEqual(es.SENSORS[name], f"sysbus.{bus}.{name}")
            if shunt:
                milliohm = int(es.dts_node(label + r": ina219@\w+")["shunt-milliohm"])
                self.assertAlmostEqual(float(shunt) * 1000, milliohm)

    def test_pins(self):
        self.assertEqual(es.PINS["VREG_1_PGOOD"], ("gpioPortC", 2))
        self.assertEqual(es.PINS["VREG_2_PGOOD"], ("gpioPortC", 1))
        self.assertEqual(es.PINS["VREG_1_EN"], ("gpioPortC", 0))
        for name in [*es.PGOOD, *es.RAILS, "CHG_STAT"]:
            self.assertIn(name, es.PINS)
        for name in es.PGOOD:
            self.assertIn("sysbus.{} OnGPIO {} true".format(*es.PINS[name]), RESC)

    def test_load_switch_ratio(self):
        self.assertEqual(int(re.search(r"#define TPS1HB08_K_SNS (\d+)", POWER_C).group(1)), es.TPS1HB08_K_SNS)


class Decode(unittest.TestCase):
    def test_packets_get_their_step_and_virtual_time(self):
        shape, fields = es.layout("bac_mcu_hk_pkt")
        hk = shape.pack(*({**dict.fromkeys(fields, 0), "vbus_mV": 7599, "seq": 7}[f] for f in fields))
        alert = es.layout("bac_pwr_alert")[0].pack(0, 2, 7190, 7200, 10)
        lines = (candump(es.cp.NODE_EPS, es.cp.PORT_HK, hk, 100.25) + candump(5, es.cp.PORT_HK, hk, 100.5)
                 + candump(es.cp.NODE_EPS, es.cp.PORT_PWR_ALERT, alert, 101.5))
        steps = [{"step": 1, "host_start": 100.0, "host_end": 101.0, "vt_start": 0.0, "vt_end": 1.0},
                 {"step": 2, "host_start": 101.0, "host_end": 103.0, "vt_start": 1.0, "vt_end": 2.0}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "candump.txt"
            path.write_text("\n".join(lines) + "\n")
            out = es.decode(path, steps)
        self.assertEqual([(r["step"], r["vbus_mV"], r["seq"]) for r in out["hk"]], [(1, 7599, 7)])
        self.assertAlmostEqual(out["hk"][0]["vt"], 0.2508, places=4)
        self.assertEqual([(r["step"], r["measured"], r["threshold"]) for r in out["pwr_alert"]], [(2, 7190, 7200)])
        self.assertAlmostEqual(out["pwr_alert"][0]["vt"], 1.25005, places=5)


class Checks(unittest.TestCase):
    def test_ideal_run_passes(self):
        self.assertEqual(failed(*ideal_run()), [])

    def test_wrong_battery_reading_fails(self):
        decoded, steps, outputs = ideal_run()
        decoded["hk"][0]["vbus_mV"] = 7650
        self.assertEqual(failed(decoded, steps, outputs), ["housekeeping"])

    def test_repeated_undervoltage_fails(self):
        decoded, steps, outputs = ideal_run()
        decoded["pwr_alert"].append({**decoded["pwr_alert"][0], "step": decoded["pwr_alert"][0]["step"] + 1})
        self.assertEqual(failed(decoded, steps, outputs), ["battery undervoltage"])

    def test_missing_safe_fails(self):
        decoded, steps, outputs = ideal_run()
        decoded["heartbeat"].pop()
        self.assertEqual(failed(decoded, steps, outputs), ["5V PGOOD loss"])

    def test_sequence_gap_fails(self):
        decoded, steps, outputs = ideal_run()
        del decoded["hk"][5]
        self.assertEqual(failed(decoded, steps, outputs), ["housekeeping sequence"])


class ClosedSocket:
    def sendall(self, data):
        raise BrokenPipeError

    def close(self):
        pass


def gone():
    proc = subprocess.Popen(["true"], start_new_session=True)
    proc.wait()
    return proc


@unittest.skipUnless(hasattr(os, "killpg"), "process groups are POSIX")
class Cleanup(unittest.TestCase):
    def exit_with(self, renode, candump):
        with tempfile.TemporaryDirectory() as tmp:
            eps = es.Eps(tmp, __file__)
            eps.renode_proc, eps.candump = renode, candump
            eps.monitor = types.SimpleNamespace(sock=ClosedSocket())
            eps.logs = [open(Path(tmp) / "renode.log", "w")]
            eps.steps = [{"step": 1}]
            eps.__exit__(None, None, None)
            self.assertTrue(eps.logs[0].closed)
            self.assertEqual((Path(tmp) / "steps.jsonl").read_text(), '{"step": 1}\n')

    def test_renode_gone_still_stops_candump(self):
        candump = subprocess.Popen(["sleep", "60"], start_new_session=True)
        self.exit_with(gone(), candump)
        self.assertIsNotNone(candump.returncode)

    def test_both_gone(self):
        self.exit_with(gone(), gone())


if __name__ == "__main__":
    unittest.main()
