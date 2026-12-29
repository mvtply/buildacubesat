# Build a CubeSat – Hardware

_Build a CubeSat_ (BAC) is an effort to design an **affordable, accessible and available** open-source CubeSat ecosystem – modular hardware aimed at educators, researchers, enthusiasts and entrepreneurs seeking to participate in space exploration and the space economy. This repository holds work-in-progress hardware designs for the BAC architecture: power systems, SBC and MCU carrier boards, mechanical panels, the bacBus interconnect standard, inhibits, antennas and utility PCBs, all created with KiCad. Dev Kit v1 will be available for purchase in December 2026, with an Edu Kit v1 to follow in 2027 and flight hardware later on.

For now, every design here is experimental and not flight-rated. The boards are intended for ground-based development, lab testing, high-altitude balloon experiments, and suborbital rockets – but the longer-term goal is a flight-qualified CubeSat kit, and that work is underway. See the [Disclaimer](DISCLAIMER.md).

The designs are licensed under [CERN OHL-S 2.0](LICENSE) – see [Licensing](#licensing).

## Overview

* **EPS** – Main board, charger module, voltage regulator module, and battery contact PCB
* **MCU** – Microcontroller carrier boards using the SparkFun MicroMod form factor, used for the small and medium nodes of the Rocinante software stack (firmware lives in [bac-software](https://codeberg.org/buildacubesat-project/bac-software))
* **SBC** – Carrier board for the Raspberry Pi CM5 module, used for the large nodes of the Rocinante software stack (software lives in [bac-software](https://codeberg.org/buildacubesat-project/bac-software))
* **Panels** – Hatch panel with connector access and PV (solar) panels: a fixed 2U PV panel as the sketch of the modular 0.5U panels; redesign due in 2Q27
* **ADCS** – Placeholder PCBs for XY plane magnetorquers (1U, 1.5U, 2U, 3U); update due in 2Q27
* **bacBus** – Custom M.2-based interconnect standard (M.2 Key-M form factor)
* **Inhibits** – Deployment switch PCB
* **RF** – S-band cross patch antenna that the camera looks through
* **Network** – Passive 5-port Ethernet switch PCB for payload nodes
* **Utilities** – Breadboard PCB, Z-end breadboard PCB, MicroMod function breadboard and SWD breakout for development and testing

## Status Labels

Each board carries one status label (BAC Project & Tooling Guide §2.11):

| Label | Meaning |
| --- | --- |
| `DEVELOPMENT` | Design in progress, no release; do not order |
| `TESTING` | Released for testing, or sample boards ordered; may change before release |
| `RELEASED` | Tested; works as expected |
| `DEPRECATED` | Works, but superseded; no further revisions |
| `DO NOT USE` | Known defect; do not build or order |
| `ARCHIVED` | Moved to the [archive repository](https://codeberg.org/buildacubesat-archive/bac-hardware); its releases remain |
| `EXTERNAL` | Third-party item; no design files in BAC |

## Board Index
<!-- --8<-- [start:board-index] -->

Manufacturing files (Gerbers, BOMs, ordering instructions for PCBWay) are provided in the [Codeberg release section](https://codeberg.org/buildacubesat-project/bac-hardware/releases).

### EPS

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-main-board-v2r4/bac-eps-main-board-v2r4-render.webp) | [Main Board](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/main-board) | `TESTING` | [eps-main-board-v2r4](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-main-board-v2r4) | v2r4 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-main-board-v2r4/bac-eps-main-board-v2r4-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r3/bac-eps-tpsm5d1806-buck-module-v2r3-render.webp) | [Buck Module TPSM5D1806](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/voltage-regulator-module/tpsm5d1806-buck-module) | `TESTING` | [eps-buck-module-tpsm5d1806-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-buck-module-tpsm5d1806-v2r3) | v2r3 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r3/bac-eps-tpsm5d1806-buck-module-v2r3-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-charger-module-bq25306-v1r4/bac-eps-bq25306-charger-module-v1r4-render.webp) | [Charger Module BQ25306](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/battery-charger-module/bq25306-charger-module) | `TESTING` | [eps-charger-module-bq25306-v1r4](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-charger-module-bq25306-v1r4) | v1r4 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-charger-module-bq25306-v1r4/bac-eps-bq25306-charger-module-v1r4-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-battery-contact-18650-2s2p-v2r2/bac-eps-battery-contact-pcb-18650-2s2p-v2r2-render.webp) | [Battery Contact 18650 2S2P](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps/battery-contact/battery-contact-pcb-18650-2s2p) | `TESTING` | [eps-battery-contact-18650-2s2p-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-battery-contact-18650-2s2p-v2r2) | v2r2 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-battery-contact-18650-2s2p-v2r2/bac-eps-battery-contact-pcb-18650-2s2p-v2r2-schematic.pdf) | Yes | Yes (PCBWay) |

### MCU

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-carrier-board-single-v1r1/bac-mcu-micromod-carrier-board-single-v1r1-render.webp) | [MicroMod Carrier Board Single](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/mcu/micromod-carrier-board-single) | `TESTING` | [mcu-micromod-carrier-board-single-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/mcu-micromod-carrier-board-single-v1r1) | v1r1 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-carrier-board-single-v1r1/bac-mcu-micromod-carrier-board-single-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-processor-stm32f405-v1r1/bac-mcu-micromod-processor-stm32f405-v1r1-render.webp) | [MicroMod Processor STM32F405](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/mcu/micromod-processor-stm32f405) | `TESTING` | [mcu-micromod-processor-stm32f405-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/mcu-micromod-processor-stm32f405-v1r1) | v1r1 | 2026-12-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-processor-stm32f405-v1r1/bac-mcu-micromod-processor-stm32f405-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-processor-stm32u5a5-v1r1/bac-mcu-micromod-processor-stm32u5a5-v1r1-render.webp) | [MicroMod Processor STM32U5A5](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/mcu/micromod-processor-stm32u5a5) | `TESTING` | [mcu-micromod-processor-stm32u5a5-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/mcu-micromod-processor-stm32u5a5-v1r1) | v1r1 | 2026-12-04 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-processor-stm32u5a5-v1r1/bac-mcu-micromod-processor-stm32u5a5-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-main-board-dual-function-single-bacbus-v1r1/bac-mcu-micromod-main-board-dual-function-single-bacbus-v1r1.webp) | [MicroMod Main Board (Dual Function, Single bacBus)](https://codeberg.org/buildacubesat-archive/bac-hardware/src/branch/main/mcu/micromod-main-board/dual-function-single-bacbus) | `ARCHIVED` | [mcu-micromod-main-board-dual-function-single-bacbus-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/mcu-micromod-main-board-dual-function-single-bacbus-v1r1) | v1r1 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-main-board-dual-function-single-bacbus-v1r1/bac-mcu-micromod-main-board-dual-function-single-bacbus-v1-schematic.pdf) | Yes | Yes (PCBWay) |

### SBC

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/sbc-cm5-carrier-board-v2r2/bac-sbc-cm5-carrier-board-v2r2-render.webp) | [CM5 Carrier Board v2](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/sbc/cm5-carrier-board) | `TESTING` | [sbc-cm5-carrier-board-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/sbc-cm5-carrier-board-v2r2) | v2r2 | 2026-12-01 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/sbc-cm5-carrier-board-v2r2/bac-sbc-cm5-carrier-board-v2r2-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/sbc-cm5-carrier-board-v1r1/bac-sbc-cm5-carrier-board-v1r1.webp) | [CM5 Carrier Board v1](https://codeberg.org/buildacubesat-archive/bac-hardware/src/branch/main/sbc/cm5-carrier-board) | `DO NOT USE` | [sbc-cm5-carrier-board-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/sbc-cm5-carrier-board-v1r1) | v1r1 | 2025-04-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/sbc-cm5-carrier-board-v1r1/bac-sbc-cm5-carrier-board-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |

### Panels

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/panel-pv-2u-v1r1/bac-panel-pv-2u-v1r1-render.webp) | [Panel PV 2U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/panel/pv-2u) | `TESTING` | [panel-pv-2u-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/panel-pv-2u-v1r1) | v1r1 | 2026-12-07 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/panel-pv-2u-v1r1/bac-panel-pv-2u-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/raw/branch/main/panel/hatch/graphics/bac-panel-hatch-v1r1.webp) | [Panel Hatch](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/panel/hatch) | `DO NOT USE` | – | v1r2 | – | – | – | – |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/raw/branch/main/panel/pv/graphics/bac-panel-pv-v1r1.webp) | [Panel PV](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/panel/pv) | `DO NOT USE` | – | v1r2 | – | – | – | – |

