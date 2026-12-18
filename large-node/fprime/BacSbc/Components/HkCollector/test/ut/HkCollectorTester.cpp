/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  HkCollectorTester.cpp
// \brief  cpp file for HkCollector unit tests
// ======================================================================

#include "HkCollectorTester.hpp"

#include <unistd.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace BacSbc {

namespace {
// SHTP constants mirrored from HkCollector.cpp (CEVA SH-2 reference manual).
constexpr U8 UT_SHTP_CH_COMMAND = 0;
constexpr U8 UT_SHTP_CH_EXECUTABLE = 1;
constexpr U8 UT_SHTP_CH_CONTROL = 2;
constexpr U8 UT_SHTP_CH_REPORTS = 3;
constexpr U8 UT_SH2_SET_FEATURE_CMD = 0xFD;
constexpr U8 UT_SH2_BASE_TIMESTAMP = 0xFB;
constexpr U8 UT_SH2_TIMESTAMP_REBASE = 0xFA;
constexpr U8 UT_SH2_REPORT_ROT_VECTOR = 0x05;
constexpr U32 UT_ROT_VECTOR_LEN = 14;
constexpr U32 UT_ADVERTISEMENT_LEN = 276;
// The polls a cycle may spend waiting for a report, from HkCollector.cpp, and the ones around them.
constexpr U32 UT_REPORT_POLLS = 250;
constexpr U32 UT_POLLS_AROUND = 4;

U32 shtpLength(const U8* buf) {
    return (static_cast<U32>(buf[0]) | (static_cast<U32>(buf[1]) << 8)) & 0x7FFFU;
}

//! One rotation-vector report at out, from q = {i, j, k, real}.
void putRotationVector(U8* out, U8 seq, const I16* q) {
    out[0] = UT_SH2_REPORT_ROT_VECTOR;
    out[1] = seq;
    for (U32 i = 0; i < 4; ++i) {
        const U16 v = static_cast<U16>(q[i]);
        out[4 + 2 * i] = static_cast<U8>(v & 0xFFU);
        out[5 + 2 * i] = static_cast<U8>(v >> 8);
    }
}
}  // namespace

HkCollectorTester ::HkCollectorTester()
    : HkCollectorGTestBase("Tester", HkCollectorTester::MAX_HISTORY_SIZE), component("HkCollector") {
    this->initComponents();
    this->connectPorts();
    // Each test starts with a zone at 48.312 C, so bit 3 of sensorStatus is set unless it says otherwise.
    (void)std::snprintf(m_zoneDir, sizeof m_zoneDir, "%s", "/tmp/hkcpu.XXXXXX");
    FW_ASSERT(::mkdtemp(m_zoneDir) != nullptr);
    this->writeZone("type", "cpu-thermal\n");
    this->writeZone("temp", "48312\n");
    (void)std::snprintf(this->component.m_cpuZoneDir, sizeof this->component.m_cpuZoneDir, "%s", m_zoneDir);
}

HkCollectorTester ::~HkCollectorTester() {
    this->removeZone("type");
    this->removeZone("temp");
    (void)::rmdir(m_zoneDir);
}

// Out-of-line definitions: the gtest assertion macros bind these by const
// reference (ODR-use), which C++14 in-class constexpr members do not satisfy.
constexpr U32 HkCollectorTester::IMU_PACKETS_MAX;
constexpr U32 HkCollectorTester::IMU_PACKET_SIZE;
constexpr U32 HkCollectorTester::IMU_READ_SIZE;

// ----------------------------------------------------------------------
// Simulated BNO086
// ----------------------------------------------------------------------

