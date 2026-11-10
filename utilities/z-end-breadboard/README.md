# Utility Z-End Breadboard PCB

**Subsystem**: Utilities<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/z-breadboard-v1r1](https://bac.page/z-breadboard-v1r1)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r1
- **KiCad**: v10
- **Date**: 2026-11-06
- **Release**: [utils-z-end-breadboard-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-z-end-breadboard-v1r1)
- **Artifacts**:
    - **Gerbers and Drill**: Included (ZIP)
    - **Instructions**:
        - **Ordering**: Included (PCBWay: MD)
    - **3D Model**: Included (STEP)
    - **3D Render**: Included (WebP)

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-z-end-breadboard-v1r1/bac-utilities-z-end-breadboard-v1r1-render.webp)

## Overview

The Z-End Breadboard PCB is a mechanical board for either Z end (Zp or Zm) of the CubeSat. It mounts in the End Frame for Deployable Antenna and offers a pattern of holes and slots for attaching RF connectors, cables and small hardware during development. Notches on the Xm and Xp edges let bacBus interconnects pass by the board. The board has no bacBus connector, so its ground pour is tied to system ground through a wire soldered to one of the four ground pads on the back. It is planned for the next dev kit revision; Dev Kit v1r1 ships with the legacy Z-end plate.

This first revision is in testing: a sample round is being ordered to check the fit in the end frame and the hole and slot sizes with actual connectors and cables.

## Specifications

- **Dimensions**: 81.1 mm × 81.1 mm
- **Thickness**: 1.6 mm
- **Layer Count**: 2
- **Copper**: GND pour on both sides, stitched with vias; the four plated mounting holes are on GND
- **Ground connection**: 4× 2 × 4 mm exposed GND pads on the back (TP101–TP104), one in each quadrant, for soldering a ground lead – the board takes no ground from bacBus
- **Solder mask**: red – marks the board as prototype only
- **Panelization**: No
- **Edge Cuts**: Z-end PCB edge cuts v1r1 (DXF: [`kicad10/graphics/bac-z-end-pcb-v1r1-edgecuts.dxf`](kicad10/graphics/bac-z-end-pcb-v1r1-edgecuts.dxf)), with the two bacBus pass-through notches added
- **Mounting**: 4× M3 to the End Frame for Deployable Antenna v1r2 ([release](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/end-frame-antenna-v1r2)); the frame takes nuts for these holes
- **ECAD**: KiCad 10

## Hole Pattern

- **Central aperture**: 12 mm diameter
- **Grid**: 24× 3.4 mm holes on a 5 × 5 grid at 10 mm pitch around the aperture (the centre position is the aperture) – for M3 hardware or to pass U.FL connectors through
- **SMA**: 4× 6.4 mm holes for SMA bulkhead connectors
- **SMP**: 4× 5.3 mm holes for SMP connectors
- **Cable-tie slots**: 4 groups of 4 slots for securing RF cables
- **Mounting holes**: 4× M3, plated with pads
- **bacBus pass-through**: one notch on each of the Xm and Xp edges for a bacBus interconnect, about 31 mm wide at the edge, 20.7 mm at the bottom and 3.55 mm deep, with 45° sides

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-11-06 | Initial version, sample round for testing |

## Notes

This board is not flight-qualified and is intended for development and integration use only.

## License

[CERN OHL-S 2.0](../../LICENSE)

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
- If relevant, it will be referenced in the docs

## Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://bac.page/patreon)
- [YouTube Membership](https://bac.page/youtube-join)
- [Ko-fi](https://bac.page/kofi)
- [PayPal](https://bac.page/paypal-donate)
