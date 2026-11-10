# Roci::CspInterface

CSP transport driver, in the style of the F Prime `Drv` components: it owns
libcsp (initialization, SocketCAN interface bring-up, the router task that
pumps `csp_route_work()` and the receive task that blocks on `csp_accept()`)
and serves the bus to protocol components over ports, so no CSP-specific code
leaks upward.

On non-aarch64 targets the component builds in stub mode (`BAC_HAS_LIBCSP`
undefined): sends and transactions return `CSP_ERROR` and nothing listens.
The libcsp + SocketCAN-shim CMake integration lives in this module.

## Port Descriptions

| Name | Description |
|---|---|
| `cspSend` (in, guarded) | One-way send: connect, send, close; returns `CspStatus` |
| `cspTransact` (in, guarded) | Send plus one reply read on the same connection (the MCU service pattern); the reply size is set on the rx buffer |
| `cspRecv` (out) | Received packets, delivered synchronously from the receive task; the payload is only valid for the duration of the call |
| `schedIn` (in, sync) | Rate group tick (`rateGroup1`, 1 Hz): writes the counters of the CAN interface |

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

## Events

| Name | Description |
|---|---|
| `CONNECTED` | CSP initialized and listening on the CAN interface |
| `TRANSPORT_ERROR` | Interface open, connect, alloc or worker start failure |

## Configuration

`configure(canInterface)` runs after topology wiring (see
`BacSbcTopology.cpp`) with the SocketCAN interface name (`can0`); the CSP
node address is `BAC_NODE_SBC` from the shared headers.

## Unit Tests

None: on native builds the component is a stub by construction, and the
protocol logic that talks to it is covered by the CspBridge unit tests, which
mock these ports.

## Change Log

| Date | Description |
|---|---|
| 2026-07-16 | Initial version, extracted from CspBridge |
