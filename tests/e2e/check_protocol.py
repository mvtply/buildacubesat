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
import re
import sys
from collections import Counter

# Mirrors shared/include/bac/node_ids.h
NODE_SBC = 1
NODE_EPS = 4

# Mirrors shared/include/bac/csp_ports.h
PORT_HEARTBEAT = 8
PORT_HK = 11

# Mirrors the static_assert sizes in shared/include/bac/msg_defs.h
SIZEOF_HEARTBEAT = 11
SIZEOF_MCU_HK_PKT = 64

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

# candump -td output: "(0.000123)  vcan0  1F334455   [8]  00 11 ..."
CANDUMP_RE = re.compile(
    r"\((?P<ts>[0-9.]+)\)\s+(?P<iface>\S+)\s+(?P<canid>[0-9A-Fa-f]+)\s+\[(?P<dlc>\d+)\]\s*(?P<data>[0-9A-Fa-f ]*)"
)


class Frame:
    def __init__(self, ts, can_id, data):
        self.ts = ts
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
        }


def parse_candump(path):
    frames = []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = CANDUMP_RE.search(line)
            if not m:
                continue
            data = bytes.fromhex(m.group("data").replace(" ", ""))
            frames.append(Frame(float(m.group("ts")), int(m.group("canid"), 16), data))
    return frames


class Report:
    def __init__(self):
        self.results = []
        self.section = ""

    def begin(self, section):
        self.section = section

    def check(self, name, ok, detail=""):
        self.results.append((self.section, name, bool(ok), detail))

    def failed(self):
        return [r for r in self.results if not r[2]]

    def render(self):
        width = max(len(n) for _, n, _, _ in self.results)
        shown = None
        for section, name, ok, detail in self.results:
            if section != shown:
                print()
                print(section)
                shown = section
            print(f"  {'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {detail}")
        bad = self.failed()
        print()
        print(f"{len(self.results) - len(bad)}/{len(self.results)} checks passed")
        return 0 if not bad else 1


def check_bus(rep, frames):
    """Everything provable from the wire alone."""
    rep.check("bus carried traffic", len(frames) > 0, f"{len(frames)} frames")
    if not frames:
        return

    begins = [f for f in frames if f.begin]
    exts = [f.header_extension for f in begins if f.header_extension]

    senders = Counter(f.sender for f in frames)
    rep.check(
        "every frame sent by the EPS",
        set(senders) == {NODE_EPS},
        f"sender field values {dict(senders)}",
    )

    dsts = Counter(f.dst for f in frames)
    rep.check(
        "every frame addressed to the SBC",
        set(dsts) == {NODE_SBC},
        f"destination values {dict(dsts)}",
    )

    srcs = Counter(e["src"] for e in exts)
    rep.check(
        "header extension source is the EPS",
        set(srcs) == {NODE_EPS},
        f"source values {dict(srcs)}",
    )

    ports = Counter(e["dport"] for e in exts)
    rep.check(
        "heartbeat seen on port 8",
        ports.get(PORT_HEARTBEAT, 0) > 0,
        f"{ports.get(PORT_HEARTBEAT, 0)} packets",
    )
    rep.check(
        "housekeeping seen on port 11",
        ports.get(PORT_HK, 0) > 0,
        f"{ports.get(PORT_HK, 0)} packets",
    )

    # Frame counts are derived from the struct sizes in msg_defs.h rather
    # than hardcoded, so a change to a wire struct that is not matched by
    # the transport shows up here instead of silently passing.
    for name, port, size in (
        ("heartbeat", PORT_HEARTBEAT, SIZEOF_HEARTBEAT),
        ("housekeeping", PORT_HK, SIZEOF_MCU_HK_PKT),
    ):
        runs = _fragment_runs(frames, port)
        want = expected_frames(size)
        rep.check(
            f"{name} spans {want} frames",
            runs and set(runs) == {want},
            f"{size} bytes, observed {sorted(set(runs)) or 'nothing'}",
        )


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


def _fragment_runs(frames, dport):
    """Frame counts of each packet that began on the given destination port."""
    runs = []
    current = None
    for f in frames:
        if f.begin:
            ext = f.header_extension
            current = 1 if ext and ext["dport"] == dport else None
        elif current is not None:
            current += 1
        if current is not None and f.end:
            runs.append(current)
            current = None
    return runs


def check_deployment(rep, log):
    """Everything provable from the large node's own decode."""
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

    hb = re.findall(r"CspBridge: heartbeat node=(\d+) state=(\d+) uptime=(\d+)s seq=(\d+)", log)
    rep.check("deployment decoded heartbeats", len(hb) > 0, f"{len(hb)} decoded")
    if hb:
        nodes = {int(n) for n, _, _, _ in hb}
        rep.check("heartbeats attributed to the EPS", nodes == {NODE_EPS}, f"nodes {nodes}")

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


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--candump", required=True, help="candump -td capture of the run")
    ap.add_argument("--sbc-log", required=True, help="native BacSbc stdout")
    args = ap.parse_args()

    frames = parse_candump(args.candump)
    with open(args.sbc_log, "r", encoding="utf-8", errors="replace") as fh:
        log = fh.read()

    rep = Report()
    rep.begin("Wire, from the candump capture:")
    check_bus(rep, frames)
    rep.begin("Decode, from the deployment log:")
    check_deployment(rep, log)
    return rep.render()


if __name__ == "__main__":
    sys.exit(main())