### ADCS

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-1U-v1r2/bac-magnetorquer-placeholder-xy-1U-v1r2.webp) | [Magnetorquer Placeholder XY 1U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/1U) | `RELEASED` | [adcs-magnetorquer-placeholder-xy-1U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-1U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-1.5U-v1r2/bac-magnetorquer-placeholder-xy-1.5U-v1r2.webp) | [Magnetorquer Placeholder XY 1.5U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/1.5U) | `RELEASED` | [adcs-magnetorquer-placeholder-xy-1.5U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-1.5U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-2U-v1r2/bac-magnetorquer-placeholder-xy-2U-v1r2.webp) | [Magnetorquer Placeholder XY 2U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/2U) | `RELEASED` | [adcs-magnetorquer-placeholder-xy-2U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-2U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/adcs-magnetorquer-placeholder-xy-3U-v1r2/bac-magnetorquer-placeholder-xy-3U-v1r2.webp) | [Magnetorquer Placeholder XY 3U](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/adcs/magnetorquer-placeholder-XY/3U) | `RELEASED` | [adcs-magnetorquer-placeholder-xy-3U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-3U-v1r2) | v1r2 | 2025-04-03 | No | No | Yes (PCBWay) |

### bacBus

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-20mm-v2r3/bac-bacbus-interconnect-20mm-v2r3-render.webp) | [Interconnect 20mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/20mm) | `RELEASED` | [bacbus-interconnect-20mm-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-20mm-v2r3) | v2r3 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-20mm-v2r3/bac-bacbus-interconnect-20mm-v2r3-schematic.pdf) | No | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-25mm-v2r3/bac-bacbus-interconnect-25mm-v2r3-render.webp) | [Interconnect 25mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/25mm) | `RELEASED` | [bacbus-interconnect-25mm-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-25mm-v2r3) | v2r3 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-25mm-v2r3/bac-bacbus-interconnect-25mm-v2r3-schematic.pdf) | No | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-30mm-v2r3/bac-bacbus-interconnect-30mm-v2r3-render.webp) | [Interconnect 30mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/30mm) | `RELEASED` | [bacbus-interconnect-30mm-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-30mm-v2r3) | v2r3 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-30mm-v2r3/bac-bacbus-interconnect-30mm-v2r3-schematic.pdf) | No | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-35mm-v2r3/bac-bacbus-interconnect-35mm-v2r3-render.webp) | [Interconnect 35mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/35mm) | `RELEASED` | [bacbus-interconnect-35mm-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-35mm-v2r3) | v2r3 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-35mm-v2r3/bac-bacbus-interconnect-35mm-v2r3-schematic.pdf) | No | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-40mm-v2r3/bac-bacbus-interconnect-40mm-v2r3-render.webp) | [Interconnect 40mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/40mm) | `RELEASED` | [bacbus-interconnect-40mm-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-40mm-v2r3) | v2r3 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-40mm-v2r3/bac-bacbus-interconnect-40mm-v2r3-schematic.pdf) | No | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-45mm-v2r3/bac-bacbus-interconnect-45mm-v2r3-render.webp) | [Interconnect 45mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/45mm) | `RELEASED` | [bacbus-interconnect-45mm-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-45mm-v2r3) | v2r3 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-45mm-v2r3/bac-bacbus-interconnect-45mm-v2r3-schematic.pdf) | No | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-50mm-v2r3/bac-bacbus-interconnect-50mm-v2r3-render.webp) | [Interconnect 50mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/50mm) | `RELEASED` | [bacbus-interconnect-50mm-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-50mm-v2r3) | v2r3 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-50mm-v2r3/bac-bacbus-interconnect-50mm-v2r3-schematic.pdf) | No | Yes, panelized (PCBWay) |
| ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-55mm-v2r3/bac-bacbus-interconnect-55mm-v2r3-render.webp) | [Interconnect 55mm](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus/interconnect/55mm) | `RELEASED` | [bacbus-interconnect-55mm-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/bacbus-interconnect-55mm-v2r3) | v2r3 | 2026-11-06 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/bacbus-interconnect-55mm-v2r3/bac-bacbus-interconnect-55mm-v2r3-schematic.pdf) | No | Yes, panelized (PCBWay) |

