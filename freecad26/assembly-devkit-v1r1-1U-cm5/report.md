# Assembly devkit-v1r1-1U-cm5

Size 1U, stage dev, rails 113.5 mm.

## Checks

- FAILED: eps bay insert -y top and board battery contact ym overlap (0.211 mm³)
- FAILED: eps bay insert +y top and board battery contact yp overlap (0.211 mm³)
- FAILED: pcb clamp 1 moving-jaw-20mm Xm-Yp and board mcu carrier overlap (1.135 mm³)
- FAILED: pcb clamp 1 moving-jaw-20mm Xm-Ym and board mcu carrier overlap (1.135 mm³)
- FAILED: pcb clamp 1 moving-jaw-20mm Xp-Ym and board mcu carrier overlap (1.135 mm³)
- FAILED: pcb clamp 1 moving-jaw-20mm Xp-Yp and board mcu carrier overlap (1.135 mm³)
- FAILED: pcb clamp 2 moving-jaw-20mm Xm-Yp and board cm5 carrier overlap (1.268 mm³)
- FAILED: pcb clamp 2 moving-jaw-20mm Xm-Ym and board cm5 carrier overlap (1.268 mm³)
- FAILED: pcb clamp 2 moving-jaw-20mm Xp-Ym and board cm5 carrier overlap (1.268 mm³)
- FAILED: pcb clamp 2 moving-jaw-20mm Xp-Yp and board cm5 carrier overlap (1.268 mm³)

## Parts

| Part file | Qty | Material | Mass each (g) |
| :-- | --: | :-- | --: |
| bac-rail-1U-chamfer-v3r1 | 4 | EN AW-6061-T6 (AlMg1SiCu) | 25.64 |
| bac-end-plate-v2r1 | 1 | EN AW-6061-T6 (AlMg1SiCu) | 58.17 |
| bac-end-frame-v1r2 | 1 | EN AW-6061-T6 (AlMg1SiCu) | 32.93 |
| bac-eps-bay-18650-v5r5 | 1 | EN AW-6061-T6 (AlMg1SiCu) | 67.42 |
| bac-eps-bay-insert-18650-v4r2 | 4 | PLA, FDM | 8.74 |
| bac-eps-bay-insert-standoff-fdm-v3r2 | 4 | PLA, FDM | 0.29 |
| bac-eps-heatsink-upper-18650-v1r3 | 1 | Cu-OF (CW008A) | 386.60 |
| bac-eps-heatsink-lower-cm5-v1r2 | 1 | EN AW-6061-T6 (AlMg1SiCu) | 61.99 |
| bac-cell-dummy-18650-v1r2 | 4 | PLA, FDM | 21.13 |
| bac-pcb-clamp-fixed-jaw-20mm-v2r1 | 8 | EN AW-6061-T6 (AlMg1SiCu) | 2.98 |
| bac-pcb-clamp-moving-jaw-20mm-v2r1 | 8 | EN AW-6061-T6 (AlMg1SiCu) | 2.04 |

| Board | STEP | Placement |
| :-- | :-- | :-- |
| mcu carrier | bac-mcu-micromod-carrier-board-single-v1r1-model.step | at (-150, 100, 39.305), rotate 0 |
| eps main board | bac-eps-main-board-v2r4-no-module-sockets-model.step | at (-150, 100, 14.225), rotate 0 |
| buck module | bac-eps-tpsm5d1806-buck-module-v2r3-soldered-model.step | at (-165, 85, 15.865), rotate 0 |
| charger module | bac-eps-bq25306-charger-module-v1r4-soldered-model.step | at (-135, 85, 15.865), rotate 0 |
| cm5 carrier | bac-sbc-cm5-carrier-board-v2r2-model.step | at (-150, 100, -30.72), rotate 0 |
| cm5 | CM5R5-3dsteps.step | at (-27.5, -20, -27.78), rotate 0 |
| battery contact ym | bac-eps-battery-contact-18650-2s2p-v2r2-ym-half-model.step | at (-150, 34.43, 113.8), rotate 180, tilt 90 |
| battery contact yp | bac-eps-battery-contact-18650-2s2p-v2r2-yp-half-model.step | at (-150, -34.43, -86.2), rotate 180, tilt -90 |
| interconnect 3 | bac-bacbus-interconnect-25mm-v2r3-model.step | at (-150.29, -37.645, 126.365), rotate 0, tilt 90 |
| interconnect 4 | bac-bacbus-interconnect-45mm-v2r3-model.step | at (-150.29, -37.645, 91.3375), rotate 0, tilt 90 |

