# Roci::CspInterface

CSP transport driver, in the style of the F Prime `Drv` components: it owns
libcsp (initialization, SocketCAN interface bring-up, the router task that
pumps `csp_route_work()` and the receive task that blocks on `csp_accept()`)
and serves the bus to protocol components over ports, so no CSP-specific code
leaks upward.

It can run two interfaces, the two CAN lines of the bacBus. CAN 1 carries the
default route. CAN 2, when configured, receives from the start but carries no
route until CAN 1 goes bus off; then the route moves to CAN 2 for good, with no
fail back and no watch on CAN 2, the rule the EPS applies to its own pair; the
watch on CAN 1 closes then, since nothing reads it any more.
CAN 2's transceiver is out of standby all along: the image holds its STBY pin
low while `bac-can2` is up, so CAN 2 takes part in the bus and acknowledges frames.

On non-aarch64 targets the component builds in stub mode (`BAC_HAS_LIBCSP`
undefined): sends and transactions return `CSP_ERROR` and nothing listens.
The libcsp + SocketCAN-shim CMake integration lives in this module.

## Port Descriptions

| Name | Description |
|---|---|
| `cspSend` (in, guarded) | One-way send: connect, send, close; returns `CspStatus` |
| `cspTransact` (in, guarded) | Send plus one reply read on the same connection (the MCU service pattern); the reply size is set on the rx buffer |
| `cspRecv` (out) | Received packets, delivered synchronously from the receive task; the payload is only valid for the duration of the call |
| `schedIn` (in, sync) | Rate group tick (`rateGroup1`, 1 Hz): reads the bus-off watch of CAN 1, then writes the counters of both interfaces |

## Telemetry

The libcsp counters of the SocketCAN interface (`csp_iface_t`), written on each `schedIn` once `configure()` opened the interface. The stub build writes none. The interface is promiscuous, so the receive counters cover every transfer on the bus.

| Name | Moves when |
|---|---|
| `canTx` | the interface took a packet for transmission |
| `canTxError` | the interface refused a packet, and also when the full router queue dropped a received packet |
| `canDrop` | deduplication discarded a duplicate; 0 while deduplication is off, the libcsp default in this build |
| `canRx` | the router took a packet from the interface |
| `canRxError` | a transfer was larger than a packet buffer, or the router refused a packet |
| `canFrame` | a CAN frame fit no transfer in progress, a first frame was too short, or a fragment was lost |
| `canRoute` | the default route moved: 1 for CAN 1, 2 for CAN 2 after a failover |
| `can2Tx` to `can2Frame` | the same six counters for CAN 2, written only when it opened |

## Events

| Name | Description |
|---|---|
| `CONNECTED` | CSP initialized and listening on the CAN interface |
| `TRANSPORT_ERROR` | Interface open, connect, alloc or worker start failure, a CAN 2 that exists but could not open, or the bus-off watch that could not open |
| `BUS_OFF` | CAN 1 went bus off; throttled to 5, re-armed by a tick with no bus off |
| `FAILOVER` | The default route moved to CAN 2, once |
| `CAN2_ABSENT` | The CAN 2 interface does not exist on this hardware, so the failover stays off (activity low) |

## Configuration

`configure(canInterface, redundantInterface)` runs after topology wiring (see
`BacSbcTopology.cpp`) with the SocketCAN names of CAN 1 (`-c`, `bac-can1`) and
CAN 2 (`-r`, `bac-can2`; none when empty); `bac-sbc.service`
passes `BAC_CAN_IF` and `BAC_CAN_IF2`. A CAN 2 name the hardware lacks gives
`CAN2_ABSENT`, not an error, so a board with one CAN starts clean. The CSP node
address is `BAC_NODE_SBC` from the shared headers.

## Failover

A raw CAN socket bound to CAN 1, with no data filter and the error mask
`CAN_ERR_BUSOFF`, sees only the bus-off error frames the controller driver
raises (`mcp251xfd` on the carrier). Each tick reads what it holds; a bus off
sets the CAN 2 interface as default before it clears CAN 1, since libcsp sends
a local packet on every default interface, so a send in between still finds a
route. Received packets reach the deployment from either bus all along.

The image restarts a bus-off controller after 100 ms (`RestartSec` in
`30-bac-can1.network`), so a lasting fault raises bus off after bus off, and a
deployment that starts on a dead CAN 1, after a restart of its own, fails over
on the next one. Without CAN 2 those bus offs are only reported, five at most
until a tick passes without one.

A bus off takes the controller's own transmit errors, as from a short between
CAN_H and CAN_L or a bus stuck dominant. An open or cut CAN 1, where no other
node acknowledges, only takes the controller to error passive: under ISO
11898-1 an acknowledgement error while error passive raises the transmit error
count no further, so the controller never goes bus off and the route stays on
CAN 1, as on the EPS. That case is for the heartbeat-driven switchover of
BAC-FSW-SDD-001 §5.5.

## Unit Tests

They need the native libcsp build (`-DBAC_ENABLE_NATIVE_LIBCSP=ON`) and run
against stub CSP interfaces: the send results and the SEND_FAILED throttle, the
telemetry of one and two interfaces, the failover, with error frames written
into a socket pair that stands in for the bus-off watch, and a CAN 2 that does
not exist. The end-to-end run
(`tests/e2e`, `--vcan2`) drives the real watch on a virtual CAN.

## Change Log

| Date | Description |
|---|---|
| 2026-07-16 | Initial version, extracted from CspBridge |
| 2026-11 | CAN 2 receiving with no route, and the one-way failover on a CAN 1 bus off |
| 2026-11 | The bus-off watch closes at the failover; a missing CAN 2 is `CAN2_ABSENT`, not an error (#258) |
