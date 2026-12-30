#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assertions for the EPS to SBC end-to-end protocol run.

Reads a candump capture of the virtual bus and the native BacSbc stdout, and
checks that the two independent implementations of the BAC protocol agree.

What each check is actually worth:

- The CAN-level checks read the CFP2 identifier straight out of the capture.
  They prove the small node frames what the shared headers say it should,
  independently of whether the large node decodes it.
- The decode checks read the large node's own log lines. They prove the
  deployment parsed those frames back into the shared structs.

A check that passes on one side and fails on the other localises the fault to
one implementation, which is the point of asserting on both.

With --vcan2 the capture holds both buses, and the failover checks prove the
deployment moved its route to CAN 2 after the bus off injected on CAN 1.

The CFP2 identifier layout is fixed by libcsp (csp_if_can.h):

    bits 28..27  priority
    bits 26..13  destination (14 bits)
    bits 12..7   sender (6 bits)
    bits  6..5   sender count
    bits  4..2   fragment counter
    bit      1   begin
    bit      0   end

The source address, destination port and source port are not in the
identifier. They are in the header extension, the first four bytes of the
payload of the frame whose begin bit is set.
"""

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

if __package__:
    from .profiles import DEFAULT_CHECKS, get_profile
else:
    from profiles import DEFAULT_CHECKS, get_profile

NODE_IDS_H = Path(__file__).resolve().parents[3] / "shared/include/bac/node_ids.h"
_NODES = dict(re.findall(r"^#define\s+(BAC_NODE_\w+)\s+(\d+)", NODE_IDS_H.read_text("utf-8"), re.M))
NODE_SBC = int(_NODES["BAC_NODE_SBC"])
NODE_EPS = int(_NODES["BAC_NODE_EPS"])

# Mirrors shared/include/bac/csp_ports.h
PORT_HEARTBEAT = 8
PORT_TIME = 10
PORT_HK = 11
PORT_PWR_ALERT = 16
PORT_FDIR = 17
PORT_RADIO_FORWARD = 19
RADIO_ADAPTER = 26  # Test adapter only; not a flight node allocation.

# Mirrors BAC_PORT_MAX in shared/include/bac/csp_ports.h
PORT_MAX_BIND = 31

# Mirrors the static_assert sizes in shared/include/bac/msg_defs.h
SIZEOF_HEARTBEAT = 11
SIZEOF_MCU_HK_PKT = 64
SIZEOF_TIME_MSG = 10

# Byte offsets in bac_mcu_hk_pkt (packed, little endian)
HK_OFF_ERROR_COUNT = 48
HK_OFF_SEQ = 54

# Mirrors csp_if_can.h
CFP2_DST_OFFSET = 13
CFP2_DST_MASK = 0x3FFF
CFP2_SENDER_OFFSET = 7
CFP2_SENDER_MASK = 0x3F
CFP2_BEGIN_OFFSET = 1
CFP2_END_OFFSET = 0

CFP2_SRC_OFFSET = 18
CFP2_SRC_MASK = 0x3FFF
CFP2_DPORT_OFFSET = 12
CFP2_DPORT_MASK = 0x3F

# candump -ta output: "(1793700000.000123) vcan0 1F334455 [8] 00 11 ..."
CANDUMP_RE = re.compile(
    r"\((?P<ts>[0-9.]+)\)\s+(?P<iface>\S+)\s+(?P<canid>[0-9A-Fa-f]+)\s+\[(?P<dlc>\d+)\]\s*(?P<data>[0-9A-Fa-f ]*)"
)


class Frame:
    def __init__(self, ts, can_id, data, iface="vcan0"):
        self.ts = ts
        self.iface = iface
        self.can_id = can_id
        self.data = data
        self.dst = (can_id >> CFP2_DST_OFFSET) & CFP2_DST_MASK
        self.sender = (can_id >> CFP2_SENDER_OFFSET) & CFP2_SENDER_MASK
        self.begin = bool((can_id >> CFP2_BEGIN_OFFSET) & 1)
        self.end = bool((can_id >> CFP2_END_OFFSET) & 1)

    @property
    def header_extension(self):
        """Source, destination port and source port, valid on a begin frame."""
        if not self.begin or len(self.data) < 4:
            return None
        ext = int.from_bytes(self.data[:4], "big")
        return {
            "src": (ext >> CFP2_SRC_OFFSET) & CFP2_SRC_MASK,
            "dport": (ext >> CFP2_DPORT_OFFSET) & CFP2_DPORT_MASK,
            "sport": (ext >> 6) & 0x3F,
        }


def parse_candump(path):
    frames = []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = CANDUMP_RE.search(line)
            if not m:
                continue
            data = bytes.fromhex(m.group("data").replace(" ", ""))
            frames.append(Frame(float(m.group("ts")), int(m.group("canid"), 16), data, m.group("iface")))
    return frames


class Report:
    def __init__(self):
        self.results = []
        self.section = ""
        self.node_name = "EPS"

    def begin(self, section):
        self.section = section

    def check(self, name, ok, detail=""):
        self.results.append((self.section, name.replace("EPS", self.node_name), bool(ok), detail))

    def note(self, name, detail=""):
        """Record a check the run could not exercise: SKIP, counted apart."""
        self.results.append((self.section, name, None, detail))

    def failed(self):
        return [r for r in self.results if r[2] is False]

    def skipped(self):
        return [r for r in self.results if r[2] is None]

    def render(self):
        width = max(len(n) for _, n, _, _ in self.results)
        shown = None
        for section, name, ok, detail in self.results:
            if section != shown:
                print()
                print(section)
                shown = section
            label = "SKIP" if ok is None else ("PASS" if ok else "FAIL")
            print(f"  {label}  {name.ljust(width)}  {detail}")
        bad = self.failed()
        skip = self.skipped()
        run = len(self.results) - len(skip)
        print()
        summary = f"{run - len(bad)}/{run} checks passed"
        if skip:
            summary += f", {len(skip)} not exercised"
        print(summary)
        return 0 if not bad else 1


def check_bus(rep, frames, node=NODE_EPS, checks=DEFAULT_CHECKS, shared_checks=True):
    """Everything provable from the wire alone.

    The bus is bidirectional. The EPS transmits unprompted; the SBC answers
    once it has seen a node come alive, which is the automatic time
    distribution in CspBridge::schedIn_handler. Checking each direction
    separately is what makes a one-way link visible: a run where the SBC
    never speaks means it never decoded a heartbeat, whatever the wire shows.
    When frames have already been scoped to a scenario peer, shared checks
    belong to the complete capture and must not be reported as per-peer proof.
    """
    rep.check("bus carried traffic", len(frames) > 0, f"{len(frames)} frames")
    if not frames:
        return

    uplink = [f for f in frames if f.sender == node]
    downlink = [f for f in frames if f.sender == NODE_SBC]
    other = [f for f in frames if f.sender not in (node, NODE_SBC)]

    rep.check("EPS transmitted", len(uplink) > 0, f"{len(uplink)} frames")
    if "time" in checks or downlink:
        rep.check(
            "SBC transmitted",
            len(downlink) > 0,
            f"{len(downlink)} frames; the SBC only speaks after decoding a heartbeat",
        )
    if shared_checks:
        rep.check("no traffic from a third address", not other, f"{len(other)} frames")

    rep.check(
        "EPS addressed the SBC",
        uplink and {f.dst for f in uplink} == {NODE_SBC},
        f"destinations {sorted({f.dst for f in uplink})}",
    )
    if shared_checks and ("time" in checks or downlink):
        rep.check(
            "SBC addressed the EPS",
            downlink and {f.dst for f in downlink} == {node},
            f"destinations {sorted({f.dst for f in downlink})}",
        )

    up_src = {e["src"] for e in _exts(uplink)}
    rep.check("EPS header extension source", up_src == {node}, f"sources {sorted(up_src)}")
    down_src = {e["src"] for e in _exts(downlink)}
    if "time" in checks or downlink:
        rep.check("SBC header extension source", down_src == {NODE_SBC}, f"sources {sorted(down_src)}")

    up_ports = Counter(e["dport"] for e in _exts(uplink))
    rep.check(
        "heartbeat seen on port 8",
        up_ports.get(PORT_HEARTBEAT, 0) > 0,
        f"{up_ports.get(PORT_HEARTBEAT, 0)} packets",
    )
    if "housekeeping" in checks:
        rep.check(
            "housekeeping seen on port 11",
            up_ports.get(PORT_HK, 0) > 0,
            f"{up_ports.get(PORT_HK, 0)} packets",
        )
    down_ports = Counter(e["dport"] for e in _exts(downlink))
    if "time" in checks:
        rep.check(
            "time distribution seen on port 10",
            down_ports.get(PORT_TIME, 0) > 0,
            f"{down_ports.get(PORT_TIME, 0)} packets",
        )

    used_ports = set(up_ports) | set(down_ports)
    rep.check(
        "all observed ports are bindable",
        all(p <= PORT_MAX_BIND for p in used_ports),
        f"ports {sorted(used_ports)} against a bind table of {PORT_MAX_BIND}",
    )

    # Frame counts are derived from the struct sizes in msg_defs.h rather
    # than hardcoded, so a change to a wire struct that is not matched by
    # the transport shows up here instead of silently passing.
    for capability, name, port, size, subset in (
        ("heartbeat", "heartbeat", PORT_HEARTBEAT, SIZEOF_HEARTBEAT, uplink),
        ("housekeeping", "housekeeping", PORT_HK, SIZEOF_MCU_HK_PKT, uplink),
        ("time", "time message", PORT_TIME, SIZEOF_TIME_MSG, downlink),
    ):
        # Optional services need not emit, but any observed packets must still
        # obey their wire format even when the profile does not require them.
        if capability not in checks and not any(
                ext["dport"] == port for ext in _exts(subset)):
            continue
        runs = _fragment_runs(subset, port)
        want = expected_frames(size)
        rep.check(
            f"{name} spans {want} frames",
            runs and set(runs) == {want},
            f"{size} bytes, observed {sorted(set(runs)) or 'nothing'}",
        )


def _exts(frames):
    return [f.header_extension for f in frames if f.begin and f.header_extension]


def expected_frames(payload_len):
    """How many CAN frames CFP2 needs for a payload of this size.

    The begin frame spends four of its eight bytes on the header extension
    (source, destination port, source port, flags), so it carries at most
    four payload bytes. Every later frame carries up to eight. An 11-byte
    heartbeat therefore takes two frames and a 64-byte housekeeping packet
    takes nine, which is what the design documents claim.
    """
    first = min(payload_len, 4)
    return 1 + ((payload_len - first) + 7) // 8


def _complete_packets(frames, dport):
    """CFP2 connection identity includes priority, destination, sender and SC.

    Bits 0..4 are begin/end and the rolling fragment counter. Keeping the
    remaining CAN ID matches libcsp's CFP2_ID_CONN_MASK, plus the interface.
    Concurrent packets from one sender must not replace each other's buffers.
    """
    current = {}
    for f in frames:
        key = (f.iface, f.can_id >> 5)
        counter = (f.can_id >> 2) & 7
        if f.begin:
            ext = f.header_extension
            current[key] = ([bytearray(f.data[4:]), 1, 1]
                            if ext and ext["dport"] == dport and counter == 0 else None)
        elif current.get(key) is not None:
            packet = current[key]
            if counter != packet[2]:
                current.pop(key)
                continue
            packet[0] += f.data
            packet[1] += 1
            packet[2] = (counter + 1) & 7
        if current.get(key) is not None and f.end:
            data, count, _ = current.pop(key)
            yield f.ts, bytes(data), count


def _fragment_runs(frames, dport):
    """Frame counts of complete packets on the given destination port."""
    return [count for _, _, count in _complete_packets(frames, dport)]


def check_delivery(rep, frames, log, node=NODE_EPS):
    """Require the deployment to decode each alert port seen on the wire."""
    up_ports = Counter(e["dport"] for e in _exts([f for f in frames if f.sender == node]))

    for name, port, markers in (
        ("FDIR alert", PORT_FDIR, ("FDIR node", "FDIR from node")),
        ("power alert", PORT_PWR_ALERT, ("PWR node", "power alert from node")),
    ):
        sent = up_ports.get(port, 0)
        if sent == 0:
            rep.note(f"{name}: none emitted during the run, delivery not exercised")
            continue
        rep.check(
            f"{name} on port {port} reached the deployment",
            any(marker in log for marker in markers),
            f"{sent} packets on the wire, nothing decoded: the port is outside the bind table",
        )


def _reassemble(frames, dport):
    """Payloads of every complete packet that began on this destination port."""
    return [payload for _, payload in _reassemble_timed(frames, dport)]


def _reassemble_timed(frames, dport):
    """Complete packets with the host timestamp of their final CAN frame."""
    return [(ts, data) for ts, data, _ in _complete_packets(frames, dport)]


CHECKPOINT_RE = re.compile(r"^E2E_CHECKPOINT (start|end) ([0-9.]+) ([0-9.]+)$", re.M)
EXCEPTION_RE = re.compile(r"\b(?:\w+\.)*\w*Exception\b", re.I)


def required_packets(virtual_seconds, period_ms):
    return max(2, math.floor(virtual_seconds * 1000 / period_ms) - 2)


def observation_window(checkpoints):
    """The monitor measures the window independently of CAN traffic.

    A stopped node must not shorten its own observation period. Virtual time
    determines expected counts; host time locates packets within the capture.
    """
    broken = [line for line in checkpoints.splitlines()
              if "E2E_CHECKPOINT" in line and not CHECKPOINT_RE.fullmatch(line)]
    if broken:
        raise ValueError(f"malformed checkpoint line: {broken[0][:120]!r}")
    points = {label: [] for label in ("start", "end")}
    for label, host, virtual in CHECKPOINT_RE.findall(checkpoints):
        points[label].append((float(host), float(virtual)))
    if any(len(p) != 1 for p in points.values()):
        raise ValueError("expected exactly one start and end monitor checkpoint")
    start, end = points["start"][0], points["end"][0]
    if not all(math.isfinite(t) for p in (start, end) for t in p):
        raise ValueError("non-finite observation time")
    if end[0] <= start[0] or end[1] <= start[1]:
        raise ValueError("host and virtual clocks must advance during observation")
    return start, end


def check_run_health(rep, frames, renode_log, checkpoints, heartbeat_ms, hk_ms, node=NODE_EPS,
                     checks=DEFAULT_CHECKS):
    """Reject simulator exceptions, sparse traffic and an early-dead EPS."""
    exceptions = [line.strip() for line in renode_log.splitlines() if EXCEPTION_RE.search(line)]
    detail = next((line for line in exceptions if re.search(r"\b\w+Exception\b", line)),
                  exceptions[0] if exceptions else "")
    rep.check("Renode reported no exceptions", not exceptions,
              detail[:200])
    try:
        start, end = observation_window(checkpoints)
    except ValueError as exc:
        rep.check("independent observation window recorded", False, str(exc))
        return frames

    host_seconds = end[0] - start[0]
    virtual_seconds = end[1] - start[1]
    hb_period, hk_period = heartbeat_ms / 1000, hk_ms / 1000
    longest_period = max(hb_period, hk_period) if "housekeeping" in checks else hb_period
    rep.check("observation covers at least three publication periods",
              virtual_seconds >= 3 * longest_period,
              f"{virtual_seconds:.3f}s virtual / {host_seconds:.3f}s host; "
              "increase --seconds if too short")
    # Exclude startup traffic, which preceded the native deployment. Absolute
    # candump timestamps are required: -td deltas cannot locate this window.
    observed = [f for f in frames if start[0] <= f.ts <= end[0]]
    uplink = [f for f in observed if f.sender == node and f.dst == NODE_SBC]
    for name, port, size, period in (
        ("heartbeat", PORT_HEARTBEAT, SIZEOF_HEARTBEAT, hb_period),
        ("housekeeping", PORT_HK, SIZEOF_MCU_HK_PKT, hk_period),
    ):
        if name not in checks:
            continue
        packets = [(ts, p) for ts, p in _reassemble_timed(uplink, port) if len(p) == size]
        # Heartbeat sleeps at a fixed cadence. HK sleeps *after* collecting
        # sensors, so its configured sleep is not its publication period.
        # Use half the nominal HK rate as a loose floor, complemented by
        # sequence continuity and a recent complete HK packet below.
        count_period = period * (2 if port == PORT_HK else 1)
        required = required_packets(virtual_seconds, count_period * 1000)
        rep.check(f"{name} count scales with observation", len(packets) >= required,
                  f"{len(packets)} complete packets, need >= {required} "
                  f"over {virtual_seconds:.3f}s virtual")
        # Translate two publication periods to host time using measured speed;
        # allow 20% of the window for scheduling jitter. The relaxed HK period
        # accounts for sensor reads, but cannot allow a packet only in the
        # first half of the window to establish continued publication.
        grace = max(2 * count_period * host_seconds / virtual_seconds, host_seconds * 0.2)
        if port == PORT_HK:
            grace = min(grace, host_seconds / 2)
        last = packets[-1][0] if packets else None
        age = end[0] - last if last is not None else None
        rep.check(f"EPS {name} near observation end", age is not None and age <= grace,
                  f"last {name} {age:.3f}s before end, limit {grace:.3f}s"
                  if age is not None else f"no complete {name} in observation window")
    return observed


def check_link_quality(rep, frames, node=NODE_EPS):
    """Housekeeping sequence and error counter, reassembled from the bus."""
    packets = [p for p in _reassemble([f for f in frames if f.sender == node], PORT_HK)
               if len(p) >= SIZEOF_MCU_HK_PKT]
    rep.check(
        "housekeeping packets reassembled from the bus",
        len(packets) > 0,
        f"{len(packets)} complete packets",
    )
    if not packets:
        return

    seqs = [int.from_bytes(p[HK_OFF_SEQ:HK_OFF_SEQ + 2], "little") for p in packets]
    errs = [int.from_bytes(p[HK_OFF_ERROR_COUNT:HK_OFF_ERROR_COUNT + 2], "little") for p in packets]

    # Both counters restart with the node; a wrap moves seq alone.
    runs = [[0]]
    for i in range(1, len(seqs)):
        if seqs[i] < seqs[i - 1] and errs[i] < errs[i - 1]:
            runs.append([])
        runs[-1].append(i)
    restarts = len(runs) - 1
    if restarts:
        rep.note(f"node restarted {restarts} time(s) during the run, each run checked on its own")

    gaps = [(seqs[a], seqs[b]) for run in runs for a, b in zip(run, run[1:])
            if (seqs[b] - seqs[a]) % 65536 != 1]
    rep.check(
        "housekeeping sequence advances without gaps",
        not gaps,
        f"seq {seqs[0]} to {seqs[-1]} over {len(seqs)} packets"
        + (f", breaks at {gaps[:3]}" if gaps else ""),
    )

    distinct = len(set(seqs))
    rep.check(
        "sequence numbers are actually stamped",
        distinct > 1 or len(seqs) == 1,
        f"{distinct} distinct values over {len(seqs)} packets"
        + (f", all carrying seq {seqs[0]}" if distinct == 1 and len(seqs) > 1 else ""),
    )

    backwards = [(errs[a], errs[b]) for run in runs for a, b in zip(run, run[1:]) if errs[b] < errs[a]]
    rep.check(
        "error counter does not run backwards",
        not backwards,
        f"error_count {errs[0]} to {errs[-1]}"
        + (f", drops at {backwards[:3]}" if backwards else ""),
    )


def check_deployment_health(rep, log):
    """Checks over the complete deployment log, once per run."""
    rep.check(
        "deployment opened the interface",
        "INIT CAN" in log or "CspInterface: initialized" in log,
        "",
    )
    rep.check(
        "deployment is not in stub mode",
        "libcsp not available - stub mode" not in log,
        "stub mode reports itself connected while receiving nothing",
    )

    rep.check(
        "no decode errors reported",
        "packet too short" not in log.lower(),
        "",
    )
    rep.check(
        "no unhandled ports",
        "unhandled port" not in log,
        "an unhandled port means the two port maps disagree",
    )


def check_deployment(rep, log, minimum_heartbeats=1, node=None, checks=DEFAULT_CHECKS,
                     shared_checks=True):
    """Everything provable from the large node's own decode."""
    selected_node = node is not None
    if shared_checks:
        check_deployment_health(rep, log)

    hb = re.findall(r"CspBridge: heartbeat node=(\d+) state=(\d+) uptime=(\d+)s seq=(\d+)", log)
    if node is not None:
        hb = [h for h in hb if int(h[0]) == node]
    else:
        node = NODE_EPS
    rep.check("deployment decoded heartbeats", len(hb) > 0, f"{len(hb)} decoded")
    eps_hb = [h for h in hb if int(h[0]) == node]
    rep.check("decoded EPS heartbeat count scales with observation", len(eps_hb) >= minimum_heartbeats,
              f"{len(eps_hb)} decoded, need >= {minimum_heartbeats}")
    if hb:
        nodes = {int(n) for n, _, _, _ in hb}
        if shared_checks:
            rep.check("heartbeats attributed to the EPS", nodes == {node}, f"nodes {nodes}")

        seqs = [int(s) for _, _, _, s in hb]
        rep.check(
            "heartbeat sequence advances without gaps",
            all(b - a == 1 for a, b in zip(seqs, seqs[1:])),
            f"seq {seqs[0]} to {seqs[-1]}",
        )

        states = {int(s) for _, s, _, _ in hb}
        rep.check(
            "EPS reports a defined operating state",
            states.issubset({0, 1, 2, 3}),
            f"states {states} (0 boot, 1 nominal, 2 safe, 3 error)",
        )

    if "time" in checks:
        sent_nodes = {int(n) for n in re.findall(
            r"MCU_TIME_SENT[^\n]*?\bMCU node (?:[A-Z][A-Z0-9_]* \()?(\d+)\)?:", log)}
        clock_sent = node in sent_nodes if selected_node else "MCU_TIME_SENT" in log
        rep.check(
            "deployment sent the clock to the EPS",
            clock_sent,
            (f"MCU_TIME_SENT nodes {sorted(sent_nodes)}" if selected_node else
             "emitted once a node is seen alive, so it also proves the decode fed FDIR state"),
        )


