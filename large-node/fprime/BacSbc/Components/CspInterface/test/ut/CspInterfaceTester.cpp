/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  CspInterfaceTester.cpp
// \brief  cpp file for CspInterface unit tests
// ======================================================================

#include "CspInterfaceTester.hpp"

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
}

}  // namespace

CspInterfaceTester ::CspInterfaceTester()
    : CspInterfaceGTestBase("Tester", CspInterfaceTester::MAX_HISTORY_SIZE), component("CspInterface") {
    this->initComponents();
    this->connectPorts();
    cspOnce();
    this->component.m_cspInitialized = true;
}

CspInterfaceTester ::~CspInterfaceTester() {}

CspStatus CspInterfaceTester ::sendOne() {
    U8 data[1] = {0};
    Fw::Buffer payload(data, sizeof(data));
    return this->invoke_to_cspSend(0, BAC_NODE_EPS, BAC_PORT_TIME, payload);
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

    ASSERT_TLM_SIZE(6);
    ASSERT_TLM_canTx(0, 101U);
    ASSERT_TLM_canTxError(0, 2U);
    ASSERT_TLM_canDrop(0, 3U);
    ASSERT_TLM_canRx(0, 404U);
    ASSERT_TLM_canRxError(0, 5U);
    ASSERT_TLM_canFrame(0, 6U);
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

}  // namespace Roci
