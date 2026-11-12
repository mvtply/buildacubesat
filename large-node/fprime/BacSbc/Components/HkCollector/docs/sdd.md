# BacSbc::HkCollector

Housekeeping collector. Periodically reads the carrier's BNO086 IMU over I2C
and publishes its rotation vector (quaternion) over SHTP / SH-2 as F Prime
telemetry. The v2 carrier has no power monitor of its own: the EPS reports the
3V3 and 5V rails in its housekeeping, so the INA260 reads of v1r1 are gone.

## Hardware notes

### BNO086 IMU (rotation vector)

The v1r1 carrier wires the BNO086 on I2C address 0x4A. The SH-2 protocol uses
I2C clock stretching, which the Raspberry Pi RP1 I2C controller is known to
mishandle, so IMU read reliability is a hardware-validation item on the real
carrier (tracked in #86 / #88). The component is therefore tolerant of IMU read
failures: it enables the rotation-vector stream once (retried until it takes),
then drains the latest report each cycle, and a failed IMU read does not fail
the overall housekeeping cycle.

The CM5 dev board exposes no `/dev/i2c-1`, so the IMU path cannot be exercised
there; it is validated only on the real carrier.

The BNO086 SH-2 firmware exposes no ambient-temperature report alongside the
rotation vector, so the `imuTemp` channel is left reserved and is never sent. See #86.

## Port Descriptions
| Name | Description |
|---|---|
| schedIn | Rate-group tick that drives the read/publish cycle |
| i2cWrite / i2cRead | I2C transactions to the BNO086 |

## Telemetry
| Name | Description |
|---|---|
| imuQuatW / imuQuatX / imuQuatY / imuQuatZ | BNO086 rotation vector (Q14) |
| sensorStatus | Sensors that answered on the last cycle: bit 2 BNO086; bits 0 and 1, the INA260s of v1r1, stay unused |

A sensor that does not answer sends none of its channels, so the ground sees
no value instead of a zero that reads like a measurement; `sensorStatus` says
which sensors answered, and SENSOR_READ_FAIL comes once per sensor, when it
stops answering.

## Change Log
| Date | Description |
|---|---|
| 2026-06 | Add BNO086 rotation vector over SHTP; document IMU hardware caveats |
| 2026-11 | Send a sensor's channels only when it answered; `sensorStatus`; one SENSOR_READ_FAIL per sensor edge |
| 2026-11 | Drop the INA260 reads and channels; bit 2 of `sensorStatus` stays the BNO086 |
