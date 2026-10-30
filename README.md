# Build a CubeSat – Hardware

_Build a CubeSat_ (BAC) is an effort to design an **affordable, accessible and available** open-source CubeSat ecosystem – modular hardware aimed at educators, researchers, enthusiasts, entrepreneurs and seeking to participat in the space exploration and economy. This repository holds work-in-progress hardware designs for the _Build a CubeSat_ architecture: power systems, SBC and MCU carrier boards, mechanical panels, the bacBus interconnect standard, and various utility PCBs, all created with KiCad. Dev Kit v1 will be available for purchase in 3Q26, with an Edu Kit v1 to follow in 2027 and flight hardware later on.

For now, every design here is experimental and not flight-rated. The boards are intended for ground-based development, lab testing, high-altitude balloon experiments, and suborbital rockets – but the longer-term goal is a flight-qualified CubeSat kit, and that work is underway.

New designs are licensed under [CERN OHL-S 2.0](LICENSE) going forward. Older designs released under CC BY-SA 4.0 retain that license unless explicitly relicensed – check individual board folders for the applicable license. Forks may carry their own licenses.

## Overview

### Boards

* **EPS** – Main board, charger module, voltage regulator module, and battery contact PCBs
* **SBC** – Carrier board for the Raspberry Pi CM5 module (software lives in [bac-software](https://codeberg.org/buildacubesat-project/bac-software))
* **MCU** – Microcontroller carrier boards using the SparkFun MicroMod form factor (firmware lives in [bac-software](https://codeberg.org/buildacubesat-project/bac-software))

### Panels

* **PV Panel** – Solar panels (redesign pending)
* **Hatch Panel** – Breakout panel with connector access (redesign pending)
* **ADCS** – Placeholder PCBs for XY plane magnetorquers (1U, 1.5U, 2U, 3U)

### Interconnect & Utilities

* **bacBus** – Custom M.2-based interconnect standard (M.2 Key-M form factor)
* **Utilities** – Breadboard PCB for development and testing

## Status Legend

* 🚧 Development: Not yet released
* 🧪 Testing: Released for hardware testing; bring-up still pending
* ✅ Released: Works as expected
* ⛔ Do Not Use: Non-functional, fixes pending
* 🪦 Deprecated: End of life, will not be updated or fixed
* 📁 Archived: Moved to https://codeberg.org/buildacubesat-archive/bac-hardware
* 📦 External: Third party contributions

Manufacturing files (Gerbers, BOMs, ordering instructions for PCBWay) are provided in the [Codeberg release section](https://codeberg.org/buildacubesat-project/bac-hardware/releases).

## Hardware Overview

### EPS

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-main-board-v2r3/bac-eps-main-board-v2r3-render.webp) | [Main Board](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/main-board) | ✅ Released | [eps-main-board-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-main-board-v2r3) | v2r3 | 2026-05-20 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-main-board-v2r3/bac-eps-main-board-v2r3-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r2/bac-eps-tpsm5d1806-buck-module-v2r2-render.webp) | [Buck Module TPSM5D1806](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/voltage-regulator-module/tpsm5d1806-buck-module) | ✅ Released | [eps-buck-module-tpsm5d1806-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-buck-module-tpsm5d1806-v2r2) | v2r2 | 2026-04-30 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r2/bac-eps-tpsm5d1806-buck-module-v2r2-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-charger-module-bq25306-v1r3/bac-eps-bq25306-charger-module-v1r3-render.webp) | [Charger Module BQ25306](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/battery-charger-module/bq25306-charger-module) | ✅ Released | [eps-charger-module-bq25306-v1r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-charger-module-bq25306-v1r3) | v1r3 | 2026-05-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-charger-module-bq25306-v1r3/bac-eps-bq25306-charger-module-v1r3-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-battery-contact-18650-2s2p-v2r1/bac-eps-battery-contact-pcb-18650-2s2p-v2r1-render.webp) | [Battery Contact 18650 2s2p](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/battery-contact/battery-contact-pcb-18650-2s2p) | ✅ Released | [eps-battery-contact-18650-2s2p-v2r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-battery-contact-18650-2s2p-v2r1) | v2r1 | 2026-05-07 | [PDF](https://codeberg.org/attachments/7317c976-063f-433c-bd0f-bba49d70e849) | Yes | Yes (PCBWay) |

### MCU

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-main-board-dual-function-single-bacbus-v1r1/bac-mcu-micromod-main-board-dual-function-single-bacbus-v1r1.webp) | [MicroMod Main Board (Dual Function, Single bacBus)](https://codeberg.org/buildacubesat-archive/bac-hardware/src/branch/main/mcu/micromod-main-board/dual-function-single-bacbus) | 📁 Archived | [mcu-micromod-main-board-dual-function-single-bacbus-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/mcu-micromod-main-board-dual-function-single-bacbus-v1r1) | v1r1 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-main-board-dual-function-single-bacbus-v1r1/bac-mcu-micromod-main-board-dual-function-single-bacbus-v1-schematic.pdf) | Yes | Yes (PCBWay) |

### SBC

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/sbc-cm5-carrier-board-v1r1/bac-sbc-cm5-carrier-board-v1r1.webp) | [CM5 Carrier Board](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/sbc/cm5-carrier-board) | ⛔ Do Not Use | [sbc-cm5-carrier-board-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/sbc-cm5-carrier-board-v1r1) | v1r1 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/sbc-cm5-carrier-board-v1r1/bac-sbc-cm5-carrier-board-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |

### Panels

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/raw/branch/main/panel/hatch/graphics/bac-panel-hatch-v1r1.webp) | [Panel Hatch](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/panel/hatch) | ⛔ Do Not Use (update due in 4Q2026) |   |   |   |   |   |   |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/raw/branch/main/panel/pv/graphics/bac-panel-pv-v1r1.webp) | [Panel PV](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/panel/pv) | ⛔ Do Not Use (update due in 4Q2026) |   |   |   |   |   |   |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-1U-v1r2/bac-magnetorquer-placeholder-xy-1U-v1r2.webp) | [Magnetorquer Placeholder XY 1U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/1U) | ✅ Released | [adcs-magnetorquer-placeholder-xy-1U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-1U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-1.5U-v1r2/bac-magnetorquer-placeholder-xy-1.5U-v1r2.webp) | [Magnetorquer Placeholder XY 1.5U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/1.5U) | ✅ Released | [adcs-magnetorquer-placeholder-xy-1.5U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-1.5U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-2U-v1r2/bac-magnetorquer-placeholder-xy-2U-v1r2.webp) | [Magnetorquer Placeholder XY 2U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/2U) | ✅ Released | [adcs-magnetorquer-placeholder-xy-2U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-2U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-3U-v1r2/bac-magnetorquer-placeholder-xy-3U-v1r2.webp) | [Magnetorquer Placeholder XY 3U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/3U) | ✅ Released | [adcs-magnetorquer-placeholder-xy-3U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-3U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |

### bacBus

| Render | Board Name | Status | Latest Release | Version | Date | Schematic  | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-15mm-v2r2/bac-bacbus-15mm-v2r2-render.webp) | [Interconnect 15mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/15mm) | ✅ Released | [bacbus-interconnect-15mm-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-15mm-v2r2) | v2r2    | 2026-08-07 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-15mm-v2r2/bac-bacbus-interconnect-15mm-v2r2-schematic.pdf) | No  | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-20mm-v2r2/bac-bacbus-20mm-v2r2-render.webp) | [Interconnect 20mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/20mm) | ✅ Released | [bacbus-interconnect-20mm-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-20mm-v2r2) | v2r2    | 2026-08-07 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-20mm-v2r2/bac-bacbus-interconnect-20mm-v2r2-schematic.pdf) | No  | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-25mm-v2r2/bac-bacbus-25mm-v2r2-render.webp) | [Interconnect 25mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/25mm) | ✅ Released | [bacbus-interconnect-25mm-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-25mm-v2r2) | v2r2    | 2026-08-07 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-25mm-v2r2/bac-bacbus-interconnect-25mm-v2r2-schematic.pdf) | No  | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-30mm-v2r2/bac-bacbus-30mm-v2r2-render.webp) | [Interconnect 30mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/30mm) | ✅ Released | [bacbus-interconnect-30mm-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-30mm-v2r2) | v2r2    | 2026-08-07 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-30mm-v2r2/bac-bacbus-interconnect-30mm-v2r2-schematic.pdf) | No  | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-35mm-v2r2/bac-bacbus-35mm-v2r2-render.webp) | [Interconnect 35mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/35mm) | ✅ Released | [bacbus-interconnect-35mm-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-35mm-v2r2) | v2r2    | 2026-08-07 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-35mm-v2r2/bac-bacbus-interconnect-35mm-v2r2-schematic.pdf) | No  | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-40mm-v2r2/bac-bacbus-40mm-v2r2-render.webp) | [Interconnect 40mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/40mm) | ✅ Released | [bacbus-interconnect-40mm-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-40mm-v2r2) | v2r2    | 2026-08-07 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-40mm-v2r2/bac-bacbus-interconnect-40mm-v2r2-schematic.pdf) | No  | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-45mm-v2r2/bac-bacbus-45mm-v2r2-render.webp) | [Interconnect 45mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/45mm) | ✅ Released | [bacbus-interconnect-45mm-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-45mm-v2r2) | v2r2    | 2026-08-07 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-45mm-v2r2/bac-bacbus-interconnect-45mm-v2r2-schematic.pdf) | No  | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-50mm-v2r2/bac-bacbus-50mm-v2r2-render.webp) | [Interconnect 50mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/50mm) | ✅ Released | [bacbus-interconnect-50mm-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-50mm-v2r2) | v2r2    | 2026-08-07 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-50mm-v2r2/bac-bacbus-interconnect-50mm-v2r2-schematic.pdf) | No  | Yes, panelized (PCBWay) |

