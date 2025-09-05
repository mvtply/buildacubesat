# bac-structure

Structural designs for the Build a CubeSat project. Includes CAD files and associated data like info on manufacturing, fastener selection, adhesive recommendations and the like.

## Currently Designed in Fusion 360
The Fusion360 files are too large to host here, but you are welcome to them. Send me a message to <hello@buildacubesat.space> and I will send you a WeTransfer link. Until I redo the whole design in FreeCAD, the latest exported `.STEP` files are available under the [Releases](https://codeberg.org/buildacubesat-project/bac-structure/releases) section.

## Switch to FreeCAD NET December 2025
All of the designs in this repo will be redone in FreeCAD in late 2025. After this point, the Fusion 360 files will not be maintained any longer.

## State of Development
This project is very much in its early days. None of the hardware here is flight-ready, tested or certified in any way. It is in active development and I share my progress on the [YouTube channel](https://youtube.com/@buildacubesat) and upload the CAD files here.

## Structure Goals
- [CDS 14.1](https://www.cubesat.org/s/CDS-REV14_1-2022-02-09.pdf) compliant
- Modular kit
- 1U, 1.5U, 2U and 3U sizes (potential 6U expansion in 2026)
- Easy, pain free assembly and disassembly
- Minimize amount of tapped holes
- Minimize use of threadlocker
- No thread inserts (Helicoils, etc.)
- No dead weight
- Budget friendly
- Made of Aluminum 6061 with 304 / A2 stainless steel fasteners

## Fasteners
The idea here is to use as few tapped threads in aluminum as possible and use nuts and washers instead. For prototyping, any M3 hardware will do. For testing and flight, vibration resistant hardware like Bellevillle washers and Aerotight nuts are suggested as an alternative to thread locking adhesives. There will be a few spots that won't accomodate a nut; I work on figuring out how to mark them (this will probably be included in an improved version of this documentation further down the line).

## Recommended Hardware
### Socket Head Screws
- Development: ISO 14579 or ISO 14580, M3, Torx or Hex
- Flight: ISO 14580, M3, Torx, A2/304 stainless steel

### Nuts
- Development: ISO 4032, M3
- Flight: ISO 7042 or Aerotight Lock Nut, M3, A1 stainless steel

### Washers
- Development: ISO 7092
- Flight: DIN EN 16983 6mm OD Disc Spring Washers (Belleville Washer), A1 stainless steel

### Alignment Pins
- Development: 2.5mm brass or stainless steel rod, cut to 14mm
- Flight: ISO 2338 (DIN 7 h8) dowel pin, A1 stainless steel, 14-15mm

### Alignment Shims
- Development: 1 mm x 3 mm brass flat stock, cut to about 20 mm length
- Flight: TBD

## Fastener Lengths
- Rail to Board Clamp: 16mm (working on getting this down to 14)
- Rail to Board Clip (FDM): 14mm
- Rail to EPS Bay (nut): 14mm
- Rail to EPS Bay (threaded): 10mm
- EPS PCB to EPS Bay: 30mm
- Panel to Nut Plate: 8mm
- Panel to EPS Bay (threaded): 12mm (working on getting this up to 14)
- Panel to EPS Bay (nut): 14mm

## Note on PCB Module Fasteners
For M.2 modules and Raspberry Pi Compute Modules, M2.5 is commonly used. This is unfortunate, because keeping everything in M3 would be simpler, but at the moment there is no reasonable way around it (boring out the CM5 holes from 2.7mm to 3.2mm seems like an unnecessary risk). So for mounting M.2 modules, M2.5 x 4mm is used and for mounting the CM5 through its carrier to a heat sink, M2.5 x 8mm.

## Recommended Threadlockers
In some places, the use of nuts will not be possible. There, stacking the screws will be necessary for testing and flight. These are commonly used, low-outgassing thread adhesives:
- Vibra-Tite VC3
- Loctite 271
- 3M 2216

Please consult [outgassing.nasa.gov](https://outgassing.nasa.gov) for more info on the topic.
