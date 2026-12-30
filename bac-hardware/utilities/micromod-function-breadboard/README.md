# Build a CubeSat Utility MicroMod Function Breadboard PCB v1

**Subsystem**: Utilities<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/micromod-breadboard-v1r1](https://bac.page/micromod-breadboard-v1r1)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r1
- **KiCad**: v10
- **Date**: 2026-12-29
- **Release**: [utils-micromod-function-breadboard-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-micromod-function-breadboard-v1r1)
- **Artifacts**:
    - **Schematics**: Included (PDF)
    - **Gerbers and Drill**: Included (ZIP)
    - **Instructions**:
        - **Ordering**: Included (PCBWay: MD)
    - **3D Model**: Included (STEP)
    - **3D Render**: Included (WebP)

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-micromod-function-breadboard-v1r1/bac-utilities-micromod-function-breadboard-v1r1-render.webp)

## Overview

The MicroMod Function Breadboard is a prototyping board in the MicroMod function-board format for the [MCU MicroMod Carrier](../../mcu/micromod-carrier-board-single/). Every named contact of the function card edge ends on a labelled 2.54 mm pad along the left and right edges, power sits on a row of pads at the top, and the middle of the board is a 10 × 18 grid of unconnected pads for building a circuit. It is the function-board counterpart of the [Utility Breadboard](../breadboard/) for the bacBus.

The outline and the card edge are those of the [MicroMod Function LR2021](../../rf/micromod-function-lr2021/). The board ships bare; a footprint for the MicroMod ID EEPROM is on the board but not fitted.

The MicroMod interface (function board outline and pin assignment) is SparkFun's MicroMod standard; thanks to SparkFun Electronics for publishing it. This board is not made or endorsed by SparkFun.

## Specifications

- **Dimensions**: 38 mm × 65 mm including the 4 mm card tab (MicroMod function board)
- **Thickness**: 0.8 mm
- **Layer Count**: 4 (F.Cu and B.Cu breakout tracks, In1.Cu GND, In2.Cu +3V3 and +5V) – same 0.8 mm stackup as the MicroMod Function LR2021
- **Solder mask**: red – marks the board as prototype only
- **Card edge**: M.2 Key E, 67 contacts, gold fingers with a 20° bevel
- **Pads**: plated through-hole, 2.0 mm pad, 1.0 mm drill, same net on both sides
    - 38 edge pads (19 per side): 34 signals and 4 GND
    - 12 power pads in the top row: 4 × +5V, 4 × GND, 4 × +3V3
    - 180 free pads, 10 × 18 on a 2.54 mm grid
- **Grid**: the top row and the free pads share one 2.54 mm grid; the edge pads are on the same rows but 1 mm closer to the board edge (6.07 mm from the nearest free column), which makes room for the breakout tracks
- **Silkscreen**: top side shows the function board pin, bottom side the net on the MCU MicroMod Carrier Single v1r1 (NC where the carrier leaves the contact open)
- **Supply**: +3V3 and +5V straight from the carrier, not switched by PWR_EN
- **ECAD**: KiCad 10

## Edge Pads

Seen from the top with the card edge down. Rows 6 to 8 are left free for the heads of the two carrier screws.

**Left edge, top to bottom**

| Ref | Top label | Function board pin | Card pad | Bottom label | MCU carrier v1r1 net |
|---|---|---|---|---|---|
| TP1 | D+ | USBHOST_D+ | 35 | HD+ | USB_HOST DP |
| TP2 | D- | USBHOST_D- | 37 | HD- | USB_HOST DN |
| TP3 | GND | GND | – | GND | GND |
| TP4 | CTX | CAN-TX | 41 | NC | not connected |
| TP5 | CRX | CAN-RX | 43 | NC | not connected |
| TP6 | GND | GND | – | GND | GND |
| TP7 | WP | EEPROM_WP | 40 | NC | not connected |
| TP8 | F0 | F0/~INT | 47 | D1 | D1 |
| TP9 | F1 | F1/~CS | 49 | CS2 | SPI_1 ~CS2 |
| TP10 | F2 | F2/PWM | 51 | PWM1 | PWM1 |
| TP11 | F3 | F3 | 53 | G0 | GPIO0 |
| TP12 | F4 | F4 | 55 | G1 | GPIO1 |
| TP13 | F5 | F5 | 57 | G2 | GPIO2 |
| TP14 | F6 | F6 | 59 | G3 | GPIO3 |
| TP15 | F7 | F7 | 61 | G4 | GPIO4 |
| TP16 | BOOT | ~DFU_BOOT | 66 | BOOT | ~BOOT |
| TP17 | RST | ~DFU_RST | 68 | RST | ~RESET |
| TP18 | VIN | USB_VIN | 70 | NC | not connected |
| TP19 | EN | PWR_EN | 71 | F1EN | F1_EN |

**Right edge, top to bottom**

