# BAC-FSW-SUM-002 – Radio Node Build and Simulation Guide

**Document ID:** BAC-FSW-SUM-002
**Version:** 0.5.2 (Draft)
**Date:** 2026-12-18
**Status:** Draft – Ebyte devkit bench exchange demonstrated; BAC carrier validation pending
**License:** CC BY-SA 4.0

---

**Target:** MicroMod STM32F405 processor model, Zephyr v3.7.1, the
`small-node/` workspace of Rocinante (Roci), the BAC flight software.

## 1. What This Covers

The default profile for issue #172 starts a radio-node runtime without requiring
a connected radio. CSP heartbeat and the existing 64-byte housekeeping
responder/publisher run over CAN; the radio reports **unavailable**.

An opt-in LR2021 backend connects `roci_radio` to the Zephyr 3.7.1 LoRa API,
using the pinned Semtech command library and Zephyr SPI/GPIO. Sections 3.2 and
5.1 describe its configuration and supported operations. Physical Ebyte devkit exchange has been demonstrated (section 8); BAC carrier
bring-up remains pending; the default radio profile stays backend-free.

## 2. Prerequisites

Use the initialized Zephyr/west workspace described in sections 2 and 3 of the
[EPS build and bring-up guide](BAC-FSW-SUM-001.md). No EPS board or flashing
probe is needed for simulation. ARM builds require the Zephyr ARM toolchain;
native builds require the host compiler and native-simulation dependencies.

