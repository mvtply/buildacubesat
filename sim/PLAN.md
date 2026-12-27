# Orbit, communication and autonomy simulation of the 2U

A plan for the team to decide on. Written on December 1, 2026 against `main` of bac-software at `baa99b0` and `main` of bac-hardware at `d589ca8`. The tools were checked at the source the same day. The orbit numbers and the Renode speeds were measured on the lab server (scripts in [`tools/`](tools/)).

> **First round done on December 1, updated on December 3** with the reference configuration of the demo mission, the charge window of the charger and the battery temperature, **and on December 7** with the finish of each face, plan A (the CM5 warming the pack through a heatsink), payload duty cycles and the hot side. The results, the 3D viewer and the EPS firmware in the loop are in [`RESULTS.md`](RESULTS.md).

## Summary

- Today the e2e proves that the nodes talk over CAN. There is no environment. Renode has no model of any EPS sensor, the nodes never power off, the radio link is always open and time is always the host clock.
- Much of the autonomy we want to test is still only a design. The EPS has the NOMINAL and SAFE states and leaves SAFE only by command, undervoltage only raises an alert, there is no LOW_POWER and no load shedding, and no node sleeps. The SBC only logs FDIR events. The simulation serves to test what exists and, above all, to design and prove what is missing before flight.
- Energy sets what the 2U can do. With the v1 panels (eight small cells on each long face) a back of the envelope estimate gives about 2 W on average per orbit, against a 51 Wh pack. A 2 W CM5 cannot stay on all the time, and the three MCUs awake take a fair part of that average.
- Proposal. Use each open tool in the role where it is best, all fed by a single data sheet of the 2U. Skyfield for the timeline, Basilisk for dynamics, energy and data, GMAT and Orekit for reference and lifetime, Renode with new models of the EPS sensors, native F Prime with fprime-gds and an automatic operator, GNU Radio for the RF layer, NOS3 and 42 as architecture references.
- The largest technical risk measured is the speed of Renode. With the 5 µs quantum of the e2e, two nodes run at 0.18 of real time. With 100 µs and advance immediately they go above 3 times, but the quantum can only grow after the CAN model gains wire time.

## 1. Everything we need to simulate

| Domain | What to simulate | Why it matters to us | State today |
|---|---|---|---|
| Orbit | Position and velocity, decay over the lifetime | Sun and contact windows, reentry deadline | Nothing in the repository, only the numbers of this plan |
| Sun and shadow | Eclipse with penumbra, beta angle, seasons | Solar generation, temperature, length of the worst eclipse | Nothing |
| Attitude | Tumble after separation, rate decay, detumble if there is a magnetorquer | How much sun reaches each panel, antenna pointing, IMU | Nothing. The magnetorquer is a placeholder in bac-hardware |
| Magnetic field and atmosphere | IGRF or WMM, density (MSIS) | Magnetometer, magnetorquer, drag and lifetime | Nothing |
| Thermal | Temperature of the panels and the battery | Cell efficiency, charging a cold battery, the 70 °C alert of the TMP1075 | Two node model in `sim/`, with the charge window of the charger |
| Panels and charger | Current of each panel, USB and PV mux, BQ25306 with a 2 A limit | Energy coming in | Nothing. The EPS does not measure the panel |
| Battery | 2S2P MJ1, voltage by state of charge, resistance, temperature | The firmware and hardware thresholds are voltages | Nothing |
| Protections | UVLO off at 7.06 V and on at 7.77 V, separation switches, RBF, PGOOD of the rails | Total blackout and cold start | Nothing. PGOOD reads low and the EPS falls into SAFE in Renode |
| Node loads and states | Off, boot, idle, busy, TX, sleep, per node | Energy balance, autonomy | Nothing. The nodes are always on |
| Watchdogs | TPS3813 of the EPS, U203 and systemd on the CM5 | Recovering alone | PC13 resets nothing in Renode |
| Time | EPS RTC, CM5 RTC with and without the cell, time saved in /data, distribution on port 10, drift | Correct time after hours off | Host time only, faketime used by hand |
| Communication | Window of each pass, margin by elevation, frame loss, Doppler, station down | What goes up, what comes down, what is lost | Link always open in the radio e2e of #291 |
| Flight software | System modes, FDIR, sequences, storage between passes, update | Real autonomy | See section 6 |
| Ground operations | Script per pass, commands, time setting, file downlink | How the team will operate | GDS smoke test in #291 |
| Failures | Silent sensor, dead panel, rail down, bus-off, stuck node, radiation reset, lost RTC, silent radio | FDIR and recovery | Bus-off and node loss already tested in the e2e |
| Life cycle | Separation and LEOP, routine, eclipse seasons, end of life | The real mission sequence | The 30 and 45 min inhibits exist in the firmware |

## 2. Orbit numbers already computed

Skyfield 1.55 with sgp4, synthetic circular orbits, 60 days from June 1, 2027, example station at 47°N 8°E ([`results/orbit_stats.txt`](results/orbit_stats.txt)).

| Orbit | Period | Eclipse per orbit | Sunlit fraction | Passes above 10° | Contact per day | Longest gap without contact |
|---|---|---|---|---|---|---|
| Like the ISS, 410 km, 51.6° | 92.8 min | up to 36.2 min, 8% of the orbits without eclipse | 0.68 | 5.3 per day, 6.3 min median | 31 min | 18.2 h |
| Sun synchronous 525 km, 10:30 | 95.1 min | 34.3 min in all of them | 0.64 | 3.8 per day, 6.6 min | 23 min | 12.9 h |
| Sun synchronous 525 km, 06:00 | 95.1 min | none in this period | 1.00 | 3.8 per day, 6.7 min | 23 min | 12.9 h |

TN-002 computed, for Bern at 450 km sun synchronous and 10°, 3.4 passes and 18.1 min per day with a longest gap of 12.7 h. The numbers agree. The satellite has to manage alone for 13 to 18 h at a time.

### Back of the envelope energy (to be confirmed by measurement and by Basilisk)

