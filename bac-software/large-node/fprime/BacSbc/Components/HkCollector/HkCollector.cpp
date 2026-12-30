/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  HkCollector.cpp
// \author nate
// \brief  cpp file for HkCollector component implementation class
// ======================================================================

#include "HkCollector.hpp"
#include <Fw/Buffer/Buffer.hpp>
#include <Fw/Types/Assert.hpp>
#include <Fw/Types/String.hpp>
#include <Os/File.hpp>
#include <Os/Task.hpp>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace BacSbc {

namespace {
// Bits 0 and 1 were the INA260s of v1r1 and stay unused.
constexpr U8 SENSOR_BNO086 = 0x4U;
constexpr U8 SENSOR_CPU = 0x8U;
constexpr U8 SENSORS_ALL = SENSOR_BNO086 | SENSOR_CPU;

// The kernel gives the zone's temperature in millidegrees Celsius.
constexpr char CPU_ZONE_DIR[] = "/sys/class/thermal/thermal_zone0";
constexpr char CPU_ZONE_TYPE[] = "cpu-thermal";
constexpr FwSizeType CPU_LINE_SIZE = 32;
// The widest values that still round into I16 tenths.
constexpr long CPU_MILLI_MIN = -3276849L;
constexpr long CPU_MILLI_MAX = 3276749L;
// errCode of SENSOR_READ_FAIL for the CPU.
constexpr I32 CPU_NO_FILE = 1;
constexpr I32 CPU_NO_VALUE = 2;
constexpr I32 CPU_NOT_CPU = 3;

// SHTP and SH-2 (CEVA SH-2 Reference Manual, BNO08X datasheet).
constexpr U8 SHTP_CH_EXECUTABLE = 1;
constexpr U8 SHTP_CH_CONTROL = 2;
constexpr U8 SHTP_CH_REPORTS = 3;
constexpr U8 SHTP_CONTINUATION = 0x80U;
constexpr U8 SH2_RESET_COMPLETE = 0x01;
constexpr U8 SH2_SET_FEATURE_CMD = 0xFD;
constexpr U8 SH2_BASE_TIMESTAMP = 0xFB;
constexpr U8 SH2_TIMESTAMP_REBASE = 0xFA;
constexpr U8 SH2_REPORT_ROT_VECTOR = 0x05;
constexpr FwSizeType SHTP_HEADER_LEN = 4;
constexpr FwSizeType SH2_TIMESTAMP_LEN = 5;
constexpr FwSizeType SH2_ROT_VECTOR_LEN = 14;
constexpr FwSizeType SH2_SET_FEATURE_LEN = 17;
constexpr U32 IMU_REPORT_INTERVAL_US = 200000U;
// Holds the advertisement the part sends after reset.
constexpr FwSizeType IMU_PACKET_MAX = 384;
constexpr U8 IMU_DRAIN_MAX = 8;
constexpr U8 IMU_INT_POLLS = 10;
// Past one report interval, so a streaming part has a report ready by then.
constexpr U16 IMU_REPORT_POLLS = 250;
constexpr U32 IMU_POLL_US = 1000U;
constexpr U32 IMU_RESET_US = 10000U;
// Cycles the part needs to leave reset and stream.
constexpr U8 IMU_SETTLE_CYCLES = 3;
// Cycles without a rotation vector before the Set Feature goes again.
constexpr U8 IMU_SILENT_CYCLES = 3;
// "FF/FF?FF": channel, first report ID and where the walk of the reports stopped, with its terminator.
constexpr FwSizeType IMU_TRACE_ENTRY = 9;
// The eight reads, the Set Feature and what came with it, each entry with its separator.
static_assert(HkCollector::IMU_TRACE_SIZE >= (IMU_DRAIN_MAX + 2U) * IMU_TRACE_ENTRY, "IMU_CYCLE trace too small");

FwSizeType shtpLength(const U8* buf) {
    return static_cast<FwSizeType>((static_cast<U16>(buf[0]) | static_cast<U16>(buf[1] << 8)) & 0x7FFFU);
}

I16 le16(const U8* buf) {
    return static_cast<I16>(static_cast<U16>(buf[0]) | static_cast<U16>(buf[1] << 8));
}
}  // namespace

// ------------------------------------------------------------------
// Component construction and destruction
// ------------------------------------------------------------------

