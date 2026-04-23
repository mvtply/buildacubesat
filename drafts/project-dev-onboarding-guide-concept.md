# Build a CubeSat – Onboarding Guide Concept

**Purpose of this document:** Rough structure for the general project onboarding, to be discussed with the group before writing the actual content. This covers the proposed MkDocs site in `bac-docs`. Domain-specific onboarding (software, hardware, structure) will live in their respective repos and is out of scope here.

**Target audience for the onboarding guide:** Anyone who wants to contribute to or build with Build a CubeSat – regardless of background or skill level. This includes makers, students (secondary and university), educators, hobbyists, engineers, and small teams.

---

## Proposed Site Structure (MkDocs, bac-docs repo)
Space is for All of Us

### 1. Welcome

- The hook: a short, punchy mission statement that communicates the core idea: Space hardware should be accessible to anyone willing to learn
- What the project is in one paragraph: an open source, modular CubeSat bus architecture, designed to make satellite building affordable and approachable. The goal is a platform you can actually fly – on high-altitude balloons, suborbital rockets, and eventually in orbit.
- Who it's for: individuals, student groups, schools, universities, SMBs, maker spaces
- What you can do with it: build your own satellite bus, fly payloads on HAB or suborbital missions, contribute to a platform that's heading toward orbital qualification, learn satellite engineering by working on real hardware
- Brief note on project status: active development, first suborbital test flight completed in 2025, dev kits shipping June 2026, long-term roadmap to orbit no later than 2035 (and probably a bit earlier)
- Link to YouTube channel and website for visual context


### 2. What is a CubeSat?

