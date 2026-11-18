/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  HkCollector.cpp
// \author nate
// \brief  cpp file for HkCollector component implementation class
// ======================================================================

#include "HkCollector.hpp"
#include <Fw/Buffer/Buffer.hpp>
#include <Fw/Types/String.hpp>

namespace BacSbc {

namespace {
// Bits 0 and 1 were the INA260s of v1r1 and stay unused.
constexpr U8 SENSOR_BNO086 = 0x4U;
constexpr U8 SENSORS_ALL = SENSOR_BNO086;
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
      m_imuConfigured(false),
      m_imuSeq(0),
      m_sensorStatus(SENSORS_ALL) {}

// ------------------------------------------------------------------
// Sensor reads
// ------------------------------------------------------------------

void HkCollector::readSensors() {
    // --- IMU: BNO086 rotation vector (quaternion) over SHTP / SH-2 ---
    // Enable the rotation-vector stream once (retried until it takes), then drain
    // the latest report. A failed IMU read does not fail the HK cycle. See the
    // carrier I2C / clock-stretching caveats in docs/sdd.md.
    if (!m_imuConfigured) {
        m_imuConfigured = (this->configureImu() == Drv::I2cStatus::I2C_OK);
    }
    const Drv::I2cStatus imuStatus =
        m_imuConfigured ? this->readImu() : Drv::I2cStatus(Drv::I2cStatus::I2C_OPEN_ERR);

    // A sensor that did not answer sends nothing, so the ground never takes a zero for a reading.
    if (imuStatus == Drv::I2cStatus::I2C_OK) {
        this->tlmWrite_imuQuatW(m_imuQuatW);
        this->tlmWrite_imuQuatX(m_imuQuatX);
        this->tlmWrite_imuQuatY(m_imuQuatY);
        this->tlmWrite_imuQuatZ(m_imuQuatZ);
    }

    const U8 status = (imuStatus == Drv::I2cStatus::I2C_OK) ? SENSOR_BNO086 : static_cast<U8>(0U);
    this->tlmWrite_sensorStatus(status);
    this->reportFailure(imuStatus, SENSOR_BNO086, "BNO086");
    if (status == SENSORS_ALL) {
        this->log_DIAGNOSTIC_SENSOR_READ_OK();
    }
    m_sensorStatus = status;
}

void HkCollector::reportFailure(Drv::I2cStatus status, U8 bit, const char* sensor) {
    if ((status != Drv::I2cStatus::I2C_OK) && ((m_sensorStatus & bit) != 0)) {
        this->log_WARNING_HI_SENSOR_READ_FAIL(Fw::String(sensor), static_cast<I32>(status.e));
    }
}

// ------------------------------------------------------------------
// BNO086 IMU over SHTP / SH-2 (CEVA SH-2 Reference Manual)
// ------------------------------------------------------------------
//
// SHTP framing: every packet starts with a 4-byte header
//   [0] length LSB, [1] length MSB (top bit = continuation, masked off),
//   [2] channel, [3] sequence. The length includes the 4-byte header.
// Channel 2 carries SH-2 control (commands/responses); channel 3 carries the
// normal sensor input reports. We enable the Rotation Vector feature (report
// 0x05) with a Set Feature Command (0xFD) and then read its quaternion reports.

// File-local SH-2 / SHTP constants (constexpr already has internal linkage).
constexpr U8 SHTP_CH_CONTROL = 2;            // SH-2 control channel
constexpr U8 SHTP_CH_REPORTS = 3;            // normal sensor input reports
constexpr U8 SH2_SET_FEATURE_CMD = 0xFD;     // Set Feature Command report ID
constexpr U8 SH2_BASE_TIMESTAMP = 0xFB;      // Base Timestamp Reference report ID
constexpr U8 SH2_REPORT_ROT_VECTOR = 0x05;   // Rotation Vector sensor report ID
constexpr U32 IMU_REPORT_INTERVAL_US = 200000u;  // 5 Hz rotation-vector stream
constexpr FwSizeType SHTP_HEADER_LEN = 4;
constexpr FwSizeType IMU_READ_LEN = 32;      // header + base timestamp + rot-vector
constexpr U8 IMU_DRAIN_MAX = 8;              // input reports drained per cycle

Drv::I2cStatus HkCollector::configureImu() {
    if (!this->isConnected_i2cWrite_OutputPort(0)) {
        return Drv::I2cStatus::I2C_OPEN_ERR;
    }
    // SHTP packet: 4-byte header + 21-byte SH-2 Set Feature Command payload.
    U8 pkt[SHTP_HEADER_LEN + 21] = {0};
    const U16 len = static_cast<U16>(sizeof(pkt));
    pkt[0] = static_cast<U8>(len & 0xFF);         // length LSB (incl. header)
    pkt[1] = static_cast<U8>((len >> 8) & 0xFF);  // length MSB
    pkt[2] = SHTP_CH_CONTROL;                      // channel
    pkt[3] = m_imuSeq++;                           // sequence number
    pkt[4] = SH2_SET_FEATURE_CMD;                  // report ID 0xFD
    pkt[5] = SH2_REPORT_ROT_VECTOR;               // feature: rotation vector (0x05)
    // pkt[6] feature flags, pkt[7..8] change sensitivity: left 0.
    // pkt[9..12] report interval in microseconds, little-endian.
    pkt[9] = static_cast<U8>(IMU_REPORT_INTERVAL_US & 0xFF);
    pkt[10] = static_cast<U8>((IMU_REPORT_INTERVAL_US >> 8) & 0xFF);
    pkt[11] = static_cast<U8>((IMU_REPORT_INTERVAL_US >> 16) & 0xFF);
    pkt[12] = static_cast<U8>((IMU_REPORT_INTERVAL_US >> 24) & 0xFF);
    // pkt[13..20] batch interval + sensor-specific config: left 0.
    Fw::Buffer buf(pkt, static_cast<FwSizeType>(sizeof(pkt)));
    return this->i2cWrite_out(0, static_cast<U32>(BAC_I2C_BNO086), buf);
}

Drv::I2cStatus HkCollector::readImu() {
    if (!this->isConnected_i2cRead_OutputPort(0)) {
        return Drv::I2cStatus::I2C_OPEN_ERR;
    }
    const FwSizeType cap = static_cast<FwSizeType>(IMU_READ_LEN);
    Drv::I2cStatus last = Drv::I2cStatus::I2C_READ_ERR;
    bool gotReport = false;

    // Drain queued SHTP input reports, keeping the newest rotation vector.
    for (U8 i = 0; i < IMU_DRAIN_MAX; ++i) {
        U8 rbuf[IMU_READ_LEN] = {0};
        Fw::Buffer rb(rbuf, cap);
        const Drv::I2cStatus st = this->i2cRead_out(0, static_cast<U32>(BAC_I2C_BNO086), rb);
        if (st != Drv::I2cStatus::I2C_OK) {
            last = st;
            break;
        }
        // SHTP header: 15-bit length (incl. header) + continuation bit, channel.
        const U16 plen = static_cast<U16>(
            (static_cast<U16>(rbuf[0]) | (static_cast<U16>(rbuf[1]) << 8)) & 0x7FFF);
        if (plen <= SHTP_HEADER_LEN) {
            // FIFO empty: nothing more queued in the sensor.
            break;
        }
        if (rbuf[2] != SHTP_CH_REPORTS) {
            // Advertisement / command response on another channel; skip it.
            continue;
        }
        // Cargo: optional Base Timestamp Reference (0xFB + 4 bytes), then reports.
        FwSizeType off = SHTP_HEADER_LEN;
        if (off < cap && rbuf[off] == SH2_BASE_TIMESTAMP) {
            off += 5;
        }
        // Rotation Vector report: ID, seq, status, delay, then i/j/k/real as
        // little-endian Q14 int16 (stored raw), then 2-byte accuracy.
        if ((off + 12) <= cap && rbuf[off] == SH2_REPORT_ROT_VECTOR) {
            const FwSizeType q = off + 4;
            m_imuQuatX = static_cast<I16>(static_cast<U16>(rbuf[q]) |
                                         (static_cast<U16>(rbuf[q + 1]) << 8));
            m_imuQuatY = static_cast<I16>(static_cast<U16>(rbuf[q + 2]) |
                                         (static_cast<U16>(rbuf[q + 3]) << 8));
            m_imuQuatZ = static_cast<I16>(static_cast<U16>(rbuf[q + 4]) |
                                         (static_cast<U16>(rbuf[q + 5]) << 8));
            m_imuQuatW = static_cast<I16>(static_cast<U16>(rbuf[q + 6]) |
                                         (static_cast<U16>(rbuf[q + 7]) << 8));
            gotReport = true;
            last = Drv::I2cStatus::I2C_OK;
        }
    }
    // The BNO086 SH-2 firmware exposes no ambient-temperature report alongside the
    // rotation vector, so imuTemp is left reserved (unchanged). See #86.
    return gotReport ? Drv::I2cStatus(Drv::I2cStatus::I2C_OK) : last;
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
