# TVAC chamber scenario

The 1U article of the thermal vacuum campaign at Astrolayers in February 2027, BAC-TVAC-TN01 Issue 0.7, in the chamber. The test plan asks the simulation for a prediction frozen before the campaign (3.4, open item 27): TC03, TC04, TC07 and the heat sink ΔT TC05 − TC06 for runs 1 to 4, each averaged over the last 10 min of its state, plus the S1 recovery and the bay time constant, each with the range that the unknown interfaces give.

This is the first prediction, with the loads of RD-20, which are those of `bac2u.json`. The final one takes the loads measured in Test 3 and the heat sink part and interface table, and is tagged before Test 6, by February 8 if possible. After the campaign the same network is fitted to the four runs and the two recoveries.

## Run

```bash
python3 sim/tvac.py --out sim/results/tvac-prediction.json
python3 sim/tvac.py --set cu_bay=0.3 --samples 100 --out /tmp/insulator.json
python3 sim/tvac.py --samples 0 --series sim/build/tvac
```

The second line is a model variant, a thin polyimide film at the copper to bay joint, which comes out at the low end of the bare joint: a film that thin does not isolate the copper, only a thicker spacer would. The third gives the nominal run alone and writes C1 and C2 as CSV, one row every 10 s with one column per sensor, to set beside the campaign logs. `--set shroud_finish=1` takes a black shroud. The scenario uses the standard library only and takes about a minute and a half for the 300 draws of both configurations. `tvac-test.py` runs as a pre-commit hook.

## The network

`network.py` is a lumped network: nodes with a heat capacity, boundaries at a set temperature, conductive links in W/K and radiative links in m² (area times exchange factor), stepped with explicit Euler in substeps of half the shortest time constant of a node. `tvac.json` holds the article, with the source or the derivation of every value next to it, and marks as an assumption what nothing measured or in the CAD stands behind yet.

| Node | Sensor | J/K | What it holds |
|---|---|---|---|
| `frame_zm` | | 69.4 | Lower third of the frame and the Zm end plate, where the CM5 carrier is clamped |
| `frame_mid` | TC12 | 69.4 | Middle third, where the bay is bolted and the EPS clamped |
| `frame_zp` | | 69.4 | Upper third and the Zp end frame, where the MCU carrier is clamped |
| `bay` | | 84.7 | EPS bay and half of the PEEK inserts |
| `dummies` | TC07 | 189.9 | The four 6061 dummies (165.6 J/K) and the other half of the inserts |
| `eps` | | 40.5 | EPS v2r4 with its buck and charger modules |
| `mcu` | TC08 | 22.5 | MCU carrier v1r2 with one LR2021 |
| `cm5_board` | TC03 | 45.0 | CM5 carrier v2r2 |
| `cm5_module` | TC04 | 12.0 | Compute Module 5 |
| `hs_lower` | TC05 | 55.6 | Heat sink lower part, C2 only |
| `hs_upper` | TC06 | 148.8 | Heat sink upper plate, C2 only |

The adapter plate (TC02) and the shroud (TC01) are boundaries at 20 °C. The plate is held at the setpoint, without the spacers between it and the coldplate, so if TC02 sits above 20 °C the rises above TC02 are what compares. The frame mass is the 521.4 g of the structure with the dummies from the CAD, less the dummies, the bay and the inserts.

| Link | Between | W/K | From |
|---|---|---|---|
| `rail_ends` | frame_zm, plate | 0.29 to 1.50 | The four bare rail end faces, 347.2 mm² under M3 at 1.0 N m, in series with the rail end blocks and the rails down to them |
| `rails_zm_mid`, `rails_mid_zp` | frame thirds | 0.70 to 1.24 | Four 6061 rails of 40 to 70 mm² each over about 38 mm |
| `bay_bolts` | bay, frame_mid | 0.6 to 3.6 | The 12 rail to bay bolts at 0.05 to 0.3 W/K each |
| `dummies_bay_c1` (C1) | dummies, bay | 0.003 to 0.03 | The dummies resting by gravity in the lower half of the PEEK insert bores, a strip contact under about 0.23 N |
| `dummies_bay_c2` (C2) | dummies, bay | 0.015 to 0.08 | The dummies pressed up against the top bores by the cradle pads, 0.08 W/K through the PEEK at best |
| `eps_clamps`, `mcu_clamps`, `cm5_clamps` | board, its frame third | 0.05 to 0.40 | Four 20 mm PCB clamps and the spreading in the board; RD-20 has 0.1 for the CM5 |
| `cm5_mount` | module, carrier | 0.2 to 1.0 | The module on its two board to board connectors and four screws |
| `card_eps_cm5`, `card_mcu_eps`, `eps_bay` | | 0.005 to 0.05 | The 45 mm and 25 mm interconnect cards, and the EPS over the bay |
| `cm5_pads` (C2) | module, hs_lower | 1.5 to 4.76 | 543.5 mm² of TGP 3500ULM at 0.4 mm, 4.76 W/K through the pad alone |
| `al_cu_joint` (C2) | hs_lower, hs_upper | 2.5 to 15.5 | The Apiezon H joint of 6,873 mm² in series with the spreading out to the TC06 edge, the conductance the bench calibrates (open item 30) |
| `cradle_pads` (C2) | hs_upper, dummies | 2.0 to 12 | The four cradles of TGP 3500ULM strips, 864.5 mm² each |
| `cu_bay` (C2) | hs_upper, bay | 0.3 to 3.0 | Bare copper on the anodised bay, 1,504 mm² |