- Anysolar SM141K10TF cell. 307 mW, 5.58 V and 55.1 mA at the maximum power point, 70 × 23 mm, in terrestrial conditions. A v1 panel board has two in series, 614 mW, and covers half a U. Each long face of the 2U carries four boards, two in parallel per U (2s4p), 2.46 W.
- In orbit, facing the Sun, there is about 1.36 times more light and some 10% less from the heat, close to 0.75 W per board and 3 W per face.
- Tumbling at random, each face gets a quarter of that on average. The four faces together give about 3 W in sunlight and 2 W on average per orbit (sunlit fraction of 0.64 to 0.68), before the charger losses and without albedo.
- 2S2P pack of LG MJ1. 3.5 Ah and 3.635 V per cell, about 51 Wh.
- Consequences. With 2 W, each 10% of the battery takes some 2.5 h to come back. A 2 W CM5 alone would take all of it, so it cannot stay on all the time. Each STM32F405 at 168 MHz draws tens of mA according to the ST datasheet, so three MCUs awake all the time take a fair part of this average. That is why MCU sleep and switching the CM5 on and off are in the plan.
- If the flight 2U has larger panels, the numbers change. It is the first question of section 9.
- Basilisk gives 1.24 W on average after the charger on the sun synchronous orbit with the hatch on Xm, 1.33 W without it, but only while the pack is between 0 and 45 °C, where the charger charges ([`RESULTS.md`](RESULTS.md)).

## 3. Data sheet of our 2U

Proposal. A single file (`bac-2u.yaml`, location to be decided) with these parameters. Each tool reads the data sheet through a small adapter, so that all of them simulate the same satellite.

