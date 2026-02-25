# bac-structure

Structural designs for the Build a CubeSat project. Includes CAD files and associated data such as information on manufacturing, fastener selection, adhesive recommendations, and the like.

## Overview

### Files
For manufacturing, `.STEP` files can be found in the [Releases](https://codeberg.org/buildacubesat-project/bac-structure/releases) section. See [Switch to FreeCAD](#Switch-to-FreeCAD-–-Q3-2026) for information on design files.

### EPS Bay
The current EPS Bay and associated parts (inserts, standoffs) are designed to connect to a battery pack consisting of four 18650 batteries. The battery pack configuration is flexible and determined by the battery contact PCBs used (1s4p, 2s2p, 4s1p).

### PCBs
The **Main PCB** is designed to attach to the rails with Board Clamps or Board Holders and features provisions to connect to one or both bacBus buses. On each corner, it features two slots, the outer edge of which can be wrapped with a short length of 3 mm or 1/8" polyimide tape and then used to tie down thin wire harnesses with some GORE TENERA or other low-outgassing yarn.

The Mezzanine PCBs are designed to mount atop a Main PCB with custom board-to-board connectors and either attach to Board Holders / Clamps as well or use standoffs. The 40 × 40 mm standoff pattern is notional – any other spacing can be chosen.

### Board Holder vs. Board Clamps
Board Clamps are two-part assemblies that clamp down on the PCBs inserted into them to hold them securely in place. As a more affordable way of holding PCBs, Board Holders can be 3D printed for use during development (10 to 100 mm models are available). These will not hold up in a high-vibration environment, and they will not offer the same heat conduction capabilities as the Board Clamps, but they suffice for benchtop prototyping.

### 4U Rails
The 4U rail size is not standardised in [CDS 14.1](https://www.cubesat.org/s/CDS-REV14_1-2022-02-09.pdf), but some deployers, like [Exolaunch's EXOpod](http://exolaunch.com/exopod.html), support that size at the same cost as 3U.

### Module Volumes
These are intended as starting points for custom modules that do not use Board Clamps or Board Holders for attachment (which may be favourable for more efficient assembly in some scenarios).

### Part Naming
This graphic illustrates the taxonomy of the various structural parts.

![Structure Overview](./structure-overview-2026-02-08.webp)

## Switch to FreeCAD – Q3 2026
All designs in this repo will be redone in FreeCAD in the third quarter of 2026. Currently, the structure is designed in Fusion 360, but due to the imminent switch, only `.STEP` files are provided for the moment. These can be found in the [Releases](https://codeberg.org/buildacubesat-project/bac-structure/releases) section.

## State of Development
<<<<<<< Updated upstream
This project is very much in its early days. None of the hardware here is flight-ready, tested, or certified in any way. It is in active development, and I share my progress on the [YouTube channel](https://youtube.com/@buildacubesat) and upload the CAD files here.

## Note on the Side Panels
The current method of attaching the side panels has proven to be a major pain point during assembly. While the panel dimensions – and likely the pin/receptacle interface between them – will remain the same, a new mechanical interface with the rest of the structure is needed. Additionally, switching to pogo pins for the electrical connection to the EPS board is under evaluation. Given the number of pending design changes elsewhere in the architecture, this issue is expected to be resolved in Q4 2026.
=======
This project is in its early days. None of the hardware here is flight-ready. Subscribe to the [YouTube channel](https://www.youtube.com/@buildacubesat) for regular updates and [join the Discord](https://discord.gg/yeusgM75ys) for current discussions in the #structure channel.
>>>>>>> Stashed changes

## Structure Goals
* [CDS 14.1](https://www.cubesat.org/s/CDS-REV14_1-2022-02-09.pdf) compliant
* Modular kit
* 1U, 1.5U, 2U, 3U, and 4U sizes (potential 6U expansion in 2027)
* Easy, pain-free assembly and disassembly
* Minimise the number of tapped holes
* Minimise the use of threadlocker
* No thread inserts (Helicoils, etc.)
* No dead weight
* Budget-friendly
* Made of Aluminium 6061 with 304 / A2 stainless steel fasteners

## Fasteners
The idea is to use as few tapped threads in aluminium as possible and instead rely on nuts and washers. For prototyping, any M3 hardware will do. For testing and flight, vibration-resistant hardware such as Belleville washers and Aerotight nuts is suggested as an alternative to thread-locking adhesives. There will be a few locations that will not accommodate a nut; work is ongoing to determine how to mark them (this will likely be included in an improved version of this documentation later on).

## Recommended Hardware

### Socket Head Screws
* Development: ISO 14579 or ISO 14580, M3, Torx or Hex
* Flight: ISO 14580, M3, Torx, A2/304 stainless steel

### Nuts
* Development: ISO 4032, M3
* Flight: ISO 7042 or Aerotight lock nut, M3, A1 stainless steel

### Washers
* Development: ISO 7092
* Flight: DIN EN 16983, 6 mm OD disc spring washers (Belleville washers), A1 stainless steel

### Alignment Pins
* Development: 2.5 mm brass or stainless steel rod, cut to 14 mm
* Flight: ISO 2338 (DIN 7 h8) dowel pin, A1 stainless steel, 14–15 mm

### Alignment Shims
* Development: 1 mm × 3 mm brass flat stock, cut to approximately 20 mm length
* Flight: TBD

## Fastener Lengths
* Rail to Board Clamp:
  * Development: 14 mm
  * Flight: 16 mm
* Rail to Board Holder (FDM): 14 mm
* Rail to EPS Bay (nut): 14 mm
* Rail to EPS Bay (threaded): 10 mm
* Rail to End Frame / Cap / Plate: 14 mm
* EPS PCB to EPS Bay: 30 mm

### Due for revision after panel redesign
* Panel to EPS Bay (threaded): 12 mm
* Panel to EPS Bay (nut): 14 mm

## Note on PCB Module Fasteners
For M.2 modules and Raspberry Pi Compute Modules, M2.5 fasteners are commonly used. This is unfortunate, as keeping everything at M3 would be simpler, but at present there is no reasonable way around it (boring out the CM5 holes from 2.7 mm to 3.2 mm seems like an unnecessary risk). For mounting M.2 modules, M2.5 × 4 mm screws are used, and for mounting the CM5 through its carrier to a heat sink, M2.5 × 8 mm.

## Recommended Threadlockers
In some locations, the use of nuts will not be possible. In those cases, threadlocking adhesives will be necessary for testing and flight. These are commonly used, low-outgassing options:

* Vibra-Tite VC-3
* Loctite 271
* 3M 2216

## Recommended Strain Relief Materials

### Zip Ties
* Tefzel (ETFE)
* Halar (ECTFE)

### Yarn
* GORE Tenera (ePTFE)

### Adhesives
* Epoxy: 3M 2216
* Silicone: Momentive RTV162Q (outgassing to be confirmed)

## Recommended Thermal Compounds
* Grease: Apiezon H
* Epoxy: 3M 2707 or 2810
* Silicone: Momentive TSE3281

## Outgassing Data
Please consult [outgassing.nasa.gov](https://outgassing.nasa.gov) for more information on the topic.