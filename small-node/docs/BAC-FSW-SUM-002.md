# BAC-FSW-SUM-002 – Radio Node Build and Simulation Guide

**Document ID:** BAC-FSW-SUM-002
**Version:** 0.3.0 (Draft)
**Date:** 2026-11-03
**Status:** Draft – software foundation; no radio backend or carrier validation
**License:** CC BY-SA 4.0

---

**Target:** MicroMod STM32F405 processor model, Zephyr v3.7.1, the
`small-node/` workspace of Rocinante (Roci), the BAC flight software.

## 1. What This Covers

The software foundation for issue #172 starts a radio-node runtime without requiring
a connected radio. CSP heartbeat and the existing 64-byte housekeeping
responder/publisher run over CAN; the radio reports **unavailable**.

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

## 4. Startup and Operating Limits

Expected console output includes:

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

Heartbeat/HK describe bus-node liveness, not radio readiness. The existing HK
sensor fields retain their documented synthetic placeholders; no radio status
bits or new wire format have been added. Radio status is currently exposed by
the console and `roci_radio_get_status()` only. There is no RF beacon, command
forwarding or CCSDS/GDS radio transport yet.

## 5. Radio Interface and Inhibit

`app/src/services/roci_radio.h` defines initialization, send, receive and status.
Until a backend is added, valid receives return `-ENODEV` without touching the
buffer; sends never succeed, even if RF_EN is high.

The optional `rf-en-gpios` property under `zephyr,user` names the RF_EN input.
The service configures it **as an input only**, reads the logical level on
every permission/status check and never drives the line. No physical expander
pin assignment is included in this patch. It must not be declared as a
`gpio-leds` consumer, which could drive it if the LED driver were enabled.

| RF_EN input | Permission check | Send result with no backend |
|---|---|---|
| Missing or not ready | `-ENODEV` | `-ENODEV` |
| Read fails | Original negative error | Same error |
| Low | `-EACCES` | `-EACCES` |
| High | 0 | `-ENODEV` |

Status always has `available=false` and `tx_allowed=false` in this foundation.
The permission check is a precondition, not proof that transmission is possible.
GPIO reads may use I2C, so call these APIs from thread context after init.
On a real board the input must have a defined physical bias. Standalone bench
output control is deferred to the carrier integration; flight RF_EN belongs
to the EPS. [Issue #192](https://codeberg.org/buildacubesat-project/bac-software/issues/192)
tracks EPS output control and the 45-minute inhibit counted from deployment-switch
release, not boot time. This foundation does not implement that timer.

## 6. Native Verification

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

## 7. Renode to Native F Prime over CAN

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
heartbeat count and HK sequence of the slot advance. Sensor values remain the existing
placeholders. This is a manual CAN/CSP integration entry point, not
an automated E2E assertion suite or a LoRa/RF simulation. The existing
`tests/e2e/run.sh` and checker remain EPS-specific. When launching Renode from
a non-interactive supervisor, keep its stdin open; EOF can stop the emulation.
Renode may run slower than wall clock, while native F Prime uses host time.
This can trigger `NODE_LOST` / `NODE_RECOVERED` events even when simulated
heartbeat sequences are continuous; this setup does not validate real-time
liveness deadlines.

## 8. Hardware Limitations and Follow-Up

There is no LoRa driver, carrier SPI/GPIO overlay, RF data path or active
transmission to abort in this foundation. Driver and inhibit behavior for a
real transmitter remain follow-up work tracked in issue #172, not validated
capabilities of this guide.

The MicroMod STM32F405 HSE is confirmed at **12 MHz** and the processor board
target was corrected in [PR #191](https://codeberg.org/buildacubesat-project/bac-software/pulls/191).
It uses PLL M=6, N=168, P=2 and Q=7 for 168 MHz SYSCLK and 48 MHz USB.
Real carrier bring-up still needs CAN mux/transceiver control and the
function-board reset/BUSY/IRQ routing. This patch does not claim new-carrier
bench validation. Renode radio modeling is discussed separately in issue #173.

## 9. Related Documents

| Document | Description |
|----------|-------------|
| [BAC-FSW-SDD-001](BAC-FSW-SDD-001.md) | Flight software architecture |
| [BAC-FSW-SUM-001](BAC-FSW-SUM-001.md) | EPS build, flash and bring-up; shared workspace setup |
| [BAC-FSW-QA-001](BAC-FSW-QA-001.md) | Code quality and static analysis |
| [Renode MCU Simulation](../renode/README.md) | Processor models, CAN model and simulation tools |
| [EPS E2E validation](../../tests/e2e/README.md) | Existing EPS-specific automated protocol checks |

## Appendix A – Revision History

| Version | Date | Changes |
|---------|------|---------|
| 0.1.0 | 2026-10-28 | Initial draft: radio-node foundation build, inhibit behavior, native verification and manual Renode/F Prime CAN integration (#172). |
| 0.2.0 | 2026-11-03 | Confirmed document ID; MCU1-slot framing; safe RF_EN input property; large RX buffers and LED-driver regression; confirmed 12 MHz HSE (#191); EPS inhibit ownership (#192). |
| 0.3.0 | 2026-11-03 | Address from the slot overlay, `slot_mcu1.conf` (8) or `slot_mcu2.conf` (9), after the MCU band move (#160): build commands, console line, channels and `aliveNodes` bits. |
