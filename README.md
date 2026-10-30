# Build a CubeSat – Structure

_Build a CubeSat_ (BAC) is an effort to design an **affordable, accessible and available** open-source CubeSat ecosystem – modular hardware aimed at educators, researchers, enthusiasts and entrepreneurs seeking to participate in space exploration and the space economy. This repository holds the structural designs for the _Build a CubeSat_ architecture – rails, end pieces, the EPS bay, PCB mounting parts, side panels and inhibits – along with information on manufacturing, fastener selection, adhesives and thermal compounds.

For now, every design here is experimental and not flight-rated. The parts are intended for ground-based development, lab testing, high-altitude balloon experiments, and suborbital rockets – but the longer-term goal is a flight-qualified CubeSat kit, and that work is underway.

The part files are not stored in the repository itself: `.STEP` files and ordering instructions are published with each part's release in the [Codeberg release section](https://codeberg.org/buildacubesat-project/bac-structure/releases).

<!--
Development hardware is available as part of the Dev Kit: [product page](https://bac.page/[slug]).
-->

## Overview

* **Rails** – 1U, 1.5U, 2U, 3U and 4U
* **End Pieces** – End cap, end frame, end frame for antenna, and end plate
* **EPS Bay** – Bay, inserts, insert standoffs and a heatsink (WIP) for a pack of four 18650 cells; the battery contact PCBs release from bac-hardware
* **PCB Mounting** – PCB and mezzanine PCB outlines, PCB clamps, and 3D-printed PCB holders
* **Side Panels** – Solar panels (in development) and magnetorquer PCB placeholders (1U, 1.5U, 2U and 3U; the PCBs release from bac-hardware)
* **Inhibits** – Self-contained aluminum deployment switch that fits the switch pockets at the rail ends
* **Prototyping Tools** – Module volumes and deployment switch volume

## Structure Goals

* [CDS 14.1](https://www.cubesat.org/s/CDS-REV14_1-2022-02-09.pdf) compliant
* Modular kit
* 1U, 1.5U, 2U, 3U, and 4U sizes (potential 6U expansion in 2027)
* Easy, pain-free assembly and disassembly
* Minimize the number of tapped holes
* Minimize the use of threadlocker
* No thread inserts (Helicoils, etc.)
* No dead weight
* Budget-friendly
* Made of aluminum 6061-T6 with A2/304 stainless steel fasteners

## Status Labels

Each part carries one status label (BAC Project & Tooling Guide §2.11):

| Label | Meaning |
| --- | --- |
| `DEVELOPMENT` | Design in progress, no release; do not order |
| `TESTING` | Released for testing, or sample parts ordered; may change before release |
| `RELEASED` | Tested; works as expected |
| `DEPRECATED` | Works, but superseded; no further revisions |
| `DO NOT USE` | Known defect; do not build or order |
| `ARCHIVED` | Moved out of the repository; its releases remain |
| `EXTERNAL` | Third-party item; no design files in BAC |

## Parts Overview

Manufacturing files are attached to each part's release. Parts that are PCBs – the battery contact PCBs, the magnetorquer placeholders and the deployment switch PCB – release from bac-hardware, which holds their design files; the older PCB tags in this repository (`eps-battery-contact-pcb-v1r2`, `magnetorquer-*-v1r*`) are superseded.

### Rails

| Part | Status | Release | Version | Date | Files |
| --- | --- | --- | --- | --- | --- |
| Rail 1U | `RELEASED` | [rail-1U-v2r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/rail-1U-v2r1) | v2r1 | 2026-06-26 | STEP, PDF, 3MF (FDM), ordering (PCBWay) |
| Rail 1.5U | `RELEASED` | [rail-1.5U-v2r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/rail-1.5U-v2r1) | v2r1 | 2026-06-26 | STEP, PDF, 3MF (FDM), ordering (PCBWay) |
| Rail 2U | `RELEASED` | [rail-2U-v2r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/rail-2U-v2r1) | v2r1 | 2026-06-26 | STEP, PDF, 3MF (FDM), ordering (PCBWay) |
| Rail 3U | `RELEASED` | [rail-3U-v2r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/rail-3U-v2r1) | v2r1 | 2026-06-26 | STEP, PDF, 3MF (FDM), ordering (PCBWay) |
| Rail 4U | `RELEASED` | [rail-4U-v2r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/rail-4U-v2r1) | v2r1 | 2026-06-26 | STEP, PDF, 3MF (FDM), ordering (PCBWay) |

### EPS Bay

| Part | Status | Release | Version | Date | Files |
| --- | --- | --- | --- | --- | --- |
| EPS Bay | `RELEASED` | [eps-bay-v4r3](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/eps-bay-v4r3) | v4r3 | 2025-09-11 | STEP, PDF, ordering (PCBWay) |
| EPS Bay Insert | `RELEASED` | [eps-bay-insert-v3r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/eps-bay-insert-v3r1) | v3r1 | 2026-06-26 | STEP, PDF, STL (FDM), ordering (PCBWay) |
| EPS Bay Insert Standoff | `RELEASED` | [eps-bay-insert-standoff-v3r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/eps-bay-insert-standoff-v3r1) | v3r1 | 2025-09-11 | STEP, PDF, STL (FDM), ordering (PCBWay) |
| EPS Heatsink (WIP) | `TESTING` | [eps-heatsink-v1r0](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/eps-heatsink-v1r0) (pre-release) | v1r0 | 2025-03-15 | STEP |
| EPS Battery Contact PCB 18650 2S2P | `TESTING` | [eps-battery-contact-18650-2s2p-v2r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-battery-contact-18650-2s2p-v2r1) (bac-hardware) | v2r1 | 2026-05-07 | STEP, DXF and manufacturing files in bac-hardware |

### End Pieces

| Part | Status | Release | Version | Date | Files |
| --- | --- | --- | --- | --- | --- |
| End Cap | `RELEASED` | [end-cap-v1r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/end-cap-v1r1) | v1r1 | 2025-09-11 | STEP, PDF |
| End Frame | `RELEASED` | [end-frame-v1r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/end-frame-v1r1) | v1r1 | 2025-09-11 | STEP, PDF |
| End Frame for Antenna | `TESTING` | [end-frame-antenna-v1r2](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/end-frame-antenna-v1r2) (pre-release) | v1r2 | 2026-08-11 | STEP (no, single and dual bacBus), volume STEP |
| End Plate | `RELEASED` | [end-plate-v1r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/end-plate-v1r1) | v1r1 | 2025-09-11 | STEP, PDF |

### PCB Edge Cuts and Mounting

| Part | Status | Release | Version | Date | Files |
| --- | --- | --- | --- | --- | --- |
| PCB | `RELEASED` | [pcb-v3r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/pcb-v3r1) | v3r1 | 2026-01-22 | STEP, DXF, PDF |
| PCB Mezzanine with Standoff Mount | `TESTING` | [pcb-daughter-standoff-mount-v3r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/pcb-daughter-standoff-mount-v3r1) (pre-release) | v3r1 | 2026-01-22 | STEP, DXF, PDF |
| PCB Mezzanine with Rail Mount | `TESTING` | [pcb-daughter-rail-mount-v3r2](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/pcb-daughter-rail-mount-v3r2) (pre-release) | v3r2 | 2026-01-22 | STEP, DXF, PDF |
| PCB Clamp | `RELEASED` | [pcb-clamp-v1r6](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/pcb-clamp-v1r6) | v1r6 | 2026-01-22 | STEP (fixed and moving jaw) |
| PCB Holder FDM | `RELEASED` | [pcb-holder-fdm-v1r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/pcb-holder-fdm-v1r1) | v1r1 | 2026-01-22 | STL, 10 to 100 mm |

### Side Panels

| Part | Status | Release | Version | Date | Files |
| --- | --- | --- | --- | --- | --- |
| Solar Panel | `DEVELOPMENT` | – | – | – | – |
| Panel PCB PV | `DO NOT USE` | [panel-pcb-pv-v1r3](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/panel-pcb-pv-v1r3) (pre-release) | v1r3 | 2026-01-22 | STEP, DXF; redesign pending |
| Panel PCB Hatch | `DO NOT USE` | [panel-pcb-hatch-v1r3](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/panel-pcb-hatch-v1r3) (pre-release) | v1r3 | 2026-01-22 | STEP, DXF; redesign pending |
| Magnetorquer PCB Placeholder XY 1U | `RELEASED` | [adcs-magnetorquer-placeholder-xy-1U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-1U-v1r2) (bac-hardware) | v1r2 | 2025-04-03 | Manufacturing files in bac-hardware |
| Magnetorquer PCB Placeholder XY 1.5U | `RELEASED` | [adcs-magnetorquer-placeholder-xy-1.5U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-1.5U-v1r2) (bac-hardware) | v1r2 | 2025-04-03 | Manufacturing files in bac-hardware |
| Magnetorquer PCB Placeholder XY 2U | `RELEASED` | [adcs-magnetorquer-placeholder-xy-2U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-2U-v1r2) (bac-hardware) | v1r2 | 2025-04-03 | Manufacturing files in bac-hardware |
| Magnetorquer PCB Placeholder XY 3U | `RELEASED` | [adcs-magnetorquer-placeholder-xy-3U-v1r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/adcs-magnetorquer-placeholder-xy-3U-v1r2) (bac-hardware) | v1r2 | 2025-04-03 | Manufacturing files in bac-hardware |

### Inhibits

| Part | Status | Release | Version | Date | Files |
| --- | --- | --- | --- | --- | --- |
| Deployment Switch | `TESTING` | [deployment-switch-v1r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/deployment-switch-v1r1) (pre-release) | v1r1 | 2026-09-25 | STEP per part, PCB DXF and STEP, render |

### Prototyping Tools

| Part | Status | Release | Version | Date | Files |
| --- | --- | --- | --- | --- | --- |
| Module Volumes | `RELEASED` | [module-volume-v1r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/module-volume-v1r1) | v1r1 | 2026-01-22 | STEP, 10 to 100 mm |
| Deployment Switch Volume | `RELEASED` | [deployment-switch-volume-v1r1](https://codeberg.org/buildacubesat-project/bac-structure/releases/tag/deployment-switch-volume-v1r1) | v1r1 | 2026-08-05 | STEP |

<!--
## Masses

Structure mass per configuration, [what is included], against the typical maximum CubeSat mass in CDS 14.1 (2.2.10, Table 1).

| Configuration | Structure Mass | CDS 14.1 Typical Maximum |
| --- | --- | --- |
| 1U | [X] g | 2.00 kg |
| 1.5U | [X] g | 3.00 kg |
| 2U | [X] g | 4.00 kg |
| 3U | [X] g | 6.00 kg |
| 4U | [X] g | Deployer-specific |
-->

## Design Notes

### Coordinate System

The structure uses the CDS 14.1 coordinate system (2.2.1), with the origin at the geometric center of the CubeSat and the Zm face entering the dispenser first (2.2.2). Axes are written with letters instead of signs – Xm, Xp, Ym, Yp, Zm, Zp – which stays legible in small or poorly printed text. bacBus A sits on the Ym side and bacBus B on the Yp side. Connectors that need to stay accessible are placed on the Xp side.

### Material and Finish

All aluminum parts are made of 6061-T6. Development hardware is Type II anodized (MIL-A-8625) with a 15–20 µm coating. Flight hardware is hard anodized (Type III) with a 25–30 µm coating, as CDS 14.1 requires for aluminum surfaces in contact with the dispenser rails to prevent cold welding (2.2.13). Properly anodized rails typically also meet the recommended surface roughness of less than 1.6 µm (2.2.6).

### Rails

The rails come in 1U, 1.5U, 2U, 3U and 4U lengths. A PCB clamp or holder can be attached every 10 mm with bolts and nuts. Between two bolt holes, every 10 mm, the rails have an alignment slot. Alignment shims fit into these slots and into matching slots on the part being aligned, such as the EPS bay – this is the primary alignment mechanism. Each slot also coincides with a drilled alignment hole that takes an alignment pin, for modules designed to use pins.

Each rail has two deployment switch pockets, one at each end, and each pocket can be fitted with a deployment switch. The Zm and Zp end faces have holes for the switch plunger that keep the minimum rail end contact area required by CDS 14.1 (2.2.8).

The 4U rail size is not standardized in [CDS 14.1](https://www.cubesat.org/s/CDS-REV14_1-2022-02-09.pdf), but some deployers, such as [Exolaunch's EXOpod](https://exolaunch.com/exopod.html), support it at the same cost as 3U.

### EPS Bay

The current EPS bay and its associated parts (inserts, standoffs) are designed for a battery pack of four 18650 cells. The pack configuration is flexible and determined by the battery contact PCBs used (1S4P, 2S2P, 4S1P); the standard configuration is 2S2P. See the [EPS in bac-hardware](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/eps) for more.

### PCBs

The PCBs attach to the rails with PCB clamps or PCB holders and have provisions to connect to one or both bacBuses. Clamps and holders attach to the rails every 10 mm, with a PCB slot at each attachment hole and another midway between, so the maximum density is one PCB every 5 mm. Each PCB has two slots in each corner; wrapped with a short length of 3 mm or 1/8" polyimide tape, their outer edge can be used to tie down thin wire harnesses with GORE Tenera or another low-outgassing thread (see [Recommended Strain Relief Materials](#recommended-strain-relief-materials)).

The mezzanine PCBs mount atop a PCB with custom board-to-board connectors and are held either by PCB clamps or holders (rail mount) or by standoffs (standoff mount). The 40 × 40 mm standoff pattern is notional – any other spacing can be chosen.

### PCB Clamps vs. PCB Holders

PCB clamps are two-part assemblies that clamp down on the PCBs inserted into them to hold them securely in place. As a more affordable alternative for development, PCB holders can be 3D printed (10 to 100 mm models are available). These will not hold up in a high-vibration environment and do not conduct heat as well as the PCB clamps, but they suffice for benchtop prototyping.

### Side Panels

The current method of attaching the side panels has proven to be a major pain point during assembly. The electrical interface to the EPS board has been settled and will use pogo pins. The interface between side panel modules is still to be determined. As a first step, fixed-size, non-modular side panels in 1U, 1.5U, 2U, 3U and 4U are planned for release in Q4 2026; the modular version will follow later.

### Separation Mechanism

CDS 14.1 requires a separation mechanism when a CubeSat shares a dispenser with other CubeSats, typically placed on the Zm rail ends, with a guideline of less than 6.7 N of force and more than 2.5 mm of stroke (2.2.14). The plan is to repurpose the deployment switch for this: with the switch PCB left out, it can be fitted with a spring that provides the required force. This variant has not been designed yet and will follow.

### Module Volumes

The module volumes are starting points for custom modules that do not use PCB clamps or holders for attachment, which can make assembly more efficient in some scenarios. The deployment switch volume is the equivalent prototyping aid for the deployment switch.

### Part Naming

This graphic illustrates the taxonomy of the various structural parts.

![Structure Overview](./structure-overview-2026-02-08.webp)

## Switch to FreeCAD

All designs in this repo will be redone in FreeCAD in 2027. The switch was originally planned for Q3 2026 and has been pushed back to prioritize the Dev Kit release. Until then, the structure is designed in Fusion 360 and only `.STEP` files are provided. These can be found in the [Releases](https://codeberg.org/buildacubesat-project/bac-structure/releases) section.

## Assembly

An assembly guide will be published in [bac-docs](https://codeberg.org/buildacubesat-project/bac-docs).

<!--
Direct link once published: [Assembly Guide](URL)
-->

## Fasteners

The idea is to use as few tapped threads in aluminum as possible and rely on nuts and washers instead. For prototyping, any M3 hardware will do. For testing and flight, vibration-resistant hardware such as Belleville washers and Aerotight nuts is suggested as an alternative to thread-locking adhesives. A few locations will not accommodate a nut; work is ongoing to determine how to mark them, and this will be added to a later version of this documentation.

## Recommended Hardware

### Socket Head Bolts

* Development: ISO 14579 or ISO 14580 (Torx), or ISO 4762 (hex), M3
* Flight: ISO 14580, M3, Torx, A2-70 (304) stainless steel

### Nuts

* Development: ISO 4032, M3
* Flight: ISO 7042 or Aerotight lock nut, M3, A2/304 stainless steel

### Washers

* Development: ISO 7092
* Flight: DIN EN 16983, 6 mm OD disc spring washers (Belleville washers), A2/304 stainless steel

### Alignment Pins

* Development: 2.5 mm brass or stainless steel rod, cut to 14 mm
* Flight: ISO 2338 (DIN 7 h8) dowel pin, 2.5 mm, A2/304 stainless steel, 14–15 mm

### Alignment Shims

* Development: 1 mm × 3 mm brass flat stock, cut to approximately 20 mm length
* Flight: 1±0.05 mm × 3±0.5 mm × 20±1 mm precision steel gauge strip

### Thread Lubricant

* Development: Not required
* Flight: Braycote 601EF (PFPE vacuum grease) on bolt threads, to prevent galling in A2 bolt and nut joints

## Fastener Lengths

* Rail to PCB Clamp:
  * Development: 14 mm
  * Flight: 16 mm
* Rail to PCB Holder (FDM): 14 mm
* Rail to EPS Bay (nut): 14 mm
* Rail to EPS Bay (threaded): 10 mm
* Rail to End Frame / Cap / Plate: 14 mm
* EPS PCB to EPS Bay: 30 mm

### Due for Revision After the Side Panel Redesign

* Panel to EPS Bay (threaded): 12 mm
* Panel to EPS Bay (nut): 14 mm

## Tightening Torques

Starting values for the flight bolts listed above, with lubricated threads. These have not been confirmed by test yet.

| Joint | Torque |
| --- | --- |
| M3 A2-70 bolt into A2 nut | 0.7 Nm (TBC) |
| M3 A2-70 bolt into tapped aluminum 6061-T6 | 0.5 Nm (TBC) |

## PCB Module Fasteners

M.2 modules and Raspberry Pi Compute Modules commonly use M2.5 fasteners. Keeping everything at M3 would be simpler, but at present there is no reasonable way around it – boring out the CM5 holes from 2.7 mm to 3.2 mm seems like an unnecessary risk. M.2 modules are mounted with M2.5 × 4 mm bolts, and the CM5 is mounted through its carrier to a heat sink with M2.5 × 8 mm bolts.

## Recommended Threadlockers

In some locations, the use of nuts will not be possible. In those cases, threadlocking adhesives will be necessary for testing and flight. These are commonly used, low-outgassing options:

* Vibra-Tite VC-3
* Loctite 271
* 3M 2216 B/A (permanent)

## Recommended Strain Relief Materials

### Zip Ties

* Tefzel (ETFE)
* Halar (ECTFE)

### Thread

* GORE Tenera M1000/M1003 (ePTFE)
* Extremtextil Dyneema Size 40 (UHMWPE)

### Adhesives

* Epoxy: 3M 2216 B/A
* Silicone: Momentive RTV162Q (outgassing to be confirmed)

## Recommended Thermal Compounds

* Grease: Apiezon H
* Epoxy: 3M 2707 or 2810
* Silicone: Momentive TSE3281

## Outgassing Data

CDS 14.1 defines low-outgassing materials as having a total mass loss (TML) of at most 1.0% and collected volatile condensable material (CVCM) of at most 0.1% (2.1.7). For outgassing data on the materials above and alternatives, consult [outgassing.nasa.gov](https://outgassing.nasa.gov).

## Usage

* `.STEP` files and ordering instructions are provided with each part's release in the [Codeberg release section](https://codeberg.org/buildacubesat-project/bac-structure/releases). Native design files will follow with the [switch to FreeCAD](#switch-to-freecad).
* Parts follow a versioning scheme: `v<version>r<revision>[.<patch>]` (e.g. `v1r2` or `v3r4.1`).

## Licensing

The designs in this repository and the documents that belong to them are licensed under [CERN OHL-S 2.0](LICENSE). All earlier releases, first published under CC BY-SA 4.0, were relicensed to CERN OHL-S 2.0 on 2026-10-24; copies downloaded before then stay usable under CC BY-SA 4.0. While only `.STEP` files are released, they are the Source in the sense of CERN OHL-S 2.0; the FreeCAD files follow with the [switch to FreeCAD](#switch-to-freecad). Forks may carry their own licenses.

Copyright (c) 2025–2026 nihil.space GmbH and Build a CubeSat contributors.

The Build a CubeSat name and logo are not covered by this repository's licenses; see the [BAC Trademark Policy](https://github.com/buildacubesat/bac-design/blob/main/guides/bac-trademark-policy.md).

## Community

Have questions, suggestions, or bug reports? [Open an issue](https://codeberg.org/buildacubesat-project/bac-structure/issues) or join [the Discord](https://discord.gg/yeusgM75ys), where structure discussions happen in the `#structure` channel. Development is documented on [YouTube](https://youtube.com/@buildacubesat).

## Related Projects

* **[bac-hardware](https://codeberg.org/buildacubesat-project/bac-hardware)** – WIP: EPS, SBC and MCU carrier boards, panels, and the bacBus interconnect standard, created with KiCad
* **[bac-software](https://codeberg.org/buildacubesat-project/bac-software)** – WIP: Flight software for the SBC (NASA F Prime on Yocto Linux) and MCU carrier boards (Zephyr RTOS)
* **[bac-docs](https://codeberg.org/buildacubesat-project/bac-docs)** – WIP: Onboarding guide, architecture overview, and project documentation

## Contributing

Contributions to the _Build a CubeSat_ structure are highly appreciated! To keep things structured, here's how you can contribute:

### Fixes & Improvements to Existing Designs

If you're **fixing a bug, optimizing an existing design, or making incremental improvements**, please:

1. Create a **new feature branch** in this repository (`git checkout -b feature/your-feature-name`).
2. **Commit** your changes (`git commit -m 'Brief description of change'`).
3. **Push** to the branch (`git push origin feature/your-feature-name`).
4. Submit a **Pull Request (PR)** with a clear description of the changes. Keep your PRs focused – one fix or improvement per PR is ideal.

### New Designs & Community Contributions

* If you're designing something **new**, like a module, testing jig, expansion part, or an accessory:
    * **Create your own repository** (e.g., on Codeberg, GitHub, or another platform).
    * Feel free to **share a link** in our community discussions or open an issue to let us know about it!
    * If your project is relevant to the community, I will gladly **reference it in the docs**.

This approach helps keep the core project focused while encouraging community-driven innovation. Thanks for contributing!

## Supporting This Project

I am truly grateful for your insights about how these designs could be improved.

If you'd like to support the _Build a CubeSat_ project further, consider these options:

* [Patreon](https://bac.page/patreon)
* [YouTube Membership](https://bac.page/youtube-join)
* [Ko-fi](https://bac.page/kofi)
* [PayPal](https://bac.page/paypal-donate)