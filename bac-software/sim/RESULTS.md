# 2U simulation: first round of results

December 1, 2026, on the lab server, updated on December 3 with the reference configuration of the demo mission, the charge window of the charger and a thermal model with the battery pack, and on December 7 with the finish of each face, plan A (the CM5 warming the pack through a heatsink), payload duty cycles, the hot side and the EPS firmware of `main` with #306, and on December 10 with the sweep of the joint between the split heat sink and the EPS bay that #313 asks for, and on December 13 with the sweep of the cradles that the review of #322 asks for, and on December 17 with the reference orbit of #336, 525 km sun synchronous, next to the 450 km of TN-002, which stays as its low bound. The plan is in [`PLAN.md`](PLAN.md), and [`README.md`](README.md) says how to run everything again.

## How to view

- **Viewer.** After `run_all.sh`, double click [`viewer/open.cmd`](viewer/open.cmd) or serve `viewer/` as in [`README.md`](README.md).
  - It serves the folder at `http://127.0.0.1:8765` and opens the browser.
  - Opened straight from disk, Chrome blocks the Cesium workers without a warning and the globe does not show.
  - The page shows
    - a globe with the orbit, the shadow of the Earth at the simulated time and the line to Bern during passes
    - the 2U in 3D, tumbling, with arrows to the Sun, the Earth and Bern and the power of each face
    - the charts, synchronized with the clock
    - the comparison of the 58 scenarios and a table with them and the 81 study runs, which the run list names
  - Pick the scenario at the top. The timeline of the globe drives everything else.
- **Vizard.** `build/out/vizard-sso525/bac2u_sso525.bin` holds 6 h of the reference orbit. Vizard is the 3D viewer of Basilisk, under the ISC license, and can be downloaded from the AVS Lab site.

## What was simulated

**Tools**
- **Basilisk 2.12.2.** Dynamics with J2 and DE430 ephemerides, free tumble at 5°/s, conical eclipse with penumbra, the four panels, the battery, the loads of each node, the Bern station and a thermal model of the structure and the battery pack.
- **Skyfield with SGP4.** Pass prediction, as a TLE would give it in operations, and the cross-check of the orbits.
- **Renode 1.16.1 and 1.17.1.** The real EPS firmware, with new sensor models.

**The 2U** is described in the data sheet [`bac2u.json`](bac2u.json), with the source of every number.
- Values that come from a measurement, a datasheet or a project document say so.
- The rest are assumptions, namely the loads, the full panel, the battery curve, the thermal model and the battery heater.

