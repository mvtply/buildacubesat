/* SPDX-License-Identifier: Apache-2.0 */

// ----------------------------------------------------------------------
// HkCollectorTestMain.cpp
// ----------------------------------------------------------------------

#include "HkCollectorTester.hpp"

TEST(Imu, BootAndStream) {
    BacSbc::HkCollectorTester tester;
    tester.test_boot_and_stream();
}

TEST(Imu, NewestReportWins) {
    BacSbc::HkCollectorTester tester;
    tester.test_newest_report_wins();
}

TEST(Imu, LongPacketFragment) {
    BacSbc::HkCollectorTester tester;
    tester.test_long_packet_fragment();
}

TEST(Imu, SilentPart) {
    BacSbc::HkCollectorTester tester;
    tester.test_silent_part();
}

TEST(Imu, SpiError) {
    BacSbc::HkCollectorTester tester;
    tester.test_spi_error();
}

TEST(Imu, PinsNotOpen) {
    BacSbc::HkCollectorTester tester;
    tester.test_pins_not_open();
}

TEST(Imu, RestreamAfterReset) {
    BacSbc::HkCollectorTester tester;
    tester.test_restream_after_reset();
}

TEST(Imu, WrongChannel) {
    BacSbc::HkCollectorTester tester;
    tester.test_wrong_channel();
}

TEST(Commands, ResetAndPoll) {
    BacSbc::HkCollectorTester tester;
    tester.test_commands();
}

int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
