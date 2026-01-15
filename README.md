# Build a CubeSat – Hardware Repository

This repository contains the open hardware designs for the CubeSat system developed as part of the _Build a CubeSat_ project. It includes power systems, SBC and MCU carrier boards, mechanical panels, interconnect standards, and various utility PCBs — all created using KiCad 8+ (some boards use KiCad 9).

The _Build a CubeSat_ project is an effort to design an affordable and accessible open-source CubeSat ecosystem. The goal is to enable modular, reproducible hardware for educational, experimental, and research purposes — both on the bench and in near-space environments.

All designs in this repository are experimental and not rated for spaceflight. They are intended for use in ground-based development, lab testing, and high-altitude balloon experiments.

Development is ongoing and documented on [YouTube](https://youtube.com/@buildacubesat). Contributions, forks, and collaboration are welcome. If you have questions, suggestions, or bug reports, feel free to [open an issue](https://codeberg.org/buildacubesat-project/bac-hardware/issues).

The best way to get involved, ask questions or just follow the development is to join [the Discord](https://discord.gg/yeusgM75ys).

Unless noted otherwise in specific subfolders (e.g. in cases of forks), all hardware designs in this repository are licensed under [CC BY-SA 4.0](LICENSE).

## Overview

This repo includes all major hardware components of the CubeSat platform:

### Boards

*   **MCU** – Microcontroller carrier boards (e.g. MicroMod, custom MCUs)
*   **EPS** – Power management, battery charger, regulators, and connectors
*   **SBC** – Carrier board for Raspberry Pi CM5 module

### Panels

*   **PV Panel** – Solar panel carrier with slots and pin cutouts (mainly mechanical, currently in need of redesign)
*   **Hatch Panel** – Breakout panel with connector access
*   **ADCS** – Placeholder PCBs for XY plane magnetorquers

### Other

*   **bacBus** – Custom M.2-based interconnect standard (mechanical format: M.2 Key-M)
*   **Utilities** – USB adapters and other support boards used for testing, interfacing, or system extension

## Manufacturing Releases

*   ✅ Released: Works as expected
*   🧪 Experimental: Released, but not fully tested yet
*   ⛔ Do Not Use: Non-functional, fixes pending
*   🪦 Deprecated: Will not be updated or fixed
*   📁 Archived: Moved to https://codeberg.org/buildacubesat-archive/bac-hardware

Manufacturing files (Gerbers, BOMs, ordering instructions for PCBWay) are provided in the [Codeberg release section](https://codeberg.org/buildacubesat-project/bac-hardware/releases).

## LFS

Footprint 3D models are stored using LFS (large file storage). If you clone the repo without having LFS installed locally, you will get empty pointer files instead of 3D models. Please refer to the [Codeberg Docs](https://docs.codeberg.org/git/using-lfs/) on how to install and work with LFS.

## Pruning

On January 15 2026, the repo was pruned to prevent bloat. Before that, a snapshot was stored in this public archive repo: https://codeberg.org/buildacubesat-archive/bac-hardware

## Hardware Overview

### EPS

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-battery-contact-18650-2s2p-v1r2/bac-eps-battery-contact-18650-2s2p-v1r2.webp) | [Battery Contact 18650 2s2p](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/battery-contact/18650-2s2p) | ✅ Released | [eps-battery-contact-18650-2s2p-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-battery-contact-18650-2s2p-v1r2) | v1r2 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-battery-contact-18650-2s2p-v1r2/bac-eps-battery-contact-18650-2s2p-v1r2-schematic.pdf) | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/raw/branch/main/eps/voltage-regulator-module/ltm4675-buck-module/graphics/bac-eps-ltm4675-buck-module-v1r1.webp) | [Buck Module LTM4675](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/voltage-regulator-module/ltm4675-buck-module) | 🪦 Deprecated |   |   |   | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/voltage-regulator-module/ltm4675-buck-module/docs/bac-eps-ltm4675-buck-module-schematic.pdf) | No | No |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v1r2/bac-eps-tpsm5d1806-buck-module-v1r2.webp) | [Buck Module TPSM5D1806](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/voltage-regulator-module/tpsm5d1806-buck-module) | ✅ Released | [eps-buck-module-tpsm5d1806](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-buck-module-tpsm5d1806) | v1r2 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v1r2/bac-eps-tpsm5d1806-buck-module-v1r2-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-charger-module-ltm8062-v1r1/bac-eps-ltm8062-charger-module-v1r1.webp) | [Charger Module LTM8062](https://codeberg.org/buildacubesat-archive/bac-hardware/src/branch/main/eps/battery-charger-module/ltm8062-charger-module) | 📁 Archived | [eps-charger-module-ltm8062-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-charger-module-ltm8062-v1r1) | v1r1 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-charger-module-ltm8062-v1r1/bac-eps-ltm8062-charger-module-v1r1-schematic.pdf) | Yes | No |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/raw/branch/main/eps/main-board/full/graphics/bac-eps-botch-v1r1.webp) | [Main Board (Full)](https://codeberg.org/buildacubesat-archive/bac-hardware/src/branch/main/eps/main-board/full) | 📁 Archived |   |   |   |   |   |   |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-main-board-minimal-v1r1/bac-eps-main-board-minimal-v1r1.webp) | [Main Board (Minimal)](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/main-board/minimal) | 🧪 Experimental | [eps-main-board-minimal-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-main-board-minimal-v1r1) | v1r1 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-main-board-minimal-v1r1/bac-eps-main-board-minimal-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |

### MCU

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-main-board-dual-function-single-bacbus-v1r1/bac-mcu-micromod-main-board-dual-function-single-bacbus-v1r1.webp) | [MicroMod Main Board (Dual Function, Single bacBus)](https://codeberg.org/buildacubesat-archive/bac-hardware/src/branch/main/mcu/micromod-main-board/dual-function-single-bacbus) | 📁 Archived | [mcu-micromod-main-board-dual-function-single-bacbus-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/mcu-micromod-main-board-dual-function-single-bacbus-v1r1) | v1r1 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-main-board-dual-function-single-bacbus-v1r1/bac-mcu-micromod-main-board-dual-function-single-bacbus-v1-schematic.pdf) | Yes | Yes (PCBWay) |

### Panels

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-1U-v1r2/bac-magnetorquer-placeholder-xy-1U-v1r2.webp) | [Magnetorquer Placeholder XY 1U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/1U) | ✅ Released | [adcs-magnetorquer-placeholder-xy-1U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-1U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-1.5U-v1r2/bac-magnetorquer-placeholder-xy-1.5U-v1r2.webp) | [Magnetorquer Placeholder XY 1.5U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/1.5U) | ✅ Released | [adcs-magnetorquer-placeholder-xy-1.5U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-1.5U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-2U-v1r2/bac-magnetorquer-placeholder-xy-2U-v1r2.webp) | [Magnetorquer Placeholder XY 2U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/2U) | ✅ Released | [adcs-magnetorquer-placeholder-xy-2U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-2U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-3U-v1r2/bac-magnetorquer-placeholder-xy-3U-v1r2.webp) | [Magnetorquer Placeholder XY 3U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/3U) | ✅ Released | [adcs-magnetorquer-placeholder-xy-3U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-3U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/raw/branch/main/panel/hatch/graphics/bac-panel-hatch-v1r1.webp) | [Panel Hatch](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/panel/hatch) | ⛔ Do Not Use (update due in 3Q2026) |   |   |   |   |   |   |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/raw/branch/main/panel/pv/graphics/bac-panel-pv-v1r1.webp) | [Panel PV](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/panel/pv) | ⛔ Do Not Use (update due in 3Q2026) |   |   |   |   |   |   |

