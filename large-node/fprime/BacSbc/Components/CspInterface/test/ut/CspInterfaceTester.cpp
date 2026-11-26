/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  CspInterfaceTester.cpp
// \brief  cpp file for CspInterface unit tests
// ======================================================================

#include "CspInterfaceTester.hpp"

#include <linux/can.h>
#include <linux/can/error.h>
#include <sys/socket.h>
#include <unistd.h>

extern "C" {
#include <csp/csp.h>
#include <csp/csp_iflist.h>

#include <bac/csp_ports.h>
#include <bac/node_ids.h>
}

namespace Roci {

namespace {

bool stubDriverAccepts = true;

int stubNexthop(csp_iface_t* iface, uint16_t via, csp_packet_t* packet, int from_me) {
    (void)iface;
    (void)via;
    (void)from_me;
    if (!stubDriverAccepts) {
        return CSP_ERR_TX;
    }
    csp_buffer_free(packet);
    return CSP_ERR_NONE;
}

csp_iface_t stubIface = {};
csp_iface_t stubIface2 = {};

//! libcsp state is process global: one csp_init() and one interface for every test.
void cspOnce() {
    static bool done = false;
    if (done) {
        return;
    }
    done = true;
    csp_init();
    stubIface.name = "STUB";
    stubIface.addr = BAC_NODE_SBC;
    stubIface.nexthop = stubNexthop;
    (void)csp_iflist_add(&stubIface);
    stubIface2.name = "STUB2";
    stubIface2.addr = BAC_NODE_SBC;
    stubIface2.nexthop = stubNexthop;
    (void)csp_iflist_add(&stubIface2);
}

}  // namespace

CspInterfaceTester ::CspInterfaceTester()
    : CspInterfaceGTestBase("Tester", CspInterfaceTester::MAX_HISTORY_SIZE), component("CspInterface") {
    this->initComponents();
    this->connectPorts();
    cspOnce();
    this->component.m_cspInitialized = true;
    stubIface2.is_default = 0;
}

CspInterfaceTester ::~CspInterfaceTester() {
    if (m_injectSock >= 0) {
        (void)::close(m_injectSock);
    }
}

CspStatus CspInterfaceTester ::sendOne() {
    U8 data[1] = {0};
    Fw::Buffer payload(data, sizeof(data));
    return this->invoke_to_cspSend(0, BAC_NODE_EPS, BAC_PORT_TIME, payload);
}

void CspInterfaceTester ::openWatch() {
    int fds[2] = {-1, -1};
    ASSERT_EQ(::socketpair(AF_UNIX, SOCK_DGRAM, 0, fds), 0);
    this->component.m_busOffSock = fds[0];
    m_injectSock = fds[1];
}

void CspInterfaceTester ::inject(U32 canId) {
    struct can_frame frame = {};
    frame.can_id = canId;
    ASSERT_EQ(::send(m_injectSock, &frame, sizeof(frame), 0), static_cast<ssize_t>(sizeof(frame)));
}

// ----------------------------------------------------------------------
// Tests
// ----------------------------------------------------------------------

void CspInterfaceTester ::test_no_route_is_not_sent() {
    stubIface.is_default = 0;

    EXPECT_EQ(this->sendOne(), CspStatus::CSP_NOT_SENT);
    ASSERT_EVENTS_SEND_FAILED_SIZE(1);
    ASSERT_EVENTS_SEND_FAILED(0, BAC_NODE_EPS, BAC_PORT_TIME, "no interface transmitted it");
}

void CspInterfaceTester ::test_sched_writes_the_can_counters() {
    stubIface.tx = 101U;
    stubIface.tx_error = 2U;
    stubIface.drop = 3U;
    stubIface.rx = 404U;
    stubIface.rx_error = 5U;
    stubIface.frame = 6U;
    this->component.m_canIface = &stubIface;

    this->invoke_to_schedIn(0, 0);

    ASSERT_TLM_SIZE(7);
    ASSERT_TLM_canTx(0, 101U);
    ASSERT_TLM_canTxError(0, 2U);
    ASSERT_TLM_canDrop(0, 3U);
    ASSERT_TLM_canRx(0, 404U);
    ASSERT_TLM_canRxError(0, 5U);
    ASSERT_TLM_canFrame(0, 6U);
    ASSERT_TLM_canRoute(0, 1);
}

void CspInterfaceTester ::test_sched_without_an_interface_writes_nothing() {
    this->component.m_canIface = nullptr;

    this->invoke_to_schedIn(0, 0);

    ASSERT_TLM_SIZE(0);
}

void CspInterfaceTester ::test_interface_failure_is_not_sent() {
    stubIface.is_default = 1;
    stubDriverAccepts = false;
    const uint32_t errors = stubIface.tx_error;

    EXPECT_EQ(this->sendOne(), CspStatus::CSP_NOT_SENT);
    EXPECT_EQ(stubIface.tx_error, errors + 1U);
    ASSERT_EVENTS_SEND_FAILED_SIZE(1);
}

void CspInterfaceTester ::test_transmitted_is_ok() {
    stubIface.is_default = 1;
    stubDriverAccepts = true;
    const uint32_t sent = stubIface.tx;

    EXPECT_EQ(this->sendOne(), CspStatus::CSP_OK);
    EXPECT_EQ(stubIface.tx, sent + 1U);
    ASSERT_EVENTS_SIZE(0);
}

void CspInterfaceTester ::test_failures_throttle_and_rearm() {
    const U32 throttle = CspInterfaceComponentBase::EVENTID_SEND_FAILED_THROTTLE;

    stubIface.is_default = 0;
    for (U32 i = 0; i < throttle + 2U; i++) {
        EXPECT_EQ(this->sendOne(), CspStatus::CSP_NOT_SENT);
    }
    ASSERT_EVENTS_SEND_FAILED_SIZE(throttle);

    stubIface.is_default = 1;
    stubDriverAccepts = true;
    EXPECT_EQ(this->sendOne(), CspStatus::CSP_OK);

    stubIface.is_default = 0;
    EXPECT_EQ(this->sendOne(), CspStatus::CSP_NOT_SENT);
    ASSERT_EVENTS_SEND_FAILED_SIZE(throttle + 1U);
}

void CspInterfaceTester ::test_sched_writes_both_interfaces() {
    stubIface2.tx = 7U;
    stubIface2.tx_error = 8U;
    stubIface2.drop = 9U;
    stubIface2.rx = 10U;
    stubIface2.rx_error = 11U;
    stubIface2.frame = 12U;
    this->component.m_canIface = &stubIface;
    this->component.m_can2Iface = &stubIface2;

    this->invoke_to_schedIn(0, 0);

    ASSERT_TLM_SIZE(13);
    ASSERT_TLM_canRoute(0, 1);
    ASSERT_TLM_can2Tx(0, 7U);
    ASSERT_TLM_can2TxError(0, 8U);
    ASSERT_TLM_can2Drop(0, 9U);
    ASSERT_TLM_can2Rx(0, 10U);
    ASSERT_TLM_can2RxError(0, 11U);
    ASSERT_TLM_can2Frame(0, 12U);
}

void CspInterfaceTester ::test_bus_off_fails_over() {
    stubIface.is_default = 1;
    stubDriverAccepts = true;
    this->component.m_canIface = &stubIface;
    this->component.m_can2Iface = &stubIface2;
    this->component.m_canName = "can-a";
    this->component.m_can2Name = "can-b";
    this->openWatch();

    this->inject(CAN_ERR_FLAG | CAN_ERR_BUSOFF);
    this->invoke_to_schedIn(0, 0);

    ASSERT_EVENTS_BUS_OFF_SIZE(1);
    ASSERT_EVENTS_BUS_OFF(0, "can-a");
    ASSERT_EVENTS_FAILOVER_SIZE(1);
    ASSERT_EVENTS_FAILOVER(0, "can-b");
    EXPECT_EQ(stubIface.is_default, 0);
    EXPECT_EQ(stubIface2.is_default, 1);
    ASSERT_TLM_canRoute(0, 2);

    // Sends now leave on CAN 2
    const uint32_t onCan1 = stubIface.tx;
    const uint32_t onCan2 = stubIface2.tx;
    EXPECT_EQ(this->sendOne(), CspStatus::CSP_OK);
    EXPECT_EQ(stubIface.tx, onCan1);
    EXPECT_EQ(stubIface2.tx, onCan2 + 1U);

    // For good: the watch closed, so a later tick reads nothing and the route stays
    EXPECT_EQ(this->component.m_busOffSock, -1);
    this->clearHistory();
    this->invoke_to_schedIn(0, 0);
    ASSERT_EVENTS_SIZE(0);
    ASSERT_TLM_canRoute(0, 2);
    EXPECT_EQ(stubIface2.is_default, 1);
}

void CspInterfaceTester ::test_other_frames_keep_the_route() {
    stubIface.is_default = 1;
    this->component.m_canIface = &stubIface;
    this->component.m_can2Iface = &stubIface2;
    this->openWatch();

    this->inject(CAN_ERR_FLAG | CAN_ERR_CRTL);
    this->inject(0x123U);
    this->invoke_to_schedIn(0, 0);

    ASSERT_EVENTS_SIZE(0);
    ASSERT_TLM_canRoute(0, 1);
    EXPECT_EQ(stubIface.is_default, 1);
    EXPECT_EQ(stubIface2.is_default, 0);
}

void CspInterfaceTester ::test_bus_off_without_can2() {
    stubIface.is_default = 1;
    this->component.m_canIface = &stubIface;
    this->component.m_canName = "can-a";
    this->openWatch();

    this->inject(CAN_ERR_FLAG | CAN_ERR_BUSOFF);
    this->invoke_to_schedIn(0, 0);

    ASSERT_EVENTS_BUS_OFF_SIZE(1);
    ASSERT_EVENTS_BUS_OFF(0, "can-a");
    ASSERT_EVENTS_FAILOVER_SIZE(0);
    ASSERT_TLM_canRoute(0, 1);
    EXPECT_EQ(stubIface.is_default, 1);

    // A lasting fault raises a bus off on every tick: the event stops at its throttle
    const U32 throttle = CspInterfaceComponentBase::EVENTID_BUS_OFF_THROTTLE;
    for (U32 i = 1; i < throttle + 2U; i++) {
        this->inject(CAN_ERR_FLAG | CAN_ERR_BUSOFF);
        this->invoke_to_schedIn(0, 0);
    }
    ASSERT_EVENTS_BUS_OFF_SIZE(throttle);
    EXPECT_EQ(stubIface.is_default, 1);

    // A tick with no bus off re-arms it
    this->invoke_to_schedIn(0, 0);
    this->inject(CAN_ERR_FLAG | CAN_ERR_BUSOFF);
    this->invoke_to_schedIn(0, 0);
    ASSERT_EVENTS_BUS_OFF_SIZE(throttle + 1U);
}

void CspInterfaceTester ::test_watch_needs_an_interface() {
    EXPECT_EQ(CspInterface::openBusOffWatch("nocan9"), -1);
    // lo is no CAN device: socket() or bind() refuses it, depending on the kernel
    EXPECT_EQ(CspInterface::openBusOffWatch("lo"), -1);
}

void CspInterfaceTester ::test_can2_absent() {
    this->component.openCan2("nocan9");

    ASSERT_EVENTS_CAN2_ABSENT_SIZE(1);
    ASSERT_EVENTS_CAN2_ABSENT(0, "nocan9");
    ASSERT_EVENTS_TRANSPORT_ERROR_SIZE(0);
    EXPECT_EQ(this->component.m_can2Iface, nullptr);
}

}  // namespace Roci