def check_failover(rep, frames, log, vcan, vcan2):
    """The route moved to CAN 2 on the bus off injected on CAN 1, before the SBC sent anything."""
    rep.check("deployment opened CAN 2", f"redundant={vcan2})" in log, "")
    rep.check(
        "deployment failed over to CAN 2",
        f"CspInterface: bus off on {vcan}, the default route moves to {vcan2}" in log,
        f"after the bus off injected on {vcan}",
    )
    sbc = [f for f in frames if f.sender == NODE_SBC]
    on_can2 = [f for f in sbc if f.iface == vcan2]
    rep.check("SBC transmitted on CAN 2 only", sbc and len(on_can2) == len(sbc),
              f"{len(on_can2)} of {len(sbc)} frames on {vcan2}")
    eps = [f for f in frames if f.sender == NODE_EPS]
    on_can1 = [f for f in eps if f.iface == vcan]
    rep.check("EPS stayed on CAN 1", eps and len(on_can1) == len(eps),
              f"{len(on_can1)} of {len(eps)} frames on {vcan}")
    time_msgs = _reassemble(on_can2, PORT_TIME)
    rep.check("time message sent on CAN 2", len(time_msgs) > 0, f"{len(time_msgs)} packets")


def check_radio_bus(rep, config, frames):
    radio = config.get('radio')
    if radio is None:
        return None
    selected = [n for n in config['nodes'] if n['slot'] == radio.get('slot')
                and n['profile'] == 'radio-forward']
    rep.begin('Radio adapter:')
    if len(selected) != 1:
        rep.check('radio slot selects the forwarding application', False)
        return None
    node = selected[0]['address']
    requests = [f for f in frames if f.sender == RADIO_ADAPTER]
    replies = [f for f in frames if f.sender == node and f.dst == RADIO_ADAPTER]
    request_headers, reply_headers = _exts(requests), _exts(replies)
    rep.check('adapter addresses only the selected radio',
              bool(requests) and {f.dst for f in requests} == {node})
    rep.check('adapter requests use the forwarding contract', bool(request_headers) and all(
        e['src'] == RADIO_ADAPTER and e['dport'] == PORT_RADIO_FORWARD
        and 32 <= e['sport'] <= 63 for e in request_headers))
    rep.check('radio replies target client ephemeral ports', bool(reply_headers) and all(
        e['src'] == node and e['sport'] == PORT_RADIO_FORWARD
        and 32 <= e['dport'] <= 63 for e in reply_headers))
    payloads = _reassemble(requests, PORT_RADIO_FORWARD)
    rep.check('complete forwarding requests have bounded lengths', bool(payloads) and all(
        5 <= len(p) <= 205 and p[4] <= 200 and len(p) == p[4] + 5 for p in payloads))
    responses = [p for port in range(32, 64) for p in _reassemble(replies, port)]
    rep.check('complete forwarding replies have bounded lengths', bool(responses) and all(
        7 <= len(p) <= 207 and p[4] <= 200 and len(p) == p[4] + 7 for p in responses))
    rep.check('forwarding replies report no protocol or terminal errors', bool(responses) and all(
        len(p) >= 7 and int.from_bytes(p[5:7], 'little', signed=True) == 0 for p in responses))
    return node