Boards are not weighed and not checked against each other.

## Screws (M3)

| Screw | Clamps | Into | Washers | Grip | Room | Length range | Stock |
| :-- | :-- | :-- | :-- | --: | --: | :-- | --: |
| rail Xm-Yp z -30 | rail Xm-Yp, pcb clamp 2 fixed-jaw-20mm Xm-Yp, pcb clamp 2 moving-jaw-20mm Xm-Yp | nut in pcb clamp 2 moving-jaw-20mm Xm-Yp | – | 11.38 | 6.50 | 14.8–17.4 | 16 |
| rail Xm-Yp z -10 | rail Xm-Yp, eps bay | nut held by eps bay insert +y bottom | head + nut | 10.04 | 4.95 | 13.9–15.0 | 14 |
| rail Xm-Yp z +0 | rail Xm-Yp | eps bay | head | 8.20 | 1.84 | 10.0–17.2 | 10 (thread only 1.80 engaged: holds the rails during assembly only (proven, Manuel 2026-12-05)) |
| rail Xm-Yp z +10 | rail Xm-Yp, eps bay | nut held by eps bay insert +y top | head + nut | 10.04 | 4.95 | 13.9–15.0 | 14 |
| rail Xm-Yp z +30 | rail Xm-Yp, pcb clamp 1 fixed-jaw-20mm Xm-Yp, pcb clamp 1 moving-jaw-20mm Xm-Yp | nut in pcb clamp 1 moving-jaw-20mm Xm-Yp | – | 11.38 | 6.50 | 14.8–17.4 | 16 |
| rail Xm-Ym z -30 | rail Xm-Ym, pcb clamp 2 fixed-jaw-20mm Xm-Ym, pcb clamp 2 moving-jaw-20mm Xm-Ym | nut in pcb clamp 2 moving-jaw-20mm Xm-Ym | – | 11.38 | 6.50 | 14.8–17.4 | 16 |
| rail Xm-Ym z -10 | rail Xm-Ym, eps bay | nut held by eps bay insert -y bottom | head + nut | 10.04 | 4.95 | 13.9–15.0 | 14 |
| rail Xm-Ym z +0 | rail Xm-Ym | eps bay | head | 8.20 | 1.84 | 10.0–17.2 | 10 (thread only 1.80 engaged: holds the rails during assembly only (proven, Manuel 2026-12-05)) |
| rail Xm-Ym z +10 | rail Xm-Ym, eps bay | nut held by eps bay insert -y top | head + nut | 10.04 | 4.95 | 13.9–15.0 | 14 |
| rail Xm-Ym z +30 | rail Xm-Ym, pcb clamp 1 fixed-jaw-20mm Xm-Ym, pcb clamp 1 moving-jaw-20mm Xm-Ym | nut in pcb clamp 1 moving-jaw-20mm Xm-Ym | – | 11.38 | 6.50 | 14.8–17.4 | 16 |
| rail Xp-Ym z -30 | rail Xp-Ym, pcb clamp 2 fixed-jaw-20mm Xp-Ym, pcb clamp 2 moving-jaw-20mm Xp-Ym | nut in pcb clamp 2 moving-jaw-20mm Xp-Ym | – | 11.38 | 6.50 | 14.8–17.4 | 16 |
| rail Xp-Ym z -10 | rail Xp-Ym, eps bay | nut held by eps bay insert -y bottom | head + nut | 10.04 | 4.95 | 13.9–15.0 | 14 |
| rail Xp-Ym z +0 | rail Xp-Ym | eps bay | head | 8.20 | 1.84 | 10.0–17.2 | 10 (thread only 1.80 engaged: holds the rails during assembly only (proven, Manuel 2026-12-05)) |
| rail Xp-Ym z +10 | rail Xp-Ym, eps bay | nut held by eps bay insert -y top | head + nut | 10.04 | 4.95 | 13.9–15.0 | 14 |
| rail Xp-Ym z +30 | rail Xp-Ym, pcb clamp 1 fixed-jaw-20mm Xp-Ym, pcb clamp 1 moving-jaw-20mm Xp-Ym | nut in pcb clamp 1 moving-jaw-20mm Xp-Ym | – | 11.38 | 6.50 | 14.8–17.4 | 16 |
| rail Xp-Yp z -30 | rail Xp-Yp, pcb clamp 2 fixed-jaw-20mm Xp-Yp, pcb clamp 2 moving-jaw-20mm Xp-Yp | nut in pcb clamp 2 moving-jaw-20mm Xp-Yp | – | 11.38 | 6.50 | 14.8–17.4 | 16 |
| rail Xp-Yp z -10 | rail Xp-Yp, eps bay | nut held by eps bay insert +y bottom | head + nut | 10.04 | 4.95 | 13.9–15.0 | 14 |
| rail Xp-Yp z +0 | rail Xp-Yp | eps bay | head | 8.20 | 1.84 | 10.0–17.2 | 10 (thread only 1.80 engaged: holds the rails during assembly only (proven, Manuel 2026-12-05)) |
| rail Xp-Yp z +10 | rail Xp-Yp, eps bay | nut held by eps bay insert +y top | head + nut | 10.04 | 4.95 | 13.9–15.0 | 14 |
| rail Xp-Yp z +30 | rail Xp-Yp, pcb clamp 1 fixed-jaw-20mm Xp-Yp, pcb clamp 1 moving-jaw-20mm Xp-Yp | nut in pcb clamp 1 moving-jaw-20mm Xp-Yp | – | 11.38 | 6.50 | 14.8–17.4 | 16 |
| end zm Xp-Yp | end zm | rail Xp-Yp | head | 8.00 | 7.00 | 12.5–14.5 | 14 |
| end zm Xp-Ym | end zm | rail Xp-Ym | head | 8.00 | 7.00 | 12.5–14.5 | 14 |
| end zm Xm-Ym | end zm | rail Xm-Ym | head | 8.00 | 7.00 | 12.5–14.5 | 14 |
| end zm Xm-Yp | end zm | rail Xm-Yp | head | 8.00 | 7.00 | 12.5–14.5 | 14 |
| end zp Xm-Yp | end zp | rail Xm-Yp | head | 8.00 | 7.00 | 12.5–14.5 | 14 |
| end zp Xm-Ym | end zp | rail Xm-Ym | head | 8.00 | 7.00 | 12.5–14.5 | 14 |
| end zp Xp-Ym | end zp | rail Xp-Ym | head | 8.00 | 7.00 | 12.5–14.5 | 14 |
| end zp Xp-Yp | end zp | rail Xp-Yp | head | 8.00 | 7.00 | 12.5–14.5 | 14 |
| eps bay standoff 1 | eps bay, eps bay insert +y bottom, eps bay insert +y top, eps bay standoff 1, eps heatsink upper, eps heatsink lower | nut under eps heatsink lower | head | 34.95 | 6.40 | 38.4–41.4 | 40 |
| eps bay standoff 2 | eps bay, eps bay insert -y bottom, eps bay insert -y top, eps bay standoff 2, eps heatsink upper, eps heatsink lower | nut under eps heatsink lower | head | 34.95 | 6.40 | 38.4–41.4 | 40 |
| eps bay standoff 3 | eps bay, eps bay insert +y bottom, eps bay insert +y top, eps bay standoff 3, eps heatsink upper, eps heatsink lower | nut under eps heatsink lower | head | 34.95 | 6.40 | 38.4–41.4 | 40 |
| eps bay standoff 4 | eps bay, eps bay insert -y bottom, eps bay insert -y top, eps bay standoff 4, eps heatsink upper, eps heatsink lower | nut under eps heatsink lower | head | 34.95 | 6.40 | 38.4–41.4 | 40 |

Grip: head to the thread or nut, with the washers (0.5 each). Room: thread length, the gap for a nut or hex standoff, or nut pocket to the far face. Length range: from 4.5 engagement (thread in a part) or a nut + 2 pitches, up to 0.5 short of the next face (standoff bolts: up to 2 past the bay's bottom face).

## Fasteners per Build

| Fastener | Qty |
| :-- | --: |
| M2.5 × 5 | 4 |
| M2.5 washer | 4 |
| M3 × 10 | 4 |
| M3 × 14 | 16 |
| M3 × 16 | 8 |
| M3 × 40 | 4 |
| M3 nut | 20 |
| M3 washer | 32 |

M3 joints from the screw check, washers as in the Dev Kit assembly guide. Board fasteners (not modelled) for: mcu carrier, cm5 carrier.
M3 × 40: the standoff bolts through the split heatsink; no Dev Kit BOM has them yet.

## Mass

Structure: 870.5 g (printed parts as solid PLA).
Centre of gravity: x +0.02, y +0.01, z -8.73 mm.
CDS 14.1 for the whole CubeSat: at most 2.00 kg, centre of gravity within 2 cm in x and y and 2 cm in z.
