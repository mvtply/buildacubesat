# Assembly devkit-v1r2-2U-cm5

Size 2U, stage dev, rails 227 mm.

## Checks

- FAILED: antenna volume zm and board z-end breadboard zm overlap (7619.071 mm³)
- FAILED: antenna volume zp and board z-end breadboard zp overlap (7619.071 mm³)
- FAILED: eps bay insert -y top and board battery contact ym overlap (0.211 mm³)
- FAILED: eps bay insert +y top and board battery contact yp overlap (0.211 mm³)

## Parts

| Part file | Qty | Material | Mass each (g) |
| :-- | --: | :-- | --: |
| bac-rail-2U-chamfer-v3r1 | 4 | EN AW-6061-T6 (AlMg1SiCu) | 52.70 |
| bac-end-frame-antenna-v1r3 | 2 | EN AW-6061-T6 (AlMg1SiCu) | 34.02 |
| bac-eps-bay-18650-v5r5 | 1 | EN AW-6061-T6 (AlMg1SiCu) | 67.42 |
| bac-eps-bay-insert-18650-v4r2 | 4 | PLA, FDM | 8.74 |
| bac-eps-bay-insert-standoff-fdm-v3r2 | 4 | PLA, FDM | 0.29 |
| bac-eps-heatsink-upper-18650-v1r3 | 1 | Cu-OF (CW008A) | 386.60 |
| bac-eps-heatsink-lower-cm5-v1r2 | 1 | EN AW-6061-T6 (AlMg1SiCu) | 61.99 |
| bac-cell-dummy-18650-v1r2 | 4 | PLA, FDM | 21.13 |
| bac-pcb-holder-fdm-50mm-nut-v2r2 | 8 | PLA, FDM | 6.05 |

| Board | STEP | Placement |
| :-- | :-- | :-- |
| utility breadboard zp | bac-utilities-breadboard-v2r2-model.step | at (-150, 100, 79.26), rotate 0 |
| mcu carrier node 1 | bac-mcu-micromod-carrier-board-single-v1r1-model.step | at (-150, 100, 59.305), rotate 0 |
| mcu carrier node 2 | bac-mcu-micromod-carrier-board-single-v1r1-model.step | at (-150, 100, 39.305), rotate 0 |
| eps main board | bac-eps-main-board-v2r4-model.step | at (-150, 100, 14.225), rotate 0 |
| buck module | bac-eps-tpsm5d1806-buck-module-v2r3-model.step | at (-165, 85, 26.785), rotate 0 |
| charger module | bac-eps-bq25306-charger-module-v1r4-model.step | at (-135, 85, 26.785), rotate 0 |
| cm5 carrier | bac-sbc-cm5-carrier-board-v2r2-model.step | at (-150, 100, -30.72), rotate 0 |
| cm5 | CM5R5-3dsteps.step | at (-27.5, -20, -27.78), rotate 0 |
| utility breadboard zm | bac-utilities-breadboard-v2r2-model.step | at (-150, 100, -50.74), rotate 0 |
| battery contact ym | bac-eps-battery-contact-18650-2s2p-v2r2-ym-half-model.step | at (-150, 34.43, 113.8), rotate 180, tilt 90 |
| battery contact yp | bac-eps-battery-contact-18650-2s2p-v2r2-yp-half-model.step | at (-150, -34.43, -86.2), rotate 180, tilt -90 |
| interconnect 1 | bac-bacbus-interconnect-20mm-v2r3-model.step | at (-150.29, -37.645, 168.847), rotate 0, tilt 90 |
| interconnect 2 | bac-bacbus-interconnect-20mm-v2r3-model.step | at (-150.29, -37.645, 148.87), rotate 0, tilt 90 |
| interconnect 3 | bac-bacbus-interconnect-25mm-v2r3-model.step | at (-150.29, -37.645, 126.365), rotate 0, tilt 90 |
| interconnect 4 | bac-bacbus-interconnect-45mm-v2r3-model.step | at (-150.29, -37.645, 91.3375), rotate 0, tilt 90 |
| interconnect 5 | bac-bacbus-interconnect-20mm-v2r3-model.step | at (-150.29, -37.645, 58.885), rotate 0, tilt 90 |
| z-end breadboard zp | bac-utilities-z-end-breadboard-v1r1-model.step | at (-150, 100, 106.75), rotate 0 |
| z-end breadboard zm | bac-utilities-z-end-breadboard-v1r1-model.step | at (-150, -100, -106.75), rotate 0, tilt 180 |

Boards are not weighed and not checked against each other.

Reference bodies in the overlap check: bac-end-antenna-volume-v1r2.

## Screws (M3)