| Ref | Top label | Function board pin | Card pad | Bottom label | MCU carrier v1r1 net |
|---|---|---|---|---|---|
| TP20 | A0 | A0 | 38 | ADC1 | ADC1 |
| TP21 | GND | GND | – | GND | GND |
| TP22 | EA0 | EEPROM_A0 | 36 | EA0 | GND |
| TP23 | EA1 | EEPROM_A1 | 34 | EA1 | GND |
| TP24 | EA2 | EEPROM_A2 | 32 | EA2 | GND |
| TP25 | GND | GND | – | GND | GND |
| TP26 | INT | ~I2C_INT | 23 | INT1 | I2C_1 ~INT (shared) |
| TP27 | SCL | I2C_SCL | 21 | SCL1 | I2C_1 SCL |
| TP28 | SDA | I2C_SDA | 19 | SDA1 | I2C_1 SDA |
| TP29 | CTS | FUNC_CTS | 18 | RTS1 | UART_1 RTS |
| TP30 | RTS | FUNC_RTS | 16 | CTS1 | UART_1 CTS |
| TP31 | RX | FUNC_RX | 15 | TX1 | UART_1 TX (mux) |
| TP32 | TX | FUNC_TX | 13 | RX1 | UART_1 RX (mux) |
| TP33 | SDO | SPI_SDO | 7 | POCI | SPI_1 POCI |
| TP34 | SDI | SPI_SDI | 5 | PICO | SPI_1 PICO |
| TP35 | SCK | SPI_SCK | 3 | SCK | SPI_1 SCK |
| TP36 | DACT | ~DFU_ACTIVE | 10 | DEN | F1_DFU_~EN |
| TP37 | DRX | DFU_FC_RX | 6 | DRX | F1_DFU_RX (UART mux) |
| TP38 | DTX | DFU_FC_TX | 4 | DTX | F1_DFU_TX (UART mux) |

**Top row, left to right**: TP39 5V, TP40 GND, TP41 3V3, TP42 5V, TP43 GND, TP44 3V3, TP45 5V, TP46 GND, TP47 3V3, TP48 5V, TP49 GND, TP50 3V3.

RSVD positions of the card edge are not broken out; the carrier has no net on them.

## Using the Board

- **Power**: +3V3 (card pad 73) and +5V (pads 72, 74) are on whenever the carrier's rails are on. PWR_EN (EN pad) is only a signal here – a prototype that should follow the carrier's F1_EN needs its own load switch. The carrier's eFuses limit each rail to 1.40 A for the whole node.
- **SPI**: SPI_1 is shared with the second CAN controller and the FRAM on the carrier. A device on this board has to release SDO while its chip select (F1) is high.
- **UART**: TX and RX are named from the function board's side: the TX pad goes to the processor's RX.
- **USB host**: D+ and D- run as plain tracks to their pads, not as a controlled pair. Fine for bench work at full speed.
- **Screws**: keep parts, wires and solder out of the 3.5 mm circles around the two screw notches, on both sides.
- **Bottom side**: the board sits 2.5 mm above the MCU MicroMod Carrier Single v1r1 (height of its spacers MP201 and MP202), and the carrier has no parts under it. Keep solder and leads on the bottom below 2 mm. A standard pin header with 3 mm tails sticks out 2.2 mm: trim it.

## ID EEPROM (not fitted)

| Ref | Value | Default | Function |
| --- | --- | --- | --- |
| U5 | ST M24C02-RDW6TP | DNP | MicroMod ID EEPROM on I2C_1; address pins on EEPROM_A0 to A2 (the carrier grounds them: 0x50) |
| C9 | 0.1u | DNP | Decoupling for U5 |
| R12 | 10k | DNP | Pull-up on WC: write protected |
| JP1 | – | open | Bridge to GND to allow writing |

Same circuit as on the MicroMod Function LR2021. The EA0 to EA2, WP, SDA and SCL pads stay connected to U5's pins when it is fitted.

## Layout Notes

- All breakout tracks are on the outer layers, 0.15 mm wide at 0.3 mm pitch. They run in the 3 mm between the edge pads and the first free column, under the labels.
- In1.Cu is a GND plane around the free area. In2.Cu carries +3V3 (right side, bottom and top) and +5V (left side).
- SCL and INT change to the bottom layer right at the card edge; E0 to E2 of U5 are fed through vias in line with their pins.
- The free pads are board-only footprints (H1 to H180) and are not in the schematic.

## Known Limitations & Design Decisions

- **Edge pads off the free grid**: by 1 mm sideways, see Specifications. A header across an edge pad and the free pads does not fit; headers along an edge do.
- **+5V in the top row** is fed by a 0.3 mm track along the top edge from the first +5V pad. For larger loads use that first pad (TP39, top left), which sits on the +5V plane.
- **No copper under the screw heads**: unlike the LR2021 board there is no exposed ground ring at the screw notches.
- **No docs link on the top side**: there was no room next to the labels. The top carries the logos; the bottom carries the name, the docs link and the note on the bottom labels.
- **ID EEPROM**: no flight candidate (as on the LR2021 board).

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-12-29 | Initial version, not tested yet |

## Notes

This board is not flight-qualified and is intended for development and integration use only.

The checks of the first boards are tracked in [#163](https://codeberg.org/buildacubesat-project/bac-hardware/issues/163).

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
