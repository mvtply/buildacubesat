# IC defaults

Go-to ICs for Build a CubeSat (BAC) boards, grouped in slots. A slot is one function in one footprint: the part fitted on the reference board, the parts that fit the same footprint with other behavior or a higher qualification grade (automotive, enhanced product, space), and the preferred flight candidate. `bac-ics.csv` is the source of truth; the tables in this README are generated from it.

## 1. Files

| File | Content |
| --- | --- |
| `bac-ics.csv` | IC catalog, one row per part, grouped by `slot` |

Codeberg renders the CSV as a table in the file view. Column definitions are in section 5.

## 2. How to use

### 2.1 Roles

- `reference` – the part fitted on the board named in `used_on`. One per slot.
- `flight` – the preferred candidate for flight builds. It is the best option found, not a qualification claim: check `qualification` and `compat`.
- `alternative` – any other option, with the difference in `difference`.

Where the reference is already qualified (AEC-Q100/Q101/Q200 or space grade) it can stay in a flight build and the slot may have no `flight` row. The same holds for a part whose `qualification` is `accepted`: no qualified variant exists (a connector, a spacer), and it is fitted to flight builds by decision.

### 2.2 Compatibility

| `compat` | Meaning | Board change |
| --- | --- | --- |
| `reference` | The part on the reference board | – |
| `drop-in` | Same footprint, pinout and function | None |
| `drop-in-behavior` | Same footprint and pin positions; a pin function, default state or rating differs | Check `difference` against the circuit |
| `footprint-only` | Same land pattern, different pinout | Schematic and routing |
| `different-footprint` | Needs a new land pattern; listed when it is the obvious flight path | Layout |

### 2.3 Picking a part

1. Find the slot in section 3.
2. Dev builds use the `reference` row.
3. Flight builds keep a qualified or `accepted` reference, otherwise take the `flight` row. A `different-footprint` flight row means the change belongs in the next board revision.
4. Rows with `verified` = `false` have an MPN, pinout or ordering code that was not confirmed against a manufacturer document. Confirm before use.
5. `lifecycle` `nrnd` or `obsolete`: do not design in.

### 2.4 KiCad fields

