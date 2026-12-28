# SBC – Single Board Computer

NASA F Prime (v4.1.1-94) flight software on Yocto Linux for the Raspberry Pi CM5
carrier board.

## Status

The CM5 image builds and runs on hardware. The F Prime flight software is
cross-compiled for aarch64, packaged into a **systemd Yocto image**, and boots
**standalone from the CM5 eMMC** (no USB stick): WiFi associates, `bac-sbc`
autostarts via systemd and connects to the ground data system (GDS) with live
telemetry. The image updates over the air with **RAUC** A/B slots.

CAN transport (libcsp SocketCAN) lives in the `Roci.CspInterface` driver, with
CAN 2 receiving with no route until CAN 1 goes bus off. On
top of it, `CspBridge` decodes MCU housekeeping, heartbeats and alerts and
sends telecommands, time, SYNC and parameter reads down to the nodes;
`HkCollector` reads the carrier's BNO086 IMU over SPI and the CM5's CPU
temperature, and
`CamCapture` takes stills from the CSI cameras and stores them on the
persistent partition for downlink through `Svc::FileDownlink`. The components
have unit tests on the native target. On a v2r1 sample of the CM5 carrier the two
CAN controllers exchanged frames with each other, and both camera ports captured
with an IMX708. The run with the EPS on the bus is part of #96, and the checks of
v2r2, the carrier of Dev Kit v1, are in buildacubesat-project/bac-hardware#137.
The space to ground link is open ([BAC-SBC-TN-002](docs/BAC-SBC-TN-002.md)).

Earlier milestone: native x86 build + fprime-gds integration validated
(12/12 command tests). Hardware-dependent code compiles in stub mode natively.

## Documentation

| Document | ID | Description |
|----------|----|-------------|
| [Software Design Description](docs/BAC-SBC-SDD-001.md) | BAC-SBC-SDD-001 | Components, topology, data flow, shared headers, open items |
| [Platform Trade Study](docs/BAC-SBC-TN-001.md) | BAC-SBC-TN-001 | cFS vs F Prime vs custom evaluation and recommendation |
| [Space to Ground Link Architecture](docs/BAC-SBC-TN-002.md) | BAC-SBC-TN-002 | How F Prime missions reach the ground, our constraints, radio options and the open decisions |
| [Build, Flash and Bring-up Guide](docs/BAC-SBC-SUM-001.md) | BAC-SBC-SUM-001 | Step-by-step: clone, cross-compile, Yocto build, write the eMMC, boot the CM5, update it |
| [Imaging Payload and Camera Selection](docs/BAC-SBC-TN-003.md) | BAC-SBC-TN-003 | Candidate CSI sensors, orbital geometry, payload concepts and the options considered; direction on #140 |

## Architecture

```mermaid
graph TD
    subgraph COMPONENTS["F PRIME COMPONENTS"]
        CSPI["Roci.CspInterface<br>CSP transport driver"]
        CSP["CspBridge<br>protocol logic"]
        HK["HkCollector<br>Housekeeping"]
        CAM["CamCapture<br>Camera"]
        CMD["CommandDispatcher"]
        SEQ["CmdSequencer"]
        EVT["EventManager"]
        TLM["TlmSend"]
        FDL["FileDownlink"]
        HLTH["Health"]
        RG1["RateGroup<br>1 Hz"]
        RG01["RateGroup<br>0.25 Hz"]
    end

    subgraph GROUND["GROUND INTERFACE"]
        FRAMER["FrameAccumulator /<br>TcDeframer /<br>SpacePacketDeframer"]
        GDS["fprime-gds"]
    end

    subgraph LINUX["YOCTO LINUX (ARM64)"]
        SOCK["SocketCAN<br>mcp251xfd"]
        LCAM["libcamera<br>CSI driver"]
        IMUD["SPI<br>BNO086"]
    end

    subgraph HW["CM5 CARRIER BOARD"]
        CAN["2 x MCP251863<br>SPI → CAN 2.0B"]
        CSI["Dual CSI<br>Cameras"]
        SENS["BNO086<br>IMU"]
    end

    CSP & HK & CAM & CMD & SEQ & EVT & TLM & FDL & HLTH --> RG1
    RG1 --> HK
    RG01 --> CAM
    FRAMER --> GDS
    CSP <--> CSPI
    CSPI --> SOCK
    CAM --> LCAM
    HK --> IMUD
    SOCK --> CAN
    LCAM --> CSI
    IMUD --> SENS

    style COMPONENTS fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style GROUND fill:#8e6bb5,stroke:#5e3d85,color:#fff
    style LINUX fill:#d9534f,stroke:#a33a37,color:#fff
    style HW fill:#555,stroke:#333,color:#fff
```

### Data Flow

