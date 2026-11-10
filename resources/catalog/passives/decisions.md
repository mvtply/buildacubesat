# Passive defaults – decision log

Numbered decisions behind `bac-passives-capacitors.csv` and `bac-passives-resistors.csv`. The `notes` column references entries here as "decision N". New decisions are appended with the next number; superseded entries stay in the log with their status updated. Open sourcing items are tracked in README.md section 7.

Consolidated from the EPS v2r3, CM5 carrier v2r1, buck module v2r2, charger module v1r3 and MCU carrier BOMs on 2026-10-08.

## 1. Decisions

| # | Scope | Topic | Decision | Status |
| --- | --- | --- | --- | --- |
| 1 | EPS R1111 | 18k7 with source MPN `TNPW060318R7BEEA` | The source MPN encodes 18.7 Ω. Value is 18.7 kΩ; flight part `TNPW060318K7BEEA`, dev `RT0603BRD0718K7L`. | Resolved |
| 2 | CM5 C1002, C1010 | 1n vs 100p (`GCM1885C1H101JA16D` encodes 100 pF) | Confirmed 1 nF; the 1n rows replace the source MPN. 100p stays in the catalog as a value. | Superseded by 32 |
| 3 | Charger C6 | 47n vs 47p (`C0603C470K3RACTU` encodes 47 pF) | Confirmed 47 nF; the 47n rows replace the source MPN. | Resolved |
| 4 | Charger C1, C3 | 2u2 labeled 25 V, source MPN `GRM188Z71C225KE43D` is 16 V | 25 V is required; use the 2u2 0805 25 V rows (see 13). | Resolved |
| 5 | All | 2u2 and 4u7 package options | Initial 0603/0805 option set. | Superseded by 13 |
| 6 | Buck C1, C2 and outputs | Polymer capacitor cases | 2917 is allowed for inputs only; outputs stay ≤1411. Input proposal `T598D476M025ATE060`; output proposal `T598B476M010ATE070` (1411, ≤5 V). Verify land patterns. | Proposal, fit check open |
| 7 | EPS R804, R805 | Declared quantity 1 for two references | Both are populated; consolidated quantity is 2. The board BOM needs the fix. | Resolved |
| 8 | All | Precision resistors labeled 1 % with 0.1 % MPNs (`B` code) | Flight keeps 0.1 %. Dev may relax tolerance where LCSC availability requires it (see 16); 4k53 dev is the 1 % compromise. | Resolved |
| 9 | Buck R2, R8, R12, R14, R15 | Nominal 90k, fitted `TNPW060390K9FEEA` (90.9 kΩ) | 90.9 kΩ is accepted; the catalog carries 90k9 only. Reconfirm the divider result before any future substitution. | Resolved |
| 10 | Dev | 10u 0805 X5R, 85 °C limit | Accepted for dev. The new 2u2 0805 dev default is X7R, 125 °C. | Resolved |
| 11 | Flight | 10u and 22u X7S (±22 %) vs X7R (±15 %) | X7S accepted after an effective-capacitance review. X7R alternatives listed: 10u 25 V in 1210; 22u 16 V soft in 1210 for ≤5 V rails only. | Resolved, conditional |
| 12 | Flight | 0402 and 0603 terminations | No qualified soft-termination 0402 verified; keep standard-termination automotive 0402 and review placement for board flex. Standard 0603 alternatives are listed next to the soft GCJ defaults. | Resolved |
| 13 | All | 2u2 and 4u7 package policy | 0805 for both grades. Existing 0603 placements need PCB changes; buck C9 is already 0805. | Resolved |
| 14 | All | 10p tolerance | 0.1 % (±0.01 pF) has no verified automotive candidate. Dev uses 5 %; flight proposes 1 % in 0402 and 0603. Validate the oscillator load and parasitic budget. 2026-10-29: the 0603 1 % part is released for now for the EPS main v2r4; 0402 stays a proposal. | 0603 accepted for now; 0402 proposal |
| 15 | All | 10p, 470p, 560p dielectric | C0G/NP0 for these small precision values (560p replaces an X7R on the CM5). | Resolved |
| 16 | Dev | LCSC availability | Dev release requires an exact LCSC listing in the same package. Performance may change (tolerance, TCR), the footprint may not. Rows without a listing are `sourcing-open` or `proposal`. | Sourcing gate |
| 17 | EPS shunts | 2m retained, 20m added | Keep the legacy 2m rows; add the 20m four-terminal 0612 proposal (dev `D1CPA0612QR020FF-T50`, flight `…FFA-T50`) for the next EPS revision. Check continuous current against the power policy (25). 2026-10-09: 20m accepted for now; dev 2m row removed. | Superseded by 35 |
| 18 | MCU carrier R426, R427, R430 | 50m `D1CPC0306QR050FF-T50` | Dev part retained with the existing four-pad 0306 footprint although it has no LCSC listing (conflict with 16 recorded). Flight proposal `WRL1206L4R050DA-T5` (1206 four-pad) declined 2026-10-09: no footprint change. No flight part yet. | Superseded by 35; footprint rule stands |
| 19 | Buck C1, C2 | 25 V polymer category voltage 16.75 V at 125 °C | Input is 12 V and 125 °C is unlikely. Keep dev `T591D476M025ATE060`; flight `T598D476M025ATE060`. Not suitable for a future 17 V VBAT input at 125 °C. | Resolved |
| 20 | All | Bulk capacitor height | Low profile required: output ≤2.0 mm, input ≤3.1 mm. The 8 mm hybrid aluminum can (`EEHZC1H470V`) is removed. Verify assembled clearance. | Resolved |
| 21 | EPS C1103, R1103 | Former DNP options (`KTF350B226K55NHT00`, `D1WEL0603MR005F-T5`) | Both removed from the design and from the catalog. | Removed |
| 22 | Future | Possible 150 °C requirement for panel MPPT | No 150 °C default on present boards. Select exact size and voltage when the panel MPPT is defined (likely 0.1u, 1u, 10u). | Future only |
| 23 | MCU carrier C308 | LIS2MDL C1: 220 nF, ESR ≤200 mΩ, no test frequency given by ST | 0.22u placed directly at pins 5/6; review the manufacturer ESR/impedance curve. Obtain ST measurement conditions if formal compliance is needed. | Derived, test detail open |
| 24 | All | CAN split termination: 59 Ω on EPS, 60.4 Ω elsewhere | 60.4 Ω everywhere. 0603 on the EPS, 0402 on MCU carrier and CM5. Dev RT 0.1 %, flight TNPW 0.1 %; lower dev power accepted. | Resolved |
| 25 | Flight | Resistor derating policy | Proposal: ≤50 % of the temperature-derated general-mode rating; TNPW has zero budget at 125 °C. Shunts use their own curve. Verify PCB temperature in thermal vacuum and pulses against manufacturer curves. Numbers in README section 3.2. | Policy proposal |
| 26 | EPS R806 | 0R jumper is a configuration setting | Dev `RC0603JR-070RL`, flight `MCT0603MZ0000ZP500`; manufacturer current ratings apply, no high-current concern. | Resolved |
| 27 | All | MLCC effective capacitance | Budget the minimum at maximum DC bias, tolerance, temperature and aging from manufacturer curves. A higher voltage rating alone does not guarantee capacitance. | Rule, README 3.1 |
| 28 | All | Converter capacitors | Validate the allowed C/ESR window, ripple at actual temperature and frequency, startup, transients and loop stability before any replacement. | Rule, README 3.1 |
| 29 | All shunts | TFT four-terminal shunts lack LCSC listings | Find a four-terminal shunt family listed at both LCSC and DigiKey, in the existing footprints (0612 for 2m/20m, 0306 for 50m), with a flight-grade member. TFT rows stay as interim parts. 2026-10-29: closed as an accepted exception – PCBWay, who assemble Build a CubeSat boards, source the TFT shunts outside LCSC, so dev 20m and 50m are `active` without LCSC; the 50m dev part (no AEC-Q200 CPC0306 exists) is accepted for flight. | Superseded by 35 |
| 30 | Charger 657k | Dev `RN73H1JTTD6573B50` (0.1 %) had no LCSC stock | Dev uses the flight part `RN73H1JTTD6573F100` (1 %, 100 ppm, AEC-Q200, LCSC C4209350); one MPN for both grades. | Resolved |
| 31 | All | DigiKey column | `digikey` holds the cut-tape code where verified, otherwise the verified reel listing, marked in `notes`. Replaces the earlier rule of keeping reel-only codes in `notes`. | Rule, README 2.4 |
| 32 | All | CAN split termination capacitor | 4n7 C0G replaces 1n (decision 2): with 2 × 60R4 the common-mode corner is about 1.1 MHz, so common-mode noise over the arbitration and data-phase bands is filtered better (TI SLLA270 p. 8). The cap carries only common-mode current, so the FD data phase is unaffected; TI characterises the 8 Mbps TCAN1044A-Q1 with C_SPLIT = 4.7 nF (datasheet p. 6). This replaces the 1n rationale of the EPS ticket. 0603 for both grades: dev `CC0603JRNPO9BN472`, flight `GCM1885C1H472JA16D`; no AEC-Q200 C0G 4n7 in 0402 found. C0G becomes the 4n7 0603 default, the X7R 0603 rows move to alternative. EPS and CM5 change at their next revision (CM5 C1002/C1010 to 0603); MCU carrier v1r1 as a production change where its pads allow. | Resolved |
| 33 | EPS C804, C808 | LSE load capacitors for the 6 pF crystal | 4p7 C0G 0603, ±0.1 pF in both grades (dev `CC0603BRNPO9BN4R7`, flight `GCM1885C1H4R7BA16D`), for the Epson `X1A0001410006` (CL 6 pF) that replaces the 9 pF Geyer `12.87180` on the EPS main v2r4. CL = 2 × (CLO − Cs) gives ~5 pF per capacitor at an assumed ~3.5 pF stray; 4p7 is the nearest E12 value. Gain margin ~6.7 on the STM32F405 LSE (AN2867 asks ≥ 5). | Resolved |
| 34 | Buck C7, C8, C10–C13 | Output capacitors | The TPSM5D1806 needs its Table 7-3 minimum output capacitance (5 V: 50 µF, 3.3 V: 75 µF, effective) as ceramic; polymer only adds to it (DS SLUSDV8B §7.3.7, p. 17; Table 7-3, p. 15). The 47u 1411 polymer outputs had no ceramic share. Dev `GRM31CR61A107MEA8L` (100 µF, 10 V, X5R, 1206), three per rail: 55 µF effective at 3.3 V and 35 µF at 5 V (Murata SimSurfing, 2026-11-05); with −20 % tolerance and −15 % X5R at 85 °C about 112 µF (3.3 V) and 71 µF (5 V). Exceptions to section 3.1: 10 V instead of 25 V on ≤5 V rails, chosen on effective capacitance at bias; X5R instead of X7R, 85 °C maximum. No flight row – the buck module is not flight-rated. | Resolved (dev) |
| 35 | All shunts | Littelfuse L4CA/L4CC replace the TFT shunts | Closes the search of decision 29: a four-terminal family listed at both LCSC and DigiKey, in the existing footprints. 20m 0612: dev `L4CA0612LR020FNR` (LCSC C20349386), flight `L4CA0612LR020FNR-A` (AEC-Q200, L4CA 0612 DS rev. 09/26/23 p. 3). 50m 0306: `L4CC0306QLR050FNR` (LCSC C20349409) for both grades; no AEC-Q200 L4CC found, accepted for flight. Body and terminal dimensions match the TFT CPA0612 and CPC0306 exactly, the 0306 land pattern too (L4CA/C DS p. 5, TFT CPC0306 DS p. 4), so R-Shunt-0612-4T and the four-pad 0306 footprint (decision 18) stay; ratings unchanged (1 W and 0.33 W, ±1 %, ±50 ppm; L4CA/C DS p. 2). The TFT MPNs remain drop-in fallbacks sourced by PCBWay. 2m is no longer used and its flight row is removed; the L4CA 0612 range has no 2m. Open: derating curve against 25, operating range (not stated), LCSC stock, DigiKey cut-tape codes. | Accepted |

