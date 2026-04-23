# Build a CubeSat – Software Onboarding Concept (v2)

**Purpose of this document:** Rough structure for the software-specific onboarding, to be discussed with the group before writing the actual content. This will live in `bac-software` as `docs/onboarding.md`, linked from the repo README. It assumes the reader has already seen the general project onboarding in `bac-docs`.

**How this relates to other docs:**
- **README** answers: what's in this repo and how do I build it
- **CONTRIBUTING.md** answers: how do I submit code (fork, branch, PR, commit conventions)
- **This onboarding guide** answers: what is this project, where do I fit, and what should I work on

Minimal overlap between the three. README links here with "New here? Start with the [onboarding guide](docs/onboarding.md)."

---

## Proposed Structure


### 1. Overview – What the Software Does

Brief recap for people who jumped straight here without reading the general onboarding. One paragraph max.

- The BAC CubeSat is a multi-node system: MCU nodes (Zephyr RTOS on STM32F405) and an SBC (NASA F Prime on Yocto Linux on Raspberry Pi CM5), connected via CAN bus using a hybrid CSP + SpaceCAN implementation (CSP transport + SpaceCAN-derived services)
- The software repo covers all of it: MCU firmware, SBC flight software, shared protocol definitions, ground segment (planned), and dev tooling
- Link back to the general onboarding for the full architecture overview


### 2. Repository Layout

Walk through the repo structure so people know where to find things. The README already has a good tree – this section expands on it with "what would I touch if I wanted to do X" guidance.

- `flight-segment/` – MCU firmware (Zephyr RTOS)
  - `app/` – application source, Kconfig, overlay configs for different test modes (T1–T6)
  - `boards/` – custom Zephyr board definitions (EPS, MCU carriers, WeAct/Sparkfun dev boards)
  - `docs/` – engineering documents (architecture, trade studies, test procedures, QA guide)
  - `renode/` – MCU simulation environment (Renode + Robot Framework test harness)
  - `west.yml` – West manifest (Zephyr, libcsp, HALs)
- `sbc/` – SBC software (F Prime on Yocto)
  - `fprime/` – F Prime project root, BacSbc deployment (CspBridge, HkCollector, CamCapture components)
  - `yocto/` – Yocto BSP layer (`meta-bac`) for the CM5 carrier board
  - `docs/` – SBC-specific docs (design description, platform trade study)
- `shared/` – shared headers (CSP port numbers, node IDs, message structs) used by both MCU and SBC builds
- `ground-segment/` – reserved for future ground station software
- `scripts/` – dev tools (pre-commit hooks, linters, setup scripts)
- `utilities/` – non-flight helpers (KiCad exporters, etc.)
- `CONTRIBUTING.md` – contribution workflow and branch policy

**Why it's a monorepo:** MCU and SBC firmware share protocol definitions in `shared/`. A single repo keeps both sides in sync – protocol changes land in one commit, one PR.


### 3. Choose Your Path

Not everyone will work on the same part of the codebase. This section helps people find the right entry point based on their skills and interests.

#### 3.1 MCU Firmware (Zephyr / C)

**What it is:** Embedded firmware running on STM32F405 MCU nodes. Handles sensor drivers, radio control, GNSS, CAN communication, housekeeping, and heartbeat.

**Good fit if you:** Have embedded C experience, are interested in RTOS development, want to learn Zephyr, or have worked with CAN/I2C/SPI peripherals before. Also a good entry point if you want to write Zephyr board definitions or sensor drivers.

**MCU flexibility:** The MCU carrier boards use the SparkFun MicroMod form factor, so you can swap processor boards to experiment with different MCUs. The STM32F405 is the primary target (used on the EPS and available as a MicroMod processor board), but the project aims to support: Teensy, RP2040, STM32WB5MMG, ESP32, and nRF52840. Zephyr's broad hardware support makes this practical.

**Key docs:**
- BAC-FSW-SDD-001 – flight software architecture
- BAC-FSW-TP-001 – CSP over CAN test procedure
- BAC-FSW-QA-001 – code quality and static analysis guide

**Where to start:** Check the Codeberg Project board for current MCU-related tickets, or look for issues labeled `good first issue` or `contribution welcome`.

#### 3.2 SBC Software (F Prime / C++ / Python)

**What it is:** Flight software running on the Raspberry Pi CM5 under Yocto Linux. Uses NASA F Prime (v4.x) component framework. Handles mission scheduling, payload operations (cameras), telemetry aggregation, command dispatch, time distribution, and FDIR coordination.

**Good fit if you:** Have C++ experience, are interested in flight software frameworks, want to learn F Prime, or have Linux systems programming background. Also relevant if you're interested in Yocto image building.

**Key docs:**
- BAC-SBC-SDD-001 – SBC software design description
- BAC-SBC-TN-001 – SBC platform trade study (why F Prime, why Yocto)

