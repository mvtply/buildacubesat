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

The exit status is the result: zero when every check passes, one otherwise.
Logs and the CAN capture are left in `e2e-out/` for inspection.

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

## Scope of the Current Suite

This run covers the unsolicited direction, EPS to SBC: heartbeat, housekeeping
and the framing underneath them. The commanded direction (telecommand on port
12, time on 10, SYNC on 9, parameter read on 13) needs the ground station to
drive it and is the natural next step, tracked in #128.