Radiation joins the rails, the Zp end frame, the outer walls of the bay, the boards and, in C2, the sides of the lower part to the shroud, through the open sides of the frame; the Zm end plate to the adapter plate; the boards to each other; and the bare dummies to the bay. The bay has no floor over the cells, so in C1 the CM5 module and carrier look up at the undersides of the bare dummies (emissivity 0.09) and at the inserts, and in both configurations the EPS looks down at their tops. The links to the shroud are written for a black shroud. The plan gives an aluminium mini shroud without its finish, so a factor between 0.25 (bare inside) and 1 scales all of them with one draw. Radiation to the shroud carries 0.7 W of the 6.9 W that leave the article at the end of C1 S2 (0.3 to 1.6 W), and about 0.9 W in C2.

| Load, W | S1 | S2 |
|---|---|---|
| `cm5_module` | 2.22 | 5.73 |
| `cm5_board` | 0.30 | 0.30 |
| `eps` | 0.48 | 0.87 |
| `mcu` | 0.18 | 0.18, and 0.53 during the 8 min LR2021 burst 30 min into S2 |

These are the loads of RD-20: `cm5_on` of 2.8 W idle and 6.7 W under stress, each with the carrier and the loss of the 5 V buck, split as a 10 % buck loss in the EPS, 0.30 W on the carrier and the rest in the module; `eps_base` 0.2 W; `mcu1_radio_rx` 0.18 W. The burst adds the 0.19 W the LR2021 keeps and the 0.16 W of RF into a dummy load at the carrier.

Each configuration starts at 20 °C, soaks in S1 until the hottest of TC03 and TC04 and TC07 each move less than 0.5 °C over 10 min (at least 45 min, Table 8-1), runs S2 for 120 min and the S1 recovery for 60 min.

## First prediction

Each cell gives the nominal run, every unknown at the geometric mean of its range, and in brackets the 5th to 95th percentile of 300 runs with every unknown drawn log uniformly. °C unless marked.

| Run | Config | State | TC03 | TC04 | TC07 | TC05 − TC06 | Minutes to stable |
|---|---|---|---|---|---|---|---|
| 1 | C1 | S1 | 36.5 (29.5 to 45.6) | 41.3 (34.0 to 52.2) | 21.0 (20.7 to 22.4) | | 45 (45 to 63) |
| 2 | C1 | S2 | 58.8 (42.3 to 78.3) | 71.2 (54.1 to 95.6) | 28.1 (25.2 to 32.9) | | 117 nominal, met in 138 of 300 runs (45 to 113 among them) |
| 3 | C2 | S1 | 27.4 (25.1 to 30.7) | 28.4 (26.5 to 31.6) | 27.4 (25.5 to 30.5) | 0.28 (0.12 to 0.62) | 62 (48 to 84) |
| 4 | C2 | S2 | 39.3 (33.0 to 46.6) | 42.5 (37.8 to 50.0) | 40.3 (35.4 to 47.3) | 0.66 (0.28 to 1.52) | 70 (55 to 98) |

The S1 recovery, 60 min after S2:

| Config | TC03 | TC04 | TC07 | TC07 over the recovery | Bay time constant from TC07 |
|---|---|---|---|---|---|
| C1 | 37.3 (29.7 to 47.5) | 42.1 (34.4 to 53.8) | 28.7 (25.5 to 33.5) | keeps rising, peaks 29 min in (10 to 60), and ends +0.3 °C from the end of S2 (−0.9 to +1.1) | not identifiable in any of the 300 runs |
| C2 | 30.6 (26.7 to 36.7) | 31.9 (28.5 to 38.1) | 31.0 (27.6 to 37.2) | falls from the start, −9.6 °C in all (−11.3 to −7.9) | 31 min (24 to 43) |

`sim/results/tvac-prediction.json` holds every value of the runs, among them TC08, TC12, the heat that reaches the plate and the shroud, the share of the runs that meet each threshold and the sensitivity to each interface.

## What it says for the plan

**X and Y (Table 9-1).** The heat sink lowers TC03 under max load by 19.6 °C in the nominal run, and by 7.6 to 34.4 °C from the 5th to the 95th percentile, so X of at least 10 °C holds in 85 % of the runs. TC07 in C2 under max load is 40.3 °C, 35.4 to 47.3 °C, under Y of 45 °C in 83 % of the runs, which is not yet the comfortable margin that 9.2 asks for. Moving one unknown at a time to the ends of its range shows what decides each, ranked by the larger of the two changes:

