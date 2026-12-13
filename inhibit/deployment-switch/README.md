# Inhibit Deployment Switch PCB v1

**Subsystem**: Inhibits<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/dsw-v1r2](https://bac.page/dsw-v1r2)

**Design Files**:
- **Version**: v1r2
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r2
- **KiCad**: v10
- **Date**: 2026-12-13
- **Release**: [inhibit-deployment-switch-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/inhibit-deployment-switch-v1r2)
- **Artifacts**:
    - **Schematics**: Included (PDF)
    - **Gerbers, Drill and Centroid**: Included (ZIP)
    - **BOM**: Included (CSV)
    - **Frozen Project**: Included (dev build, ZIP)
    - **Instructions**:
        - **Ordering**: Not Included
        - **Sourcing**: Not Included
        - **Assembly**: Not Included (hand assembly – see Notes)
    - **PCB Outline**: In the repo ([`graphics/`](graphics/))
    - **3D Model**: Included (STEP, PCB only)
    - **3D Render**: Included (WebP)

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/inhibit-deployment-switch-v1r2/bac-inhibit-deployment-switch-v1r2-render.webp)

## Overview

The deployment switch PCB is the electrical part of the BAC deployment switch, a self-contained aluminum assembly that fits the switch pockets at the rail ends. The PCB carries the switch itself and two wire pads for the leads to the EPS. The mechanical parts are designed in [bac-structure](https://codeberg.org/buildacubesat-project/bac-structure) and release from there – the current mechanism is [deployment-switch-v1r2](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/deployment-switch-v1r2). The PCB releases from this repository, so a PCB revision no longer needs a structure release. The board outline matches the bac-structure `switch-edge-cut-v1r1` sketch.

While the CubeSat sits in the deployer, the plunger keeps the switch pressed: SW1 closes and pulls the deployment switch line to GND, which keeps the EPS load switch off and the battery pack disconnected. After deployment the switch opens, the line goes high and the load switch connects the pack (see the [EPS main board README](../../eps/main-board/README.md), section 7). On the bacBus, the deployment switch groups are DEPLOY_SW_1 and DEPLOY_SW_2.

## Specifications

- **Dimensions**: 5.2 mm × 9.2 mm
- **Thickness**: 0.4 mm
- **Layer Count**: 2
- **Impedance Targets**: Not controlled
- **Panelization**: No
- **Edge Cuts**: DXF in [`graphics/`](graphics/)
- **Mounting**: Inside the deployment switch housing (bac-structure)
- **ECAD**: KiCad 10

## Connectors and Interfaces

| Ref | Part | Function |
|---|---|---|
| SW1 | Aratas D3SH-A1R1 (formerly Omron D3SH-A1R) | Detector switch, SPST-NO, right angle, surface mount. Pin 2 on DEPLOYMENT_SWITCH, pin 1 on GND |
| J1 | Wire pads, 1 × 2 | Pin 1 DEPLOYMENT_SWITCH, pin 2 GND. Not in the BOM; the leads are soldered on |

The datasheet link in the schematic points to the [Omron D3SH datasheet](https://omronfs.omron.com/en_US/ecb/products/pdf/en-d3sh.pdf).

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r2 | 2026-12-13 | First release from bac-hardware; thin schematic (SW1 resolved from the component catalog); docs link bac.page/dsw-v1r2 in the title blocks; leftover stackup note removed from the layout. Copper unchanged from v1r1 |
| v1r1 | 2026-09-25 | Initial release, in testing; released from bac-structure with the switch housing (that release is deprecated) |

## Notes

- Hand assembly: solder SW1 (reflow or hot air), then solder the two leads to the EPS onto J1. The wire pads are not in the BOM.
- The full switch assembly – housing, plunger and PCB – is described in the bac-structure release [deployment-switch-v1r2](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/deployment-switch-v1r2).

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
