# Panel Hatch PCB v1

**Subsystem**: Panels<br>
**Status**: `DO NOT USE`

**Design Files**:
- **Version**: v1r2
- **KiCad**: [`kicad9/`](kicad9/)

**Manufacturing Files**:
- **Release**: none; v1r2 was not released publicly. The [panel-pcb-hatch-v1r3](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/panel-pcb-hatch-v1r3) pre-release in bac-structure carries the STEP and DXF files of the v1r3 CAD, which the next release builds on.

![3D Render](graphics/bac-panel-hatch-v1r1.webp)

## Overview

The hatch panel is the side panel that leaves the connectors behind it accessible. It carries no components: four 14-pad rows connect it to the EPS of the v1 generation. J1 and J2 carry the panel signals in parallel; J3 and J4 are not connected.

The panels are being redesigned (due 2Q27). Until then, this board is kept for reference only.

## Specifications

- **Dimensions**: 79.2 mm × 53.4 mm
- **Thickness**: 1.6 mm
- **Layer Count**: 2
- **Impedance Targets**: Not controlled
- **Panelization**: No
- **Edge Cuts**: DXF in [`graphics/`](graphics/)
- **ECAD**: KiCad 9

## Connectors and Interfaces

J1 and J2 (14-pad rows, `bac-panel-v1-14P-pad-row`), EPS v1 panel pinout:

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | `DEPLOY_2/RBF` | 8 | `3v3_B` |
| 2 | `VPV_A` | 9 | GND |
| 3 | GND | 10 | `PANEL_SDA_B` |
| 4 | `PANEL_SCL_A` | 11 | `PANEL_SCL_B` |
| 5 | `PANEL_SDA_A` | 12 | GND |
| 6 | GND | 13 | `VPV_B` |
| 7 | `3v3_A` | 14 | `EN_PANEL_B` |

## Known Limitations & Design Decisions

- **EPS v1 panel interface**: the pad rows follow the panel pinout of the EPS v1 generation (see Connectors and Interfaces), which does not match the side panel connectors of the EPS main board v2r4 ([section 5.1 of its README](../../eps/main-board/README.md#51-side-panel-connectors)). Do not connect this panel to an EPS v2. The redesign, due 2Q27, moves the EPS interface to pogo pins.
- **Schematic**: the schematic still has two open TODOs (add M3 mounting holes, turn the hierarchical labels into regular labels), and the pad row symbols carry the value "Panel Connector 1x16" on a 1 × 14 symbol.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r2 | – | Latest PCB revision, not publicly released; v1r3 continues as CAD in bac-structure |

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
