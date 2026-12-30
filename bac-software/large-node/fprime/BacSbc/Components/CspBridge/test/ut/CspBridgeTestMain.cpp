/* SPDX-License-Identifier: Apache-2.0 */

// ----------------------------------------------------------------------
// CspBridgeTestMain.cpp
// ----------------------------------------------------------------------

#include "CspBridgeTester.hpp"

TEST(WireFormat, BuildersAndParsers) {
    BacSbc::CspBridgeTester tester;
    tester.test_wire_formats();
}

TEST(Decode, HkPerNodeChannels) {
    BacSbc::CspBridgeTester tester;
    tester.test_hk_decode();
}

TEST(Decode, PowerAlertUnits) {
    BacSbc::CspBridgeTester tester;
    tester.test_power_alert_units();
}

TEST(Decode, ShortPackets) {
    BacSbc::CspBridgeTester tester;
    tester.test_short_packets();
}

TEST(Fdir, HeartbeatLossRecovery) {
    BacSbc::CspBridgeTester tester;
    tester.test_heartbeat_loss_recovery();
}

TEST(Fdir, AliveBit) {
    BacSbc::CspBridgeTester tester;
    tester.test_alive_bit();
}

TEST(Fdir, HeartbeatUntrackedAddress) {
    BacSbc::CspBridgeTester tester;
    tester.test_heartbeat_untracked_address();
}

TEST(Fdir, OutsideMcuNode) {
    BacSbc::CspBridgeTester tester;
    tester.test_outside_mcu_node();
}

TEST(Uplink, SendMcuCmdOk) {
    BacSbc::CspBridgeTester tester;
    tester.test_send_mcu_cmd_ok();
}

TEST(Uplink, SendMcuCmdRefused) {
    BacSbc::CspBridgeTester tester;
    tester.test_send_mcu_cmd_refused();
}

TEST(Uplink, SendMcuCmdNoReply) {
    BacSbc::CspBridgeTester tester;
    tester.test_send_mcu_cmd_no_reply();
}

TEST(Uplink, SetMcuTimeOk) {
    BacSbc::CspBridgeTester tester;
    tester.test_set_mcu_time_ok();
}

TEST(Uplink, SetMcuTimeBelowFloor) {
    BacSbc::CspBridgeTester tester;
    tester.test_set_mcu_time_below_floor();
}

TEST(Uplink, AutoTimeSync) {
    BacSbc::CspBridgeTester tester;
    tester.test_auto_time_sync();
}

TEST(Uplink, TimeResyncOnReboot) {
    BacSbc::CspBridgeTester tester;
    tester.test_time_resync_on_reboot();
}

TEST(Uplink, SendMcuSync) {
    BacSbc::CspBridgeTester tester;
    tester.test_send_mcu_sync();
}

TEST(Uplink, ReadMcuParam) {
    BacSbc::CspBridgeTester tester;
    tester.test_read_mcu_param();
}

TEST(Alerts, FdirAlert) {
    BacSbc::CspBridgeTester tester;
    tester.test_fdir_alert();
}

TEST(Alerts, PowerAlert) {
    BacSbc::CspBridgeTester tester;
    tester.test_power_alert();
}

TEST(Alerts, UnknownValuesAreErrors) {
    BacSbc::CspBridgeTester tester;
    tester.test_alert_validation();
}

TEST(Downlink, HeartbeatCounts) {
    BacSbc::CspBridgeTester tester;
    tester.test_heartbeat_counts();
}


int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