HkCollector ::HkCollector(const char* compName)
    : HkCollectorComponentBase(compName),
      m_imuQuatW(0),
      m_imuQuatX(0),
      m_imuQuatY(0),
      m_imuQuatZ(0),
      m_imuTemp_dC(0),
      m_imuReleased(false),
      m_imuConfigured(false),
      m_imuFresh(false),
      m_imuSeq(0),
      m_imuSettleCycles(IMU_SETTLE_CYCLES),
      m_imuSilentCycles(0),
      m_imuReads(0),
      m_imuVectors(0),
      m_imuTrace{},
      m_imuTraceLen(0),
      m_cpuZoneDir{},
      m_cpuZone(CpuZone::UNREAD),
      m_sensorStatus(SENSORS_ALL) {
    (void)std::snprintf(m_cpuZoneDir, sizeof m_cpuZoneDir, "%s", CPU_ZONE_DIR);
}

// ------------------------------------------------------------------
// Sensor reads
// ------------------------------------------------------------------

void HkCollector::readSensors() {
    const Drv::SpiStatus imuStatus = this->pollImu();

    // A sensor that did not answer sends nothing, so the ground never takes a zero for a reading.
    if (imuStatus == Drv::SpiStatus::SPI_OK) {
        this->tlmWrite_imuQuatW(m_imuQuatW);
        this->tlmWrite_imuQuatX(m_imuQuatX);
        this->tlmWrite_imuQuatY(m_imuQuatY);
        this->tlmWrite_imuQuatZ(m_imuQuatZ);
        m_imuSettleCycles = 0;
    }
    const I32 cpuCode = this->readCpuTemp();

    const U8 status = static_cast<U8>(((imuStatus == Drv::SpiStatus::SPI_OK) ? SENSOR_BNO086 : 0U) |
                                      ((cpuCode == 0) ? SENSOR_CPU : 0U));
    this->tlmWrite_sensorStatus(status);
    this->reportFailure(cpuCode, status, SENSOR_CPU, "CPU");
    if (m_imuSettleCycles > 0) {
        --m_imuSettleCycles;
        // A BNO086 still leaving reset has not failed yet.
        m_sensorStatus = static_cast<U8>(status | SENSOR_BNO086);
        return;
    }
    this->reportFailure(static_cast<I32>(imuStatus.e), status, SENSOR_BNO086, "BNO086");
    if (status == SENSORS_ALL) {
        this->log_DIAGNOSTIC_SENSOR_READ_OK();
    }
    m_sensorStatus = status;
}

I32 HkCollector::readCpuTemp() {
    char line[CPU_LINE_SIZE];
    if (m_cpuZone == CpuZone::UNREAD) {
        // A type that read nothing is no sign of another zone.
        if (!this->readZoneLine("type", line, sizeof line) || (line[0] == '\0')) {
            return CPU_NO_FILE;
        }
        m_cpuZone = (std::strcmp(line, CPU_ZONE_TYPE) == 0) ? CpuZone::CPU : CpuZone::OTHER;
    }
    if (m_cpuZone == CpuZone::OTHER) {
        return CPU_NOT_CPU;
    }
    if (!this->readZoneLine("temp", line, sizeof line)) {
        return CPU_NO_FILE;
    }
    // Out of range also covers the LONG_MIN and LONG_MAX of an overflow.
    char* end = nullptr;
    const long milliC = std::strtol(line, &end, 10);
    if ((end == line) || (*end != '\0') || (milliC < CPU_MILLI_MIN) || (milliC > CPU_MILLI_MAX)) {
        return CPU_NO_VALUE;
    }
    this->tlmWrite_cpuTemp(static_cast<I16>(std::lround(static_cast<double>(milliC) / 100.0)));
    return 0;
}

bool HkCollector::readZoneLine(const char* name, char* line, FwSizeType size) {
    char path[CPU_ZONE_DIR_SIZE + 8];
    const int length = std::snprintf(path, sizeof path, "%s/%s", m_cpuZoneDir, name);
    FW_ASSERT((length > 0) && (static_cast<FwSizeType>(length) < sizeof path), length);
    Os::File file;
    if (file.open(path, Os::File::OPEN_READ) != Os::File::OP_OK) {
        return false;
    }
    // readline fails on a line longer than the buffer, which then reads as empty.
    FwSizeType got = size - 1;
    if (file.readline(reinterpret_cast<U8*>(line), got, Os::File::WAIT) != Os::File::OP_OK) {
        got = 0;
    }
    file.close();
    line[got] = '\0';
    line[std::strcspn(line, "\n")] = '\0';
    return true;
}