```mermaid
graph LR
    MCU1["STM32<br>MCU-1"]
    MCU2["STM32<br>MCU-2"]
    TCAN["CAN Bus<br>500 kbps"]
    MCP["MCP251863<br>SPI CAN"]
    CSPI["Roci.CspInterface<br>libcsp / SocketCAN"]
    BRIDGE["CspBridge"]
    FPRIME["F Prime<br>Components"]
    HKAPP["HkCollector"]
    CAMAPP["CamCapture"]
    FRAMER["FrameAccumulator"]
    GND["fprime-gds<br>Ground"]

    MCU1 -->|CSP| TCAN
    MCU2 -->|CSP| TCAN
    TCAN --> MCP --> CSPI
    CSPI <-->|ports| BRIDGE
    BRIDGE --> FPRIME
    FPRIME --> HKAPP
    FPRIME --> CAMAPP
    FPRIME --> FRAMER
    FRAMER -->|downlink| GND
    GND -->|uplink| FPRIME

    style MCU1 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style MCU2 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style TCAN fill:#f0ad4e,stroke:#c77c25,color:#000
    style MCP fill:#f0ad4e,stroke:#c77c25,color:#000
    style CSPI fill:#d9534f,stroke:#a33a37,color:#fff
    style BRIDGE fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style FPRIME fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style HKAPP fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style CAMAPP fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style FRAMER fill:#8e6bb5,stroke:#5e3d85,color:#fff
    style GND fill:#8e6bb5,stroke:#5e3d85,color:#fff
```

## Directory Layout

```
large-node/
├── fprime/                      F Prime project root
│   ├── settings.ini             fprime-util project config
│   ├── CMakeLists.txt           Root CMake (components + deployment)
│   ├── Main.cpp                 Deployment entry point
│   ├── lib/
│   │   └── fprime/              NASA F Prime v4.1.1-94 (submodule)
│   └── BacSbc/
│       ├── Components/
│       │   ├── CspInterface/    CSP transport driver (libcsp + SocketCAN)
│       │   ├── CspBridge/       CSP protocol logic (decode + MCU uplink)
│       │   ├── HkCollector/     Housekeeping (BNO086 on SPI, CPU temperature)
│       │   └── CamCapture/      Camera capture (libcamera CSI)
│       └── Top/                 Topology (instances, connections, defs)
├── yocto/
│   └── meta-bac/                Yocto BSP layer
│       ├── conf/
│       │   ├── layer.conf       Layer metadata
│       │   └── machine/bac-cm5-carrier.conf  Machine (BCM2712, systemd, CAN/WiFi/sensors)
│       ├── recipes-bac/
│       │   ├── fprime/          Package prebuilt BacSbc + bac-sbc.service + /cf
│       │   ├── network/         bac-net: DHCP, CAN, WiFi (networkd + wpa)
│       │   └── e2fsck-conf/     broken_system_clock for the RTC-less CM5
│       ├── recipes-core/
│       │   └── systemd/         networkd/resolved PACKAGECONFIG bbappend
│       └── recipes-kernel/
│           └── linux/           Kernel config fragments (CAN, I2C, CSI)
├── docs/
└── README.md
```

> libcsp is statically linked into `BacSbc`, not a separate Yocto recipe.
> Generated outputs are not committed: `large-node/fprime/build-artifacts/`,
> `large-node/fprime/lib/libcsp-aarch64/`, and `large-node/fprime/fprime-venv/`.

## Build (Native Development)

```bash
# Prerequisites: Python 3, pip, CMake >= 3.16, GCC/G++, git submodule update --init --recursive
cd large-node/fprime
pip install -r lib/fprime/requirements.txt   # the versions F Prime pins

# Generate and build
fprime-util generate
fprime-util build

# Run with F Prime Ground Data System
fprime-gds
```

No `--framing-selection` flag is needed. The deployment imports the
`ComCcsds` subtopology, which frames CCSDS space packets inside TM and TC
transfer frames, and that is the fprime-gds default.

## Unit Tests and Coverage

```bash
cd large-node/fprime
fprime-util generate --ut -DBAC_ENABLE_NATIVE_LIBCSP=ON  # once
setarch $(uname -m) -R fprime-util check                  # run the suites
setarch $(uname -m) -R fprime-util check --coverage       # run them and measure
```

`scripts/coverage.sh large` runs the same from the repository root, filters the
report to `BacSbc/Components` without the test code, and checks it against the
ceilings on uncovered lines in `large-node/fprime/coverage.toml`, read from
`origin/main` the same way as for the small node (see
`small-node/tests/README.md`).