Drv::SpiStatus HkCollectorTester ::from_imuSpi_handler(FwIndexType portNum,
                                                       Fw::Buffer& writeBuffer,
                                                       Fw::Buffer& readBuffer) {
    // Drv::LinuxSpiDriver asserts on buffers of different sizes.
    EXPECT_EQ(writeBuffer.getSize(), readBuffer.getSize());
    if (!m_spiOk) {
        return Drv::SpiStatus::SPI_WRITE_ERR;
    }
    const U8* tx = writeBuffer.getData();
    U8* rx = readBuffer.getData();
    const U32 size = static_cast<U32>(readBuffer.getSize());
    const bool talking = m_alive && m_booted;

    const U32 hostLen = shtpLength(tx);
    if (hostLen == 0) {
        ++m_reads;
        m_oddReads += (size == IMU_READ_SIZE) ? 0U : 1U;
    }
    if (talking && (hostLen >= 21U) && (hostLen <= size) && (tx[2] == UT_SHTP_CH_CONTROL) &&
        (tx[4] == UT_SH2_SET_FEATURE_CMD) && (tx[5] == UT_SH2_REPORT_ROT_VECTOR)) {
        ++m_setFeatures;
        m_setFeatureLen = hostLen;
        m_setFeatureInterval = static_cast<U32>(tx[9]) | (static_cast<U32>(tx[10]) << 8) |
                               (static_cast<U32>(tx[11]) << 16) | (static_cast<U32>(tx[12]) << 24);
    }

    std::memset(rx, 0, size);
    if (!talking || (m_packetCount == 0)) {
        return Drv::SpiStatus::SPI_OK;
    }
    U8* front = m_packets[m_packetHead];
    const U32 len = m_packetLen[m_packetHead];
    const U32 n = (size < len) ? size : len;
    std::memcpy(rx, front, n);
    if (n < len) {
        // What a short transfer leaves waits behind a continuation header.
        const U32 sent = (n > 4U) ? (n - 4U) : 0U;
        const U32 rest = len - 4U - sent;
        std::memmove(front + 4, front + 4 + sent, rest);
        const U32 restLen = rest + 4U;
        front[0] = static_cast<U8>(restLen & 0xFFU);
        front[1] = static_cast<U8>(((restLen >> 8) & 0x7FU) | 0x80U);
        m_packetLen[m_packetHead] = restLen;
    } else {
        m_packetHead = (m_packetHead + 1U) % IMU_PACKETS_MAX;
        --m_packetCount;
    }
    return Drv::SpiStatus::SPI_OK;
}

Drv::GpioStatus HkCollectorTester ::from_imuInt_handler(FwIndexType portNum, Fw::Logic& state) {
    if (!m_gpioOk) {
        return Drv::GpioStatus::NOT_OPENED;
    }
    ++m_intPolls;
    if ((m_lateReportPolls > 0) && (--m_lateReportPolls == 0)) {
        this->queueRotationVector(m_lateQuat[0], m_lateQuat[1], m_lateQuat[2], m_lateQuat[3]);
    }
    const bool wakeAnswer = (m_wake == Fw::Logic::LOW) && m_answersWake;
    const bool low = m_alive && m_booted && ((m_packetCount > 0) || wakeAnswer);
    state = low ? Fw::Logic::LOW : Fw::Logic::HIGH;
    return Drv::GpioStatus::OP_OK;
}

Drv::GpioStatus HkCollectorTester ::from_imuReset_handler(FwIndexType portNum, const Fw::Logic& state) {
    if (!m_gpioOk) {
        return Drv::GpioStatus::NOT_OPENED;
    }
    if (state == Fw::Logic::LOW) {
        m_booted = false;
        m_packetHead = 0;
        m_packetCount = 0;
    } else if ((m_reset == Fw::Logic::LOW) && (m_wake == Fw::Logic::HIGH)) {
        // PS0/WAKE high through reset boots the part in SPI mode.
        m_booted = true;
        ++m_releases;
        if (m_bootTraffic) {
            U8 advertisement[UT_ADVERTISEMENT_LEN];
            std::memset(advertisement, UT_SH2_REPORT_ROT_VECTOR, sizeof(advertisement));
            this->queuePacket(UT_SHTP_CH_COMMAND, advertisement, sizeof(advertisement));
            const U8 resetComplete[1] = {0x01};
            this->queuePacket(UT_SHTP_CH_EXECUTABLE, resetComplete, sizeof(resetComplete));
            const U8 initResponse[16] = {0xF1, 0x84};
            this->queuePacket(UT_SHTP_CH_CONTROL, initResponse, sizeof(initResponse));
        }
    }
    m_reset = state;
    return Drv::GpioStatus::OP_OK;
}

