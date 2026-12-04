# Utility SWD Breakout PCB v1

**Subsystem**: Utilities<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/swd-v1r1](https://bac.page/swd-v1r1)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r1
- **KiCad**: v10
- **Date**: 2026-12-03
- **Release**: [utils-swd-breakout-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-swd-breakout-v1r1)
- **Artifacts**:
    - **Schematics**: Included (PDF)
    - **Gerbers, Drill and Centroid**: Included (ZIP)
    - **BOM**: Included (CSV, HTML)
    - **Panel File**: Included in release
    - **Instructions**:
        - **Ordering**: Included (PCBWay: MD)
        - **Sourcing**: Not Included (J1 only, LCSC C42372555 in the dev BOM)
        - **Assembly**: Included (PCBWay: MD)
    - **3D Model**: Included (STEP)
    - **3D Render**: Included (WebP)

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-swd-breakout-v1r1/bac-utilities-swd-breakout-v1r1-render.webp)

## Overview

The SWD Breakout PCB breaks the slim 10-pin ARM Cortex debug cable (2 × 5, 1.27 mm) out to 2.54 mm pins, so a debug probe can be wired to a breadboard, a logic analyzer or flying leads. It follows the [Adafruit SWD (2x5 1.27 mm) Cable Breakout Board](https://www.adafruit.com/product/2743) (product 2743): same footprint size, same pin order, same shrouded box header. Unlike the Adafruit board it is made for panels – square corners for V-cuts and copper kept well away from the edges – so it can be ordered 25 at a time alongside the other dev kit boards.

## Specifications

- **Dimensions**: 18 mm × 14 mm
- **Thickness**: 1.6 mm
- **Solder mask**: red
- **Layer Count**: 2
- **Copper Weight**: 1 oz
- **Stackup**: PCBWay standard 2L
    1. F.Cu – Signal
    2. B.Cu – Signal (one GND link)
- **Impedance Targets**: Not controlled
- **Panelization**: Yes – 5 × 5 panel with V-cuts, rails top and bottom with three fiducials and three tooling holes
    - **Panel File**: Included in release
    - **Boards per Panel**: 25
- **Edge Clearance**: Copper at least 0.68 mm from the left and right edges and 0.97 mm from the top and bottom (PCBWay asks for 0.4 mm from a V-cut)
- **ECAD**: KiCad 10

## Connectors and Interfaces

- **J1 – debug connector**: hanxia HX JN1.27-2x5 TP H4.9 (LCSC C42372555), 2 × 5, 1.27 mm, vertical SMD, four-wall shroud with key slot (catalog slot `conn-swd-box-smd`; CNC Tech 3220-10-0300-00 fits the same footprint). Pinout per the ARM Cortex 10-pin debug standard.
- **J2, J3 – breakout**: two 1 × 5 rows at 2.54 mm pitch, 15.24 mm apart, so the board straddles the center channel of a breadboard. Oval 1.4 × 1.9 mm pads with 1.0 mm drills. The pin headers are not part of the BOM.

| J2 | Signal | J1 pin | | J3 | Signal | J1 pin |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | VREF | 1 | | 1 | SWDIO | 2 |
| 2 | GND | 3 | | 2 | SWCLK | 4 |
| 3 | GND | 5 | | 3 | SWO | 6 |
| 4 | KEY | 7 | | 4 | NC/TDI | 8 |
| 5 | GND (GNDDetect) | 9 | | 5 | nRESET | 10 |

## Panelization

KiKit configuration for the 5 × 5 panel (90.1 mm × 84.1 mm):

- [swd-breakout-panel-5x5-kikit-v1.8-conf.json](swd-breakout-panel-5x5-kikit-v1.8-conf.json)

## Known Limitations & Design Decisions

- **GND pins tied**: pins 3, 5 and 9 (GND, GND, GNDDetect) are one net on this board, joined on J1 and by a short B.Cu link between J2 pins 3 and 5. On the Adafruit board each pin is a separate pass-through; every target grounds all three, so nothing changes in use.
- **KEY and NC/TDI broken out**: J1 pin 7 (KEY) and pin 8 (NC/TDI) reach J2 pin 4 and J3 pin 4, like on the Adafruit board.
- **No locating pegs**: the box header has no board pegs (the Adafruit part has two), so it is held by its ten solder joints only.
- **Square corners**: needed for V-cuts; the Adafruit board has rounded corners.
- **Connector close to the V-cut**: J1's body ends 0.65 mm from the top and bottom edges. Copper stays clear of the V-cut, but break the panel carefully.
- **No panel copper fill**: the rails carry no hatched copper, because KiKit's fill runs into the fiducial mask openings.
- **Untested**: v1r1 is a sample round for Dev Kit v1r1 and has not been tested yet.
- **Schematic standard**: thin schematic – J1 carries its `Manufacturer PN`; J2 and J3 leave it empty and are excluded from the BOM.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-12-03 | Initial version, sample round for Dev Kit v1r1 |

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
