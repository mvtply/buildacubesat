# End-To-End Protocol Validation

Runs the real EPS firmware image against the real F Prime deployment over a
virtual CAN bus, with no CubeSat hardware. A scenario can also select radio
firmware in the MCU1 and MCU2 slots, checked independently alongside EPS.

Refs #128, #183.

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

Python **3.11 or newer** is required for the host-side pre-commit hook and all
runner modes, including the deprecated EPS-only CLI: `scenario.py` imports
`tomllib`. Activate a Python 3.11+ environment before running pre-commit. The
Bookworm container already supplies Python 3.11. Python 3.10 (for example the
Ubuntu 22.04 system interpreter) is not supported by this hook or runner.

Actual firmware simulation requires Linux and SocketCAN. Unit tests of POSIX
artifact paths run on Linux and macOS and are skipped on Windows; lifecycle
tests require Linux. The synthetic protocol-checker tests remain portable.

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

For new runs, prefer the scenario files in the next section. The original
`--eps-elf` / `--sbc-bin` EPS-only invocation below is deprecated and scheduled
for removal after dual-CAN failover and existing callers migrate to scenario
mode. EPS-only testing remains supported through `scenarios/eps.toml`.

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

## Selecting Multiple Nodes (#183)

Use a TOML scenario to select EPS, MCU1 and MCU2 independently. The first
supported profiles are `eps` in the EPS slot and `radio` in either MCU slot.
SBC remains required, along with at least one MCU slot. A single-node
selection here means one MCU alongside SBC. All seven non-empty combinations
of the three MCU slots are provided. MCU1 and MCU2 currently use the radio
CAN foundation firmware, without a LoRa backend. There is one Renode process, one shared CAN hub and one
SocketCAN bridge; all selected nodes use the same observation window.

| Scenario file | Selected nodes |
|---|---|
| `scenarios/eps.toml` | SBC + EPS |
| `scenarios/mcu1.toml` | SBC + MCU1 |
| `scenarios/mcu2.toml` | SBC + MCU2 |
| `scenarios/eps-mcu1.toml` | SBC + EPS + MCU1 |
| `scenarios/eps-mcu2.toml` | SBC + EPS + MCU2 |
| `scenarios/mcu1-mcu2.toml` | SBC + MCU1 + MCU2 |
| `scenarios/all.toml` | SBC + EPS + MCU1 + MCU2 |

Firmware expectations and simulation settings live in [harness/profiles.py](harness/profiles.py):

| Profile | Allowed slots | Renode platform | CPU MIPS | Console | Required checks |
|---|---|---|---|---|---|
| `eps` | EPS | `eps_stm32f405` | 72 | `uart4` | Heartbeat, housekeeping, time |
| `radio` | MCU1, MCU2 | `micromod_stm32f405` | 168 | `usart1` | Heartbeat, housekeeping, time |

Both the script generator and checker use these definitions. A future
heartbeat-only profile can declare that capability without requiring HK/time;
heartbeat currently remains mandatory for readiness and SBC decode checks.
Unknown profiles and unsupported slot/profile combinations fail validation,
rather than defaulting to a MicroMod radio. This registry does not select
firmware build options or the radio air-interface profile from #207.

Start with [scenarios/eps-mcu1.toml](scenarios/eps-mcu1.toml). Its paths are
relative to the scenario file, including the SBC executable. Update the SBC
path to the native libcsp deployment you built above. Build the MCU artifacts
from the repository root in the configured West environment:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=2 west build -d build/eps \
    -b eps_stm32f405 small-node/app -- \
    -DBOARD_ROOT="$PWD/small-node" -DEXTRA_CONF_FILE=eps_node.conf
CMAKE_BUILD_PARALLEL_LEVEL=2 west build -d build/radio-mcu1 \
    -b micromod_stm32f405 small-node/app -- \
    -DBOARD_ROOT="$PWD/small-node" \
    '-DEXTRA_CONF_FILE=radio_node.conf;slot_mcu1.conf'
CMAKE_BUILD_PARALLEL_LEVEL=2 west build -d build/radio-mcu2 \
    -b micromod_stm32f405 small-node/app -- \
    -DBOARD_ROOT="$PWD/small-node" \
    '-DEXTRA_CONF_FILE=radio_node.conf;slot_mcu2.conf'