void HkCollector::reportFailure(I32 code, U8 status, U8 bit, const char* sensor) {
    if (((status & bit) == 0) && ((m_sensorStatus & bit) != 0)) {
        this->log_WARNING_HI_SENSOR_READ_FAIL(Fw::String(sensor), code);
    }
}

// ------------------------------------------------------------------
// BNO086 IMU over SHTP / SH-2 on SPI (CEVA SH-2 Reference Manual)
// ------------------------------------------------------------------
//
// SHTP framing: every packet starts with a 4-byte header
//   [0] length LSB, [1] length MSB (top bit = continuation, masked off),
//   [2] channel, [3] sequence. The length includes the 4-byte header.
// Channel 2 carries SH-2 control (commands/responses); channel 3 carries the
// normal sensor input reports. We enable the Rotation Vector feature (report
// 0x05) with a Set Feature Command (0xFD) and then read its quaternion reports.

Drv::SpiStatus HkCollector::pollImu() {
    m_imuFresh = false;
    m_imuReads = 0;
    m_imuVectors = 0;
    m_imuTraceLen = 0;
    m_imuTrace[0] = '\0';
    if (!m_imuReleased) {
        const Drv::SpiStatus released = this->releaseImu();
        m_imuReleased = (released == Drv::SpiStatus::SPI_OK);
        return m_imuReleased ? Drv::SpiStatus(Drv::SpiStatus::SPI_OTHER_ERR) : released;
    }

    const Fw::Logic intAtTick = this->imuPending() ? Fw::Logic::LOW : Fw::Logic::HIGH;
    Drv::SpiStatus status = this->drainImu();
    if ((status == Drv::SpiStatus::SPI_OK) && !m_imuConfigured) {
        status = this->configureImu();
        m_imuConfigured = (status == Drv::SpiStatus::SPI_OK);
    }
    // One Set Feature more restarts the stream, so a single empty cycle sends none.
    m_imuSilentCycles = m_imuFresh ? static_cast<U8>(0U) : static_cast<U8>(m_imuSilentCycles + 1U);
    if (m_imuSilentCycles >= IMU_SILENT_CYCLES) {
        m_imuConfigured = false;
        m_imuSilentCycles = 0;
    }
    if ((m_imuReads != 1U) || (m_imuVectors == 0U)) {
        this->log_DIAGNOSTIC_IMU_CYCLE(intAtTick, m_imuReads, m_imuVectors, Fw::String(m_imuTrace));
    }
    if (status != Drv::SpiStatus::SPI_OK) {
        return status;
    }
    return m_imuFresh ? Drv::SpiStatus(Drv::SpiStatus::SPI_OK) : Drv::SpiStatus(Drv::SpiStatus::SPI_OTHER_ERR);
}

Drv::SpiStatus HkCollector::releaseImu() {
    if ((this->imuWake_out(0, Fw::Logic::HIGH) != Drv::GpioStatus::OP_OK) ||
        (this->imuReset_out(0, Fw::Logic::LOW) != Drv::GpioStatus::OP_OK)) {
        return Drv::SpiStatus::SPI_OPEN_ERR;
    }
    (void)Os::Task::delay(Fw::TimeInterval(0, IMU_RESET_US));
    return (this->imuReset_out(0, Fw::Logic::HIGH) == Drv::GpioStatus::OP_OK)
               ? Drv::SpiStatus(Drv::SpiStatus::SPI_OK)
               : Drv::SpiStatus(Drv::SpiStatus::SPI_OPEN_ERR);
}

bool HkCollector::imuPending() {
    Fw::Logic level = Fw::Logic::HIGH;
    return (this->imuInt_out(0, level) == Drv::GpioStatus::OP_OK) && (level == Fw::Logic::LOW);
}

bool HkCollector::waitImuPending() {
    for (U8 i = 0; i < IMU_INT_POLLS; ++i) {
        if (this->imuPending()) {
            return true;
        }
        (void)Os::Task::delay(Fw::TimeInterval(0, IMU_POLL_US));
    }
    return false;
}

