# Space to Ground Link Architecture

**Document ID:** BAC-SBC-TN-002
**Version:** 0.1.0 (Draft)
**Date:** 2026-08-31
**Status:** Draft, merged as a record of the options considered. Decisions are recorded on [#138](https://codeberg.org/buildacubesat-project/bac-software/issues/138); 0.1.0 predates them.
**License:** CC BY-SA 4.0

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Where We Are Today](#2-where-we-are-today)
3. [How F Prime Missions Talk To The Ground](#3-how-f-prime-missions-talk-to-the-ground)
4. [Constraints Specific To This Project](#4-constraints-specific-to-this-project)
5. [Options](#5-options)
6. [Recommendation](#6-recommendation)
7. [Frame Format Decision](#7-frame-format-decision)
8. [Command Authentication](#8-command-authentication)
9. [Data Volume Policy](#9-data-volume-policy)
10. [Implementation Plan](#10-implementation-plan)
11. [Open Questions](#11-open-questions)
- [Appendix A, References](#appendix-a-references)
- [Appendix B, Revision History](#appendix-b-revision-history)

---

## 1. Introduction

Everything in this repository assumes a link to the ground and none of it
implements one. The SBC reaches the ground data system over TCP on WiFi, which
is a bench arrangement. The internal bus, the housekeeping schema, the file
downlink path and the command dispatcher are all in place and all of them stop
at the edge of the spacecraft.

This note states how F Prime missions solve that, what our own architecture
already commits us to, and what has to be decided before any radio work starts.
It is a decision document, not a design: the design follows the decision.

Scope is the space to ground link. The internal CAN bus (CSP over bacBus) is
covered by BAC-FSW-SDD-001 and is not revisited here.

## 2. Where We Are Today

### 2.1 What exists

| Piece | Where | State |
|-------|-------|-------|
| CCSDS framing and deframing | `ComCcsds.Subtopology` (imported in `Top/topology.fpp`) | Working, exercised by the GDS |
| Byte transport to ground | `Drv::TcpClient` as `comDriver` (`Top/instances.fpp`) | Working over WiFi and Ethernet |
| Command dispatch from ground | `ComCcsds.fprimeRouter` to `CdhCore.cmdDisp` | Working |
| File downlink | `FileHandling.fileDownlink`, commands `SendFile`, `SendPartial`, `Cancel` | Working |
| Ground data system | `fprime-gds` container on the lab server, GUI on 5000, link on 50000 | Working |
| Ground node address | `BAC_NODE_GND 40` in `shared/include/bac/node_ids.h` | Reserved, unused |
| RF enable signal | bacBus v4r2 pin 14, `RF_EN`, 45 minutes after boot | Defined in hardware, not routed to the CM5 on carrier v1r1 |

### 2.2 What does not exist

- No radio, in any revision of any board in `bac-hardware`. The repository has
  the EPS, the CM5 carrier, the bacBus interconnect, the panel and an ADCS
  placeholder. There is no RF board and no RF issue.
- No radio driver in the firmware. `small-node` has zero references to
  SX127x, LoRa or Notecard.
- No RF path in the flight software. The only communications adapter compiled
  into `BacSbc` is the TCP client.
- No link budget, no band selection, no licence, no ground station.

### 2.3 What is written but not built

`BAC-FSW-SDD-001` section 6.3 describes an RF architecture: MCU-1 carrying an
SX1276 at 868 MHz plus GNSS, MCU-2 carrying a Notecard LTE modem, and the SBC
encoding telemetry as CBOR with a CDDL schema so that SatNOGS ground stations
can decode it with a generated Kaitai definition. The same section already
records the two problems with it: assumption A8 says the LoRa link budget
"requires link budget analysis", and the limitations table says the LoRa
payload is "limited to 3 bytes due to driver bug" and that a "proper
CAN-to-radio gateway with validated framing" is required.

That text predates the F Prime deployment. Section 7 of this note revisits the
encoding choice in light of what the SBC actually produces today.

## 3. How F Prime Missions Talk To The Ground

### 3.1 The shape of the stack

F Prime does not contain a radio. It produces and consumes framed bytes and
ends at a byte stream interface. The downlink path is:

```
components -> EventManager / TlmSend -> ComQueue -> framer -> communications
adapter -> byte stream driver -> wire
```

and the uplink path is the mirror of it:

```
wire -> byte stream driver -> communications adapter -> FrameAccumulator ->
deframer -> router -> CommandDispatcher -> component
```

Three slots in that chain are the ones a project fills:

1. **The framer and deframer.** F Prime ships CCSDS implementations:
   `Svc::Ccsds::SpacePacketFramer` and `SpacePacketDeframer` for CCSDS 133.0-B
   Space Packets, `Svc::Ccsds::TmFramer` for the TM Space Data Link Protocol,
   `Svc::Ccsds::AosFramer` for AOS, and `Svc::Ccsds::TcDeframer` for TC. There
   is also the F Prime native protocol (`Svc::FprimeFramer` and
   `FprimeDeframer`), which is a development convenience, not a link protocol.
2. **The communications adapter.** Either `Svc::ComStub`, which simply passes
   frames to a byte stream driver, or a mission specific "radio manager"
   component that owns the modem, its state machine and its telemetry.
3. **The byte stream driver.** Anything implementing
   `Drv::ByteStreamDriverModel`: `Drv::TcpClient`, `Drv::Udp`,
   `Drv::LinuxUartDriver`, or a project driver for a SPI or memory mapped
   modem.

The important property is that slots 2 and 3 are swappable without touching
any application component. A deployment that frames CCSDS over TCP for the
bench and CCSDS over a UART to a radio in flight is the same deployment with a
different instance in the topology.

### 3.2 What our deployment already implements

`BacSbc` imports `ComCcsds.Subtopology`, so slot 1 is already CCSDS: Space
Packets carried inside TM frames on downlink and TC frames on uplink, with
`ApidManager` allocating APIDs. Slot 2 is `ComStub`. Slot 3 is `Drv::TcpClient`.

In other words the flight software is already speaking the protocol that ground
stations and mission control systems expect. What is missing is only the last
two hops: a driver that talks to a radio, and a radio.

### 3.3 The ground side

`fprime-gds` mirrors the same split. Its communications layer is a plugin: the
built in adapters are IP and UART, selected on the command line, and a project
adds its own by subclassing `BaseAdapter`.

```
fprime-gds --comm-adapter uart --uart-device /dev/ttyUSB0 --uart-baud 115200 \
           --dictionary <dict>.json --no-app
```

That is the mechanism by which an RF modem, a TNC, a GNU Radio flowgraph or a
SatNOGS client is attached to the ground system: the adapter reads and writes
frames, everything above it (dictionary, command dispatch, telemetry decoding,
file downlink, the GUI) is unchanged.

Our GDS runs with the IP adapter today, in a container on the lab server.
Moving to a radio is an adapter change on that command line, plus whatever
process feeds the adapter from the receiver.

### 3.4 Mission practice

- **ASTERIA** (JPL, 6U, deployed from the ISS in 2017) was the first CubeSat
  to fly F Prime.
- **Lunar Flashlight** and **NEA Scout** (both 6U) carried F Prime as well.
- **Ingenuity**, the Mars helicopter, is the best known F Prime flight article.
  Its link is not a ground link at all: it talks to a base station on the
  Perseverance rover over a 900 MHz radio, and the rover relays. This is worth
  noting because it is the same architectural pattern we are considering, a
  radio owned by a separate node with the flight computer producing frames.
- **Deep space CubeSats** in the same family (MarCO is the canonical example)
  use the JPL **Iris** transponder, which is DSN compatible at X band (7.2 GHz
  up, 8.4 GHz down) and does CCSDS on the link, at rates measured in single
  digit kbps. The lesson for us is not the hardware, it is that the flight
  software side of even a deep space CubeSat link is the same CCSDS stack we
  already build.

For LEO amateur CubeSats the dominant practice is different from all of the
above: UHF in the amateur satellite service, AX.25 or CCSDS frames at 1k2 to
9k6, and reception through volunteer ground stations, in practice the SatNOGS
network. That is the regime we are actually in.

### 3.5 What F Prime does not give us

- The radio, its power amplifier, its antenna and its deployment mechanism.
- Channel coding. CCSDS TM Synchronization and Channel Coding (131.0-B, Reed
  Solomon, convolutional coding, randomisation, the attached sync marker) is
  not implemented by the framers; on most CubeSats it lives in the modem or in
  the ground SDR.
- Doppler handling, link acquisition, pass scheduling, antenna pointing.
- Any notion of a beacon that works when the flight computer is off.

Those are the parts the radio decision buys or builds.

## 4. Constraints Specific To This Project

### 4.1 Architecture

- The bacBus carries **CAN only** since v4r1. Any radio that is not physically
  on the SBC carrier is a CAN node, addressed by CSP.
- `RF_EN` (bacBus pin 14) already exists as a system signal, enabled 45 minutes
  after boot, which is the standard deployment inhibit for a launch provider.
- CSP address 40 is already reserved for the ground station, which implies a
  design where ground traffic is CSP addressed end to end. Section 7 argues
  against relying on that.
- The CM5 carrier v1r1 has one CAN controller and no spare high speed
  interface routed to a connector, so a radio hung directly off the SBC would
  need a new carrier revision.

### 4.2 Regulatory

This is the constraint that decides the band, and it is not a software
decision.

- **Amateur satellite service** (VHF 145 MHz, UHF 435 to 438 MHz) is the
  normal path for a university CubeSat. It requires an amateur licence for the
  operators, IARU frequency coordination before launch, and a filing with the
  national administration (Anatel in Brazil). It gives access to the SatNOGS
  network and to a large community of receivers.
- **Authentication rather than encryption, by choice.** ITU RR 25.2A permits
  encrypted control signals for amateur satellite command stations. Issue #39
  authenticates commands with AES-CMAC tags instead, for global usability and
  openness: commands are authenticated and replay-resistant, and telemetry
  stays public.
- **ISM bands are not a shortcut.** The 868 MHz assumed by the current SDD is
  the European ISM band; in Brazil the equivalent allocation is 902 to 907.5
  and 915 to 928 MHz. An 868 MHz flight unit cannot legally be worked from a
  Brazilian ground station. ISM allocations also carry EIRP and duty cycle
  limits that were written for terrestrial devices, and an orbital transmitter
  is not what the regulator had in mind.

### 4.3 Link reality

Link budget tool v0.6.0 at Bern, 450 km sun-synchronous, 10° minimum
elevation, 3 dB target margin, 436 MHz both directions, 32 dBm, native
50 kbit/s Gaussian 2-FSK at h = 1 received noncoherently: 3.4 passes per day,
5.3 minutes mean, 18.1 minutes of contact per day, longest gap between passes
about 12.7 hours.

| Station | Margin at 10° | kB/day at target | kB/day at 0 dB margin |
|---------|---------------|------------------|-----------------------|
| Ours: X-Quad, rotator, 300 K | +1.7 dB | 3'221 | 4'344 |
| 7-el Yagi, rotator, 400 K | −4.7 dB | 568 | 1'397 |
| Turnstile, no rotator, 300 K | −6.6 dB | 244 | 830 |
| Turnstile, no rotator, 500 K | −8.1 dB | 65 | 483 |

A station below target still returns CRC-valid frames higher in the pass, which
is what the 0 dB column counts. The Yagi row carries 4.6 dB of polarization
loss, linear against our circular turnstile with the ellipses crossed; averaged
over alignment it is −3.0 dB and 991 kB/day.

Current telemetry behaviour, one packet per channel per second, does not fit
any of those. This is a software consequence of the link decision and is
handled in section 9.

## 5. Options

### Option A, SatNOGS COMMS as a bacBus node

The Libre Space Foundation SatNOGS COMMS board, developed with ESA, is an open
source and open hardware CubeSat communications subsystem: STM32H743 with a
ZYNQ 7020 FPGA, an AT86RF215 software defined transceiver covering VHF, UHF,
the 868 to 915 range and S band, up to 32 dBm output, two CAN FD interfaces
plus SPI and antenna deployment interfaces, firmware on Zephyr with over the
air update. It has flight heritage (Curium-1 in 2024, PHASMA in 2025).

Fit with this project:

- It is a **CAN node**, which is exactly what the bacBus expects. CAN FD is
  backward compatible with the classic CAN the STM32F405 nodes use.
- Its firmware is **Zephyr**, the same stack as `small-node`, so our team can
  read and extend it.
- It covers the **amateur UHF** band we would coordinate for, and S band later.
- Being a SatNOGS product it comes with the **ground network** already able to
  receive it.
- Open hardware means the schematic is available for the integration work,
  which matters because we do not have an RF engineer.

Costs: it is a real board to buy or build, the FPGA and the H743 are a large
system to bring up, and antenna deployment is still ours to solve.

### Option B, LoRa on an MCU node

The plan currently in BAC-FSW-SDD-001. An SX1276 class module on a small node,
CAN to the SBC.

Honest assessment: cheap, easy to bring up, and useful for balloon flights and
bench work, but not a flight link. SF12 gives a few hundred bits per second,
Doppler at LEO is a significant fraction of the LoRa bandwidth at 900 MHz,
there is no ground station network for it, and the band is wrong for Brazil at
868 and legally awkward for an orbital transmitter at 915. It also does not
solve command authentication in the amateur sense because it is not amateur.

### Option C, COTS amateur UHF transceiver on an MCU node

A commercial CubeSat UHF transceiver (several vendors) or a discrete design
around an AX5043 or CC1200 class part, driven by one of our STM32 nodes,
speaking AX.25 or CCSDS at 9k6.

Middle ground: proven parts, SatNOGS compatible, and the node software is ours.
Commercial units are closed and expensive; a discrete design puts RF layout on
our plate, which is the part of the project with the least in house experience.

### Option D, Radio attached directly to the SBC

A UART or SPI radio on the CM5 carrier, driven by `Drv::LinuxUartDriver` under
`ComStub`.

This is by far the smallest software change: swap one instance in the topology
and configure it. It is also the weakest architecture. The link dies whenever
Linux is down, which is precisely when you most want a beacon, and it puts an
RF section on a carrier board that already has a dense digital layout. It is a
good bench and balloon configuration and a poor flight configuration.

### Comparison

| Criterion | A, SatNOGS COMMS | B, LoRa node | C, COTS UHF node | D, radio on SBC |
|-----------|------------------|--------------|------------------|-----------------|
| Suitable as flight link | Yes | No | Yes | Marginal |
| Regulatory path | Amateur, coordinated | ISM, problematic | Amateur | Depends on part |
| Ground network | SatNOGS | None | SatNOGS | Depends on part |
| Beacon without the SBC | Yes | Yes | Yes | No |
| Fits bacBus as a node | Yes, CAN FD | Yes | Yes | Not a node |
| Firmware stack | Zephyr, ours to extend | Ours | Ours | Linux driver only |
| Software work on the SBC | CSP transport of frames | CSP plus CBOR | CSP transport of frames | One topology swap |
| Cost and lead time | Board procurement | Lowest | Highest if commercial | Low |
| Open source | Fully | Partly | Rarely | Depends |

## 6. Recommendation

1. **Flight target: option A.** SatNOGS COMMS as a fifth bacBus node. It is the
   only candidate that is simultaneously an amateur band flight radio, a CAN
   node, a Zephyr codebase we can maintain, and a system with a ground network
   behind it.
2. **Near term bench and balloon path: option D**, with the radio or a modem on
   a UART. It costs one topology instance and validates the entire software
   chain (framing, uplink, file downlink, GDS adapters) months before any
   flight radio exists.
3. Treat option B as what it is: a payload experiment or a balloon telemetry
   link, not the spacecraft link. If it stays in the architecture, it stays as
   a secondary node, and the SDD text that presents it as the primary comms
   path should be corrected.

The important consequence of choosing A or C is that the SBC never touches RF.
It produces CCSDS frames and hands them to a radio node over CSP, exactly as it
hands telecommands to the EPS today. That keeps the interface we already know
how to test in Renode and on the bench.

## 7. Frame Format Decision

There are three candidate formats on the link and we should pick one.

1. **CCSDS Space Packets inside TM and TC frames.** What `ComCcsds` already
   produces and what `fprime-gds` already decodes with no configuration. Zero
   new code on either side. Standard, documented, and what a professional
   ground segment expects.
2. **CBOR frames**, as BAC-FSW-SDD-001 section 6.3.2 proposes. Self describing
   and pleasant for ad hoc decoding, but it means the SBC re-encodes data that
   is already framed, and the ground has to maintain a second decoder that is
   not the GDS. The stated benefit, decoding by third parties without our
   schema, is achievable with CCSDS plus a published Kaitai definition.
3. **AX.25**, the amateur convention, usually with G3RUH scrambling at 9k6.
   Widely received, and SatNOGS decodes it out of the box.

Recommendation: **keep CCSDS end to end** and let the radio node do any AX.25
encapsulation the amateur service or the receiving network expects. The SBC
should not maintain two telemetry encodings. This means retiring, or narrowing
to the LoRa experiment, the CBOR pipeline described in BAC-FSW-SDD-001 6.3.2.

Publishing a Kaitai Struct definition of our TM frame and Space Packet layout
is the item that makes third party reception real, and it costs one file.

## 8. Command Authentication

Issue #39 authenticates rather than encrypts, by choice (section 4.2). The
proposal there is AES-CMAC over the command frame plus a monotonic sequence
number, with constant time comparison.

Where it belongs in this architecture:

- On the SBC, between `ComCcsds.fprimeRouter` and `CdhCore.cmdDisp`, so that no
  unauthenticated frame ever reaches the command dispatcher. That is a new
  component in the uplink path, not a change to any existing one.
- On the small nodes, in the CSP command server, if we ever accept commands
  from anywhere other than the SBC.
- The sequence number has to survive reboot, which on the SBC means `/data` and
  on a small node means flash or backup SRAM.

This work is blocked on nothing except the decision to use the amateur service,
which is why it should be settled together with the band.

## 9. Data Volume Policy

Whatever radio wins, the daily volume varies by a factor of up to fifty with
the receiving station (section 4.3). Three things follow, all of them SBC
software:

1. **Telemetry has to be packetized.** `Svc::TlmPacketizer` exists and is
   currently disabled in our topology (`BacSbcPackets.fppi` is commented out in
   `Top/topology.fpp`). Channel by channel emission at 1 Hz has to become a
   small number of packets at a defined cadence, with a slow set and a fast
   set.
2. **Downlink has to be scheduled, not continuous.** Events and telemetry are
   produced continuously and stored, and drained during a pass. `Svc::ComQueue`
   already provides the queue; what is missing is the policy and the on board
   storage of what does not fit.
3. **Files are the exception, not the rule.** `Svc::FileDownlink` already has
   `SendPartial`, which is the right primitive for imagery: send a thumbnail or
   a byte range first and the full frame only if the pass budget allows.
   Imagery sizing is covered by the CamCapture work.

A CFDP engine is not in the framework (only `CFDP/Checksum` ships), so reliable
file transfer over a lossy link is currently `FileDownlink` plus retransmission
by command. That is adequate at our scale and should be revisited if the volume
grows.

## 10. Implementation Plan

Phase 0, independent of the decision, can start now:

- Publish the Kaitai definition of our TM frame and Space Packet layout.
- Enable and configure `TlmPacketizer`, define the fast and slow packet sets.
- Add the uplink authentication component seam (a pass through implementation
  first, so the topology is right before the crypto lands).

Phase 1, bench link over a wire (option D configuration):

- Instantiate `Drv::LinuxUartDriver` as an alternative `comDriver`, selected by
  a command line flag next to `-a`, `-p` and `-c`.
- Run `fprime-gds` with `--comm-adapter uart` on the other end of the wire.
- This validates framing, uplink, file downlink and the GDS adapter with zero
  RF involved.

Phase 2, radio node over CSP (options A and C):

- Define the CSP port and message for "downlink frame" and "uplink frame" in
  `shared/include/bac/`.
- Add a `Roci` transport component on the SBC that presents the
  `Drv::ByteStreamDriverModel` interface upward and CSP downward, so `ComStub`
  is unchanged.
- Radio node firmware: accept frames on the downlink port, key the transmitter,
  push received frames to the SBC, own the beacon.
- Ground: a `fprime-gds` communications adapter fed by the receiving station.

Phase 3, flight configuration:

- Beacon independent of the SBC, from the radio node.
- `RF_EN` sequencing and the launch provider inhibits.
- Antenna deployment and its interlocks.
- Licensing, IARU coordination, Anatel filing.

## 11. Open Questions

These are the questions this note exists to get answered. Comments and
decisions belong on the tracking issue,
[#138](https://codeberg.org/buildacubesat-project/bac-software/issues/138).

1. Amateur service or ISM. This decides everything else and is not reversible
   late, because IARU coordination has lead time.
2. Buy or build the radio. SatNOGS COMMS, a commercial transceiver, or our own
   board.
3. Does the radio live on the bacBus as a node, or on the SBC carrier.
4. Do we keep the CBOR pipeline described in BAC-FSW-SDD-001 6.3.2, or retire
   it in favour of CCSDS end to end.
5. What is the beacon: content, cadence, and whether it must work with the SBC
   powered off.
6. Which ground stations do we count on for the first six months, and does that
   include the SatNOGS network.
7. What is the acceptable per pass data budget for imagery, given that it
   competes with housekeeping.
8. `RF_EN` authority. #138 decision 5 gives the RF inhibit to the EPS, while
   BAC-SBC-SDD-001 section 2.2 (`OBC → all`) and BAC-FSW-SDD-001 section 2.3
   still describe it otherwise. Each document is corrected in its own branch.

## Appendix A, References

Project documents:

- BAC-SBC-SDD-001, SBC Software Design Description.
- BAC-FSW-SDD-001, small node Software Design Description, section 6.3 for the
  existing RF encoding proposal.
- bacBus v4r2 pinout, `bac-hardware/bacbus`.
- Issue #39, command authentication for amateur radio uplinks.
- Issue #138, RFC on how the CubeSat talks to the ground, where the decisions
  are recorded.

External:

- F Prime CCSDS components: `Svc::Ccsds::TmFramer`, `AosFramer`, `TcDeframer`,
  `SpacePacketFramer`, `SpacePacketDeframer`, documented at
  <https://fprime.jpl.nasa.gov/latest/Svc/Ccsds/>.
- F Prime communications adapter and byte stream driver model:
  <https://fprime.jpl.nasa.gov/devel/Svc/Subtopologies/ComCcsds/docs/sdd/>.
- fprime-gds communication plugins:
  <https://fprime.jpl.nasa.gov/devel/docs/reference/gds-plugins/communications/>.
- F Prime flight heritage, ASTERIA and Ingenuity:
  <https://www.jpl.nasa.gov/news/meet-the-open-source-software-powering-nasas-ingenuity-mars-helicopter/>.
- Iris V2 deep space transponder:
  <https://www.jpl.nasa.gov/missions/iris-v2-cubesat-deep-space-transponder>.
- SatNOGS COMMS:
  <https://librespacefoundation.gitlab.io/satnogs-comms/satnogs-comms-software-mcu/>
  and the FOSDEM 2025 presentation.
- ITU Radio Regulations, Article 25, No. 25.2A, encrypted control signals in the
  amateur satellite service.
- BAC link budget tool, v0.6.0: <https://bac.page/link-budget-tool>.

## Appendix B, Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1.0 | 2026-08-31 | Gui (community) | Initial draft. Current state, F Prime and mission practice, regulatory and link constraints, four options with a recommendation, frame format and data volume consequences, phased implementation plan, open questions. |