def check_scenario(config, frames, log, renode_log, checkpoints):
    """Check each selected slot separately; a healthy peer cannot hide a dead one."""
    rep = Report()
    if not config.get("nodes"):
        rep.begin("Scenario:")
        rep.check("at least one node selected", False)
        return rep.render()
    try:
        profiles = [get_profile(n["profile"], n["slot"]) for n in config["nodes"]]
    except (ValueError, KeyError) as exc:
        rep.begin("Scenario:")
        rep.check("supported firmware profiles selected", False, str(exc))
        return rep.render()
    radio_node = check_radio_bus(rep, config, frames)
    addresses = {n["address"] for n in config["nodes"]}
    rep.begin("Shared deployment:")
    check_deployment_health(rep, log)
    rep.begin("Shared bus:")
    unknown = {f.sender for f in frames} - addresses - {NODE_SBC}
    if radio_node is not None:
        unknown.discard(RADIO_ADAPTER)
    rep.check("only selected sources transmitted", not unknown, f"unexpected sources {sorted(unknown)}")
    sbc_destinations = {f.dst for f in frames if f.sender == NODE_SBC}
    rep.check("SBC addressed selected nodes", not sbc_destinations - addresses,
              f"destinations {sorted(sbc_destinations)}")
    hb_nodes = {int(n) for n in re.findall(r"CspBridge: heartbeat node=(\d+)", log)}
    rep.check("only selected heartbeats decoded", not hb_nodes - addresses,
              f"decoded nodes {sorted(hb_nodes)}")
    for selected, profile in zip(config["nodes"], profiles):
        node = selected["address"]
        rep.node_name = selected["slot"]
        rep.begin(f"{selected['slot']} ({selected['profile']}, address {node}):")
        # Keep both directions for this peer only. Do not filter by destination
        # on the uplink: an incorrectly addressed node must still fail checks.
        peer = [f for f in frames
                if (f.sender == node and not (node == radio_node and f.dst == RADIO_ADAPTER))
                or (f.sender == NODE_SBC and f.dst == node)]
        observed = check_run_health(rep, peer, renode_log, checkpoints,
                                    selected["heartbeat_ms"], selected["hk_ms"], node=node,
                                    checks=profile.checks)
        check_bus(rep, peer, node=node, checks=profile.checks, shared_checks=False)
        minimum = 1
        try:
            start, end = observation_window(checkpoints)
            minimum = required_packets(end[1] - start[1], selected["heartbeat_ms"])
        except ValueError:
            pass
        check_deployment(rep, log, minimum, node=node, checks=profile.checks, shared_checks=False)
        # Alerts must be attributed to this peer, not satisfied by another node.
        node_token = rf"(?:{node}\b|[A-Z][A-Z0-9_]* \({node}\))"
        alert_source = rf"(?:FDIR|PWR) node[= ]{node_token}|(?:FDIR|power alert) from node {node_token}"
        peer_log = "\n".join(line for line in log.splitlines() if re.search(alert_source, line))
        check_delivery(rep, observed, peer_log, node=node)
        if "housekeeping" in profile.checks:
            check_link_quality(rep, peer, node=node)
    return rep.render()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--candump", required=True, help="candump -ta capture of the run")
    ap.add_argument("--sbc-log", required=True, help="native BacSbc stdout")
    ap.add_argument("--renode-log", required=True, help="Renode stdout, searched for exceptions")
    ap.add_argument("--checkpoints", required=True, help="observation checkpoints that harness/monitor.py wrote")
    ap.add_argument("--heartbeat-ms", type=int, default=500, help="firmware heartbeat interval (default: 500)")
    ap.add_argument("--hk-ms", type=int, default=1000, help="firmware HK publication interval (default: 1000)")
    ap.add_argument("--scenario-json", help="validated scenario manifest emitted by the runner")
    ap.add_argument("--vcan", default="vcan0", help="CAN 1 interface (default: vcan0)")
    ap.add_argument("--vcan2", help="CAN 2 interface of a failover run")
    args = ap.parse_args()
    if args.heartbeat_ms <= 0 or args.hk_ms <= 0:
        ap.error("publication intervals must be positive")

    frames = parse_candump(args.candump)
    with open(args.sbc_log, "r", encoding="utf-8", errors="replace") as fh:
        log = fh.read()

    renode_log = Path(args.renode_log).read_bytes().decode("utf-8", errors="replace")
    # Text mode ends a line at each carriage return, which the Renode monitor wraps its lines in.
    checkpoints = Path(args.checkpoints).read_text(encoding="utf-8", errors="replace")
    if args.scenario_json:
        config = json.loads(Path(args.scenario_json).read_text())
        return check_scenario(config, frames, log, renode_log, checkpoints)

    # Deprecated EPS-only checker entry point. Remove with run.sh's legacy
    # CLI after dual-CAN failover/callers migrate to the scenario path.
    rep = Report()
    rep.begin("Run health, from independent timing and the Renode log:")
    observed = check_run_health(rep, frames, renode_log, checkpoints, args.heartbeat_ms, args.hk_ms)
    rep.begin("Wire, from the candump capture:")
    check_bus(rep, frames)
    rep.begin("Decode, from the deployment log:")
    minimum_heartbeats = 1
    try:
        start, end = observation_window(checkpoints)
        minimum_heartbeats = required_packets(end[1] - start[1], args.heartbeat_ms)
    except ValueError:
        pass  # The independent-window check already reports the failure.
    check_deployment(rep, log, minimum_heartbeats)
    rep.begin("Delivery, wire against decode:")
    check_delivery(rep, observed, log)

    rep.begin("Link quality, from the reassembled housekeeping:")
    check_link_quality(rep, frames)
    if args.vcan2:
        rep.begin("Failover, CAN 1 bus off to CAN 2:")
        check_failover(rep, frames, log, args.vcan, args.vcan2)
    return rep.render()


if __name__ == "__main__":
    sys.exit(main())
