# bac-structure

Structural designs for the Build a CubeSat project. Includes CAD files and associated data like info on manufacturing, fastener selection, adhesive recommendations and the like.

## State of Development
This project is very much in its early days. None of the hardware here is flight-ready, tested or certified in any way. It is in active development and I share my progress on the [YouTube channel](https://youtube.com/@buildacubesat) and upload the CAD files here.

## Structure Goals
- [CDS 14.1](https://www.cubesat.org/s/CDS-REV14_1-2022-02-09.pdf) compliant
- Modular kit
- 1U, 1.5U, 2U and 3U sizes (_currently only working on 2U, other sizes will follow_)
- Easy, painfree assembly and disassembly
- Minimize amount of tapped holes
- Minimize use of threadlocker
- No thread inserts (Helicoils, etc.)
- No dead weight
- Budget friendly
- Made of Aluminum 6061 with 304 / A2 stainless steel fasteners

## Fusion 360 Files
As the Fusion 360 binary files are a bit large to host in a repo, please find them in this [Google Drive folder.](https://drive.google.com/drive/folders/121H3C5MyR6n7KIVES_ab2pRghvGFebbP?usp=sharing).

## Fasteners
The idea here is to use as few tapped threads in aluminum as possible and use nuts and washers instead. For prototyping, any M3 hardware will do. For testing and flight, vibration resistant hardware like Bellevillle washers and Aerotight nuts are suggested as an alternative to thread locking adhesives.

## Recommended Hardware
### Socket Head Screws
- Development: ISO 14579 or ISO 14580, M3, Torx or Hex
- Flight: ISO 14580, M3, Torx, A2/304 Stainless Steel

### Nuts
- Development: ISO 4032
- Flight: ISO 7042 or Aerotight Lock Nut, M3, A2/304 Stainless Steel

### Washers
- Development: ISO 7092
- Flight: DIN EN 16983 6mm OD Disc Spring Washers (Belleville Washer), A2/304 Stainless Steel

### Dowel Pins
- Development: 2.5mm brass or stainless steel rod, cut to 14-16mm
- Flight: ISO 2338 dowel pin, A2 stainless, 15mm

### Alignment Shims
- 1 mm x 3 to 5 mm brass flat stock, cut to about 20 mm length.

## Fastener Lengths
- Rail to board clamp: 18mm
- Rail to EPS bolt: 14mm

## Recommended Threadlockers
In some places, the use of nuts will not be possible. There, stacking the screws will be necessary for testing and flight. These are commonly used, low-outgassing thread adhesives:
- Vibra-Tite VC3
- Loctite 271
- 3M 2216

Please consult <outgassing.nasa.gov> for more info on the topic.
