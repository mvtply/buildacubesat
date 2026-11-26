/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  CspInterface.cpp
// \brief  cpp file for the CSP transport driver component
// ======================================================================

#include "CspInterface.hpp"

#include <cstring>

#include <Fw/Logger/Logger.hpp>
#include <Fw/Types/String.hpp>

#ifdef BAC_HAS_LIBCSP
#include <linux/can.h>
#include <linux/can/error.h>
#include <linux/can/raw.h>
#include <net/if.h>
#include <pthread.h>
#include <sched.h>
#include <sys/socket.h>
#include <unistd.h>

extern "C" {
#include <csp/csp.h>
#include <csp/drivers/can_socketcan.h>
#include <csp/interfaces/csp_if_can.h>
#include <csp/csp_iflist.h>

#include <bac/msg_defs.h>
}

#include <bac/csp_ports.h>

static_assert(BAC_PORT_MAX <= CSP_PORT_MAX_BIND,
              "CSP_PORT_MAX_BIND is below BAC_PORT_MAX: ports above it are undeliverable");
static_assert(sizeof(struct bac_mcu_hk_pkt) <= sizeof(csp_packet_t::data),
              "housekeeping packet does not fit one CSP packet");
static_assert(sizeof(struct bac_cmd_msg) <= sizeof(csp_packet_t::data),
              "telecommand does not fit one CSP packet");
static_assert(sizeof(struct bac_time_msg) <= sizeof(csp_packet_t::data),
              "time message does not fit one CSP packet");
static_assert(sizeof(struct bac_param_req) <= sizeof(csp_packet_t::data),
              "parameter request does not fit one CSP packet");
static_assert(sizeof(struct bac_param_resp) <= sizeof(csp_packet_t::data),
              "parameter response does not fit one CSP packet");

namespace {

//! The calling thread at SCHED_RR and the given priority while in scope, then back to its own scheduling.
class RealTimeScope {
  public:
    explicit RealTimeScope(int priority) {
        sched_param raised = {};
        raised.sched_priority = priority;
        m_raised = (pthread_getschedparam(pthread_self(), &m_policy, &m_param) == 0) &&
                   (pthread_setschedparam(pthread_self(), SCHED_RR, &raised) == 0);
    }
    ~RealTimeScope() {
        if (m_raised) {
            (void)pthread_setschedparam(pthread_self(), m_policy, &m_param);
        }
    }
    RealTimeScope(const RealTimeScope&) = delete;
    RealTimeScope& operator=(const RealTimeScope&) = delete;
    bool raised() const { return m_raised; }

  private:
    int m_policy = SCHED_OTHER;
    sched_param m_param = {};
    bool m_raised = false;
};

}  // namespace
#endif

