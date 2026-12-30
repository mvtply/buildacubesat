# Build a CubeSat – Software

[![Coverity Scan](https://scan.coverity.com/projects/33005/badge.svg)](https://scan.coverity.com/projects/buildacubesat)

Software, firmware, and development tooling for the Build a CubeSat (BAC) project.

This repository contains **Rocinante** (**Roci** for short), the BAC flight
software stack: the MCU node firmware, the SBC flight software, and the shared
inter-node protocol that ties them together, plus the development tooling used
to build and test it all.

Subscribe to the [YouTube channel](https://www.youtube.com/@buildacubesat) for regular updates and [join the Discord](https://discord.gg/yeusgM75ys) for current discussions in the `#flight-software` and `#ground-segment` channels.


## Repository Structure

This is a monorepo containing all spacecraft software, organized around the
node classes of the BAC architecture. Each top-level directory is a node
class (or the glue between them), so the mental model from the videos carries
straight over to the code. Each node class has its own build system:
West/Zephyr for the small nodes, CMake/F Prime plus Yocto for the large node.

```
bac-software/
├── small-node/          MCU firmware – Zephyr RTOS on STM32F405
│   ├── app/             Application source (EPS node, CSP + CAN)
│   ├── boards/          Custom board definitions (BAC EPS, BAC MicroMod, SparkFun MicroMod)
│   ├── docs/            System-level engineering documents
│   ├── renode/          Renode simulation of the MCU nodes
│   ├── tests/           Host unit tests on native_sim
│   ├── west.yml         West manifest (Zephyr, libcsp, HALs)
│   └── zephyr/          Zephyr module glue
│
├── large-node/          SBC software – NASA F Prime on Yocto Linux (CM5)
│   ├── fprime/          F Prime project root
│   │   ├── lib/fprime/  NASA F Prime v4.1.1-94 (submodule)
│   │   └── BacSbc/      Deployment (CspBridge, HkCollector, CamCapture)
│   ├── yocto/           Yocto BSP layer for CM5 carrier board
│   │   └── meta-bac/    Machine config, kernel config, recipes
│   └── docs/            SBC-specific documentation
│
├── shared/              The inter-node contract (MCU ↔ SBC)
│   └── include/bac/     CSP port numbers, node IDs, message structs
│
├── ground/              Ground segment: fprime-gds for the BacSbc deployment
│   └── gds/             Container setup for the GDS
│
├── scripts/             Development tools (hooks, linters)
├── sim/                 Mission simulation of the 2U: orbit, energy and links in Basilisk, the EPS firmware in the loop
├── tests/
│   └── e2e/             End-to-end protocol tests: EPS firmware against the F Prime deployment on virtual CAN
└── CONTRIBUTING.md      Contribution workflow and branch policy
```

### Why This Layout

Rocinante spans the node classes of the BAC architecture. The classes that
exist in code today each map to one top-level directory:

| Node class | Role today | Hardware | OS / framework | Build system | Directory |
|------------|-----------|----------|----------------|--------------|-----------|
| Small node | EPS (more MCU nodes planned) | STM32F405 | Zephyr RTOS, custom app | West + CMake | `small-node/` |
| Medium node | none yet (future class) | TBD | Zephyr + F Prime | TBD | created when real code exists |
| Large node | SBC, the Dev Kit OBC | Raspberry Pi CM5 | Yocto Linux + NASA F Prime | Yocto + CMake | `large-node/` |

Medium nodes (higher-end MCUs running F Prime on Zephyr) are a future
direction; the directory will appear when the first one does.

The CM5 is the OBC of Dev Kit v1. From Dev Kit v2r1, which supersedes v1, the
MCU of the EPS v3r1 has that role by default, and it can optionally be assigned
to another medium node.

The node classes are kept in one repository because:

1. **Shared protocol definitions** – `shared/include/bac/` contains CSP port
   numbers, node addresses, and message structures used by both sides.
   A single source of truth prevents ID drift between MCU and SBC firmware.
2. **Atomic changes** – a protocol change that touches both MCU and SBC lands
   in one commit / one PR, so the two sides never go out of sync.
3. **Independent builds** – West/Zephyr only touches `small-node/` and its
   dependencies; F Prime/Yocto only touches `large-node/`. Neither build system interferes
   with the other.

### [small-node/](small-node/)
MCU firmware running Zephyr RTOS on STM32F405. Communicates over CAN 2.0B
using libcsp (CubeSat Space Protocol). Built with West + CMake. Includes the
custom **EPS Main Board** target (`boards/bac/eps_stm32f405`) and its EPS node
application (CSP address 1): power-rail control with PGOOD-gated power-up,
BQ25306 charger control, NOMINAL/SAFE mode with autonomous FDIR recovery,
telecommands and parameter read, RTC time distribution, housekeeping,
external watchdog kick, and a bench interface (Zephyr shell plus CSP-over-UART)
for operating the board without CAN.

### [large-node/](large-node/)
SBC software running NASA F Prime (v4.1.1-94) on a minimal Yocto Linux image for
the Raspberry Pi CM5 carrier board. Talks to the CAN bus through the
`Roci.CspInterface` transport driver (libcsp over the carrier's two MCP251863
SPI-to-CAN controllers); the `CspBridge` component decodes incoming
housekeeping, heartbeats and alerts, and sends telecommands, time, SYNC and
parameter reads down to the MCU nodes. `HkCollector` reads the carrier's
BNO086 IMU and the CM5's temperature, and `CamCapture` takes stills from the
cameras on its two CSI connectors. Integrated ground station support via
fprime-gds. The systemd image boots standalone on the CM5 from eMMC, updates
over the air via RAUC, and the flight software has unit tests on the native
target. See [large-node/README.md](large-node/README.md).

### [shared/](shared/)
The contract between nodes: CSP port assignments, node ID allocations, and
the wire-format message structures, owned by no single node. Both build
systems include this directory, so a protocol change that touches both sides
lands in one commit and the nodes cannot drift apart.

### [ground/](ground/)
The ground segment as it stands: `fprime-gds` for the `BacSbc` deployment, over
TCP on the lab network. The flight link is tracked in
[BAC-SBC-TN-002](large-node/docs/BAC-SBC-TN-002.md).

### [sim/](sim/)
The 2U in Basilisk with Skyfield for the passes: orbit, free tumble, body panels, battery and UVLO, the
loads of each node under an energy policy, the UHF and S band links to Bern and a thermal estimate, with a
local viewer, and the EPS firmware in Renode driven by the simulated orbit. See [sim/README.md](sim/README.md).

### [CONTRIBUTING.md](CONTRIBUTING.md)
Contribution workflow and branch policy.


## Project Status

The flight software is in active development.

- Communication protocol: CSP over redundant CAN, with a BAC-defined service set (heartbeat, housekeeping, time, telecommands, parameters, SYNC, alerts) on top (see [TN-001](small-node/docs/BAC-FSW-TN-001.md)).
- MCU firmware: the EPS node application is code-complete on the custom EPS Main Board (`eps_stm32f405`) and has run on the v2r3.1 sample boards. Issue #96 tracks the bench validation of the power, safe-mode, RTC and command paths on v2r4, the board of Dev Kit v1.
- SBC software: NASA F Prime on a systemd Yocto image, booting standalone on the Raspberry Pi CM5 (eMMC) with WiFi, a live GDS link, and RAUC over-the-air updates. The MCU uplink and housekeeping paths are implemented and unit-tested. On a v2r1 sample of the CM5 carrier the two CAN controllers exchanged frames with each other, and both camera ports captured with an IMX708. The checks of v2r2, the carrier of Dev Kit v1, are in buildacubesat-project/bac-hardware#137.
- Both together: [tests/e2e](tests/e2e/) runs the EPS firmware in Renode against a native build of the F Prime deployment, on a virtual CAN bus. The run of the two boards on the bench is part of issue #96.
- Releases: the first one, `v1.0.0`, is for Dev Kit v1 on the bench, not for flight. Internal APIs can change in any release. [Versioning](#versioning) says which changes take a new major version.

This repository should not be considered flight-ready.


## Documentation

| Document | Description |
|----------|-------------|
| [BAC-FSW-SDD-001](small-node/docs/BAC-FSW-SDD-001.md) | Flight Software Architecture |
| [BAC-FSW-TN-001](small-node/docs/BAC-FSW-TN-001.md) | Communication Protocol Trade Study |
| [BAC-FSW-TP-001](small-node/docs/BAC-FSW-TP-001.md) | CSP over CAN PoC Test Procedure |
| [BAC-FSW-QA-001](small-node/docs/BAC-FSW-QA-001.md) | Code Quality and Static Analysis Guide |
| [BAC-FSW-TR-001](small-node/docs/BAC-FSW-TR-001.md) | CSP over CAN PoC Test Report (T1-T5) |
| [BAC-FSW-SUM-001](small-node/docs/BAC-FSW-SUM-001.md) | EPS Build, Flash and Bring-up Guide |
| [BAC-FSW-SUM-002](small-node/docs/BAC-FSW-SUM-002.md) | Radio Node Build and Simulation Guide |
| [BAC-SBC-SDD-001](large-node/docs/BAC-SBC-SDD-001.md) | SBC Software Design Description |
| [BAC-SBC-TN-001](large-node/docs/BAC-SBC-TN-001.md) | SBC Software Platform Trade Study |
| [BAC-SBC-SUM-001](large-node/docs/BAC-SBC-SUM-001.md) | SBC Build, Flash and Bring-up Guide |


## Code Quality

The pre-commit hooks run on every commit once `scripts/setup-hooks.sh` has installed them, and the CI runs all of them on every pull request. For the C code of the small nodes they check:

- **Zephyr coding style** (Linux kernel style) via clang-format
- Bugs, style, performance and portability via cppcheck
- **JPL D-60411 Rule 14** nesting depth ≤ 4 levels via `scripts/check-nesting.py`

**MISRA-C:2012** (Zephyr's 147-rule subset), **CERT-C** and the **JPL Power of 10** are the coding standards of the project. The tools for the first two, clang-tidy and the MISRA addon of cppcheck, are in no hook or CI job yet.

See [BAC-FSW-QA-001](small-node/docs/BAC-FSW-QA-001.md) for full details, tool versions, and installation instructions.

Quick setup:

```bash
pip install --user pre-commit
# cppcheck and clang-tidy/clang-format are native tools – install via:
#   Debian/Ubuntu: sudo apt install cppcheck clang-tidy clang-format
#   macOS:         brew install cppcheck llvm
./scripts/setup-hooks.sh
```


## Building the Small-Node Firmware

The small-node firmware uses Zephyr RTOS with the West meta-tool. The
repository does not vendor Zephyr or its HALs; they are pulled on demand into
an in-repo workspace whose contents are excluded from version control.

First-time setup:

```bash
pip install --user west
./scripts/setup-workspace.sh
```

This runs `west init -l small-node` and `west update`, pinning Zephyr and
all modules to the revisions declared in `small-node/west.yml`, and then
`west patch apply`, which adds the patches of `small-node/zephyr/patches.yml`.
The resulting `zephyr/` and `modules/` directories live at the repo root and are
covered by `.gitignore`.

After the workspace is initialized, build a board target with:

```bash
west build -b micromod_stm32f405 small-node/app
```

To re-sync after the manifest or the patches change (e.g. after pulling new
commits that bump Zephyr), rerun the setup script. A build stops with the name
of the patch when one is missing.

The script stops when a newer version of a patch does not apply over the old
one, or when `west update` would overwrite a patched file. Then run
`west patch clean` and the script again. That command drops every uncommitted
change in the modules that `patches.yml` lists, your own changes too. It also
deletes their untracked and ignored files, such as a build folder inside
`zephyr/`. If the list has no patch for Zephyr any more, run
`git -C zephyr checkout .` instead. A patch that was taken off the list stays in
your tree until you run one of the two.


## Development Workflow

- The `main` branch represents the current working baseline.
- All changes are merged via Pull Requests.
- Direct pushes to `main` are disabled.

See [CONTRIBUTING.md](CONTRIBUTING.md) for full workflow details.


## Versioning

This project follows Semantic Versioning ([SemVer 2.0.0](https://semver.org/spec/v2.0.0.html)).
One tag covers the whole repository, so the CM5 image and the MCU firmware of a
release come from the same commit.

Version 1.0.0 is the first release. It is for Dev Kit v1 on the bench. After it,
a change takes a new major version if it breaks the messages in `shared/`,
including their port numbers, node addresses, command IDs and parameter IDs, or
the Kconfig options that configure a node, such as its addresses, intervals and
limits. New messages, ports and options can come in a minor version.

Not covered are the options for tests, bench images and the radio, those for
thread priorities, stacks and queues, the GDS dictionary, the settings on `/data`
of the CM5, and any part that the documents call provisional or experimental.
The release notes say when one of these changes.

A version number does not say that a release is ready for flight. That takes a
validated flight baseline, with at least the criteria of section 10.4 of
[BAC-FSW-SDD-001](small-node/docs/BAC-FSW-SDD-001.md). No release has one yet.


## License

BAC source code, build files and configuration are licensed under the [Apache License 2.0](LICENSE), except for the third-party code noted below and the patch to the Linux kernel in `large-node/yocto/meta-bac/recipes-kernel/linux/files/`, which is `GPL-2.0-or-later` like the file it changes. The repository follows the [REUSE](https://reuse.software) specification: licence and copyright information is recorded in file headers and `REUSE.toml`. The engineering documents – the BAC-FSW-\* documents in `small-node/docs/` and the BAC-SBC-\* documents in `large-node/docs/` – are licensed under [CC BY-SA 4.0](LICENSE-CC-BY-SA-4.0). READMEs that describe the code follow the code.

Copyright (c) 2025–2026 nihil.space GmbH and Build a CubeSat contributors.

The modules fetched into the workspace (Zephyr, the HALs, libcsp, F Prime) keep their own licenses. Hardware, CAD and project documentation live in their own repositories and are licensed there.

The vendored Semtech LR20xx driver in `third-party/semtech/lr20xx` keeps its original [Clear BSD License](third-party/semtech/lr20xx/LICENSE.txt) (`BSD-3-Clause-Clear`). Firmware binaries containing this driver must ship with the Semtech copyright notice, licence conditions and disclaimer in their accompanying documentation or other distribution materials. See [the dependency notes](third-party/semtech/README.md) for the pinned revision and provenance.

The Build a CubeSat and Rocinante names and logos are not covered by these licenses; see the [BAC Trademark Policy](https://github.com/buildacubesat/bac-design/blob/main/guides/bac-trademark-policy.md).

## Disclaimer

This software is experimental and under active development.

It has not been flight-qualified, formally verified, or validated for
mission-critical or safety-critical applications.

Use in hardware testing, high-altitude balloon flights, suborbital and orbital missions,
or other real-world systems is done at the user's own risk.

The authors and contributors assume no liability for damages or failures
resulting from its use.

## Supporting This Project

The most impactful way to support this project is by contributing to the code.

If you'd like to support the _Build a CubeSat_ project financially, consider these options:

*   [Patreon](https://bac.page/patreon)
*   [YouTube Membership](https://bac.page/youtube-join)
*   [Ko-fi](https://bac.page/kofi)
*   [PayPal](https://bac.page/paypal-donate)
