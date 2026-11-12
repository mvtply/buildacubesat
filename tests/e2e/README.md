# End-To-End Protocol Validation

Runs the real EPS firmware image against the real F Prime deployment over a
virtual CAN bus, with no CubeSat hardware.

Refs #128.

## What This Proves

The two nodes are separate implementations of one protocol. The small node
frames CSP with the Zephyr CAN driver; the large node frames it with the
SocketCAN driver and decodes the result into F Prime telemetry. This run puts
the two against each other and checks that they agree:

- CFP2 framing and fragmentation. A 64-byte housekeeping packet does not fit
  one CAN frame. The check derives the expected frame count from the struct
  size in `msg_defs.h` (nine frames for 64 bytes, two for the 11-byte
  heartbeat) rather than hardcoding it, so a wire struct that changes without
  the transport following shows up as a failure.
- Addressing. Every frame's CFP2 destination and sender fields, and the
  source in the header extension, are read straight out of the capture and
  checked against `node_ids.h`.
- Port assignment. The destination port in the header extension is checked
  against `csp_ports.h`.
- Decode. The deployment's own log lines confirm it parsed those frames back
  into the shared structs, with the heartbeat sequence advancing without gaps.
- That the deployment is not in stub mode, which reports itself connected to
  the ground station while receiving nothing.

The checks are deliberately split between the wire and the deployment log. A
failure on one side and not the other says which of the two implementations is
wrong, which a single end-to-end assertion would not.

## What This Does Not Prove

Nothing below the frame. Bit timing on real silicon, the transceivers,
termination, the bacBus wiring and the MCP251863 SPI path are all outside a
simulation. Those belong to #22 and the bench work in #96.

The claim this run supports is narrow and worth stating precisely: if the wire
works, the software on both ends agrees.

## Why It Is Possible Now

Three things had to land first:

- #113 added the `BacStmCan` bxCAN compatibility model, so the unmodified
  `eps_stm32f405` ELF boots and drives CAN in Renode.
- #124 added `BAC_ENABLE_NATIVE_LIBCSP`, so a native `BacSbc` links the real
  libcsp and its SocketCAN transport instead of running in stub mode.
- Both nodes build libcsp from the same West module at the same revision, so
  CFP2, the buffer sizes and the header extension are identical by
  construction. What is being tested is the BAC protocol on top, not libcsp.

## Prerequisites

The `vcan` kernel module must be loaded on the host:

```sh
sudo modprobe vcan
```

The interface itself is created inside the container's network namespace, so
this does not add anything to host networking.

Two build artifacts are needed:

| Artifact | How it is built |
|---|---|
| EPS firmware ELF | `west build -b eps_stm32f405 small-node/app -- -DEXTRA_CONF_FILE=eps_node.conf` |
| Native `BacSbc` | `fprime-util generate -DBAC_ENABLE_NATIVE_LIBCSP=ON` then `fprime-util build` |

The `BAC_ENABLE_NATIVE_LIBCSP` option is not on by default and is the whole
point: without it the deployment builds in stub mode and the run fails on the
stub-mode check rather than silently passing.

## Running It

```sh
docker build -t bac-e2e:local tests/e2e
docker run --rm --cap-add NET_ADMIN \
    -v "$PWD":/work -w /work \
    bac-e2e:local \
    tests/e2e/run.sh \
        --eps-elf small-node/app/build_eps_node/zephyr/zephyr.elf \
        --sbc-bin large-node/fprime/build-artifacts/Linux/BacSbc/bin/BacSbc
```

`NET_ADMIN` is required to create the vcan interface inside the namespace. No
ports are published; nothing is reachable from outside the container.

## Failover Run

`--vcan2 vcan1` adds the second bus. The EPS CAN 2 goes to its own hub,
bridged to `vcan1` (`eps-socketcan-dual.resc`), the deployment starts with
`-r vcan1`, and the capture records both buses. Renode is paused after the
first frame, so the EPS stays silent while the runner writes a bus-off error
frame (`20000040#`, `CAN_ERR_FLAG | CAN_ERR_BUSOFF`) on `vcan0` and waits for
the deployment to report the failover; then the EPS runs again. Only a socket
with that error mask, the deployment's bus-off watch, receives the frame.

The run then has to show the route on CAN 2: the deployment opened it and
failed over, every frame it sent is on `vcan1`, among them the time message,
and the EPS, which saw no fault of its own, stayed on `vcan0`. The checks of
the plain run apply as well, with each bus and sender reassembled apart.

The exit status is the result: zero when every check passes, one otherwise.
Logs and the CAN capture are left in `e2e-out/` for inspection.

## Detecting an Early Failure

The runner waits for the SBC's successful `CspInterface: initialized` message,
emitted after opening SocketCAN and starting its workers, before recording the
start checkpoint. It fails if readiness is not reported within 60 host seconds
or the SBC exits first. It records independent host and Renode virtual times
at that point and at the end. SBC startup is outside the observation period.
CAN capture uses `candump -ta` (absolute host timestamps). `--seconds` remains
the host observation duration, with 20 seconds as the default.