`setarch -R` depends on the host, not on the kernel version. The gcc-12
AddressSanitizer loops at startup when `vm.mmap_rnd_bits` is above 28, which
some distributions set by default (this repository's build host reads 32), and
the suites then hang until ctest kills them at 1500 seconds. Check with
`sysctl vm.mmap_rnd_bits`. Inside docker, `setarch` also needs
`--security-opt seccomp=unconfined`, since it uses the personality syscall.

The filter matters as much as the run. Unfiltered, `--coverage` reports the
whole deployment with the framework in it, which says nothing about the code
this repository owns. Branch figures also need `--exclude-throw-branches
--exclude-unreachable-branches`: without them most of the count is generated by
the compiler under ASan, so the ceilings are on lines and branches are reported
for information only.

`CspInterface` sits behind `BAC_HAS_LIBCSP`, so it is compiled, and measured,
only in a UT build generated with `BAC_ENABLE_NATIVE_LIBCSP=ON`, which is why
the commands above pass it. The end to end run in `tests/e2e/` exercises it
against a bus as well, but that harness is not instrumented, so how much of it
the run covers is unmeasured.

## Build and Run on the CM5

Full procedure (clone, aarch64 cross-compile, libcsp, Yocto image, eMMC, boot,
GDS, updates) is in **[BAC-SBC-SUM-001](docs/BAC-SBC-SUM-001.md)**. Summary:

```bash
# 1. cross-compile the flight software for aarch64 (CM5)
cd large-node/fprime && . fprime-venv/bin/activate
export ARM_TOOLS_PATH=/opt/toolchains/gcc-arm-10.2-2020.11-x86_64-aarch64-none-linux-gnu
fprime-util generate aarch64-linux && fprime-util build aarch64-linux

# 2. build the systemd Yocto image (MACHINE=bac-cm5-carrier) in the Yocto workspace
bitbake core-image-minimal      # -> ...rootfs.wic.bz2

# 3. write the image to the eMMC, then boot the CM5 (BAC-SBC-SUM-001 steps 4 and 5)
```

The `bac-fprime` recipe packages the **prebuilt** aarch64 `BacSbc`, so the
cross-compile (step 1) must run before the image build (step 2).

## Custom Components

| Component | Priority | Purpose |
|-----------|----------|---------|
| `Roci.CspInterface` | passive | CSP transport driver (libcsp + SocketCAN), served over ports; one-way failover to CAN 2 |
| `CspBridge` | 40 | CSP protocol logic: decode MCU housekeeping/heartbeat/alerts, send telecommands/time/SYNC/parameters |
| `HkCollector` | 38 | Collects HK from the carrier's BNO086 IMU over SPI and the CM5's CPU temperature |
| `CamCapture` | 1 | Stills from the dual CSI cameras, stored on /data and downlinked on request |

### Framework Components (via F Prime v4 Subtopologies)

| Subtopology | Components |
|-------------|------------|
| CdhCore | CommandDispatcher, CmdSequencer, EventManager, TlmSend, Health, ChronoTime, RateGroupDriver, RateGroups |
| ComCcsds | FrameAccumulator, TcDeframer, SpacePacketDeframer, FprimeRouter, SpacePacketFramer, TmFramer, ApidManager, ComQueue, ComAggregator, BufferManager, ComStub |
| FileHandling | FileDownlink, FileUplink, FileManager |

## Development Sequence

1. ~~F Prime scaffold~~: complete (FPP models, C++ implementations, topology)
2. ~~Native build + fprime-gds~~: complete (12/12 command tests passing)
3. ~~CspBridge with libcsp/SocketCAN~~: complete (statically linked, aarch64) (#64)
4. ~~Yocto image + boot on CM5~~: complete (systemd, WiFi, eMMC standalone, GDS link) (#65–#70)
5. ~~RAUC A/B over-the-air updates~~: complete (firmware/tryboot backend) (#84)
6. ~~HkCollector integration~~: complete (BNO086 over SPI, CPU temperature) (#93, #245, #339)
7. ~~MCU uplink + CspInterface driver~~: complete (telecommands, time, SYNC, parameters; unit-tested) (#107, #109)
8. ~~CAN interface bring-up~~: complete (`bac-can1` and `bac-can2` on a v2r1 sample of the carrier) (#71, #240, #249)
9. **End-to-end test**: STM32 MCU ↔ CAN ↔ CM5 SBC (issue #96 bench)
10. ~~CamCapture integration~~: complete (capture, storage and ground downlink, with a capture from each
    camera port of a v2r1 sample) (#72, #282, #323)
11. **Space to ground link**: the radio node and its LR2021 driver are in `small-node/` and run in simulation
    ([BAC-FSW-SUM-002](../small-node/docs/BAC-FSW-SUM-002.md)). The transport on the SBC and the run on the
    BAC radio board are open. The options are in [BAC-SBC-TN-002](docs/BAC-SBC-TN-002.md), the decisions in #138