Drv::GpioStatus HkCollectorTester ::from_imuWake_handler(FwIndexType portNum, const Fw::Logic& state) {
    if (!m_gpioOk) {
        return Drv::GpioStatus::NOT_OPENED;
    }
    m_wake = state;
    return Drv::GpioStatus::OP_OK;
}

void HkCollectorTester ::cycle() {
    this->invoke_to_schedIn(0, 0);
    (void)this->component.doDispatch();
}

void HkCollectorTester ::bootPart() {
    this->cycle();
    this->cycle();
    ASSERT_EQ(m_releases, 1U);
    ASSERT_EQ(m_setFeatures, 1U);
    this->clearHistory();
}

void HkCollectorTester ::queuePacket(U8 channel, const U8* cargo, U32 cargoLen) {
    ASSERT_LT(m_packetCount, IMU_PACKETS_MAX);
    ASSERT_LE(cargoLen + 4U, IMU_PACKET_SIZE);
    const U32 slot = (m_packetHead + m_packetCount) % IMU_PACKETS_MAX;
    U8* packet = m_packets[slot];
    const U32 len = cargoLen + 4U;
    packet[0] = static_cast<U8>(len & 0xFFU);
    packet[1] = static_cast<U8>((len >> 8) & 0x7FU);
    packet[2] = channel;
    packet[3] = static_cast<U8>(slot);
    std::memcpy(packet + 4, cargo, cargoLen);
    m_packetLen[slot] = len;
    ++m_packetCount;
}

void HkCollectorTester ::queueRotationVectors(const I16 (*quats)[4], U32 count) {
    U8 cargo[IMU_PACKET_SIZE] = {0};
    cargo[0] = UT_SH2_BASE_TIMESTAMP;
    U32 off = 5;
    for (U32 i = 0; i < count; ++i) {
        putRotationVector(&cargo[off], static_cast<U8>(i), quats[i]);
        off += UT_ROT_VECTOR_LEN;
    }
    this->queuePacket(UT_SHTP_CH_REPORTS, cargo, off);
}

void HkCollectorTester ::queueRotationVector(I16 x, I16 y, I16 z, I16 w) {
    const I16 quat[1][4] = {{x, y, z, w}};
    this->queueRotationVectors(quat, 1);
}

void HkCollectorTester ::streamCycle() {
    this->queueRotationVector(0, 0, 0, 16384);
    this->cycle();
}

void HkCollectorTester ::writeZone(const char* name, const char* text) {
    char path[HkCollector::CPU_ZONE_DIR_SIZE + 8];
    (void)std::snprintf(path, sizeof path, "%s/%s", m_zoneDir, name);
    std::FILE* const file = std::fopen(path, "w");
    ASSERT_NE(file, nullptr);
    ASSERT_GE(std::fputs(text, file), 0);
    ASSERT_EQ(std::fclose(file), 0);
}

void HkCollectorTester ::removeZone(const char* name) {
    char path[HkCollector::CPU_ZONE_DIR_SIZE + 8];
    (void)std::snprintf(path, sizeof path, "%s/%s", m_zoneDir, name);
    (void)std::remove(path);
}

// ----------------------------------------------------------------------
// Tests
// ----------------------------------------------------------------------