**Three orbits**
- Sun synchronous at 525 km and 97.5°, the ascending node at 10:30 local time, the reference orbit of all tools (#336).
- Sun synchronous at 450 km with the same crossing, the TN-002 orbit, the low bound of the reference orbit, with the shortest life and the longest eclipses of the two. The study runs stay on it.
- An orbit like the ISS one, at 410 km and 51.6°.

**Two panel sets**
- v1, the reference configuration of the demo mission (bac-hardware #129). Four boards of two SM141K10TF in series on each long face (2s4p), and three on Xm, where a hatch is assumed to be conservative (2s3p).
- Full, an assumption of 4.5 W per face, as an upper bound only.

**The charger and the battery temperature**
- The BQ25306 of the charger module v1r4 stops charging while the NTC on the pack reads below −0.1 °C or above 45.0 °C, and resumes above 4.8 °C or below 43.5 °C. These are the thresholds of the data sheet (SLUSDC7A p. 10) with the divider of the module, 4k53 and 23k2, and the 103AT-2 curve. The limits of the data sheet move them by about 2 °C.
- The EPS has no power path. While charging is suspended no panel power reaches the loads either, so the simulation takes the panels off.
- The pack is a node of its own, 250 J/K, coupled to the structure by 0.05 W/K, both assumptions. Its PEEK mount takes little by conduction, but the pack still sees the structure by radiation, so the coupling needs a measurement (bac-hardware #144).
- The EPS v2r4 and the battery boards have no heater. The heater runs add one of 2 W with a thermostat between 5 and 8 °C on the pack, switched by the EPS, so it is off in UVLO.

**The finish of each face** (`thermal.finishes` in `bac2u.json`, from the review of #295)
- As built, the default. Each long face carries its v1 cells on 1.6 mm FR4 with white solder mask, between two rails 8.5 mm wide with black Type III anodization. Each Z end is a deployable antenna plate with black Type II anodization.
- Each surface has its absorptivity and emissivity with its source. The cells take 0.87 and 0.93, measured on cells without cover glass at TU Delft in 2026. White mask takes 0.33 and 0.86, black mask 0.87 and 0.92, from the same measurements. The black anodizations take 0.90 and 0.86 (Type III) and 0.72 and 0.85 (Type II), from NASA/TP-2005-212792. Bare ENIG takes 0.30 and 0.04, an assumption between gold and electroless nickel in that table.
- Over the whole 2U this gives an absorptivity to emissivity ratio of 0.81, below the 0.875 of the single surface assumed until December 3. The cells cover most of the long faces and radiate well.
- Four other finishes swap surfaces. Black mask instead of white (0.94), bare ENIG instead of the mask (1.03), bare ENIG with Alodine on the Z plates (1.17), and the single surface of the first round (0.875), which gives the summaries of December 3 to 4e-15.

**Plan A and the payload**
- Plan A is a copper heatsink between the CM5 and the pack. The CM5 becomes a node of its own, 60 J/K with about 100 g of copper, coupled to the structure by 0.1 W/K through its carrier and by radiation, and to the pack by the conductance of the heatsink, which the runs sweep from 0.1 to 1.0 W/K. Every watt the CM5 draws is heat in that node. All three values wait for the cross section of the heatsink. Three runs take the battery heater and a CM5 task of 25%, with plan A at 0, 0.3 and 1.0 W/K, and two insulate the pack and the CM5 from the structure, at 0.02 W/K each, with plan A at 1.0 W/K.
- A CM5 task of 25% or 50% of each orbit adds to the passes (`--cm5-duty`), and LOW_POWER still sheds it.
- The hot side runs on the ISS like orbit with its node turned so that the Sun stands 74° from the orbit plane in the middle of the week, 65.5° at the start and 66.4° at the end, with no eclipse from 36 h to 138 h (`iss_hot`). The finish is bare ENIG, the warmest option, and the CM5 draws 6.7 W during its task, the stress figure of a passively cooled CM5 in a published review.

**Five energy policies** (the name used by `--policy` is in parentheses)
- Today's firmware (`current_fw`). The CM5 stays on and nothing is shed.
- MCUs only (`mcus_only`). The CM5 never powers on.
- CM5 only during passes (`cm5_passes`).
- Passes with LOW_POWER (`low_power`), which enters at 7.30 V and leaves at 7.55 V.
- Sleep (`sleep`), the previous one with the MCUs sleeping between tasks.

Each policy also runs with the battery heater on the v1 panel. That makes 45 scenarios of 7 days and 13 seasons of 60 days, all with the finish as built, and 81 study runs of 7 days on the 450 km orbit for the finishes, the coupling of the pack, plan A, the hot side and the joint and the cradles of the split heat sink. [`run_all.sh`](run_all.sh) runs all of them, and their summaries are in [`results/`](results/).

## Fidelity

- **Basilisk against Skyfield.** Two independent propagators, starting from the same state, agree over 7 days on the 450 km sun synchronous orbit.
  - 215 eclipse entries and exits (107 eclipses). The mean difference per day is between −5.1 s and −0.2 s, and the largest is 10.1 s, which is the sampling step.
  - 80 rises and sets at 0° (40 passes). The mean difference per day is between −4.5 s and −0.6 s. The largest is 23.7 s, because near the horizon the elevation changes slowly and the 10 s sampling weighs more.
  - The ISS like orbit gives the same picture, with 217 eclipse entries and exits and 88 rises and sets.
- **Passes over Bern at 450 km.** 3.3 per day and 17.2 min of contact above 10°. TN-002 computed 3.4 and 18.1 min with another tool.
- **The reference orbit at 525 km** gives the same picture against Skyfield, with 212 eclipse entries and exits, a mean difference per day between −4.5 s and 0.0 s and at most 10.0 s, and 84 rises and sets at 0°, with means between −3.6 s and −0.4 s. The largest is 38.9 s, for the same reason as above. Over Bern it gives 3.7 passes per day and 21.7 min of contact above 10°.
- **UHF.** The useful rate was fitted to reproduce the 3221 kB per day of TN-002. The simulation gave 3064 kB per day, with the CM5 on in every pass.

## Energy results

All runs below take the finish as built unless the table says otherwise.

| Scenario (7 days) | Mean generation | Panels could give | Mean load | Minimum charge | UVLO trips | Hours in UVLO | Charging suspended | CM5 per day | Data per day |
|---|---|---|---|---|---|---|---|---|---|
| SSO 525, v1, today's firmware | 0.02 W | 1.26 W | 0.17 W | 21% | 1 | 160 of 168 | 98% | 1.2 h | 0.1 MB |
| SSO 525, v1, MCUs only | 0.02 W | 1.26 W | 0.17 W | 20% | 1 | 115 of 168 | 98% | 0.0 h | 0.0 MB |
| SSO 525, v1, CM5 during passes | 0.02 W | 1.26 W | 0.16 W | 23% | 1 | 134 of 168 | 98% | 0.3 h | 1.0 MB |
| SSO 525, v1, with LOW_POWER | 0.02 W | 1.26 W | 0.17 W | 20% | 1 | 116 of 168 | 98% | 0.2 h | 0.6 MB |
| SSO 525, v1, sleep | 0.02 W | 1.26 W | 0.17 W | 20% | 1 | 22 of 168 | 98% | 0.4 h | 1.3 MB |
| SSO 525, v1, today's firmware, heater | 0.08 W | 1.26 W | 0.22 W (heater 0.03) | 22% | 1 | 158 of 168 | 94% | 1.4 h | 0.1 MB |
| SSO 525, v1, MCUs only, heater | 1.26 W | 1.26 W | 1.39 W (heater 0.86) | 27% | 0 | 0 of 168 | 0% | 0.0 h | 0.0 MB |
| SSO 525, v1, CM5 during passes, heater | 0.53 W | 1.26 W | 0.68 W (heater 0.34) | 23% | 1 | 98 of 168 | 58% | 0.7 h | 2.1 MB |
| SSO 525, v1, with LOW_POWER, heater | 1.26 W | 1.26 W | 1.35 W (heater 0.86) | 40% | 0 | 0 of 168 | 0% | 0.4 h | 1.3 MB |
| SSO 525, v1, sleep, heater | 1.26 W | 1.26 W | 1.27 W (heater 0.87) | 69% | 0 | 0 of 168 | 0% | 1.6 h | 5.8 MB |
| SSO 525, full, today's firmware | 0.04 W | 2.31 W | 0.19 W | 21% | 1 | 159 of 168 | 98% | 1.3 h | 0.1 MB |
| SSO 525, full, CM5 during passes | 0.03 W | 2.31 W | 0.19 W | 20% | 1 | 129 of 168 | 98% | 0.4 h | 1.3 MB |
| SSO 450, v1, today's firmware | 0.02 W | 1.24 W | 0.17 W | 21% | 1 | 160 of 168 | 98% | 1.2 h | 0.0 MB |
| SSO 450, v1, MCUs only | 0.02 W | 1.24 W | 0.17 W | 20% | 1 | 115 of 168 | 98% | 0.0 h | 0.0 MB |
| SSO 450, v1, CM5 during passes | 0.02 W | 1.24 W | 0.16 W | 23% | 1 | 133 of 168 | 98% | 0.3 h | 0.8 MB |
| SSO 450, v1, with LOW_POWER | 0.02 W | 1.24 W | 0.17 W | 20% | 1 | 118 of 168 | 98% | 0.2 h | 0.5 MB |
| SSO 450, v1, sleep | 0.02 W | 1.24 W | 0.17 W | 20% | 1 | 24 of 168 | 98% | 0.4 h | 1.3 MB |
| SSO 450, v1, today's firmware, heater | 0.08 W | 1.24 W | 0.22 W (heater 0.03) | 22% | 1 | 158 of 168 | 94% | 1.4 h | 0.1 MB |
| SSO 450, v1, MCUs only, heater | 1.07 W | 1.24 W | 1.22 W (heater 0.76) | 21% | 1 | 23 of 168 | 14% | 0.0 h | 0.0 MB |
| SSO 450, v1, CM5 during passes, heater | 0.53 W | 1.24 W | 0.67 W (heater 0.36) | 22% | 1 | 97 of 168 | 58% | 0.6 h | 1.8 MB |
| SSO 450, v1, with LOW_POWER, heater | 1.24 W | 1.24 W | 1.37 W (heater 0.89) | 29% | 0 | 0 of 168 | 0% | 0.4 h | 1.0 MB |
| SSO 450, v1, sleep, heater | 1.24 W | 1.24 W | 1.26 W (heater 0.90) | 64% | 0 | 0 of 168 | 0% | 1.5 h | 4.6 MB |
| SSO 450, full, today's firmware | 0.04 W | 2.27 W | 0.18 W | 21% | 1 | 159 of 168 | 98% | 1.3 h | 0.0 MB |
| SSO 450, full, CM5 during passes | 0.03 W | 2.27 W | 0.19 W | 20% | 1 | 127 of 168 | 99% | 0.4 h | 0.9 MB |

"Panels could give" is what the panels deliver after the charger while it charges, and the mean generation is what they did deliver. Every run starts at 70% charge, so a minimum of 70% means the charge never fell below the start. The mean load includes the hours in UVLO, when the 2U draws 2 mW.

Seasons of 60 days with the v1 panel:

| Season (60 days, v1) | Mean generation | Mean load | Minimum charge | End charge | UVLO trips | Hours in UVLO | Charging suspended | Pack after day 1 |
|---|---|---|---|---|---|---|---|---|
| SSO 525, with LOW_POWER | 0.00 W | 0.02 W | 15% | 15% | 1 | 1388 | 100% | −11.6 °C |
| SSO 525, with LOW_POWER, heater | 0.47 W | 0.49 W (heater 0.33) | 20% | 20% | 1 | 898 | 62% | −5.1 °C |
| SSO 525, sleep | 0.00 W | 0.02 W | 15% | 15% | 1 | 1294 | 100% | −11.6 °C |
| SSO 525, sleep, heater | 1.23 W | 1.24 W (heater 0.90) | 40% | 53% | 0 | 0 | 0% | 6.5 °C |
| SSO 450, with LOW_POWER | 0.00 W | 0.02 W | 15% | 15% | 1 | 1390 | 100% | −12.2 °C |
| SSO 450, with LOW_POWER, heater | 0.20 W | 0.22 W (heater 0.15) | 18% | 18% | 1 | 1205 | 84% | −9.5 °C |
| SSO 450, sleep | 0.00 W | 0.02 W | 15% | 15% | 1 | 1296 | 100% | −12.2 °C |
| SSO 450, sleep, heater | 1.22 W | 1.22 W (heater 0.93) | 40% | 45% | 0 | 0 | 0% | 6.5 °C |
| ISS, with LOW_POWER | 0.17 W | 0.12 W | 17% | 18% | 2 | 1217 | 91% | −10.1 °C |
| ISS, with LOW_POWER, heater | 0.55 W | 0.50 W (heater 0.26) | 20% | 21% | 2 | 898 | 61% | −5.0 °C |
| ISS, sleep | 0.17 W | 0.09 W | 18% | 18% | 2 | 1029 | 91% | −10.1 °C |
| ISS, sleep, heater | 1.31 W | 1.16 W (heater 0.83) | 41% | 54% | 0 | 0 | 0% | 6.4 °C |

**The reference orbit at 525 km against the 450 km of TN-002.**
- The higher orbit has a period of 95.1 min against 93.6 min, and its eclipse lasts at most 34.7 min against 35.0 min. So the panels could give 1.26 W against 1.24 W.
- Bern sees it 3.7 times a day for 21.7 min above 10°, against 3.3 times and 17.2 min. With the heater and sleep the 2U brings down 5.8 MB a day against 4.6 MB.
- Without a heater the weeks run as they do at 450 km. The structure averages −11.0 °C after day 1 with the CM5 during passes, against −11.7 °C. Charging stops after 2.6 to 3.0 h, and every week ends in UVLO: today's firmware after 8.5 h, the CM5 during passes after 33.5 h, LOW_POWER after 51.6 h, the MCUs alone after 53.0 h and sleep after 6.1 days.
- With the heater the higher orbit gives more margin.
  - LOW_POWER and sleep close the week at 40% and 69% at the lowest, against 29% and 64%.
  - The MCUs alone close the week too, at 27%, where at 450 km they reach UVLO after 144.6 h.
  - The CM5 during passes still reaches UVLO after 70.5 h.
  - Over 60 days, LOW_POWER reaches UVLO after 22.6 days against 9.8 days. Sleep ends at 53% against 45%.
- So the points below hold at 525 km too, with somewhat more margin for the heater. They come from the 450 km runs, the low bound, where the study runs stay.

**The finishes.** The week with the CM5 during passes on the 450 km sun synchronous orbit with each finish of `bac2u.json`, where α/ε is the ratio of absorptivity to emissivity over the whole outer surface. The uniform surface of the first round gives the numbers of December 3.

| SSO 450, v1, CM5 during passes, 7 days | α/ε | Structure after day 1 | Pack after day 1 | Charging suspended | Hours in UVLO | Heater | Minimum charge |
|---|---|---|---|---|---|---|---|
| uniform surface of the first round | 0.88 | −7.6 °C | −7.6 °C | 98% | 133 | none | 23% |
| uniform surface of the first round, heater | 0.88 | −7.4 °C | 2.7 °C | 23% | 40 | 0.52 W | 22% |
| as built, white solder mask | 0.81 | −11.7 °C | −11.6 °C | 98% | 133 | none | 23% |
| as built, white solder mask, heater | 0.81 | −11.5 °C | −5.7 °C | 58% | 97 | 0.36 W | 22% |
| black solder mask | 0.94 | −4.5 °C | −4.5 °C | 98% | 133 | none | 23% |
| black solder mask, heater | 0.94 | −4.5 °C | 6.4 °C | 0% | 0 | 0.54 W | 48% |
| bare ENIG for the mask | 1.03 | 0.9 °C | 1.0 °C | 86% | 99 | none | 20% |
| bare ENIG for the mask, heater | 1.03 | 0.4 °C | 6.5 °C | 0% | 0 | 0.30 W | 70% |
| bare ENIG and Alodine Z plates | 1.17 | 6.8 °C | 6.8 °C | 0% | 0 | none | 70% |

**The coupling of the pack** to the structure, as built, with the heater:

| SSO 450, v1, heater, as built, 7 days | Pack after day 1 | Charging suspended | Hours in UVLO | Heater | Minimum charge |
|---|---|---|---|---|---|
| coupling 0.02 W/K, CM5 during passes | 6.5 °C | 0% | 0 | 0.36 W | 70% |
| coupling 0.02 W/K, sleep | 6.5 °C | 0% | 0 | 0.36 W | 70% |
| coupling 0.05 W/K (bac2u.json), CM5 during passes | −5.7 °C | 58% | 97 | 0.36 W | 22% |
| coupling 0.05 W/K (bac2u.json), sleep | 6.5 °C | 0% | 0 | 0.90 W | 64% |
| coupling 0.10 W/K, CM5 during passes | −11.4 °C | 84% | 142 | 0.22 W | 21% |
| coupling 0.10 W/K, sleep | −9.2 °C | 73% | 123 | 0.41 W | 20% |

**Plan A and the payload**, on the 450 km sun synchronous orbit with LOW_POWER and no heater. The CM5 heat is what the CM5 drew on average over the week, and it all becomes heat in the CM5 node.

| SSO 450, v1, LOW_POWER, no heater, 7 days | CM5 per day | CM5 heat | Pack after day 1 | Pack | CM5 node max | Charging suspended | Hours in UVLO | Minimum charge | Data per day |
|---|---|---|---|---|---|---|---|---|---|
| passes only, no plan A | 0.2 h | 0.03 W | −11.6 °C | −13 to 15 °C |  | 98% | 118 | 20% | 0.5 MB |
| passes only, plan A 0.1 W/K | 0.2 h | 0.03 W | −11.6 °C | −15 to 17 °C | 27 °C | 99% | 118 | 20% | 0.5 MB |
| passes only, plan A 0.3 W/K | 0.2 h | 0.02 W | −11.6 °C | −15 to 19 °C | 23 °C | 99% | 117 | 20% | 0.3 MB |
| passes only, plan A 1.0 W/K | 0.2 h | 0.02 W | −11.6 °C | −15 to 19 °C | 21 °C | 99% | 117 | 20% | 0.3 MB |
| task 25%, no plan A | 0.5 h | 0.06 W | −11.7 °C | −13 to 15 °C |  | 98% | 128 | 20% | 0.3 MB |
| task 25%, plan A 0.1 W/K | 0.5 h | 0.06 W | −11.7 °C | −15 to 22 °C | 31 °C | 98% | 128 | 20% | 0.3 MB |
| task 25%, plan A 0.3 W/K | 0.5 h | 0.06 W | −11.7 °C | −15 to 25 °C | 28 °C | 98% | 128 | 20% | 0.3 MB |
| task 25%, plan A 1.0 W/K | 0.5 h | 0.06 W | −11.7 °C | −15 to 26 °C | 27 °C | 98% | 128 | 20% | 0.3 MB |
| task 50%, no plan A | 0.7 h | 0.08 W | −11.7 °C | −13 to 15 °C |  | 98% | 132 | 20% | 0.0 MB |
| task 50%, plan A 0.1 W/K | 0.7 h | 0.08 W | −11.7 °C | −15 to 23 °C | 32 °C | 97% | 132 | 20% | 0.0 MB |
| task 50%, plan A 0.3 W/K | 0.7 h | 0.08 W | −11.7 °C | −15 to 25 °C | 29 °C | 97% | 130 | 20% | 0.0 MB |
| task 50%, plan A 1.0 W/K | 0.7 h | 0.08 W | −11.7 °C | −15 to 27 °C | 28 °C | 97% | 129 | 20% | 0.1 MB |
| task 25%, plan A 1.0 W/K, pack and CM5 insulated (0.02 W/K each) | 4.3 h | 0.50 W | 0.0 °C | −13 to 31 °C | 33 °C | 36% | 30 | 20% | 2.9 MB |

The same with the battery heater:

| SSO 450, v1, LOW_POWER, heater, CM5 task 25%, 7 days | Heater | CM5 per day | Pack after day 1 | CM5 node max | Charging suspended | Hours in UVLO | Minimum charge | Data per day |
|---|---|---|---|---|---|---|---|---|
| passes only, no plan A | 0.89 W | 0.4 h | 6.5 °C |  | 0% | 0 | 29% | 1.0 MB |
| task 25%, no plan A | 0.89 W | 0.7 h | 6.5 °C |  | 0% | 0 | 27% | 0.3 MB |
| task 25%, plan A 0.3 W/K | 0.20 W | 0.5 h | −11.7 °C | 28 °C | 85% | 144 | 21% | 0.3 MB |
| task 25%, plan A 1.0 W/K | 0.19 W | 0.5 h | −11.8 °C | 27 °C | 86% | 145 | 21% | 0.3 MB |

**The hot side**, on `iss_hot` with bare ENIG, the CM5 at 6.7 W for 25% of each orbit, and LOW_POWER. Charging stopped hot counts the hours the charger stopped above its window.

| Hot side, ISS at high beta, ENIG, CM5 at 6.7 W, task 25%, 7 days | Eclipses | Structure max | Pack max | CM5 node max | Charging stopped hot | Hours in UVLO | Minimum charge | CM5 per day |
|---|---|---|---|---|---|---|---|---|
| no plan A | 38 | 25 °C | 22.1 °C |  | 0.0 h | 0 | 41% | 5.0 h |
| plan A 0.1 W/K | 38 | 23 °C | 39.6 °C | 63 °C | 0.0 h | 0 | 41% | 5.0 h |
| plan A 0.3 W/K | 38 | 23 °C | 45.8 °C | 56 °C | 0.2 h | 0 | 41% | 5.0 h |
| plan A 1.0 W/K | 38 | 23 °C | 49.0 °C | 52 °C | 0.9 h | 0 | 41% | 5.0 h |
| plan A 1.0 W/K, pack and CM5 insulated | 38 | 25 °C | 79.1 °C | 83 °C | 58.4 h | 0 | 40% | 2.9 h |

**The split heat sink and its joint to the EPS bay**, the sweep #313 asks for. With `thermal.heatsink` the CM5 with its carrier (57 J/K), the heat sink (204.4 J/K, copper upper part and anodised lower part as one node) and the EPS bay (84.7 J/K) are nodes of their own, and the SoC is a node without heat capacity under its pad. The values are those of the TVAC model of the same parts (`tvac.json` of #318): 4.9 W/K through the four cradles into the pack, 1.59 W/K from the SoC and 1.08 W/K from the RAM and PMIC into the lower part, 1.47 W/K from the bay into the rails, and 0.1 W/K from the CM5 carrier into the structure as RD-20 has it, or 0.02 W/K for a carrier insulated from the structure. The SoC takes 70% of the CM5 power, an assumption. The joint between the upper part and the bay goes from 0.05 to 5 W/K. Apiezon H over its 1503.8 mm² would put it at about 3 W/K and above, and a bare joint at 0.3 to 3 W/K. Insulating washers at the four bolts with a gap elsewhere give 0.03 to 0.08 W/K, and the bolts carry 0.05 to 0.1 W/K in A2 steel in parallel, so an insulated joint sits at 0.08 to 0.18 W/K with A2 bolts and at about 0.055 to 0.13 W/K with titanium; the 0.05 W/K point needs titanium bolts and insulating bushings. Each week runs with the heater and a CM5 task of 25% of each orbit, the cold side on the 450 km sun synchronous orbit as built (α/ε 0.81), the hot side on `iss_hot` with bare ENIG (α/ε 1.03) and the CM5 at 6.7 W. The values below are taken while the EPS is on, from the third hour on, since UVLO turns off the heater, the CM5 and charging; the pack gives the minimum, mean and maximum of its coldest or hottest whole orbit.

| Cold side, SSO 450, as built, heater, CM5 task 25%, 7 days | CM5 carrier to structure | Charging stops | UVLO after | Heater while on | Pack, coldest orbit while on | CM5 heat while on | Into the cells | Into the bay | CM5 carrier into the structure |
|---|---|---|---|---|---|---|---|---|---|
| joint 0.05 W/K | 0.1 W/K | 4.5 h | 16.6 h | 1.74 W (87%) | −0.3 / 2.8 / 5.9 °C | 0.35 W | −1.20 W | 0.51 W | 1.02 W |
| joint 0.1 W/K | 0.1 W/K | 2.9 h | 13.0 h | 1.76 W (88%) | −1.4 / 3.3 / 8.3 °C | 0.39 W | −1.30 W | 0.81 W | 0.84 W |
| joint 0.2 W/K | 0.1 W/K | 2.7 h | 11.7 h | 1.79 W (90%) | −3.6 / 0.9 / 5.7 °C | 0.38 W | −1.43 W | 1.12 W | 0.62 W |
| joint 0.5 W/K | 0.1 W/K | 1.3 h | 10.6 h | 2.00 W (100%) | −7.3 / −1.3 / 4.9 °C | 0.31 W | −1.82 W | 1.70 W | 0.44 W |
| joint 1 W/K | 0.1 W/K | 1.2 h | 10.4 h | 2.00 W (100%) | −9.5 / −2.5 / 4.5 °C | 0.30 W | −1.86 W | 1.83 W | 0.30 W |
| joint 2 W/K | 0.1 W/K | 1.1 h | 10.3 h | 2.00 W (100%) | −10.8 / −3.2 / 4.2 °C | 0.30 W | −1.89 W | 1.92 W | 0.22 W |
| joint 5 W/K | 0.1 W/K | 1.1 h | 10.2 h | 2.00 W (100%) | −11.6 / −3.7 / 4.0 °C | 0.30 W | −1.90 W | 1.98 W | 0.17 W |
| joint 0.05 W/K | 0.02 W/K | 29.1 h, after UVLO | 28.4 h | 1.36 W (68%) | 3.3 / 5.1 / 8.0 °C | 0.35 W | −0.65 W | 0.70 W | 0.30 W |
| joint 0.1 W/K | 0.02 W/K | 21.5 h, after UVLO | 21.2 h | 1.65 W (82%) | 1.1 / 4.7 / 8.8 °C | 0.37 W | −1.05 W | 1.15 W | 0.25 W |
| joint 0.2 W/K | 0.02 W/K | 2.8 h | 12.9 h | 1.76 W (88%) | −1.6 / 3.2 / 8.2 °C | 0.39 W | −1.33 W | 1.52 W | 0.18 W |
| joint 0.5 W/K | 0.02 W/K | 2.6 h | 11.0 h | 1.95 W (98%) | −6.1 / −0.7 / 5.0 °C | 0.38 W | −1.73 W | 1.99 W | 0.11 W |
| joint 1 W/K | 0.02 W/K | 1.2 h | 10.5 h | 2.00 W (100%) | −8.9 / −2.2 / 4.5 °C | 0.29 W | −1.86 W | 2.07 W | 0.07 W |
| joint 2 W/K | 0.02 W/K | 1.1 h | 10.3 h | 2.00 W (100%) | −10.4 / −3.1 / 4.2 °C | 0.30 W | −1.89 W | 2.10 W | 0.05 W |
| joint 5 W/K | 0.02 W/K | 1.1 h | 10.2 h | 2.00 W (100%) | −11.4 / −3.6 / 4.0 °C | 0.30 W | −1.91 W | 2.12 W | 0.04 W |

| Hot side, ISS at high beta, ENIG, CM5 at 6.7 W, task 25%, 7 days | CM5 carrier to structure | Pack, hottest orbit | Charging stopped hot | CM5 node max (module and carrier) | SoC max | CM5 heat | Into the cells | Into the bay | CM5 carrier into the structure |
|---|---|---|---|---|---|---|---|---|---|
| joint 0.05 W/K | 0.1 W/K | 24.3 / 32.9 / 40.8 °C | 0.0 h | 41 °C | 44 °C | 1.38 W | 0.33 W (24%) | 0.34 W (25%) | 0.71 W (51%) |
| joint 0.1 W/K | 0.1 W/K | 23.2 / 31.1 / 38.8 °C | 0.0 h | 40 °C | 42 °C | 1.38 W | 0.26 W (19%) | 0.53 W (39%) | 0.58 W (42%) |
| joint 0.2 W/K | 0.1 W/K | 22.2 / 29.0 / 36.3 °C | 0.0 h | 37 °C | 39 °C | 1.38 W | 0.18 W (13%) | 0.75 W (55%) | 0.45 W (32%) |
| joint 0.5 W/K | 0.1 W/K | 21.3 / 26.5 / 32.7 °C | 0.0 h | 34 °C | 36 °C | 1.37 W | 0.09 W (7%) | 0.99 W (72%) | 0.29 W (21%) |
| joint 1 W/K | 0.1 W/K | 21.0 / 25.3 / 30.4 °C | 0.0 h | 32 °C | 33 °C | 1.37 W | 0.05 W (3%) | 1.11 W (81%) | 0.21 W (16%) |
| joint 2 W/K | 0.1 W/K | 20.9 / 24.5 / 28.9 °C | 0.0 h | 30 °C | 32 °C | 1.36 W | 0.02 W (1%) | 1.18 W (86%) | 0.17 W (12%) |
| joint 5 W/K | 0.1 W/K | 20.8 / 24.0 / 27.9 °C | 0.0 h | 29 °C | 31 °C | 1.36 W | 0.00 W (0%) | 1.23 W (90%) | 0.14 W (10%) |
| joint 0.05 W/K | 0.02 W/K | 30.4 / 39.7 / 47.1 °C | 0.9 h | 49 °C | 50 °C | 1.37 W | 0.56 W (41%) | 0.57 W (41%) | 0.25 W (18%) |
| joint 0.1 W/K | 0.02 W/K | 27.4 / 35.6 / 42.9 °C | 0.0 h | 45 °C | 46 °C | 1.38 W | 0.39 W (29%) | 0.80 W (58%) | 0.18 W (13%) |
| joint 0.2 W/K | 0.02 W/K | 23.2 / 31.1 / 38.9 °C | 0.0 h | 41 °C | 42 °C | 1.38 W | 0.25 W (18%) | 1.01 W (73%) | 0.12 W (9%) |
| joint 0.5 W/K | 0.02 W/K | 21.5 / 27.4 / 34.0 °C | 0.0 h | 36 °C | 37 °C | 1.38 W | 0.12 W (8%) | 1.19 W (87%) | 0.07 W (5%) |
| joint 1 W/K | 0.02 W/K | 21.1 / 25.7 / 31.2 °C | 0.0 h | 33 °C | 34 °C | 1.37 W | 0.06 W (4%) | 1.27 W (92%) | 0.05 W (4%) |
| joint 2 W/K | 0.02 W/K | 20.9 / 24.7 / 29.4 °C | 0.0 h | 31 °C | 32 °C | 1.37 W | 0.02 W (2%) | 1.31 W (96%) | 0.04 W (3%) |
| joint 5 W/K | 0.02 W/K | 20.8 / 24.1 / 28.2 °C | 0.0 h | 30 °C | 31 °C | 1.36 W | 0.00 W (0%) | 1.33 W (98%) | 0.03 W (2%) |

The CM5 heat is what the CM5 drew on average while the EPS was on, and the three flows next to it are where heat went on average, into the cells through the cradles, into the bay through the joint, and from the CM5 carrier straight into the structure. On the cold side the flow into the cells is negative: the pack gives the heater's heat to the copper. LOW_POWER shed part of the task on both sides: on the hot side, as in the other hot runs, the CM5 ran 21% of the week, and on the cold side LOW_POWER came once and never left, so while the EPS was on the CM5 drew about half of its task. Charging that stops after UVLO stops because UVLO turned the heater off. The CM5 node holds the module and its carrier, and its maximum and that of the SoC come from the hours the EPS was on.

**The cradles between the pack and the heat sink**, the sweep the review of #322 asks for, with the joint at 0.1 W/K and the CM5 carrier insulated at 0.02 W/K, where the joint sweep points. `thermal.heatsink.cradle_W_K` goes from 0 to 2 W/K, below the 4.9 W/K of the four cradles of TGP 3500ULM that the joint sweep took, whose run closes each table, and the pack stays on the bay at the 0.05 W/K of `battery_coupling_W_K`. For scale, PEEK at about 0.25 W/(m K) in place of the 1.5 mm pads gives about 0.6 W/K for the four cradles, and the PEEK inserts of the TVAC article pass 0.015 to 0.08 W/K for all eight zones where the cradles press the dummies against them (`tvac.json`). The columns are those of the joint sweep. As the cradles open the EPS stays on longer, so the CM5 heat while on averages over more hours of a task that LOW_POWER sheds, though the CM5 runs longer in all, 5.3 h in the week at 0 W/K against 3.4 h at 4.9 W/K.

| Cold side, SSO 450, as built, heater, CM5 task 25%, 7 days, joint 0.1 W/K, CM5 carrier insulated | Charging stops | UVLO after | Heater while on | Pack, coldest orbit while on | CM5 heat while on | Into the cells | Into the bay | CM5 carrier into the structure |
|---|---|---|---|---|---|---|---|---|
| cradles 0 W/K | never | none, 34% at the lowest | 0.87 W (44%) | 5.0 / 6.6 / 8.0 °C | 0.07 W | 0.00 W | 0.05 W | 0.02 W |
| cradles 0.002 W/K | never | none, 25% at the lowest | 0.90 W (45%) | 4.9 / 6.5 / 8.0 °C | 0.07 W | −0.03 W | 0.08 W | 0.03 W |
| cradles 0.005 W/K | 120.2 h, after UVLO | 119.8 h | 0.93 W (47%) | 5.0 / 6.5 / 8.0 °C | 0.10 W | −0.08 W | 0.14 W | 0.04 W |
| cradles 0.01 W/K | 82.6 h, after UVLO | 82.2 h | 0.98 W (49%) | 4.9 / 6.6 / 8.1 °C | 0.14 W | −0.14 W | 0.23 W | 0.06 W |
| cradles 0.02 W/K | 54.4 h, after UVLO | 54.2 h | 1.06 W (53%) | 4.9 / 6.5 / 8.0 °C | 0.21 W | −0.25 W | 0.37 W | 0.09 W |
| cradles 0.05 W/K | 35.6 h, after UVLO | 35.4 h | 1.24 W (62%) | 4.9 / 6.4 / 8.0 °C | 0.27 W | −0.47 W | 0.60 W | 0.14 W |
| cradles 0.1 W/K | 27.8 h, after UVLO | 27.6 h | 1.40 W (70%) | 4.9 / 6.0 / 8.0 °C | 0.31 W | −0.67 W | 0.80 W | 0.18 W |
| cradles 0.2 W/K | 24.6 h, after UVLO | 24.4 h | 1.49 W (74%) | 3.8 / 5.4 / 8.0 °C | 0.36 W | −0.81 W | 0.95 W | 0.21 W |
| cradles 0.5 W/K | 23.0 h, after UVLO | 22.6 h | 1.60 W (80%) | 2.1 / 4.7 / 8.0 °C | 0.35 W | −0.96 W | 1.06 W | 0.23 W |
| cradles 1 W/K | 21.6 h, after UVLO | 21.4 h | 1.63 W (81%) | 1.6 / 4.5 / 8.0 °C | 0.37 W | −1.01 W | 1.12 W | 0.25 W |
| cradles 2 W/K | 21.5 h, after UVLO | 21.2 h | 1.65 W (82%) | 1.4 / 4.8 / 8.7 °C | 0.37 W | −1.04 W | 1.14 W | 0.25 W |
| cradles 4.9 W/K, the run of the joint sweep | 21.5 h, after UVLO | 21.2 h | 1.65 W (82%) | 1.1 / 4.7 / 8.8 °C | 0.37 W | −1.05 W | 1.15 W | 0.25 W |

| Hot side, ISS at high beta, ENIG, CM5 at 6.7 W, task 25%, 7 days, joint 0.1 W/K, CM5 carrier insulated | Pack, hottest orbit | Charging stopped hot | CM5 node max (module and carrier) | SoC max | CM5 heat | Into the cells | Into the bay | CM5 carrier into the structure |
|---|---|---|---|---|---|---|---|---|
| cradles 0 W/K | 22.6 / 22.8 / 22.9 °C | 0.0 h | 59 °C | 61 °C | 1.38 W | 0.00 W (0%) | 1.13 W (82%) | 0.25 W (18%) |
| cradles 0.002 W/K | 23.1 / 23.4 / 23.6 °C | 0.0 h | 59 °C | 60 °C | 1.38 W | 0.02 W (2%) | 1.11 W (81%) | 0.24 W (18%) |
| cradles 0.005 W/K | 23.8 / 24.3 / 24.5 °C | 0.0 h | 58 °C | 60 °C | 1.38 W | 0.05 W (4%) | 1.09 W (79%) | 0.24 W (17%) |
| cradles 0.01 W/K | 24.7 / 25.4 / 25.8 °C | 0.0 h | 57 °C | 59 °C | 1.38 W | 0.09 W (6%) | 1.06 W (77%) | 0.23 W (17%) |
| cradles 0.02 W/K | 25.9 / 27.1 / 27.8 °C | 0.0 h | 56 °C | 58 °C | 1.38 W | 0.14 W (10%) | 1.01 W (73%) | 0.22 W (16%) |
| cradles 0.05 W/K | 26.2 / 29.5 / 31.4 °C | 0.0 h | 54 °C | 55 °C | 1.38 W | 0.23 W (17%) | 0.94 W (68%) | 0.21 W (15%) |
| cradles 0.1 W/K | 27.2 / 31.8 / 34.9 °C | 0.0 h | 51 °C | 53 °C | 1.38 W | 0.29 W (21%) | 0.89 W (64%) | 0.20 W (14%) |
| cradles 0.2 W/K | 27.5 / 33.4 / 38.1 °C | 0.0 h | 49 °C | 50 °C | 1.38 W | 0.34 W (25%) | 0.85 W (62%) | 0.19 W (14%) |
| cradles 0.5 W/K | 27.5 / 34.7 / 40.8 °C | 0.0 h | 46 °C | 48 °C | 1.38 W | 0.37 W (27%) | 0.82 W (60%) | 0.19 W (14%) |
| cradles 1 W/K | 27.5 / 35.2 / 41.9 °C | 0.0 h | 45 °C | 47 °C | 1.38 W | 0.38 W (28%) | 0.81 W (59%) | 0.18 W (13%) |
| cradles 2 W/K | 27.4 / 35.4 / 42.6 °C | 0.0 h | 45 °C | 46 °C | 1.38 W | 0.39 W (28%) | 0.81 W (58%) | 0.18 W (13%) |
| cradles 4.9 W/K, the run of the joint sweep | 27.4 / 35.6 / 42.9 °C | 0.0 h | 45 °C | 46 °C | 1.38 W | 0.39 W (29%) | 0.80 W (58%) | 0.18 W (13%) |

**What this tells the team.** The loads and the thermal values are still assumptions, so the order of magnitude matters more than the exact number.
1. **As built, the 2U runs colder than the first round assumed.** The cells cover 57% of each long face and radiate at 0.93, so the whole outer surface comes out at an α/ε of 0.81 instead of 0.875. After the first day the structure averages −11.7 °C on the sun synchronous orbit, against −7.6 °C before. Charging stops 2.6 to 3.0 h after the start in every week without a heater, and every one of them ends in UVLO, today's firmware after 8.5 h, the CM5 during passes after 34.5 h, LOW_POWER after 50.3 h, the MCUs alone after 52.8 h and sleep after 6.0 days. The full panel does not change this.
2. **The 2 W heater the EPS switches no longer carries every policy.** While the EPS is on it keeps the pack between 5 and 8 °C, at 0.83 to 0.93 W on average, against the 1.24 W the panels give. Over a week LOW_POWER and sleep close, with a minimum charge of 29% and 64%, but the CM5 during passes reaches UVLO after 70.8 h and the MCUs alone after 144.6 h. Over 60 days only sleep closes, at 45% at the end on the sun synchronous orbit and 54% on the ISS like one, and LOW_POWER reaches UVLO after 9.8 days on the sun synchronous orbit and 8.2 days on the ISS like one.
3. **Once in UVLO, the 2U does not come back on the sun synchronous orbit.** In UVLO the EPS is off, and so are the CM5 and an EPS switched heater. No season of 60 days charged again there. On the ISS like orbit the season warms the pack to 4.8 °C on day 31, charging resumes, UVLO releases half a day later, and charging stops again on day 36. Plan A cannot help in UVLO either, since the payload is off, so recovery needs plan B, a heater with a thermostat of its own that works in UVLO, or a warmer finish.
4. **The finish is the cheapest knob, and the mask alone does not close the balance.** Black mask lifts the structure to −4.5 °C and bare ENIG for the mask to 0.9 °C. With ENIG, charging resumes each time the pack warms past 4.8 °C, but it still stops for 86% of the week and UVLO comes after 69.1 h. With the heater, both close the week, at 0.54 W and 0.30 W, where as built charging stopped for 58% of the week and UVLO came after 70.8 h. Only bare ENIG on the boards together with Alodine on the Z plates (α/ε 1.17) keeps the pack near 6.8 °C and closes the week with the CM5 during passes without a heater. These values come from the literature and ENIG is an estimate, so coupons of our mask and plates would settle them.
5. **The heater power follows the coupling of the pack.** At 0.02 W/K the heater holds the pack at 6.5 °C with 0.36 W, both with the CM5 during passes and with sleep, and both weeks keep 70% or more. At 0.10 W/K neither holds, and the weeks end in UVLO after 26.5 h and 44.5 h. The PEEK mount keeps conduction low, but the pack still sees the structure by radiation, so the coupling needs a measurement.
6. **Plan A with the assumed couplings does not hold the pack, and it can make things worse.**
   - On the sun synchronous orbit without a heater, charging stops within 1.5 to 2.9 h whatever the conductance to the pack. LOW_POWER then sheds the CM5 and UVLO follows after 1.5 to 2.1 days, so the CM5 runs 0.2 to 0.7 h a day and gives the pack almost nothing.
   - A copper path to a CM5 that sits on the structure is also a leak. With the CM5 off it couples the pack to the structure through the CM5 mount. Without a task, charging stopped after 1.5 h at 1.0 W/K instead of 2.6 h. With the heater and a CM5 task of 25%, plan A at 0.3 and 1.0 W/K drained more heat than the heater could make up. The heater ran so much that LOW_POWER came after 12.6 h and UVLO after 24.4 h and 22.7 h, where the same week without plan A closed with the heater at 0.89 W.
   - Plan A only works with the pack and the CM5 insulated from the structure. At 0.02 W/K each and 1.0 W/K between them, a CM5 task of 25% kept the pack near 8 °C for four days without a heater. Then the battery ran low, LOW_POWER shed the CM5, the pack cooled, charging stopped on day 4.5 and UVLO followed on day 5.8. So the payload heat also needs the energy to run the payload, and a policy that keeps the CM5 tasks while the pack is cold.
7. **The hot side limits plan A.** With the Sun 74° from the orbit plane, bare ENIG and the CM5 at 6.7 W for a quarter of each orbit, the structure peaks at 25 °C and the pack at 22.1 °C without plan A. At 0.1 W/K the pack reaches 39.6 °C with the CM5 node at 63 °C, at 0.3 W/K 45.8 °C and at 1.0 W/K 49.0 °C, where the charger stops for 0.2 h and 0.9 h of the week. With the pack and the CM5 insulated, the pack reaches 79.1 °C and the CM5 node 83 °C, and the charger stops for 58.4 h of the week. The insulation that plan A needs in the cold overheats the pack in the heat, so plan A needs a limit, a thermal switch or a payload task that follows the pack temperature.
8. **Today's firmware drains the satellite fastest.** With the CM5 always on, charging stops after 3.0 h and the first UVLO comes after 8.5 h, and the 2U stays in UVLO for the rest of the week.
9. **The split heat sink wants an insulated joint, and the cold side needs more than the joint.**
   - On the hot side the pack stays inside the charge window at every joint with the carrier as RD-20 has it, its hottest orbit peaking at 40.8 °C at 0.05 W/K and 27.9 °C at 5 W/K. With the carrier insulated it does from 0.1 W/K up, at 42.9 °C there, 2.1 K under the 45 °C where the charger stops, a margin about equal to the ±2 °C spread of the data sheet, so nothing to spare, while 0.05 W/K takes it to 47.1 °C and stops the charger for 0.9 h. The SoC peaks at 50 °C at most, far below its throttling near 80 °C. Of the 1.4 W the CM5 gives, the cells take 24% at 0.05 W/K (41% with the carrier insulated), 7% at 0.5 W/K and 3% at 1 W/K, the bay takes 25% at 0.05 W/K and up to 90% at 5 W/K (98% with the carrier insulated), and the carrier the rest.
   - On the cold side every one of the 14 weeks ends in UVLO, after 10 to 28 h, where the same week without the heat sink closes with the heater at 0.89 W. The cradles tie the pack to the heat sink, so the heater warms the copper, the bay and the structure too: while the EPS is on the pack gives 0.65 to 1.91 W to the copper and the heater runs 68% to 100% of the time. From 0.2 W/K up, or with the carrier as RD-20 has it, the heater cannot hold the pack and charging stops within 1.1 to 4.5 h. At 0.05 and 0.1 W/K with the carrier insulated it holds the pack inside the charge window, its coldest orbit at 3.3 to 8.0 °C and 1.1 to 8.8 °C, but at 1.36 W and 1.65 W the heater takes more than the 1.24 W the panels give, so the battery runs down and UVLO comes after 28.4 h and 21.2 h. A heater that also works in UVLO would not change that balance.
   - So the sweep points at an insulated joint, washers with a gap, around 0.1 W/K: it keeps the hot pack in the window with either carrier and loses the least on the cold side, with the carrier insulated as well. With the carrier insulated the hot side wants the joint at about 0.1 W/K or above, which washers with A2 bolts give over most of their 0.08 to 0.18 W/K and titanium bolts over less than half of their 0.055 to 0.13 W/K, so titanium fits only with the carrier as RD-20 has it. A bare joint or Apiezon H gains nothing on the hot side and loses the cold side faster. No joint closes the cold week. The cradle and carrier conductances are still assumptions until the TVAC fits them.
   - The cradles move the cold week more than the joint does, and the week goes without UVLO again only when they nearly cut the pack off from the heat sink. With the joint at 0.1 W/K, the carrier insulated and the pack on the bay at 0.05 W/K, UVLO comes after 21.2 h with the cradles at 4.9 W/K, 27.6 h at 0.1 W/K, 82.2 h at 0.01 W/K and 119.8 h at 0.005 W/K, and from 0.002 W/K down no UVLO comes within the week, with 25% of charge at the lowest there and 34% at 0 W/K. That is no balance: the battery still runs down in every one of these weeks, as it does in the week without the heat sink, which keeps 27% at the lowest. At 0 W/K nothing flows between the pack and the copper, and the 7 points over that week come from the split model itself, where the pack reaches the structure through the bay, its 0.05 W/K in series with the 1.47 W/K of the bay bolts, so the heater draws 0.861 W over the week against 0.887 W. The closing point of about 0.002 W/K belongs to this model, and against the week without the heat sink it would lie lower still. Either way it is far below what a cradle can give, about 0.6 W/K in PEEK, and below the 0.015 to 0.08 W/K of the insert contacts, so no cradle that can be built closes the cold week with the pack on the bay at 0.05 W/K, and the coupling of the pack itself, point 5, is the other knob, which this sweep leaves as it is. The hot side gives up little for insulating cradles. The pack runs cooler, its hottest orbit peaking at 34.9 °C at 0.1 W/K and 22.9 °C at 0 W/K against 42.9 °C at 4.9 W/K, and the SoC warmer, at 53 °C and 61 °C against 46 °C, far below its throttling near 80 °C.
10. **S band.** With the 2U tumbling, the patch only goes above 3 dBic toward Bern for part of each pass. With the heater and sleep, the 2U brings down 4.6 MB a day on the sun synchronous orbit. Pointing the −Z face, once there is a magnetorquer, raises this volume a lot.

## EPS firmware in the loop (Renode)

**New models**, in [`small-node/renode/`](../small-node/renode/)
- `BacIna219`, `BacAds1115` and `BacTmp1075`, loaded at run time like `BacStmCan`.
- `tools/eps_sensors.py`, which drives Renode step by step and reads the housekeeping and alerts on CAN.

**Verification with the flight ELF of `main` (`baa99b0`)**, `eps_sensors.py verify` on Renode 1.16.1, seven checks passed
- **Housekeeping.** Equal to the value set, within one sensor LSB. The battery read 7599 mV for 7.600 V, the charger 349 mA and 2658 mW, and the temperature 25.000 °C.
- **Battery ramp.** One undervoltage alert at 7.19 V, no repeat at 7.10 V, rearmed on the way back to 7.60 V.
- **5 V PGOOD low.** FDIR alert, SAFE and the 5 V rail cut.
- **Packets.** 21 of 21 complete, with no gap in the sequence.

**The firmware sees the orbit**, first with the flight ELF of `main` of December 1 (`baa99b0`)

*The run*
- The flight ELF ran on Renode 1.17.1 in real time, with a 100 µs quantum ([`fsw/fsw_orbit.sh`](fsw/fsw_orbit.sh)).
- Every 10 s the harness set the sensors to what Basilisk computed, namely the battery voltage, the charger current, the load on the 3V3 and 5 V rails and the temperature.
- The window is 1.2 h of the sun synchronous scenario with the v1 panel and today's firmware (`sso450-v1-current_fw-7d`), from 9.1 h to 10.3 h of the mission. It covers one pass and the first times the battery crosses 7.20 V, with the CM5 on all the time. It comes from the run of December 1, before the hatch, the charge window and the thermal model with the pack. The firmware findings below do not depend on the window.
- 4320 simulated seconds took 4330 s of wall clock.
- Housekeeping arrived complete in 4002 of 4004 packets. Two were missing from the sequence.

*What the firmware did*
- It sent an undervoltage alert in each of the 8 steps where the input crossed below 7.20 V, between 9.553 h and 9.942 h, measuring 7196 to 7199 mV, within 1 mV of the input.
- The alert came again every 90 to 100 s while the battery stayed near 7.20 V. The tumble moves the voltage between 7.194 V and 7.230 V there, and the alert rearms as soon as the voltage is back at 7.20 V.
- The EPS stayed in NOMINAL the whole time, as the code says, since undervoltage does not change the mode.
- The run of December 1 was in the viewer until this update. Its summary is in the history of [`results/fsw-orbit.json`](results/fsw-orbit.json).

*The same window on the firmware of today*
- The flight ELF of `main` at `bddec49`, which has #304 and #305, with #306 merged in, built from this branch. The same schedule, Renode 1.17.1 and a 100 µs quantum.
- 4320 simulated seconds took 4505 s of wall clock, with the build server busy with other runs.
- Housekeeping arrived complete in 4032 packets, with no gap in the sequence.
- One undervoltage alert, at 9.553 h and 7198 mV, where the firmware of December 1 sent eight. The hysteresis of #304 holds it while the tumble moves the voltage around 7.20 V.
- No packet carried the battery at 0 V, the lowest reading was 7164 mV. After a failed read the field repeats the last good reading and `sensor_stale` flags it, in 50 packets for the battery, 65 for the charger and 7 for the temperature.
- 77 packets read 0.0 °C. None of them is flagged, since the input stayed within 0.1 °C of zero for eight steps of the window.
- The sensor reads of Renode 1.17.1 still fail. The FDIR raised 295 alerts of subsystem 0x20, 117 for the 3V3 INA219, 64 for the charger INA219, 59 for the 5V INA219, 47 for the ADS1115 with one more EBUSY, and 7 for the TMP1075, against 344 on December 1 (#299).
- The EPS stayed in NOMINAL. The run is in the "EPS firmware in the loop" section of the viewer, and its summary in [`results/fsw-orbit.json`](results/fsw-orbit.json).

**Findings in the firmware and the documentation**, from the run of December 1
1. The housekeeping field `mcu_temp_mC` is an int16 in m°C and saturates at 32.767 °C. At 75 °C the housekeeping read 32767 (#297). #306 reports the temperature in 0.1 °C.
2. The 4000 mA overcurrent alert never fires. The threshold is the full scale of the INA219 (80 mV over 20 mΩ). With 4.5 A the reading stopped at 3999 mA (#296). #304 counts a clipped reading as overcurrent.
3. The alert check runs every 1000 ms plus the I2C time, about 1013 ms. A 1 s excursion to 75 °C passed with no alert (#298). #305 holds the check to a fixed period.
4. `small-node/renode/README.md` said to force PGOOD with `WritePin`, which is private in Renode 1.16.1. The command that works is `sysbus.gpioPortC OnGPIO 1 true`, and the README now gives it.
5. When a sensor read fails with an error other than ENODEV, the field comes out as 0 in the housekeeping.
   - The log says "stale", but `bac_hk_fill` zeroes the packet (`memset`) before filling it.
   - In the orbit run, 64 of 4002 packets carried the battery at 0 V and 23 the temperature at 0 °C. Whoever reads the housekeeping cannot tell a failed read from a dead battery.
   - #306 repeats the last good reading and flags it in `sensor_stale` (#303).
6. The power alerts had no hysteresis. `eval` in `pwr_alert.c` rearmed an alert as soon as its condition cleared, so a voltage that hovers at a threshold raised it again at each crossing, 8 times in 23 min in the orbit run (#300). #304 rearms past a hysteresis band.

**Speed with the modeled sensors** (Renode 1.16.1, windows of 30 to 120 s, see the version traps below)

| Quantum | Advance immediately | Simulated time per wall clock time |
|---|---|---|
| 5 µs | no | 0.18 |
| 5 µs | yes | 0.35 |
| 100 µs | no | 0.99 |
| 100 µs | yes | 0.41 |

No configuration lost housekeeping. With real I2C traffic, advance immediately no longer pays off.

**Two version traps**, found when running long windows

1. **Renode 1.16.1, the e2e version.** The 0.99× only holds at the start. At about 75 s of uptime, with any input, the log goes from about 150 to 12 thousand I2C warnings per simulated second ("Tried to read from an empty fifo") and the simulation drops to 0.2 to 0.3×.
   - The firmware does not change its behavior. The console shows the housekeeping every second with no error. It is the I2C model of Renode.
   - The 20 and 60 s measurements ended before that point and missed it.
2. **Renode 1.17.1.** The same 120 s run at 1.0×, with no flood and complete housekeeping (112 of 112). But about 8% of the sensor reads of the housekeeping fail with EIO.
   - Each run of failures raises an FDIR alert of subsystem 0x20 for that sensor. In the 120 s test they hit the TMP1075, the charger INA219, the 3V3 INA219 and the ADS1115.
   - In the 1.2 h orbit run all five sensors failed at some point, with 344 alerts in total. The 3V3 INA219 had 134, the 5V INA219 78, the ADS1115 62 (11 of them EBUSY), the charger INA219 57 and the TMP1075 13.
   - These failures did not exist on 1.16.1. Before moving the e2e to 1.17, the models or the I2C configuration need fixing (#299).
   - They are deterministic. Two runs of one window, the second with `eps_sensors.py play` in place of the first runner, gave the same housekeeping and the same FDIR alerts, packet by packet, so the same reads fail every time.

## Limits

- The loads are assumptions. They weigh the most on the energy numbers and are the first thing to measure on the bench.
- The voltage curve and the resistance of the battery are approximated from the literature.
- The full panel is an assumption, not a design.
- The thermal model has two nodes, three with plan A, a single temperature for the whole structure and a mean view of the Earth. The finishes come from the literature, not from our parts, and the couplings are assumptions. The pack temperature decides whether the battery charges, so it needs a thermal model of the real 2U or a measurement.
- The BQ25306 has no MPPT. When the panels cannot supply the charge current, it holds their voltage near 1.044 VBAT + 125 mV, below the maximum power point of a string of two cells (module README). The simulation takes the power at the maximum power point, so its generation is optimistic.
- Renode does not model the sleep modes of the STM32 (STOP and STANDBY). The sleep consumption is an assumption and the wakeup has to be proven on the bench.
- The attitude is a free tumble, with no damping and no actuator.

## Files

| Folder | Contents |
|---|---|
| [`sim/`](.) | The data sheet, the model, the Basilisk scenario, `run_all.sh`, the cross-check and the viewer export |
| [`viewer/`](viewer/) | The local page and `open.cmd`; `run_all.sh` writes its data |
| [`fsw/`](fsw/) | The orbit schedule, `fsw_orbit.sh` and the export of the firmware run |
| [`results/`](results/) | Summary of every scenario, the cross-checks, the orbit statistics, the Renode speeds and the firmware run |
| [`small-node/renode/`](../small-node/renode/) | The sensor models, `eps-sensors.resc` and `tools/eps_sensors.py` |
