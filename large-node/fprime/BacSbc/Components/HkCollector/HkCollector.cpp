/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  HkCollector.cpp
// \author nate
// \brief  cpp file for HkCollector component implementation class
// ======================================================================

#include "HkCollector.hpp"
#include <Fw/Buffer/Buffer.hpp>
#include <Fw/Types/String.hpp>
#include <Os/Task.hpp>

namespace BacSbc {

namespace {
// Bits 0 and 1 were the INA260s of v1r1 and stay unused.
constexpr U8 SENSOR_BNO086 = 0x4U;
constexpr U8 SENSORS_ALL = SENSOR_BNO086;

// SHTP and SH-2 (CEVA SH-2 Reference Manual, BNO08X datasheet).
constexpr U8 SHTP_CH_CONTROL = 2;
constexpr U8 SHTP_CH_REPORTS = 3;
constexpr U8 SHTP_CONTINUATION = 0x80U;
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
constexpr U32 IMU_POLL_US = 1000U;
constexpr U32 IMU_RESET_US = 10000U;
// Cycles the part needs to leave reset and stream.
constexpr U8 IMU_SETTLE_CYCLES = 3;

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
      m_sensorStatus(SENSORS_ALL) {}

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

    const U8 status = (imuStatus == Drv::SpiStatus::SPI_OK) ? SENSOR_BNO086 : static_cast<U8>(0U);
    this->tlmWrite_sensorStatus(status);
    if (m_imuSettleCycles > 0) {
        --m_imuSettleCycles;
        return;
    }
    this->reportFailure(static_cast<I32>(imuStatus.e), status, SENSOR_BNO086, "BNO086");
    if (status == SENSORS_ALL) {
        this->log_DIAGNOSTIC_SENSOR_READ_OK();
    }
    m_sensorStatus = status;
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
    if (!m_imuReleased) {
        const Drv::SpiStatus released = this->releaseImu();
        m_imuReleased = (released == Drv::SpiStatus::SPI_OK);
        return m_imuReleased ? Drv::SpiStatus(Drv::SpiStatus::SPI_OTHER_ERR) : released;
    }

    const bool streaming = m_imuConfigured;
    Drv::SpiStatus status = Drv::SpiStatus::SPI_OK;
    bool more = true;
    for (U8 i = 0; (i < IMU_DRAIN_MAX) && more && (status == Drv::SpiStatus::SPI_OK) && this->imuPending(); ++i) {
        status = this->readImuPacket(more);
    }
    if ((status == Drv::SpiStatus::SPI_OK) && !m_imuConfigured) {
        status = this->configureImu();
        m_imuConfigured = (status == Drv::SpiStatus::SPI_OK);
    }
    // A part that stopped streaming, as after a reset of its own, gets the Set Feature again.
    if (streaming && !m_imuFresh) {
        m_imuConfigured = false;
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

Drv::SpiStatus HkCollector::readImuPacket(bool& more) {
    U8 tx[IMU_PACKET_MAX] = {0};
    U8 rx[IMU_PACKET_MAX] = {0};
    // A header-only transfer takes none of the cargo: the next one carries the whole packet.
    Drv::SpiStatus status = this->transferImu(tx, rx, SHTP_HEADER_LEN);
    const FwSizeType len = shtpLength(rx);
    more = (status == Drv::SpiStatus::SPI_OK) && (len > SHTP_HEADER_LEN) && this->waitImuPending();
    if (!more) {
        return status;
    }
    // The rest of a packet cut short before: drained, not decoded.
    const bool fragment = (rx[1] & SHTP_CONTINUATION) != 0;
    const FwSizeType n = (len < IMU_PACKET_MAX) ? len : IMU_PACKET_MAX;
    status = this->transferImu(tx, rx, n);
    if ((status == Drv::SpiStatus::SPI_OK) && !fragment) {
        this->parseImuPacket(rx, n);
    }
    return status;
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
        if ((rx[1] & SHTP_CONTINUATION) == 0) {
            this->parseImuPacket(rx, IMU_PACKET_MAX);
        }
    }
    return status;
}

Drv::SpiStatus HkCollector::transferImu(U8* tx, U8* rx, FwSizeType len) {
    Fw::Buffer txBuffer(tx, len);
    Fw::Buffer rxBuffer(rx, len);
    return this->imuSpi_out(0, txBuffer, rxBuffer);
}

void HkCollector::parseImuPacket(const U8* buf, FwSizeType len) {
    const FwSizeType plen = shtpLength(buf);
    const FwSizeType end = (plen < len) ? plen : len;
    if ((end <= SHTP_HEADER_LEN) || (buf[2] != SHTP_CH_REPORTS)) {
        return;
    }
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
            off += SH2_ROT_VECTOR_LEN;
        } else {
            // A report of unknown length ends the walk.
            return;
        }
    }
    // The BNO086 SH-2 firmware exposes no ambient-temperature report alongside the
    // rotation vector, so imuTemp is left reserved (unchanged). See #86.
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