### Inhibits

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/inhibit-deployment-switch-v1r2/bac-inhibit-deployment-switch-v1r2-render.webp) | [Deployment Switch PCB](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/inhibit/deployment-switch) | `TESTING` | [inhibit-deployment-switch-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/inhibit-deployment-switch-v1r2) | v1r2 | 2026-12-13 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/inhibit-deployment-switch-v1r2/bac-inhibit-deployment-switch-v1r2-schematic.pdf) | Yes | No |

### RF

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/raw/branch/main/rf/antenna/s-band-cross-patch/docs/renders/assembly.webp) | [S-Band Cross Patch Antenna](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/rf/antenna/s-band-cross-patch) | `DEVELOPMENT` | – | v1r1 | Unreleased | – | – | – |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/rf-micromod-function-lr2021-v1r1/bac-rf-micromod-function-lr2021-v1r1-render.webp) | [MicroMod Function LR2021](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/rf/micromod-function-lr2021) | `TESTING` | [rf-micromod-function-lr2021-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/rf-micromod-function-lr2021-v1r1) | v1r1 | 2026-12-04 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/rf-micromod-function-lr2021-v1r1/bac-rf-micromod-function-lr2021-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |

### Network

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/network-ethernet-switch-v1r1/bac-network-ethernet-switch-v1r1-render.webp) | [Ethernet Switch](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/network/ethernet-switch) | `TESTING` | [network-ethernet-switch-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/network-ethernet-switch-v1r1) | v1r1 | 2026-12-05 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/network-ethernet-switch-v1r1/bac-network-ethernet-switch-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |

### Utilities

| Render | Board Name | Status | Latest Release | Version | Date | Schematic | BOM | Ordering Info |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-breadboard-v2r2/bac-utilities-breadboard-v2r2-render.webp) | [Utility Breadboard](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/utilities/breadboard) | `RELEASED` | [utils-breadboard-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-breadboard-v2r2) | v2r2 | 2026-11-06 | No | Yes | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-z-end-breadboard-v1r1/bac-utilities-z-end-breadboard-v1r1-render.webp) | [Z-End Breadboard](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/utilities/z-end-breadboard) | `TESTING` | [utils-z-end-breadboard-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-z-end-breadboard-v1r1) | v1r1 | 2026-11-06 | No | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-micromod-function-breadboard-v1r1/bac-utilities-micromod-function-breadboard-v1r1-render.webp) | [MicroMod Function Breadboard](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/utilities/micromod-function-breadboard) | `TESTING` | [utils-micromod-function-breadboard-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-micromod-function-breadboard-v1r1) | v1r1 | 2026-12-29 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-micromod-function-breadboard-v1r1/bac-utilities-micromod-function-breadboard-v1r1-schematic.pdf) | No | Yes (PCBWay) |
| ![render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-swd-breakout-v1r1/bac-utilities-swd-breakout-v1r1-render.webp) | [SWD Breakout](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/utilities/swd-breakout) | `TESTING` | [utils-swd-breakout-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/utils-swd-breakout-v1r1) | v1r1 | 2026-12-03 | [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/utils-swd-breakout-v1r1/bac-utilities-swd-breakout-v1r1-schematic.pdf) | Yes | Yes (PCBWay) |
<!-- --8<-- [end:board-index] -->

