# Passive defaults

Go-to capacitors and resistors for Build a CubeSat (BAC) boards: one part per value, package and grade, with the part's data (footprint, tolerance, ratings, datasheet) and the data a purchase needs (MPN, LCSC, DigiKey). A schematic carries only value and footprint (section 2.3); the BOM tool fills in the rest from here. The CSV files are the source of truth; the tables in this README are generated from them. Rules for picking and adding parts are in section 3.

## 1. Files

| File | Content |
| --- | --- |
| `bac-passives-capacitors.csv` | Capacitor catalog, dev and flight grade, one row per part |
| `bac-passives-resistors.csv` | Resistor catalog, dev and flight grade, one row per part |
| `decisions.md` | Numbered decision log behind the catalog and the decision references in `notes` |

Codeberg renders the CSV files as tables in the file view. Column definitions are in section 6.

## 2. How to use

### 2.1 Grades

- `dev` – commercial parts, sourced at LCSC, used on every board revision for development and education builds.
- `flight` – AEC-Q200 parts, soft termination where a qualified part exists, swapped in by value and package for flight builds.

A dev part and its flight counterpart share value and package. Shunts are the exception (decision 35): the 50m flight row is the dev part, accepted for flight. Flight-only alternatives in a larger package (10u in 1210) are marked as such. Where one part meets both gates, dev and flight rows carry the same MPN (657k, decision 30).

### 2.2 Picking a part

1. Find value and package in the table (section 4 or 5) or filter the CSV.
2. Take the row with role `default` and status `active`.
3. A `conditional` row is usable when the condition in `notes` holds (X5R only below 85 °C, X7S after an effective-capacitance check, 16 V only on ≤5 V rails).
4. An `alternative` row is a second option for the same value and package – different termination, dielectric or voltage – and `notes` says when it applies.
5. `proposal` rows are not released; `sourcing-open` rows are dev parts without a verified LCSC listing.

### 2.3 KiCad fields

