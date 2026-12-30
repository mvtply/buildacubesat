/* SPDX-License-Identifier: Apache-2.0 */

// ======================================================================
// \title  HkCollector.hpp
// \author nate
// \brief  hpp file for HkCollector component implementation class
// ======================================================================

#ifndef BacSbc_HkCollector_HPP
#define BacSbc_HkCollector_HPP

#include "BacSbc/Components/HkCollector/HkCollectorComponentAc.hpp"

extern "C" {
#include <bac/msg_defs.h>
#include <bac/node_ids.h>
}

namespace BacSbc {

class HkCollector final : public HkCollectorComponentBase {
    // The unit tests give the CPU temperature a thermal zone of their own.
    friend class HkCollectorTester;

  public:
    //! Room of the IMU_CYCLE trace: ten entries of eight characters, their spaces and the terminator.
    static constexpr FwSizeType IMU_TRACE_SIZE = 96;

    //! Room of the path of the CPU's thermal zone directory.
    static constexpr FwSizeType CPU_ZONE_DIR_SIZE = 128;

    //! Construct HkCollector component.
    //! @param compName  component instance name
    HkCollector(const char* compName);

  private:
    // ----------------------------------------------------------------------
    // Handler implementations for typed input ports
    // ----------------------------------------------------------------------

    //! Handler implementation for schedIn
    //!
    //! Scheduler input
    void schedIn_handler(FwIndexType portNum,  //!< The port number
                         U32 context           //!< The call order
                         ) override;

    //! Handler implementation for pingIn
    //!
    //! Health ping input
    void pingIn_handler(FwIndexType portNum,  //!< The port number
                        U32 key               //!< The key value
                        ) override;

    //! Read the BNO086 and the CPU temperature, and write the telemetry of each that answered.
    void readSensors();

    //! Log SENSOR_READ_FAIL when the sensor of bit stopped answering this cycle.
    void reportFailure(I32 code, U8 status, U8 bit, const char* sensor);

    //! Write cpuTemp from the CPU's thermal zone; 0 when written, else the errCode of SENSOR_READ_FAIL.
    I32 readCpuTemp();

    //! A file's first line in the CPU's thermal zone, empty when too long; false when it does not open.
    bool readZoneLine(const char* name, char* line, FwSizeType size);

    //! One BNO086 cycle: release once, drain, enable the rotation vector; SPI_OK when one arrived.
    Drv::SpiStatus pollImu();

    //! Read what the part holds and, while it streams with no rotation vector yet, wait for its next report.
    Drv::SpiStatus drainImu();

    //! Hold WAKE high and release NRST, which boots the part in SPI mode.
    Drv::SpiStatus releaseImu();

    //! True while H_INTN is low.
    bool imuPending();

    //! Poll H_INTN for up to IMU_INT_POLLS milliseconds.
    bool waitImuPending();

    //! Read one SHTP packet, header and cargo in one transfer.
    Drv::SpiStatus readImuPacket();

    //! Trace a packet the part sent and decode what it carries.
    void takeImuPacket(const U8* buf, FwSizeType size);

    //! Append an entry to the trace of this cycle, when it fits.
    void traceImu(const char* entry);

    //! Send the SH-2 Set Feature that streams the rotation vector, after the WAKE handshake.
    Drv::SpiStatus configureImu();

    //! One full-duplex transfer of len bytes with the part.
    Drv::SpiStatus transferImu(U8* tx, U8* rx, FwSizeType len);

    //! Decode the rotation vectors of a reports packet; false at a report it cannot step over.
    bool parseImuReports(const U8* buf, FwSizeType end, U8& stopped);

  private:
    // ----------------------------------------------------------------------
    // Handler implementations for commands
    // ----------------------------------------------------------------------

    //! Handler implementation for command RESET_COUNTERS
    //!
    //! Reset all HK counters to zero.
    void RESET_cmdHandler(FwOpcodeType opCode,  //!< The opcode
                          U32 cmdSeq            //!< The command sequence number
                          ) override;

    //! Handler implementation for command RESET_COUNTERS
    //!
    //! Force an immediate sensor poll (outside normal rate group).
    void POLL_SENSORS_cmdHandler(FwOpcodeType opCode,  //!< The opcode
                                 U32 cmdSeq            //!< The command sequence number
                                 ) override;

    // ------------------------------------------------------------------
    // State
    // ------------------------------------------------------------------

    // BNO086 IMU
    I16 m_imuQuatW;
    I16 m_imuQuatX;
    I16 m_imuQuatY;
    I16 m_imuQuatZ;
    I16 m_imuTemp_dC;

    // NRST released.
    bool m_imuReleased;
    // Set Feature sent, and the part streamed since.
    bool m_imuConfigured;
    // A rotation vector arrived this cycle.
    bool m_imuFresh;
    // Outbound SHTP sequence number for the BNO086 control channel.
    U8 m_imuSeq;
    // Cycles left before a silent BNO086 counts as failed.
    U8 m_imuSettleCycles;
    // Cycles in a row without a rotation vector.
    U8 m_imuSilentCycles;
    // Read transfers and rotation vectors of this cycle, and what each transfer brought.
    U8 m_imuReads;
    U8 m_imuVectors;
    char m_imuTrace[IMU_TRACE_SIZE];
    FwSizeType m_imuTraceLen;

    // CM5 CPU temperature: its thermal zone, and the type of the zone once it was read.
    enum class CpuZone : U8 { UNREAD, CPU, OTHER };
    char m_cpuZoneDir[CPU_ZONE_DIR_SIZE];
    CpuZone m_cpuZone;

    // sensorStatus of the last cycle, so each failure logs once, on its edge.
    U8 m_sensorStatus;
};

}  // namespace BacSbc

#endif
