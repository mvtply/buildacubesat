# SPDX-License-Identifier: Apache-2.0

module BacSbc {
    @ Housekeeping: the carrier's BNO086 and the CM5's CPU temperature, scheduled by a 1 Hz rate group.
    active component HkCollector {

        # ------------------------------------------------------------------
        # Commands
        # ------------------------------------------------------------------

        @ Reset all HK counters to zero.
        async command RESET

        @ Force an immediate sensor poll (outside normal rate group).
        async command POLL_SENSORS

        # ------------------------------------------------------------------
        # Telemetry
        # ------------------------------------------------------------------

        @ BNO086 quaternion W component (Q14 fixed-point).
        telemetry imuQuatW: I16

        @ BNO086 quaternion X component (Q14 fixed-point).
        telemetry imuQuatX: I16

        @ BNO086 quaternion Y component (Q14 fixed-point).
        telemetry imuQuatY: I16

        @ BNO086 quaternion Z component (Q14 fixed-point).
        telemetry imuQuatZ: I16

        @ BNO086 temperature in deci-Celsius.
        telemetry imuTemp: I16 \
            format "{} dC"

        @ Sensors that answered on the last cycle: bit 2 BNO086, bit 3 CPU; bits 0 and 1 stay unused.
        telemetry sensorStatus: U8

        @ CM5 CPU temperature in deci-Celsius, from thermal zone 0.
        telemetry cpuTemp: I16 \
            format "{} dC"

        # ------------------------------------------------------------------
        # Events
        # ------------------------------------------------------------------

        @ All sensors read successfully.
        event SENSOR_READ_OK \
            severity diagnostic \
            format "HkCollector: sensor read complete"

        @ A BNO086 cycle with no rotation vector or other than one read, ten a minute at most.
        event IMU_CYCLE(
            intAtTick: Fw.Logic,
            reads: U8,
            vectors: U8,
            entries: string size 96
        ) \
            severity diagnostic \
            format "HkCollector: BNO086 cycle, H_INTN {} at the tick, {} reads, {} rotation vectors: {}" \
            throttle 10 every {seconds = 60}

        @ A sensor read failed; errCode is the Drv.SpiStatus of the failed step, 1 to 3 for the CPU (SDD).
        event SENSOR_READ_FAIL(
            sensor: string size 32,
            errCode: I32
        ) \
            severity warning high \
            format "HkCollector: failed to read {} (err={})"

        # ------------------------------------------------------------------
        # Ports
        # ------------------------------------------------------------------

        @ Scheduler input, served on the component's thread like the commands.
        async input port schedIn: Svc.Sched drop

        @ Health ping input
        async input port pingIn: Svc.Ping

        @ Health ping output
        output port pingOut: Svc.Ping

        @ SHTP transfers with the BNO086 on SPI1 CE0, mode 3.
        output port imuSpi: Drv.SpiWriteRead

        @ BNO086 H_INTN: low while the part holds a packet or answers WAKE.
        output port imuInt: Drv.GpioRead

        @ BNO086 NRST: low holds the part in reset.
        output port imuReset: Drv.GpioWrite

        @ BNO086 PS0/WAKE: high through reset selects SPI, low asks for a host write.
        output port imuWake: Drv.GpioWrite

        ###############################################################################
        # Standard AC Ports: Required for Channels, Events, Commands, and Parameters  #
        ###############################################################################
        @ Port for requesting the current time
        time get port timeGetOut

        @ Enables command handling
        import Fw.Command

        @ Enables event handling
        import Fw.Event

        @ Enables telemetry channels handling
        import Fw.Channel
    }
}