| Value | The three unknowns that move it most (low end / high end of the range) |
|---|---|
| X, TC03 drop | `cm5_clamps` +18.5 / −12.3 °C, `cu_bay` −3.2 / +1.5, `card_eps_cm5` +0.8 / −1.5 |
| Y, TC07 in C2 S2 | `rail_ends` +7.0 / −4.2 °C, `cu_bay` +4.7 / −2.2, `bay_bolts` +2.2 / −1.1 |
| TC04 in C1 S2 | `cm5_clamps` +21.5 / −16.2 °C, `cm5_mount` +14.4 / −6.6, `rail_ends` +7.8 / −4.4 |
| TC05 − TC06 in C2 S2 | `al_cu_joint` +0.95 / −0.40 °C, then nothing above 0.13 |

The shroud finish moves Y by +1.0 / −1.6 °C and TC04 in C1 by +0.6 / −1.0 °C. The path from the CM5 carrier into the frame decides X: the better it is, the less the heat sink adds. Test 6 measures it in C1 (Table 3-8), and a bench measurement of that path before the final prediction would narrow X the most. Y rests on the joints between the bay and the boundary, the rail ends on the plate and the copper on the bay.

**The CM5 in C1.** TC04 under max load in C1 is 71.2 °C nominal, 54.1 to 95.6 °C, above the 85 °C rating of the module and its SDRAM in 19 % of the runs, and TC03 passes its 75 °C abort in 12 %. The model has no SoC node, and the SoC runs hotter than the module around it, so C1 may also throttle near 80 °C (Table 6-2), which 9.2 counts in favour of the heat sink whatever the ΔT. Both depend most on the same clamp path.

**Where the heat of the heat sink goes.** At the end of S2 in C2, 4.1 W cross the Al to Cu joint (3.1 to 4.8 W), and 3.9 W of it leave the copper into the bay through the bare joint, against 0.2 W into the dummies. The cradle pads bind the dummies to the copper, TC07 within 0.1 °C of TC06 in the nominal run, and the dummies pass on to the bay only what the PEEK lets through. So the heat that TC05 − TC06 and the bench conductance give is mostly heat into the structure: the upper bound of 9.2 lies far above what reaches the cells once the bay has settled, and the cells mainly take heat while they warm.

**Stabilisation (open item 4).** In C2 both criteria are met within 110 min of S2 in all but 3 of the 300 runs. In C1 they are met within the 120 min in 138 of the 300 runs only, and within 110 min, which leaves a last 10 min wholly after them (8.4), in 123. What holds C1 back is TC07. The bay has no floor under the cells, so in C1 the CM5 module and carrier radiate about 0.10 W straight into the bare dummies at the end of S2 (0.06 to 0.17 W), while the bay brings them only about 0.03 W. The dummies head for a temperature above the bay's and, coupled this weakly, take hours to reach it, moving more than 0.5 °C in 10 min for most of S2. So in C1 TC07 reads mostly the CM5 radiation, and C1, not C2 as 8.1 expects, is the one that may need more than 120 min. In C1 S1 the criteria are met at the 45 min minimum in most runs, but TC07 is then still 3 °C below TC12, so the TC07 of run 1 is a value on the way and not a steady state.

**The bay time constant.** In C1 TC07 keeps rising for about half an hour into the recovery, on the CM5 heat it still carries, so an exponential fit of its decay is not identifiable in any of the 300 runs. Fitting 166 dTC07/dt = G (TC12 − TC07) over S2 and the recovery gives a conductance, 0.030 W/K nominal, but that is 2.6 times the model's coupling between the dummies and the bay (1.3 to 4.7 over the runs), because the fit puts the CM5 radiation on the bay path. In C2 TC07 falls with a time constant of 31 min, but that is the heat sink, the bay and the frame cooling together: 166 J/K over it gives 0.089 W/K, 2.4 times the model's coupling between the dummies and the bay, while the copper holds them through 4.9 W/K. So neither recovery gives the pack to structure conductance of Table 3-8 by C over τ. The fit of the whole network to the runs after the campaign does, with the CM5 radiation in it.

## What still has to be replaced

- The loads, by the Test 3 measurements, split per node with the rail telemetry of Table 7-6.
- The masses of the boards and of the module. Test 2 weighs the stack, the heat sink parts and the dummies (step 2.1), not each board, so this is an ask of its own.
- The rail section and the heights of the boards in the 1U stack, from the CAD.
- The range of every joint, which comes from contact conductance data and not from this hardware. The bench calibration of open item 30 pins `al_cu_joint`, and the heat sink table pins the geometry behind `cm5_pads`, `cradle_pads` and `cu_bay`.
- The finish inside the mini shroud.
- The temperatures are chamber values with plate and shroud at 20 °C, not flight predictions (9.3).

The reply on #313 proposed to move the 2U model of `model.py` onto `network.py` in the same change and to check the 2U summaries of #295. It keeps its own three node thermal step for now: moving it changes every 2U run in its last digits, so it waits for the conductances fitted after the campaign, when the 2U runs are redone with them anyway.