Schematics stay thin (see [Schematics and BOMs](../../../README.md#schematics-and-boms)): an IC carries Reference, Value, Footprint, Datasheet and Description, plus `Manufacturer PN` – the one field the BOM tool resolves the part by. Manufacturer, LCSC and DigiKey numbers, ratings and the flight candidate stay in the catalog and reach the dev and flight BOMs from there. The other-parts catalog (`../other/`) follows the same rule.

| KiCad field | CSV column | Note |
| --- | --- | --- |
| Manufacturer PN | `mpn` | Exactly as in the CSV, packaging suffix included |
| Footprint | `footprint` | As used on the reference board; blank where no BAC board file was available |
| Datasheet | `datasheet` | Usually set by the library symbol |
| Value | – | Free text, house style manufacturer short name plus part (`TI INA219BIDCN`) |

### 2.5 Sourcing

- Dev gate as for passives: the exact MPN has an LCSC listing. A blank `lcsc` on a reference row means it was not found during research, not that the part is unavailable.
- The LCSC and DigiKey numbers were taken from distributor listings found during research on the `checked` date and not cross-checked one by one. Confirm before ordering.
- `digikey` holds the cut-tape code; reel-only listings are marked in `notes`.

### 2.6 Adding or changing a part

1. Add or edit the CSV row; keep the controlled vocabularies in section 5 and set `checked` (YYYY-MM-DD).
2. Cite the datasheet revision and page in `datasheet_ref` for every pin-function or rating claim in `difference`.
3. Regenerate sections 3 and 4 (`bac-kicad-maintain apply . --catalog` from the repository root) and bump the version history in section 8.

## 3. Slots

| Slot | Function | Reference | Flight | Used on |
| --- | --- | --- | --- | --- |
| `can-xcvr-sot23-8` | CAN FD transceiver, 3.3 V | `TCAN334GDCNR` | `TCAN3404DDFRQ1` (different-footprint) | mcu-carrier-single-v1r1, eps-main-v2r3 |
| `can-ctrl-vdfn14` | CAN FD controller, SPI | `MCP2518FDT-E/QBB` | reference is qualified | mcu-carrier-single-v1r1 |
| `logic-mux2-wqfn16` | Quad 2:1 multiplexer (CAN controller mux) | `SN74LVC157ABQBR` | `SN74LVC157AWBQBRQ1` (drop-in) | mcu-carrier-single-v1r1 |
| `mux-dual4-wqfn16` | Dual 4:1 analog multiplexer (UART mux) | `TMUX1309ABQBR` | `TMUX1309AQBQBRQ1` (drop-in) | mcu-carrier-single-v1r1 |
| `esd-2ch-sot23` | 24 V two-channel ESD (CAN, USB D+/D-) | `ESD752DBZR` | `ESD2CAN24DBZRQ1` (drop-in) | mcu-carrier-single-v1r1 |
| `esd-1ch-sod523` | 24 V single-channel ESD (USB VBUS, PV input) | `ESD751DYAR` | `ESD751DYARQ1` (drop-in) | mcu-carrier-single-v1r1, eps-main-v2r3 |
| `pwr-mux-vqfn12` | Two-input power mux | `TPS2121RUXR` | reference accepted | mcu-carrier-single-v1r1, eps-main-v2r3 |
| `efuse-vqfn10` | eFuse, 2.7 to 16 V | `TPS259814ARPWR` | `TPS25940AQRVCRQ1` (different-footprint) | mcu-carrier-single-v1r1 |
| `ideal-diode-vqfn10` | Ideal diode with OVP and reverse-polarity protection (PV panel ORing) | `LM73100RPWR` | `LM74700QDBVRQ1` (different-footprint) | pv-side-panel (in development) |
| `ldo-500ma-sot23-5` | LDO 3.3 V, 500 mA, active discharge | `TLV75533PDBVR` | `TLV73333PQDBVRQ1` (drop-in-behavior) | mcu-carrier-single-v1r1 |
| `hss-htssop16` | High-side switch (battery disconnect) | `TPS1HB08AQPWPRQ1` | reference is qualified | eps-main-v2r3 |
| `ldo-40v-dfn6` | LDO 3.3 V, 40 V input (3V3_BKP bootstrap) | `LDO40LPU33RY` | reference is qualified | eps-main-v2r3 |
| `uvlo-sot5x3` | Voltage supervisor used as UVLO | `TPS3842A010DRLR` | `TPS3842A010DRLRQ1` (drop-in) | eps-main-v2r3 |
| `wdt-sot23-6` | Window watchdog supervisor, 3.3 V | `TPS3813K33DBVR` | `TPS3813K33MDBVREP` (drop-in) | eps-main-v2r3 |
| `usbpd-sink-dfn10` | USB-C PD sink controller | `HUSB238-002DD` | reference accepted | eps-main-v2r3 |
| `buck-module-b0qfn51` | Dual 6 A buck power module | `TPSM5D1806RDBR` | none found | eps-buck-module-v2r2 |
| `charger-wqfn16` | 1 to 2 cell Li-ion charger | `BQ25306RTER` | none found | eps-charger-module-v1r3 |
| `pwr-mon-3ch-vqfn16` | Three-channel power monitor, I2C | `INA3221AIRGVR` | `INA3221AQRGVRQ1` (drop-in) | mcu-carrier-single-v1r1 |
| `pwr-mon-sot23-8` | Current and power monitor, I2C | `INA219BIDCNR` | `INA220BQDGSRQ1` (different-footprint) | eps-main-v2r3 |
| `adc-x2qfn10` | 16-bit delta-sigma ADC, I2C | `ADS1115IRUGR` | `ADS1115QNKSRQ1` (different-footprint) | eps-main-v2r3, eps-main-v2r4 |
| `temp-wson8` | Temperature sensor, LM75 pinout, I2C | `TMP1075DSGR` | `TMP75BQDRQ1` (different-footprint) | eps-main-v2r3 |
| `mag-lga12` | Three-axis magnetometer | `LIS2MDLTR` | `IIS2MDCTR` (drop-in) | mcu-carrier-single-v1r1 |
| `rtc-son8` | RTC with backup switchover | `RV-3032-C7-32.768KHZ-2.5PPM-TA-QA` | reference is qualified | mcu-carrier-single-v1r1 |
| `osc-3225` | 40 MHz oscillator for the CAN FD controller | `SiT5000AI-2E-33N0-40.000000X` | `SiT8924BA-23-33N-40.000000D` (drop-in) | mcu-carrier-single-v1r1 |
| `fram-soic8w` | 2 Mbit SPI F-RAM | `CY15B102Q-SXET` | `CYEL15B102Q-SXM` (drop-in) | mcu-carrier-single-v1r1 |
| `gpio-exp-uqfn16` | 8-bit I/O expander, I2C | `TCAL9538RSVR` | `PCA9538PW/Q900` (different-footprint) | mcu-carrier-single-v1r1 |
| `mcu-lqfp64` | MCU, Cortex-M4 (STM32F405RG) | `STM32F405RGT7` | reference accepted | eps-main-v2r3 |
| `imu-lga28` | 9-axis IMU with sensor fusion, I2C/SPI | `BNO086` | none found | cm5-carrier-v2 |
| `can-ctrl-xcvr-vqfn28` | CAN FD controller with integrated transceiver, SPI | `MCP251863T-E/9PX` | `MCP251863T-E/9PXVAO` (drop-in) | cm5-carrier-v2 |
| `pol-lga` | Point-of-load buck module, 3.3 V, 3 A | `FS1603A-3300-AL` | none found | cm5-carrier-v2 |

## 4. Catalog

Temperature is the operating range in °C (ambient unless `notes` says TJ). Datasheet references and full notes are in the CSV.

### `can-xcvr-sot23-8` – CAN FD transceiver, 3.3 V

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TCAN334GDCNR` | Texas Instruments | DCN | industrial | -40 to 125 | C191005 |  |  |
| flight | different-footprint | `TCAN3404DDFRQ1` | Texas Instruments | DDF | aec-q100 | -40 to 150 |  |  | Same pin functions (5 SHDN, 8 STB), but STB has an internal pull-up (TCAN334: pull-down), so an undriven STB means standby. ±58 V bus fault protection, 8 Mbit/s. |
| alternative | drop-in | `TCAN334DCNR` | Texas Instruments | DCN | industrial | -40 to 125 | C165159 |  | 1 Mbit/s instead of 5 Mbit/s. |
| alternative | drop-in-behavior | `TCAN330GDCNR` | Texas Instruments | DCN | industrial | -40 to 125 |  |  | Pin 8 is S (silent): STB high gives listen-only instead of standby; no low-power mode. |
| alternative | drop-in-behavior | `TCAN332GDCNR` | Texas Instruments | DCN | industrial | -40 to 125 |  |  | Pins 5 and 8 are NC: always normal mode, no standby or silent. |
| alternative | drop-in-behavior | `TCAN337GDCNR` | Texas Instruments | DCN | industrial | -40 to 125 | C130128 |  | Pin 5 is an open-drain FAULT output, pin 8 is S (silent). |
| alternative | different-footprint | `TCAN3414DDFR` | Texas Instruments | DDF | industrial |  |  |  | Catalog twin of TCAN3404-Q1; TI lists it as pin-for-pin with TCAN334G. |
| alternative | different-footprint | `TCAN3403DDFRQ1` | Texas Instruments | DDF | aec-q100 | -40 to 150 |  |  | Pin 5 is VIO (1.7 to 3.6 V) instead of SHDN. |

### `can-ctrl-vdfn14` – CAN FD controller, SPI

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `MCP2518FDT-E/QBB` | Microchip | QBB | aec-q100 | -40 to 125 | C621395 |  |  |
| alternative | drop-in | `MCP2518FDT-H/QBB` | Microchip | QBB | aec-q100 | -40 to 150 |  |  | Rated to 150 °C. |
| alternative | drop-in | `MCP2518FDT-E/QBBVAO` | Microchip | QBB | aec-q100 | -40 to 125 |  |  | Automotive-flow ordering variant (VAO). |
| alternative | drop-in | `MCP2517FDT-H/JHA` | Microchip | JHA | aec-q100 | -40 to 150 |  | nrnd | Predecessor (NRND); VDFN-14 with dimpled wettable flanks. |

### `logic-mux2-wqfn16` – Quad 2:1 multiplexer (CAN controller mux)

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `SN74LVC157ABQBR` | Texas Instruments | BQB | industrial | -40 to 125 | C31340690 |  |  |
| flight | drop-in | `SN74LVC157AWBQBRQ1` | Texas Instruments | WBQB | aec-q100 | -40 to 125 |  |  | VCC minimum 2.0 V instead of 1.65 V. |
| alternative | drop-in-behavior | `SN74AHC157QWBQBRQ1` | Texas Instruments | WBQB | aec-q100 G1 | -40 to 125 |  |  | AHC: ±4 mA drive at 3.3 V, about 12 ns propagation delay. |

### `mux-dual4-wqfn16` – Dual 4:1 analog multiplexer (UART mux)

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TMUX1309ABQBR` | Texas Instruments | BQB | industrial | -40 to 125 |  |  |  |
| flight | drop-in | `TMUX1309AQBQBRQ1` | Texas Instruments | BQB | aec-q100 G1 | -40 to 125 |  |  | Automotive version, listed in BQB, PW and DYY. |
| alternative | drop-in | `TMUX1309BQBR` | Texas Instruments | BQB | industrial | -40 to 125 | C2871838 |  | Previous generation; TI lists TMUX1309A as the newer version. |
| alternative | drop-in | `TMUX1309QBQBRQ1` | Texas Instruments | BQB | aec-q100 G1 | -40 to 125 |  |  | Previous-generation automotive version. |
| alternative | different-footprint | `STG3856QTR` | STMicroelectronics | QFN12L | industrial | -40 to 85 | C2970639 | obsolete | Dual SP3T with two decoded select inputs; the part this slot replaces. |

### `esd-2ch-sot23` – 24 V two-channel ESD (CAN, USB D+/D-)

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `ESD752DBZR` | Texas Instruments | DBZ | industrial | -55 to 150 | C20345397 |  |  |
| flight | drop-in | `ESD2CAN24DBZRQ1` | Texas Instruments | DBZ | aec-q101 | -55 to 150 |  |  | Automotive twin of the ESD752 with the same ratings. |
| alternative | drop-in | `ESD2CANXL24DBZRQ1` | Texas Instruments | DBZ | aec-q101 | -55 to 150 |  |  | 1.7 pF typ, 2.8 pF max, ±20 kV. |
| alternative | drop-in | `PESD2CANFD24V-TR` | Nexperia | SOT23 | aec-q101 |  | C552486 |  | 6 pF. |

### `esd-1ch-sod523` – 24 V single-channel ESD (USB VBUS, PV input)

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `ESD751DYAR` | Texas Instruments | DYA | industrial | -55 to 150 | C20345395 |  |  |
| flight | drop-in | `ESD751DYARQ1` | Texas Instruments | DYA | aec-q101 | -55 to 150 |  |  | Adds ISO 10605 ratings. |

### `pwr-mux-vqfn12` – Two-input power mux

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TPS2121RUXR` | Texas Instruments | RUX | accepted | -40 to 125 | C485916 |  |  |

### `efuse-vqfn10` – eFuse, 2.7 to 16 V

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TPS259814ARPWR` | Texas Instruments | RPW | industrial | -40 to 125 | C5219029 |  |  |
| flight | different-footprint | `TPS25940AQRVCRQ1` | Texas Instruments | RVC | aec-q100 G1 | -40 to 125 |  |  | Automotive eFuse, 0.6 to 5.3 A, 42 mΩ; A = auto-retry (L = latch-off). |
| alternative | drop-in-behavior | `TPS259814LRPWR` | Texas Instruments | RPW | industrial | -40 to 125 |  |  | Latch-off after a fault instead of auto-retry. |
| alternative | drop-in-behavior | `TPS259813ARPWR` | Texas Instruments | RPW | industrial | -40 to 125 |  |  | No OVLO; DVDT can drive an external reverse-blocking FET. |
| alternative | footprint-only | `TPS25974ARPWR` | Texas Instruments | RPW | industrial | -40 to 125 |  |  | Pin 4 is PGTH (input) instead of FLT; 7 A, 9.8 mΩ. |

### `ideal-diode-vqfn10` – Ideal diode with OVP and reverse-polarity protection (PV panel ORing)

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `LM73100RPWR` | Texas Instruments | RPW | industrial | -40 to 125 | C3210761 |  |  |
| flight | different-footprint | `LM74700QDBVRQ1` | Texas Instruments | DBV | aec-q100 | -40 to 125 |  |  | Automotive ideal-diode controller; needs an external N-channel MOSFET. |
| alternative | drop-in-behavior | `TPS259474ARPWR` | Texas Instruments | RPW | industrial | -40 to 125 |  |  | Pins 1 to 8 match; pin 9 is ILM (sets the current limit and monitors current) and pin 10 ITIMER (DNC on the LM73100). Adds adjustable current limit, circuit breaker and auto-retry. |
| alternative | drop-in-behavior | `TPS259474LRPWR` | Texas Instruments | RPW | industrial | -40 to 125 |  |  | As TPS259474A, but latch-off after a fault. |

### `ldo-500ma-sot23-5` – LDO 3.3 V, 500 mA, active discharge

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TLV75533PDBVR` | Texas Instruments | DBV | industrial | -40 to 125 | C404027 |  |  |
| flight | drop-in-behavior | `TLV73333PQDBVRQ1` | Texas Instruments | DBV | aec-q100 G1 | -40 to 125 |  |  | 300 mA maximum instead of 500 mA; same pinout and active discharge. |
| alternative | drop-in | `TLV75733PDBVR` | Texas Instruments | DBV | industrial | -40 to 125 | C485517 |  | 1 A instead of 500 mA. |
| alternative | drop-in | `TLV77533PDBVR` | Texas Instruments | DBV | industrial | -40 to 125 |  |  | Higher PSRR, 500 mA. |

### `hss-htssop16` – High-side switch (battery disconnect)

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TPS1HB08AQPWPRQ1` | Texas Instruments | PWP | aec-q100 G1 | -40 to 125 |  |  |  |
| alternative | drop-in-behavior | `TPS1HB08BQPWPRQ1` | Texas Instruments | PWP | aec-q100 G1 | -40 to 125 |  |  | ILIM 14 to 70 A with foldback (limit halves after 7 consecutive faults). |
| alternative | footprint-only | `TPS1HB08FQPWPRQ1` | Texas Instruments | PWP | aec-q100 G1 | -40 to 125 |  |  | Pin 5 is FLT (open-drain) instead of ILIM; fixed 94 A limit; SNS reports current only. |
| alternative | drop-in | `TPS1HB16AQPWPRQ1` | Texas Instruments | PWP | aec-q100 G1 | -40 to 125 |  |  | 16 mΩ, ILIM 4.4 to 22 A. |
| alternative | drop-in | `TPS1HB35AQPWPRQ1` | Texas Instruments | PWP | aec-q100 G1 | -40 to 125 |  |  | 35 mΩ, ILIM 2 to 10 A. |

### `ldo-40v-dfn6` – LDO 3.3 V, 40 V input (3V3_BKP bootstrap)

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `LDO40LPU33RY` | STMicroelectronics | DFN-6 3 × 3, wettable flanks | aec-q100 G1 | -40 to 125 |  |  |  |
| alternative | drop-in-behavior | `LDO40LPU50RY` | STMicroelectronics | DFN-6 3 × 3, wettable flanks | aec-q100 G1 | -40 to 125 |  |  | 5.0 V output. |
| alternative | footprint-only | `LDO40LPURY` | STMicroelectronics | DFN-6 3 × 3, wettable flanks | aec-q100 G1 | -40 to 125 |  |  | Adjustable: pin 6 becomes ADJ and needs a divider. |

### `uvlo-sot5x3` – Voltage supervisor used as UVLO

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TPS3842A010DRLR` | Texas Instruments | DRL | industrial | -40 to 125 | C44545513 |  |  |
| flight | drop-in | `TPS3842A010DRLRQ1` | Texas Instruments | DRL | aec-q100 G1 | -40 to 125 |  |  | Automotive version of the same part. |
| alternative | drop-in-behavior | `TPS3842A011DRLR` | Texas Instruments | DRL | industrial | -40 to 125 |  |  | 1 % hysteresis instead of 10 %. |

### `wdt-sot23-6` – Window watchdog supervisor, 3.3 V

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TPS3813K33DBVR` | Texas Instruments | DBV | industrial | -40 to 85 | C93238 |  |  |
| flight | drop-in | `TPS3813K33MDBVREP` | Texas Instruments | DBV | enhanced-product | -55 to 125 |  |  | Enhanced product: controlled baseline, single fab and assembly site. |
| alternative | drop-in | `TPS3813K33QDBVRQ1` | Texas Instruments | DBV | aec-q100 G1 | -40 to 125 |  |  | Automotive, wider temperature range. |

### `usbpd-sink-dfn10` – USB-C PD sink controller

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `HUSB238-002DD` | Hynetek | DD | accepted | -40 to 85 |  |  |  |
| alternative | drop-in-behavior | `HUSB238-006DD` | Hynetek | DD | commercial | -40 to 85 |  |  | GATE turns on only after the PD contract instead of at POR. |
| alternative | drop-in-behavior | `HUSB238-001DD` | Hynetek | DD | commercial | -40 to 85 |  |  | Supports SOP', OTP 90/75 °C, requests 5 V on PDO mismatch. |

### `buck-module-b0qfn51` – Dual 6 A buck power module

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TPSM5D1806RDBR` | Texas Instruments | RDB | industrial | -40 to 105 |  |  |  |
| alternative | drop-in | `TPSM5D1806MRDBR-ET` | Texas Instruments | RDB | industrial | -55 to 125 |  |  | Extended to −55 °C (TJ range). |

### `charger-wqfn16` – 1 to 2 cell Li-ion charger

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `BQ25306RTER` | Texas Instruments | RTE | industrial | -40 to 85 |  |  |  |
| alternative | footprint-only | `BQ25300RTER` | Texas Instruments | RTE | industrial | -40 to 85 |  |  | 1 cell only: pin 8 NC instead of FB_GND, pin 9 VSET (fixed charge voltage) instead of FB. |

### `pwr-mon-3ch-vqfn16` – Three-channel power monitor, I2C

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `INA3221AIRGVR` | Texas Instruments | RGV | industrial | -40 to 125 | C181255 |  |  |
| flight | drop-in | `INA3221AQRGVRQ1` | Texas Instruments | RGV | aec-q100 G1 | -40 to 125 | C1849473 |  | Automotive; identical pinout and ratings; MSL2 instead of MSL1. |

### `pwr-mon-sot23-8` – Current and power monitor, I2C

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `INA219BIDCNR` | Texas Instruments | DCN | industrial | -40 to 125 | C962069 |  |  |
| flight | different-footprint | `INA220BQDGSRQ1` | Texas Instruments | DGS | aec-q100 G1 | -40 to 125 |  |  | INA219-class monitor, 26 V, 16 addresses. |
| alternative | drop-in-behavior | `INA219AIDCNR` | Texas Instruments | DCN | industrial | -40 to 125 |  |  | A grade: looser offset and gain accuracy. |
| alternative | footprint-only | `INA232AIDDFR` | Texas Instruments | DDF | industrial | -40 to 125 |  |  | Pin 8 is open-drain ALERT instead of A1; 16-bit, 48 V bus, different registers. |

### `adc-x2qfn10` – 16-bit delta-sigma ADC, I2C

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `ADS1115IRUGR` | Texas Instruments | RUG | industrial | -40 to 125 |  |  | Adds PGA, comparator and 4-input mux: pin 2 ALERT/RDY, pins 6/7 AIN2/AIN3 (NC on the ADS1113). |
| flight | different-footprint | `ADS1115QNKSRQ1` | Texas Instruments | NKS | aec-q100 G1 | -40 to 125 |  |  | Same pin numbering as RUG; 0.1 mm wider body and a different land pattern. |
| alternative | drop-in-behavior | `ADS1113IRUGR` | Texas Instruments | RUG | industrial | -40 to 125 | C2873517 |  |  |
| alternative | drop-in-behavior | `ADS1114IRUGR` | Texas Instruments | RUG | industrial | -40 to 125 |  |  | Adds PGA and comparator; pin 2 ALERT/RDY. |
| alternative | different-footprint | `ADS1115BQDGSRQ1` | Texas Instruments | DGS | aec-q100 G1 | -40 to 125 |  |  | Leaded VSSOP-10, same pin numbering. |

### `temp-wson8` – Temperature sensor, LM75 pinout, I2C

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TMP1075DSGR` | Texas Instruments | DSG | industrial | -55 to 125 | C2870250 |  |  |
| flight | different-footprint | `TMP75BQDRQ1` | Texas Instruments | D | aec-q100 G1 | -40 to 125 |  |  | LM75 pin order in SOIC-8; 1.4 to 3.6 V; loses the −55 °C rating. |

### `mag-lga12` – Three-axis magnetometer

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `LIS2MDLTR` | STMicroelectronics | LGA-12 | commercial | -40 to 85 | C919695 |  |  |
| flight | drop-in | `IIS2MDCTR` | STMicroelectronics | LGA-12 | industrial | -40 to 85 |  |  | Industrial twin with 10-year longevity (to 2030-01); pin 7 is INT/DRDY (no SDO, matters only for 4-wire SPI). |

### `rtc-son8` – RTC with backup switchover

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `RV-3032-C7-32.768KHZ-2.5PPM-TA-QA` | Micro Crystal | C7 | aec-q200 | -40 to 85 | C5366550 |  |  |
| alternative | drop-in | `RV-3032-C7-32.768KHZ-2.5PPM-TA-QC` | Micro Crystal | C7 | commercial | -40 to 85 | C5127802 |  | Commercial grade. |
| alternative | footprint-only | `RV-3028-C7-32.768KHZ-1PPM-TA-QA` | Micro Crystal | C7 | aec-q200 | -40 to 85 |  |  | Different pinout (1 CLKOUT, 2 INT, 3 SCL, 4 SDA, 5 VSS, 6 VBACKUP, 7 VDD, 8 EVI); not temperature compensated (±1 ppm at 25 °C only); 45 nA. |

### `osc-3225` – 40 MHz oscillator for the CAN FD controller

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `SiT5000AI-2E-33N0-40.000000X` | SiTime | 4-pad 3.2 × 2.5 | industrial | -40 to 85 | C20486965 |  |  |
| flight | drop-in | `SiT8924BA-23-33N-40.000000D` | SiTime | 4-pad 3.2 × 2.5 | aec-q100 G1 | -40 to 125 |  |  | AEC-Q100 XO ±50 ppm instead of ±5 ppm TCXO; 4.0 mA typ. |
| alternative | drop-in-behavior | `SiT8918AE-23-33E-40.000000` | SiTime | 4-pad 3.2 × 2.5 | industrial | -40 to 105 |  | nrnd | XO ±50 ppm; pin 1 is OE instead of NC. |
| alternative | drop-in | `SiT8918BE-23-33N-40.000000D` | SiTime | 4-pad 3.2 × 2.5 | industrial | -40 to 105 |  |  | XO ±50 ppm, 3.8 mA typ; pin 1 NC like the SiT5000 N0 option. |

### `fram-soic8w` – 2 Mbit SPI F-RAM

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `CY15B102Q-SXET` | Infineon | PG-DSO-8 | aec-q100 G1 | -40 to 125 |  |  |  |
| flight | drop-in | `CYEL15B102Q-SXM` | Infineon | PG-DSO-8 | space | -55 to 125 |  |  | NewSpace plastic part: 50 krad TID lot tested, SEL immune above 106 MeV·cm²/mg, single date code. |
| alternative | drop-in-behavior | `CY15B102QN-50SXE` | Infineon | PG-DSO-8 | aec-q100 G1 | -40 to 125 |  |  | Pin 7 is DNU (no HOLD); 50 MHz; adds device ID, deep power-down and hibernate. |
| alternative | drop-in-behavior | `FM25V20A-GTR` | Infineon | PG-DSO-8 | industrial | -40 to 85 | C466857 |  | Pin 7 is DNU (no HOLD); 40 MHz. |
| alternative | different-footprint | `CYRS15B102Q-GGMB` | Infineon | Ceramic SOP-16 10.45 × 7.45 | space | -55 to 125 |  |  | Rad-hard, 150 to 200 krad TID; QML-V as 5962R1821601VXC. |

### `gpio-exp-uqfn16` – 8-bit I/O expander, I2C

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `TCAL9538RSVR` | Texas Instruments | RSV | industrial | -40 to 125 | C29937079 |  |  |
| flight | different-footprint | `PCA9538PW/Q900` | NXP | SOT403-1 | aec-q100 | -40 to 125 |  |  | Same register set and 0x70 to 0x73 addressing; 3.0 V minimum supply; no Agile I/O. |
| alternative | different-footprint | `TCA6408AQPWRQ1` | Texas Instruments | PW | aec-q100 G1 | -40 to 125 |  |  | Dual supply, one address pin (0x20/0x21), 400 kHz. |

### `mcu-lqfp64` – MCU, Cortex-M4 (STM32F405RG)

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `STM32F405RGT7` | STMicroelectronics | LQFP64 | accepted | -40 to 105 |  |  |  |
| alternative | drop-in | `STM32F405RGT6` | STMicroelectronics | LQFP64 | industrial | -40 to 85 |  |  | −40 to 85 °C instead of −40 to 105 °C. |
| alternative | drop-in-behavior | `STM32F415RGT6` | STMicroelectronics | LQFP64 | industrial | -40 to 85 |  |  | Adds the crypto/hash processor. |

### `imu-lga28` – 9-axis IMU with sensor fusion, I2C/SPI

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `BNO086` | CEVA | LGA-28 | commercial | -40 to 85 | C5264422 |  |  |

### `can-ctrl-xcvr-vqfn28` – CAN FD controller with integrated transceiver, SPI

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `MCP251863T-E/9PX` | Microchip | 9PX | industrial | -40 to 125 | C20295647 |  |  |
| flight | drop-in | `MCP251863T-E/9PXVAO` | Microchip | 9PX | aec-q100 | -40 to 125 |  |  | Automotive (AEC-Q100) version of the reference. |

### `pol-lga` – Point-of-load buck module, 3.3 V, 3 A

| Role | Compat | MPN | Mfr. | Pkg | Qual. | Temp | LCSC | Flags | Difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reference | reference | `FS1603A-3300-AL` | TDK | LGA-17 3.3 × 3.3, open top | commercial | -40 to 125 |  |  |  |

## 5. Column reference

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | text | Stable key `<slot>.<part>`, unique |
| `slot` | text | Function and footprint group, `<function>-<package>` |
| `function` | text | What the part does on the board |
| `role` | enum | `reference`, `flight`, `alternative` |
| `compat` | enum | `reference`, `drop-in`, `drop-in-behavior`, `footprint-only`, `different-footprint` (section 2.2) |
| `manufacturer` | text | |
| `mpn` | text | Orderable code including packaging suffix |
| `package` | text | Package name and body size in mm |
| `package_code` | text | Manufacturer package code (`DCN`, `RGV`); blank if not stated |
| `footprint` | text | KiCad footprint `Library:Name` from the reference board; blank for `different-footprint` rows and where no board file was available |
| `qualification` | enum | `commercial`, `industrial`, `aec-q100`, `aec-q101`, `aec-q102`, `aec-q200`, `enhanced-product`, `space`, `accepted` (no qualified variant; fitted to flight builds by decision) |
| `aec_grade` | number | AEC-Q100 grade (0 to 3); blank if not stated |
| `temp_min_c`, `temp_max_c` | number | Operating temperature range in °C |
| `supply_min_v`, `supply_max_v` | number | Recommended supply range; blank for ESD parts |
| `lifecycle` | enum | `active`, `nrnd`, `obsolete` |
| `verified` | bool | `true` when MPN, pinout and compatibility were confirmed against a manufacturer document |
| `used_on` | text | Boards using the reference part, `;`-separated |
| `lcsc` | text | LCSC part number; blank = not found |
| `digikey` | text | DigiKey part number; blank = not found |
| `datasheet` | url | Datasheet or product page |
| `datasheet_ref` | text | Datasheet revision and pages backing the row |
| `checked` | date | YYYY-MM-DD of the last check |
| `difference` | text | Difference to the reference part |
| `notes` | text | Conditions, caveats, board notes |

Numbers are plain and unformatted.

## 6. Findings on current boards

MCU carrier single v1r1:

- U701 `STG3856QTR` is obsolete at ST (NRND in ST's eStore) and is replaced by `TMUX1309ABQBR` (slot `mux-dual4-wqfn16`). With A1 = F1_DFU_~EN, A0 = ~SEL, EN to GND and S0 open, the existing select logic and truth table carry over unchanged (SCDS477A p.29, Table 8-2).
- U802: the trailing `X` of `SiT5000AI-2E-33N0-40.000000X` is the 250-piece reel (`Y` 1,000, `T` 3,000, blank bulk); electrically identical.
- README section 4 lists `SiT8918AE-23-33E-40.000000` as the XO alternative: revision A is NRND and pin 1 is OE. `SiT8918BE-23-33N-40.000000D` keeps pin 1 NC (code confirmed 2026-10-28; `D` = 3,000-piece reel).
- U302 `CY15B102Q-SXET` is the 208 mil SOIC (001-89166 Rev *F p.18); check the board footprint.
- The TCAN33x variant table in README section 11 matches SLLSEQ7F (p.3-4).

EPS main v2:

- README section 4 lists `TCAN3403DDFRQ1` / `TCAN3404DDFRQ1` as the automotive path. Only `TCAN3404DDFRQ1` keeps SHDN on pin 5; on the TCAN3403-Q1 pin 5 is VIO (SLLSFQ6A pp.2-3). The TCAN3404-Q1 STB has an internal pull-up, so an undriven STB means standby.
- `TPS3813K33QDBVRQ1` is listed as samples only; `TPS3813K33MDBVREP` (enhanced product, −55 to 125 °C) is the available drop-in.
- No `INA219-Q1` or `TMP1075-Q1` exists; their flight paths need a layout change (`INA220BQDGSRQ1`, `TMP75BQDRQ1`).
- `ADS1113QNKSRQ1` is confirmed as a different footprint (UQFN-10 NKS). With the v2r4 move to the ADS1115, the flight counterpart is `ADS1115QNKSRQ1`.

## 7. Open items

- Reference parts without an LCSC number: `TMUX1309ABQBR`, `TPS1HB08AQPWPRQ1`, `LDO40LPU33RY`, `HUSB238-002DD`, `TPSM5D1806RDBR`, `BQ25306RTER`, `CY15B102Q-SXET`, `STM32F405RGT7`, `FS1603A-3300-AL`.
- Overlay the TI DDF0008A land pattern on the DCN pads (TCAN3404-Q1 on a TCAN334 footprint) and WBQB on BQB (SN74LVC157A-Q1).
- `TPS1HB16AQPWPRQ1` and `TPS1HB35AQPWPRQ1` on a TPS1HB08 layout: their NC pins 9 to 11 sit on VOUT copper. Confirm with TI.
- `TPS3842A010DRLR`: the pin table and the pin figure in SNVSCK5B disagree; check against the package drawing.
- CM5 carrier v2 ICs: the IMU, the CAN FD controller-transceiver and the 3.3 V point-of-load module are in (lookup of 2026-10-30); the rest of the carrier's ICs are still to add.
- `FS1603A-3300-AL` on the `TDK-FS1606` footprint: check its pads against TDK's P11F1 land pattern.
- `MCP251863T-E/9PXVAO`: LCSC and DigiKey codes.

## 8. Version history

| Version | Date | Change |
| --- | --- | --- |
| v0.5.2 | 2026-11-05 | Moved to `resources/catalog/ics/`; sections 3 and 4 regenerated by `bac-kicad-maintain apply --catalog` (the `adc-x2qfn10` reference is the ADS1115 since v0.5.1's CSV); section 2.4 and 2.6 name the other-parts catalog and the regeneration command |
| v0.5.1 | 2026-10-30 | Lookup of 2026-10-30 applied: `BNO086` and `FS1603A-3300-AL` commercial, `MCP251863T-E/9PX` industrial with `MCP251863T-E/9PXVAO` as its flight row; temperature and supply ranges, LCSC and DigiKey codes, manufacturer datasheets; FS1603A against FS1603 in the notes |
| v0.5.0 | 2026-10-30 | Three slots drafted from the library (unverified): `imu-lga28` (BNO086), `can-ctrl-xcvr-vqfn28` (MCP251863T-E/9PX), `pol-lga` (FS1603A-3300-AL) |
| v0.4.3 | 2026-10-29 | Section 2.4 rewritten for thin schematics: an IC carries its `Manufacturer PN`, the rest stays in the catalog |
| v0.4.2 | 2026-10-29 | `ldo-40v-dfn6`: the bootstrap rail is now named `3V3_BKP` (was `3V3_AUX`) |
| v0.4.1 | 2026-10-29 | `STM32F405RGT7` and `HUSB238-002DD` accepted for flight for now (EPS main v2r4) |
| v0.4.0 | 2026-10-29 | All 14 unverified rows confirmed (lookup of 2026-10-28, Mänu's answers of 2026-10-29): `TMUX1309A-Q1` → orderable `TMUX1309AQBQBRQ1`, `MCP2517FDT-H/JHA` NRND confirmed and its wettable-flank note corrected, SiT8918 temperature codes, packaging suffixes in the notes; `qualification` gains `aec-q102` and `accepted` (rule 3), `TPS2121RUXR` accepted for flight; sections 3 and 4 regenerated, which also carries the `HUSB238-002DD` spelling of 2026-10-28 |
| v0.3.0 | 2026-10-10 | Slot `ideal-diode-vqfn10` with `LM73100RPWR` for the PV side panels |
| v0.2.0 | 2026-10-09 | Slot `mux-dual4-wqfn16` with `TMUX1309ABQBR` replaces the STG3856 slot; DigiKey numbers for the MCU carrier reference parts |
| v0.1.1 | 2026-10-09 | LCSC numbers for eight reference parts from the MCU carrier v1r1 BOM; board findings updated |
| v0.1.0 | 2026-10-09 | Initial release: 27 slots, 94 rows from the MCU carrier single v1r1 schematic and the EPS main v2r3, buck module v2r2 and charger module v1r3 designs |