# With the F Prime environment activated and workspace dependencies installed:
cmake -S large-node/fprime -B build/native \
    -DBAC_ENABLE_NATIVE_LIBCSP=ON -DBUILD_TESTING=OFF \
    -DCMAKE_BUILD_TYPE=MinSizeRel \
    -DCMAKE_INSTALL_PREFIX="$PWD/build/native/artifacts"
cmake --build build/native --target BacSbc -j2

docker run --rm --cap-add NET_ADMIN --cpus 2 \
    -v "$PWD":/work -w /work bac-e2e:local \
    tests/e2e/run.sh --scenario tests/e2e/scenarios/eps-mcu1.toml \
        --seconds 60 --out e2e-out/eps-mcu1
```

The runner requires Python 3.11 or later (`tomllib`), available in the Bookworm
image. The native SBC executable must also be compatible with the container's
libc and have its runtime libraries installed there.

Remove a `[nodes.*]` table to leave that slot out. To select MCU2, build another
image with `slot_mcu2.conf` and add:

```toml
[nodes.mcu2]
profile = "radio"
elf = "../../../build/radio-mcu2/zephyr/zephyr.elf"
```

Addresses default to `shared/include/bac/node_ids.h`: EPS=1, MCU1=8, MCU2=9,
SBC=24. A node can override `address`, `heartbeat_ms` and `hk_ms`; these are
**expectations**, not firmware settings. Build the matching firmware and ensure
the SBC supports that address. Duplicate addresses, reserved addresses,
unsupported profiles, unknown fields, repeated resolved ELF paths and missing
artifacts are rejected before starting any process. Each selected slot needs its own firmware image: the
CSP identity is compiled in, so reusing MCU1's ELF for MCU2 cannot work.
PoC/heartbeat-only and U5 platforms need their own profiles; changing an address alone does not select a different CPU platform.

Every selected node must emit a complete heartbeat before SBC startup. After
SBC readiness, checks independently require each node's sustained heartbeat
and HK, decoded heartbeats, a time message and `MCU_TIME_SENT` event addressed
to that node, valid fragmentation and HK sequence continuity. A healthy EPS cannot satisfy a
missing radio's checks. Unknown sources and unexpected decoded node IDs fail.
Shared bus and deployment health checks are reported once for the whole run;
per-node sections report assertions that can fail independently for that peer.
Increase `--seconds` if the simulated observation covers fewer than three
publication periods on a busy host.

The output directory retains `scenario.json` (resolved artifacts and expected
addresses), generated `scenario.resc`, `<slot>-uart.txt`, `renode.txt`,
`bac-sbc.txt` and `candump.txt`. These radio images exercise CAN services with
no LoRa backend: this scenario does not demonstrate RF reception or a ground
modem. RTC exceptions still fail the run (#161); the runner does not modify
the clock or firmware to bypass them.

Legacy `--eps-elf`/`--sbc-bin` usage and the EPS-only `--vcan2` failover run
remain available. Scenario selection cannot be combined with those artifact
flags or `--vcan2`. Publication intervals for a scenario belong in its TOML.
Multi-node failover and CI integration are separate follow-ups.

## Satellite Docker Compose

Build the selected firmware and native SBC first, using the commands above.
The container supplies Renode and CAN tools; it mounts those build artifacts.
No ports are published. GDS integration is deferred to the radio forwarding PR.

```sh
sudo modprobe vcan
# Match the runtime to the libc used for the native SBC executable.
E2E_BASE_IMAGE=ubuntu:24.04 docker compose -f tests/e2e/compose.yml build

# Default: SBC + EPS + MCU1 + MCU2, observed for 180 host seconds.
docker compose -f tests/e2e/compose.yml run --rm satellite

# SBC + MCU2 only, using the same image and runner.
E2E_SCENARIO=tests/e2e/scenarios/mcu2.toml E2E_SECONDS=60 \
    docker compose -f tests/e2e/compose.yml run --rm satellite
