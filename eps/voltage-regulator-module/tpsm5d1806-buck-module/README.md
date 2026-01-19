# EPS Buck Converter Module – TPSM5D1806

**Subsystem**: EPS  
**Status**: ✅ Released  

**Latest Release**:  
- **Version**: v1r2  
- **Date**: 2025-04-03  
- **KiCad**: v9

## Overview
This compact 4-layer PCB implements a high-efficiency buck converter stage using the TPSM5D1806 module. It regulates power from a 2s2p battery pack to 3.3 V and 5 V at up to 6 A each.

The castellated edges allow it to be used as a modular building block within the EPS stack or as a drop-in regulator in other PCBs. The EPS main board accepts two such DC-DC modules.

This board can be tested using the [Butter.CubeSat.Utils](https://github.com/butter-robotics/Butter.CubeSat.Utils) test board developed by Butter Robotics.

## Specifications
- **Dimensions**: 23 mm × 23 mm  
- **Layer Count**: 4  
- **Panelization**: No  
- **Mounting**: Castellated edges for modular integration  
- **Stacking**: Not applicable  

## Files
- **Design files**: Located in the `kicad9/` folder  
- **Schematics**: [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v1r2/bac-eps-tpsm5d1806-buck-module-v1r2-schematic.pdf)  
- **3D Render**:  
  ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v1r2/bac-eps-tpsm5d1806-buck-module-v1r2.webp)

## Manufacturing
- **Release**: [eps-buck-module-tpsm5d1806-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-buck-module-tpsm5d1806-v1r2)  
- **BOM**: Included  
- **Instruction**:  
  - **Ordering**: Included (PCBWay)  
  - **Sourcing**: Not Included  
  - **Assembly**: Not Included  

## Notes
Not flight-rated. For development and suborbital testing only.

## License
[CC BY-SA 4.0](../../../LICENSE)

