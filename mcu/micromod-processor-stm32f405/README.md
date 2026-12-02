# MicroMod Processor STM32F405 PCB

**Subsystem**: MCU<br>
**Status**: `DEVELOPMENT`<br>
**Docs**: [bac.page/micromod-f405-v1r1](https://bac.page/micromod-f405-v1r1) (planned)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

## Overview

The MicroMod Processor STM32F405 is a small-node processor board for the [MCU MicroMod Carrier](../micromod-carrier-board-single/). It plugs into any MicroMod carrier as an M.2 2222 Key E card and runs the BAC small-node firmware (Zephyr) from [bac-software](https://codeberg.org/buildacubesat-project/bac-software).

The board is a BAC design: the STM32F405 circuit comes from the EPS main board v2, the parts from the BAC component catalogs. It keeps the pin map of SparkFun's MicroMod STM32 processor board, so carriers, firmware and documentation written for that board work unchanged. Compared with it, this board adds an external window watchdog, feeds VBAT from the carrier's RTC backup supply, brings USART2 and a second SPI bus out to the MicroMod connector, and runs the HSE at 20 MHz like the EPS. It has no external flash.

The MicroMod interface (card outline and pin assignment) is SparkFun's MicroMod standard; thanks to SparkFun Electronics for publishing it. This board is not made or endorsed by SparkFun.

## Specifications

- **Dimensions**: 22 mm × 22 mm (M.2 2222 card)
- **Thickness**: 0.8 mm
- **Layer Count**: 4 (F.Cu signal, In1.Cu GND, In2.Cu 3V3, B.Cu signal)
- **Card edge**: M.2 Key E, 67 contacts, gold fingers with a 20° bevel
- **Components**: both sides – MCU, crystals, watchdog and LED on top; decoupling, boot and VBAT circuits on the bottom
- **ECAD**: KiCad 10

## Circuit

- **MCU**: ST STM32F405RGT7, LQFP64, 168 MHz, 1 MB flash, 192 KB RAM
- **Clocks**: HSE 20 MHz (ECS-200-9-33B-CTP-TR, 2× 10 pF), LSE 32.768 kHz (Epson X1A0001410006, 2× 4.7 pF) – the same as the EPS main board v2
- **Watchdog**: TI TPS3813K33 on PB2 (WDI), ~8.8 s timeout (22 nF C0G), long window. Its open-drain reset reaches NRST only through solder jumper JP1 (WD-BYP, open by default); close it once the firmware pulses WDI
- **Boot**: MicroMod `BOOT#` low turns on Q1 (AO3401A) and pulls BOOT0 high, so the STM32 starts its system bootloader (USB DFU, USART)
- **VBAT**: 3V3 and the carrier's RTC_3V (pad 72) ORed through two BAS116 – the MCU's backup domain keeps running from the carrier's backup cell when the MCU carrier's JP101 is closed
- **Status LED**: green, PA15, active high
- **USB**: OTG_FS on PA11/PA12 with 22 Ω series resistors; OTG_HS (internal FS PHY) on the MicroMod USB host pins

## Pin Assignment

Pins marked BAC are additions to SparkFun's pin map; every other MicroMod pin is where SparkFun's board has it.

| MicroMod | Pad | STM32 | Function |
| --- | --- | --- | --- |
| D0, D1 | 10, 18 | PC0, PC1 | GPIO |
| A0, A1 | 34, 38 | PC5, PB0 | ADC12_IN15, ADC12_IN8 |
| BATT_VIN/3 | 49 | PA1 | ADC123_IN1 |
| PWM0, PWM1 | 32, 47 | PC6, PC7 | TIM3_CH1/CH2 |
| G0–G6 | 40, 42, 44, 46, 48, 73, 71 | PD2, PA8, PA0, PC8, PC9, PC13, PC2 | GPIO |
| G10, G11 | 63, 8 | PB13, PB12 | GPIO |
| I2C | 14, 12, 16 | PB10, PB11, PB1 | I2C2 SCL/SDA, INT |
| I2C1 | 53, 51 | PB6, PB7 | I2C1 SCL/SDA |
| SPI | 57, 59, 61, 55 | PA5, PA7, PA6, PC4 | SPI1 SCK/PICO/POCI, CS |
| SPI1 (BAC) | 60, 62, 64, 70 | PC10, PC12, PC11, PC3 | SPI3 SCK/PICO/POCI, CS |
| UART1 | 17, 19 | PA9, PA10 | USART1 TX/RX |
| UART2 (BAC) | 22, 20 | PA2, PA3 | USART2 TX/RX |
| CAN | 43, 41 | PB9, PB8 | CAN1 TX/RX |
| Audio | 50, 52, 54, 56 | PB3, PA4, PB5, PB4 | I2S3 / GPIO |
| USB | 3, 5 | PA12, PA11 | OTG_FS |
| USB host | 35, 37 | PB15, PB14 | OTG_HS (FS PHY) |
| SWD | 21, 23 | PA14, PA13 | SWCLK, SWDIO |
| RESET#, BOOT# | 6, 11 | NRST, BOOT0 | via Q1 for BOOT0 |
| RTC_3V (BAC) | 72 | VBAT | through D2 |

Not connected: 3.3V_EN (4), USB_VIN (9), RTS1/CTS1 (13/15), AUD_MCLK (58), G7–G9 (69, 67, 65), SDIO_DATA1/2 (66, 68). On board only: PB2 watchdog input, PA15 status LED.

## Firmware Notes

- HSE is 20 MHz: PLL M = 10, N = 168, P = 2, Q = 7 for 168 MHz core and 48 MHz USB. SparkFun's prebuilt Arduino and CircuitPython images assume 12 MHz and do not run unchanged; the Zephyr board needs its own definition (bac-software `micromod_stm32f405` uses 12 MHz).
- Set the brown-out reset to level 3 in the option bytes, as on the EPS.
- Pulse WDI from the main health loop before closing JP1.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-12-02 | Initial design, in development |

## Notes

This board is not flight-qualified and is intended for development and integration use only.

## License

[CERN OHL-S 2.0](../../LICENSE)

## Contributing

Contributions are welcome – see [CONTRIBUTING.md](../../CONTRIBUTING.md) for the workflow and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).

## Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://bac.page/patreon)
- [YouTube Membership](https://bac.page/youtube-join)
- [Ko-fi](https://bac.page/kofi)
- [PayPal](https://bac.page/paypal-donate)