```

| Variable | Default / purpose |
|---|---|
| `E2E_SCENARIO` | `tests/e2e/scenarios/all.toml`, path inside `/work` |
| `E2E_SECONDS` | `180`, host observation seconds after readiness |
| `E2E_OUT` | `build/runs/satellite`, path inside `/work`; use unique paths to retain runs; like `--out`, must not contain the word exception in any letter case (Exception, EXCEPTION), which Renode echoes into `renode.txt` with the scenario include, where the error checks look for it |
| `E2E_BASE_IMAGE` | `debian:bookworm-slim`, image build base; must match native SBC libc |
| `E2E_STATE_TIMEOUT` | `10`, seconds the runner waits for every machine to report a pause or a resume; passed into the container |

The four-node simulation runs slower than wall time. With the two-CPU limit,
60 host seconds measured only 1.86 virtual seconds on the development machine;
the checker requires at least three publication periods. The 180-second
default provides more time, but a slower host may still need a longer run.

For an open-ended satellite session, override the command:

```sh
docker compose -f tests/e2e/compose.yml run --rm satellite \
    tests/e2e/run.sh --scenario tests/e2e/scenarios/all.toml \
    --interactive --out build/runs/satellite-interactive
```

Stop with Ctrl+C. The runner terminates SBC, Renode and their children.
Interactive mode checks startup and process health, including Renode errors,
but skips the final timed protocol assertions. Logs and CAN captures grow
throughout the session. `--interactive` and `--seconds` are mutually exclusive.
Use `docker compose -f tests/e2e/compose.yml down` to remove Compose resources.
The seven presets are also available to a future CLI; there is no interactive
scenario picker in this change. TOML paths can be edited for other build locations.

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
`harness/monitor.py` writes each checkpoint to `checkpoints.txt` in the output
directory, which the runner names in Renode's environment (`E2E_CHECKPOINTS`),
waits on and passes to the checker. Renode's logging
thread writes to the monitor output too, and such a line once split the end
checkpoint there; the copy in `renode.txt` is only for reading. Renode writes
`Machine paused.` and `Machine resumed.` from that thread, after the monitor
command returns. So after `pause` and `start` the runner waits until every
machine that has to change state has logged the new one past the point the
log had reached when the command went out, and only then asks for a
checkpoint, so the end checkpoint comes with every machine paused. The wait
gives up after `E2E_STATE_TIMEOUT` seconds, 10 by default. A machine already
paused, an aborted one included, is not waited for. A malformed checkpoint
line fails as a missing window instead of giving a wrong one.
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
For an image built with different intervals, set matching `heartbeat_ms` and
`hk_ms` values in that node's TOML table. The deprecated EPS-only CLI instead
accepts `--heartbeat-ms` and `--hk-ms`; those flags cannot be combined with
`--scenario`. The current EPS and radio profiles require periodic HK. The native deployment and capture must remain running throughout
observation. All launched process groups are stopped on completion or interruption.

To check retained artifacts directly:

```sh
python3 tests/e2e/harness/check_protocol.py \
    --candump e2e-out/candump.txt --sbc-log e2e-out/bac-sbc.txt \
    --renode-log e2e-out/renode.txt --checkpoints e2e-out/checkpoints.txt \
    --scenario-json e2e-out/scenario.json