### Utilities

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-breadboard-v2r1/bac-utilities-breadboard-v2r1-render.webp) | [Utility Breadboard](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/utilities/breadboard) | ✅ Released | [utils-breadboard-v2r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-breadboard-v2r1) | v2r1.1 | 2026-09-04 | No | Yes | Yes (PCBWay) |

## Repository Notes

### LFS

Footprint 3D models are stored using LFS (large file storage). If you clone the repo without having LFS installed locally, you will get empty pointer files instead of 3D models. Please refer to the [Codeberg Docs](https://docs.codeberg.org/git/using-lfs/) on how to install and work with LFS.

### Pruning

On January 15 2026, the repo was pruned to prevent bloat. Before that, a snapshot was stored in this public archive repo: https://codeberg.org/buildacubesat-archive/bac-hardware

## File Structure

Each board subfolder is structured like this:

```
<subsystem>/
  <board-name>/
    graphics/       # DXF edge cuts, preview renders, etc.
    kicad*/        # KiCad project files (older boards may use kicad9/)
    docs/           # PDFs and such, if any are needed
    README.md       # Board-specific documentation
```

## Schematics and BOMs

BAC schematics are kept thin on purpose: a symbol carries what identifies the part, and the part numbers for a build are looked up in the [component catalogs](resources/) when the BOM is generated. Opening a schematic, you will find far fewer fields than in most KiCad projects – nothing is missing. The EPS main board v2r4 is the first board done this way; the other KiCad 10 boards are being moved over as they get new revisions.

Every part symbol carries these six fields: Reference, Value, Footprint, Datasheet, Description and `Manufacturer PN`.

- **Resistors and capacitors** carry a `Value` in R-notation (`4k7`, `0.1u`, `2u2`, `20m`, `60R4`) and a `Footprint` whose name contains the package (`R-0603`, `C-0603-0.1u`, `R-Shunt-0612-4T`); their `Manufacturer PN` stays empty. No manufacturer, part number, tolerance or rating is stored on the symbol.
- **All other parts in the BOM** carry value and footprint plus a `Manufacturer PN` that matches the part's catalog entry.
- **Items excluded from the BOM** – mounting holes, test points, fiducials, solder jumpers, sockets and headers that are not ordered – leave `Manufacturer PN` empty.
- **Parts that are not fitted** use KiCad's *Do not populate* attribute.
- **Where one footprint takes several parts** – the EPS module landing pad, populated with four 1 × 8 sockets – a `Qty per footprint` field says how many. Multiplying the BOM quantity by it is planned for the next `bac-kicad-generate-artifacts` release; until then, count those parts by hand.

Every board resolves to two builds from the same schematic:

- **dev** – commercial parts, mostly sourced at LCSC, for development and education builds.
- **flight** – qualified parts (AEC-Q, enhanced-product or space grade) where they exist, otherwise parts accepted for flight by a recorded decision.

The catalogs live in `resources/passives/`, `resources/ics/` and `resources/parts/`. Their CSV files are the single source of truth for part numbers, ratings and supplier numbers (LCSC, DigiKey); each catalog's README explains how parts are picked. For passives, a dev part and its flight counterpart share value and package, so one value and footprint covers both builds. For ICs and other parts, the catalog names the flight candidate for the part fitted on the board, and says whether it drops in or needs a different footprint.

The BOMs are generated by `bac-kicad-generate-artifacts` from [bac-utils](https://github.com/buildacubesat/bac-utils). With its `[catalog]` setting pointing at the three `resources/` folders, it exports the schematic, resolves every line against the catalogs and writes a dev BOM, a flight BOM, a JLCPCB assembly file and an issues list for anything it could not resolve. Look there – or in the release files – for manufacturer part numbers.

Adding a part to a board: if the catalog has it, place the generic symbol (`bac R`, `bac C`, `bac R Shunt`) with its value and a BAC library footprint for the package, or the part's own symbol with its `Manufacturer PN`. If it doesn't, add it to the catalog first, following that catalog's README.

## Usage

* Use **KiCad 10+** to open and edit the designs.
* Releases with manufacturing files are hosted on Codeberg as tagged versions and ready for ordering from a fab house (PCBWay is recommended).
* Boards follow a versioning scheme: `v<version>r<revision>[.<patch>]` (e.g. `v1r2` or `v3r4.1`).

## Licensing

New designs are licensed under [CERN OHL-S 2.0](LICENSE). Older designs released under CC BY-SA 4.0 retain that license unless explicitly relicensed – check the individual board folder for the applicable license. Forks may carry their own licenses.

## Community

Have questions, suggestions, or bug reports? [Open an issue](https://codeberg.org/buildacubesat-project/bac-hardware/issues) or join [the Discord](https://discord.gg/yeusgM75ys). Development is documented on [YouTube](https://youtube.com/@buildacubesat).

## Related Projects

* **[bac-docs](https://codeberg.org/buildacubesat-project/bac-docs)** – WIP: Onboarding guide, architecture overview, and project documentation
* **[bac-software](https://codeberg.org/buildacubesat-project/bac-software)** – WIP: Flight software for the SBC (NASA F Prime on Yocto Linux) and MCU carrier boards (Zephyr RTOS)

## Contributing

Contributions to the _Build a CubeSat_ hardware ecosystem are highly appreciated! To keep things structured, here's how you can contribute:

### Fixes & Improvements to Existing Designs

If you're **fixing a bug, optimizing an existing design, or making incremental improvements**, please:

1. Create a **new feature branch** in this repository (`git checkout -b feature/your-feature-name`).
2. **Commit** your changes (`git commit -m 'Brief description of change'`).
3. **Push** to the branch (`git push origin feature/your-feature-name`).
4. Submit a **Pull Request (PR)** with a clear description of the changes. Keep your PRs focused – one fix or improvement per PR is ideal.

### New Designs & Community Contributions

* If you're designing something **new**, like a module, testing jig, expansion board, or an accessory:
    * **Create your own repository** (e.g., on Codeberg, GitHub, or another platform).
    * Feel free to **share a link** in our community discussions or open an issue to let us know about it!
    * If your project is relevant to the community, I will gladly **reference it in the docs**.

This approach helps keep the core project focused while encouraging community-driven innovation. Thanks for contributing! 🙌

## Supporting This Project

I am truly grateful for your insights about how these PCBs could be improved.

If you'd like to support the _Build a CubeSat_ project further, consider these options:

* [Patreon](https://www.patreon.com/buildacubesat)
* [KoFi](https://ko-fi.com/buildacubesat)
* [PayPal](https://tinyurl.com/bac-paypal-donation)