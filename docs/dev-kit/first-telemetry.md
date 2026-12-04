# First Telemetry

The first data from the kit reaches your computer through the large node. The CM5 collects the heartbeat and housekeeping of the other nodes over CAN and sends them to the F Prime ground data system (GDS) on your computer, where you watch them in a browser.

!!! note "Written for the first Rocinante release"
    The CM5 image and the GDS version come with the first Rocinante release, `v1.0.0` of [bac-software]({{ repos.software.url }}), which is not out yet. Commands and names on this page may still change until then.

## Before You Start

- The stack is assembled and powered: [Assembly](assembly.md), [Safety](safety.md).
- The CM5 runs the Rocinante image, is on your network and takes your SSH key: [Large Node](large-node.md).
- The EPS runs its firmware, which you flash yourself from the release: [Small Node](small-node.md).

## How the Link Works

The flight software on the CM5 opens a TCP connection to the GDS on port 50000; the GDS does not call the CM5. The image sends to `127.0.0.1`, the CM5 itself, and an SSH tunnel carries that port to your computer. Nothing is opened on your network. That matters: neither the link nor the GDS asks who is on the other end, so anyone who reaches them can command the board.

{{ placeholder("Your computer with the GDS and a browser, the SSH tunnel, the CM5 with the flight software, and the small nodes on CAN", kind="Diagram", ratio="16:9") }}

## 1. Install the GDS

The GDS has to be the version that the F Prime of the release pins, not the newest one, and its tools package with it. For `v1.0.0` these are:

```bash
uv venv && source .venv/bin/activate
uv pip install fprime-gds==4.1.1a4 fprime-tools==4.1.0
```

The notes of a later release name its two versions.

The GDS also runs in a container (`ground/gds` in bac-software, Docker Compose 2.17 or newer); its [README](https://codeberg.org/buildacubesat-project/bac-software/src/branch/main/ground/README.md) has the details.

## 2. Copy the Dictionary

The GDS decodes the telemetry with the dictionary of the exact build that runs on the CM5. The release has it as a file, and the image carries it too. Take it from the board, again after every update of the CM5:

```bash
scp root@<board>:/etc/fprime/BacSbcTopologyDictionary.json .
```

## 3. Open the Tunnel

In a terminal of its own, and keep it open:

```bash
ssh -N -R 50000:localhost:50000 root@<board>
```

`-N` keeps the tunnel without opening a shell on the board. The order of steps 3 and 4 does not matter: the flight software retries until the GDS answers.

## 4. Start the GDS

```bash
fprime-gds -n --dictionary BacSbcTopologyDictionary.json \
    --ip-address 127.0.0.1 --gui-addr 127.0.0.1 \
    --file-storage-directory ./files --logs ./logs
```

Open <http://127.0.0.1:5000>. The file `comm.py.log` in `logs/<timestamp>/` shows the CM5 connecting and the first frames arriving.

## What You Should See

{{ placeholder("The GDS in the browser: the channel table with aliveNodes, epsHk and the IMU quaternion", kind="Screenshot", ratio="16:9") }}


| Channel or Event | What It Shows |
| --- | --- |
| `aliveNodes` | One bit per node that sends a heartbeat: bit 1 is the EPS, bits 8 and 9 are the two MCU carriers |
| `epsHk` | Housekeeping of the EPS |
| `imuQuatW` to `imuQuatZ` | Orientation from the CM5 carrier's IMU: turn the stack and watch them change |
| `mcu1Hk`, `mcu2Hk` | Housekeeping of the MCU carriers |
| `NODE_LOST`, `NODE_RECOVERED` | A node stops or starts sending its heartbeat |

The MCU carriers ship without firmware ([Small Node](small-node.md)), so bits 8 and 9 and their housekeeping stay empty until their firmware is out. The EPS bit, its housekeeping and the IMU are the first signs of life.
