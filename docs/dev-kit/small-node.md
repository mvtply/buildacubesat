# Small Node

Small nodes run Zephyr on a microcontroller ([Node Classes](../architecture/node-classes.md)). The kit has three: the EPS and the two MCU carriers.

!!! note "The small nodes ship without firmware"
    The EPS and the two MCU carriers come without firmware. You flash the EPS yourself, with the ready-made build of the newest release. Firmware for the two MCU MicroMod Carrier Boards follows after the kit ships; until then they are hardware for your own firmware, and the rest of the stack works without them.

## The EPS

The [{{ boards["eps-main-board"].name }}](../reference/boards/eps-main-board.md) runs the EPS firmware of Rocinante; flash it before [First Telemetry](first-telemetry.md). Each release carries a build for the kit's EPS, ready to flash, so you need no Zephyr setup for it ([bac-software #301]({{ repos.software.url }}/issues/301) lists the files of the first release).

{{ placeholder("The EPS main board from above: J801, the USB-C port, JP801, JP803, SW801 and the RBF and DEPLOY jumpers", kind="Drawing", ratio="16:9") }}

With an SWD probe on J801 and [STM32CubeProgrammer](https://www.st.com/en/development-tools/stm32cubeprog.html):

```bash
STM32_Programmer_CLI -c port=SWD -w <EPS build of the release>.hex -v -rst
```

After the reset, the console shows the boot log. One of its lines reads `BOR level 3`: the brown-out level, which is set before the board ships.

- **Debug probe**: the SWD header J801, a 10-pin, 1.27 mm Cortex connector that stays reachable in the stack. Any SWD probe works; an ST-LINK V3MINIE is used in testing.
- **Without a probe**: the STM32's USB bootloader. Close JP801 (BOOT0), press SW801 (RESET MCU), flash with `west flash --runner dfu-util`, then open JP801 and press SW801 again. This path is not yet tried on a v2r4; SWD is the reference.
- **UVLO bypass**: SW101 ships ON, so the EPS starts from the USB-C supply without cells. If real cells are fitted, switch it OFF; leave JP401 open either way ([Safety](safety.md#the-bypasses)).
- **Watchdog jumper**: JP803 ships open, so the external watchdog cannot reset the MCU while you flash or debug. Close it only for flight-like runs.
- **Console**: the USB-C port, as a USB serial port (CDC).

!!! warning "Do Not Read the ADS1115 From the Shell"
    `sensor get ads1115@48` hangs the board. The firmware reads that converter itself.

### Build It Yourself

For your own changes, build the firmware from source as [BAC-FSW-SUM-001](https://codeberg.org/buildacubesat-project/bac-software/src/branch/main/small-node/docs/BAC-FSW-SUM-001.md) describes, the EPS build, flash and bring-up guide in bac-software. Two things for the kit's v2r4 board:

- Build with `-DEXTRA_CONF_FILE="eps_node.conf"`. Without it the board runs a CAN test mode and looks dead on the bus.
- The guide also covers the v2r3.1 sample boards, their rework and a known issue of their ADS1115 wiring. Skip those parts.

## The MCU Carriers

The CM5 already expects the two [{{ boards["mcu-micromod-carrier"].name }}s](../reference/boards/mcu-micromod-carrier.md) at CSP addresses 8 and 9, with a heartbeat and housekeeping like the EPS ([First Telemetry](first-telemetry.md)). What else they do comes with their firmware, and so does a guide like the one for the EPS.


{{ placeholder("The MCU carrier from above: the two MicroMod sockets with their solder nuts, J102, J501, SW101 and SW102", kind="Drawing", ratio="16:9") }}

For your own firmware:

- **Processor board**: the SparkFun MicroMod STM32 Processor (STM32F405), held by one M2.5 × 5 bolt and washer from the kit ([Bring Your Own](bring-your-own.md)). A function board takes two more. Take the carrier out of the stack to fit them ([Assembly](assembly.md)).
- **Debug probe**: the SWD header J102, the same 10-pin connector as on the EPS. The [Utility SWD Breakout](in-the-box.md#tools) and its ribbon cable from the kit bring it out to 2.54 mm pins.
- **USB bootloader**: hold SW102 (BOOT) while you press and release SW101 (RESET), then flash over the USB-C port J501 with `west flash --runner dfu-util`.
- **Zephyr board**: `micromod_stm32f405`.