Drv::SpiStatus HkCollector::drainImu() {
    Drv::SpiStatus status = Drv::SpiStatus::SPI_OK;
    U16 polls = 0;
    while ((status == Drv::SpiStatus::SPI_OK) && (m_imuReads < IMU_DRAIN_MAX)) {
        if (this->imuPending()) {
            status = this->readImuPacket();
        } else if (m_imuFresh || !m_imuConfigured || (polls >= IMU_REPORT_POLLS)) {
            break;
        } else {
            // The part streams but sent nothing since the last cycle: its next report is due.
            (void)Os::Task::delay(Fw::TimeInterval(0, IMU_POLL_US));
            ++polls;
        }
    }
    return status;
}

Drv::SpiStatus HkCollector::readImuPacket() {
    U8 tx[IMU_PACKET_MAX] = {0};
    U8 rx[IMU_PACKET_MAX] = {0};
    // Header and cargo in one transfer, under one chip select, as CEVA's SH-2 SPI HAL reads a packet.
    const Drv::SpiStatus status = this->transferImu(tx, rx, IMU_PACKET_MAX);
    ++m_imuReads;
    if (status == Drv::SpiStatus::SPI_OK) {
        this->takeImuPacket(rx, IMU_PACKET_MAX);
    }
    return status;
}

void HkCollector::takeImuPacket(const U8* buf, FwSizeType size) {
    const FwSizeType len = shtpLength(buf);
    if (len <= SHTP_HEADER_LEN) {
        this->traceImu("-");
        return;
    }
    const FwSizeType end = (len < size) ? len : size;
    const U8 channel = buf[2];
    char entry[IMU_TRACE_ENTRY] = {0};
    const int used = snprintf(entry, sizeof(entry), "%X/%02X", static_cast<unsigned>(channel),
                              static_cast<unsigned>(buf[SHTP_HEADER_LEN]));
    FW_ASSERT((used > 0) && (static_cast<FwSizeType>(used) < sizeof(entry)), used);
    U8 stopped = 0;
    // The rest of a packet cut short before: drained, not decoded.
    const bool whole = (buf[1] & SHTP_CONTINUATION) == 0;
    if (whole && (channel == SHTP_CH_REPORTS) && !this->parseImuReports(buf, end, stopped)) {
        (void)snprintf(&entry[used], sizeof(entry) - static_cast<FwSizeType>(used), "?%02X",
                       static_cast<unsigned>(stopped));
    }
    // The part reset itself: its features are off until the Set Feature goes again.
    if (whole && (channel == SHTP_CH_EXECUTABLE) && (buf[SHTP_HEADER_LEN] == SH2_RESET_COMPLETE)) {
        m_imuConfigured = false;
    }
    this->traceImu(entry);
}

void HkCollector::traceImu(const char* entry) {
    const FwSizeType room = IMU_TRACE_SIZE - m_imuTraceLen;
    const int written = snprintf(&m_imuTrace[m_imuTraceLen], room, (m_imuTraceLen == 0) ? "%s" : " %s", entry);
    // IMU_TRACE_SIZE holds the most a cycle traces: eight reads, the Set Feature and what came with it.
    FW_ASSERT((written > 0) && (static_cast<FwSizeType>(written) < room), written);
    m_imuTraceLen += static_cast<FwSizeType>(written);
}

