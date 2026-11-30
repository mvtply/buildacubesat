# Coordinate Frame

BAC uses the coordinate system of the CubeSat Design Specification (CDS) 14.1: the origin is at the geometric center of the CubeSat, and the Zm face enters the dispenser first.

## Letters, Not Signs

Axes and faces are written with letters instead of signs: Xm, Xp, Ym, Yp, Zm, Zp – m for minus, p for plus, never -X or +Y. Letters stay legible in small or poorly printed text. In file names and command-line values they are lowercase: `xm`, `zp`.

## What Sits Where

| Side | Holds |
| --- | --- |
| Ym | bacBus A |
| Yp | bacBus B |
| Xp | Connectors that have to stay accessible |
| Zm | The face that enters the dispenser first |

Boards, structure parts and documents all use these names.
