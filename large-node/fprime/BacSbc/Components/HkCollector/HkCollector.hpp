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
#include <bac/i2c_addrs.h>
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
    void reportFailure(Drv::I2cStatus status, U8 bit, const char* sensor);

    //! Enable the BNO086 rotation-vector report (SH-2 Set Feature) over SHTP.
    //! Sent as one I2C write on the control channel; retried on later cycles
    //! until it succeeds (m_imuConfigured).
    //! @return I2C_OK if the command packet was written
    Drv::I2cStatus configureImu();

    //! Pull the latest BNO086 rotation-vector report over SHTP and update the
    //! imuQuat* members. Drains the sensor FIFO (up to a small cap) so the freshest
    //! quaternion wins; the BNO086 SH-2 firmware has no temperature report, so
    //! imuTemp is left reserved (see #86).
    //! @return I2C_OK if a rotation-vector report was decoded this cycle
    Drv::I2cStatus readImu();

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

    // True once the BNO086 rotation-vector feature has been enabled over SHTP.
    bool m_imuConfigured;
    // Outbound SHTP sequence number for the BNO086 control channel.
    U8 m_imuSeq;

    // sensorStatus of the last cycle, so each failure logs once, on its edge.
    U8 m_sensorStatus;
};

}  // namespace BacSbc

#endif