void HkCollectorTester ::test_boot_and_stream() {
    m_bootTraffic = true;

    // Cycle 1: NRST released with WAKE high, and the part queues its boot traffic
    this->cycle();
    ASSERT_EQ(m_releases, 1U);
    ASSERT_EQ(m_packetCount, 3U);
    ASSERT_TLM_sensorStatus(0, 0x8);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    ASSERT_EVENTS_IMU_CYCLE_SIZE(0);

    // Cycle 2: the boot traffic drained, then one Set Feature for a 5 Hz rotation vector
    this->cycle();
    ASSERT_EQ(m_packetCount, 0U);
    ASSERT_EQ(m_setFeatures, 1U);
    ASSERT_EQ(m_setFeatureLen, 21U);
    ASSERT_EQ(m_setFeatureInterval, 200000U);
    ASSERT_TRUE(m_wake == Fw::Logic::HIGH);
    ASSERT_TLM_imuQuatW_SIZE(0);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    ASSERT_EVENTS_IMU_CYCLE_SIZE(1);
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::LOW, 3, 0, "0/05 1/01 2/F1 SF");
    this->clearHistory();

    // Cycle 3: the stream runs
    this->queueRotationVector(1000, -2000, 3000, 16384);
    this->cycle();
    ASSERT_TLM_imuQuatX(0, 1000);
    ASSERT_TLM_imuQuatY(0, -2000);
    ASSERT_TLM_imuQuatZ(0, 3000);
    ASSERT_TLM_imuQuatW(0, 16384);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_TLM_imuTemp_SIZE(0);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
    ASSERT_EVENTS_IMU_CYCLE_SIZE(0);
    ASSERT_EQ(m_setFeatures, 1U);

    // Every read took a whole packet in one transfer
    ASSERT_EQ(m_reads, 4U);
    ASSERT_EQ(m_oddReads, 0U);
}

void HkCollectorTester ::test_newest_report_wins() {
    this->bootPart();

    // One packet with two reports and a Timestamp Rebase between them, then a second packet
    U8 cargo[5 + 14 + 5 + 14] = {0};
    cargo[0] = UT_SH2_BASE_TIMESTAMP;
    const I16 first[4] = {11, 22, 33, 44};
    putRotationVector(&cargo[5], 0, first);
    cargo[19] = UT_SH2_TIMESTAMP_REBASE;
    const I16 second[4] = {55, 66, 77, 88};
    putRotationVector(&cargo[24], 1, second);
    this->queuePacket(UT_SHTP_CH_REPORTS, cargo, sizeof(cargo));
    this->queueRotationVector(1234, -1234, 4321, 16384);

    this->cycle();
    ASSERT_TLM_imuQuatX(0, 1234);
    ASSERT_TLM_imuQuatY(0, -1234);
    ASSERT_TLM_imuQuatZ(0, 4321);
    ASSERT_TLM_imuQuatW(0, 16384);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::LOW, 2, 3, "3/FB 3/FB");
    ASSERT_EQ(m_packetCount, 0U);
    this->clearHistory();

    // Within one packet the last report wins, and one read with two rotation vectors is a normal cycle
    this->queuePacket(UT_SHTP_CH_REPORTS, cargo, sizeof(cargo));
    const U32 reads = m_reads;
    this->cycle();
    ASSERT_EQ(m_reads, reads + 1U);
    ASSERT_TLM_imuQuatX(0, 55);
    ASSERT_TLM_imuQuatW(0, 88);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_EVENTS_IMU_CYCLE_SIZE(0);
}

void HkCollectorTester ::test_long_packet_fragment() {
    this->bootPart();

    // 28 reports after a Base Timestamp Reference: 401 bytes, more than one read takes
    U8 cargo[5 + 28 * 14] = {0};
    cargo[0] = UT_SH2_BASE_TIMESTAMP;
    for (U32 i = 0; i < 28; ++i) {
        const I16 quat[4] = {static_cast<I16>(100 + i), static_cast<I16>(200 + i), static_cast<I16>(300 + i),
                             static_cast<I16>(400 + i)};
        putRotationVector(&cargo[5 + 14 * i], static_cast<U8>(i), quat);
    }
    // The fragment opens on this byte of report 26: a report ID, were it decoded
    cargo[5 + 14 * 26 + 11] = UT_SH2_REPORT_ROT_VECTOR;
    this->queuePacket(UT_SHTP_CH_REPORTS, cargo, sizeof(cargo));

    // Report 26 is cut at the end of the read, and the fragment after it is drained
    this->cycle();
    ASSERT_TLM_imuQuatX(0, 125);
    ASSERT_TLM_imuQuatY(0, 225);
    ASSERT_TLM_imuQuatZ(0, 325);
    ASSERT_TLM_imuQuatW(0, 425);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::LOW, 2, 26, "3/FB?05 3/05");
    ASSERT_EQ(m_packetCount, 0U);
}

