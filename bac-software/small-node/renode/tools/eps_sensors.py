#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the EPS image with the modelled sensors and check its housekeeping and alerts on CAN.

Needs Renode, can-utils and the right to create vcan0, as in the e2e container with NET_ADMIN:
    eps_sensors.py verify --out DIR [--elf ELF] [--renode RENODE] [--skew VOLTS]
    eps_sensors.py play SCHEDULE.jsonl --out DIR [--elf ELF] [--renode RENODE] [--quantum SECONDS]
A schedule has one JSON object per line: set (Eps.apply values), gpio (pin label to level) and run (seconds).
"""

import argparse
import bisect
import contextlib
import json
import math
import os
import re
import signal
import socket
import struct
import subprocess
import sys
import time
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

SMALL_NODE = Path(__file__).resolve().parents[2]
REPO = SMALL_NODE.parent
sys.path.insert(0, str(REPO / "tests/e2e"))
from harness import check_protocol as cp  # noqa: E402

DTS = (SMALL_NODE / "boards/bac/eps_stm32f405/eps_stm32f405.dts").read_text("utf-8")
MSG_DEFS = (REPO / "shared/include/bac/msg_defs.h").read_text("utf-8")
ENUM = {name: int(value) for name, value in re.findall(r"^\s*(BAC_\w+)\s*=\s*(\d+),", MSG_DEFS, re.M)}
PINS = {name: ("gpioPort" + port, int(pin)) for name, port, pin in re.findall(r'label = "(\w+) \(P([A-F])(\d+)\)"', DTS)}
CTYPES = {"uint8_t": "B", "int8_t": "b", "uint16_t": "H", "int16_t": "h", "uint32_t": "I", "int32_t": "i"}
SENSORS = {"ads1115": "sysbus.i2c1.ads1115", "tmp1075": "sysbus.i2c1.tmp1075", "ina3v3": "sysbus.i2c2.ina3v3",
           "inaChg": "sysbus.i2c2.inaChg", "ina5v": "sysbus.i2c2.ina5v"}
INA_LABELS = {"ina3v3": "ina219_3v3", "inaChg": "ina219_chg", "ina5v": "ina219_5v"}
TPS1HB08_K_SNS = 5000
GPIO_A, GPIO_STRIDE, GPIO_ODR = 0x40020000, 0x400, 0x14

PROMPT_RE = re.compile(rb"(?:^|[\r\n])\(([^()\r\n]+)\) $")
TELNET_RE = re.compile(rb"\xff[\xfb-\xfe].|\xff[\xf0-\xfa]", re.S)
ERROR_RE = re.compile(r"^(No such command|There was an error|Could not|Parameters did not match|Invalid|Unknown|Error"
                      r"|[\w.]*Exception)", re.M)
TIME_RE = re.compile(r"Elapsed (Virtual|Host) Time: (?:(\d+)\.)?(\d+):(\d+):(\d+(?:\.\d+)?)")


def dts_node(head):
    """Properties of the first devicetree node whose header matches head."""
    body = re.search(r"\b%s \{(.*?)\};" % head, DTS, re.S).group(1)
    return dict(re.findall(r"^\s*([\w,#-]+) = <([^>]*)>;", body, re.M))


def layout(name):
    """struct format and field names of a packed struct of msg_defs.h"""
    body = re.search(r"struct __attribute__\(\(packed\)\) %s \{(.*?)\};" % name, MSG_DEFS, re.S).group(1)
    fmt, fields = "<", []
    for ctype, field, count in re.findall(r"^\s*(\w+)\s+(\w+)(?:\[(\d+)\])?;", body, re.M):
        fmt += count + "x" if count else CTYPES[ctype]
        fields += [] if count else [field]
    return struct.Struct(fmt), fields


PACKETS = {cp.PORT_HEARTBEAT: ("heartbeat", layout("bac_heartbeat_msg")), cp.PORT_HK: ("hk", layout("bac_mcu_hk_pkt")),
           cp.PORT_PWR_ALERT: ("pwr_alert", layout("bac_pwr_alert")), cp.PORT_FDIR: ("fdir", layout("bac_fdir_alert"))}


def half_up(x):
    return int(Decimal(str(x)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def milli(x):
    """sensor_value_from_double, then sensor_value_to_milli"""
    whole = int(x)
    return whole * 1000 + int(int((x - whole) * 1000000.0) / 1000)


def expect_ina(name, volts, amps):
    p = dts_node(INA_LABELS[name] + r": ina219@\w+")
    mohm, lsb, pg, brng = (int(p[k]) for k in ("shunt-milliohm", "lsb-microamp", "pg", "brng"))
    cal = (4096000 // (mohm * lsb)) & 0xFFFE
    shunt = max(-4000 << pg, min(4000 << pg, half_up(Decimal(str(amps)) * mohm / 1000 / Decimal("0.00001"))))
    bus = max(0, min(8000 if brng else 4000, half_up(Decimal(str(volts)) / Decimal("0.004"))))
    current = int(shunt * cal / 4096)
    power = abs(current) * bus // 5000
    return {"bus_mV": milli(bus * 0.004), "current_mA": milli(current * lsb * 0.00001),
            "power_mW": milli(power * lsb * 20 * 0.00001)}


def battery_input(volts):
    """ADS1115 BAT_VSNS input voltage for a battery voltage."""
    total, bottom = map(int, dts_node("zephyr,user")["bat-vsns-divider-ohms"].split())
    return volts * bottom / total


def expect_battery_mv(volts):
    user = dts_node("zephyr,user")
    fsr = int(user["bat-vsns-fsr-mv"])
    total, bottom = map(int, user["bat-vsns-divider-ohms"].split())
    raw = max(-32768, min(32767, half_up(Decimal(str(volts)) * bottom / total * 1000 / fsr * 32768)))
    return raw * fsr * total // (32768 * bottom)


def expect_temp_mc(celsius):
    counts = max(-2048, min(2047, half_up(Decimal(str(celsius)) / Decimal("0.0625"))))
    micro = counts * 62500
    return int(micro / 1000000) * 1000 + int(math.fmod(micro, 1000000) / 1000)


def expect_temp_dc(celsius):
    return int(expect_temp_mc(celsius) / 100)


class RenodeError(RuntimeError):
    pass


class Monitor:
    """Renode monitor on its TCP port: one command, one reply up to the next prompt."""

    def __init__(self, port, connect_timeout=120.0):
        deadline = time.monotonic() + connect_timeout
        while True:
            try:
                self.sock = socket.create_connection(("127.0.0.1", port), timeout=1.0)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise RenodeError(f"no Renode monitor on port {port}")
                time.sleep(0.2)
        self.reply(60.0)

    def reply(self, timeout):
        buf = b""
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            try:
                chunk = self.sock.recv(65536)
            except socket.timeout:
                chunk = None
            if chunk == b"":
                raise RenodeError("Renode closed the monitor connection")
            if chunk:
                buf = TELNET_RE.sub(b"", buf + chunk)
                if PROMPT_RE.search(buf):
                    return PROMPT_RE.sub(b"", buf).decode("utf-8", "replace")
            if deadline is not None and time.monotonic() > deadline:
                raise RenodeError(f"no prompt within {timeout} s, got {buf[-300:]!r}")

    def command(self, line, timeout=60.0):
        self.sock.sendall(line.encode() + b"\n")
        text = self.reply(timeout).replace("\r", "")
        text = (text[len(line):] if text.startswith(line) else text).strip("\n")
        if ERROR_RE.search(text):
            raise RenodeError(f"{line!r}: {text}")
        return text


def elapsed(text):
    """Virtual and host seconds from the reply of emulation GetTimeSourceInfo."""
    found = {kind: int(d or 0) * 86400 + int(h) * 3600 + int(m) * 60 + float(s)
             for kind, d, h, m, s in TIME_RE.findall(text)}
    return found["Virtual"], found["Host"]


def stop_group(proc, sig, timeout=None):
    """Signal the process group of proc, which may be gone already, and reap proc, with SIGKILL past the timeout."""
    with contextlib.suppress(ProcessLookupError):
        os.killpg(proc.pid, sig)
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()


class Eps:
    """One Renode with the EPS and its sensor models bridged to vcan, and candump on the same interface."""

    def __init__(self, out, elf, renode="renode", vcan="vcan0", port=3456, quantum="0.000005"):
        self.out, self.elf, self.renode, self.vcan, self.port = Path(out), Path(elf).resolve(), renode, vcan, port
        self.quantum = quantum
        self.steps, self.candump, self.renode_proc, self.monitor, self.logs = [], None, None, None, []

    def __enter__(self):
        try:
            self.out.mkdir(parents=True, exist_ok=True)
            if subprocess.run(["ip", "link", "show", self.vcan], capture_output=True).returncode:
                subprocess.run(["ip", "link", "add", "dev", self.vcan, "type", "vcan"], check=True)
            subprocess.run(["ip", "link", "set", "up", self.vcan], check=True)
            self.logs = [open(self.out / "candump.txt", "w"), open(self.out / "renode.log", "w")]
            self.candump = subprocess.Popen(["candump", "-ta", self.vcan], stdout=self.logs[0],
                                            stderr=subprocess.STDOUT, start_new_session=True)
            self.renode_proc = subprocess.Popen([self.renode, "--disable-xwt", "--plain", "--port", str(self.port)],
                                                cwd=SMALL_NODE, stdout=self.logs[1],
                                                stderr=subprocess.STDOUT, start_new_session=True)
            self.monitor = Monitor(self.port)
            self.cmd(f"set bin @{self.elf}")
            self.cmd(f'set vcan "{self.vcan}"')
            self.cmd(f'set quantum "{self.quantum}"')
            self.cmd("include @renode/scripts/eps-sensors.resc", timeout=600.0)
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *exc):
        try:
            if self.renode_proc is not None:
                try:
                    self.monitor.sock.sendall(b"quit\n")
                    self.renode_proc.wait(timeout=30)
                except (AttributeError, OSError, subprocess.TimeoutExpired):
                    stop_group(self.renode_proc, signal.SIGKILL)
        finally:
            if self.monitor is not None:
                self.monitor.sock.close()
            if self.candump is not None:
                time.sleep(0.5)
                stop_group(self.candump, signal.SIGINT, timeout=10)
            for log in self.logs:
                log.close()
            with open(self.out / "steps.jsonl", "w") as fh:
                fh.writelines(json.dumps(s) + "\n" for s in self.steps)

    def cmd(self, line, timeout=60.0):
        if self.renode_proc.poll() is not None:
            raise RenodeError(f"Renode exited with {self.renode_proc.returncode}, see {self.out / 'renode.log'}")
        return self.monitor.command(line, timeout)

    def apply(self, values=None, gpio=None):
        """values: battery and load_switch in V and A, temperature in C, or '<sensor>.<Property>'."""
        for key, value in (values or {}).items():
            if key == "battery":
                self.cmd(f"{SENSORS['ads1115']} AIN{dts_node('zephyr,user')['bat-vsns-ain']} {battery_input(value):.9f}")
            elif key == "load_switch":
                user = dts_node("zephyr,user")
                volts = value / TPS1HB08_K_SNS * int(user["lsw-vsns-sense-ohms"])
                self.cmd(f"{SENSORS['ads1115']} AIN{user['lsw-vsns-ain']} {volts:.9f}")
            elif key == "temperature":
                self.cmd(f"{SENSORS['tmp1075']} Temperature {value:.10g}")
            else:
                sensor, prop = key.rsplit(".", 1)
                self.cmd(f"{SENSORS[sensor]} {prop} {value:.10g}")
        for name, level in (gpio or {}).items():
            port, pin = PINS[name]
            self.cmd(f"sysbus.{port} OnGPIO {pin} {str(bool(level)).lower()}")

    def output(self, name):
        port, pin = PINS[name]
        address = GPIO_A + GPIO_STRIDE * (ord(port[-1]) - ord("A")) + GPIO_ODR
        return bool(int(self.cmd(f"sysbus ReadDoubleWord {address:#x}"), 16) >> pin & 1)

    def step(self, values=None, gpio=None, seconds=1.0, label=None):
        self.apply(values, gpio)
        vt_start, _ = elapsed(self.cmd("emulation GetTimeSourceInfo"))
        host_start = time.time()
        self.cmd(f'emulation RunFor "{seconds:.10g}"', timeout=None)
        host_end = time.time()
        vt_end, _ = elapsed(self.cmd("emulation GetTimeSourceInfo"))
        applied = {**(values or {}), **{f"gpio.{k}": v for k, v in (gpio or {}).items()}}
        self.steps.append({"step": len(self.steps) + 1, "label": label, "host_start": host_start, "host_end": host_end,
                           "vt_start": vt_start, "vt_end": vt_end, "applied": applied})
        return vt_end


def decode(candump, steps):
    """Every EPS packet of a capture, with the step and virtual time its last frame fell in."""
    clock = sorted((s["host_start"], s["host_end"], s["vt_start"], s["vt_end"], s["step"]) for s in steps)
    starts = [c[0] for c in clock]
    frames = [f for f in cp.parse_candump(candump) if f.sender == cp.NODE_EPS]
    out = {}
    for port, (kind, (shape, fields)) in PACKETS.items():
        out[kind] = []
        for host_ts, payload in cp._reassemble_timed(frames, port):
            row = {"host_ts": host_ts, "vt": None, "step": None}
            i = bisect.bisect_right(starts, host_ts) - 1
            if i >= 0:
                h0, h1, v0, v1, row["step"] = clock[i]
                row["vt"] = v1 if host_ts >= h1 else v0 + (host_ts - h0) / (h1 - h0) * (v1 - v0)
            if len(payload) >= shape.size:
                row.update(zip(fields, shape.unpack_from(payload)))
            out[kind].append(row)
    return out


NOMINAL = {"battery": 7.60, "inaChg.BusVoltage": 7.60, "inaChg.Current": 0.35, "ina3v3.BusVoltage": 3.30,
           "ina3v3.Current": 0.12, "ina5v.BusVoltage": 5.05, "ina5v.Current": 0.80, "temperature": 25.0,
           "load_switch": 0.0}
PGOOD = {"VREG_1_PGOOD": True, "VREG_2_PGOOD": True}
# 2 s holds span two runs of the 1 s alert check
SEQUENCE = ([("nominal", NOMINAL, PGOOD, 5.0)]
            + [(f"battery {v:.2f} V", {"battery": v}, None, 2.0) for v in (7.50, 7.40, 7.30, 7.25, 7.21, 7.19, 7.10, 7.60)]
            + [("3V3 at 3.65 V", {"ina3v3.BusVoltage": 3.65}, None, 2.0),
               ("5V at 4.40 V", {"ina3v3.BusVoltage": 3.30, "ina5v.BusVoltage": 4.40}, None, 2.0),
               ("5V at 4.5 A", {"ina5v.BusVoltage": 5.05, "ina5v.Current": 4.5}, None, 2.0),
               ("75 C", {"ina5v.Current": 0.80, "temperature": 75.0}, None, 2.0),
               ("25 C", {"temperature": 25.0}, None, 2.0),
               ("5V PGOOD low", None, {"VREG_1_PGOOD": False}, 3.0)])
RAILS = ("VREG_1_EN", "VREG_2_EN", "EPS_OK")


def checks(decoded, steps, outputs):
    """(name, passed, detail) for every behavior the sequence exercises."""
    label = {s["step"]: s["label"] for s in steps}
    hk = [r for r in decoded["hk"] if "seq" in r]
    nominal = [r for r in hk if label.get(r["step"]) == "nominal"]
    charger = expect_ina("inaChg", NOMINAL["inaChg.BusVoltage"], NOMINAL["inaChg.Current"])
    want = {"vbus_mV": expect_battery_mv(NOMINAL["battery"]), "ibus_mA": charger["current_mA"],
            "power_mW": charger["power_mW"], "mcu_temp_dC": expect_temp_dc(NOMINAL["temperature"]),
            "node_state": ENUM["BAC_STATE_NOMINAL"]}
    got = {k: sorted({r[k] for r in nominal}) for k in want}
    yield "housekeeping", len(nominal) >= 3 and all(got[k] == [v] for k, v in want.items()), f"{got} against {want}"
    seqs = [r["seq"] for r in hk]
    gaps = [(a, b) for a, b in zip(seqs, seqs[1:]) if (b - a) & 0xFFFF != 1]
    yield "housekeeping sequence", bool(seqs) and not gaps and len(hk) == len(decoded["hk"]), \
        f"{len(hk)} complete of {len(decoded['hk'])}, gaps {gaps}"

    def alerts(kind, rail):
        return [(label.get(r["step"]), r["measured"]) for r in decoded["pwr_alert"]
                if r.get("alert_type") == ENUM[kind] and r.get("rail_id") == ENUM[rail]]

    for name, kind, rail, stimulus, measured in (
            ("battery undervoltage", "BAC_PWR_UNDER_VOLTAGE", "BAC_RAIL_VBAT", "battery 7.19 V", expect_battery_mv(7.19)),
            ("3V3 overvoltage", "BAC_PWR_OVER_VOLTAGE", "BAC_RAIL_3V3_MAIN", "3V3 at 3.65 V",
             expect_ina("ina3v3", 3.65, NOMINAL["ina3v3.Current"])["bus_mV"]),
            ("5V undervoltage", "BAC_PWR_UNDER_VOLTAGE", "BAC_RAIL_5V_MAIN", "5V at 4.40 V",
             expect_ina("ina5v", 4.40, NOMINAL["ina5v.Current"])["bus_mV"])):
        seen = alerts(kind, rail)
        yield name, seen == [(stimulus, measured)], f"{seen} against [({stimulus!r}, {measured})]"
    hot = [(label.get(r["step"]), r["measured"]) for r in decoded["pwr_alert"]
           if r.get("alert_type") == ENUM["BAC_PWR_OVER_TEMP"]]
    yield "over temperature", hot == [("75 C", expect_temp_dc(75.0))], f"{hot} in 0.1 C"
    errors = [label.get(r["step"]) for r in decoded["fdir"] if r.get("severity", 0) >= ENUM["BAC_FDIR_ERROR"]]
    safe = [label.get(r["step"]) for r in decoded["heartbeat"] if r.get("node_state") == ENUM["BAC_STATE_SAFE"]]
    yield "5V PGOOD loss", errors == ["5V PGOOD low"] and bool(safe) and set(safe) == {"5V PGOOD low"} \
        and outputs["nominal"] == dict.fromkeys(RAILS, True) \
        and outputs["5V PGOOD low"] == {"VREG_1_EN": False, "VREG_2_EN": True, "EPS_OK": True}, \
        f"FDIR errors in {errors}, SAFE in {sorted(set(safe))}, outputs {outputs}"


def verify(args):
    out = Path(args.out)
    outputs = {}
    with Eps(out, args.elf, args.renode) as eps:
        for name, values, gpio, seconds in SEQUENCE:
            if name == "nominal" and args.skew:
                values = {**values, "battery": values["battery"] + args.skew}
            eps.step(values, gpio, seconds, name)
            if name in ("nominal", "5V PGOOD low"):
                outputs[name] = {n: eps.output(n) for n in RAILS}
        steps = eps.steps
    decoded = decode(out / "candump.txt", steps)
    (out / "decoded.json").write_text(json.dumps(decoded, indent=1))
    results = list(checks(decoded, steps, outputs))
    for name, passed, detail in results:
        print(f"{name}: {'PASS' if passed else 'FAIL'} ({detail})")
    failed = sum(not passed for _, passed, _ in results)
    current = [r["measured"] for r in decoded["pwr_alert"] if r.get("alert_type") == ENUM["BAC_PWR_OVER_CURRENT"]]
    print(f"5V at 4.5 A: {len(current)} overcurrent alerts, INA219 reading "
          f"{expect_ina('ina5v', 5.05, 4.5)['current_mA']} mA at full scale")
    print(f"EPS sensors: {'FAIL' if failed else 'PASS'} ({failed} of {len(results)} checks failed, logs in {out})")
    return 1 if failed else 0


def play(args):
    out = Path(args.out)
    entries = [json.loads(line) for line in Path(args.schedule).read_text().splitlines() if line.strip()]
    host_start = time.time()
    with Eps(out, args.elf, args.renode, quantum=args.quantum) as eps:
        for entry in entries:
            vt = eps.step(entry.get("set"), entry.get("gpio"), entry.get("run", 1.0), entry.get("label"))
            print(f"{entry.get('label') or ''} vt={vt:.3f} host={time.time() - host_start:.1f}", flush=True)
        steps = eps.steps
    (out / "decoded.json").write_text(json.dumps(decode(out / "candump.txt", steps)))
    print(f"EPS schedule: {len(steps)} steps, logs in {out}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("verify", "play"))
    ap.add_argument("schedule", nargs="?", help="JSON lines schedule, for play")
    ap.add_argument("--out", required=True)
    ap.add_argument("--elf", default=str(SMALL_NODE / "app/build_eps_node/zephyr/zephyr.elf"))
    ap.add_argument("--renode", default="renode")
    ap.add_argument("--quantum", default="0.000005", help="global quantum in seconds, for play")
    ap.add_argument("--skew", type=float, default=0.0, help="volts added to the nominal battery; the checks must fail")
    args = ap.parse_args()
    if not Path(args.elf).is_file():
        ap.error(f"missing {args.elf}; build eps_stm32f405 with eps_node.conf first")
    if args.mode == "play" and not args.schedule:
        ap.error("play needs a schedule")
    return play(args) if args.mode == "play" else verify(args)


if __name__ == "__main__":
    sys.exit(main())
