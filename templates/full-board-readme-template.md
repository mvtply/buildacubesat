# [Board Name]

**Subsystem**: [Subsystem]

**Status**: [Status]

**Latest Release**: 
- **Version**: [Version]
- **Date**: [Date]
- **KiCad**: [Date]

## Overview
[High-level description of what the board does and how it fits into the CubeSat system.]

## Block Diagram
[Optional: describe the logical structure of the board. Replace with a Mermaid.js block diagram if desired.]

```mermaid
graph TD
    Input --> Processing
    Processing --> Output
```

## Specifications
- **Dimensions**: [Width] mm × [Height] mm  
- **Layer Count**: [X]  
- **Panelization**: [Yes / No]  
  - **Panel File**: [Filename]  
  - **Boards per Panel**: [N]
- **Mounting**: [e.g. "Standoff mounts on 4x M2 holes, aligns with SBC"]  
- **Stacking**: bacBus connection on [Xm and/or Xp] side using pinout [vXrX] in the [Zm and/or Zp direction]  

## Connectors & Interfaces
- **Power Input**: [USB-C / JST / M.2 etc.]  
- **Communication**: [I2C / SPI / UART / GPIO headers]  
- **Special Functions**: [e.g. battery sense, solar input, debug header]

## Test Points & Indicators
- [List of test points or measurement pads]  
- [LEDs, jumpers, DIP switches — if present]  

## Files
- **Design files**: Located in the `kicad9/` folder  
- **Schematics**: [PDF](URL)  
- **3D Render**:  
  ![3D Render]()

## Manufacturing
- **Release**: [tag](URL)
- **BOM**: [Included / WIP / Not Included]
- **Instruction**:
  - **Ordering**: [Included (PCBWay) / WIP / Not Included]
  - **Sourcing**: [Included (PCBWay part numbers) / Included (PCBWay list) / WIP / Not Included]
  - **Assembly**: [Included (PCBWay) / WIP / Not Included]

## Notes
[Any important info not covered above]

## Acknowledgments
[Credit to any original designs, forks, or contributors this board is based on.]

## Known Bugs and Limitations
[Add if needed, maybe link issues.]

## License
[CC BY-SA 4.0](../../../LICENSE)[Change if other license is applicable.]

## Contributing
Contributions to the _Build a CubeSat_ hardware ecosystem are highly appreciated! To keep things structured, here’s how you can contribute:

### Fixes & Improvements to Existing Designs  
- If you’re **fixing a bug, optimizing an existing design, or making incremental improvements**, please:  
  1. Create a **new feature branch** in this repository (`git checkout -b feature/your-feature-name`).  
  2. **Commit** your changes (`git commit -m 'Brief description of change'`).  
  3. **Push** to the branch (`git push origin feature/your-feature-name`).  
  4. Submit a **Pull Request (PR)** with a clear description of the changes. Keep your PRs focused – one fix or improvement per PR is ideal.  

### New Designs & Community Contributions  
- If you’re designing something **new**, like a module, testing jig, expansion board, or an accessory:  
  - **Create your own repository** (e.g., on Codeberg, GitHub, or another platform).  
  - Feel free to **share a link** in our community discussions or open an issue to let us know about it!  
  - If your project is relevant to the community, I will gladly **reference it in the docs**.  

This approach helps keep the core project focused while encouraging community-driven innovation. Thanks for contributing! 🙌  

## Supporting This Project
I am truly grateful for your insights about how this PCB could be improved.  
If you’d like to support the _Build a CubeSat_ project further, consider these options:  
- [Patreon](https://www.patreon.com/buildacubesat)  
- [KoFi](https://ko-fi.com/buildacubesat)  
- [PayPal](https://tinyurl.com/bac-paypal-donation)  