void HkCollectorTester ::test_silent_part() {
    m_alive = false;

    // No event while the part could still be leaving reset
    for (U32 i = 0; i < 3; ++i) {
        this->cycle();
        ASSERT_TLM_sensorStatus(i, 0x8);
    }
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    ASSERT_EQ(m_releases, 1U);
    ASSERT_EQ(m_setFeatures, 0U);
    this->clearHistory();

    // Then one event: H_INTN never answered WAKE, so no Set Feature went out
    this->cycle();
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "BNO086", static_cast<I32>(Drv::SpiStatus::SPI_CONFIG_ERR));
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::HIGH, 0, 0, "");
    ASSERT_TRUE(m_wake == Fw::Logic::HIGH);
    this->clearHistory();
    this->cycle();
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    this->clearHistory();

    // The part answers: Set Feature, then the stream and the OK diagnostic
    m_alive = true;
    this->cycle();
    ASSERT_EQ(m_setFeatures, 1U);
    this->clearHistory();
    this->queueRotationVector(1, 2, 3, 4);
    this->cycle();
    ASSERT_TLM_imuQuatW(0, 4);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
}

void HkCollectorTester ::test_spi_error() {
    this->bootPart();
    this->queueRotationVector(1, 2, 3, 4);
    this->cycle();
    ASSERT_TLM_sensorStatus(0, 0xC);
    this->clearHistory();

    // A transfer fails: its status is the event's code
    m_spiOk = false;
    this->queueRotationVector(5, 6, 7, 8);
    this->cycle();
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "BNO086", static_cast<I32>(Drv::SpiStatus::SPI_WRITE_ERR));
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::LOW, 1, 0, "");
    ASSERT_TLM_imuQuatW_SIZE(0);
    ASSERT_TLM_sensorStatus(0, 0x8);
    this->clearHistory();

    // The bus recovers: the waiting report goes out, with no Set Feature for one failed cycle
    m_spiOk = true;
    this->cycle();
    ASSERT_TLM_imuQuatW(0, 8);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
    ASSERT_EQ(m_setFeatures, 1U);
}

void HkCollectorTester ::test_pins_not_open() {
    m_gpioOk = false;
    for (U32 i = 0; i < 4; ++i) {
        this->cycle();
    }
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "BNO086", static_cast<I32>(Drv::SpiStatus::SPI_OPEN_ERR));
    ASSERT_EVENTS_IMU_CYCLE_SIZE(0);
    ASSERT_EQ(m_releases, 0U);
    this->clearHistory();

    // The pins open and the part leaves reset; they fail again before the Set Feature
    m_gpioOk = true;
    this->cycle();
    ASSERT_EQ(m_releases, 1U);
    m_gpioOk = false;
    this->cycle();
    ASSERT_EQ(m_setFeatures, 0U);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);

    // Back for good: Set Feature, then the stream
    m_gpioOk = true;
    this->cycle();
    ASSERT_EQ(m_setFeatures, 1U);
    this->clearHistory();
    this->queueRotationVector(9, 10, 11, 12);
    this->cycle();
    ASSERT_TLM_imuQuatW(0, 12);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
    ASSERT_EQ(m_releases, 1U);
}

void HkCollectorTester ::test_report_after_tick() {
    this->bootPart();
    this->queueRotationVector(1, 2, 3, 4);
    this->cycle();
    this->clearHistory();

    // H_INTN is high at the tick; the stream's next report comes 40 polls later, inside the same cycle
    m_lateQuat[0] = 7;
    m_lateQuat[1] = 8;
    m_lateQuat[2] = 9;
    m_lateQuat[3] = 10;
    m_lateReportPolls = 40;
    m_intPolls = 0;
    this->cycle();
    ASSERT_TLM_imuQuatX(0, 7);
    ASSERT_TLM_imuQuatW(0, 10);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
    ASSERT_EVENTS_IMU_CYCLE_SIZE(0);
    ASSERT_GE(m_intPolls, 40U);
    ASSERT_LE(m_intPolls, 40U + UT_POLLS_AROUND);
    ASSERT_EQ(m_setFeatures, 1U);
}

