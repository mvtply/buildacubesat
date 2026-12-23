# TVAC chamber scenario

The 1U article of the thermal vacuum campaign at Astrolayers in February 2027, BAC-TVAC-TN01 Issue 0.8, in the chamber. The test plan asks the simulation for a prediction frozen before the campaign (3.4, open item 27): TC03, TC04, TC07 and the heat sink ΔT TC05 − TC06 for runs 1 to 4, each averaged over the last 10 min of its state, plus the S1 recovery and the bay time constant, each with the range that the unknown interfaces give. Issue 0.9 adds two steps in C2 after the main runs, a cold point and hot steps, and the boundary at which each hot limit would be reached ([The extra steps](#the-extra-steps-of-issue-09)).

This is the first prediction, with the loads of RD-20, which are those of `bac2u.json`, on the sections of the article from the CAD (#313, December 9): where the rails end and where their switch pockets are, their profile, the heights of the boards, and the two sets of PCB clamps, which hold the MCU and CM5 carriers while the EPS rests on the standoffs of the bay. The walls of the switch pockets and the finish of each part come from the CAD on #321 (December 13), where the four rails are black hard anodised, and the section along the rails from slices of the finished rail on #331 (December 14). The final one takes the loads measured in Test 3 and the bench conductances of the plan, and is tagged before Test 6, by February 8 if possible. After the campaign the same network is fitted to the four runs and the two recoveries.

## Run

```bash
python3 sim/tvac.py --out sim/results/tvac-prediction.json
python3 sim/tvac.py --set cu_bay=0.3 --samples 100 --out /tmp/insulator.json
python3 sim/tvac.py --samples 0 --series sim/build/tvac
python3 sim/tvac.py --boundary 40 --samples 0 --out /tmp/at-40.json
```

The second line is a model variant, a thin polyimide film at the copper to bay joint, which comes out at the low end of the bare joint: a film that thin does not isolate the copper, only a thicker spacer would. The third gives the nominal run alone and writes C1 and C2 as CSV, one row every 10 s with one column per sensor, to set beside the campaign logs. `--set shroud_finish=1` takes a black shroud. The fourth puts the plate and the shroud of runs 1 to 4 at 40 °C, with the article starting there; the extra steps keep their own boundaries. The scenario uses the standard library only and takes about four minutes for the 300 draws of both configurations and the extra steps, on Python 3.11, which gives `results/tvac-prediction.json` byte for byte (3.12 and later move its last digits). `tvac-test.py` runs as a pre-commit hook, and one of its tests checks that `results/tvac-prediction.json` belongs to the `tvac.json` next to it.

## The network

`network.py` is a lumped network: nodes with a heat capacity, boundaries at a set temperature, conductive links in W/K and radiative links in m² (area times exchange factor), stepped with explicit Euler in substeps of half the shortest time constant of a node. `tvac.json` holds the article, with the source or the derivation of every value next to it, and marks as an assumption what nothing measured or in the CAD stands behind yet.

| Node | Sensor | J/K | What it holds |
|---|---|---|---|
| `frame_zm` | | 69.4 | Lower third of the frame and the Zm end plate, where the CM5 carrier is clamped |
| `frame_mid` | TC12 | 69.4 | Middle third, where the bay is bolted |
| `frame_zp` | | 69.4 | Upper third and the Zp end frame, where the MCU carrier is clamped |
| `bay` | | 84.7 | EPS bay and half of the PEEK inserts |
| `dummies` | TC07 | 189.9 | The four 6061 dummies (165.6 J/K) and the other half of the inserts |
| `eps` | TC13 | 40.5 | EPS v2r4 with its buck and charger modules, on the standoffs of the bay; TC13 is the witness on the buck module (TPSM5D1806) that Issue 0.9 adds. The EPS's own sensor sits near the LDO and the load switch, and the charger module barely warms, so one node holds them all |
| `mcu` | TC08 | 22.5 | MCU carrier v1r2 with one LR2021 |
| `cm5_board` | TC03 | 45.0 | CM5 carrier v2r2 |
| `cm5_module` | TC04 | 12.0 | Compute Module 5 |
| `hs_lower` | TC05 | 55.6 | Heat sink lower part, C2 only |
| `hs_upper` | TC06 | 148.8 | Heat sink upper plate, C2 only |

The adapter plate (TC02) and the shroud (TC01) are boundaries at 20 °C. The plate is held at the setpoint, without the spacers between it and the coldplate, so if TC02 sits above 20 °C the rises above TC02 are what compares. The rails run from z −56.75 to +56.75 mm, z 0 on the cell axes, and the frame is cut into thirds at ±18.92 mm. The frame mass is the 521.4 g of the structure with the dummies from the CAD, less the dummies, the bay and the inserts, in equal thirds: with the four rails of 25.64 g and the Zm end plate of 58.17 g in the thirds where they sit, the nominal values move by a few hundredths of a degree at most.

| Link | Between | W/K | From |
|---|---|---|---|
| `rail_ends` | frame_zm, plate | 0.30 to 1.23 | The four bare rail end faces, 347.2 mm² under M3 at 1.0 N m, in series with the rail end blocks and the walls of the switch pockets above them |
| `rails_zm_mid`, `rails_mid_zp` | frame thirds | 1.55 | Four 6061 rails over 37.83 mm, at the harmonic mean of the section between the pockets |
| `bay_bolts` | bay, frame_mid | 0.6 to 3.6 | The 12 rail to bay bolts at 0.05 to 0.3 W/K each |
| `dummies_bay_c1` (C1) | dummies, bay | 0.003 to 0.03 | The dummies resting by gravity in the lower half of the PEEK insert bores, a strip contact under about 0.23 N |
| `dummies_bay_c2` (C2) | dummies, bay | 0.015 to 0.08 | The dummies pressed up against the top bores by the cradle pads, 0.08 W/K through the PEEK at best |
| `mcu_clamps`, `cm5_clamps` | board, its frame third | 0.05 to 0.40 | A set of four 20 mm PCB clamps and the spreading in the board; RD-20 has 0.1 for the CM5 |
| `cm5_mount` | module, carrier | 0.2 to 1.0 | The module on its two board to board connectors and four screws |
| `eps_bay` | eps, bay | 0.005 to 0.04 | The EPS board on the four PEEK standoffs of the bay inserts, with their bolts and the pins of the contact boards |
| `card_eps_cm5`, `card_mcu_eps` | | 0.005 to 0.05 | The interconnect cards of the 45 mm and 25 mm spacings, 37.5 mm and 17.5 mm long |
| `cm5_pads` (C2) | module, hs_lower | 1.5 to 4.76 | 543.5 mm² of TGP 3500ULM at 0.4 mm, 4.76 W/K through the pad alone |
| `al_cu_joint` (C2) | hs_lower, hs_upper | 2.5 to 15.5 | The Apiezon H joint of 6,873 mm² in series with the spreading out to the TC06 edge, the conductance the bench calibrates (open item 30) |
| `cradle_pads` (C2) | hs_upper, dummies | 2.0 to 12 | The four cradles of TGP 3500ULM strips, 864.5 mm² each |
| `cu_bay` (C2) | hs_upper, bay | 0.3 to 3.0 | Bare copper on the anodised bay, 1,504 mm² |

Near its Zm end each rail has a switch pocket, from z −49.6 to −37.0 mm, whose wall is 41.6 mm², and below it the end block of 7.1 mm averages 107 mm² with its bore and the M3 cross tap. The hold down bolt sits on the pocket floor, and on this article the Zm pockets hold no switch. So `rail_ends` takes 2.35 W/K for the pocket walls from the node down to the floor and 10.1 W/K for the end blocks, in series with the contact on the plate, which stays the unknown. Between the pockets the finished 1U rail averages 93.2 mm², and on the dev STEP its section runs from 60.3 mm² at the bolt holes to 123 mm² between the stations. Conduction along it goes by the harmonic mean of the section, 87.8 mm² over 296 slices of 0.25 mm of the finished rail, 0.711 of the 123.50 mm² profile, and the two links between the thirds take that mean. Slices taken as isothermal overestimate the conduction a little, and so does the 0.83 mm of pocket wall between z ±37.0 and the outer nodes, which the links take at the same mean, about 2 % in series.

Radiation joins the rails, the Zp end frame, the outer walls of the bay, the boards and, in C2, the sides of the lower part to the shroud, through the open sides of the frame; the Zm end plate to the adapter plate; the boards to each other; and the bare dummies to the bay. The bay has no floor over the cells, so in C1 the CM5 module and carrier look up at the undersides of the bare dummies (emissivity 0.09) and at the inserts, and in both configurations the EPS looks down at their tops. The links to the shroud are written for a black shroud. The plan gives an aluminium mini shroud without its finish, so a factor between 0.25 (bare inside) and 1 scales all of them with one draw. The four rails are black hard anodised on this article, Type III of 25 µm, so another factor takes their emissivity between 0.78 and 0.88, with one draw for the three thirds. NASA RP-1121 gives normal emittances of 0.82 to 0.88 for black anodising, and the hemispherical emittance of such a coating runs a few percent lower, so the range goes from that under the lowest normal value up to the highest. The Zp end frame, the Zm end plate, the bay and the clamps are clear Type II, taken at 0.5 to 0.8. Radiation to the shroud carries 0.8 W of the 6.9 W that leave the article at the end of C1 S2 (0.4 to 1.6 W), and about 1.0 W in C2.

| Load, W | S1 | S2 |
|---|---|---|
| `cm5_module` | 2.22 | 5.73 |
| `cm5_board` | 0.30 | 0.30 |
| `eps` | 0.48 | 0.87 |
| `mcu` | 0.18 | 0.18, and 0.53 during the 8 min LR2021 burst 30 min into S2 |

These are the loads of RD-20: `cm5_on` of 2.8 W idle and 6.7 W under stress, each with the carrier and the loss of the 5 V buck, split as a 10 % buck loss in the EPS, 0.30 W on the carrier and the rest in the module; `eps_base` 0.2 W; `mcu1_radio_rx` 0.18 W. The burst adds the 0.19 W the LR2021 keeps and the 0.16 W of RF into a dummy load at the carrier.

Each configuration starts at 20 °C and soaks in S1 until the hottest of TC03 and TC04 moves less than 0.5 °C over 10 min, and in C2 TC07 too, after at least 45 min (Table 8-1; in C1 TC07 is recorded and not required). It then runs S2 for 120 min and the S1 recovery for 60 min.

## First prediction

Each cell gives the nominal run, every unknown at the geometric mean of its range, and in brackets the 5th to 95th percentile of 300 runs with every unknown drawn log uniformly. °C unless marked.

| Run | Config | State | TC03 | TC04 | TC07 | TC05 − TC06 | Minutes to stable |
|---|---|---|---|---|---|---|---|
| 1 | C1 | S1 | 37.6 (30.1 to 49.7) | 42.3 (34.1 to 54.7) | 21.1 (20.8 to 22.2) | | 45 (45 to 61) |
| 2 | C1 | S2 | 61.5 (43.9 to 86.8) | 73.8 (54.0 to 100.6) | 29.2 (26.4 to 34.2) | | 47 (45 to 60) |
| 3 | C2 | S1 | 27.5 (25.2 to 30.8) | 28.2 (26.3 to 31.7) | 27.2 (25.2 to 30.4) | 0.29 (0.13 to 0.61) | 61 (47 to 85) |
| 4 | C2 | S2 | 39.4 (33.4 to 47.0) | 42.1 (37.2 to 50.2) | 39.7 (34.6 to 47.6) | 0.71 (0.31 to 1.49) | 69 (53 to 98) |

The S1 recovery, 60 min after S2:

| Config | TC03 | TC04 | TC07 | TC07 over the recovery | Bay time constant from TC07 |
|---|---|---|---|---|---|
| C1 | 38.7 (30.5 to 52.0) | 43.5 (34.6 to 57.4) | 30.0 (26.8 to 35.3) | keeps rising, peaks 33 min in (11 to 60), and ends +0.5 °C from the end of S2 (−0.9 to +1.3) | not identifiable in any of the 300 runs |
| C2 | 30.6 (26.8 to 36.5) | 31.6 (28.2 to 38.0) | 30.7 (27.2 to 37.0) | falls from the start, −9.4 °C in all (−11.3 to −7.6) | 31 min (23 to 43) |

`sim/results/tvac-prediction.json` holds every value of the runs, among them TC08, TC12, the heat that reaches the plate and the shroud, how far TC07 moves over the last 10 min of S2, the share of the runs that meet each threshold and the sensitivity to each interface. A share is the fraction of the runs over the assumed ranges that meets the threshold, not a probability: it says how much of the range of the unknowns, drawn log uniformly, falls on each side, and 300 runs leave it a sampling spread of about ±2 %.

## What it says for the plan

**X and Y (Table 9-1).** The heat sink lowers TC03 under max load by 22.1 °C in the nominal run, and by 8.4 to 43.8 °C from the 5th to the 95th percentile, so X of at least 10 °C holds in 87 % of the runs. TC07 in C2 under max load is 39.7 °C, 34.6 to 47.6 °C, under Y of 45 °C in 85 % of the runs, which is not yet the comfortable margin that 9.2 asks for. Moving one unknown at a time to the ends of its range shows what decides each, ranked by the larger of the two changes:

| Value | The three unknowns that move it most (low end / high end of the range) |
|---|---|
| X, TC03 drop | `cm5_clamps` +23.0 / −14.2 °C, `cu_bay` −3.6 / +1.7, `bay_bolts` −1.8 / +0.9 |
| Y, TC07 in C2 S2 | `rail_ends` +6.1 / −4.1 °C, `cu_bay` +5.3 / −2.4, `bay_bolts` +2.7 / −1.3 |
| TC04 in C1 S2 | `cm5_clamps` +25.7 / −17.9 °C, `cm5_mount` +14.3 / −6.6, `rail_ends` +6.5 / −4.0 |
| TC05 − TC06 in C2 S2 | `al_cu_joint` +1.01 / −0.42 °C, then nothing above 0.14 |

The shroud finish moves Y by +1.0 / −1.6 °C and TC04 in C1 by +0.8 / −1.3 °C. The finish of the rails, the finish of the Zp end frame and the EPS on its standoffs each move them by 0.2 °C or less. The path from the CM5 carrier into the frame decides X: the better it is, the less the heat sink adds. Test 6 measures it in C1 (Table 3-8), and the bench calibration of the path from the CM5 carrier through a clamp into the rail (step 3.6b) narrows X the most before the campaign. Y rests on the joints between the bay and the boundary, the rail ends on the plate with the switch pockets above them, and the copper on the bay.

**The CM5 in C1.** TC04 under max load in C1 is 73.8 °C nominal, 54.0 to 100.6 °C, above the 85 °C rating of the module and its SDRAM in 30 % of the runs, and TC03 passes its 75 °C abort in 23 %. The model has no SoC node, and the SoC runs hotter than the module around it, so C1 may also throttle near 80 °C (Table 6-2), which 9.2 counts in favour of the heat sink whatever the ΔT. Both depend most on the clamp path that step 3.6b calibrates, and TC04 then on the mount of the module.

**Where the heat of the heat sink goes.** At the end of S2 in C2, 4.4 W cross the Al to Cu joint (3.2 to 5.1 W), and 4.2 W of it leave the copper into the bay through the bare joint, against 0.2 W into the dummies. The cradle pads bind the dummies to the copper, TC07 within 0.1 °C of TC06 in the nominal run, and the dummies pass on to the bay only what the PEEK lets through. So the heat that TC05 − TC06 and the bench conductance give is mostly heat into the structure: the upper bound of 9.2 lies far above what reaches the cells once the bay has settled, and the cells mainly take heat while they warm.

**Stabilisation (open item 4).** S2 stays at 120 min in both configurations, and in C1 TC07 is recorded and not required. C1 meets its criterion within 110 min of S2 in all 300 runs, 47 min in the nominal run (45 to 60 min from the 5th to the 95th percentile). C2 meets its criteria within 110 min in 299 of the 300 runs and within the 120 min in all of them, 69 min in the nominal run (53 to 98 min). TC07 in C1 is still on its way at the end of S2, 0.6 °C over the last 10 min in the nominal run (0.4 to 0.8): the bay has no floor under the cells, so the CM5 module and carrier radiate about 0.11 W straight into the bare dummies (0.06 to 0.20 W), while the bay brings them about 0.01 W, and coupled this weakly they take hours to settle. In C1 S1 the criterion is met at 45 min, with TC07 still about 3 °C below TC12, so the TC07 of run 1 is a value on the way and not a steady state.

**The bay time constant.** In C1 TC07 keeps rising for about half an hour into the recovery, on the CM5 heat it still carries, so an exponential fit of its decay is not identifiable in any of the 300 runs. Fitting 166 dTC07/dt = G (TC12 − TC07) over S2 and the recovery gives 0.030 W/K nominal, 2.7 times the model's coupling between the dummies and the bay, and 0.3 to 4.6 times it over the runs, because the fit puts the CM5 radiation on the path between TC12 and TC07. In C2 TC07 falls with a time constant of 31 min, but that is the heat sink, the bay and the frame cooling together: 166 J/K over it gives 0.091 W/K, 2.5 times the model's coupling between the dummies and the bay, while the copper holds them through 4.9 W/K. So neither recovery gives the pack to structure conductance by C over τ, and Table 3-8 takes it from the fit of the network to the four runs and both recoveries, with the CM5 radiation in it.

## The extra steps of Issue 0.9

Issue 0.9 adds two steps in C2 after the main runs (#313, December 16), each from the article settled unpowered at 20 °C:

- **Cold point**, day 5: plate and shroud at 0 °C, the stack idle (S1), soaked to the criteria of C2.
- **Hot steps**, day 6: max load (S2) at 40 °C, then 50 °C, then 5 °C steps until the CM5 throttles or TC03 reaches 80 °C. The aborts of these steps are TC03 at 80 °C and TC13, the witness on the buck module (TPSM5D1806), at 95 °C, the governing EPS limit. The EPS's own sensor has no abort, and neither has the charger, which has no input in the chamber (env-testing, December 17).

`tvac.json` holds them under `steps`. Each step soaks like S1, the criteria of C2 after at least 45 min and at most 240 min, with the loads of the state and no burst, and the boundary steps at once. A hot step ends early when TC03 reaches 80 °C or TC13 95 °C, and the sequence ends with it. The model has one EPS node, which holds TC13 on the buck module, the EPS's own sensor near the LDO and the load switch, and the charger module, so TC13 also stands for the EPS's own sensor. The model has no SoC node either, so it does not say where throttling sets in until Test 3 gives the offset between the SoC and TC04.

| Boundary | State | Runs | TC03 | TC04 | TC07 | TC05 − TC06 | TC13 | Minutes |
|---|---|---|---|---|---|---|---|---|
| 0 °C | S1 | 300 | 10.6 (7.2 to 15.3) | 11.5 (8.8 to 16.4) | 10.6 (7.8 to 15.4) | 0.29 (0.12 to 0.62) | 16.0 (12.4 to 19.9) | 72 (64 to 73) |
| 40 °C | S2 | 300 | 57.8 (52.3 to 65.2) | 60.5 (55.8 to 68.5) | 58.0 (53.2 to 65.8) | 0.70 (0.31 to 1.48) | 63.3 (58.4 to 68.9) | 106 (85 to 141) |
| 50 °C | S2 | 300 | 67.5 (62.2 to 74.9) | 70.2 (65.6 to 78.1) | 67.7 (63.0 to 75.5) | 0.70 (0.31 to 1.47) | 72.6 (67.9 to 78.2) | 68 (58 to 80) |
| 55 °C | S2 | 300 | 72.4 (67.2 to 79.5) | 75.1 (70.6 to 82.1) | 72.6 (68.0 to 79.2) | 0.70 (0.31 to 1.47) | 77.3 (72.7 to 82.3) | 50 (45 to 56) |
| 60 °C | S2 | 285 | 77.3 (72.1 to 79.7) | 79.9 (75.5 to 84.3) | 77.5 (72.9 to 81.7) | 0.70 (0.30 to 1.46) | 81.9 (77.4 to 85.4) | 50 (12 to 53) |
| 65 °C | S2 | 212 | 79.4 (76.7 to 79.8) | 81.8 (80.1 to 85.5) | 79.2 (77.1 to 83.2) | 0.70 (0.29 to 1.46) | 83.6 (81.0 to 86.8) | 16 (4 to 48) |
| 70 °C | S2 | 84 | (79.1 to 79.9) | (80.8 to 85.6) | (77.8 to 83.7) | (0.30 to 1.47) | (82.6 to 87.9) | (1 to 24) |

Runs is how many of the 300 reach the step. A step that ends early gives its last 10 min before the stop. The nominal run stops 16 min into 65 °C on TC03. Over the 300 runs the sequence ends at 55 °C in 15, at 60 °C in 73, at 65 °C in 128, at 70 °C in 83 and at 75 °C in 1, each time on TC03.

The boundary at which each limit is reached in steady state under the loads of S2:

| Limit | Boundary |
|---|---|
| TC03 at 80 °C | 61.5 (53.5 to 67.1) |
| TC04 at 85 °C | 63.8 (55.3 to 68.8) |
| TC13 at 95 °C, its abort | 72.6 (66.5 to 77.4) |
| TC13 at 85 °C, information only | 61.8 (55.5 to 67.0) |

**What it says for the plan.** The rises above the boundary hardly move. In steady state TC03 sits 19.7 °C above a 20 °C boundary and 19.1 °C above 40 °C, since radiation to the warmer shroud takes a little more of the heat. The hot steps end on the criterion about 1.3 °C short of that, so TC03 reads 17.8 °C over 40 °C and 17.5 °C over 50 °C, against 19.4 °C over 20 °C after the fixed 120 min of run 4. The cold point comes down from 20 °C while S1 of run 3 goes up to it, so the criterion meets them on either side of the steady state, about 1.5 °C each, and TC03 lies 10.6 °C over the 0 °C boundary against 7.5 °C over 20 °C in run 3. The EPS node runs above the CM5 carrier in every hot step, 5.5 °C at 40 °C. It reaches the 95 °C abort of TC13 only at a boundary of 72.6 °C, about 11 °C above where TC03 reaches 80 °C, so in the model TC03 ends the sequence in every run, with TC13 at about 84 °C and below 90 °C. The test plan expects the TPSM5D1806 to limit the hot steps. If TC13 leads in the chamber, the model underestimates the EPS node, or how much of the buck module's heat stays at its sensor. The 40 °C step takes the longest, 106 min (85 to 141), because it starts from 20 °C, the 50 °C step 68 min (58 to 80), and the steps after it about 50 min. The loads stay those of 20 °C, while the CM5 draws more as it warms and throttles at a fixed SoC temperature, so the hardware may end the sequence one step earlier than the model.

## What still has to be replaced

- The loads, by the Test 3 measurements, split per node with the rail telemetry of Table 7-6.
- The masses of the boards and of the module, which Test 2 weighs each on its own.
- The conductance from the CM5 carrier through the clamps into the rail (step 3.6b) and the bench conductance of the heat sink (open item 30).
- The contact layout of the adapter plate and the rail end faces against it.
- The range of every other joint, which comes from contact conductance data and not from this hardware.
- The finish inside the mini shroud, and the emissivity of the clear anodising, which the model takes at 0.5 to 0.8.
- The offset between the SoC and TC04, which decides at which hot step throttling starts, and how the CM5 power rises with temperature (Test 3).
- The temperatures are chamber values with plate and shroud at 20 °C, and at the boundaries of the extra steps, not flight predictions (9.3).

The reply on #313 proposed to move the 2U model of `model.py` onto `network.py` in the same change and to check the 2U summaries of #295. It keeps its own three node thermal step for now: moving it changes every 2U run in its last digits, so it waits for the conductances fitted after the campaign, when the 2U runs are redone with them anyway.