| Parameter | Value today | Source | Missing |
|---|---|---|---|
| Form factor | 2U, 227 × 100 × 100 mm | Small node SDD §2.1 | |
| Mass and inertia | up to 2.66 kg | SDD §2.1 | Mass, center of mass and inertia from the bac-structure CAD |
| Surface | The finish of each face. The long faces carry the v1 cells on 1.6 mm FR4 with white solder mask between black Type III rails, the Z ends black Type II antenna plates, each surface with its absorptivity and emissivity | The review of #295 and bac-hardware #144, NASA/TP-2005-212792 and published measurements of PCB finishes | Cd (2.2 is the usual value), and measured absorptivity and emissivity of our cells, mask and anodize |
| Panels | four side faces with pogo pins, four v1 boards per long face, each with 2 × SM141K10TF in series, two boards in parallel per U (2s4p), and three on Xm, where a hatch is assumed (2s3p) | EPS and PV panel READMEs, bac-hardware #129 | Flight panels and where the hatches go |
| Battery | 2S2P LG MJ1, 7.2 V nominal, about 51 Wh | EPS README, LG datasheet | Measured voltage curve by charge and resistance |
| Charger and input | BQ25306 (2 A), TPS2121 mux between USB-C and PV, no MPPT on the Dev Kit, no power path, charging only while the NTC on the pack reads between 0 and 45 °C | EPS and charger READMEs, BQ25306 data sheet p. 10 | Efficiency |
| Battery temperature | The pack as a node of 250 J/K in a PEEK mount, coupled to the structure by 0.05 W/K, no heater on the EPS v2r4 or the battery boards, and plan A as a CM5 node coupled to the pack by a heatsink | Assumption, bac-hardware #144 | A thermal model of the 2U, the cross section of the heatsink, a heater with its own thermostat, and measurements of the pack temperature and of its coupling |
| Protections | UVLO 7.06 V and 7.77 V with about 2.86 s of delay, DSW_1 and DSW_2, RBF | EPS README §7 and §11.4 | |
| Rails | 3V3_BKP LDO always on, TPSM5D1806 with 5 V, 3V3 and PGOOD | EPS README, SDD | Efficiency and quiescent consumption |
| EPS sensors | ADS1115 (battery), INA219 of the charger (0x42) and of the 3V3 and 5V rails, TMP1075, PGOOD, CHG_STAT, USB_MUX_STAT | `hk.c`, `power.c`, DTS | |
| EPS thresholds | battery 7200 and 8500 mV, 3V3 3000 and 3600 mV, 5 V 4500 and 5500 mV, 4000 mA, 70 °C, every 1 s | `small-node/app/Kconfig` | |
| Inhibits | RF 2700 s and HDRM 1800 s after boot | `Kconfig` | |
| Nodes | EPS (STM32F405), MCU1 and MCU2 (STM32F405 MicroMod, LR2021 radio in one slot), CM5 with F Prime, BNO086 on the carrier, two cameras | READMEs and SDD | |
| Consumption per node and state | CM5 up to about 2.4 A at 5 V (carrier limit) | Carrier README | Measure everything, the CM5 idle, busy and with a camera, each MCU, the LR2021 in RX and TX, the regulators |
| Radio | UHF 436 MHz, 32 dBm, GFSK 50 kbit/s (TN-002 analysis), LR2021 with 436 MHz, SF7 and 0 dBm as placeholders, S band 100 kbit/s for the payload (TN-003) | TN-002, TN-003, `Kconfig` | Air profile (#207), UHF antenna (TN-002 assumes a turnstile) |
| Antennas | S band crossed patch on the camera face, RHCP | `rf/antenna/s-band-cross-patch` | Pattern of the UHF antenna |
| Station | Bern, X-Quad with rotator, 300 K, margin of +1.7 dB at 10° | TN-002 §4.3 | Other stations |
| Orbit | Reference 525 km sun synchronous at 97.5°, LTAN 10:30 assumed, with 450 km (shortest life) and 600 km (most dose, longest life) as bounds; launch no later than 2035 (#336) | #336, `results/orbit_stats.txt`, SDD | The real orbit depends on the launcher. Study an ISS like orbit and a sun synchronous one |
| Time | STM32 RTC in the EPS, CM5 RTC with a cell, timesyncd time saved in /data, distribution on port 10 every 600 ticks and never before 2024 | `roci_rtc_stm32.c`, SBC SDD, `CspBridge.cpp` | Measured drift of both RTCs |
| Watchdogs | TPS3813 (PC13 every 2.5 s), U203 with 20 s, `bac-sbc.service` with WatchdogSec 20 s and a reboot after three crashes in 5 min | `watchdog.c`, SBC SDD, systemd unit | |
| ADCS | BNO086 IMU, magnetorquer only a placeholder (`adcs/magnetorquer-placeholder-XY/2U`) | bac-hardware | Flight actuators and sensors |

## 4. Open tools and how the 2U enters each one

### 4.1 Skyfield 1.55 and sgp4 2.14 (MIT)

- **Role.** Generate the timeline of each scenario. It is light, runs in any container and was already used for this plan.
- **How the 2U enters.** Only the orbit. Before launch, synthetic elements through `sgp4init` (as in `orbit_stats.py`). After launch, the real TLE or OMM (CelesTrak, Space-Track or SatNOGS DB). The stations enter with latitude, longitude, altitude and elevation mask.
- **Output.** One file per scenario, in steps of 1 to 10 s, with sun or shadow, the Sun vector, the position, and the elevation, azimuth, range and range rate for each station, plus the pass number.
- **Limits.** No penumbra and no attitude. The DE421 ephemeris covers up to 2050. For later dates use DE440s, which goes to 2150.

### 4.2 Basilisk 2.12.2 (ISC), with Vizard (ISC) and BSK-RL 1.3.11 (MIT)

- **Role.** The satellite simulator. Dynamics, attitude, energy, data and station access, in one place. It installs with `pip install bsk` (Linux x86-64 and ARM64).
- **How the 2U enters**
  - Body. `Spacecraft` with the mass and inertia of the CAD and the tumble rates after separation.
  - Environment. Gravity with J2 and SPICE ephemerides, `eclipse` (conical, with penumbra), WMM or dipole magnetic field, MSIS atmosphere with drag on the faces of the 2U.
  - Energy. Four `simpleSolarPanel`, one per side face, with the face normal, the area and the cell efficiency. One `simplePowerSink` per load (CM5, each MCU, radio in RX and in TX, cameras, regulator losses), switched on and off by a state message. `simpleBattery` with 51 Wh.
  - The Basilisk battery stores energy and has no voltage. The EPS and UVLO thresholds are voltages, so a Python module of ours adds the MJ1 curve and the internal resistance.
  - Data. Telemetry, event and image generators, storage in partitions (RAM and /data) and `spaceToGroundTransmitter` with the 50 kbit/s of TN-002, which only downlinks with Bern in view (`groundLocation`, 10°).
  - Sensors. IMU and magnetometer with noise, to feed the simulated BNO086 of the SBC. The panels can act as sun sensors.
  - Actuators. The magnetorquers, once they exist, to study the DETUMBLE mode of the SDD (module still to be checked).
  - Policy. Basilisk events mimic the planned mode logic (LOW_POWER by voltage, CM5 during passes) before it exists in F Prime and Zephyr.
- **Link to the rest.** A Python module inside Basilisk exchanges data with the harness at every step, as bsk-ros2-bridge does (BSD-3, ZeroMQ). The harness advances Basilisk with `ConfigureStopTime` and `ExecuteSimulation` in lockstep with Renode, or lets `clockSynch` tie Basilisk to the clock.
- **Vizard.** 3D view of the orbit, the attitude and the panels.
- **BSK-RL.** Study scheduling policies (charging, downlinking, taking pictures). A later phase, outside the firmware loop.

### 4.3 GMAT R2026a (Apache 2.0)

- **Role.** Mission analysis with a graphical interface and a console. Lifetime, reentry deadline, choice of orbit and station, check of the windows.
- **How the 2U enters.** `Spacecraft` with dry mass, Cd, Cr, drag area (the mean over a tumble is a quarter of the total area, about 0.028 m²) and radiation area. `GroundStation` for Bern with a mask. `ForceModel` with MSISE and solar flux. `EclipseLocator` and `ContactLocator`.
- **Output.** Eclipse and contact reports to check the timeline, and the decay curve up to reentry.
- **Cost.** Medium. It runs through `GmatConsole` or the Python API, without the interface.

### 4.4 Orekit 13.1 (Apache 2.0), through `orekit-jpype`

- **Role.** High precision reference and fine pass geometry.
- **How the 2U enters.** A box model with the faces of the 2U for drag and radiation, and stations with mask and refraction.
- **Output.** Eclipse with penumbra, range and Doppler series per pass for the radio channel and the modem test, TLE and OMM generated by numerical propagation, and CCSDS ephemerides (OEM) for the ground.
- **Cost.** Medium. It needs a JVM.

### 4.5 tudatpy 1.1.0 (BSD-3)

- High fidelity propagation and orbit determination, through conda only. It has no energy or data model. It stays as an alternative to GMAT and Orekit in case we ever need orbit determination. Not in scope now.

### 4.6 42 (NASA Open Source Agreement)

- **Role.** An alternative to Basilisk for attitude and sensors, and the dynamics engine of NOS3.
- **How the 2U enters.** Text files. `Inp_Sim.txt` (step and time mode FAST, REAL, EXTERNAL or NOS3), `Orb_*.txt` (orbit or TLE), `SC_*.txt` (body with mass, inertia and OBJ geometry, gyro, magnetometer, sun sensors, magnetorquers), `Inp_IPC.txt` (blocking socket for lockstep at every step).
- **Limits.** No battery and no panel. Eclipse without penumbra.
- **Proposed use.** Check the attitude once there is a magnetorquer, or run it together with NOS3. Do not run Basilisk and 42 in parallel for the same job.

### 4.7 NOS3 1.7.6 (NASA Open Source Agreement)

- **What it has.** Each process in a container, component simulators (EPS over I2C, radio over UDP, IMU over CAN and others), 42 as the truth, a time engine with PAUSE, RUN and UNTIL, a radio that only passes traffic with the station in view (since 1.7.5) and F Prime with a simulated time component (Nos3Time) since 1.7.2.
- **Caveats.** The documentation says F Prime is a proof of concept and is not maintained. The simulator bus, NOS Engine, only ships as a binary package, with no source code. The flight software talks to the simulators through hwlib, and connecting external firmware through a socket or SocketCAN is not documented.
- **How the 2U would enter.** A mission of our own (`nos3-mission.xml` and `sc-fprime-config.xml`) with components generated from the template (16 manual steps per component).
- **Proposed use.** Run the example mission once on the lab server and copy the ideas, namely the simulated time for F Prime, the time engine, the radio with line of sight and the EPS by switches. Do not adopt it as a base while NOS Engine is a closed binary and our firmware needs Renode.

### 4.8 Renode (MIT), 1.16.1 today, latest 1.17.1

- **Role.** Run the real MCU firmware inside the environment.
- **How the 2U enters.** The platforms we already have (`eps_stm32f405`, `micromod_stm32f405`) plus new models of the EPS peripherals and the wiring of the GPIOs (PGOOD, CHG_STAT, USB_MUX_STAT, PAYLOAD_EN, SAFE_MODE, RF_EN, HDRM_EN).
- **Sensor models**
  - Renode has INA228, TMP108, TMP103 and the STM32F4 RTC. It does not have INA219, ADS1x15, TMP1075 or BNO08x.
  - We write our own in C#, like `BacStmCan`, with the INA228 and the TMP108 as templates. The Python peripheral of Renode only serves memory mapped devices, not I2C.
- **Values over time**
  - The RESD format feeds a model with time stamped samples. It has voltage and temperature types but no current type. Custom types use codes from 0xF000.
  - The harness can also write values at each step through the monitor FIFO that `run.sh` already keeps open, or through the external control API.
- **Time control** (commands checked in the 1.17.1 code)
  - By default Renode does not run faster than real time, as the measurement below showed. `emulation SetGlobalAdvanceImmediately true` removes that limit. There is no scale factor.
  - `emulation RunFor` advances a stretch and stops, which allows lockstep.
  - The external control API (`emulation CreateExternalControlServer`, with a C client) advances time, reads the simulated time and drives GPIO, ADC and CAN. 1.17.1 added monitor commands through it and an LD_PRELOAD library that makes `clock_gettime` return the Renode time. The `sleep` calls stay on host time, so it is not enough on its own for the SBC.
  - Robot Framework gained CAN keywords in 1.17.0.
- **Node off.** `machine IsHalted` (1.17.0) stops one node without holding the time of the others. Pausing a machine holds the time of all of them.
- **Sleep.** Renode does not model the STOP and STANDBY modes of the STM32 (the LPDS and PDDS bits of PWR have no effect). The harness has to count the sleep consumption from what the firmware requests, and the real wakeup behavior can only be proven in hardware.
- **RTC.** The STM32F4 model starts at 2020-01-01 and counts in simulated time, ignoring the host time. The date only changes when the firmware writes it. 1.17.0 started writing date and time at once instead of field by field, which matches the symptom of #161 (an invalid date in the middle of the write, coming from the time the SBC distributes). Still to be tested.
- **CAN in 1.17.1.** The SocketCAN bridge keeps the frames while the emulation is paused, and a hang of the hub was fixed. The bxCAN model did not change.
- **Speed measured on the lab server** (Renode 1.16.1, [`results/renode_speed.txt`](results/renode_speed.txt))

| Configuration | Simulated time per wall clock time |
|---|---|
| EPS alone, 5 µs quantum (the e2e one) | 0.35 |
| EPS alone, 100 µs | 1.0 (Renode waits for the clock when the CPU is idle) |
| EPS alone, 100 µs and advance immediately | 5.9 |
| EPS and radio, 5 µs | 0.18 |
| EPS and radio, 5 µs and advance immediately | 0.16 |
| EPS and radio, 100 µs and advance immediately | 3.1 |
| EPS and radio, 1 ms and advance immediately | 13 |
| Radio and ground of #291 with the GDS, 5 µs | 0.25 |
| Four nodes in the e2e README, 2 CPUs | 0.03 |

- **Why the quantum is 5 µs.** `BacStmCan` delivers a frame with no wire time, and with a larger quantum the receiver loses frames in the burst of nine that carries a 64 byte housekeeping (comment in `eps-socketcan.resc`). The measurements above did not check the CAN delivery. Modeling the wire time in `BacStmCan` is a prerequisite for raising the quantum.
- **Why Renode and not QEMU for the MCUs** (QEMU 11.1, `master` code checked on December 1)
  - The QEMU STM32F405 (machines `netduinoplus2` and `olimex-stm32-h405`) only implements UART, SPI, ADC, timers, RCC, EXTI and SYSCFG.
  - GPIO, I2C, CAN, RTC, IWDG, PWR, DMA, the flash interface and RNG are registered as "unimplemented". The CAN models of QEMU are SJA1000, CTU CAN FD, FlexCAN and the Xilinx ones, and none of them is a bxCAN.
  - Our firmware depends on CAN, I2C, GPIO and RTC. In QEMU none of that would work without writing those models in C, in a QEMU of our own.
  - In Renode the real ELFs already run unchanged, and a new C# model loads without rebuilding Renode.
  - Renode also puts several nodes in one emulation, with synchronized time, a CAN hub, `RunFor`, external control and RESD, which is what the lockstep with Basilisk needs. Each QEMU is a process with its own clock. `-icount` gives deterministic time inside one instance but does not synchronize several of them.
  - QEMU is faster on the CPU, but the bottleneck measured here is synchronization, not the CPU.

### 4.9 Native F Prime and fprime-gds (Apache 2.0)

- **Role.** The SBC in the loop, and the ground.
- **How the 2U enters.** The native `BacSbc` itself with libcsp, as in the e2e.
  - The time comes from `ChronoTime`, which reads `system_clock`, so libfaketime provides the epoch of the scenario.
  - The rate groups run on `LinuxTimer`, which uses `timerfd` on the monotonic clock, and the waits use `nanosleep`. For time mode 3 these would also have to follow the simulator.
  - F Prime 4.3 and later let us choose the clock of `Os::RawTime`, and `Svc::OsTime` accepts the epoch by port or by command. NOS3 has a ready component in this style, Nos3Time from fprime-nos3, which serves as a template.
  - /data becomes a volume that survives the simulated power offs.
  - The BNO086 does not exist in the native build (it gives SPI_OPEN_ERR). A simulation driver fed by the IMU data of Basilisk is missing.
  - The cameras need synthetic images.
- **Ground.** fprime-gds with an automatic operator written with its test API (the `fprime_test_api` pytest fixture).
  - The API has `send_command`, `send_and_assert_command`, `await_telemetry`, `await_event`, `uplink_file`, `uplink_sequence` and others.
  - A pytest loop walks the passes of the timeline, waits for the beacon, requests telemetry, sends commands and checks the replies.
  - fprime-gds knows nothing about passes. Cutting the link out of view belongs in the radio adapter of the harness, or in a communication plugin of the GDS.
- **QEMU (GPL-2.0) for the Linux of the SBC, optional**
  - Neither QEMU nor Renode emulates the CM5. QEMU goes up to the Pi 4 (`bcm2838`, `raspi4b`), without the BCM2712.
  - Even so, QEMU runs generic aarch64 Linux well (machine `virt`), and Yocto already ships `qemuarm64` and `runqemu`.
  - With an emulated PCI CAN board (CTU CAN FD) bridged to the SocketCAN of the host, the real aarch64 image could talk to Renode over the same vcan. It carries `bac-sbc.service` with the restart limits, the systemd watchdog, timesyncd and /data.
  - It would be a step between the native `BacSbc` and the dev CM5, still to be validated.
  - RAUC with tryboot depends on the Pi firmware and stays on the real CM5 only.

### 4.10 libfaketime 0.9.14 (GPL-2.0)

- **Role.** Give `BacSbc` the mission time and simulate a lost or late RTC. It was already used by hand to reproduce the Renode RTC problem.
- **How to use it.** `FAKETIME="@2027-06-01 00:00:00"` starts at that date and lets the clock run. In a container, `FAKETIME_DISABLE_SHM=1` avoids the shared memory error with a reused PID, and F Prime, which has several threads, uses `libfaketimeMT`.
- **Limit.** Speeding up (`"+0 x10"`) is not safe for F Prime. The timed wait of `std::condition_variable` uses `pthread_cond_clockwait`, which libfaketime does not intercept. We keep only the date offset, at the normal pace.

### 4.11 GNU Radio 3.10 and gr-satellites 5.9 (GPL-3.0), gr-leo (GPL-3.0)

- **Role.** The RF layer, in a later phase. Test the ground modem and the decoder with the real Doppler and signal to noise ratio of each pass.
- **How the 2U enters.** 436 MHz, 32 dBm, GFSK 50 kbit/s with h = 1, the satellite antenna and the Bern X-Quad, the framing of the #207 profile, and the range and Doppler series from Orekit.
- **gr-satellites.** Besides the decoders, it has a Doppler correction block, the `tle_to_doppler_file.py` example, a time varying delay, CCSDS encoders, and KISS and CSP blocks over ZMQ.
- **GNU Radio.** The channel blocks (Channel Model 2 accepts a variable frequency offset input) know nothing about orbits. The Doppler and range series come from Orekit or Skyfield.
- **gr-leo.** It models Doppler, free space loss, gas and rain attenuation and pointing from the TLE, but the last code commit is from 2023-10-07 and there are open build and runtime failures. We do not depend on it. The models are simple to redo.
- **Packet loss per pass.** No ready tool. The Basilisk `linkBudget` (beta) only gives carrier to noise. Frame loss by elevation is a model of ours, from the link budget tool of TN-002.
- **Use.** Through IQ files or ZMQ, outside the firmware loop while the satellite radio in Renode is a packet model.

### 4.12 Gpredict 2.7 (GPL-2.0), hamlib (LGPL-2.1 and GPL-2.0), SatNOGS (AGPL-3.0)

- **Gpredict 2.7 with hamlib 4.7.2.** Station rehearsal and operator training with the TLE of the 2U. hamlib has a dummy radio and rotator (`rigctld -m 1` on port 4532, `rotctld -m 1` on 4533, turning 360° per minute). Gpredict 2.7 signals IQ recording at the start and the end of a pass.
- **SatNOGS DB and network.** Registration of the satellite, TLE and frequencies after launch, and beacon reception by real stations. The DB API has `/api/tle/` and `/api/orbital/`. It is not a simulator.

### 4.13 Visualization and mission control

- **YAMCS (AGPL-3.0) with fprime-yamcs (Apache 2.0).** It replaces fprime-gds on the CCSDS TM and TC path. Useful if we want a full mission control. For the F Prime tests fprime-gds stays simpler.
- **Open MCT (Apache 2.0).** A timeline dashboard for the simulations. fprime-openmct, which connects the two, has no license file and has been idle since April 2025.
- **CesiumJS (Apache 2.0).** Orbit and passes in the browser, from the timeline exported as CZML.
- **Report of each run.** HTML generated from the logs, with SoC, voltage, modes, eclipse, passes, nodes on, alerts and commands.

### 4.14 Precedents

- **NOS3.** The only case found of F Prime running against simulators with 42.
- **PROVES.** proves-core-reference runs pytest tests through fprime-gds on a real engineering satellite, on its own runners. Their ADR 0001 (August 29, 2026) chose software in the loop per subsystem first, with behavior models at the F Prime ports. They do not simulate orbit, eclipse or passes.
- **bsk-ros2-bridge.** A ZeroMQ bridge inside Basilisk, which waits for the other side and uses `clockSynch`. It is the best template for our bridge.
- **OpenFlight.** F Prime with a Zephyr app in `native_sim` over a PTY, with a synthetic battery and no orbit.

### 4.15 Left out

- OpenC3 COSMOS 7. Since 7.0 it uses the "OpenC3 Builder's License", derived from the Elastic License 2.0, which is not open. 6.10 was AGPL with addenda.
- STK and FreeFlyer, which are commercial.
- poliastro, archived in 2023.
- hapsira, idle since 2024.
- OpenSatKit, idle since 2022.
- gr-leo as a dependency (see 4.11).

## 5. How the tools connect

```text
                     bac-2u.yaml (single data sheet)
         ┌──────────────┬──────────┼───────────┬──────────────────┐
         v              v          v           v                  v
     GMAT / Orekit   Skyfield   Basilisk    Renode (.repl,      GNU Radio
     lifetime,       timeline   dynamics,   EPS models)         (RF phase)
     checks                     energy,
         │              │       data              ^
         └──── checks ──┤          │              │ sensor values
                        v          v              │ GPIOs and node states
                 ┌─────────────────────────────────────────────┐
                 │ e2e harness                                 │
                 │ mission clock, battery and UVLO, loads,     │
                 │ node power on and off, watchdogs,           │
                 │ pass window and frame loss                  │
                 └─────────────────────────────────────────────┘
                   │              │                 │
                   v              v                 v
            Renode (EPS,     native BacSbc     fprime-gds with
            radio, MCUs)     with faketime     automatic operator
                   └───────── virtual CAN ──────────┘
                                  │
                                  v
               logs → HTML report (Vizard, Cesium, Open MCT optional)
```

**Three time modes**

1. **Real time, with the CM5 in the loop.** Renode is tied to the clock (no advance immediately) with a quantum of 100 µs or more, once CAN has wire time. `BacSbc` runs on the host clock with the epoch set by libfaketime. Basilisk follows through `clockSynch`. One day of orbit takes one day to run.
2. **Accelerated in lockstep, with the CM5 off.** Advance immediately is on, and the harness advances Renode and Basilisk in 1 s steps, exchanging values between them. From the measurements, 3 to 13 times real time. When the EPS powers the CM5 on, the harness goes back to mode 1 and starts `BacSbc` with the mission time. Since the CM5 will spend most of the time off, this mode covers most of the mission.
3. **Simulated time in the SBC too (later).** A time component only for simulation in F Prime, like Nos3Time in NOS3, with the rate groups driven by the harness instead of `LinuxTimer`. It allows speeding up with the CM5 on, but changes the deployment (a build option only for simulation). The LD_PRELOAD library of Renode 1.17.1 only replaces the time that is read, not the waits, so it does not solve this alone. The acceleration of libfaketime does not help either, because it misses the timed wait of `std::condition_variable`.

**Who owns time.** In mode 1, the host clock. In modes 2 and 3, the harness, which advances Renode with `RunFor` and Basilisk with `ExecuteSimulation` in the same step. The mission time (the date of the scenario) always comes from the timeline, and each process receives it at startup.

## 6. What our software lacks for simulation

| Where | Missing | Reference |
|---|---|---|
| Renode | Models of the INA219, ADS1115, TMP1075 and TPS3813, and the wiring of the GPIOs. Without them the EPS reads fictitious values and falls into SAFE. First versions of the three sensor models, with the PGOOD and CHG_STAT inputs, are in [`small-node/renode/`](../small-node/renode/) ([`RESULTS.md`](RESULTS.md)). The TPS3813 is still missing | `eps_stm32f405.repl`, `hk.c` |
| Renode | Wire time in `BacStmCan` to raise the quantum | `eps-socketcan.resc` |
| Renode | Check version 1.17.1 and the RTC bug that depends on the date (#161), which the RTC fix of 1.17.0 may have solved. 1.17.1 runs our sensor models at 1.0× but with about 8% of I2C reads failing (RESULTS.md). #161 is not tested yet | Renode changelog |
| Renode | MCU sleep not modeled (STOP and STANDBY). The sleep consumption stays in the harness and the wakeup is proven in hardware | `STM32_PWR` of Renode |
| EPS firmware | A_PAYLOAD_EN and SAFE_MODE only get their level at boot and nothing changes them later. The EPS can cut the whole 5 V rail, but it cannot switch the CM5 alone | DTS of `eps_stm32f405`, EPS and carrier READMEs |
| EPS firmware | No LOW_POWER, no load shedding, undervoltage only raises an alert, SAFE only exits by command, no sleep | `eps_node.c`, `pwr_alert.c`, SDD §4 |
| MCU firmware | No Zephyr power management (STOP or STANDBY). The node state is fixed at NOMINAL | `heartbeat.c`, SDD §4 |
| SBC | No mode logic. FDIR only raises events. The sequencer has no sequences. Telemetry is live only, and only the events are kept in /data/log (64 MiB) | `CspBridge.cpp`, `topology.fpp`, TN-002 |
| SBC | Simulation driver for the BNO086 and simulated time for mode 3 | `instances.fpp` |
| Harness | Duration and windows of the checks in host time. Long runs need checks in simulated time | `check_protocol.py` |
| Documentation | The energy budget does not exist (SDD assumption A9). The mission table of the SDD still mentions LoRa 868 MHz SF12 and LTE | SDD §2.1 and §1 |

## 7. Scenario catalog

"Exists" tests behavior that is already in the code. "Planned" depends on autonomy still to be built, and serves to design it.

| ID | Scenario | Exercises | Status | Passes when | Tools |
|---|---|---|---|---|---|
| A1 | Separation, the switches release the battery and the EPS boots | 1800 s and 2700 s inhibits, including an EPS reset in the middle | Exists | No TX before 2700 s, HDRM only after 1800 s | Renode, harness |
| A2 | Separation in eclipse, battery half charged, tumbling at 10°/s | First 24 h | Planned | SoC never below the chosen limit | Basilisk, Renode |
| A3 | First contact | First beacon on the first pass after 45 min | Planned | The ground receives it and the first command comes back | All the tools of the loop |
| A4 | Release order of RBF, switches and UVLO | UVLO delay of 2.9 s, boot sequence | Exists in hardware | The EPS always boots the same way | Harness |
| B1 | Nominal day, eclipse of 34 to 36 min, CM5 off | Balance over 24 h | Partly exists | SoC at the end of the day not lower than at the start | Basilisk, Renode |
| B2 | CM5 on all the time | Time to the 7.2 V alert and to UVLO | Exists | Measure the times, the alert reaches the ground | Basilisk, Renode, SBC |
| B3 | CM5 only during passes or a few minutes per orbit | Duty cycle policy | Planned | SoC stable over 7 days | Basilisk, Renode, SBC |
| B4 | Season without eclipse and with the longest eclipse | High and low beta | Exists | No overcharge and no deep discharge | Basilisk |
| B5 | UVLO, everything drops and comes back at 7.77 V | Blackout and cold start | Exists in hardware | It comes back alone, with the inhibits and the time handled | Basilisk, Renode, harness |
| B6 | Peak, with camera, TX and CM5 in a pass during eclipse | Current and voltage at the worst moment | Planned | No UV and no OC | Basilisk, Renode, SBC |
| B7 | Dead panel, stopped charger, swapped input | Sensors and alerts | Partly exists | The right alert, no needless SAFE | Basilisk, Renode |
| B8 | PGOOD lost on a rail | Three retries and SAFE, with the 5 V cut if it is the rail that failed or the CM5 is a payload | Exists | The sequence matches the code | Renode |
| B9 | LOW_POWER by voltage | Entry and exit with hysteresis | Planned | No chatter at the start and the end of an eclipse | Basilisk, Renode, SBC |
| B10 | Cold and hot battery | Charging below 0 °C, the 70 °C alert | Planned | No charging in the cold, an alert in the heat | Basilisk with thermal model |
| C1 | CM5 off for hours and back on | RTC with the cell, time distribution | Exists | The right time in the MCUs after boot | Renode, SBC, faketime |
| C2 | CM5 without the RTC cell | Boots with the time saved in /data, which is late | Exists | The EPS does not receive a time older than its own | Renode, SBC, faketime |
| C3 | CM5 with a time before 2024 | Nothing is distributed until the ground sets the time | Exists | Distribution only after the setting | Renode, SBC, GDS |
| C4 | The EPS resets and loses the RTC | Who gives the time back, and when | Exists | The time comes back in the next distribution | Renode, SBC |
| C5 | 7 days of drift without contact | RTCs of the nodes | Planned | The error stays within the agreed bound | Harness |
| C6 | Hard dates | Year rollover, February 29, the dates of #161 | Exists | No exception in Renode | Renode, faketime |
| D1 | A day of passes with an automatic operator | Beacon, telemetry, commands | Depends on #291 | All scripts complete | Full loop, GDS |
| D2 | Longest gap without contact (13 to 18 h) | Independence from the ground | Exists | Nothing hangs waiting for the ground | Full loop |
| D3 | Command at the end of a pass | Lost reply, retry | Depends on #291 | The retry on the next pass works | Full loop, GDS |
| D4 | Frame loss by elevation | TN-002 margins per station | Depends on #291 | The protocol recovers | Harness, Orekit |
| D5 | Downlink of /data/log over several passes | SendFile with resume | Exists | The whole file on the ground | Full loop, GDS |
| D6 | Radio or modem resets in the middle of a pass | Limit of 8 HELLO from #291 | Depends on #291 | The link comes back without resetting the MCU | Renode, harness |
| D7 | Telemetry volume against the capacity of a pass | One packet per channel per second does not fit (TN-002) | Exists | Priority of what goes down | Basilisk, full loop |
| D8 | Station down for a day | Accumulation and discard | Planned | Nothing essential is lost | Full loop |
| E1 | Node lost | NODE_LOST in 5 s, recovery, time suspended | Exists | The right events and time | Renode, SBC |
| E2 | Bus-off on CAN 1 | Failover to CAN 2 | Exists | Route on CAN 2 to the end | Renode, SBC |
| E3 | EPS stuck | The TPS3813 resets it | Exists in hardware | Reset within the watchdog time | Harness |
| E4 | `BacSbc` crashes three times in 5 min | Reboot by systemd, U203 of 20 s | Exists | The harness reproduces the reboot and F Prime comes back | Harness, SBC |
| E5 | SAFE by PGOOD in the worst gap without contact | Exit only by command | Exists | Measure how long it stays in SAFE | Full loop |
| E6 | Burst of alerts with the queue of 8 full | Alert loss | Exists | The critical alerts arrive | Renode, SBC |
| E7 | Power cycle of a node requested by the SBC | Level 2 FDIR | Planned | The node comes back and the SBC logs it | Full loop |
| E8 | System modes of the SDD | SAFE, DETUMBLE, NOMINAL, LOW_POWER, PAYLOAD, GROUND_CONTACT | Planned | Transitions by the conditions of SDD §4 | Full loop, Basilisk |
| F1 | Scheduled picture | Energy of the camera and the CM5, data generated, downlink | Planned | Image on the ground without breaking the energy budget | Basilisk, full loop |
| F2 | /data/log full | Rotation and loss | Exists | Behavior documented | SBC |
| G1 | RAUC update over several passes, slot switch in eclipse | A stuck boot goes back to the old slot in 10 min | Exists on the CM5 | Only on the real CM5 (phase F6) | Dev CM5 |
| H1 | 7 accelerated days with the CM5 off most of the time | Counters, drift, energy | Planned | No regression over the days | Mode 2 |
| H2 | 24 h in real time with the CM5 cycling | Memory, logs, queues | Planned | No leak and no unbounded growth | Mode 1 |
| H3 | 60 days in Basilisk only | Energy policy over a whole season | Planned | Minimum SoC above the limit | Basilisk, BSK-RL |

The first round ([`RESULTS.md`](RESULTS.md)) covered B1, B2, B3, B5 and H3 in Basilisk with assumed loads, and ran the real EPS firmware in Renode through the 7.20 V crossings of B2. With the v1 panel no run went down to the 7.30 V where LOW_POWER enters, so B9 needs a scenario with more load or less sun. The update of December 3 covered the charging part of B10. The charge window of the charger and the battery temperature moved the energy question from the loads to the thermal design of the pack, and the runs with a battery heater entered LOW_POWER. The update of December 7 covered the hot side of B10 and payload duty cycles for B3 with plan A. With the finishes as built the 2U runs colder than assumed, plan A only helps with the pack and the CM5 insulated from the structure and needs a limit on the hot side, and recovery from UVLO still needs a heater that works in UVLO or a warmer finish (bac-hardware #144).

## 8. Phases

| Phase | Deliverable | Prerequisites | Size |
|---|---|---|---|
| F0 Preparation | Data sheet of the 2U filled in, currents measured per node and state, study orbits and stations chosen, Renode 1.17.1 evaluated with #161, A_PAYLOAD_EN and SAFE_MODE boot levels verified on the bench | Bench and the decisions of section 9 | Small |
| F1 Mission analysis | Timeline (Skyfield), energy and data budget per mode in Basilisk, lifetime in GMAT, check in Orekit, candidate energy policy | F0 | Medium |
| F2 EPS in Renode | Sensor and watchdog models, GPIO wiring, values coming from the harness, wire time in `BacStmCan` | F0 | Medium |
| F3 Closed loop energy | Bridge between the harness and Basilisk, node states turned into loads, Renode machines and `BacSbc` powered on and off, UVLO, time modes 1 and 2 | F1, F2 | Large |
| F4 Communication and operations | Pass window and frame loss in the radio adapter, automatic operator in fprime-gds, Gpredict and hamlib for the station rehearsal, and the simulated 2U behind the GDS through the radio forwarding of #291, so commands and telemetry cross simulated passes, eclipses and power states (suggested in the review of #295) | F3, #291 is in main | Medium |
| F5 Campaigns | Nightly runs on the lab server, an HTML report per run, a pass criterion for each scenario, Vizard and Cesium as options | F3, F4 | Medium |
| F5b aarch64 image in QEMU (optional) | The Yocto image in `qemuarm64`, with an emulated PCI CAN bridged to the Renode vcan, and scenarios for systemd, watchdog, time and /data without hardware | F5 | Medium |
| F6 CM5 in the loop | The dev CM5 connected to the Renode hub through a USB CAN adapter on the lab server, and the same scenarios with the real Linux, RAUC and watchdogs | F5 | Medium |
| F7 RF and hardware in the loop | GNU Radio with gr-satellites and the real modem, and the real EPS with a programmable supply acting as panel and battery | F6, hardware | Large |
| In parallel | The NOS3 example on the lab server to copy ideas, BSK-RL to study policies | F1 | Small |

The simulation code lives in the repository with tests, like the rest. The long runs go on the lab server. CI fits the model tests and a short scenario, and the rest waits for the Linux runner of #258.

## 9. Decisions and data we need from the team

1. Flight 2U panels. For the demo mission, v1 panels on all X and Y faces, with one hatch assumed on Xm (bac-hardware #129).
2. Currents measured per node and state. The CM5 idle, busy and with a camera, each MCU, the LR2021 in RX and TX, the regulators.
3. Study orbits until there is a launcher. One like the ISS orbit and one sun synchronous (with which local time)?
4. Stations besides Bern.
5. Energy policy. When the CM5 powers on, the LOW_POWER thresholds, and whether SAFE should exit on its own.
6. Bench traces of A_PAYLOAD_EN and SAFE_MODE from reset through EPS initialization for both CM5 roles.
7. Sleep. MCUs in STOP? The CM5 powered off by the EPS or halted with an RTC alarm?
8. Storage between passes. What to keep besides the events.
9. Mass, center of mass and inertia from the CAD.
10. Where the code lives. In `sim/`, as the review of #295 agreed.
11. Battery temperature. The charger only charges between 0 and 45 °C on the NTC of the pack, and the simulation puts the pack near the cold limit. For plan A, the cross section, materials and mass of the heatsink, its contact areas and interface materials, and the CM5 power measured at idle and under load. For plan B, a heater with a thermostat of its own that works in UVLO. And the finishes of the panels and the structure, and measurements of the pack temperature and of its coupling through the PEEK mount (bac-hardware #144).

## 10. Risks

- **Speed.** Renode with the current quantum does not keep up with real time. Without wire time on CAN, only mode 2 without CAN, or very long runs.
- **Models without measurements mislead.** The numbers of this plan come from datasheets and assumptions. The bench calibrates the models.
- **Too many tools.** Each one costs maintenance. The single data sheet and the order of the phases keep them from diverging. Whatever does not earn a clear role goes.
- **Overconfidence.** A green simulation does not prove flight, as the e2e README already says.
- **Licenses.** NOS Engine is a closed binary. The GPL RF tools are used as tools and do not go into the firmware.
- **Mixed clocks.** Renode, `BacSbc` and Basilisk have different clocks. Each time mode needs a single rule for who owns time (section 5).
- **Sleep only on paper.** Since Renode does not model STOP and STANDBY, a wakeup bug (clocks, peripherals, CAN after sleep) passes green in simulation. Sleep needs a bench test.

## 11. Sources checked on December 1, 2026

- NOS3 and its documentation: https://github.com/nasa/nos3, https://nos3.readthedocs.io/en/latest/
- NOS Engine in binary packages: https://github.com/nasa-itc/deployment/tree/main/nos3_filestore/packages/ubuntu
- 42: https://github.com/ericstoneking/42
- Basilisk: https://pypi.org/project/bsk/, https://avslab.github.io/basilisk/Documentation/simulation/power/index.html, https://avslab.github.io/basilisk/Documentation/simulation/simSynch/simSynch.html, https://avslab.github.io/basilisk/Vizard/Vizard.html
- BSK-RL: https://pypi.org/project/bsk-rl/
- bsk-ros2-bridge: https://github.com/DISCOWER/bsk-ros2-bridge
- GMAT R2026a: https://sourceforge.net/projects/gmat/files/GMAT/, https://github.com/nasa/GMAT
- Orekit: https://github.com/CS-SI/Orekit, https://pypi.org/project/orekit-jpype/
- Skyfield: https://rhodesmill.org/skyfield/earth-satellites.html
- tudatpy: https://docs.tudat.space/en/latest/getting-started/installation.html
- OpenSatKit: https://github.com/OpenSatKit/OpenSatKit/wiki
- Renode: https://renode.readthedocs.io/en/latest/advanced/time_framework.html, https://renode.readthedocs.io/en/latest/api-description/external-control.html, https://renode.readthedocs.io/en/latest/basic/resd.html, https://renode.readthedocs.io/en/latest/basic/sensors.html, https://github.com/renode/renode/blob/master/CHANGELOG.md, https://github.com/renode/renode-infrastructure/tree/master/src/Emulator/Peripherals/Peripherals/Sensors, https://github.com/renode/renode-infrastructure/commit/7ede414c63ba06eca040123b19e3e0ff5d6626ed
- libfaketime: https://github.com/wolfcw/libfaketime/blob/v0.9.14/README, https://github.com/wolfcw/libfaketime/blob/v0.9.14/NEWS
- F Prime: https://github.com/nasa/fprime/blob/v4.4.2/Svc/PosixTime/PosixTime.cpp, https://github.com/nasa/fprime/blob/v4.4.2/default/config/Os/RawTimeSource.hpp
- Test API of fprime-gds: https://fprime.jpl.nasa.gov/devel/docs/user-manual/gds/gds-test-api-guide/
- gr-leo: https://gitlab.com/librespacefoundation/gr-leo
- gr-satellites: https://github.com/daniestevez/gr-satellites/blob/v5.9.0/CHANGELOG.md
- GNU Radio gr-channels: https://github.com/gnuradio/gnuradio/tree/maint-3.10/gr-channels/grc
- linkBudget of Basilisk: https://avslab.github.io/basilisk/Documentation/simulation/communication/linkBudget/linkBudget.html
- Gpredict: https://github.com/csete/gpredict/blob/master/NEWS
- SatNOGS DB: https://db.satnogs.org/api/
- OpenC3 COSMOS: https://github.com/OpenC3/cosmos/blob/main/LICENSE.md
- YAMCS and fprime-yamcs: https://github.com/yamcs/yamcs, https://github.com/fprime-community/fprime-yamcs
- PROVES: https://github.com/Open-Source-Space-Foundation/proves-core-reference, https://txst-space-lab.github.io/fprime-to-flight-faster/
- OpenFlight: https://github.com/pwilly1/openflight
- QEMU: https://github.com/qemu/qemu/blob/master/hw/arm/stm32f405_soc.c, https://github.com/qemu/qemu/tree/master/hw/net/can, https://github.com/qemu/qemu/tree/master/hw/arm
- SM141K10TF: https://www.digikey.es/en/products/detail/anysolar-ltd/SM141K10TF/14311415
- LG MJ1: https://www.batterydesign.net/lg-18650/
- Versions and licenses of the repositories: the GitHub, GitLab and SourceForge APIs