namespace Roci {

// ------------------------------------------------------------------
// Component construction and destruction
// ------------------------------------------------------------------

CspInterface ::CspInterface(const char* const compName)
    : CspInterfaceComponentBase(compName),
      m_rxTask(),
      m_routerTask(),
      m_running(false),
      m_cspInitialized(false),
      m_canIface(nullptr),
      m_can2Iface(nullptr),
      m_busOffSock(-1),
      m_failedOver(false) {}

CspInterface ::~CspInterface() {
    m_running = false;
#ifdef BAC_HAS_LIBCSP
    if (m_busOffSock >= 0) {
        (void)::close(m_busOffSock);
    }
#endif
}

#ifdef BAC_HAS_LIBCSP
int CspInterface ::openBusOffWatch(const char* name) {
    const unsigned int index = if_nametoindex(name);
    if (index == 0U) {
        return -1;
    }
    const int sock = ::socket(PF_CAN, SOCK_RAW | SOCK_NONBLOCK | SOCK_CLOEXEC, CAN_RAW);
    if (sock < 0) {
        return -1;
    }
    const can_err_mask_t mask = CAN_ERR_BUSOFF;
    struct sockaddr_can addr = {};
    addr.can_family = AF_CAN;
    addr.can_ifindex = static_cast<int>(index);
    if ((::setsockopt(sock, SOL_CAN_RAW, CAN_RAW_FILTER, nullptr, 0) != 0) ||
        (::setsockopt(sock, SOL_CAN_RAW, CAN_RAW_ERR_FILTER, &mask, sizeof(mask)) != 0) ||
        (::bind(sock, reinterpret_cast<struct sockaddr*>(&addr), sizeof(addr)) != 0)) {
        (void)::close(sock);
        return -1;
    }
    return sock;
}

void CspInterface ::openCan2(const char* name) {
    if (if_nametoindex(name) == 0U) {
        this->log_ACTIVITY_LO_CAN2_ABSENT(Fw::String(name));
        return;
    }
    csp_iface_t* can2Iface = nullptr;
    const int error = csp_can_socketcan_open_and_add_interface(name, "CAN2", BAC_NODE_SBC, 500000, true, &can2Iface);
    if ((error != CSP_ERR_NONE) || (can2Iface == nullptr)) {
        this->log_WARNING_HI_TRANSPORT_ERROR(Fw::String("Failed to open the CAN 2 interface; failover is off"));
        return;
    }
    m_can2Iface = can2Iface;
    m_can2Name = name;
}
#endif

void CspInterface ::configure(const char* canInterface, const char* redundantInterface) {
#ifdef BAC_HAS_LIBCSP
    // libcsp's SocketCAN receive threads take the scheduling of the thread that opens the interfaces.
    const RealTimeScope realTime(static_cast<int>(CSP_THREAD_PRIORITY));
    if (!realTime.raised()) {
        Fw::Logger::log("CspInterface: the CAN receive threads run without a real-time priority\n");
    }

    // Initialize libcsp core
    csp_init();

    // Open the SocketCAN interface
    csp_iface_t* canIface = nullptr;
    int error = csp_can_socketcan_open_and_add_interface(canInterface, CSP_IF_CAN_DEFAULT_NAME, BAC_NODE_SBC,
                                                         500000,  // 500 kbps — matches MCU CAN configuration
                                                         true,    // promiscuous for bus monitoring
                                                         &canIface);
    if (error != CSP_ERR_NONE) {
        this->log_WARNING_HI_TRANSPORT_ERROR(Fw::String("Failed to open SocketCAN interface"));
        return;
    }
    if (canIface == nullptr) {
        this->log_WARNING_HI_TRANSPORT_ERROR(Fw::String("SocketCAN returned no CSP interface"));
        return;
    }

    // Adding an interface does not add a route. Mark this single flight CAN
    // interface as the default so locally generated traffic reaches the MCUs.
    canIface->is_default = 1;
    m_canIface = canIface;
    m_canName = canInterface;

    // CAN 2 receives from the start, but carries no route until a failover.
    if ((redundantInterface != nullptr) && (redundantInterface[0] != '\0')) {
        this->openCan2(redundantInterface);
    }
    m_busOffSock = openBusOffWatch(canInterface);
    if (m_busOffSock < 0) {
        this->log_WARNING_HI_TRANSPORT_ERROR(Fw::String("Failed to watch CAN 1 for bus off"));
    }

    m_cspInitialized = true;
    m_running = true;

    // Start CSP router task. libcsp v2 has no csp_route_start_task(); a task
    // must pump csp_route_work() so incoming frames are routed to sockets.
    Os::Task::Arguments routerArgs(Os::TaskString("CspRouter"), routerTaskEntry, this, CSP_THREAD_PRIORITY);
    const Os::Task::Status routerStatus = m_routerTask.start(routerArgs);

    // Spawn the receive task.
    Os::Task::Arguments args(Os::TaskString("CspInterfaceRx"), rxTaskEntry, this, CSP_THREAD_PRIORITY);
    const Os::Task::Status rxStatus = m_rxTask.start(args);

    if (routerStatus != Os::Task::OP_OK || rxStatus != Os::Task::OP_OK) {
        m_running = false;
        m_cspInitialized = false;
        this->log_WARNING_HI_TRANSPORT_ERROR(Fw::String("Failed to start CSP worker task(s)"));
        return;
    }

    Fw::Logger::log("CspInterface: initialized (interface=%s, node=%d, redundant=%s)\n", canInterface, BAC_NODE_SBC,
                    (m_can2Iface != nullptr) ? redundantInterface : "none");
    this->log_ACTIVITY_HI_CONNECTED();
#else
    (void)canInterface;
    (void)redundantInterface;
    Fw::Logger::log("CspInterface: libcsp not available - stub mode\n");
    this->log_WARNING_HI_TRANSPORT_STUB();
#endif
}

// ------------------------------------------------------------------
// Worker tasks
// ------------------------------------------------------------------

void CspInterface ::rxTaskEntry(void* ptr) {
    FW_ASSERT(ptr != nullptr);
#ifdef BAC_HAS_LIBCSP
    CspInterface* self = static_cast<CspInterface*>(ptr);

    // Value-initialised, not just declared. csp_listen builds the receive
    // queue from the struct's static storage, but nothing initialises
    // csp_socket_t::opts, and the router reads that field on every inbound
    // packet: it selects the connectionless delivery path, which bypasses
    // csp_accept, and it is passed to csp_route_security_check, which can
    // reject packets for a missing HMAC or CRC that was never requested.
    // Every small-node service initialises the same struct the same way.
    csp_socket_t sock = {};
    csp_bind(&sock, CSP_ANY);
    csp_listen(&sock, CSP_CONN_BACKLOG);

    while (self->m_running) {
        csp_conn_t* conn = csp_accept(&sock, CSP_TIMEOUT_MS);
        if (conn == nullptr) {
            continue;
        }

        csp_packet_t* packet = csp_read(conn, CSP_TIMEOUT_MS);
        if (packet != nullptr) {
            const U8 srcNode = csp_conn_src(conn);
            const U8 dstPort = csp_conn_dport(conn);

            if (self->isConnected_cspRecv_OutputPort(0)) {
                // Synchronous delivery: the client decodes on this task and
                // the packet stays valid for the duration of the call.
                Fw::Buffer payload(packet->data, packet->length);
                self->cspRecv_out(0, srcNode, dstPort, payload);
            }

            csp_buffer_free(packet);
        }

        csp_close(conn);
    }
#endif
}

void CspInterface ::routerTaskEntry(void* ptr) {
    FW_ASSERT(ptr != nullptr);
#ifdef BAC_HAS_LIBCSP
    CspInterface* self = static_cast<CspInterface*>(ptr);
    while (self->m_running) {
        (void)csp_route_work();
    }
#endif
}

// ----------------------------------------------------------------------
// Handler implementations for typed input ports
// ----------------------------------------------------------------------

#ifdef BAC_HAS_LIBCSP
//! Packets every interface reports as transmitted.
static uint32_t cspTxTotal() {
    uint32_t total = 0;
    for (const csp_iface_t* iface = csp_iflist_get(); iface != nullptr; iface = iface->next) {
        total += iface->tx;
    }
    return total;
}
#endif

void CspInterface ::schedIn_handler(FwIndexType portNum, U32 context) {
    (void)portNum;
    (void)context;
#ifdef BAC_HAS_LIBCSP
    const csp_iface_t* iface = m_canIface;
    if (iface == nullptr) {
        return;
    }
    this->watchBusOff();
    this->tlmWrite_canTx(iface->tx);
    this->tlmWrite_canTxError(iface->tx_error);
    this->tlmWrite_canDrop(iface->drop);
    this->tlmWrite_canRx(iface->rx);
    this->tlmWrite_canRxError(iface->rx_error);
    this->tlmWrite_canFrame(iface->frame);
    this->tlmWrite_canRoute(m_failedOver ? 2U : 1U);
    const csp_iface_t* iface2 = m_can2Iface;
    if (iface2 != nullptr) {
        this->tlmWrite_can2Tx(iface2->tx);
        this->tlmWrite_can2TxError(iface2->tx_error);
        this->tlmWrite_can2Drop(iface2->drop);
        this->tlmWrite_can2Rx(iface2->rx);
        this->tlmWrite_can2RxError(iface2->rx_error);
        this->tlmWrite_can2Frame(iface2->frame);
    }
#endif
}

void CspInterface ::watchBusOff() {
#ifdef BAC_HAS_LIBCSP
    if ((m_busOffSock < 0) || m_failedOver) {
        return;
    }
    struct can_frame frame = {};
    bool busOff = false;
    while (::recv(m_busOffSock, &frame, sizeof(frame), MSG_DONTWAIT) == static_cast<ssize_t>(sizeof(frame))) {
        busOff = busOff || (((frame.can_id & CAN_ERR_FLAG) != 0U) && ((frame.can_id & CAN_ERR_BUSOFF) != 0U));
    }
    if (busOff) {
        this->failover();
    } else {
        this->log_WARNING_HI_BUS_OFF_ThrottleClear();
    }
#endif
}

void CspInterface ::failover() {
#ifdef BAC_HAS_LIBCSP
    this->log_WARNING_HI_BUS_OFF(m_canName);
    if (m_can2Iface == nullptr) {
        return;
    }
    // CAN 2 takes the route before CAN 1 leaves it, so a send in between finds a route.
    m_can2Iface->is_default = 1;
    m_canIface->is_default = 0;
    m_failedOver = true;
    // The route never comes back to CAN 1, so nothing reads the watch any more.
    (void)::close(m_busOffSock);
    m_busOffSock = -1;
    this->log_WARNING_HI_FAILOVER(m_can2Name);
    Fw::Logger::log("CspInterface: bus off on %s, the default route moves to %s\n", m_canName.toChar(),
                    m_can2Name.toChar());
#endif
}

Roci::CspStatus CspInterface ::cspSend_handler(FwIndexType portNum, U8 node, U8 cspPort, Fw::Buffer& payload) {
#ifdef BAC_HAS_LIBCSP
    if (!m_cspInitialized) {
        return CspStatus::CSP_ERROR;
    }

    const uint32_t txBefore = cspTxTotal();

    csp_conn_t* conn = csp_connect(CSP_PRIO_NORM, node, cspPort, CSP_TIMEOUT_MS, CSP_O_NONE);
    if (conn == nullptr) {
        this->log_WARNING_HI_SEND_FAILED(node, cspPort, Fw::String("connect failed"));
        return CspStatus::CSP_ERROR;
    }

    if (payload.getSize() > sizeof(csp_packet_t::data)) {
        csp_close(conn);
        this->log_WARNING_HI_SEND_FAILED(node, cspPort, Fw::String("payload exceeds packet capacity"));
        return CspStatus::CSP_ERROR;
    }

    csp_packet_t* packet = csp_buffer_get(payload.getSize());
    if (packet == nullptr) {
        csp_close(conn);
        this->log_WARNING_HI_SEND_FAILED(node, cspPort, Fw::String("buffer alloc failed"));
        return CspStatus::CSP_ERROR;
    }

    std::memcpy(packet->data, payload.getData(), payload.getSize());
    packet->length = static_cast<uint16_t>(payload.getSize());

    // csp_send() is void in v2 and takes ownership; a tx increment is the only evidence it reached an interface.
    csp_send(conn, packet);
    csp_close(conn);

    if (cspTxTotal() == txBefore) {
        this->log_WARNING_HI_SEND_FAILED(node, cspPort, Fw::String("no interface transmitted it"));
        return CspStatus::CSP_NOT_SENT;
    }
    this->log_WARNING_HI_SEND_FAILED_ThrottleClear();
    return CspStatus::CSP_OK;
#else
    (void)node;
    (void)cspPort;
    (void)payload;
    return CspStatus::CSP_ERROR;
#endif
}

Roci::CspStatus CspInterface ::cspTransact_handler(FwIndexType portNum,
                                                   U8 node,
                                                   U8 cspPort,
                                                   Fw::Buffer& txPayload,
                                                   Fw::Buffer& rxPayload) {
#ifdef BAC_HAS_LIBCSP
    // Fw::Buffer carries its writable capacity in size. Preserve it before
    // clearing the logical response length for the caller.
    const U32 rxCapacity = static_cast<U32>(rxPayload.getSize());
    rxPayload.setSize(0);
    if (!m_cspInitialized) {
        return CspStatus::CSP_ERROR;
    }

    csp_conn_t* conn = csp_connect(CSP_PRIO_NORM, node, cspPort, CSP_TIMEOUT_MS, CSP_O_NONE);
    if (conn == nullptr) {
        this->log_WARNING_HI_SEND_FAILED(node, cspPort, Fw::String("connect failed"));
        return CspStatus::CSP_ERROR;
    }

    if (txPayload.getSize() > sizeof(csp_packet_t::data)) {
        csp_close(conn);
        this->log_WARNING_HI_SEND_FAILED(node, cspPort, Fw::String("payload exceeds packet capacity"));
        return CspStatus::CSP_ERROR;
    }

    csp_packet_t* packet = csp_buffer_get(txPayload.getSize());
    if (packet == nullptr) {
        csp_close(conn);
        this->log_WARNING_HI_SEND_FAILED(node, cspPort, Fw::String("buffer alloc failed"));
        return CspStatus::CSP_ERROR;
    }

    std::memcpy(packet->data, txPayload.getData(), txPayload.getSize());
    packet->length = static_cast<uint16_t>(txPayload.getSize());
    csp_send(conn, packet);

    // The MCU services reply on the same connection (see command.c / param.c
    // on the small-node side); block for that single reply.
    csp_packet_t* reply = csp_read(conn, CSP_TIMEOUT_MS);
    if (reply == nullptr) {
        csp_close(conn);
        return CspStatus::CSP_ERROR;
    }

    if (reply->length > rxCapacity) {
        this->log_WARNING_HI_SEND_FAILED(node, cspPort, Fw::String("reply larger than the caller buffer"));
        csp_buffer_free(reply);
        csp_close(conn);
        return CspStatus::CSP_ERROR;
    }

    std::memcpy(rxPayload.getData(), reply->data, reply->length);
    rxPayload.setSize(reply->length);
    csp_buffer_free(reply);
    csp_close(conn);
    this->log_WARNING_HI_SEND_FAILED_ThrottleClear();
    return CspStatus::CSP_OK;
#else
    (void)node;
    (void)cspPort;
    (void)txPayload;
    rxPayload.setSize(0);
    return CspStatus::CSP_ERROR;
#endif
}

}  // namespace Roci
