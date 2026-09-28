# Test plan – BAC S-band camera-through patch

Three tiers: what a VNA on the bench can settle, what needs a chamber, and what needs environmental facilities. Each measurement names the simulated quantity it is compared against, because the point of the prototype is to correlate the model, not only to check a spec.

## 0. Equipment note

The band is 2.2–2.45 GHz. A NanoVNA-H or H4 stops at 1.5 GHz (harmonic mode above 300 MHz, unusable here); a NanoVNA V2 / SAA-2N or a NanoVNA-F V2 covers 3 GHz, a LiteVNA 6 GHz. Any of the latter is enough for tier 1 – S11 accuracy of ±0.5 dB and a 50 dB S21 range are plenty. Calibrate at the end of the SMP–SMA test cable with an SMA kit; the cable's own phase does not matter for the magnitudes below.

The far-field distance of this antenna is small: 2D²/λ with D ≈ 0.1 m is 15 cm at 2.2 GHz. Pattern cuts at 1.5–2 m against a reference antenna, in a large room or outdoors, are good to about ±1 dB inside the main beam; only sidelobes, cross-pol and front-to-back need a proper chamber.

## 1. Bench (VNA)

Uses the FR4 prototype: 1.0 mm FR4 ground board, 0.6 mm FR4 patch board at 62.5 mm arms, 4.4 mm gap. The model's prediction for this stack is `runs/freeze/proto_fr4`: probe minimum 2.208 GHz at 60.7 mm arms (2.255 GHz at 58.9 mm), load 9.7 %, 9.0 dBic, 89 % efficiency.

| # | Measurement | Setup | Compare with | Pass |
|---|---|---|---|---|
| 1.1 | Probe S11, each probe alone, other probe terminated | hybrid unpopulated; coax pigtails soldered to the pin 3 and pin 4 traces with the braid on a ground via; 50 Ω on the other pigtail | `sparams.csv` s11/s22; probe minimum 2.208 GHz | minimum within ±25 MHz of prediction, depth ≥ 8 dB |
| 1.2 | Probe-to-probe coupling S21 | as 1.1, both pigtails on the VNA | `sparams.csv` s21 (−33 dB at centre) | ≤ −25 dB |
| 1.3 | Resonance vs arm length | trim both arms 0.3 mm at a time from 62.5 to 58.9 mm, S11 after each step | 26 MHz/mm | slope within ±20 % |
| 1.4 | Gap sensitivity | washers under the standoffs: −0.3 / 0 / +0.3 mm | −32 MHz/mm | slope within ±20 % |
| 1.5 | Tube bond | S11 with the tube soldered to ground only, then to the patch | −130 MHz and ~40 % load when unbonded | the bonded state is the one that matches 1.1; the unbonded signature is the acceptance check for every built unit |
| 1.6 | Hybrid-input S11 | hybrid, load and links populated, SMP cable | `s11_sweep.csv` (≤ −27 dB in band) | ≤ −20 dB across the band |
| 1.7 | Load dissipation | thermal camera or thermocouple on R_L2 at 2 W CW (needs a transmitter) | 3 % → 65 mW | no visible rise beyond a few K |
| 1.8 | Hand-select links | repeat 1.6 with R_in2/R_L1 instead of R_in1/R_L2 | same S11 | identical within 1 dB |

1.3 doubles as the trim procedure: stop at the arm length where the measured minimum sits 39 MHz below band centre for the FR4 board (that offset is the FR4 stack, and the flight board on RO4003C lands on centre at the same arm length), or trim to centre for a bench-optimised FR4 unit.

## 2. Range (pattern and gain)

Any university antenna lab or EMC test house with a chamber; a small anechoic room is enough at this size. Bring the prototype on a 3U-sized aluminium box, since the bus behind the panel changes the rear lobe.

| # | Measurement | Compare with | Note |
|---|---|---|---|
| 2.1 | Realized gain pattern, planes φ = 0°, 90°, 45°, 135°, at 2200 / 2245 / 2290 MHz | `farfield_cuts.csv`: 3 dB at ±23°, −0.5 dBic at 45°, −4.7 at 60° | dual-polarized probe or spinning linear source |
| 2.2 | Axial ratio vs angle, same cuts | AR ≤ 0.7 dB boresight, 5.5 dB at 60° | spinning-dipole method gives AR directly |
| 2.3 | Polarization sense | RHCP | against a known RHCP reference (a commercial patch or helix with a data sheet); this is the only measurement that can catch a sign convention error, and it decides which link set is populated on the flight board |
| 2.4 | Gain by substitution | 10.2 dBic band minimum (9.0 on the FR4 prototype) | standard-gain horn, same cable and calibration |
| 2.5 | Efficiency | 93.5 % flight / 89 % FR4 | gain minus directivity from the integrated 3D pattern, or a spherical near-field scan if the range has one |
| 2.6 | Front-to-back and rear-hemisphere power | 11.6 dB, 11 % (10 % with the bus) | full θ cut, with the mock-up bus |
| 2.7 | 2400 MHz patch board | 10.96 dBic, −5.0 dBic at 60° | same session, swap the patch board |

## 3. Environmental (flight build)

| # | Measurement | Expectation | Note |
|---|---|---|---|
| 3.1 | Resonance and S11 over −40 … +80 °C in TVAC, hybrid-input and, if a bench-variant board is inside, probe S11 | RO4003C Dk drift +40 ppm/°C → ≈ ±7 MHz; standoff and tube expansion negligible | drives the choice of a conformal coat and confirms the band is held at both temperature extremes |
| 3.2 | Conformal coating effect | a few MHz | measure 1.1 before and after the coat |
| 3.3 | Random vibration, then 1.1 and 1.5 | no change | the 0.5 mm patch board with 30 mm arm tips in free air is the mechanically weakest part; if its first mode is a problem, 0.813 mm laminate is the fallback |
| 3.4 | Thermal cycling, then 1.5 | tube joint and pin joints survive | the tube-to-patch solder ring is the joint that matters electrically |

## 4. Order of work

1.1–1.6 on the first FR4 prototype, in that order; 1.3 sets the arm length for the RO4003C flight boards. 2.1–2.4 with the same prototype as soon as a chamber slot exists, 2.7 in the same session. 3.x only on the RO4003C build.
