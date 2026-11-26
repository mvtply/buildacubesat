/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  CspInterface.hpp
// \brief  hpp file for the CSP transport driver component
// ======================================================================

#ifndef Roci_CspInterface_HPP
#define Roci_CspInterface_HPP

#include <Fw/Types/String.hpp>
#include <Os/Task.hpp>
#include "BacSbc/Components/CspInterface/CspInterfaceComponentAc.hpp"

extern "C" {
#include <bac/node_ids.h>
}

struct csp_iface_s;

namespace Roci {

class CspInterface final : public CspInterfaceComponentBase {
    friend class CspInterfaceTester;

  public:
    //! CSP connect/read timeout in milliseconds.
    static constexpr U32 CSP_TIMEOUT_MS = 1000;

    //! CSP socket listen backlog.
    static constexpr U32 CSP_CONN_BACKLOG = 10;

    //! SCHED_RR priority of CspRouter, CspInterfaceRx and libcsp's SocketCAN receive threads.
    static constexpr FwTaskPriorityType CSP_THREAD_PRIORITY = 39;

    //! Construct CspInterface object
    explicit CspInterface(const char* const compName);

    //! Destroy CspInterface object
    ~CspInterface();

    //! Initialize libcsp and open the SocketCAN interface.
    //! Called after component construction and port connection.
    //! @param canInterface  SocketCAN interface name (e.g. "bac-can1")
    //! @param redundantInterface  CAN 2, with no route until CAN 1 goes bus off; none when nullptr or empty
    void configure(const char* canInterface, const char* redundantInterface = nullptr);

  private:
    // ----------------------------------------------------------------------
    // Handler implementations for typed input ports
    // ----------------------------------------------------------------------

    //! Handler implementation for cspSend (one-way send)
    Roci::CspStatus cspSend_handler(FwIndexType portNum,
                                    U8 node,
                                    U8 cspPort,
                                    Fw::Buffer& payload) override;

    //! Handler implementation for schedIn: the bus-off watch and the counters of both interfaces
    void schedIn_handler(FwIndexType portNum, U32 context) override;

    //! Handler implementation for cspTransact (send + one reply)
    Roci::CspStatus cspTransact_handler(FwIndexType portNum,
                                        U8 node,
                                        U8 cspPort,
                                        Fw::Buffer& txPayload,
                                        Fw::Buffer& rxPayload) override;

    //! Read the bus-off error frames of CAN 1 that arrived since the last tick.
    void watchBusOff();

    //! CAN 1 is bus off: report it and move the default route to CAN 2, once.
    void failover();

    //! A raw socket on one interface that sees no data frame, only its bus-off error frames; -1 on failure.
    static int openBusOffWatch(const char* name);

    //! Open CAN 2 receiving, with no route; CAN2_ABSENT when the hardware has no such interface.
    void openCan2(const char* name);

    // ------------------------------------------------------------------
    // Worker tasks
    // ------------------------------------------------------------------

    //! Os::Task entry + receive loop: blocks on csp_accept(), delivers
    //! packets to the client through the cspRecv port.
    static void rxTaskEntry(void* ptr);

    //! Os::Task entry + router loop: pumps csp_route_work() so frames
    //! reach the sockets.
    static void routerTaskEntry(void* ptr);

    // ------------------------------------------------------------------
    // State
    // ------------------------------------------------------------------

    Os::Task m_rxTask;      //!< Receive task handle
    Os::Task m_routerTask;  //!< CSP router task handle (pumps csp_route_work)
    bool m_running;         //!< Worker task run flag
    bool m_cspInitialized;  //!< libcsp init success flag

    // CAN 1, nullptr until configure() opened it.
    struct csp_iface_s* m_canIface;
    // CAN 2, nullptr without one.
    struct csp_iface_s* m_can2Iface;
    // Raw socket that sees only the bus-off error frames of CAN 1, -1 until open.
    int m_busOffSock;
    // The default route moved to CAN 2.
    bool m_failedOver;
    // SocketCAN names, for the events.
    Fw::String m_canName;
    Fw::String m_can2Name;
};

}  // namespace Roci

#endif