- The basics: standardized small satellite form factor, 1U = 10 cm x 10 cm x 10 cm (roughly the size of a Rubik's cube)
- Form factors covered by Build a CubeSat: 1U, 1.5U, 2U, 3U, 4U. 6U in the future.
- Why CubeSats? Standardized dimensions reduce design complexity, enable rideshare launches, and make components more affordable
- Reference to CDS Rev. 14.1 as the standard the project aligns with.
- Brief context on what CubeSats are used for: earth observation, communications, scientific experiments, technology demonstrations, education
- Quick comparison: what a CubeSat costs commercially vs. what Build a CubeSat aims for (the 5x cost reduction target)
- Link to [cubesat-resources.space](https://cubesat-resources.space) – a community-driven collection of learning resources about CubeSats. Good starting point for anyone new to the field.

> **Note:** Some visuals might be good here for newcomers. Maybe a BAC prototype and other open source CubeSats.


### 3. Project Philosophy & Design Principles

- **Open source everything:** Hardware (KiCad, CERN OHL-S 2.0), structure (Fusion 360, port to FreeCAD planned), software (MIT license), documentation (CC BY-SA 4.0). Project files, schematics, manufacturing files (Gerbers, BOMs, pick-and-place) – all published.
- **The goal is space-worthy hardware:** This is not a simulation or a teaching mockup. Every design decision targets a platform that can be qualified and flown. The affordability and openness make it viable for education and experimentation, but the engineering is aimed at real missions.
- **Low barrier to entry:** Designed so you can start experimenting with minimal cost. Structural parts can be FDM-printed for prototyping, machined from aluminum and anodized for qualification/flight. Regular fasteners work for dev, vibration-resistant ones for flight. Etc.
- **Modular architecture:** The bacBus – a custom M.2 Key-M interconnect – serves as the bus between all subsystem boards. Boards can be swapped, upgraded, or replaced independently. The bus scales across form factors (1U–4U).
- **Progressive fidelity:** The same design works at different maturity levels – from a 3D-printed desk prototype to a flight-qualified satellite. You don't have to start over when you move from experimentation to a real mission.
- **CDS 14.1 as baseline:** The project aligns with the CubeSat Design Specification Rev. 14.1 as a sensible engineering baseline. In practice, different launch providers and launch brokers will have their own specific requirements on top of or diverging from the CDS. CDS compliance gives the platform a solid starting point that covers the majority of common requirements.


### 4. Architecture Overview

This section gives a high-level map of the system so contributors understand where the pieces fit – even if they'll only work on one part. The focus is on the operational architecture: how the satellite works as a system, what software runs where, and how the nodes communicate. Detailed component-level information (sensors, ICs, pin assignments) lives in the domain-specific docs in each repo.


#### 4.1 The Dev Kit and the BAC Architecture

The upcoming Dev Kit v1 is an early implementation of the BAC bus architecture. Its purpose is to enable rapid development at reasonable cost – not to be the final product. Over time, it will be superseded by newer revisions, as well as an Edu Kit (for classroom use) and eventually a Flight Kit (for qualification and launch).

The Dev Kit is a 2U CubeSat with four processing nodes, connected via CAN bus through the bacBus interconnect. It serves as the example architecture throughout this guide:

- **SBC (Raspberry Pi CM5)** – the central command authority. Runs NASA F Prime (v4.x) on a minimal Yocto Linux image. Handles mission scheduling, payload operations (dual cameras), telemetry aggregation, ground link management, and time distribution. The CM5 is the Dev Kit choice; the flight SBC is TBD.
- **MCU-1 and MCU-2 (STM32F405 or other)** – run Zephyr RTOS. Handle sensors, radio links, and peripherals. See "MCU Flexibility" below.
- **EPS (STM32F405)** – runs Zephyr RTOS. Manages power distribution, battery charging (MPPT), power rail switching, and autonomous safety functions. The EPS MCU is not yet on the current board revision – an STM32-based controller is in development.

**MCU Flexibility:** The MCU carrier boards in the Dev Kit use the SparkFun MicroMod form factor. This means you can swap processor boards and function boards to try out different MCUs and peripherals. The habSat-25.1 test flight used STM32F405 processors with LoRa, GPS, and LTE function boards – but that's just one example configuration. The project aims to support all currently available MicroMod processor boards, including Teensy, RP2040, STM32F405, STM32WB5MMG, ESP32, and nRF52840. Zephyr's broad hardware support makes this practical. Contributors can also develop their own MicroMod-compatible function boards for custom applications.


#### 4.2 Communication

**Inter-node bus:** All inter-node communication runs over CAN bus via the bacBus M.2 Key-M interconnect (pinout v4r1). The protocol stack is a hybrid of CSP (CubeSat Space Protocol) for transport and SpaceCAN for service-layer conventions (heartbeat, time sync, housekeeping). CAN is the only inter-node bus – I2C and SPI are local-only (on-board sensors on each carrier board).

**RF and ground links:** The Dev Kit supports LoRa (868 MHz UHF) and LTE (Blues Wireless Notecard) as communication options (as these are available as MicroMod Function Boards from Sparkfun). Looking ahead, the plan is to develop a UHF 433 MHz TT&C radio based on a respin of the SatNOGS-COMMS design, which would also enable integration with the SatNOGS ground station network. S-Band for payload data downlink is under consideration. The option to use direct-to-device (D2D) constellations such as Starlink Direct to Cell, Amazon Project LEO, or OneWeb is also being explored.

**Telemetry and commanding (TT&C):** Telemetry encoding follows CCSDS standards, with CBOR for compact data representation. For ground station software, fprime-gds is available as a lightweight development tool using F Prime's native protocol, while the project is targeting YAMCS as the full mission control system – YAMCS is built around CCSDS and is better suited for actual mission operations.


#### 4.3 Software Stack

| Layer | MCU Nodes (Dev Kit v1) | SBC (CM5) |
|-------|------------------------|-----------|
| Application | Sensor drivers, radio control, GNSS | Mission scheduling, payload, C&DH |
| Framework | — | NASA F Prime v4.x |
| Services | Heartbeat, HK, time sync, FDIR | Heartbeat, HK collection, TC/TM, mode mgmt |
| Communication | CSP + SpaceCAN over CAN | CSP + SpaceCAN over CAN (via MCP251863 SPI-to-CAN) |
| OS | Zephyr RTOS | Yocto Linux (minimal image) |
| Build system | West + CMake | CMake (F Prime) + Yocto (image) |

The MCU firmware and SBC software live in a single monorepo (`bac-software`) because they share protocol definitions (CSP port numbers, node IDs, message structures). This keeps both sides in sync and allows protocol changes to land in a single commit.

**F Prime on MCU – future exploration:** For Dev Kit v1, the MCU nodes run Zephyr + libCSP without F Prime. The SBC is the only node running the F Prime framework. However, bringing F Prime to the MCU side is an open evaluation path for future iterations. Running F Prime across all nodes would unify the component model, command/telemetry pipeline, and ground tooling across the entire spacecraft. The main blockers today are CAN driver support in fprime-zephyr and the resource footprint on STM32F405 (1 MB flash, 192 KB RAM). The Dev Kit's modular MCU carrier setup – where processor boards can be swapped without respinning the carrier – makes it practical to test different STM32 variants against these constraints. This is one of the intended use cases for Dev Kit v1, and parts of this exploration (build validation, footprint measurements, CAN driver work) could be carried out as community-driven efforts.


#### 4.4 Operating Modes

The satellite moves through a defined set of operating modes. The SBC manages transitions; the EPS can autonomously force SAFE or LOW_POWER when power conditions require it.

BOOT → SAFE → DETUMBLE → COMMISSIONING → NOMINAL

From NOMINAL, the system can enter PAYLOAD (active imaging/data collection), GROUND_CONTACT (active uplink/downlink session), or LOW_POWER (battery conservation) and return to NOMINAL when complete.

Full mode definitions and the state machine are documented in BAC-FSW-SDD-001 in the software repo.


#### 4.5 Ground Segment

Ground station software handles telecommand uplink and telemetry reception. During development, fprime-gds provides a quick way to interact with the SBC. For mission operations, the project is working toward YAMCS integration using CCSDS packet standards. The ground segment is not yet implemented but is architected for.

> **After this section:** Link to domain-specific onboarding guides in each repo (bac-hardware, bac-software, bac-structure) for readers who want to go deeper into a specific area.

> **Visual assets needed for this section:**
> - High-level block diagram showing the four nodes, CAN bus, and RF links to ground (Mermaid or SVG)
> - A simplified CONOPS diagram showing the mission phases
> - The software repo already has good Mermaid diagrams (in BAC-FSW-SDD-001) that could be adapted


### 5. Repositories & Project Organization

- Overview of the Codeberg organization: `buildacubesat-project`
- The four repos and what lives where:
  - `bac-hardware` – KiCad projects, schematics, PCB layouts, BOMs, datasheets, manufacturing files (Gerbers, pick-and-place, etc.). Licensed under CERN OHL-S 2.0 (switch imminent).
  - `bac-software` – flight firmware (Zephyr on MCUs), SBC software (F Prime on Yocto), ground segment (planned), shared protocol definitions, dev tools. Monorepo – MCU and SBC code live together because they share protocol headers. Licensed under MIT.
  - `bac-structure` – CAD files (Fusion 360, FreeCAD when available), STP/STL exports, manufacturing notes, fastener specs, adhesive recommendations. Licensed under CERN OHL-S 2.0 (switch when FreeCAD projects are available).
  - `bac-docs` – this documentation site, plus YouTube-related artifacts, roadmaps, general project docs. Licensed under CC BY-SA 4.0.
- Branching and contribution model: fork-based workflow, feature branches, all changes via Pull Requests (see CONTRIBUTING.md in each repo)
- Issue tracker conventions (labels, how to pick up an issue)
- Codeberg Projects (Kanban boards) for tracking flight software development milestones
- A brief "Getting started with Codeberg" section or link to Codeberg's own docs
- Note on what the licensing means in practice: software can be used freely with attribution. Hardware derivatives must remain open under the same license. Documentation is share-alike.


### 6. Where to Contribute

This section bridges the gap between "here's how the project is organized" and "here's how to get started." It describes the three main domains and what kind of work happens in each.

- **Hardware** – circuit board design in KiCad: schematics, PCB layout, BOM management, manufacturing file preparation. Good fit for people with electronics, EE, or PCB design experience – or anyone who wants to learn. The hardware domain also includes component selection, power budgeting, and sensor integration. Work happens in `bac-hardware`.

- **Software** – flight firmware on MCUs (C, Zephyr), SBC flight software (C++, F Prime on Yocto Linux), ground segment software, and dev tooling. Ranges from low-level embedded work (CAN drivers, sensor drivers) to application-level components (telemetry aggregation, mission scheduling) to ground tools (YAMCS integration). Good fit for embedded developers, systems programmers, or anyone comfortable with C/C++ and wanting to learn spacecraft software. Work happens in `bac-software`.

- **Structure** – mechanical design of the CubeSat frame, rails, panels, solar panel mounts, and fastener selection. Currently in Fusion 360 with a FreeCAD port planned. Good fit for people with CAD and mechanical engineering experience. Includes manufacturing considerations (FDM printing for prototypes, CNC machining for flight), thermal analysis, and CDS compliance verification. Work happens in `bac-structure`.

Documentation and general project work (this onboarding guide, YouTube content, cubesat-resources.space) also need contributors and live in `bac-docs`.


### 7. How to Get Started

This is the "what do I do now?" section. Should be concrete and actionable.

- **I just want to learn** – watch the YouTube series, browse cubesat-resources.space, read the docs, join Discord. Add link to register interest in a structured course.
- **I want to build something** – get a dev kit (when available) or source the components yourself using the published BOMs and manufacturing files. Print the structure. Flash the firmware. Start collecting data.
- **I want to contribute to the project** – pick a domain (hardware, software, structure, docs), check the issue tracker and Codeberg Project board, join the Discord and say hello
- **I'm an educator** – info on how the kit can be used in classrooms (edu kits planned, course material in development starting 2027)
- Links to domain-specific onboarding guides (once they exist in the respective repos)


### 8. Tools & Prerequisites

What you'll need depending on what you want to do. Organized by domain, but kept brief – detailed setup lives in each repo's onboarding.

- **General:** Git, a Codeberg account, Discord
- **Hardware development:** KiCad 9+, basic understanding of electronics and PCB design. See #faq in Discord for pointers.
- **Structural design:** Fusion 360 or FreeCAD, access to a 3D printer (FDM is fine for prototyping)
- **Software – MCU firmware:** West (Zephyr build tool), CMake, ARM GCC toolchain, cppcheck, clang-tidy, clang-format. See BAC-FSW-QA-001 for full setup.
- **Software – SBC (F Prime):** CMake, Python 3.x, F Prime toolchain, fprime-gds. Yocto (if building Linux images). See BAC-SBC-SDD-001 for details.
- **Software – general:** pre-commit hooks (`./scripts/setup-hooks.sh`), familiarity with C (MCU side) and C++/Python (F Prime/GDS side)
- **Documentation:** MkDocs (Material theme), Markdown


### 9. Community & Communication

#### 9.1 Communication Channels

- **Discord** – primary real-time communication, link to join.
- **Weekly flight software call on the Discord** – regular sync point for open questions, design discussions, PR reviews.
- **Codeberg issues** – for bugs, feature requests, design discussions
- **Codeberg Projects** – Kanban board for tracking development milestones
- **YouTube** – development updates, build logs, tutorials
- **Newsletter** – ~quarterly updates after Dev Kit Launch (signup on buildacubesat.space)

#### 9.2 Governance

Build a CubeSat is a project-lead-driven open source project. The project lead (Manuel) makes final design decisions on hardware and structure, informed by community input and lessons from development and testing. On the software side, the decision process is still taking shape as the team grows – currently, architectural direction is developed collaboratively between the core contributors and the project lead, with major decisions discussed openly in issues, PRs, and the weekly call.

The goal is to make the decision-making process more transparent and inclusive over time. If you want to influence the direction of the project, the best way in is to participate in discussions, contribute work, and show up.

> **Future consideration:** As the contributor base grows, formalizing domain maintainer roles (hardware, software, structure) with review authority in their area could help scale the project without bottlenecking on one person.

#### 9.3 Code of Conduct

- Adapt the existing Discord code of conduct for the project-wide docs.


### 10. Roadmap & Milestones

This section provides the mission-level view of where the project is heading. Domain-specific roadmaps with more granular milestones will live in their respective repos (bac-hardware, bac-software, bac-structure).

**Project milestones:**

- 2025: First suborbital test flight (SN1, HAB) ✓
- 2026: Dev kits ship Q2/Q3, edu kit work begins
- 2027: Qualification hardware work begins, first suborbital test above 100 km
- NET 2029: Demo mission design begins
- NET 2032: 1.5U flight model qualification complete
- NLT 2035: First demo mission in LEO

**Current flight software milestones** (from BAC-FSW-SDD-001):

- M1: First CAN message between two nodes ✓
- M2: Four-node vCAN system (heartbeat, time sync, housekeeping)
- M3: End-to-end TC/TM with ground simulation

How contributors can align their work with the roadmap – check the Codeberg Project boards and the issue trackers in each repo for current priorities.


### 11. Glossary

CubeSat-specific terms that newcomers will encounter. One-line definitions, not encyclopedic.

- ADCS, bacBus, C&DH, CAN, CBOR, CDS, CONOPS, COTS, CSP, EPS, F Prime, FDIR, FlatSat, GNSS, HAB, HK, LEO, MCU, OBC, P-POD/deployer, SBC, SpaceCAN, SSO, TC, TM, U (unit), Yocto, Zephyr, etc.

---

## Discussion Points for the Group

1. **Mission statement wording** – needs to be crisp. Current candidates: "Space is for everyone" / "Space is for all of us." Should we settle on one canonical version?

2. **Architecture diagrams** – these will need a lot of finessing. The software repo already has good Mermaid diagrams we could adapt.

3. **Contributor workflow** – CONTRIBUTING.md exists in bac-software. Should a similar file exist in each repo? Do we need to formalize the review process a bit?

4. **Code of conduct** – adapt the existing Discord one for the project-wide docs, or write something new?