void HkCollectorTester ::test_restream_after_silence() {
    this->bootPart();
    this->queueRotationVector(1, 2, 3, 4);
    this->cycle();
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
    this->clearHistory();

    // The stream stops: the cycle waits its bounded time for the report, then one event and no Set Feature
    m_intPolls = 0;
    this->cycle();
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "BNO086", static_cast<I32>(Drv::SpiStatus::SPI_OTHER_ERR));
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::HIGH, 0, 0, "");
    ASSERT_TLM_imuQuatW_SIZE(0);
    ASSERT_GE(m_intPolls, UT_REPORT_POLLS);
    ASSERT_LE(m_intPolls, UT_REPORT_POLLS + UT_POLLS_AROUND);
    ASSERT_EQ(m_setFeatures, 1U);
    this->clearHistory();

    // Two more silent cycles, still no Set Feature; the third in a row brings it on the next cycle
    this->cycle();
    this->cycle();
    ASSERT_EQ(m_setFeatures, 1U);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    this->clearHistory();
    this->cycle();
    ASSERT_EQ(m_setFeatures, 2U);
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::HIGH, 0, 0, "SF");
    this->clearHistory();

    // The stream resumes and the OK diagnostic returns
    this->queueRotationVector(5, 6, 7, 8);
    this->cycle();
    ASSERT_TLM_imuQuatW(0, 8);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
    ASSERT_EQ(m_setFeatures, 2U);
}

void HkCollectorTester ::test_reset_complete() {
    this->bootPart();
    this->queueRotationVector(1, 2, 3, 4);
    this->cycle();
    this->clearHistory();

    // The part resets on its own: its reset complete brings the Set Feature at once
    const U8 resetComplete[1] = {0x01};
    this->queuePacket(UT_SHTP_CH_EXECUTABLE, resetComplete, sizeof(resetComplete));
    this->cycle();
    ASSERT_EQ(m_setFeatures, 2U);
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::LOW, 1, 0, "1/01 SF");
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    this->clearHistory();

    // The stream comes back on the next cycle
    this->queueRotationVector(5, 6, 7, 8);
    this->cycle();
    ASSERT_TLM_imuQuatW(0, 8);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
    ASSERT_EQ(m_setFeatures, 2U);
}

void HkCollectorTester ::test_report_during_set_feature() {
    // Release, then a cycle whose Set Feature transfer meets a report: the third H_INTN poll queues it
    this->cycle();
    this->clearHistory();
    m_lateQuat[0] = 21;
    m_lateQuat[1] = 22;
    m_lateQuat[2] = 23;
    m_lateQuat[3] = 24;
    m_lateReportPolls = 3;
    this->cycle();
    ASSERT_EQ(m_setFeatures, 1U);
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::HIGH, 0, 1, "SF 3/FB");
    ASSERT_TLM_imuQuatX(0, 21);
    ASSERT_TLM_imuQuatW(0, 24);
    ASSERT_EQ(m_packetCount, 0U);
}

void HkCollectorTester ::test_longest_trace() {
    this->bootPart();

    // Eight reports packets whose walk stops on an unknown report: the longest entries, eight reads
    const U8 cut[6] = {UT_SH2_BASE_TIMESTAMP, 0, 0, 0, 0, 0xEE};
    for (U32 i = 0; i < IMU_PACKETS_MAX; ++i) {
        this->queuePacket(UT_SHTP_CH_REPORTS, cut, sizeof(cut));
    }
    this->cycle();
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::LOW, 8, 0,
                            "3/FB?EE 3/FB?EE 3/FB?EE 3/FB?EE 3/FB?EE 3/FB?EE 3/FB?EE 3/FB?EE");
    ASSERT_EQ(m_packetCount, 0U);
}