| Screw | Clamps | Into | Grip | Room | Length range | Stock |
| :-- | :-- | :-- | --: | --: | :-- | --: |
| rail Xm-Yp z -70 | rail Xm-Yp, pcb holder 2 Xm-Yp | nut in pcb holder 2 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Yp z -60 | rail Xm-Yp, pcb holder 2 Xm-Yp | nut in pcb holder 2 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Yp z -50 | rail Xm-Yp, pcb holder 2 Xm-Yp | nut in pcb holder 2 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Yp z -40 | rail Xm-Yp, pcb holder 2 Xm-Yp | nut in pcb holder 2 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Yp z -30 | rail Xm-Yp, pcb holder 2 Xm-Yp | nut in pcb holder 2 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Yp z -10 | rail Xm-Yp, eps bay | nut held by eps bay insert +y bottom | 9.54 | 4.95 | 12.9–14.5 | 14 |
| rail Xm-Yp z +0 | rail Xm-Yp | eps bay | 7.70 | 1.84 | 9.5–16.7 | 10 (thread only 1.84 long: holds the rails during assembly only (proven, Manuel 2026-12-05)) |
| rail Xm-Yp z +10 | rail Xm-Yp, eps bay | nut held by eps bay insert +y top | 9.54 | 4.95 | 12.9–14.5 | 14 |
| rail Xm-Yp z +40 | rail Xm-Yp, pcb holder 1 Xm-Yp | nut in pcb holder 1 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Yp z +50 | rail Xm-Yp, pcb holder 1 Xm-Yp | nut in pcb holder 1 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Yp z +60 | rail Xm-Yp, pcb holder 1 Xm-Yp | nut in pcb holder 1 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Yp z +70 | rail Xm-Yp, pcb holder 1 Xm-Yp | nut in pcb holder 1 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Yp z +80 | rail Xm-Yp, pcb holder 1 Xm-Yp | nut in pcb holder 1 Xm-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z -70 | rail Xm-Ym, pcb holder 2 Xm-Ym | nut in pcb holder 2 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z -60 | rail Xm-Ym, pcb holder 2 Xm-Ym | nut in pcb holder 2 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z -50 | rail Xm-Ym, pcb holder 2 Xm-Ym | nut in pcb holder 2 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z -40 | rail Xm-Ym, pcb holder 2 Xm-Ym | nut in pcb holder 2 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z -30 | rail Xm-Ym, pcb holder 2 Xm-Ym | nut in pcb holder 2 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z -10 | rail Xm-Ym, eps bay | nut held by eps bay insert -y bottom | 9.54 | 4.95 | 12.9–14.5 | 14 |
| rail Xm-Ym z +0 | rail Xm-Ym | eps bay | 7.70 | 1.84 | 9.5–16.7 | 10 (thread only 1.84 long: holds the rails during assembly only (proven, Manuel 2026-12-05)) |
| rail Xm-Ym z +10 | rail Xm-Ym, eps bay | nut held by eps bay insert -y top | 9.54 | 4.95 | 12.9–14.5 | 14 |
| rail Xm-Ym z +40 | rail Xm-Ym, pcb holder 1 Xm-Ym | nut in pcb holder 1 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z +50 | rail Xm-Ym, pcb holder 1 Xm-Ym | nut in pcb holder 1 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z +60 | rail Xm-Ym, pcb holder 1 Xm-Ym | nut in pcb holder 1 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z +70 | rail Xm-Ym, pcb holder 1 Xm-Ym | nut in pcb holder 1 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xm-Ym z +80 | rail Xm-Ym, pcb holder 1 Xm-Ym | nut in pcb holder 1 Xm-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z -70 | rail Xp-Ym, pcb holder 2 Xp-Ym | nut in pcb holder 2 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z -60 | rail Xp-Ym, pcb holder 2 Xp-Ym | nut in pcb holder 2 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z -50 | rail Xp-Ym, pcb holder 2 Xp-Ym | nut in pcb holder 2 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z -40 | rail Xp-Ym, pcb holder 2 Xp-Ym | nut in pcb holder 2 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z -30 | rail Xp-Ym, pcb holder 2 Xp-Ym | nut in pcb holder 2 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z -10 | rail Xp-Ym, eps bay | nut held by eps bay insert -y bottom | 9.54 | 4.95 | 12.9–14.5 | 14 |
| rail Xp-Ym z +0 | rail Xp-Ym | eps bay | 7.70 | 1.84 | 9.5–16.7 | 10 (thread only 1.84 long: holds the rails during assembly only (proven, Manuel 2026-12-05)) |
| rail Xp-Ym z +10 | rail Xp-Ym, eps bay | nut held by eps bay insert -y top | 9.54 | 4.95 | 12.9–14.5 | 14 |
| rail Xp-Ym z +40 | rail Xp-Ym, pcb holder 1 Xp-Ym | nut in pcb holder 1 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z +50 | rail Xp-Ym, pcb holder 1 Xp-Ym | nut in pcb holder 1 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z +60 | rail Xp-Ym, pcb holder 1 Xp-Ym | nut in pcb holder 1 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z +70 | rail Xp-Ym, pcb holder 1 Xp-Ym | nut in pcb holder 1 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Ym z +80 | rail Xp-Ym, pcb holder 1 Xp-Ym | nut in pcb holder 1 Xp-Ym | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z -70 | rail Xp-Yp, pcb holder 2 Xp-Yp | nut in pcb holder 2 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z -60 | rail Xp-Yp, pcb holder 2 Xp-Yp | nut in pcb holder 2 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z -50 | rail Xp-Yp, pcb holder 2 Xp-Yp | nut in pcb holder 2 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z -40 | rail Xp-Yp, pcb holder 2 Xp-Yp | nut in pcb holder 2 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z -30 | rail Xp-Yp, pcb holder 2 Xp-Yp | nut in pcb holder 2 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z -10 | rail Xp-Yp, eps bay | nut held by eps bay insert +y bottom | 9.54 | 4.95 | 12.9–14.5 | 14 |
| rail Xp-Yp z +0 | rail Xp-Yp | eps bay | 7.70 | 1.84 | 9.5–16.7 | 10 (thread only 1.84 long: holds the rails during assembly only (proven, Manuel 2026-12-05)) |
| rail Xp-Yp z +10 | rail Xp-Yp, eps bay | nut held by eps bay insert +y top | 9.54 | 4.95 | 12.9–14.5 | 14 |
| rail Xp-Yp z +40 | rail Xp-Yp, pcb holder 1 Xp-Yp | nut in pcb holder 1 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z +50 | rail Xp-Yp, pcb holder 1 Xp-Yp | nut in pcb holder 1 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z +60 | rail Xp-Yp, pcb holder 1 Xp-Yp | nut in pcb holder 1 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z +70 | rail Xp-Yp, pcb holder 1 Xp-Yp | nut in pcb holder 1 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| rail Xp-Yp z +80 | rail Xp-Yp, pcb holder 1 Xp-Yp | nut in pcb holder 1 Xp-Yp | 9.63 | 8.25 | 13.0–17.4 | 14 |
| end zm Xp-Yp | end zm | rail Xp-Yp | 7.50 | 7.00 | 12.0–14.0 | 14 |
| end zm Xp-Ym | end zm | rail Xp-Ym | 7.50 | 7.00 | 12.0–14.0 | 14 |
| end zm Xm-Ym | end zm | rail Xm-Ym | 7.50 | 7.00 | 12.0–14.0 | 14 |
| end zm Xm-Yp | end zm | rail Xm-Yp | 7.50 | 7.00 | 12.0–14.0 | 14 |
| end zp Xm-Yp | end zp | rail Xm-Yp | 7.50 | 7.00 | 12.0–14.0 | 14 |
| end zp Xm-Ym | end zp | rail Xm-Ym | 7.50 | 7.00 | 12.0–14.0 | 14 |
| end zp Xp-Ym | end zp | rail Xp-Ym | 7.50 | 7.00 | 12.0–14.0 | 14 |
| end zp Xp-Yp | end zp | rail Xp-Yp | 7.50 | 7.00 | 12.0–14.0 | 14 |
| eps bay standoff 1 | eps bay, eps bay insert +y bottom, eps bay insert +y top, eps bay standoff 1, eps heatsink upper, eps heatsink lower | nut under eps heatsink lower | 34.45 | 6.40 | 37.9–40.9 | 40 |
| eps bay standoff 2 | eps bay, eps bay insert -y bottom, eps bay insert -y top, eps bay standoff 2, eps heatsink upper, eps heatsink lower | nut under eps heatsink lower | 34.45 | 6.40 | 37.9–40.9 | 40 |
| eps bay standoff 3 | eps bay, eps bay insert +y bottom, eps bay insert +y top, eps bay standoff 3, eps heatsink upper, eps heatsink lower | nut under eps heatsink lower | 34.45 | 6.40 | 37.9–40.9 | 40 |
| eps bay standoff 4 | eps bay, eps bay insert -y bottom, eps bay insert -y top, eps bay standoff 4, eps heatsink upper, eps heatsink lower | nut under eps heatsink lower | 34.45 | 6.40 | 37.9–40.9 | 40 |

Grip: head to the thread or nut. Room: thread length, the gap for a nut or hex standoff, or nut pocket to the far face. Length range: from 4.5 engagement (thread in a part) or a nut + 2 pitches, up to 0.5 short of the next face (standoff bolts: up to 2 past the bay's bottom face).

## Mass

Structure: 963.9 g (printed parts as solid PLA).
Centre of gravity: x +0.01, y +0.05, z -6.38 mm.
CDS 14.1 for the whole CubeSat: at most 4.00 kg, centre of gravity within 2 cm in x and y and 4.5 cm in z.
