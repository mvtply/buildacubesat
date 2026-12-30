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

TEST(Imu, ReportAfterTick) {
    BacSbc::HkCollectorTester tester;
    tester.test_report_after_tick();
}

TEST(Imu, RestreamAfterSilence) {
    BacSbc::HkCollectorTester tester;
    tester.test_restream_after_silence();
}

TEST(Imu, ResetComplete) {
    BacSbc::HkCollectorTester tester;
    tester.test_reset_complete();
}

TEST(Imu, ReportDuringSetFeature) {
    BacSbc::HkCollectorTester tester;
    tester.test_report_during_set_feature();
}

TEST(Imu, LongestTrace) {
    BacSbc::HkCollectorTester tester;
    tester.test_longest_trace();
}

TEST(Imu, WrongChannel) {
    BacSbc::HkCollectorTester tester;
    tester.test_wrong_channel();
}

TEST(Imu, CycleThrottle) {
    BacSbc::HkCollectorTester tester;
    tester.test_cycle_throttle();
}

TEST(Commands, ResetAndPoll) {
    BacSbc::HkCollectorTester tester;
    tester.test_commands();
}

TEST(CpuTemp, Reads) {
    BacSbc::HkCollectorTester tester;
    tester.test_cpu_temp();
}

TEST(CpuTemp, Missing) {
    BacSbc::HkCollectorTester tester;
    tester.test_cpu_temp_missing();
}

TEST(CpuTemp, Garbage) {
    BacSbc::HkCollectorTester tester;
    tester.test_cpu_temp_garbage();
}

TEST(CpuTemp, NotCpuZone) {
    BacSbc::HkCollectorTester tester;
    tester.test_cpu_zone_not_cpu();
}

TEST(CpuTemp, LateZone) {
    BacSbc::HkCollectorTester tester;
    tester.test_cpu_zone_late();
}

TEST(CpuTemp, FailsWithTheImu) {
    BacSbc::HkCollectorTester tester;
    tester.test_cpu_and_imu_fail();
}

int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