void HkCollectorTester ::test_wrong_channel() {
    this->bootPart();
    this->queueRotationVector(1, 2, 3, 4);
    this->cycle();
    this->clearHistory();

    // A control response, a report of unknown length and an empty packet: no quaternion
    const U8 response[16] = {0xFC, UT_SH2_REPORT_ROT_VECTOR};
    this->queuePacket(UT_SHTP_CH_CONTROL, response, sizeof(response));
    const U8 unknown[15] = {UT_SH2_BASE_TIMESTAMP, 0, 0, 0, 0, 0x01};
    this->queuePacket(UT_SHTP_CH_REPORTS, unknown, sizeof(unknown));
    const U8 none[1] = {0};
    this->queuePacket(UT_SHTP_CH_REPORTS, none, 0);
    this->cycle();

    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "BNO086", static_cast<I32>(Drv::SpiStatus::SPI_OTHER_ERR));
    ASSERT_EVENTS_IMU_CYCLE(0, Fw::Logic::LOW, 3, 0, "2/FC 3/FB?01 -");
    ASSERT_TLM_imuQuatX_SIZE(0);
    ASSERT_TLM_imuQuatW_SIZE(0);
    ASSERT_TLM_sensorStatus(0, 0x8);
    ASSERT_EQ(m_packetCount, 0U);
}

void HkCollectorTester ::test_commands() {
    this->sendCmd_RESET(0, 7);
    (void)this->component.doDispatch();
    ASSERT_CMD_RESPONSE_SIZE(1);
    ASSERT_CMD_RESPONSE(0, HkCollectorComponentBase::OPCODE_RESET, 7, Fw::CmdResponse::OK);

    // POLL_SENSORS runs a cycle outside the rate group: here, the release
    this->sendCmd_POLL_SENSORS(0, 8);
    (void)this->component.doDispatch();
    ASSERT_CMD_RESPONSE_SIZE(2);
    ASSERT_CMD_RESPONSE(1, HkCollectorComponentBase::OPCODE_POLL_SENSORS, 8, Fw::CmdResponse::OK);
    ASSERT_EQ(m_releases, 1U);
    ASSERT_TLM_sensorStatus_SIZE(1);

    // Health pings come back with their key
    this->invoke_to_pingIn(0, 0x5A5A);
    (void)this->component.doDispatch();
    ASSERT_from_pingOut_SIZE(1);
    ASSERT_from_pingOut(0, 0x5A5AU);
}

void HkCollectorTester ::test_cycle_throttle() {
    m_alive = false;
    this->setTestTime(Fw::Time(TimeBase::TB_WORKSTATION_TIME, 0, 1000, 0));

    // Eleven empty cycles after the release, within one minute: ten events
    for (U32 i = 0; i < 12U; ++i) {
        this->cycle();
    }
    ASSERT_EVENTS_IMU_CYCLE_SIZE(10);
    this->clearHistory();

    // A minute after the first one, the throttle lets the next one out
    this->setTestTime(Fw::Time(TimeBase::TB_WORKSTATION_TIME, 0, 1061, 0));
    this->cycle();
    ASSERT_EVENTS_IMU_CYCLE_SIZE(1);
}

void HkCollectorTester ::test_cpu_temp() {
    this->bootPart();
    this->streamCycle();
    ASSERT_TLM_cpuTemp_SIZE(1);
    ASSERT_TLM_cpuTemp(0, 483);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);

    // Halves away from zero, and the widest values that round into I16
    const char* const texts[] = {"48350\n", "-5250\n", "-5249", "0\n", "3276749\n", "-3276849\n"};
    const I16 tenths[] = {484, -53, -52, 0, 32767, -32768};
    for (U32 i = 0; i < 6U; ++i) {
        this->writeZone("temp", texts[i]);
        this->clearHistory();
        this->streamCycle();
        ASSERT_TLM_cpuTemp_SIZE(1);
        ASSERT_TLM_cpuTemp(0, tenths[i]);
        ASSERT_TLM_sensorStatus(0, 0xC);
        ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    }
}

