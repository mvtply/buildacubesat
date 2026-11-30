# bacBus Interconnect 45 mm v2

**Subsystem**: bacBus<br>
**Status**: `RELEASED`<br>
**Docs**: [bac.page/bacbus-pcb-v2r3](https://bac.page/bacbus-pcb-v2r3)

**Design Files**:
- **Version**: v2r3
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v2r3
- **KiCad**: v10
- **Date**: 2026-11-06
- **Release**: [bacbus-interconnect-45mm-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-45mm-v2r3)
- **Artifacts**:
    - **Schematics**: Included ([PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-45mm-v2r3/bac-bacbus-interconnect-45mm-v2r3-schematic.pdf))
    - **Gerbers, Drill and Centroid**: Included (ZIP, panelized 5 × 5)
    - **BOM**: Not Included
    - **Panel File**: Included in release
    - **Instructions**:
        - **Ordering**: Included (PCBWay: MD)
        - **Sourcing**: Not Included
        - **Assembly**: Not Included
    - **3D Model**: Included (STEP)
    - **3D Render**: Included (WebP)

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-45mm-v2r3/bac-bacbus-interconnect-45mm-v2r3-render.webp)

## Overview

Passive M.2 Key-M card-edge interconnect that connects two bacBus boards 45 mm apart, for example across the EPS bay. The board itself is 37.5 mm long: every member of the [bacBus interconnect family](../../README.md) is 7.5 mm shorter than the PCB-to-PCB spacing it is named after. The family covers spacings from 20 mm to 55 mm in steps of 5 mm.

## Specifications

- **Dimensions**: 22 mm × 37.5 mm
- **Thickness**: 0.8 mm
- **Layer Count**: 2
- **Copper Weight**: 1 oz
- **Stackup**:
    1. F.Cu – Mixed
    2. B.Cu – Mixed
- **Impedance Targets**: Not controlled
- **Panelization**: Yes, 25 boards per panel (5 × 5), with the [KiKit panel configuration](../../README.md#kikit-panel-configuration) of the family
- **Stacking**: bridges the bacBus connectors of two neighboring boards, bacBus pinout [v4r2](../../README.md#pinout-v4r2)
- **ECAD**: KiCad 10

## Connectors and Interfaces

- **bacBus**: M.2 Key-M card edge at both ends. The board has no components and carries the bacBus signals from one board to the next. The silkscreen marks the Zp and Zm ends.

## Known Limitations & Design Decisions

- **Two layers, no controlled impedance**: this is the development version. The flight version is planned as a 4-layer board (mixed, GND, GND, mixed) with 2 oz copper and controlled impedance, 120 Ω differential for CAN and 50 Ω single-ended. It is on hold for cost, until the CAN signal integrity of the 2-layer boards is verified.
- **Named by spacing**: since v2r3 the board is named after the PCB-to-PCB spacing it bridges. In v2r2 it was the 40 mm variant; only the name changed.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v2r3 | 2026-11-06 | Named by PCB-to-PCB spacing (was the 40 mm variant); thin schematic; new worksheet; docs link bac.page/bacbus-pcb-v2r3; symbols and footprints from the BAC libraries. No copper change. |
| v2r2 | 2026-08-07 | Variants renamed from physical interconnect length. |
| v2r1 | 2026-08-06 | Fixed pad misalignment carried over from v1; simplified routing; added Zp/Zm orientation markings. |
| v1r1 | 2026-01-26 | Board outline and panelization proven. |

## Notes

For development, education and ground testing; not flight-qualified. The copper is identical to v2r2, which was tested and confirmed working – see the [release notes](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-45mm-v2r3).

## License

[CERN OHL-S 2.0](../../../LICENSE)

## Contributing

Contributions are welcome – see [CONTRIBUTING.md](../../../CONTRIBUTING.md) for the workflow and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).

## Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://bac.page/patreon)
- [YouTube Membership](https://bac.page/youtube-join)
- [Ko-fi](https://bac.page/kofi)
- [PayPal](https://bac.page/paypal-donate)