Address, port, fragmentation and link-quality checks examine the whole capture,
including EPS boot traffic before the SBC starts. Duration/count and recent
activity checks use only the observation window. Alert delivery is checked
within that window so boot alerts sent before the SBC listens need not be decoded.

The checker fails on any exception reported in `renode.txt`, including an RTC
model exception even if the protocol checks otherwise pass. Heartbeat requires
at least `max(2, floor(virtual_seconds / heartbeat_period) - 2)` complete packets,
and the same minimum number decoded by the SBC. Two publications are allowed
for phase and packets cut by the observation boundaries.

Housekeeping sleeps after collecting sensors, so its configured interval is
not its full publication period. Unmodeled I2C sensors can add about 500 ms per
cycle in Renode. Its count is a loose floor at half the nominal rate:
`max(2, floor(virtual_seconds / (2 * hk_interval)) - 2)`. Gapless HK sequence
checks and the recent-HK check below detect interrupted publication without
requiring the publisher to meet a fixed-rate deadline. The virtual observation
must span at least three of the slower configured intervals; if a loaded host
cannot simulate that much time, increase `--seconds`.

A complete EPS heartbeat must also arrive near the independently recorded end.
The allowed age is the larger of two heartbeat periods translated to host time
using the measured simulation speed, or 20% of the host observation window.
This prevents an initial burst from passing a run after the EPS stops sending.
A complete housekeeping packet must also arrive near the end, allowing four
configured HK intervals translated to host time or 20% of the window, whichever
is larger, capped at half the window. Thus an early HK burst cannot pass even
if heartbeats continue. These are coarse continuity checks, not real-time
deadline guarantees.

The defaults match the EPS firmware: 500 ms heartbeats and 1000 ms periodic HK.
For an image built with different intervals, pass matching `--heartbeat-ms`
and `--hk-ms` values to `run.sh`; disabled periodic HK is not supported by this
scenario. The native deployment and capture must remain running throughout
observation. All launched process groups are stopped on completion or interruption.

To check retained artifacts directly:

```sh
python3 tests/e2e/check_protocol.py \
    --candump e2e-out/candump.txt --sbc-log e2e-out/bac-sbc.txt \
    --renode-log e2e-out/renode.txt
```

Older `candump -td` captures lack the absolute timeline and monitor checkpoints
required for these checks; rerun the scenario to produce compatible artifacts.

This implements the checker-hardening part of #161. The Renode 1.16.1 RTC date
bug remains separate: a run that encounters it must fail, rather than hide it.
E2E execution remains a local Linux check pending a suitable CI runner.

## Radio-Node Integration (Manual)

The radio-node foundation (#172) can also run against native F Prime over
virtual CAN using `small-node/renode/scripts/radio-socketcan.resc`. See the
[radio build and simulation guide](../../small-node/docs/BAC-FSW-SUM-002.md#7-renode-to-native-f-prime-over-can)
for build and launch commands. In Dev Kit v1 the radio occupies an MCU slot
fitted with the LR2021 function board, not an extra node alongside MCU1/MCU2.
Its address comes from the slot overlay, 8 with `slot_mcu1.conf` and 9 with
`slot_mcu2.conf` (SBC address 24), so do not run two images for the same slot
on the bus.

Check heartbeats and 64-byte housekeeping packets through the existing
`BacSbc.cspBridge.mcu1HbCount`, `mcu1Hk` and `aliveNodes` (bit 8, `0x100`)
channels in the MCU1 slot, or `mcu2HbCount`, `mcu2Hk` and bit 9 (`0x200`) in
the MCU2 slot. This
validates CAN/CSP integration only: sensor values are placeholders, no LoRa
link is modeled, and RF transmission remains disabled. Renode running slower
than wall clock can cause native F Prime liveness warnings.

`run.sh` and `check_protocol.py` remain EPS-specific; do not pass the radio
firmware as `--eps-elf`. The radio scenario is not yet part of the automated
suite or its pass/fail result.

## Checking the Checker

`check_protocol.py` is exercised against synthetic captures during
development, both a well-formed one and three fault injections: a wrong
destination address, a truncated housekeeping packet, and a deployment log
from a stub-mode build. Each is detected by the check it should be detected
by, which is what makes a green run mean something.

Run the committed checker regression tests without Docker or hardware:

```sh
python3 -m unittest discover -s tests/e2e -p 'test_*.py' -v
```

These cover healthy traffic at different simulator speeds, Renode exceptions,
an early burst followed by silence, duration-scaled counts, incomplete packets,
startup/end exclusion from timed checks, malformed boot frames through the CLI,
delayed SBC readiness, long runs with 1.5-second HK cycles, timing boundaries,
custom intervals, invalid checkpoints, the failover checks and the checker's command-line exit status.
On Linux, lightweight process
doubles also exercise the real runner's SIGINT/SIGTERM cleanup and early
deployment-exit handling, including child processes and the monitor FIFO.

## Scope of the Current Suite

This run covers the unsolicited direction, EPS to SBC: heartbeat, housekeeping
and the framing underneath them. The commanded direction (telecommand on port
12, time on 10, SYNC on 9, parameter read on 13) needs the ground station to
drive it and is the natural next step, tracked in #128.