```

Pass the manifest from the same run so every selected node is checked. Without
`--scenario-json` the checker uses the deprecated EPS-only assumptions; omit it
only when deliberately rechecking an original EPS-only compatibility run.

Older `candump -td` captures lack the absolute timeline and monitor checkpoints
required for these checks; rerun the scenario to produce compatible artifacts.
Runs from before `checkpoints.txt` existed can pass `--checkpoints renode.txt`.
Renode's log lines carry no carriage return, so a log line that split a
checkpoint there fails the check.

This implements the checker-hardening part of #161. The Renode 1.16.1 RTC date
bug remains separate: a run that encounters it must fail, rather than hide it.
E2E execution remains a local Linux check pending a suitable CI runner.

## Standalone Radio-Node Simulation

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

For automated CAN/protocol checks, select `profile = "radio"` in an MCU slot
using the scenario runner above. The standalone `.resc` remains useful for
manual diagnostics. Do not pass a radio image through the deprecated
`--eps-elf` compatibility path, whose checker still assumes EPS firmware.

## Harness Files

```text
tests/e2e/
├── README.md
├── Dockerfile
├── compose.yml
├── run.sh
├── scenarios/       # Seven selectable MCU combinations, always with SBC
├── harness/         # Scenario generation and automated E2E checks
└── unit/            # Tests of the harness, without firmware or Docker
```

`run.sh` and the Compose entry point retain their existing arguments. Direct
checker invocations use `harness/check_protocol.py`; unit discovery starts in
`unit/`, as shown below. Scenario paths and their relative artifact paths are
unchanged by this layout.

| File | Responsibility |
|---|---|
| `run.sh` | Process lifecycle, virtual CAN setup, capture, observation and cleanup |
| `harness/scenario.py` | TOML validation, resolved manifest, Renode script and readiness |
| `harness/profiles.py` | Firmware capabilities and simulation settings shared by generator and checker |
| `harness/monitor.py` | Renode host/virtual-time checkpoints, written to `checkpoints.txt`; not a traffic viewer |
| `harness/check_protocol.py` | Automated assertions over CAN captures and SBC/Renode logs |
| `unit/test_run.py` | Unit tests of runner lifecycle using mock processes |
| `unit/test_scenario.py` | Unit tests of scenarios, presets and independent peer checks |
| `unit/test_check_protocol.py` | Checker regression tests using synthetic captures |

The unit tests validate the harness without running firmware. The Docker run
executes the actual native SBC and selected MCU firmware in Renode. Individual
firmware/service tests remain under `small-node/tests`; manual Renode suites
remain under `small-node/renode`. Reusable CSP/CAN traffic viewers can live
under `tools/monitoring` when introduced; the automated pass/fail checker stays
with the E2E harness.

## Checking the Checker

`check_protocol.py` is exercised against synthetic captures during
development, both a well-formed one and three fault injections: a wrong
destination address, a truncated housekeeping packet, and a deployment log
from a stub-mode build. Each is detected by the check it should be detected
by, which is what makes a green run mean something.

Run the committed checker regression tests without Docker or hardware:

```sh
python3 -m unittest discover -s tests/e2e/unit -p 'test_*.py' -v
```

These cover healthy traffic at different simulator speeds, Renode exceptions,
an early burst followed by silence, duration-scaled counts, incomplete packets,
startup/end exclusion from timed checks, malformed boot frames through the CLI,
delayed SBC readiness, long runs with 1.5-second HK cycles, timing boundaries,
custom intervals, invalid and malformed checkpoints, a window taken from the
checkpoint file and not the Renode log, the renode.txt of an older run as the
checkpoint file, wrapped, with a log line before or after a checkpoint and split
inside one, the failover checks and the checker's command-line exit status. On Linux, lightweight process
doubles also exercise the real runner's SIGINT/SIGTERM cleanup and early
deployment-exit handling, including child processes and the monitor FIFO, a
pause that Renode reports late, only once or not at all, a late resume, a
Renode log that splits every checkpoint it prints, and an invalid
`E2E_STATE_TIMEOUT`. The tests that wait out a missing pause set
`E2E_STATE_TIMEOUT=1`.

## Scope of the Current Suite

Timed scenarios cover the selected nodes' declared services: currently EPS
and radio heartbeat/HK toward SBC, their framing and independent continuity,
SBC heartbeat decoding, and automatic time distribution on port 10 back to
each node. The compatibility invocation also retains EPS dual-CAN failover.

GDS integration and automated command
round trips for telecommand on port 12, SYNC on 9 and parameter read on 13
remain follow-ups under #128. The radio profile here tests CAN participation;
it does not model the LoRa ground link or photo capture.

## Optional radio and GDS integration

The default Compose service and seven MCU combinations above remain satellite-only.
The opt-in [radio/GDS setup](radio/README.md) uses the same TOML loader, firmware
profile registry, shared CAN hub and protocol checker. `radio-gds.toml` selects
the normal radio-node application in MCU1 and a separate simulated ground modem;
EPS and MCU2 can be added using the node tables from the satellite presets.
The GDS commands then traverse the simulated radio link in both directions.
