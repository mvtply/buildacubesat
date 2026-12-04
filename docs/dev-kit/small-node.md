# Small Node

Small nodes run Zephyr on a microcontroller ([Node Classes](../architecture/node-classes.md)). The kit has three: the EPS and the two MCU carriers.

!!! note "The small nodes ship without firmware"
    The EPS and the two MCU carriers come without firmware. You flash the EPS yourself, so you start from the newest release. Firmware for the two MCU MicroMod Carrier Boards follows after the kit ships; until then they are hardware for your own firmware, and the rest of the stack works without them.

## The EPS

The [{{ boards["eps-main-board"].name }}](../reference/boards/eps-main-board.md) runs the EPS firmware of Rocinante; flash it before [First Telemetry](first-telemetry.md). Building and flashing it, the USB console and the CAN bring-up are in [BAC-FSW-SUM-001](https://codeberg.org/buildacubesat-project/bac-software/src/branch/main/small-node/docs/BAC-FSW-SUM-001.md), the EPS build, flash and bring-up guide in bac-software.

- **Debug probe**: the SWD header J801, a 10-pin, 1.27 mm Cortex connector that stays reachable in the stack. Any SWD probe works; an ST-LINK V3MINIE is used in testing.
- **Without a probe**: the STM32's USB bootloader. Close JP801 (BOOT0), press SW801 (RESET MCU), flash with `west flash --runner dfu-util`, then open JP801 and press SW801 again. This path is not yet tried on a v2r4; SWD is the reference.
- **Watchdog jumper**: JP803 ships open, so the external watchdog cannot reset the MCU while you flash or debug. Close it only for flight-like runs.
- **Brown-out level**: the STM32 ships with its brown-out reset off. Set it once per board, as BAC-FSW-SUM-001 describes, before the first flight-like run.
- **Console**: the USB-C port, as a USB serial port (CDC).

## The MCU Carriers

The CM5 already expects the two [{{ boards["mcu-micromod-carrier"].name }}s](../reference/boards/mcu-micromod-carrier.md) at CSP addresses 8 and 9, with a heartbeat and housekeeping like the EPS ([First Telemetry](first-telemetry.md)). What else they do comes with their firmware, and so does a guide like the one for the EPS.

For your own firmware:

- **Processor board**: the SparkFun MicroMod STM32 Processor (STM32F405), held by one M2.5 × 5 bolt and washer from the kit ([Bring Your Own](bring-your-own.md)).
- **Debug probe**: the SWD header J102, the same 10-pin connector as on the EPS. The [Utility SWD Breakout](in-the-box.md#tools) and its ribbon cable from the kit bring it out to 2.54 mm pins.
- **USB bootloader**: hold SW102 (BOOT) while you press and release SW101 (RESET), then flash over the USB-C port J501 with `west flash --runner dfu-util`.
- **Zephyr board**: `micromod_stm32f405`.
