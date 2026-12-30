# SPDX-License-Identifier: Apache-2.0

module Roci {

    @ Status of a CSP transport operation.
    enum CspStatus: U8 {
        CSP_OK = 0 @< Operation completed
        CSP_ERROR = 1 @< Connect/alloc/timeout failure (see driver events)
        CSP_NOT_SENT = 2 @< No interface transmitted the packet; the router discarded it
    }

    @ One-way CSP send (fire and forget).
    port CspSend(
        node: U8 @< Destination CSP node address
        cspPort: U8 @< Destination CSP port
        ref payload: Fw.Buffer @< Payload to send
    ) -> Roci.CspStatus

    @ Round-trip CSP transaction: send the request and wait for one reply
    @ packet on the same connection. On CSP_OK the reply is copied into
    @ rxPayload and its size is set to the number of bytes received.
    port CspTransact(
        node: U8 @< Destination CSP node address
        cspPort: U8 @< Destination CSP port
        ref txPayload: Fw.Buffer @< Request payload
        ref rxPayload: Fw.Buffer @< Reply buffer; size set to bytes received
    ) -> Roci.CspStatus

    @ Received CSP packet delivered to the client (called from the driver
    @ receive task; the payload is only valid for the duration of the call).
    port CspRecv(
        node: U8 @< Source CSP node address
        cspPort: U8 @< Destination CSP port the packet arrived on
        ref payload: Fw.Buffer @< Packet payload
    )

    @ CSP transport driver: owns libcsp, the SocketCAN interface and the
    @ router/receive tasks. Clients send through the cspSend/cspTransact
    @ ports and receive packets on the cspRecv port, keeping all
    @ CSP-specific code out of the protocol components.
    passive component CspInterface {

        @ One-way send from clients.
        guarded input port cspSend: Roci.CspSend

        @ Round-trip transaction from clients.
        guarded input port cspTransact: Roci.CspTransact

        @ Received packets delivered to the client.
        output port cspRecv: Roci.CspRecv

        @ Rate group tick: watches CAN 1 for bus off and writes the counters of both interfaces.
        sync input port schedIn: Svc.Sched

        # ------------------------------------------------------------------
        # Telemetry: the libcsp counters of the CAN interface (csp_iface_t)
        # ------------------------------------------------------------------

        @ Packets the CAN interface took for transmission
        telemetry canTx: U32

        @ Packets the CAN interface refused, and received packets the full router queue dropped
        telemetry canTxError: U32

        @ Duplicates the deduplication discarded; 0 while deduplication is off
        telemetry canDrop: U32

        @ Packets the router took from the CAN interface
        telemetry canRx: U32

        @ Transfers larger than a packet buffer, or packets the router refused
        telemetry canRxError: U32

        @ CAN frames that fit no transfer in progress, short first frames, lost fragments
        telemetry canFrame: U32

        @ Interface of the default route: 1 for CAN 1, 2 for CAN 2 after a failover
        telemetry canRoute: U8

        @ Packets the CAN 2 interface took for transmission
        telemetry can2Tx: U32

        @ Packets the CAN 2 interface refused, and received packets the full router queue dropped
        telemetry can2TxError: U32

        @ Duplicates the deduplication discarded on CAN 2; 0 while deduplication is off
        telemetry can2Drop: U32

        @ Packets the router took from the CAN 2 interface
        telemetry can2Rx: U32

        @ CAN 2 transfers larger than a packet buffer, or packets the router refused
        telemetry can2RxError: U32

        @ CAN 2 frames that fit no transfer in progress, short first frames, lost fragments
        telemetry can2Frame: U32

        # ------------------------------------------------------------------
        # Events
        # ------------------------------------------------------------------

        @ CSP initialized and listening on the CAN interface.
        event CONNECTED \
            severity activity high \
            format "CspInterface: connected to CAN interface"

        @ The deployment was built without libcsp, so this component is a stub:
        @ it opens no interface, sends nothing and receives nothing. Reported as
        @ a warning on purpose. A stub build that announced itself as connected
        @ would look healthy in telemetry while the bus stayed silent.
        event TRANSPORT_STUB \
            severity warning high \
            format "CspInterface: built without libcsp, transport is a stub"

        @ CSP transport setup error (interface open, worker start).
        event TRANSPORT_ERROR(
            msg: string size 80
        ) \
            severity warning high \
            format "CspInterface: error - {}"

        @ The CAN 1 controller went bus off; re-armed by a tick with no bus off.
        event BUS_OFF(
            iface: string size 16 @< SocketCAN interface
        ) \
            severity warning high \
            format "CspInterface: {} is bus off" \
            throttle 5

        @ The default route moved to CAN 2 for good: there is no fail back.
        event FAILOVER(
            iface: string size 16 @< SocketCAN interface that carries the route now
        ) \
            severity warning high \
            format "CspInterface: the default route moves to {}"

        @ A send or transaction toward one node and port failed; re-armed by the next success.
        event SEND_FAILED(
            node: U8 @< Destination CSP node address
            cspPort: U8 @< Destination CSP port
            reason: string size 64 @< What failed
        ) \
            severity warning high \
            format "CspInterface: send to node {} port {} failed: {}" \
            throttle 10

        @ The CAN 2 interface does not exist on this hardware, so the failover stays off.
        event CAN2_ABSENT(
            iface: string size 16 @< SocketCAN interface that was asked for
        ) \
            severity activity low \
            format "CspInterface: no {} on this hardware, the failover stays off"

        ###############################################################################
        # Standard AC Ports: Required for Events                                      #
        ###############################################################################
        @ Port for requesting the current time
        time get port timeGetOut

        @ Enables event handling
        import Fw.Event

        @ Enables telemetry channels handling
        import Fw.Channel
    }
}