void HkCollectorTester ::test_cpu_temp_missing() {
    this->bootPart();
    this->removeZone("temp");
    this->streamCycle();
    ASSERT_TLM_cpuTemp_SIZE(0);
    ASSERT_TLM_sensorStatus(0, 0x4);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "CPU", 1);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(0);

    // Still missing: no second event
    this->clearHistory();
    this->streamCycle();
    ASSERT_TLM_cpuTemp_SIZE(0);
    ASSERT_TLM_sensorStatus(0, 0x4);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);

    // Back: the reading resumes, and the next loss logs again
    this->writeZone("temp", "51000\n");
    this->clearHistory();
    this->streamCycle();
    ASSERT_TLM_cpuTemp(0, 510);
    ASSERT_TLM_sensorStatus(0, 0xC);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
    ASSERT_EVENTS_SENSOR_READ_OK_SIZE(1);
    this->removeZone("temp");
    this->clearHistory();
    this->streamCycle();
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "CPU", 1);
}

void HkCollectorTester ::test_cpu_temp_garbage() {
    this->bootPart();
    // The last is longer than the line buffer, and its first 31 characters would read as 48312
    const char* const texts[] = {"abc\n",     "48312abc\n",  "48 312\n", "\n", "", "3276750\n", "-3276850\n",
                                 "99999999999999999999\n", "                          483125\n"};
    for (const char* text : texts) {
        // A good read first, so each one starts a failure of its own
        this->writeZone("temp", "48312\n");
        this->streamCycle();
        this->writeZone("temp", text);
        this->clearHistory();
        this->streamCycle();
        ASSERT_TLM_cpuTemp_SIZE(0);
        ASSERT_TLM_sensorStatus(0, 0x4);
        ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
        ASSERT_EVENTS_SENSOR_READ_FAIL(0, "CPU", 2);
    }
}

void HkCollectorTester ::test_cpu_zone_not_cpu() {
    this->writeZone("type", "x86_pkg_temp\n");
    this->cycle();
    ASSERT_TLM_cpuTemp_SIZE(0);
    ASSERT_TLM_sensorStatus(0, 0x0);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "CPU", 3);

    // The type was read: a zone that changes it later stays another zone
    this->writeZone("type", "cpu-thermal\n");
    this->clearHistory();
    this->cycle();
    ASSERT_TLM_cpuTemp_SIZE(0);
    ASSERT_TLM_sensorStatus(0, 0x0);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
}

void HkCollectorTester ::test_cpu_zone_late() {
    this->removeZone("type");
    this->removeZone("temp");
    this->cycle();
    ASSERT_TLM_cpuTemp_SIZE(0);
    ASSERT_TLM_sensorStatus(0, 0x0);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "CPU", 1);

    // A type that reads empty is tried again, not taken for another zone
    this->writeZone("type", "");
    this->writeZone("temp", "40000\n");
    this->clearHistory();
    this->cycle();
    ASSERT_TLM_cpuTemp_SIZE(0);
    ASSERT_TLM_sensorStatus(0, 0x0);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);

    this->writeZone("type", "cpu-thermal\n");
    this->clearHistory();
    this->cycle();
    ASSERT_TLM_cpuTemp(0, 400);
    ASSERT_TLM_sensorStatus(0, 0x8);
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(0);
}

void HkCollectorTester ::test_cpu_and_imu_fail() {
    m_alive = false;
    this->removeZone("type");
    this->removeZone("temp");
    for (U32 i = 0; i < 5U; ++i) {
        this->cycle();
        ASSERT_TLM_sensorStatus(i, 0x0);
    }
    ASSERT_EVENTS_SENSOR_READ_FAIL_SIZE(2);
    ASSERT_EVENTS_SENSOR_READ_FAIL(0, "CPU", 1);
    ASSERT_EVENTS_SENSOR_READ_FAIL(1, "BNO086", static_cast<I32>(Drv::SpiStatus::SPI_CONFIG_ERR));
}

}  // namespace BacSbc
