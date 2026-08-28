# [Board Name]

**Subsystem**: [Subsystem]</br>
**Status**: [Status]</br>
**Docs**: [bac.page/](https://bac.page/)

**Design Files**:
- **Version**: [vXrX]
- **KiCad**: [`kicadXX/`](kicadXX/)

**Manufacturing Files**:
- **Version**: [vXrX]
- **KiCad**: [vXX]
- **Date**: [YYYY-MM-DD]
- **Release**: [tag](URL)
- **Artifacts**:
    - **Schematics**: [Included (PDF) / WIP / Not Included]
    - **Gerbers, Drill and Centroid**: [Included (ZIP) / WIP / Not Included]
    - **BOM**: [Included (CSV, HTML) / WIP / Not Included]
    - **Panel File**: [Included / WIP / Not Included]
    - **Instruction**:
        - **Ordering**: [Included (PCBWay: TXT) / WIP / Not Included]
        - **Sourcing**: [Included (Digikey: CSV, URL) / Included (PCBWay list) / WIP / Not Included]
        - **Assembly**: [Included (PCBWay: TXT) / WIP / Not Included]
    - **3D Model**: [Included (STEP) / WIP / Not Included]
    - **3D Render**: [Included (WebP) / WIP / Not Included]

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/[tag]/[tag].webp)

## Overview

[High-level description of what the board does and how it fits into the CubeSat system.]

## Specifications

- **Dimensions**: [Width] mm × [Height] mm
- **Thickness**: [X] mm
- **Layer Count**: [X]
- **Copper Weight**: [e.g. 1oz outer, 1oz inner, 70% residual]
- **Stackup**: [PCBWay standard XL](../../resources/pcbway-stackups/[stackup].pdf).
    1. F.Cu-[role]
    2. B.Cu-[role]
- **Impedance Targets**: [Not controlled / controlled, with details]
- **Panelization**: [Yes, boards per panel / No]
- **Mounting**: [e.g. "Standoff mounts on 4x M2 holes, aligns with SBC"]
- **Stacking**: bacBus connection on [Xm and/or Xp] side using bacBus pinout [vXrX]
- **ECAD**: [Schematic and layout created in KiCad X.X.X.]

## Connectors and Interfaces

- **bacBus [A/B] ([Xm/Xp])**: [Connector type, pinout version, integration notes]
- **[Connector Name]**: [Description, part number if relevant]
- **Communication**: [I2C / SPI / UART / GPIO]

## Test Points, Indicators & Buttons

- **[TPXXX]**: [Net, function]
- **[DXXX]**: [Description, active condition]
- **[SWXXX]**: [Description, part number, integration notes]
- **[JPXXX]**: [Function, default state]

## Known Limitations & Design Decisions

- **[Limitation title]**: [Description and rationale.]

## Revision History

| Version | Date | Summary |
|---|---|---|
| [vXrX] | [YYYY-MM-DD or "Unreleased"] | [Summary of changes from previous version, including license if it changed] |

## Notes

[Any important info not covered above. Include flight-qualification status here.]

## License

[CERN OHL-S 2.0](../../../LICENSE)

## Contributing

Contributions to the _Build a CubeSat_ hardware ecosystem are highly appreciated! To keep things structured, here's how you can contribute:

### Fixes & Improvements to Existing Designs
1. Create a **new feature branch** (`git checkout -b feature/your-feature-name`)
2. **Commit** your changes (`git commit -m 'Brief description of change'`)
3. **Push** to the branch (`git push origin feature/your-feature-name`)
4. Submit a **Pull Request (PR)** with a clear description of the changes

### New Designs & Community Contributions
- Create your own repository
- Share a link in community discussions or open an issue
- If relevant, it will be referenced in the docs 🙌

## Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://www.patreon.com/buildacubesat)
- [KoFi](https://ko-fi.com/buildacubesat)
- [PayPal](https://tinyurl.com/bac-paypal-donation)