## Repository Notes

### LFS

Footprint 3D models are stored using LFS (large file storage). If you clone the repo without having LFS installed locally, you will get empty pointer files instead of 3D models. Please refer to the [Codeberg Docs](https://docs.codeberg.org/git/using-lfs/) on how to install and work with LFS.

### Pruning

On 2026-01-15, the repo was pruned to prevent bloat. Before that, a snapshot was stored in the public [archive repository](https://codeberg.org/buildacubesat-archive/bac-hardware).

## File Structure

Each board folder is structured like this; a few boards sit one level deeper, e.g. `bacbus/interconnect/20mm/` or `adcs/magnetorquer-placeholder-XY/1U/`:

```
<subsystem>/
  <board-name>/
    graphics/       # DXF edge cuts, preview renders, etc.
    kicad10/        # KiCad project files (older boards: kicad9/)
    docs/           # PDFs and such, if any are needed
    releases/       # One release summary per release (vXrX.md), with its test report
    README.md       # Board-specific documentation
```

## Schematics and BOMs

BAC schematics are kept thin on purpose: a symbol carries what identifies the part, and the part numbers for a build are looked up in the [component catalogs](resources/) when the BOM is generated. Opening a schematic, you will find far fewer fields than in most KiCad projects – nothing is missing. The EPS main board v2r4 was the first board done this way; the EPS modules, the battery contact PCB, the bacBus interconnects, both breadboards and the deployment switch followed. The MCU and CM5 carrier boards and the RF boards move over with their next revision.

Every part symbol carries these six fields: Reference, Value, Footprint, Datasheet, Description and `Manufacturer PN`.

- **Resistors and capacitors** carry a `Value` in R-notation (`4k7`, `0.1u`, `2u2`, `20m`, `60R4`) and a `Footprint` whose name contains the package (`R-0603`, `C-0603-0.1u`, `R-Shunt-0612-4T`); their `Manufacturer PN` stays empty. No manufacturer, part number, tolerance or rating is stored on the symbol.
- **All other parts in the BOM** carry value and footprint plus a `Manufacturer PN` that matches the part's catalog entry.
- **Items excluded from the BOM** – mounting holes, test points, fiducials, solder jumpers, sockets and headers that are not ordered – leave `Manufacturer PN` empty.
- **Parts that are not fitted** use KiCad's *Do not populate* attribute.
- **Where one footprint takes several parts** – the EPS module landing pad, populated with four 1 × 8 sockets – a `Qty per footprint` field says how many; the BOM quantities are multiplied by it.
- **Parts fitted in one build only** – the landing-pad sockets, dev only – carry a `Build` field (`dev` or `flight`); the other build's BOM lists them as DNP and a frozen project of that build gives them KiCad's DNP attribute.

Every board resolves to two builds from the same schematic:

- **dev** – commercial parts, mostly sourced at LCSC, for development and education builds.
- **flight** – qualified parts (AEC-Q, enhanced-product or space grade) where they exist, otherwise parts accepted for flight by a recorded decision.

The catalogs live in `resources/catalog/passives/`, `resources/catalog/ics/` and `resources/catalog/other/`. Their CSV files are the single source of truth for part numbers, ratings and supplier numbers (LCSC, DigiKey); each catalog's README explains how parts are picked. For passives, a dev part and its flight counterpart share value and package, so one value and footprint covers both builds. For ICs and other parts, the catalog names the flight candidate for the part fitted on the board, and says whether it drops in or needs a different footprint.

The BOMs are generated by `bac-kicad-generate-artifacts` from [bac-utils](https://github.com/buildacubesat/bac-utils). With its `[catalog]` setting pointing at the three `resources/catalog/` folders, it exports the schematic, resolves every line against the catalogs and writes a dev BOM, a flight BOM, a JLCPCB assembly file and an issues list for anything it could not resolve; `--freeze dev|flight` writes a copy of the project with that build's part numbers in every symbol and footprint (`<project>-frozen-<build>/`, for a release or an assembler). Frozen projects are not kept in the repository; the releases carry them – for now the dev build of the EPS main board, the EPS modules, the MCU carrier, the CM5 carrier and the deployment switch. Look there – or in the release BOMs – for manufacturer part numbers. `bac-kicad-maintain check . --catalog` checks the catalog files and regenerates the ICs' README tables from them.

Adding a part to a board: if the catalog has it, place the generic symbol (`bac R`, `bac C`, `bac R Shunt`) with its value and a BAC library footprint for the package, or the part's own symbol with its `Manufacturer PN`. If it doesn't, add it to the catalog first, following that catalog's README.

## Usage

* Use **KiCad 10** to open and edit the designs; it also opens the older KiCad 9 boards.
* Releases are hosted on Codeberg as tagged versions, one per board, and are ready for ordering from a fab house (PCBWay is recommended). Each carries the manufacturing files and, depending on the board, BOMs, an interactive BOM, a STEP model, a render, the schematic PDF and a frozen dev project.
* Boards follow a versioning scheme: `v<version>r<revision>[.<patch>]` (e.g. `v1r2` or `v3r4.1`).
* Release tags name the subsystem, the board and the version, e.g. `eps-main-board-v2r4`.

## Licensing

The designs and the documents that belong to them – schematics, layouts, READMEs, release notes and instruction files – are licensed under [CERN OHL-S 2.0](LICENSE). The magnetorquer placeholders XY 1U–3U and the hatch and PV panels, first published under CC BY-SA 4.0, were relicensed to CERN OHL-S 2.0 on 2026-11-13; copies downloaded before then stay usable under CC BY-SA 4.0. Forks may carry their own licenses.

Copyright (c) 2025–2026 nihil.space GmbH and Build a CubeSat contributors.

Every board carries its bac.page link on the silkscreen and in its schematic, layout, README and release; that link is the Source Location in the sense of CERN OHL-S 2.0.

The Build a CubeSat name and logo are not covered by this repository's licenses; see the [BAC Trademark Policy](https://github.com/buildacubesat/bac-design/blob/main/guides/bac-trademark-policy.md).

## Community

Have questions, suggestions, or bug reports? [Open an issue](https://codeberg.org/buildacubesat-project/bac-hardware/issues) or join [the Discord](https://bac.page/discord). Development is documented on [YouTube](https://youtube.com/@buildacubesat).

## Related Projects

* **[bac-structure](https://codeberg.org/buildacubesat-project/bac-structure)** – Mechanical and structural files
* **[bac-software](https://codeberg.org/buildacubesat-project/bac-software)** – Flight software for the SBC (NASA F Prime on Yocto Linux) and MCU carrier boards (Zephyr RTOS) (WIP)
* **[bac-docs](https://codeberg.org/buildacubesat-project/bac-docs)** – Onboarding guide, architecture overview, and project documentation (WIP)
* **[bac-utils](https://github.com/buildacubesat/bac-utils)** – BAC tools, including `bac-kicad-generate-artifacts` and `bac-kicad-maintain` used in this repository
* **[bac-design](https://github.com/buildacubesat/bac-design)** – The BAC guides, the Trademark Policy and the project checklists

## Contributing

Contributions are welcome – see [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).

## Supporting This Project

If you'd like to support BAC, consider these options:

* [Patreon](https://bac.page/patreon)
* [YouTube Membership](https://bac.page/youtube-join)
* [Ko-fi](https://bac.page/kofi)
* [PayPal](https://bac.page/paypal-donate)