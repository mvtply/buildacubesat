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

TEST(Telemetry, SchedWritesTheCanCounters) {
    Roci::CspInterfaceTester tester;
    tester.test_sched_writes_the_can_counters();
}

TEST(Telemetry, SchedWithoutAnInterfaceWritesNothing) {
    Roci::CspInterfaceTester tester;
    tester.test_sched_without_an_interface_writes_nothing();
}

TEST(Telemetry, SchedWritesBothInterfaces) {
    Roci::CspInterfaceTester tester;
    tester.test_sched_writes_both_interfaces();
}

TEST(Failover, BusOffFailsOver) {
    Roci::CspInterfaceTester tester;
    tester.test_bus_off_fails_over();
}

TEST(Failover, OtherFramesKeepTheRoute) {
    Roci::CspInterfaceTester tester;
    tester.test_other_frames_keep_the_route();
}

TEST(Failover, BusOffWithoutCan2) {
    Roci::CspInterfaceTester tester;
    tester.test_bus_off_without_can2();
}

TEST(Failover, WatchNeedsAnInterface) {
    Roci::CspInterfaceTester tester;
    tester.test_watch_needs_an_interface();
}

TEST(Failover, Can2Absent) {
    Roci::CspInterfaceTester tester;
    tester.test_can2_absent();
}

int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