### SBC

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/sbc-cm5-carrier-board-v1r1/bac-sbc-cm5-carrier-board-v1r1.webp) | [CM5 Carrier Board](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/sbc/cm5-carrier-board) | 🧪 Experimental | [sbc-cm5-carrier-board-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/sbc-cm5-carrier-board-v1r1) | v1r1 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/sbc-cm5-carrier-board-v1r1/bac-sbc-cm5-carrier-board-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |

### Utilities

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-breadboard-pcb-v1r1/bac-utilities-breadboard-v1r1.webp) | [Breadboard](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/utilities/breadboard) | ✅ Released | [utilities-breadboard-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-breadboard-pcb-v1r1) | v1r1 | 2025-05-21 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-breadboard-pcb-v1r1/bac-utilities-breadboard-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-usb-breakout-v1r1/bac-utility-usb-breakout-v1r1.webp) | [USB Breakout Board](https://codeberg.org/buildacubesat-archive/bac-hardware/src/branch/main/utilities/usb-adapter) | 📁 Archived | [utils-usb-breakout-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-usb-breakout-v1r1) | v1r1 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-usb-breakout-v1r1/bac-utility-usb-breakout-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |
|   | [EPS Module Tester (Butter Robotics)](https://github.com/butter-robotics/Butter.CubeSat.Utils/tree/master/eps-module-tester) | 🧪 External | – | v1r1 | – | [PDF (GitHub)](https://github.com/butter-robotics/Butter.CubeSat.Utils/blob/master/eps-module-tester/assets/drawing.pdf) | No | No |

### bacBus

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-17.5mm-v1r1/bac-bacbus-interconnect-17.5mm-v1r1.webp) | [Interconnect 17.5mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/17mm) | 🧪 Experimental | [bacbus-interconnect-17.5mm-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-17.5mm-v1r1) | v1r1 | 2025-12-08 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-17.5mm-v1r1/bac-bacbus-interconnect-17.5mm-v1r1-schematic.pdf) | No | Yes, panelized (PCBWay) |