Drv::SpiStatus HkCollector::configureImu() {
    // SHTP packet: 4-byte header + 17-byte SH-2 Set Feature Command payload.
    U8 pkt[IMU_PACKET_MAX] = {0};
    U8 rx[IMU_PACKET_MAX] = {0};
    const U16 len = static_cast<U16>(SHTP_HEADER_LEN + SH2_SET_FEATURE_LEN);
    pkt[0] = static_cast<U8>(len & 0xFF);         // length LSB (incl. header)
    pkt[1] = static_cast<U8>((len >> 8) & 0xFF);  // length MSB
    pkt[2] = SHTP_CH_CONTROL;                      // channel
    pkt[3] = m_imuSeq;                             // sequence number
    pkt[4] = SH2_SET_FEATURE_CMD;                  // report ID 0xFD
    pkt[5] = SH2_REPORT_ROT_VECTOR;               // feature: rotation vector (0x05)
    // pkt[6] feature flags, pkt[7..8] change sensitivity: left 0.
    // pkt[9..12] report interval in microseconds, little-endian.
    pkt[9] = static_cast<U8>(IMU_REPORT_INTERVAL_US & 0xFF);
    pkt[10] = static_cast<U8>((IMU_REPORT_INTERVAL_US >> 8) & 0xFF);
    pkt[11] = static_cast<U8>((IMU_REPORT_INTERVAL_US >> 16) & 0xFF);
    pkt[12] = static_cast<U8>((IMU_REPORT_INTERVAL_US >> 24) & 0xFF);
    // pkt[13..20] batch interval + sensor-specific config: left 0.

    // WAKE low asks for a host write; H_INTN low says the part is ready for it.
    if (this->imuWake_out(0, Fw::Logic::LOW) != Drv::GpioStatus::OP_OK) {
        return Drv::SpiStatus::SPI_OPEN_ERR;
    }
    const bool ready = this->waitImuPending();
    (void)this->imuWake_out(0, Fw::Logic::HIGH);
    if (!ready) {
        return Drv::SpiStatus::SPI_CONFIG_ERR;
    }
    // Full duplex: what the part sends meanwhile is a packet like any other.
    const Drv::SpiStatus status = this->transferImu(pkt, rx, IMU_PACKET_MAX);
    if (status == Drv::SpiStatus::SPI_OK) {
        ++m_imuSeq;
        this->traceImu("SF");
        if (shtpLength(rx) > SHTP_HEADER_LEN) {
            this->takeImuPacket(rx, IMU_PACKET_MAX);
        }
    }
    return status;
}

Drv::SpiStatus HkCollector::transferImu(U8* tx, U8* rx, FwSizeType len) {
    Fw::Buffer txBuffer(tx, len);
    Fw::Buffer rxBuffer(rx, len);
    return this->imuSpi_out(0, txBuffer, rxBuffer);
}

bool HkCollector::parseImuReports(const U8* buf, FwSizeType end, U8& stopped) {
    // Cargo: Base Timestamp Reference or Timestamp Rebase (ID + 4 bytes), then reports.
    FwSizeType off = SHTP_HEADER_LEN;
    while (off < end) {
        const U8 id = buf[off];
        if ((id == SH2_BASE_TIMESTAMP) || (id == SH2_TIMESTAMP_REBASE)) {
            off += SH2_TIMESTAMP_LEN;
        } else if ((id == SH2_REPORT_ROT_VECTOR) && ((off + SH2_ROT_VECTOR_LEN) <= end)) {
            // Rotation Vector report: ID, seq, status, delay, then i/j/k/real as
            // little-endian Q14 int16 (stored raw), then 2-byte accuracy.
            m_imuQuatX = le16(&buf[off + 4]);
            m_imuQuatY = le16(&buf[off + 6]);
            m_imuQuatZ = le16(&buf[off + 8]);
            m_imuQuatW = le16(&buf[off + 10]);
            m_imuFresh = true;
            ++m_imuVectors;
            off += SH2_ROT_VECTOR_LEN;
        } else {
            // A report of unknown length, or a rotation vector cut short, ends the walk.
            stopped = id;
            return false;
        }
    }
    // The BNO086 SH-2 firmware exposes no ambient-temperature report alongside the
    // rotation vector, so imuTemp is left reserved (unchanged). See #86.
    return true;
}

// ----------------------------------------------------------------------
// Handler implementations for typed input ports
// ----------------------------------------------------------------------

void HkCollector ::schedIn_handler(FwIndexType portNum, U32 context) {
    this->readSensors();
}

void HkCollector ::pingIn_handler(FwIndexType portNum, U32 key) {
    this->pingOut_out(0, key);
}

// ----------------------------------------------------------------------
// Handler implementations for commands
// ----------------------------------------------------------------------

void HkCollector ::RESET_cmdHandler(FwOpcodeType opCode, U32 cmdSeq) {
    m_imuQuatW = 0;
    m_imuQuatX = 0;
    m_imuQuatY = 0;
    m_imuQuatZ = 0;
    m_imuTemp_dC = 0;

    this->cmdResponse_out(opCode, cmdSeq, Fw::CmdResponse::OK);
}

void HkCollector ::POLL_SENSORS_cmdHandler(FwOpcodeType opCode, U32 cmdSeq) {
    this->readSensors();
    this->cmdResponse_out(opCode, cmdSeq, Fw::CmdResponse::OK);
}

}  // namespace BacSbc
