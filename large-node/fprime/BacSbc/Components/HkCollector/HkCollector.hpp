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
  public:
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

    //! Read the BNO086 and write its telemetry when it answered.
    void readSensors();

    //! Log SENSOR_READ_FAIL when the sensor of bit stopped answering this cycle.
    void reportFailure(I32 code, U8 status, U8 bit, const char* sensor);

    //! One BNO086 cycle: release once, drain, enable the rotation vector; SPI_OK when one arrived.
    Drv::SpiStatus pollImu();

    //! Hold WAKE high and release NRST, which boots the part in SPI mode.
    Drv::SpiStatus releaseImu();

    //! True while H_INTN is low.
    bool imuPending();

    //! Poll H_INTN for up to IMU_INT_POLLS milliseconds.
    bool waitImuPending();

    //! Read one SHTP packet, header first; more turns false when the part had nothing to send.
    Drv::SpiStatus readImuPacket(bool& more);

    //! Send the SH-2 Set Feature that streams the rotation vector, after the WAKE handshake.
    Drv::SpiStatus configureImu();

    //! One full-duplex transfer of len bytes with the part.
    Drv::SpiStatus transferImu(U8* tx, U8* rx, FwSizeType len);

    //! Decode the rotation vectors of a reports-channel SHTP packet; the newest wins.
    void parseImuPacket(const U8* buf, FwSizeType len);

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

    // sensorStatus of the last cycle, so each failure logs once, on its edge.
    U8 m_sensorStatus;
};

}  // namespace BacSbc

#endif