**Where to start:** Check the Codeberg Project board for SBC-related tickets.

#### 3.3 Ground Segment (Python / YAMCS)

**What it is:** Ground station software for telecommand uplink and telemetry reception. fprime-gds serves as a lightweight development tool. YAMCS is the target for mission operations – the F Prime deployment already uses CCSDS components on the downlink side, so YAMCS integration is a natural fit.

**Good fit if you:** Have Python experience, are interested in mission operations, or have worked with CCSDS/telemetry systems.

**Where to start:** This is a greenfield area with significant design freedom. If you're interested, open an issue or raise it in the weekly call.

#### 3.4 Simulation (Renode / Robot Framework)

**What it is:** Hardware-in-the-loop simulation of the MCU nodes using Renode, with automated test validation via Robot Framework. A way to contribute to firmware testing without owning physical hardware.

**Good fit if you:** Are interested in simulation, test automation, or want to contribute to firmware testing.

**Where to start:** See `flight-segment/renode/README.md` for setup, current status, and known issues.

#### 3.5 DevOps / CI (Forgejo Actions)

**What it is:** Continuous integration pipeline running on Codeberg via Forgejo Actions on a self-hosted runner.

**Good fit if you:** Have CI/CD experience, want to help maintain build infrastructure, or are interested in setting up additional self-hosted runners.

**Where to start:** See issue #18 and PR #30 for context on the current setup. The CI runs the same checks as the pre-commit hooks – if your code passes locally, it will pass CI.

#### 3.6 Documentation

**What it is:** Engineering documents, trade studies, test procedures, and this onboarding guide.

**Good fit if you:** Have technical writing skills, or want to contribute by improving docs as you learn the system. Often the best way to start – reading and improving docs forces you to understand the architecture.


### 4. Setting Up Your Development Environment

High-level summary of what you need. For detailed installation steps, follow the references – they're maintained alongside the tools and will stay current.

#### 4.1 Common Setup (everyone)

- Clone the repo (fork-based workflow, see CONTRIBUTING.md)
- Install pre-commit hooks: `pip install --user pre-commit` then `./scripts/setup-hooks.sh`
- Install cppcheck, clang-tidy, clang-format
- Full details: BAC-FSW-QA-001, Section 6

#### 4.2 MCU Firmware Setup

- Zephyr SDK (0.17.x), west, ARM GCC toolchain
- Initialize west workspace with the provided script: `./scripts/setup-workspace.sh`
- Test build: `west build -b micromod_stm32f405 flight-segment/app -- -DOVERLAY_CONFIG=node_a.conf`
- Full details: `flight-segment/README.md`

#### 4.3 SBC Setup (F Prime)

- F Prime toolchain (CMake, Python 3.x, fprime-tools)
- Build: `fprime-util generate && fprime-util build`
- Ground station: `fprime-gds`
- Yocto (optional, for building Linux images): see `sbc/yocto/meta-bac/`
- Full details: `sbc/README.md`

#### 4.4 Simulation Setup (optional)

- Renode >= 1.15, Robot Framework 6.1
- Full details: `flight-segment/renode/README.md`


### 5. Building and Testing

#### 5.1 Build System Overview

- MCU firmware: West + CMake. Six test modes (T1–T6) controlled via Kconfig overlays.
- SBC: CMake via fprime-util. Yocto for the Linux image.
- Both build systems are independent – West only touches `flight-segment/`, F Prime only touches `sbc/`.

#### 5.2 Test Modes (MCU)

The six test modes exercise increasingly complex protocol behavior:

- T1: Raw CAN TX/RX (no CSP)
- T2: CSP Ping
- T3: Heartbeat (2 Hz / 10 min)
- T4: Fragmented housekeeping (64-byte, CSP CFP)
- T5: Bus error recovery
- T6: CAN pair failover

Each mode has its own Kconfig overlay. Details in BAC-FSW-TP-001.

#### 5.3 CI Pipeline

All PRs are checked automatically via Forgejo Actions on a self-hosted runner. The CI runs the same checks as the pre-commit hooks:

- **Stage 1 – Build:** `west build` for both boards across all test modes, GCC warnings as errors
- **Stage 2 – Static Analysis:** cppcheck (MISRA addon), clang-format, nesting depth check

If your code passes locally with pre-commit hooks, it will pass CI.

Future stages (CodeChecker, GCC -fanalyzer) are tracked on the Project board. Coverity Scan (Stage 5) is already in place as a periodic job.


### 6. Code Quality Standards

Brief summary – see BAC-FSW-QA-001 for full details, tool versions, and configuration.

