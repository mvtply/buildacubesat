# BAC MicroMod STM32F405 wiring foundation

This board describes the BAC MicroMod Processor STM32F405 v1r1 on the single-MCU
carrier. It is preparatory support for [#307](https://codeberg.org/buildacubesat-project/bac-software/issues/307),
not a flight-ready radio-node target. It has not been validated on the BAC hardware.

The existing `micromod_stm32f405` target describes SparkFun's processor and keeps
its 12 MHz HSE. BAC's processor has a **20 MHz HSE**; use
`bac_micromod_stm32f405` for this definition. PLL M=10, N=168, P=2, Q=7 produces
168 MHz SYSCLK and a 48 MHz USB clock. APB1/APB2 run at 42/84 MHz.

## Sources and wiring

The hardware sources are the
[processor v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/mcu/micromod-processor-stm32f405/README.md)
and [single-MCU carrier](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/mcu/micromod-carrier-board-single/README.md)
pin tables, checked for this change in December 2026. Processor manufacturing
release: `mcu-micromod-processor-stm32f405-v1r1`.

| Signal | MCU pins | Initial state / purpose |
|---|---|---|
| USART1 | PA9 TX, PA10 RX | Console, 115200 baud, through carrier UART routing |
| Status LED | PA15 | Active high, `led0` alias |
| Function-board power | PC1 | GPIO hog holds PWR_EN low |
| CAN A/B standby | PC2 / PA1 | GPIO hogs hold both high (standby) |
| Native CAN1 | PB8 RX, PB9 TX | Disabled; no `zephyr,canbus` chosen node |
| CAN mux | PC13 | Metadata only; R803 holds low until firmware drives it |
| SPI1 | PA5 SCK, PA6 MISO, PA7 MOSI | Disabled; shared by carrier and function board |
| I2C1 (carrier bus I2C_2) | PB6 SCL, PB7 SDA | Disabled |
| I2C2 (function-board bus I2C_1) | PB10 SCL, PB11 SDA | Disabled |
| Carrier expander | I2C1 (carrier bus I2C_2), address 0x70 | Disabled, basic `ti,tca9538` binding |
| Expander reset / shared interrupt | PB0 / PB1, active low | Reset metadata; interrupt not serviced |

GPIO hogs apply static levels during Zephyr GPIO initialization. They are not a
power sequencer, a hardware interlock, or the RF-enable policy. Carrier external
pull-downs govern reset-time levels. Keep RF power off until lifecycle support
has been implemented and verified.

The expander uses the register-compatible binding available in pinned Zephyr
3.7.1, with no pull configuration. [#193](https://codeberg.org/buildacubesat-project/bac-software/issues/193)
owns the dependency upgrade and full carrier bring-up. RF_EN is expander P4,
an EPS-driven **input**, not an output to assert from this processor.

## Compile checks

From the configured Zephyr workspace at the repository root:

```sh
west build -b bac_micromod_stm32f405 small-node/tests/micromod_f405_wiring \
  -d build/bac-f405-wiring -- -DBOARD_ROOT="$PWD/small-node" \
  -DEXTRA_ZEPHYR_MODULES="$PWD/small-node"

west build -b bac_micromod_stm32f405 small-node/tests/micromod_f405_wiring \
  -d build/bac-f405-lr2021-wiring -- -DBOARD_ROOT="$PWD/small-node" \
  -DEXTRA_ZEPHYR_MODULES="$PWD/small-node" -DSHIELD=bac_lr2021_v1r1
```

The CI matrix builds both variants. The fixture checks the clock, GPIO defaults and physical
mapping at compile time. It does not test RF, CAN, power timing or real hardware.
The [LR2021 shield README](../../shields/bac_lr2021/README.md) lists its pin map.

## Remaining bring-up

- Implement power control and deferred LR2021 initialization: enable power,
  wait about 5 ms, reset low for at least 100 microseconds,
  then wait for BUSY low, following the hardware requirements.
- Qualify module PA, TCXO, RF-switch and frequency settings before enabling RF.
- Implement the EPS RF_EN input/inhibit lifecycle and persistent cease-emission
  policy in coordination with #226; this definition does not implement them.
- Bring up carrier I2C, expander, shared interrupt, RTC/FRAM, CAN chip-selects,
  transceiver standby and mux routing before enabling the full application.
  R803 pulls CAN_MUX low, routing the MCP2518FD to CAN A and native CAN to
  CAN B. STM32 CAN bring-up must drive PC13 high to put native CAN on CAN A
  and the MCP2518FD on CAN B before releasing transceiver standby.
- Define the shared SPI1 chip-select list for the MCP2518FD (G12/PB3),
  function board (PC4) and FRAM (PB13) during carrier bring-up. Keep the
  radio's chip-select index consistent with that list; see the shield README.
- Validate the external TPS3813 watchdog on PB2. Keep processor **JP1 WD-BYP
  open**, its shipped state, until a window-compliant feeder is verified.
- Validate console/clock/pin levels on hardware. STM32U5 support remains separate.

The existing small-node application requires a working CAN target and is not
supported by this wiring-only board configuration yet. Do not select this board
as a drop-in replacement for the existing simulated radio target.
