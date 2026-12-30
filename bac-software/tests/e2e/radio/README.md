# Radio forwarding and GDS E2E

Opt-in implementation for #173 on the multi-node runner from #183 / PR #265.
The spacecraft runs the normal `small-node/app` radio-node application with
`radio_forward.conf`. A separate Zephyr ground-modem fixture and host stream
adapters connect it to F Prime GDS. No physical radio or camera is accessed.
Never flash the synthetic pinout or Renode schedule onto BAC hardware.

## Components

```mermaid
graph TD
    subgraph GDS_CONTAINER["GDS container"]
        GDS["F Prime GDS<br>Commands, telemetry and events"]
    end

    subgraph BENCH["E2E bench container"]
        GROUND_ADAPTER["Ground stream adapter<br>Lab compression / stream reconstruction"]

        subgraph RENODE["Renode - synthetic radio link"]
            subgraph GROUND["Ground modem - STM32F405 / Zephyr"]
                UART["Emulated data UART"]
                GROUND_FW["Forwarding core<br>Framing, queues, fragmentation, ACK / BUSY / retries<br>roci_radio / Zephyr LoRa API"]
                GROUND_DRIVER["LR2021 driver / pinned Semtech library<br>Zephyr SPI / GPIO"]
                GROUND_MODEL["LR2021 peripheral model"]

                UART <--> GROUND_FW
                GROUND_FW <--> GROUND_DRIVER
                GROUND_DRIVER <--> GROUND_MODEL
            end

            subgraph SPACE["Spacecraft radio - STM32F405 / Zephyr"]
                SPACE_MODEL["LR2021 peripheral model"]
                SPACE_DRIVER["LR2021 driver / pinned Semtech library<br>Zephyr SPI / GPIO"]
                SPACE_FW["roci_radio / Zephyr LoRa API<br>Radio-node app / forwarding service<br>CSP address 8, port 19"]
                CAN["CSP / CFP2 over emulated bxCAN"]

                SPACE_MODEL <--> SPACE_DRIVER
                SPACE_DRIVER <--> SPACE_FW
                SPACE_FW <--> CAN
            end

            GROUND_MODEL <-->|Synthetic packet delivery| SPACE_MODEL
        end

        VCAN["Container-local vcan0"]
        subgraph SBC_SIM["Satellite SBC simulation - native Linux, outside Renode"]
            SBC_ADAPTER["SBC stream adapter<br>Test CSP address 26 / RPC to radio port 19<br>Lab compression / stream reconstruction"]
            SBC["Native BacSbc / F Prime<br>CSP address 24"]
        end

        GROUND_ADAPTER <-->|Emulated UART connection| UART
        CAN <-->|SocketCAN bridge| VCAN
        VCAN <-->|CSP RPC| SBC_ADAPTER
        SBC_ADAPTER <-->|Local TCP| SBC
        VCAN <-.->|Node services: heartbeat / HK / time| SBC
    end

    GDS <-->|TCP over Docker network| GROUND_ADAPTER

    style GDS fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style SBC_SIM fill:#f3e8ff,stroke:#7c3aed,stroke-width:2px,color:#3b0764
    style SBC fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style GROUND_FW fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style SPACE_FW fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style CAN fill:#f0ad4e,stroke:#c77c25,color:#000
    style VCAN fill:#f0ad4e,stroke:#c77c25,color:#000
    style GROUND_MODEL fill:#f7e9c1,stroke:#c77c25,color:#000
    style SPACE_MODEL fill:#f7e9c1,stroke:#c77c25,color:#000
```

The SBC box is part of the satellite simulation and runs natively inside the
E2E bench container. Renode hosts the spacecraft radio and ground-modem MCU guests.

The portable core is `small-node/app/src/services/roci_radio_link.[ch]`.
`roci_forward.c` integrates it into the radio-node app, and the ground fixture
in `small-node/tests/radio_forward` shares the same host-RPC implementation.
The spacecraft retains the ordinary heartbeat/HK/time services. The satellite
nodes are selected through the existing TOML loader and share one CAN hub.