For CAN integration, use Renode with SocketCAN support on Linux, the `vcan`
kernel module, `can-utils`, and a native F Prime build with
`BAC_ENABLE_NATIVE_LIBCSP=ON`. See the [Renode overview](../renode/README.md)
and [E2E prerequisites](../../tests/e2e/README.md#prerequisites).

## 3. Build the Firmware

### 3.1 Default Backend-Free Profile

From the repository root, in the initialized Zephyr/west environment:

```sh
west build -b micromod_stm32f405 small-node/app -d build-radio -- \
  -DBOARD_ROOT="$PWD/small-node" \
  -DEXTRA_CONF_FILE="radio_node.conf;slot_mcu1.conf"
```

In Dev Kit v1 the radio is one of the MCU slots, fitted with the LR2021
function board, rather than a node alongside MCU1 and MCU2. It has no address
of its own: `radio_node.conf` holds the radio features, and a slot overlay
sets the address allocated to that slot in `shared/include/bac/node_ids.h`,
**8** with `slot_mcu1.conf` and **9** with `slot_mcu2.conf`. The SBC is at
**24**. Do not run two images for the same slot on one CAN bus. Override the
address or peer for an isolated bench if needed. The CI build matrix builds
the radio in the MCU1 slot.

### 3.2 Optional LR2021 Backend

Layer `radio_lr2021.conf` on `radio_node.conf` and the selected slot overlay.
Provide a `lora0` alias to a `bac,lr2021` SPI child in a verified board overlay.
The binding requires reset/BUSY/IRQ pins, radio IRQ DIO, TCXO parameters,
frequency limits, PA fields, power/ramp and RF-switch DIO/state pairs. It does
not invent an Ebyte RF-switch mapping. TCXO 3.0 V is enumeration 6 and the
reported 5 ms startup is 5000 microseconds; the HAL converts to 32 MHz ticks.
The current air-interface defaults are placeholders; the shared firmware and
ground-modem profile is tracked in #207.

The [compile fixture](../tests/lr2021_compile/board.overlay) uses arbitrary
GPIO/PA values **only for compilation and synthetic model validation**. It is
not a carrier overlay and must not be flashed. There is no validated Ebyte
hardware configuration yet. The normal radio profile stays backend-free.

```sh
west build -b micromod_stm32f405 small-node/app -d build/radio-lr2021 -- \
  -DEXTRA_ZEPHYR_MODULES="$PWD/small-node" \
  -DEXTRA_CONF_FILE="radio_node.conf;slot_mcu1.conf;radio_lr2021.conf" \
  -DDTC_OVERLAY_FILE="$PWD/small-node/tests/lr2021_compile/board.overlay"
```

CI compiles this fixture separately from the normal radio image. U5 driver
build/board validation remains a follow-up; no MCU-specific registers are used
in the new driver. Carrier expander/RTC/FRAM support follows #193.

## 4. Startup and Operating Limits

Expected console output for the default backend-free profile includes:

```text
Radio node starting, CSP address 8, peer 24
Radio unavailable (-19); RF_EN=-19, TX disabled
Radio node bus services started
Heartbeat TX started
HK server started on port 11
HK publish started
```

Thread startup messages may appear in a different order, and the address
reads 9 in the MCU2 slot. `-19` is `-ENODEV`:
the default configuration has neither a radio backend nor RF_EN input wiring.
CSP initialization failures remain fatal; an unavailable radio is non-fatal.
With the optional backend enabled and successfully initialized, startup instead
reports the backend ready. Readiness does not itself grant TX permission.

Heartbeat/HK describe bus-node liveness, not radio readiness. This image has no
sensors: the HK sensor fields are 0 and `sensor_stale` is 0x1F; no radio status
bits or new wire format have been added. Radio status is currently exposed by
the console and `roci_radio_get_status()` only. There is no RF beacon, command
forwarding or CCSDS/GDS radio transport yet.

## 5. Radio Interface and Inhibit

`app/src/services/roci_radio.h` defines initialization, send, receive and status.
In the default backend-free profile, valid receives return `-ENODEV` without
touching the buffer; sends never succeed, even if RF_EN is high. The optional
backend implements synchronous TX/RX through the Zephyr LoRa API.

The optional `rf-en-gpios` property under `zephyr,user` names the RF_EN input.
The service configures it **as an input only**, reads the logical level on
every permission/status check and never drives the line. No verified physical
expander pin assignment is included in the driver configuration. It must not be
declared as a `gpio-leds` consumer, which could drive it if the LED driver were enabled.

| RF_EN input | Permission check | Send result with no backend |
|---|---|---|
| Missing or not ready | `-ENODEV` | `-ENODEV` |
| Read fails | Original negative error | Same error |
| Low | `-EACCES` | `-EACCES` |
| High | 0 | `-ENODEV` |

Status has `available=false` and `tx_allowed=false` in the backend-free profile.
The permission check is a precondition, not proof that transmission is possible.
GPIO reads may use I2C, so call these APIs from thread context after init.
On a real board the input must have a defined physical bias. Standalone bench
output control is deferred to the carrier integration; flight RF_EN belongs
to the EPS. [Issue #192](https://codeberg.org/buildacubesat-project/bac-software/issues/192)
tracks EPS output control and the 45-minute inhibit counted from deployment-switch
release, not boot time. The radio service does not implement that timer.

### 5.1 LR2021 Operations and TX Guard

- Synchronous configuration, TX and RX; SF7–12, 125/250/500 kHz, CR4/5–4/8,
  explicit header, CRC, public/private syncword and normal/inverted IQ.
- Reset, mandatory LR2021 PRAM upload, TCXO setup, calibration, explicit PA and
  RF-switch setup. No sleep operation, so no unpatched wake path is exposed.
- Per-device state, non-reentrant operation gate, bounded BUSY polling and
  software TX/RX deadlines. GPIO IRQ only wakes the waiting thread; SPI and
  expander accesses never run in interrupt context.
- FIFO transfer, packet length, CRC/header failure, RSSI/SNR and standby recovery.
  If the standby command fails, reset is asserted and the backend becomes
  unavailable. `roci_radio_recover()` provides one explicit reset/PRAM reload
  attempt per call, preserving the TX guard. A failed attempt keeps reset
  asserted; a successful one discards the cached profile, which the next service
  operation reapplies. No background retries or SBC recovery command are added.
  A device that failed its initial Zephyr initialization still requires reboot.
  No successful TX/RX is fabricated.
- Async TX/RX and continuous-wave TX explicitly return `-ENOTSUP`. SF6 is not
  implemented. One explicit module-validated PA/power point is supported; a
  different requested TX power returns `-ENOTSUP`, pending the Ebyte PA table.

The `roci_radio` service configures `zephyr,user` / `rf-en-gpios` as an input.
By default, low, missing, unreadable or unready input never permits TX. It attaches its
permission callback to the LR2021 driver; without an attached callback all TX
is denied. Direct `lora_send()` therefore uses the same guard as service calls.
Alternative API TX entry points are explicitly unsupported.

These live checks are an interim implementation, not the final RF_EN policy.
The agreed direction in #192/#197 is for the radio node to latch its own enable
once it observes RF_EN released, so a later EPS reset cannot silence the radio
for another 45 minutes. The experimental `CONFIG_ROCI_RADIO_RF_EN_LATCH` option implements a RAM-only
release latch in the service permission path used by that callback. It defaults
to `n` and Kconfig only allows it with `BAC_BENCH_IMAGE` or `ZTEST`. The
simulation-only smoke images set `BAC_BENCH_IMAGE`; operational profiles do not.
Before the first observed high input it denies TX on low/missing/unreadable
RF_EN. Once released it permits TX despite later RF_EN lows or read errors,
including during an EPS reset. It survives LR2021 recovery and clears on radio
MCU reset; it has no persistent storage or software-clear command. Reading status
can also observe the release and change permission. Sampling occurs only on
permission checks and status reads: there is no GPIO edge interrupt, periodic
sampler or debounce. A single high sample latches; a short high between samples
can be missed. An EPS reset reads low through the EPS pull-down and leaves an
already-set latch intact; before release, low still denies TX. Local status reports both live `rf_en` and
`rf_en_latched`, so a low live input need not mean permission is denied.

Keep this option disabled in operational firmware until the separate
cease-emission command and reset-persistence decisions in #226 are implemented.
With the option enabled, lowering RF_EN no longer aborts an active TX after the
latch releases. The final operational policy remains open in #208/#226.

With the default live policy, the driver rechecks permission immediately before TX and at most every 10 ms
between blocking I/O operations while waiting. Losing permission requests
standby and returns `-ECANCELED`; failure to stop by command asserts reset.
This is a polling interval, **not a measured hardware abort-time guarantee**:
GPIO expander latency, SPI and scheduling add to it. BUSY waits are capped at
100 ms. Flight hardware inhibition and its timing still require bench validation.

The service preserves CAN heartbeat/HK when initialization fails. Local status
includes availability, live RF permission, successful TX/RX counts, backend
errors, empty RX windows (`rx_timeouts`) and last RX RSSI/SNR. Empty RX windows
leave `errors` and `last_error` unchanged; configuration failures and TX timeouts
remain errors. Status snapshots remain readable during an active operation.
Overlapping TX/RX/recovery calls return `-EBUSY`; callers schedule retries after
finite RX windows. `K_FOREVER` is rejected by a configured backend, and no queue
or RX preemption is introduced. An RX staging buffer preserves the caller's data
on failure. These fields do not change the on-wire HK structure or F Prime
dictionary.

The driver checks Stat2 reset information before configuration and TX/RX and
at command completion. Initialization/recovery clears the reset indication only
after PRAM and device setup complete. An unexpected reset invalidates the cached
state, holds the device in reset and requires explicit recovery; simply replaying
a modem profile is insufficient because PRAM may have been lost.

Configuration reuse is experimental and bench-only. The maximum age is
`CONFIG_ROCI_LR2021_CONFIG_CACHE_MAX_AGE_MS` (bench default 1000 ms, 0 disables
reuse). Operational images force 0 and run PLL/AAF plus front-end calibration
at every service configuration. A matching bench profile can skip those commands
until expiry, while still checking reset status and restoring RX payload length.
Expiry, changed settings and recovery require full configuration again. The time
limit is a software test bound, not evidence that calibration remains valid over
an orbital temperature swing; thermal characterization is still needed before
operational caching. Air-profile choices remain with #207.

LR2021 RX BUSY/SPI failures return `-EIO`, including when a BUSY timeout clears
during cleanup. Normal empty receive windows retain `-ETIMEDOUT`/`-EAGAIN`.
Cleanup errors take precedence over an otherwise empty RX window, and failed
transport state is made unavailable until explicit recovery.

## 6. Native Verification

### 6.1 Backend-Free Service and Runtime

The small-node coverage script discovers `tests/radio` automatically. Its
default overlay uses an emulated RF_EN input. A second test configuration
checks the absence of wiring:

```sh
west build -b native_sim/native/64 small-node/tests/radio -d build-radio-test
build-radio-test/zephyr/zephyr.exe
west build -b native_sim/native/64 small-node/tests/radio \
  -d build-radio-test-missing -- -DDTC_OVERLAY_FILE=no_rf_en.overlay
build-radio-test-missing/zephyr/zephyr.exe

# Regression: enabling the LED driver must not turn RF_EN into an output.
west build -b native_sim/native/64 small-node/tests/radio \
  -d build-radio-test-led -- -DCONFIG_LED=y -DCONFIG_LED_GPIO=y
build-radio-test-led/zephyr/zephyr.exe
```

These tests cover the service boundary, not an LR2021 driver or LoRa medium.
They check denied permission without a usable input, live high-to-low changes,
absence of fabricated RX data (including buffers larger than 255 bytes),
input-only configuration with or without the LED driver, and the fact that
RF_EN high cannot make the missing backend available.

To boot the complete runtime without a MicroMod or a radio:

```sh
west build -b native_sim/native/64 small-node/app -d build-radio-native -- \
  -DEXTRA_CONF_FILE="radio_node.conf;slot_mcu1.conf" -DCONFIG_PICOLIBC=y
build-radio-native/zephyr/zephyr.exe -stop_at=2
```

This uses the native simulated CAN controller and verifies startup, not
delivery to a separate SBC. These commands are verification procedures;
run-specific results and logs belong in the PR review record.

### 6.2 Optional LoRa Backend Service

The `radio_backend` native suite uses a fake standard LoRa device to verify
service wiring, denied
TX, successful TX/RX, counters, configuration/timeout errors, large caller RX
buffers, finite RX windows, overlapping calls and status reads from another
thread during RX. It does not emulate RF or Semtech commands.

Run it from the initialized west workspace:

```sh
west build -b native_sim/native/64 small-node/tests/radio_backend \
  -d build/radio-backend -- -DEXTRA_ZEPHYR_MODULES="$PWD/small-node"
build/radio-backend/zephyr/zephyr.exe
```

CI compiles the ARM LR2021 fixture from section 3.2 and both smoke endpoints
with the default live policy and the opt-in latch.
The endpoint-2 job also runs the paired smoke and corruption control when the
runner is Linux with Renode installed; otherwise execution is explicitly skipped.
Compilation alone does not establish LR2021 command execution coverage.

## 7. Renode Verification

### 7.1 LR2021 Driver Smoke Test

Renode 1.16.1 and the Zephyr workspace are required. From the repository root,
build the two **simulation-only** test images; never flash them on hardware:

```sh
for endpoint in 1 2; do
  west build -b micromod_stm32f405 small-node/tests/lr2021_smoke \
    -d "build/radio-lr2021-smoke/$endpoint" -o=-j2 -- \
    -DEXTRA_ZEPHYR_MODULES="$PWD/small-node" \
    -DBOARD_ROOT="$PWD/small-node" \
    -DDTC_OVERLAY_FILE="$PWD/small-node/tests/lr2021_compile/board.overlay" \
    -DENDPOINT="$endpoint"
done
python3 small-node/renode/tools/run-lr2021-smoke.py
```

The runner uses `renode` on `PATH`; `--renode /path/to/renode` overrides it.
The standard MicroMod platform uses Renode's STM32F4 description and may download
its SVD on first use. `--platform /path/to/platform.repl` allows an offline
platform override. `--build-root` selects another directory containing `1/` and
`2/` build trees, and `--timeout` adjusts the 120-second wall-clock limit.

The [scenario](../renode/scripts/lr2021-smoke.resc) loads the
[node 1](../renode/platforms/lr2021-smoke-1.repl) and
[node 2](../renode/platforms/lr2021-smoke-2.repl) wiring descriptions and the
[LR2021 command-subset model](../renode/peripherals/Lr2021Subset.cs).
Test firmware calls the actual `roci_radio` service, Zephyr LoRa API, BAC driver,
pinned Semtech library and Zephyr SPI/GPIO. It does not replace the LoRa API
with a fake device as the native service tests do.

The runner requires all 80 guest checks to pass, including two-way byte-exact
packet exchange, denied TX without a guard/with RF_EN low, unsupported API/power
rejection, RX timeout/buffer preservation, mid-TX RF_EN abort, stuck BUSY and
unavailable-backend handling, cached/changed configuration, failed explicit
recovery, reset/PRAM reload after the fault clears, cache invalidation and
subsequent service TX. Additional checks cover cache expiry, actual RX payload
length, unexpected reset detection before TX, and RX BUSY error accounting.
The model also starts with a reset-time oscillator error and injects a synthetic
`0x8000` calibration error. Checks require correct two-status-byte SPI response
decoding, capture before reset, and retention across explicit recovery. This
fault injection is a protocol test, not a physical calibration model.
Unexpected SPI commands also fail the guest checks. Missing checks, guest failures or simulator errors
produce a nonzero exit. To verify the optional latch, build into a separate
`build/radio-lr2021-smoke-latch` root using the same commands plus
`-DCONFIG_ROCI_RADIO_RF_EN_LATCH=y`, then pass that root with `--build-root` and add `--rf-en-latch` to the runner.
The same 80 checks expect TX to continue across the RF_EN drop in that variant,
and keep RF_EN low across peripheral recovery to verify that it preserves the
latch. The runner verifies that the firmware policy matches its selected mode. Each new MCU boot
starts with RF_EN low and must deny TX before release. As a negative control, this command **must fail** its
payload assertions:

```sh
python3 small-node/renode/tools/run-lr2021-smoke.py --corrupt
```

Each run retains `node1.log`, `node2.log`, `renode.log`, `packets.log` and the
generated entry script under `build/radio-lr2021-smoke/run-*/`. Packet traces
show payload hex and synthetic TX/RX/abort events. The test-only MMIO control
peripheral exposes diagnostics and fault injection; packets travel through SPI.
There is no interactive UART shell in this test firmware.

This is a limited driver smoke test, not a complete LR2021 emulator or RF
simulation. PRAM/calibration/PA/TCXO/RF-switch setup commands receive synthetic
acknowledgements; those operations are not physically simulated or validated.
RSSI/SNR are synthetic. TX uses a fixed 100 ms delay, and continuous RX gets a
synthetic 60-second ceiling. There is no LoRa airtime, interference, collision,
range or propagation model, and the two guests exchange packets directly.
No CAN, SBC, ground modem or GDS participates in this test.

### 7.2 Radio forwarding and GDS E2E

Rocinante's optional forwarding service runs inside the normal radio-node app,
not a replacement spacecraft test application. Append `radio_forward.conf`
after `radio_node.conf`, the slot overlay and `radio_lr2021.conf` to build it.
It starts after the radio and CAN services; an unavailable backend or session
source leaves heartbeat and housekeeping running without enabling forwarding.
The setting defaults off. The operational RF_EN latch remains disabled; this
change does not implement the cease-emission policy from #226.

The stream service uses allocated CSP port 19, with a provisional v1 format,
and only accepts the configured `ROCI_FORWARD_CLIENT_ADDRESS` (normally the
SBC). That check is not authentication. It carries opaque chunks, not an
arbitrary CSP routing tunnel. Four-message TX/RX queues, fragmentation, CRC,
ACKs, bounded retries, duplicate rejection and backpressure are implemented in
`roci_radio_link`; ACK means acceptance into the receiver queue, not command
execution. A backend that becomes unavailable terminates the forwarding worker
and marks its session `-ENODEV`; it does not spin, acknowledge queued data as
delivered, or automatically replay it after recovery. The CSP client and node
services stay alive. Driver recovery alone does not restart this failed session;
an explicit node restart is required. `roci_forward_start()` retains its
`started` state after the worker stops and returns `-EALREADY` on another start
attempt. Session restart support remains a follow-up pending the recalibration
and reconnection policy.
`roci_forward_get_status()` exposes queue depth, delivery/retry/error
counters locally; this does not extend the on-wire housekeeping packet.

The link and host RPC share a 200-byte message limit; an oversized peer message
is refused before acknowledging its first fragment. Hardware forwarding requires
`CSPRNG_ENABLED` at build time: enable the entropy device in devicetree
and its driver, or use the bench-only Renode session source. CI compiles both
paths. The CSPRNG compile fixture uses `tests/radio_forward/csprng.overlay` and
`csprng.conf`; its synthetic pinout is not a verified hardware BSP.
Hardware session IDs use the CSPRNG and reject zero or an unavailable source;
32-bit random IDs have a residual collision probability and do not provide
anti-replay security. Eight unanswered HELLO attempts terminate the initial handshake with `-ENOTCONN`
(about 8 virtual seconds with the default receive window and a quick TX; timing
depends on TX opportunities). A late ground modem will require a node/bench
restart. There is no automatic reconnection or replay; contact scheduling and
backoff stay with #207. Session or sequence exhaustion requires an explicit
node restart; pending commands are not automatically replayed. Finite RX windows
leave status readable and give each TX attempt a receive turn before retrying,
even when transmission takes longer than the retry timer. The non-Renode window
is configured by `ROCI_FORWARD_RX_WINDOW_MS` (default 1000 ms); match it to the
selected profile's airtime and margin. The synthetic slot scheduler chooses its
own window. `small-node/tests/radio_forward_runtime` checks the real worker with
a fake 600 ms TX and a configured receive window. A validated flight MAC/duty-cycle policy remains
future work. The bench-only `ROCI_FORWARD_RENODE_SLOTS` option replaces the
session source and schedule with synthetic test-control registers; never flash
that image or the compile-test pinout on hardware.

See the [radio E2E guide](../../tests/e2e/radio/README.md) for build commands,
the provisional packet contract, failure semantics, logs and the diagram.
It connects GDS through a simulated ground modem and LR2021 pair to the actual
radio-node app, CAN and native SBC. The existing multi-node runner chooses the
satellite nodes through TOML. TCP/UART/CSP stream adapters and zlib compression
are explicit test fixtures; a native F Prime radio transport, physical ground
modem, authentication, photo/file transfer and profile-derived airtime (#207)
are not provided by this integration.

### 7.3 Native F Prime over CAN

`renode/scripts/radio-socketcan.resc` boots the ARM firmware on the existing
MicroMod model and bridges CAN to Linux SocketCAN. After building `build-radio`
as above, run from `small-node/`:

```sh
sudo ./renode/tools/setup-vcan.sh
renode --console --disable-xwt --plain \
  -e 'include @renode/scripts/radio-socketcan.resc' -e 'start'
```

The script defaults to `../build-radio/zephyr/zephyr.elf`, `vcan0` and UART TCP
port `3461`. For another build, interface or console port, set the variables
before including it, for example:

```sh
renode --console --disable-xwt --plain \
  -e 'set bin @/absolute/path/to/zephyr.elf' \
  -e 'set vcan "vcan1"' -e 'set uart_port 3462' \
  -e 'include @renode/scripts/radio-socketcan.resc' -e 'start'
```

The selected vCAN interface must already exist. In another terminal, from the
repository root, run a native F Prime deployment built with
`BAC_ENABLE_NATIVE_LIBCSP=ON` (not stub mode):

```sh
large-node/fprime/build-artifacts/Linux/BacSbc/bin/BacSbc -c vcan0
```

To connect to a separately running GDS IP server, append
`-a 127.0.0.1 -p 50000`, adjusting the address and port as needed. All processes
must share the same network namespace. In the MCU1 slot the firmware appears
in the existing `BacSbc.cspBridge.mcu1HbCount` and `mcu1Hk` channels, and
`aliveNodes` bit 8 (`0x100`) shows node 8 alive. In the MCU2 slot it appears
in `mcu2HbCount` and `mcu2Hk`, with bit 9 (`0x200`). Do not run another image
for the same slot on this bus. `candump vcan0` shows CAN traffic and
`nc localhost 3461` reads UART.

Check that F Prime receives heartbeats and 64-byte HK packets and that the
heartbeat count and HK sequence of the slot advance. The sensor fields are 0 and
`sensorStale` is 0x1F. This is a manual CAN/CSP integration entry point, not
an automated E2E assertion suite or a LoRa/RF simulation. The existing
`tests/e2e/run.sh` and checker remain EPS-specific. When launching Renode from
a non-interactive supervisor, keep its stdin open; EOF can stop the emulation.
Renode may run slower than wall clock, while native F Prime uses host time.
This can trigger `NODE_LOST` / `NODE_RECOVERED` events even when simulated
heartbeat sequences are continuous; this setup does not validate real-time
liveness deadlines.

## 8. Hardware Limitations and Follow-Up

Two Ebyte E80-400MBL-02 devkits (STM32F103 + LR2021) demonstrated bidirectional
RF delivery and 193/200-byte message fragmentation using the actual radio
service/driver/link core through temporary USB bench adapters. A native SBC/GDS
command executed and its event returned over physical LoRa, with 73 telemetry
samples decoded. This experiment used a replacement USB CSP/RPC boundary, not
the full flight radio-node application or physical CAN. The report is on
[#172](https://codeberg.org/buildacubesat-project/bac-software/issues/172).
The Ebyte BSP, USB adapters and test-only timing remain separate local fixtures.

Hardware exposed two driver fixes: the read-response phase has Stat1 and Stat2
before payload, and reset-time oscillator history must be cleared before TCXO
setup while keeping subsequent errors fatal. The Renode subset follows that
response framing and exercises reset-error clearing.

Live-session periodic recalibration also failed with `0x8000`, Semtech's
`SRC_TOLERANCE_CALIB` error. A controlled bench run calibrated both peers while
disarmed and stopped RF after 45 seconds, before its 60-second bench cache
expired. This is not a flight policy or thermal qualification. Operational
calibration reuse remains disabled; safe recalibration windows, temperature
validity and sustained operation still need a separately agreed design. This
change neither extends cache ages nor suppresses runtime calibration faults.

`roci_lr2021_get_fault()` copies a local first-fatal snapshot captured before
hardware reset: error-register value/read result, transport errno, last IRQ and
command/reset status, and a bounded history of eight opcodes. `count == 0`
means no captured fault. Reads do not access SPI or wait for RX/TX. The snapshot
survives explicit recovery and is replaced by the first fault of the next
attempt; a failed register read is distinct from a successfully read zero.
No on-wire housekeeping or packet layout changes. Fault capture does not add
background retries or a flight FDIR/reconnection policy.

BAC carrier pin/power/expander support, module-specific RF/PA settings,
physical CAN integration, timeout recovery and inhibit/abort validation on the
carrier remain open. The function-board requirements are tracked in #307;
operational RF_EN latch/cease-emission stays with #208/#226, and air-interface
profiles with #207. STM32U5 coverage is a follow-up. This work does not close
#172 or #208.

The pinned Semtech dependency and its original Clear BSD licence are documented
in [third-party/semtech](../../third-party/semtech/README.md). New BAC driver/HAL
code is Apache-2.0. This is not an upstream Zephyr driver submission.

The minimal Renode smoke test in section 7.1 derives from the #173 experiment;
run-specific results belong in the PR review record. Its synthetic command
acceptance and packet exchange cannot establish physical module compatibility.
The optional ground-modem/E2E integration is described in section 7.2.
The CAN-only entry point in section 7.3 is independent of the driver smoke test.

The MicroMod STM32F405 HSE is confirmed at **12 MHz** and the processor board
target was corrected in [PR #191](https://codeberg.org/buildacubesat-project/bac-software/pulls/191).
It uses PLL M=6, N=168, P=2 and Q=7 for 168 MHz SYSCLK and 48 MHz USB.
Real carrier bring-up still needs CAN mux/transceiver control and the
function-board reset/BUSY/IRQ routing. This guide does not claim new-carrier
bench validation. Renode radio modeling is discussed separately in issue #173.

## 9. Related Documents

| Document | Description |
|----------|-------------|
| [BAC-FSW-SDD-001](BAC-FSW-SDD-001.md) | Flight software architecture |
| [BAC-FSW-SUM-001](BAC-FSW-SUM-001.md) | EPS build, flash and bring-up; shared workspace setup |
| [BAC-FSW-QA-001](BAC-FSW-QA-001.md) | Code quality and static analysis |
| [Renode MCU Simulation](../renode/README.md) | Processor models, CAN model and simulation tools |
| [EPS E2E validation](../../tests/e2e/README.md) | Existing EPS-specific automated protocol checks |
| [Semtech dependency](../../third-party/semtech/README.md) | Pinned revision, original licence, checksums and update procedure |

## Appendix A – Revision History

| Version | Date | Changes |
|---------|------|---------|
| 0.1.0 | 2026-10-28 | Initial draft: radio-node foundation build, inhibit behavior, native verification and manual Renode/F Prime CAN integration (#172). |
| 0.2.0 | 2026-11-03 | Confirmed document ID; MCU1-slot framing; safe RF_EN input property; large RX buffers and LED-driver regression; confirmed 12 MHz HSE (#191); EPS inhibit ownership (#192). |
| 0.3.0 | 2026-11-03 | Address from the slot overlay, `slot_mcu1.conf` (8) or `slot_mcu2.conf` (9), after the MCU band move (#160): build commands, console line, channels and `aliveNodes` bits. |
| 0.4.0 | 2026-11-06 | Integrated optional LR2021 backend configuration, supported operations, live TX guard, native backend tests, a reproducible Renode driver smoke test and hardware/model limitations into this guide. |
| 0.4.1 | 2026-11-09 | Clarified interim live RF_EN checks, the enable-latch follow-up (#208) and placeholder air-interface defaults (#207). |
| 0.4.2 | 2026-11-16 | #208: readable status during RX, finite receive windows, separate RX timeout counts, configuration caching, explicit recovery, pinned-vendor checksum hook and smoke image CI coverage; optional RAM-only RF_EN latch defaults off, with operational enablement and cease-emission remaining separate. |
| 0.4.3 | 2026-11-17 | #248 review: enforce latch bench/test gating, detect chip resets, bound bench cache age and disable reuse operationally pending thermal validation, distinguish RX transport errors, and strengthen independent sequence and Renode regression checks. |
| 0.5.0 | 2026-11-27 | Opt-in radio-app forwarding, unreadable RF_EN regressions and selectable-node radio/GDS simulation. |
| 0.5.1 | 2026-12-12 | Hardware response framing/reset fixes, retained local fatal diagnostics, forwarding stop on backend loss, and Ebyte bench findings/calibration limitations. |
| 0.5.2 | 2026-12-18 | #326 review: clarify that forwarding recovery currently requires a node restart; session restart remains a follow-up. |