## File Structure

Each board subfolder is structured like this:

```
<subsystem>/
  <board-name>/
    graphics/       # DXF edge cuts, preview renders, etc.
    kicad*/         # KiCad project files with version indicated
    docs/           # PDFs and such, if any are needed
    README.md       # Board-specific documentation
```

## Usage

*   Use KiCad 8+ to open and edit the designs.
*   Releases with manufacturing files are hosted on Codeberg as tagged versions and ready for ordering from a fab house (PCBWay is recommended)
*   Boards follow a versioning scheme: `v<board version>r<revision>` (e.g. `v1r2`).

## Licensing

All hardware is licensed under [CC BY-SA 4.0](LICENSE), unless a subfolder states otherwise (e.g., in forks).

## Contributing

Contributions to the _Build a CubeSat_ hardware ecosystem are highly appreciated! To keep things structured, here’s how you can contribute:

### Fixes & Improvements to Existing Designs

If you’re **fixing a bug, optimizing an existing design, or making incremental improvements**, please:

1.  Create a **new feature branch** in this repository (`git checkout -b feature/your-feature-name`).
2.  **Commit** your changes (`git commit -m 'Brief description of change'`).
3.  **Push** to the branch (`git push origin feature/your-feature-name`).
4.  Submit a **Pull Request (PR)** with a clear description of the changes. Keep your PRs focused – one fix or improvement per PR is ideal.

### New Designs & Community Contributions

*   If you’re designing something **new**, like a module, testing jig, expansion board, or an accessory:
    *   **Create your own repository** (e.g., on Codeberg, GitHub, or another platform).
    *   Feel free to **share a link** in our community discussions or open an issue to let us know about it!
    *   If your project is relevant to the community, I will gladly **reference it in the docs**.

This approach helps keep the core project focused while encouraging community-driven innovation. Thanks for contributing! 🙌

## Supporting This Project

I am truly grateful for your insights about how these PCBs could be improved.

If you’d like to support the _Build a CubeSat_ project further, consider these options:

*   [Patreon](https://www.patreon.com/buildacubesat)
*   [KoFi](https://ko-fi.com/buildacubesat)
*   [PayPal](https://tinyurl.com/bac-donate)