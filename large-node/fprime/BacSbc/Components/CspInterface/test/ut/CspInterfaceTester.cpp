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