## 2. Sourcing items

Open items are tracked in README.md section 7.

| Item | Finding | Catalog status |
| --- | --- | --- |
| Dev 657k | Unified with flight `RN73H1JTTD6573F100`, LCSC C4209350 (2026-10-09) | `active` |
| Dev buck input `T591D476M025ATE060` | LCSC C19941073 confirmed | `active` |
| Dev EPS 2m `D1CPA0612RR002FF-T50` | Row removed (2026-10-09) | – |
| Flight EPS 2m `D1CPA0612RR002FFA-T50` | Row removed, 2m no longer used (2026-11-09, decision 35) | – |
| TFT 20m and 50m shunts | Replaced by Littelfuse L4CA/L4CC (2026-11-09, decision 35) | – |
| Dev 20m `L4CA0612LR020FNR` | LCSC C20349386, 152 pcs on 2026-11-09; DigiKey reel listing only | `active` |
| 50m `L4CC0306QLR050FNR` | LCSC C20349409, out of stock on 2026-11-09; DigiKey reel listing only | `active` |
| Flight 10u 0805 `GCJ21BC71E106KE02L` | MPN confirmed at Farnell (4813849); not at LCSC or DigiKey | `conditional` |
| Flight 62k 0603 `TNPW060362K0FHEA` | LCSC number found (C2131650) duplicates the 22k 0603 flight row; left blank | `active` |

## 3. Version history

| Version | Date | Change |
| --- | --- | --- |
| v0.5.0 | 2026-11-09 | Decision 35 added: Littelfuse L4CA/L4CC shunts replace TFT, 2m removed; decisions 17, 18 and 29 superseded; sourcing table updated |
| v0.4.2 | 2026-11-05 | Decision 34 added: ceramic 100u 1206 buck output caps (TPSM5D1806 ceramic minimum) |
| v0.4.1 | 2026-11-03 | Decision 33 added: 4p7 C0G LSE load caps for the 6 pF crystal (EPS main v2r4) |
| v0.4.0 | 2026-10-30 | Decision 32 added: CAN split termination 4n7 C0G in 0603; decision 2 superseded |
| v0.3.1 | 2026-10-29 | Decision 14: flight 10p 0603 released for now |
| v0.3.0 | 2026-10-29 | Decision 29 closed as an accepted exception; decisions 17 and 18 statuses and the sourcing table follow |
| v0.2.0 | 2026-10-09 | Decisions 17 and 18 updated; decisions 29–31 added; sourcing table updated |
| v0.1.0 | 2026-10-08 | Initial log, decisions 1–28 |