Schematics stay thin (see [Schematics and BOMs](../../../README.md#schematics-and-boms)): a passive carries only these fields, and everything else in the CSV reaches the BOM through the BOM tool.

| KiCad field | CSV column | Note |
| --- | --- | --- |
| Value | `value` | R-notation as written in BAC schematics: `4k7`, `60R4`, `2u2`, `4n7`; below 1 µF as `0.1u`, `0.22u` |
| Footprint | `package` | A footprint whose name contains the package code – the BAC library's `R-0603`, `C-0603-0.1u`, `R-Shunt-0612-4T`; the `footprint` column gives the KiCad standard equivalent |
| Datasheet | – | Empty; the datasheet is in the catalog row (`datasheet`) |
| Description | – | Generic: `Resistor`, `Capacitor` |
| Manufacturer PN | – | Present on every symbol, empty on passives (a filled one pins a catalog row, see below) |

Manufacturer, LCSC, tolerance, voltage, power and package are not stored on the symbol. A part that is not fitted gets KiCad's *Do not populate* attribute.

The catalog, not the symbol, decides dielectric, tolerance and rating: a CAN termination `1n` on a `C-0603` footprint is C0G because the `default` 1n 0603 rows are. When one spot needs something else, prefer changing the catalog – an `alternative` row, or a new `default` if it should apply everywhere – and record why in `decisions.md`. As a one-off, a passive can carry the exact `Manufacturer PN` of a released catalog row; the BOM tool then takes that row instead of the default, but only for that row's grade, so it pins the dev or the flight part, not both.

### 2.4 Sourcing gates

- Dev gate: the exact MPN has an LCSC listing in the same package. A row without `lcsc` is `sourcing-open` or `proposal`, never `active`. Listings do not guarantee live stock; recheck at order time.
- Flight gate: manufacturer MPN and qualification. `lcsc` and `digikey` are conveniences; a blank means not verified on the `checked` date, not unavailable.
- `digikey` holds the cut-tape code where one was verified, otherwise the verified reel listing; `notes` then says "DigiKey code is a full-reel listing" (decision 31). Full reel is usually the cut-tape code with `-2-ND` instead of `-1-ND` (or `TR-ND` instead of `CT-ND`), Digi-Reel `-6-ND` or `DKR-ND`.

### 2.5 Adding or changing a part

1. Add or edit the CSV row; keep the controlled vocabularies in section 6 and set `checked` to the date the sourcing columns were verified (YYYY-MM-DD).
2. Record the reasoning as a numbered entry in `decisions.md` and reference it from `notes` ("decision 29").
3. Regenerate the tables in sections 4 and 5 from the CSV, or edit them by hand in the same order (value, package, grade, role).
4. Bump the version history in section 8.

## 3. Selection rules

### 3.1 Capacitors

- Rated voltage: 25 V MLCCs for ≤5 V rails; the 50 V rows for 12–17 V input rails. 16 V rows are conditional and for ≤5 V rails only. Exception: the 100u 1206 buck output rows are 10 V, chosen on effective capacitance at bias (decision 34). Polymer capacitors have their own category voltage at temperature (in `notes`).
- Dielectric: C0G/NP0 for small precision values (crystal load, filters, compensation). X7R elsewhere. Flight X7S (±22 % over temperature) is accepted after an effective-capacitance review; dev 10u 0805 and 100u 1206 X5R only within 85 °C.
- Package: 2u2 and 4u7 are 0805 in both grades (decision 13). 0402 only where the board needs the density (CM5 carrier); no qualified soft-termination 0402 was verified, so flight 0402 uses standard termination and the placement gets a board-flex review.
- Termination: the flight default in 0603, 0805 and 1210 is Murata GCJ soft termination. Standard-termination alternatives (KEMET AUTO, Murata GCM) are listed for 0603 where placement allows.
- Effective capacitance: budget the minimum at maximum DC bias, tolerance, temperature and aging from the manufacturer curves. A higher voltage rating alone does not guarantee more capacitance.
- Converter capacitors: before replacing, validate the allowed C/ESR window, ripple at the actual temperature and frequency, startup and transients, and loop stability.
- Height: bulk output capacitors ≤2.0 mm, input ≤3.1 mm (decision 20); verify assembled clearance.

### 3.2 Resistors

- Dev: Yageo RC 1 % thick film as the default; Yageo RT 0.1 % / 25 ppm thin film where the value needs it or where the RC listing was out of stock (same footprint); KOA RN73H for 657k (same part as flight, decision 30); Littelfuse L4CA (0612) and L4CC (0306) four-terminal shunts (decision 35).
- Flight: Vishay TNPW thin film, AEC-Q200 – 1 % / 50 ppm (F…H codes) for general values, 0.1 % / 25 ppm (B…E codes) where the dev part is 0.1 %; Vishay MCT automotive jumper; Littelfuse L4CA -A (AEC-Q200) for the 20m shunt and the L4CC dev part, accepted, for 50m (decision 35); KOA RN73H for 657k, which is outside the TNPW0603 range.
- Power: `power_w` is the rating to design against (for TNPW the general-mode P70). `power_max_w` is the manufacturer's advanced-mode ceiling and not a design budget. Continuous voltage at rated power is min(`voltage_max_v`, √(`power_w` × R)).
- Proposed flight power policy (approval pending, decision 25): design to ≤50 % of the temperature-derated general-mode rating. TNPW derates linearly from 70 °C to zero at 125 °C, so at ≤70 °C the budgets are 35 / 55 / 70 mW for 0402 / 0603 / 0805 and at a local 85 °C reference 25 / 40 / 51 mW. Shunts use their own curve: the 20m 0612 at 1 W, if it derates from 70 °C to zero at 155 °C (to be confirmed on the L4CA curve, decision 35), gives a 0.5 W budget and 5 A at ≤70 °C, about 4.5 A at 85 °C; 6 A continuous dissipates 0.72 W and exceeds the policy. Validate local PCB temperature, self-heating and heat removal in thermal vacuum, and pulses against the manufacturer pulse curves.
- Kelvin shunts need the four-pad footprint with independent sense routing. The rated voltage is the drop across the element, not the rail.
- CAN split termination is 60.4 Ω on all boards (decision 24); 59 Ω is retired.

## 4. Capacitors

Sorted by value, package, grade. Tolerance and voltage are the manufacturer ratings; see section 3.1 for the derating rules.

| Value | Pkg | Grade | Role | MPN | Dielectric | V | Tol. | Term. | Qual. | Status | LCSC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4p7 | 0603 | dev | default | `CC0603BRNPO9BN4R7` | C0G | 50 | ±0.1 pF | standard | commercial | active | C327022 |
| 4p7 | 0603 | flight | default | `GCM1885C1H4R7BA16D` | C0G | 50 | ±0.1 pF | standard | aec-q200 | active | C5749586 |
| 10p | 0402 | dev | default | `CC0402JRNPO9BN100` | C0G | 50 | 5 % | standard | commercial | active | C106199 |
| 10p | 0402 | flight | default | `GCM1555C1H100FA16D` | C0G | 50 | 1 % | standard | aec-q200 | proposal | C161145 |
| 10p | 0603 | dev | default | `CC0603JRNPO9BN100` | C0G | 50 | 5 % | standard | commercial | active | C106245 |
| 10p | 0603 | flight | default | `GCM1885C1H100FA16D` | C0G | 50 | 1 % | standard | aec-q200 | active | C126541 |
| 100p | 0603 | dev | default | `CC0603JRNPO9BN101` | C0G | 50 | 5 % | standard | commercial | active | C14665 |
| 100p | 0603 | flight | default | `GCM1885C1H101JA16D` | C0G | 50 | 5 % | standard | aec-q200 | active | C126543 |
| 470p | 0603 | dev | default | `CC0603JRNPO9BN471` | C0G | 50 | 5 % | standard | commercial | active | C106211 |
| 470p | 0603 | flight | default | `C0603C471J5GACAUTO` | C0G | 50 | 5 % | standard | aec-q200 | active | C561825 |
| 560p | 0402 | dev | default | `CC0402JRNPO9BN561` | C0G | 50 | 5 % | standard | commercial | active | C107008 |
| 560p | 0402 | flight | default | `GCM1555C1H561JA16D` | C0G | 50 | 5 % | standard | aec-q200 | active | C464953 |
| 1n | 0603 | dev | default | `CC0603JRNPO9BN102` | C0G | 50 | 5 % | standard | commercial | active | C106246 |
| 1n | 0603 | flight | default | `GCM1885C1H102GA16D` | C0G | 50 | 2 % | standard | aec-q200 | active | C17305852 |
| 4n7 | 0402 | dev | default | `CC0402KRX7R9BB472` | X7R | 50 | 10 % | standard | commercial | active | C106208 |
| 4n7 | 0402 | flight | default | `GCM155R71H472KA37D` | X7R | 50 | 10 % | standard | aec-q200 | active | C85860 |
| 4n7 | 0603 | dev | default | `CC0603KRX7R8BB472` | X7R | 25 | 10 % | standard | commercial | active | C505480 |
| 4n7 | 0603 | flight | default | `GCJ188R72A472KA01D` | X7R | 100 | 10 % | soft | aec-q200 | active | C415392 |
| 10n | 0603 | dev | default | `CC0603KRX7R8BB103` | X7R | 25 | 10 % | standard | commercial | active | C327204 |
| 10n | 0603 | flight | default | `GCJ188R72A103KA01D` | X7R | 100 | 10 % | soft | aec-q200 | active | C354383 |
| 22n | 0603 | dev | default | `CC0603KRX7R8BB223` | X7R | 25 | 10 % | standard | commercial | active | C106217 |
| 22n | 0603 | flight | default | `GCJ188R72A223KA01D` | X7R | 100 | 10 % | soft | aec-q200 | active | C408547 |
| 47n | 0603 | dev | default | `CC0603KRX7R8BB473` | X7R | 25 | 10 % | standard | commercial | active | C113811 |
| 47n | 0603 | flight | default | `GCM188R71H473KA55D` | X7R | 50 | 10 % | standard | aec-q200 | active | C161229 |
| 0.1u | 0402 | dev | default | `CC0402KRX7R9BB104` | X7R | 50 | 10 % | standard | commercial | active | C131394 |
| 0.1u | 0402 | flight | default | `GCM155R71H104KE02D` | X7R | 50 | 10 % | standard | aec-q200 | active | C85858 |
| 0.1u | 0603 | dev | default | `CC0603KRX7R8BB104` | X7R | 25 | 10 % | standard | commercial | active | C92490 |
| 0.1u | 0603 | dev | alternative | `CC0603KRX7R9BB104` | X7R | 50 | 10 % | standard | commercial | active | C14663 |
| 0.1u | 0603 | flight | default | `GCJ188R71E104KA12D` | X7R | 25 | 10 % | soft | aec-q200 | active | C354391 |
| 0.1u | 0603 | flight | alternative | `C0603C104K3RACAUTO` | X7R | 25 | 10 % | standard | aec-q200 | active | C172738 |
| 0.1u | 0603 | flight | alternative | `GCJ188R71H104KA12D` | X7R | 50 | 10 % | soft | aec-q200 | active | C161115 |
| 0.22u | 0603 | dev | default | `CC0603KRX7R8BB224` | X7R | 25 | 10 % | standard | commercial | active | C106857 |
| 0.22u | 0603 | flight | default | `GCJ188R71E224KA12D` | X7R | 25 | 10 % | soft | aec-q200 | active | C441745 |
| 0.22u | 0603 | flight | alternative | `GCM188R71E224KA55D` | X7R | 25 | 10 % | standard | aec-q200 | active | C161217 |
| 0.47u | 0603 | dev | default | `CC0603KRX7R8BB474` | X7R | 25 | 10 % | standard | commercial | active | C326058 |
| 0.47u | 0603 | flight | default | `GCM188R71E474KA64D` | X7R | 25 | 10 % | standard | aec-q200 | active | C161219 |
| 1u | 0603 | dev | default | `CC0603KRX7R8BB105` | X7R | 25 | 10 % | standard | commercial | active | C106858 |
| 1u | 0603 | flight | default | `GCJ188R71E105KA01D` | X7R | 25 | 10 % | soft | aec-q200 | active | C908553 |
| 1u | 0603 | flight | alternative | `GCM188R71E105KA64D` | X7R | 25 | 10 % | standard | aec-q200 | active | C85862 |
| 2u2 | 0805 | dev | default | `CC0805KKX7R8BB225` | X7R | 25 | 10 % | standard | commercial | active | C277470 |
| 2u2 | 0805 | flight | default | `GCJ21BR71E225KA01L` | X7R | 25 | 10 % | soft | aec-q200 | active | C782033 |
| 4u7 | 0805 | dev | default | `CC0805KKX7R8BB475` | X7R | 25 | 10 % | standard | commercial | active | C354262 |
| 4u7 | 0805 | flight | default | `C0805C475K3RACAUTO` | X7R | 25 | 10 % | standard | aec-q200 | active | C696371 |
| 4u7 | 0805 | flight | alternative | `GCJ21BR71C475KA01L` | X7R | 16 | 10 % | soft | aec-q200 | conditional | C161119 |
| 10u | 0805 | dev | default | `CC0805KKX5R8BB106` | X5R | 25 | 10 % | standard | commercial | conditional | C89831 |
| 10u | 0805 | flight | default | `GCJ21BC71E106KE02L` | X7S | 25 | 10 % | soft | aec-q200 | conditional |  |
| 10u | 1210 | dev | alternative | `CC1210KKX7R9BB106` | X7R | 50 | 10 % | standard | commercial | active | C596319 |
| 10u | 1210 | flight | alternative | `C1210C106K3RACAUTO` | X7R | 25 | 10 % | standard | aec-q200 | active | C129691 |
| 10u | 1210 | flight | alternative | `GCJ32EC71H106KA01L` | X7S | 50 | 10 % | soft | aec-q200 | active | C437431 |
| 10u | 1210 | flight | alternative | `GCJ32ER71E106KA18L` | X7R | 25 | 10 % | soft | aec-q200 | active | C5264264 |
| 22u | 1210 | dev | default | `CC1210KKX7R8BB226` | X7R | 25 | 10 % | standard | commercial | active | C5341638 |
| 22u | 1210 | flight | default | `GCJ32EC71E226KE02L` | X7S | 25 | 10 % | soft | aec-q200 | conditional | C2987944 |
| 22u | 1210 | flight | alternative | `GCJ32ER71C226KE01L` | X7R | 16 | 10 % | soft | aec-q200 | conditional | C417134 |
| 47u | 1411 | dev | default | `T521B476M016ATE055` | polymer-tantalum | 16 | 20 % | standard | commercial | active | C19940618 |
| 47u | 1411 | flight | default | `T598B476M010ATE070` | polymer-tantalum | 10 | 20 % | standard | aec-q200 | proposal | C2158185 |
| 47u | 2917 | dev | default | `T591D476M025ATE060` | polymer-tantalum | 25 | 20 % | standard | commercial | active | C19941073 |
| 47u | 2917 | flight | default | `T598D476M025ATE060` | polymer-tantalum | 25 | 20 % | standard | aec-q200 | proposal | C2158951 |
| 100u | 1206 | dev | default | `GRM31CR61A107MEA8L` | X5R | 10 | 20 % | standard | commercial | conditional | C883598 |

## 5. Resistors

Sorted by value, package, grade. `P` is `power_w`, the rating to design against.

| Value | Pkg | Grade | Role | MPN | Technology | Tol. | TCR | P (W) | Qual. | Status | LCSC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0R | 0603 | dev | jumper | `RC0603JR-070RL` | jumper |  |  |  | commercial | active | C95177 |
| 0R | 0603 | flight | jumper | `MCT0603MZ0000ZP500` | jumper |  |  |  | aec-q200 | active | C4085635 |
| 20m | 0612 | dev | shunt | `L4CA0612LR020FNR` | metal-foil | 1 % | 50 | 1 | commercial | active | C20349386 |
| 20m | 0612 | flight | shunt | `L4CA0612LR020FNR-A` | metal-foil | 1 % | 50 | 1 | aec-q200 | active |  |
| 50m | 0306 | dev | shunt | `L4CC0306QLR050FNR` | metal-foil | 1 % | 50 | 0.33 | commercial | active | C20349409 |
| 50m | 0306 | flight | shunt | `L4CC0306QLR050FNR` | metal-foil | 1 % | 50 | 0.33 | accepted | active | C20349409 |
| 10R | 0603 | dev | default | `RT0603BRD0710RL` | thin-film | 0.1 % | 25 | 0.1 | commercial | active | C861082 |
| 10R | 0603 | flight | default | `TNPW060310R0BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C844675 |
| 22R | 0402 | dev | default | `RC0402FR-0722RL` | thick-film | 1 % | 100 | 0.062 | commercial | active | C114765 |
| 22R | 0402 | flight | default | `TNPW040222R0FEED` | thin-film | 1 % | 25 | 0.07 | aec-q200 | active | C1708405 |
| 22R | 0603 | dev | default | `RC0603FR-0722RL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C107701 |
| 22R | 0603 | flight | default | `TNPW060322R0FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C3948491 |
| 60R4 | 0402 | dev | default | `RT0402BRD0760R4L` | thin-film | 0.1 % | 25 | 0.062 | commercial | active | C852867 |
| 60R4 | 0402 | flight | default | `TNPW040260R4BEED` | thin-film | 0.1 % | 25 | 0.07 | aec-q200 | active | C4269561 |
| 60R4 | 0603 | dev | default | `RT0603BRD0760R4L` | thin-film | 0.1 % | 25 | 0.1 | commercial | active | C861496 |
| 60R4 | 0603 | flight | default | `TNPW060360R4BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C1702878 |
| 100R | 0603 | dev | default | `RC0603FR-07100RL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C105588 |
| 100R | 0603 | flight | default | `TNPW0603100RFHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2131890 |
| 330R | 0603 | dev | default | `RC0603FR-07330RL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C105881 |
| 330R | 0603 | flight | default | `TNPW0603330RFHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130342 |
| 470R | 0603 | dev | default | `RC0603FR-07470RL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C114669 |
| 470R | 0603 | flight | default | `TNPW0603470RFHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130641 |
| 1k | 0402 | dev | default | `RC0402FR-071KL` | thick-film | 1 % | 100 | 0.062 | commercial | active | C106235 |
| 1k | 0402 | flight | default | `TNPW04021K00FHED` | thin-film | 1 % | 50 | 0.07 | aec-q200 | active | C2130362 |
| 1k | 0603 | dev | default | `RC0603FR-071KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C22548 |
| 1k | 0603 | flight | default | `TNPW06031K00FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2075219 |
| 2k2 | 0603 | dev | default | `RC0603FR-072K2L` | thick-film | 1 % | 100 | 0.1 | commercial | active | C114662 |
| 2k2 | 0603 | flight | default | `TNPW06032K20FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130569 |
| 2k4 | 0603 | dev | default | `RC0603FR-072K4L` | thick-film | 1 % | 100 | 0.1 | commercial | active | C114611 |
| 2k4 | 0603 | flight | default | `TNPW06032K40FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130558 |
| 2k7 | 0603 | dev | default | `RC0603FR-072K7L` | thick-film | 1 % | 100 | 0.1 | commercial | active | C114612 |
| 2k7 | 0603 | flight | default | `TNPW06032K70FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130454 |
| 3k3 | 0603 | dev | default | `RC0603FR-073K3L` | thick-film | 1 % | 100 | 0.1 | commercial | active | C108078 |
| 3k3 | 0603 | flight | default | `TNPW06033K30FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130985 |
| 4k53 | 0603 | dev | default | `RC0603FR-074K53L` | thick-film | 1 % | 100 | 0.1 | commercial | conditional | C273802 |
| 4k53 | 0603 | flight | default | `TNPW06034K53BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C2075111 |
| 4k7 | 0603 | dev | default | `RC0603FR-074K7L` | thick-film | 1 % | 100 | 0.1 | commercial | active | C99782 |
| 4k7 | 0603 | flight | default | `TNPW06034K70FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2131944 |
| 5k1 | 0402 | dev | default | `RT0402BRD075K1L` | thin-film | 0.1 % | 25 | 0.062 | commercial | active | C852856 |
| 5k1 | 0402 | flight | default | `TNPW04025K10BEED` | thin-film | 0.1 % | 25 | 0.07 | aec-q200 | active | C2088796 |
| 5k1 | 0603 | dev | default | `RC0603FR-075K1L` | thick-film | 1 % | 100 | 0.1 | commercial | active | C105580 |
| 5k1 | 0603 | flight | default | `TNPW06035K10FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130670 |
| 6k8 | 0603 | dev | default | `RC0603FR-076K8L` | thick-film | 1 % | 100 | 0.1 | commercial | active | C114632 |
| 6k8 | 0603 | flight | default | `TNPW06036K80FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130552 |
| 10k | 0402 | dev | default | `RC0402FR-0710KL` | thick-film | 1 % | 100 | 0.062 | commercial | active | C60490 |
| 10k | 0402 | flight | default | `TNPW040210K0FEED` | thin-film | 1 % | 25 | 0.07 | aec-q200 | active | C4313780 |
| 10k | 0603 | dev | default | `RC0603FR-0710KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C98220 |
| 10k | 0603 | flight | default | `TNPW060310K0FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130614 |
| 15k | 0603 | dev | default | `RC0603FR-0715KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C114661 |
| 15k | 0603 | flight | default | `TNPW060315K0FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130928 |
| 15k4 | 0603 | dev | default | `TNPW060315K4BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C844264 |
| 15k4 | 0603 | flight | default | `TNPW060315K4BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C844264 |
| 16k | 0603 | dev | default | `RC0603FR-0716KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C137788 |
| 16k | 0603 | flight | default | `TNPW060316K0FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2131629 |
| 17k4 | 0603 | dev | default | `RT0603BRD0717K4L` | thin-film | 0.1 % | 25 | 0.1 | commercial | active | C861167 |
| 17k4 | 0603 | flight | default | `TNPW060317K4BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C2075269 |
| 18k7 | 0603 | dev | default | `RT0603BRD0718K7L` | thin-film | 0.1 % | 25 | 0.1 | commercial | active | C705732 |
| 18k7 | 0603 | flight | default | `TNPW060318K7BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C3977432 |
| 22k | 0402 | dev | default | `RC0402FR-0722KL` | thick-film | 1 % | 100 | 0.062 | commercial | active | C82868 |
| 22k | 0402 | flight | default | `TNPW040222K0FHED` | thin-film | 1 % | 50 | 0.07 | aec-q200 | active | C2130245 |
| 22k | 0603 | dev | default | `RC0603FR-0722KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C114065 |
| 22k | 0603 | flight | default | `TNPW060322K0FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2131650 |
| 23k2 | 0603 | dev | default | `RT0603BRD0723K2L` | thin-film | 0.1 % | 25 | 0.1 | commercial | active | C861244 |
| 23k2 | 0603 | flight | default | `TNPW060323K2BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C2079022 |
| 24k3 | 0603 | dev | default | `RT0603BRD0724K3L` | thin-film | 0.1 % | 25 | 0.1 | commercial | active | C136968 |
| 24k3 | 0603 | flight | default | `TNPW060324K3BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C4269123 |
| 33k | 0603 | dev | default | `RC0603FR-0733KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C126359 |
| 33k | 0603 | flight | default | `TNPW060333K0FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130380 |
| 39k | 0603 | dev | default | `RC0603FR-0739KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C163424 |
| 39k | 0603 | flight | default | `TNPW060339K0FEEA` | thin-film | 1 % | 25 | 0.11 | aec-q200 | active | C2130304 |
| 47k | 0402 | dev | default | `RC0402FR-0747KL` | thick-film | 1 % | 100 | 0.062 | commercial | active | C93943 |
| 47k | 0402 | flight | default | `TNPW040247K0FHED` | thin-film | 1 % | 50 | 0.07 | aec-q200 | active | C2131775 |
| 47k | 0603 | dev | default | `RC0603FR-0747KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C105579 |
| 47k | 0603 | flight | default | `TNPW060347K0FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130817 |
| 56k | 0603 | dev | default | `RT0603BRD0756KL` | thin-film | 0.1 % | 25 | 0.1 | commercial | active | C705785 |
| 56k | 0603 | flight | default | `TNPW060356K0BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C4309062 |
| 62k | 0402 | dev | default | `RC0402FR-0762KL` | thick-film | 1 % | 100 | 0.062 | commercial | active | C137950 |
| 62k | 0402 | flight | default | `TNPW040262K0FHED` | thin-film | 1 % | 50 | 0.07 | aec-q200 | active | C4211100 |
| 62k | 0603 | dev | default | `RT0603BRD0762KL` | thin-film | 0.1 % | 25 | 0.1 | commercial | active | C136961 |
| 62k | 0603 | flight | default | `TNPW060362K0FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active |  |
| 66k5 | 0603 | dev | default | `RT0603BRD0766K5L` | thin-film | 0.1 % | 25 | 0.1 | commercial | active | C861515 |
| 66k5 | 0603 | flight | default | `TNPW060366K5BEEA` | thin-film | 0.1 % | 25 | 0.11 | aec-q200 | active | C2075645 |
| 68k | 0603 | dev | default | `RC0603FR-0768KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C114633 |
| 68k | 0603 | flight | default | `TNPW060368K0FHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2131615 |
| 90k9 | 0603 | dev | default | `RC0603FR-0790K9L` | thick-film | 1 % | 100 | 0.1 | commercial | active | C185305 |
| 90k9 | 0603 | flight | default | `TNPW060390K9FEEA` | thin-film | 1 % | 25 | 0.11 | aec-q200 | active | C2131438 |
| 100k | 0402 | dev | default | `RC0402FR-07100KL` | thick-film | 1 % | 100 | 0.062 | commercial | active | C60491 |
| 100k | 0402 | flight | default | `TNPW0402100KFEED` | thin-film | 1 % | 25 | 0.07 | aec-q200 | active | C4337066 |
| 100k | 0603 | dev | default | `RC0603FR-07100KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C14675 |
| 100k | 0603 | flight | default | `TNPW0603100KFHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2131750 |
| 220k | 0603 | dev | default | `RC0603FR-07220KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C123420 |
| 220k | 0603 | flight | default | `TNPW0603220KFHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C2130768 |
| 330k | 0603 | dev | default | `RC0603FR-07330KL` | thick-film | 1 % | 100 | 0.1 | commercial | active | C114618 |
| 330k | 0603 | flight | default | `TNPW0603330KFHEA` | thin-film | 1 % | 50 | 0.11 | aec-q200 | active | C4342234 |
| 657k | 0603 | dev | default | `RN73H1JTTD6573F100` | thin-film | 1 % | 100 | 0.1 | aec-q200 | active | C4209350 |
| 657k | 0603 | flight | default | `RN73H1JTTD6573F100` | thin-film | 1 % | 100 | 0.1 | aec-q200 | active | C4209350 |
| 1M | 0805 | dev | default | `RC0805FR-071ML` | thick-film | 1 % | 100 | 0.125 | commercial | active | C107700 |
| 1M | 0805 | flight | default | `TNPW08051M00FHEA` | thin-film | 1 % | 50 | 0.14 | aec-q200 | active | C2131455 |

## 6. Column reference

Common to both files:

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | text | Stable key `c-<value>-<package>-<grade>[-<variant>]` or `r-…`; unique within the file |
| `grade` | enum | `dev`, `flight` |
| `value` | text | R-notation as in the KiCad Value field |
| `value_f` / `value_ohm` | number | Value in farad or ohm |
| `package` | text | Imperial code (`0603`, `1210`, `2917`, `0612`, `0306`) |
| `package_metric` | text | Metric code (`1608`, `3225`, `7343`) |
| `footprint` | text | KiCad footprint `Library:Name`; blank where a board-library footprint is required |
| `manufacturer` | text | |
| `mpn` | text | Exact manufacturer ordering code |
| `tolerance` | number | Fraction: `0.01` = 1 % |
| `temp_min_c`, `temp_max_c` | number | Operating temperature range in °C |
| `qualification` | enum | `commercial`, `aec-q200`, `accepted` (no qualified part; fitted to flight builds by decision) |
| `role` | enum | `default`, `alternative`, `shunt`, `jumper` |
| `status` | enum | `active`, `conditional`, `proposal`, `sourcing-open` |
| `lcsc` | text | LCSC part number `C…`; blank = not verified |
| `digikey` | text | DigiKey cut-tape part number; blank = not verified |
| `datasheet` | url | Manufacturer product page or PDF |
| `checked` | date | YYYY-MM-DD of the last sourcing verification |
| `notes` | text | Row-specific conditions and references to `decisions.md` |

Capacitors only:

| Column | Type | Meaning |
| --- | --- | --- |
| `dielectric` | enum | `C0G`, `X7R`, `X5R`, `X7S`, `polymer-tantalum` |
| `voltage_v` | number | Rated voltage |
| `termination` | enum | `standard`, `soft` |
| `height_max_mm` | number | Maximum body height where it matters (polymers); blank otherwise |

Resistors only:

| Column | Type | Meaning |
| --- | --- | --- |
| `technology` | enum | `thick-film`, `thin-film`, `metal-foil`, `metal-alloy`, `jumper` |
| `tcr_ppm` | number | Temperature coefficient in ppm/°C |
| `power_w` | number | Rating to design against (TNPW: general-mode P70) |
| `power_max_w` | number | Manufacturer ceiling (TNPW advanced mode); blank where there is only one rating |
| `voltage_max_v` | number | Series voltage limit |
| `terminals` | number | `2`, or `4` for Kelvin shunts |

Numbers are plain and unformatted; display formatting (thousands separator, percent) happens in the consumer.

## 7. Open items

- Flight 62k 0603 `TNPW060362K0FHEA`: the LCSC number found (C2131650) is already on `TNPW060322K0FHEA` (22k 0603 flight). One of the two is wrong; the 62k LCSC cell stays blank until checked.
- `GCJ21BC71E106KE02L` (flight 10u 0805 X7S): MPN confirmed at Farnell (4813849); no LCSC or DigiKey listing.
- Flight 10p 1 % C0G: 0603 released for now (EPS main v2r4); 0402 is still a proposal pending the tolerance decision (decision 14).
- Flight polymer proposals `T598B476M010ATE070` (buck output, 1411) and `T598D476M025ATE060` (buck input, 2917) need a land-pattern check and converter loop/ripple validation (decision 6).
- Littelfuse shunts (decision 35): confirm the L4CA 0612 derating curve (DS p. 2) against the decision 25 numbers and the operating temperature range, which the datasheets do not state; LCSC stock is thin (20m) or out (50m); the DigiKey codes are full-reel listings, cut-tape codes not yet found; the 20m flight `L4CA0612LR020FNR-A` has no verified LCSC or DigiKey code.
- 3 flight rows have no LCSC number and 2 no DigiKey code. The flight gate does not need them.
- The flight power policy (decision 25) is a proposal awaiting approval.

## 8. Version history

| Version | Date | Change |
| --- | --- | --- |
| v0.4.0 | 2026-11-09 | Shunts move to Littelfuse (decision 35): 20m `L4CA0612LR020FNR` / `…-A`, 50m `L4CC0306QLR050FNR` for both grades; TFT rows replaced; 2m flight row removed; dev gate exception for the TFT shunts dropped |
| v0.3.8 | 2026-11-05 | Moved to `resources/catalog/passives/`; the link to the main README follows |
| v0.3.7 | 2026-11-05 | 100u 1206 X5R dev row (`GRM31CR61A107MEA8L`) for the buck module v2r3 output caps; section 3.1 voltage and dielectric exceptions; 47u 1411 notes (decision 34) |
| v0.3.6 | 2026-11-03 | 4p7 0603 C0G dev (`CC0603BRNPO9BN4R7`) and flight (`GCM1885C1H4R7BA16D`) rows for the EPS main v2r4 LSE load caps (decision 33) |
| v0.3.5 | 2026-10-30 | Section 2.3: `Manufacturer PN` present and empty on passives; no `BOM`/`DNP` fields, KiCad's DNP attribute instead |
| v0.3.4 | 2026-10-29 | Introduction: a schematic carries only value and footprint |
| v0.3.3 | 2026-10-29 | Section 2.3: how the catalog picks dielectric and rating, and how to deviate |
| v0.3.2 | 2026-10-29 | Section 2.3 rewritten for thin schematics: passives carry Value and Footprint only |
| v0.3.1 | 2026-10-29 | Flight 10p 0603 `GCM1885C1H100FA16D` released for now for the EPS main v2r4 (decision 14) |
| v0.3.0 | 2026-10-29 | Decision 29 closed as an accepted exception: the TFT shunts stay, dev 20m and 50m `active` without LCSC (PCBWay, who assemble Build a CubeSat boards, source the TFT shunts outside LCSC); the 50m dev part is accepted for flight (new flight row); `qualification` gains `accepted` |
| v0.2.0 | 2026-10-09 | Sourcing numbers filled in for 40 rows; DigiKey reel listings moved from `notes` to `digikey` (decision 31); 657k dev unified with the flight part (decision 30); dev 2m and flight 50m 1206 rows removed, 20m accepted, shunt family replacement opened (decision 29) |
| v0.1.0 | 2026-10-08 | Initial release: 55 capacitor rows and 100 resistor rows consolidated from the EPS v2r3, CM5 carrier v2r1, buck module v2r2, charger module v1r3 and MCU carrier BOMs; decisions 1–28 |