- **MISRA-C:2012** (Zephyr's 147-rule subset) – enforced via cppcheck
- **CERT-C** secure coding – enforced via clang-tidy
- **JPL D-60411 Rule 14** – nesting depth ≤ 4 levels, enforced via `check-nesting.py`
- **JPL Power of 10** – design rules enforced via compiler flags and code review
- **Zephyr coding style** (Linux kernel style) – enforced via clang-format
- **Commit hygiene** – atomic commits, descriptive messages, no mixing unrelated changes in a single PR

Applies to application code under `flight-segment/app/` and `flight-segment/boards/`. Third-party code (Zephyr, libcsp, modules) is excluded.


### 7. Development Workflow

Recap of CONTRIBUTING.md with practical guidance.

- Fork the repo on Codeberg
- Create a feature branch: `feature/short-description`, `fix/...`, `docs/...`
- Commit regularly with meaningful messages
- Open a PR against `main` – describe what, why, and any architectural decisions
- CI runs automatically
- PR is reviewed (async on Codeberg, or in the weekly call if needed)
- Merge

**What makes a good first PR:**
- Fix a typo or improve docs
- Add or improve a sensor driver
- Write a Zephyr board definition for a new MicroMod processor board
- Pick up an issue labeled `good first issue` or `contribution welcome`


### 8. Key Architecture Decisions

Quick reference for decisions already made, so contributors don't relitigate them. Each links to the relevant document for full rationale.

| Decision | Choice | Reference |
|----------|--------|-----------|
| Communication protocol | Hybrid CSP transport + SpaceCAN services | BAC-FSW-TN-001 |
| SBC platform | NASA F Prime on Yocto Linux | BAC-SBC-TN-001 |
| Inter-node bus | CAN only via bacBus v4r1; I2C/SPI local-only | BAC-FSW-SDD-001 |
| MCU RTOS | Zephyr | BAC-FSW-SDD-001 |
| Dev Kit v1 MCU stack | Zephyr + libCSP (F Prime on MCU is a future evaluation path) | Issue discussion |
| Coding standards | MISRA-C:2012 + CERT-C + JPL Power of 10 | BAC-FSW-QA-001 |
| TT&C standard | CCSDS (F Prime deployment uses CCSDS components) | BAC-SBC-SDD-001 |
| Ground station (dev) | fprime-gds | — |
| Ground station (ops) | YAMCS (CCSDS-native) | — |


### 9. Roadmap

For the current development milestones and priorities, check the Codeberg Project board: [link]

The flight software milestones from BAC-FSW-SDD-001 provide the high-level path:

- **M1:** First CAN message between two nodes ✓
- **M2:** Four-node vCAN system (heartbeat, time sync, housekeeping)
- **M3:** End-to-end TC/TM with ground simulation

**Dev Kit v1 goal:** Ship with firmware that demonstrates the full node lifecycle on real hardware – boot, join the CAN bus, report housekeeping with real sensor data, accept commands from the SBC, and execute them.

**On the horizon:**
- SatNOGS-COMMS respin for flight-grade UHF 433 MHz TT&C (and SatNOGS network integration), with S-Band for payload data downlink. LoRa and LTE remain available for ground-based experimentation and educational use via SparkFun MicroMod function boards.
- F Prime on MCU evaluation using the modular MCU carrier setup to test different STM32 variants
- YAMCS integration for mission operations


### 10. Useful Links and References

**Project:**
- Codeberg org: https://codeberg.org/buildacubesat-project
- Codeberg Project board: [link]
- Discord: [invite link]
- YouTube: https://youtube.com/@buildacubesat
- CubeSat Resources: https://cubesat-resources.space

**Documentation in this repo:**
- BAC-FSW-SDD-001 – Flight Software Architecture
- BAC-FSW-TN-001 – Communication Protocol Trade Study
- BAC-FSW-TP-001 – CSP over CAN PoC Test Procedure
- BAC-FSW-QA-001 – Code Quality and Static Analysis Guide
- BAC-SBC-SDD-001 – SBC Software Design Description
- BAC-SBC-TN-001 – SBC Platform Trade Study
- CONTRIBUTING.md – Contribution workflow

**External:**
- Zephyr Project: https://docs.zephyrproject.org
- NASA F Prime: https://fprime.jpl.nasa.gov
- libcsp: https://github.com/libcsp/libcsp
- SpaceCAN standard: https://librecube.gitlab.io/standards/spacecan/
- YAMCS: https://yamcs.org
- Renode: https://renode.io
- SatNOGS: https://satnogs.org

---

## Discussion Points

1. **Roadmap granularity** – should the onboarding have its own roadmap section, or just point to the Codeberg Project board entirely? Current approach is a hybrid: high-level milestones (M1–M3) in the doc, detailed tickets on the board. Does that work?

2. **"Choose Your Path" completeness** – are there other entry points we're missing? RF/comms development? Testing/QA?

3. **Label conventions** – the current Codeberg labels include `good first issue` and `contribution welcome`. Should we establish any additional conventions (e.g. domain labels like `mcu`, `sbc`, `ground`, `docs`)?