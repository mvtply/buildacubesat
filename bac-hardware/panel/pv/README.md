# Panel PV PCB v1

**Subsystem**: Panels<br>
**Status**: `DO NOT USE`

**Design Files**:
- **Version**: v1r2
- **KiCad**: [`kicad9/`](kicad9/)

**Manufacturing Files**:
- **Release**: none; v1r2 was not released publicly. The [panel-pcb-pv-v1r3](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/panel-pcb-pv-v1r3) pre-release in bac-structure carries the STEP and DXF files of the v1r3 CAD, which the next release builds on.

![3D Render](graphics/bac-panel-pv-v1r1.webp)

## Overview

The PV panel is a side panel with two solar cells for the EPS of the v1 generation. The cells are in series, each with a bypass diode, and feed VPV_A through a blocking diode. Two 14-pad rows connect the panel to the EPS, and six 1 × 7 sockets break out the panel signals.

The panels are being redesigned (due 2Q27). Until then, this board is kept for reference only.

## Specifications

- **Dimensions**: 79.2 mm × 60.0 mm
- **Thickness**: 1.6 mm
- **Layer Count**: 2
- **Impedance Targets**: Not controlled
- **Panelization**: No
- **Edge Cuts**: DXF in [`graphics/`](graphics/), with and without 0.6 mm pin slots
- **ECAD**: KiCad 9

## Key Components

| Designator | Part | Function |
|---|---|---|
| PV1, PV2 | Anysolar SM141K10TF | Solar cells, in series |
| D2, D3 | ST STPS1L30MF | Bypass diodes, one per cell |
| D1 | ST STPS1L30MF | Blocking diode to VPV_A |
| J3 to J8 | Mill-Max 399-10-107-10-009000 | 1 × 7 sockets for the panel signals |

## Connectors and Interfaces

J1 (14-pad row with receptacles) and J2 (14-pad row with pins), EPS v1 panel pinout:

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | `DEPLOY_2/RBF` | 8 | `3v3_B` |
| 2 | `VPV_A` | 9 | GND |
| 3 | GND | 10 | `PANEL_SDA_B` |
| 4 | `PANEL_SCL_A` | 11 | `PANEL_SCL_B` |
| 5 | `PANEL_SDA_A` | 12 | GND |
| 6 | GND | 13 | `VPV_B` |
| 7 | `3v3_A` | 14 | `EN_PANEL_B` |

The sockets J5/J7 carry `3v3_A`, `PANEL_SDA_A`, `PANEL_SCL_A`, `VPV_A`, `DEPLOY_2/RBF` and GND, J6/J8 the B-side signals (`EN_PANEL_B`, `VPV_B`, `PANEL_SDA_B`, `PANEL_SCL_B`, `3v3_B`) and GND. J3 and J4 carry the I2C and 3V3 lines of the A and B side.

## Known Limitations & Design Decisions

- **EPS v1 panel interface**: the pad rows follow the panel pinout of the EPS v1 generation (see Connectors and Interfaces), which does not match the side panel connectors of the EPS main board v2r4 ([section 5.1 of its README](../../eps/main-board/README.md#51-side-panel-connectors)). Do not connect this panel to an EPS v2. The redesign, due 2Q27, moves the EPS interface to pogo pins.
- **Schematic**: the schematic still has two open TODOs (add M3 mounting holes, turn the hierarchical labels into regular labels), and the pad row symbols carry the value "Panel Connector 1x16" on a 1 × 14 symbol.
- **VPV_B**: the cells only feed VPV_A; VPV_B is passed through to the sockets.
- **J9 and J10**: two further 14-pad rows are in the schematic (GND only) but not on the PCB.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r2 | 2025-03-15 | Latest PCB revision, not publicly released; v1r3 continues as CAD in bac-structure |

## Notes

This board is not flight-qualified and is not to be built or ordered (`DO NOT USE`).

## License

[CERN OHL-S 2.0](../../LICENSE). Relicensed from CC BY-SA 4.0 on 2026-11-13; copies downloaded before then stay usable under CC BY-SA 4.0.

## Contributing

Contributions are welcome – see [CONTRIBUTING.md](../../CONTRIBUTING.md) for the workflow and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).

## Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://bac.page/patreon)
- [YouTube Membership](https://bac.page/youtube-join)
- [Ko-fi](https://bac.page/kofi)
- [PayPal](https://bac.page/paypal-donate)