CSP port 19 is allocated in `shared/include/bac/csp_ports.h`; the v1 wire
contract remains provisional. Port 20 is reserved for node status (#279),
19–25 are platform-service ports, and 26–31 belong to missions/users.
`ROCI_FORWARD_CLIENT_ADDRESS` defaults to the
SBC address; the simulation explicitly selects adapter address 26 so it does
not compete with the native SBC at 24. Source filtering is not authentication.
Only opaque stream chunks are exposed: CSP stays on bacBus and no CSP packet
crosses RF, following BAC-SBC-TN-002. Addresses 40–43 remain for ground-side CSP
tools, not RF routing. All existing firmware defaults remain unchanged.

CSP RPC replies use a 500 ms host timeout. An independently acknowledged host
sequence prevents lost replies from enqueueing or delivering a message twice;
60 host seconds without any valid reply fails the adapter.

The adapters stand in for the production SBC radio transport and ground modem
interface. They compress/reconstruct the TCP streams with zlib to reduce
CCSDS padding in a simulation running slower than the native SBC wall clock.
This is a lab tunnel, not the agreed flight encoding. SHA-256 checkpoints
compare the original, uncompressed stream in both directions.

## Experimental Wire Format

All multibyte integers are little-endian. Frames are at most 220 bytes:

| Offset | Size | Field |
|---|---|---|
| 0 | 2 | `RL` magic |
| 2 | 1 | Version 1 |
| 3 | 1 | DATA=1, ACK=2, HELLO=4, HELLO_ACK=8, BUSY=16 |
| 4 | 4 | Sender's boot/session ID |
| 8 | 4 | Destination session ID (zero only for HELLO) |
| 12 | 2 | Message sequence, starting at 1 |
| 14 | 1 | Zero-based fragment index |
| 15 | 1 | Fragment count |
| 16 | 2 | Total message length, 1–200 bytes |
| 18 | 1 | This fragment's length, at most 192 bytes |
| 19 | 1 | ACK/BUSY fragment index |
| 20 | 2 | ACK/BUSY message sequence |
| 22 | 2 | Reserved, zero |
| 24 | 4 | CRC-32/ISO-HDLC over bytes 0–23 followed by payload |
| 28 | variable | Payload |

HELLO, HELLO_ACK, ACK and BUSY have no DATA fields or payload. DATA can carry
an ACK or BUSY response as well. ACK confirms acceptance of a fragment; the
final ACK confirms the complete message entered the receiver's bounded queue,
not that an application executed it. BUSY does not confirm delivery.

The core uses four-message TX and RX queues, one partial reassembly buffer,
a shared 200-byte link/host maximum, no heap allocation, ordered stop-and-wait
fragments, duplicate rejection and
piggyback acknowledgements. A full receiver withholds final acceptance and
reports BUSY. A retry becomes due after 500 virtual milliseconds, with eight attempts
without acknowledgement; the next receive/transmit opportunity determines when
it is actually sent. BUSY restarts the loss retry budget, but a separate
30-second virtual message deadline bounds a permanently blocked consumer.
On exhaustion, the session fails explicitly and queued messages are not
reported as delivered.

Oversized DATA is rejected before its first fragment is acknowledged, so it
cannot occupy a queue with a message the host RPC cannot drain.

Before a connection, eight unanswered HELLO attempts end the session with
`-ENOTCONN`. They are due no sooner than 500 virtual ms apart, at the next
permitted TX opportunity; with the default 1000 ms receive window and a quick
TX this is about eight virtual seconds (not a guaranteed contact window). The
worker then stops until the node/bench is restarted. The ground modem must
therefore be listening within this initial budget. No autonomous backoff or
reconnection is provided; contact scheduling belongs with the MAC of #207.

A boot/session ID must change on each MCU restart. This fixture obtains one
from the Renode test-control peripheral, not a proposed hardware nonce source.
A peer restart fails the stream with `ECONNRESET`; restart the entire bench.
There is no automatic replay across resets. Sequence exhaustion at 65535
messages ends the session instead of aliasing delayed packets after wrap.
Malformed lengths, CRC failures, wrong sessions and out-of-order fragments
cannot advance reassembly or acknowledge delivery. CRC is not authentication.

## Build

Run from the repository root with the West/Zephyr workspace configured, as in
[BAC-FSW-SUM-001](../../../small-node/docs/BAC-FSW-SUM-001.md). Build with two
jobs to limit host load:

```sh
cmake -S small-node/tests/radio_link -B build/radio-link
cmake --build build/radio-link -j2
ctest --test-dir build/radio-link --output-on-failure -j2

west build -b native_sim/native/64 small-node/tests/radio_input_fault \
  -d build/rf-fault -o=-j2 -- -DEXTRA_ZEPHYR_MODULES="$PWD/small-node"
build/rf-fault/zephyr/zephyr.exe
# Repeat in another build directory with -DCONFIG_ROCI_RADIO_RF_EN_LATCH=y
# to verify the existing experimental post-release latch behavior too.

west build -b micromod_stm32f405 small-node/app \
  -d build/radio-forward -o=-j2 -- \
  -DBOARD_ROOT="$PWD/small-node" -DEXTRA_ZEPHYR_MODULES="$PWD/small-node" \
  '-DOVERLAY_CONFIG=radio_node.conf;slot_mcu1.conf;radio_lr2021.conf;radio_forward.conf;../tests/radio_forward/space.conf' \
  -DDTC_OVERLAY_FILE="$PWD/small-node/tests/lr2021_compile/board.overlay"

west build -b micromod_stm32f405 small-node/tests/radio_forward \
  -d build/ground -o=-j2 -- \
  -DBOARD_ROOT="$PWD/small-node" -DEXTRA_ZEPHYR_MODULES="$PWD/small-node" \
  -DOVERLAY_CONFIG=ground.conf \
  -DDTC_OVERLAY_FILE="$PWD/small-node/tests/radio_forward/ground.overlay"

# Non-Renode entropy path, COMPILE ONLY: this pinout is not a hardware BSP.
west build -b micromod_stm32f405 small-node/app \
  -d build/radio-forward-csprng -o=-j2 -- \
  -DBOARD_ROOT="$PWD/small-node" -DEXTRA_ZEPHYR_MODULES="$PWD/small-node" \
  '-DOVERLAY_CONFIG=radio_node.conf;slot_mcu1.conf;radio_lr2021.conf;radio_forward.conf;../tests/radio_forward/csprng.conf' \
  -DDTC_OVERLAY_FILE="$PWD/small-node/tests/radio_forward/csprng.overlay"

cmake -S tests/e2e/radio -B build/forward-adapter
cmake --build build/forward-adapter -j2
```

For the worker scheduling regression with a fake slow radio:

```sh
west build -b native_sim/native/64 small-node/tests/radio_forward_runtime \
  -d build/forward-runtime -o=-j2 -- -DEXTRA_ZEPHYR_MODULES="$PWD/small-node"
build/forward-runtime/zephyr/zephyr.exe
```

The ground image is a test fixture only. `space.conf` supplies test settings for
the normal app; its name does not select a different application. The synthetic
40 ms slots and session registers require the Renode model. Hardware needs its
own verified devicetree, CSPRNG and link scheduling/airtime validation. Outside
the synthetic slots, `ROCI_FORWARD_RX_WINDOW_MS` defaults to 1000 ms; tune it to
the selected profile's airtime and margin. RX always follows a TX attempt, even
if that attempt outlasts the retry timer. A flight MAC and profile-derived
RX/retry timing remain with #207.

Build the native SBC with libcsp and its dictionary using the commands in the
[E2E README](../README.md); these are not rebuilt by the runner. Initialize the
F Prime submodule before building the GDS image.

The portable sanitizer test needs Linux, CMake, CTest, a C compiler and Ninja
or Make. It runs CTest under `setarch -R`, matching `scripts/coverage.sh`, to
avoid older ASan/ASLR failures. Missing tools or containers that forbid this
personality change produce an explicit skip, not a sanitizer pass.

## Run and test

```sh
sudo modprobe vcan
# Match E2E_BASE_IMAGE to the mounted native executable's libc when building.
docker compose -p bac-radio -f tests/e2e/compose.radio.yml build
E2E_SECONDS=900 docker compose -p bac-radio -f tests/e2e/compose.radio.yml up -d

# Browser: http://localhost:5000
python3 tests/e2e/radio/smoke.py

docker compose -p bac-radio -f tests/e2e/compose.radio.yml logs -f satellite
# After the timed protocol checks finish:
docker compose -p bac-radio -f tests/e2e/compose.radio.yml down
```

Only the GDS web port is published, on host loopback. Set `E2E_GUI_PORT=5001`
and pass `--url http://127.0.0.1:5001` to the smoke test to use a different port.
Choose a sufficiently long host duration for three simulated publication periods
and the GDS smoke test; 900 seconds is a starting point, not a runtime guarantee.
Timed runs record independent Renode observation checkpoints and invoke the same
per-node CAN/SBC checker as the satellite runner; a short or failed run fails.
As in the satellite runner, the end checkpoint waits until every running machine has
logged `Machine paused.` after the `pause`, for at most `E2E_STATE_TIMEOUT` seconds
(10 by default), and the monitor writes the checkpoints to `checkpoints.txt` in the run
directory.

`tests/e2e/scenarios/radio-gds.toml` selects MCU1. Add EPS or MCU2 tables from
the seven CAN-only presets, each with a distinct ELF. `radio-gds-all.toml`
provides SBC + EPS + radio MCU1 + MCU2, with a separate ground modem. To move the radio to MCU2,
build with `slot_mcu2.conf`, select `[nodes.mcu2]`, set `radio.slot = "mcu2"`
and pass `--slot mcu2` to the smoke test. Only one spacecraft radio is currently
supported per scenario, plus its separate ground modem. Firmware addresses are
expectations, not rewritten by the TOML loader.

For open-ended interaction, replace `--seconds` with `--interactive`:

```sh
docker compose -p bac-radio -f tests/e2e/compose.radio.yml run --rm satellite \
  tests/e2e/run.sh --scenario tests/e2e/scenarios/radio-gds.toml \
  --interactive --out build/runs/radio
```

Each run gets a fresh directory under `build/runs/radio`; `latest` points to it.
The output path must not contain the word exception in any letter case
(Exception, EXCEPTION): Renode echoes it into `renode.txt` with the scenario
include, where the error watcher looks for it.
Read `ground-uart.txt`, `mcu1-uart.txt` (or `mcu2-uart.txt`), `packets.txt`,
`candump.txt`, `bac-sbc.txt` and the two adapter status/checkpoint files.
GDS files/logs are under `build/runs/radio/gds`. SIGINT/SIGTERM terminates child
process groups, including adapters, and returns a signal exit status. Log error
monitoring reads newly appended bytes, including markers split across reads,
and resets its position if a log is truncated or replaced. Simulator
exceptions, a terminal link error or an unexpected child exit fail the run.

The smoke test requires a new execution event back through GDS for each command,
not just an HTTP submission response:

- A unique `CdhCore.cmdDisp.CMD_NO_OP_STRING`.
- `BacSbc.camCapture.SET_AUTO_CAPTURE 0`, without taking a picture.
- `BacSbc.cspBridge.RESET_COUNTERS`.
- Another unique NO-OP after an injected dropped TX (DATA, ACK or BUSY).

It also requires decoded telemetry, bidirectional model RX, fragmentation,
matching byte-stream SHA-256 checkpoints and no fatal firmware error.
`smoke-result.json` retains the results. The comparison covers common recorded
prefixes, not a claim that every queued byte had drained when the test ended.
The command timeout defaults to 240 host seconds per command.

Optional manual loss injection while running:

```sh
printf '%s\n' '{"action":"drop","endpoint":"ground"}' \
  > build/runs/radio/latest/control.tmp
mv build/runs/radio/latest/control.tmp build/runs/radio/latest/control.json
```

The portable native cases run through `tests/e2e/unit/test_radio_link.py` on
Linux. Additional scenario and lifecycle regressions cover the radio selection,
artifact isolation, SIGINT/SIGTERM cleanup and simulator failures.

## Host RPC contract (provisional v1)

One configured client polls CSP port 19. Both endpoints share
`roci_forward_rpc.[ch]`. All multibyte values are little-endian:

| Message | Fields |
|---|---|
| Request | sequence u16, received-ACK u16, length u8, 0–200 payload bytes |
| Reply | accepted sequence u16, outgoing sequence u16, length u8, signed errno i16, 0–200 bytes |

A new nonempty request has the next sequence, starting at 1. Repeating it after
a lost reply does not enqueue it twice. A full TX queue leaves the accepted
sequence unchanged: the client retains and retries the chunk. Empty polls do
not enqueue. A reply's uplink chunk remains pending until the client explicitly
acknowledges that sequence; duplicate polls do not consume another chunk.
Invalid lengths return no response. Payload sequence zero, out-of-order
requests and future receive acknowledgements return an error without changing
the queued message/acknowledgement state. Terminal link failures return an error
too. The host adapter ignores stale replies and rejects impossible future or wrapped
acceptance/delivery sequences before acknowledging or delivering bytes. Sequences never wrap: restart both endpoints before exhaustion.

Accepted means enqueued locally. RF delivery is separately counted when the
peer acknowledges its queue acceptance; neither is application execution.
A terminal link failure remains visible to the CSP client and local status;
heartbeat/HK continue and no queued command is automatically replayed.
CSP/UART adapter retries also stop after 60 host seconds without a valid reply.

## Limits

The model's existing 100 ms TX default is preserved. This harness explicitly
selects a synthetic 5 ms TX delay and alternating 40 ms transmit slots aligned
by a Renode shared-clock test register; neither
is calculated from a LoRa profile or a flight MAC. Airtime/profile integration
remains coordinated with #207. No physical RF performance is represented.

A native F Prime radio transport component, ground hardware interface, authentication,
cease-emission policy, automatic session recovery and hardware validation
remain separate. The default radio preset has no EPS; it can be added through TOML. Photo
capture and file-downlink validation remain separate.

Per-second `FORWARD_STATS` lines are emitted with `printk` only when
`BAC_BENCH_IMAGE` is enabled. Other app builds use the forwarder's debug logger,
so ordinary firmware does not print those lines every second.
