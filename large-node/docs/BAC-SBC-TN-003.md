# Imaging Payload and Camera Selection

**Document ID:** BAC-SBC-TN-003
**Version:** 0.1.1 (Draft)
**Date:** 2026-08-31
**Status:** Draft, merged as a record of the options considered; direction is on [#140](https://codeberg.org/buildacubesat-project/bac-software/issues/140).
**License:** CC BY-SA 4.0

---

## Table of Contents

1. [Purpose](#1-purpose)
2. [The Constraint That Decides This](#2-the-constraint-that-decides-this)
3. [What The Spacecraft Already Provides](#3-what-the-spacecraft-already-provides)
4. [Candidate Sensors](#4-candidate-sensors)
5. [Optics And Orbital Geometry](#5-optics-and-orbital-geometry)
6. [Payload Concepts](#6-payload-concepts)
7. [Options Considered](#7-options-considered)
8. [Software Consequences](#8-software-consequences)
9. [Environment And Qualification](#9-environment-and-qualification)
10. [Open Questions](#10-open-questions)
- [Appendix A, References](#appendix-a-references)
- [Appendix B, Revision History](#appendix-b-revision-history)

---

## 1. Purpose

The CM5 carrier has two CSI connectors and the flight software can now capture
and downlink stills. Nothing says which cameras should be on the other end of
those connectors, and the choice is not only about megapixels: it decides what
the spacecraft is for.

This note surveys what can be flown on a Raspberry Pi CSI interface, works out
what each option is worth given the link we will actually have, and records the
options considered with the payload concepts behind them. The direction taken
since is in section 7.2.

Scope is the sensor, its optics and the software each implies. The space to
ground link itself is [BAC-SBC-TN-002](BAC-SBC-TN-002.md), and this note takes
its numbers from there.

## 2. The Constraint That Decides This

A camera is trivially easy to put on a CubeSat and very hard to use, because
the pictures cannot come down. Link budget tool v0.6.0 at Bern, 450 km
sun-synchronous, 10° minimum elevation and the 3 dB target margin, our own
station, 3.4 passes and 18 minutes of contact per day:

| Link | Per pass | Per day at target | 12 MP JPEG (2 to 4 MB) | 1080p JPEG (~300 kB) |
|------|----------|-------------------|------------------------|----------------------|
| UHF, 50 kbit/s GFSK | 940 kB | 3'221 kB (4'344 at 0 dB margin) | about a day | a third of a pass |
| S-band, 100 kbit/s GFSK, discriminator bracket | 740 kB | 2'539 kB (7'370 at the coherent bound) | about a day | half a pass |
| LoRa SF7 / SF12 | 139 / 7 kB | 475 / 25 kB | not used | not used |

By CONOPS (#138) S-band carries payload data only and the LoRa board carries
health data only, so imagery never uses LoRa.

The industry already answered this. The **SkyFox Labs piCAM**, a
flight-qualified CubeSat camera with orbital heritage, produces **VGA JPEG over
a 115200 bps UART**. Not because VGA sensors are all that exist, but because
that is what a 115200 bps UART and a 2015-era link carry. The resolution our
link forces has moved since; the rules below still hold.

Two rules follow, and everything else in this note is downstream of them:

1. **Capture large, downlink small.** Full resolution is written to `/data` and
   stays there. What comes down by default is a thumbnail, a tile, or a byte
   range, with the full frame sent only when it earns the pass.
2. **Prefer value per byte over pixels.** A sensor that can tell us something in
   a few hundred bytes is worth more than one that needs three passes to send a
   picture of a cloud.

## 3. What The Spacecraft Already Provides

| Piece | State |
|-------|-------|
| Two CSI connectors on the CM5 carrier v1r1 | Both reported working on the board README |
| `libcamera` and `libcamera-apps` (`rpicam-still`) in the Yocto image | Installed by the machine configuration |
| Sensor detection | `camera_auto_detect=1`; a sensor the firmware cannot detect needs its own overlay |
| Capture, storage, telemetry, events | `CamCapture`, capture through the platform program, images on `/data/images` |
| Downlink on request | `Svc::FileDownlink`, `SendFile` and `SendPartial` |
| Ground reception | `fprime-gds` with the file storage directory mounted, see `ground/README.md` |

The software is camera agnostic: `rpicam-still` drives any sensor libcamera
supports, so changing sensor changes no component. What a new sensor can still
cost us is Yocto packaging, which is where the AI camera below carries its risk.

## 4. Candidate Sensors

All of these are supported by the Raspberry Pi camera stack, which is what makes
them candidates at all: an unsupported sensor means writing a libcamera pipeline
handler, which is not a CubeSat side quest.

The same list is the camera set a Dev Kit owner plugs into this carrier on a
bench, so the camera agnostic capture path is a requirement rather than a
convenience: `rpicam-still` over whatever libcamera supports, with the stock
Raspberry Pi overlays in the image. What a flight sensor needs is added
alongside that path, never in place of it.

| Module | Sensor | Resolution | Pixel | Shutter | Mount | Notable |
|--------|--------|-----------|-------|---------|-------|---------|
| Camera Module 2 | IMX219 | 3280 x 2464 | 1.12 um | Rolling | Fixed | Cheap, the bench default |
| Camera Module 3 | IMX708 | 4608 x 2592 | 1.4 um | Rolling | Fixed, autofocus | Autofocus is a liability in orbit, must be locked at infinity |
| HQ Camera | IMX477 | 4056 x 3040 | 1.55 um | Rolling | C/CS | Interchangeable optics, best image quality of the family |
| Global Shutter Camera | IMX296 | 1456 x 1088 | 3.45 um | **Global** | C/CS, M12 variants | Large pixels, no skew, the star tracker candidate |
| AI Camera | IMX500 | 4056 x 3040 | 1.55 um | Rolling | Fixed, manual focus | **Inference on the sensor**, model up to 8.4 MB, tensor output through libcamera metadata |
| Arducam mono | OV9281 | 1280 x 800 | 3.0 um | Global | M12 | Monochrome, small, lower cost than the IMX296 |

Two entries deserve expansion.

**IMX500 (AI Camera).** A 12.3 MP sensor with a neural network accelerator on
the same die. The module runs the model itself and returns an output tensor
through libcamera metadata alongside (or instead of) the image. It holds a model
of up to roughly 8.4 MB in onboard storage, takes an input tensor up to 640 x
640, and accepts int8 quantised TensorFlow or PyTorch models. `rpicam-apps` and
Picamera2 expose the tensor. Nothing about that requires a GPU or an accelerator
on the CM5.

**IMX296 (Global Shutter).** 1.6 MP with 3.45 um pixels, roughly five times the
area of an IMX477 pixel, and no rolling shutter. Exposures as short as tens of
microseconds are usable with enough light, and long exposures do not smear
across the frame the way a rolling readout does. It takes the same C/CS optics
as the HQ camera, and Arducam sells M12 variants that fit a CubeSat envelope far
better.

## 5. Optics And Orbital Geometry

Ground sample distance is `GSD = H * p / f` and swath is `H * w / f`, with H the
altitude, p the pixel pitch, w the sensor width and f the focal length. At
**H = 450 km**, the planning orbit, with the subsatellite point moving at about
**7.14 km/s** (optical payload tool v0.5.2):

| Sensor | Focal length | GSD | Swath |
|--------|--------------|-----|-------|
| IMX219 (1.12 um, 3.68 mm) | 3.04 mm (stock) | 165.8 m | 543.8 km |
| IMX477 / IMX500 (1.55 um, 6.29 mm) | 4.8 mm (AI Camera lens) | 145.3 m | 589.4 km |
| IMX477 (1.55 um, 6.29 mm) | 6 mm | 116.2 m | 471.5 km |
| IMX477 (1.55 um, 6.29 mm) | 16 mm | 43.6 m | 176.8 km |
| IMX477 (1.55 um, 6.29 mm) | 25 mm | 27.9 m | 113.2 km |
| IMX477 (1.55 um, 6.29 mm) | 50 mm | 13.9 m | 56.6 km |
| IMX296 (3.45 um, 5.02 mm) | 12 mm | 129.4 m | 188.4 km (FOV 23.6 x 17.8 deg) |

**Motion blur.** The ground moves 7.14 m per millisecond of exposure. At 43.6 m
GSD a 1 ms exposure smears 0.16 px and 5 ms smears 0.8 px, which is invisible.
At 13.9 m GSD, 5 ms already costs 2.6 px. Daylight nadir imaging is comfortably
a sub-millisecond exposure, so blur is a non-issue for Earth imaging and becomes
one only for night or long-lens work.

**Rolling shutter skew.** A full 12 MP IMX477 frame is read out in roughly 100
ms, during which the ground moves 714 m: the bottom of the frame is displaced
about 16.4 px relative to the top at 43.6 m GSD. Binning 2 x 2 doubles the pitch
to 87 m GSD, so at 30 fps the 33 ms readout moves 238 m and the skew is about
2.7 px. It is a shear, not a blur, and it is correctable if the
attitude rate is known. A global shutter sensor does not have it at all.

**Attitude rate.** Angular motion smears the same way. At a 16 mm focal length
on 1.55 um pixels the instantaneous field of view is about 20 arcsec per pixel,
so a 1 deg/s body rate smears 0.18 px in a 1 ms exposure. At sub-millisecond
daylight exposures body rate does not limit Earth imaging; it governs the star
tracker's 100 ms exposures below, and long-lens or night imaging.

**Star tracker geometry.** IMX296 with a 12 mm lens gives 59 arcsec per pixel
over a 23.6 x 17.8 degree field, which sits inside the range the ESA **tetra3**
plate solver builds its default database for (10 to 30 degrees, stars to
magnitude 7). Centroiding to a tenth of a pixel is about 6 arcsec, and tetra3
quotes roughly 10 arcsec solutions in about 10 ms of solve time. A 100 ms
exposure smears 3 px at 0.5 deg/s and 1.2 px at 0.2 deg/s, so the tracker needs
the spacecraft settled to a few tenths of a degree per second, which is exactly
what a detumbled magnetorquer-controlled CubeSat should hold.

## 6. Payload Concepts

The question is not which camera takes the nicest picture. It is which one gives
this spacecraft something to say on a link that carries a few hundred kilobytes
a day.

### 6.1 Earth imaging for outreach and community science

The obvious one, and it should not be dismissed: a picture of your own country
taken by a satellite the community built is what makes people care, and this is
a project whose currency is participation. It costs a thumbnail per pass. The HQ
camera with a 16 mm lens gives 44 m per pixel over a 177 km swath, which is
recognisable geography: coastlines, reservoirs, cities, deforestation fronts.

### 6.2 Inference on the sensor, downlink knowledge instead of pixels

The IMX500 runs a neural network inside the camera module and returns the
result as metadata. That inverts the link problem: instead of spending three
passes on an image so the ground can decide it was cloudy, the spacecraft
spends **a few hundred bytes** saying it was cloudy, and the ground asks for the
frames worth having.

Concrete products, each a handful of bytes per frame:

- Cloud fraction, which alone makes every other imaging product usable, because
  it lets the ground request only clear frames.
- Land, water and coastline classification for orbit and pointing verification.
- Change or anomaly flags over a target area: smoke, fire scars, algal blooms,
  flooding.
- Object counts, ships or aircraft contrails, where resolution allows.

Two things make this genuinely novel rather than a demo. First, it is the
correct engineering answer to our link budget, not a gimmick. Second, the model
is a file: `Svc::FileUplink` already exists, so a model small enough to uplink
(well under a megabyte, not the 8.4 MB maximum) means the payload can be
**retasked in orbit** by a student who trained something new on the ground.
That is a rare capability on a CubeSat of this class and it is a strong reason
for people to keep working on the project after launch.

### 6.3 Star tracker feeding the ADCS

The ADCS is a placeholder in `bac-hardware` and attitude knowledge is currently
whatever the IMU says, which drifts and is magnetically contaminated by the
magnetorquers themselves. A monochrome global shutter camera plus **tetra3**
(ESA, Apache 2.0, with a Rust port aimed at embedded star trackers) turns the
second CSI connector into an attitude sensor accurate to arcseconds.

The downlink cost is a quaternion. The compute cost is a plate solve on the CM5,
which has cycles to spare. The benefit reaches everything else: pointing the
imager, geolocating a frame, closing the loop on detumbling, and validating the
magnetorquer control law with something better than a magnetometer.

### 6.4 Vegetation index with a NoIR sensor

The classic AstroPi experiment: a sensor without the IR cut filter plus a red or
blue filter yields NDVI-like vegetation indices. Scientifically modest, but it
is a good school and university payload, it produces small products, and it
pairs naturally with the classification model above.

### 6.5 Downlink triage

Concepts 6.1 and 6.2 combine into the operationally interesting mode: the
spacecraft images continuously, the sensor classifies every frame, only the
metadata comes down, and the ground uses it to spend the next pass on the three
frames that matter. That is a real onboard autonomy story with no extra
hardware.

## 7. Options Considered

### 7.1 Recommendation in 0.1.0

**Fly two cameras, one per CSI connector, chosen for two different jobs.**

| Connector | Camera | Job |
|-----------|--------|-----|
| CSI0 (payload) | Raspberry Pi AI Camera (IMX500) | Imaging plus on-sensor inference, the downlink triage loop of 6.5 |
| CSI1 (star tracker) | IMX296 mono global shutter, M12 variant, 12 mm f/1.4 class lens | Attitude determination with tetra3 |

Rationale:

- The AI camera is the only option whose product fits the link without
  compromise, and it is a first party Raspberry Pi module with libcamera
  support, so the capture path we already built drives it unchanged.
- The IMX296 is the only global shutter option in the family with pixels large
  enough for stars, and its M12 variants fit a CubeSat far better than a C-mount
  barrel.
- Neither choice blocks the other: the two connectors are independent, and the
  deployment already models two cameras.

**Keep the HQ camera (IMX477) on the bench.** It is the reference for image
quality, it takes the same M12 or C-mount optics we will characterise, and it is
the right camera for the outreach imagery if the AI camera's fixed 4.8 mm lens
turns out too wide to be interesting.

**Phasing.** Nothing here needs to be bought before the bench work: the IMX219
or IMX477 modules already around are enough to validate `CamCapture`, the
storage policy and the ground procedure end to end. The AI camera should be
bought early anyway, because its Yocto packaging is the schedule risk in this
plan and it is better found now than after a freeze.

### 7.2 Decisions

Direction recorded on [#140](https://codeberg.org/buildacubesat-project/bac-software/issues/140):

- **Primary imager** on CSI0: pursued on the Circuit Valley CHC5, gated on the
  power and thermal check of the January 2027 hardware.
- **Secondary imager**: two candidates in parallel, a side-looking IMX500 on
  CSI1 and a deployable boom camera that sends its frames over bacBus.
- **Star tracker**: moves to the ADCS roadmap and is not on the CM5; it may
  become a function board on a medium node carrier. The geometry in section 5
  carries over to that issue.
- **Mission**: general Earth imaging with a short to moderate focal length.

## 8. Software Consequences

What each choice actually costs us in this repository. The rows are costed
against the options in 7.1; 7.2 moves the star tracker off the CM5, so those
rows are for whoever takes that work up on the ADCS side.

| Work | Applies to | Size |
|------|-----------|------|
| Thumbnail alongside every capture, so the default downlink is tens of kilobytes | All options | Small, a second invocation of the capture program |
| Yocto recipe for the IMX500 firmware and the loader, plus `rpicam-apps` built with the IMX500 post-processing stage | AI camera | **The main risk.** Straightforward on Raspberry Pi OS, unproven on our Yocto layer |
| An F Prime component that reads the inference tensor and publishes it as telemetry | AI camera | Medium, and the interesting part of the payload |
| Model management: upload to `/data`, select, report the active model hash | AI camera | Medium, builds on `Svc::FileUplink` |
| A star tracker component: capture, centroid, solve with tetra3, publish a quaternion | IMX296 | Large, and the most valuable single addition to the flight software |
| Python or Rust in the flight image for tetra3, or a port | IMX296 | Decision needed, the Rust port exists precisely for embedded use |
| Geometric metadata with each frame: time, attitude, orbit state | Both | Small once the star tracker exists |

## 9. Environment And Qualification

None of these modules are space parts, and pretending otherwise would be the
worst outcome of this note. This section is flight only: a Dev Kit on a bench
needs none of it. What has to be done to fly one:

- **Vacuum.** Remove or replace anything with a sealed cavity, bake out the
  module to drive off volatiles, and check the lens barrel adhesive. Plastic
  optics and their glue are the usual outgassing offenders.
- **Thermal.** No convection. The sensor is heated by its own dissipation and by
  the Sun through the aperture, and dark current roughly doubles every 6 to 8
  degrees. Cycle the module over the expected range and measure the noise floor
  at the hot end, because that is what limits the star tracker.
- **Radiation.** Expect total dose effects as a growing population of hot
  pixels, and single event effects as transient bright pixels and occasional
  module lockups. Mitigations are cheap and should be designed in: periodic dark
  frames stored on `/data`, a hot pixel map applied on the ground, median
  filtering before centroiding in the star tracker, and the ability to power
  cycle the camera. The last one is a system requirement, not a software one:
  the camera should sit on a switchable rail. It is carried in the EPS power
  ledger.
- **Mechanical.** The CSI ribbon and its ZIF connectors are the weakest link
  under launch vibration. Stake them. Focus must be set to infinity and locked,
  which rules the Camera Module 3 autofocus out unless it can be commanded and
  frozen, and means the AI camera's manual focus ring gets thread lock.
- **Optical.** Any camera looking out of the spacecraft eventually looks at the
  Sun. A sensor can be permanently damaged by a focused solar image, so the
  concept of operations has to include Sun avoidance, and the star tracker in
  particular needs a baffle.

## 10. Open Questions

Each question now lives in a thread split out on #140, or is answered there.

1. Do we accept the AI camera as the primary payload, with the Yocto packaging
   risk that comes with it, or do we fly the HQ camera and do classification on
   the CM5 instead, at a cost in power and latency? *Primary imager issue.*
2. Star tracker: do we commit to the IMX296 plus tetra3 path now, so the ADCS
   design can assume attitude knowledge? *ADCS roadmap issue.*
3. What is the target: a specific ground area, a general Earth imaging mission,
   or a technology demonstration of onboard inference? The answer changes the
   focal length. *Answered on #140: general Earth imaging with a short to
   moderate focal length.*
4. Lens supplier and focal length, once question 3 is answered. This is the item
   with the longest lead time after the radio. *Primary imager issue.*
5. Who owns the model? Training, validation, and the process by which a new one
   is accepted for uplink. *Onboard triage and model retasking issue.*
6. Power budget for both cameras, which has to be measured on the bench rather
   than taken from a datasheet, and reconciled with the EPS rail budget. *EPS
   power ledger.*
7. Does the mechanical design give both cameras a clear aperture, and can the
   star tracker be pointed away from the Earth limb and the Sun? *Mechanical
   issue.*

## Appendix A, References

Project documents:

- [BAC-SBC-TN-002](BAC-SBC-TN-002.md), space to ground link architecture, for
  the per pass budget used here.
- [BAC-SBC-SDD-001](BAC-SBC-SDD-001.md) section 4.3, the `CamCapture` component.
- Issue #140, RFC on the imaging payload, where the direction is recorded.
- `ground/README.md`, the capture and downlink procedure.

External:

- BAC link budget tool, v0.6.0, for the link figures in section 2:
  <https://bac.page/link-budget-tool>
- Raspberry Pi AI Camera (IMX500) documentation:
  <https://www.raspberrypi.com/documentation/accessories/ai-camera.html>
- Raspberry Pi Global Shutter Camera (IMX296):
  <https://www.raspberrypi.com/products/raspberry-pi-global-shutter-camera/>
- tetra3, ESA, lost in space plate solver, Apache 2.0:
  <https://github.com/esa/tetra3>, with the Rust port at
  <https://github.com/ssmichael1/tetra3rs>
- SkyFox Labs piCAM, a flight qualified CubeSat camera, for the VGA over UART
  data point: <https://www.skyfoxlabs.com/product/27-picam>
- BAC optical payload tool, v0.5.2, for the geometry in section 5:
  <https://bac.page/optical-payload-tool>

## Appendix B, Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1.0 | 2026-08-31 | Gui (community) | Initial draft. Link driven framing, candidate sensors, orbital geometry with GSD, blur, skew and star tracker numbers, five payload concepts, a two camera recommendation with the software each implies, and the qualification work that COTS modules require. |
| 0.1.1 | 2026-09-13 | Gui (community) | Review round: link table and geometry rebuilt on the 450 km planning orbit from the published tools, attitude rate and binned skew corrected, section 7 turned into the options considered plus the decisions recorded on #140, each open question annotated with the thread that owns it, and the piCAM data point qualified. |
