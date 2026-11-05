/* SPDX-License-Identifier: Apache-2.0 */

// ----------------------------------------------------------------------
// CspInterfaceTestMain.cpp
// ----------------------------------------------------------------------

#include "CspInterfaceTester.hpp"

TEST(Send, NoRouteIsNotSent) {
    Roci::CspInterfaceTester tester;
    tester.test_no_route_is_not_sent();
}

TEST(Send, InterfaceFailureIsNotSent) {
    Roci::CspInterfaceTester tester;
    tester.test_interface_failure_is_not_sent();
}

TEST(Send, TransmittedIsOk) {
    Roci::CspInterfaceTester tester;
    tester.test_transmitted_is_ok();
}

TEST(Send, FailuresThrottleAndRearm) {
    Roci::CspInterfaceTester tester;
    tester.test_failures_throttle_and_rearm();
}

int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
