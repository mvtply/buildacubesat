# BacSbc::HkCollector

Housekeeping collector. Periodically reads the carrier's BNO086 IMU over SPI and
publishes its rotation vector (quaternion) over SHTP / SH-2 as F Prime telemetry.
The v2 carrier has no power monitor of its own: the EPS reports the 3V3 and 5V
rails in its housekeeping, so the INA260 reads of v1r1 are gone.

## Hardware notes

### BNO086 IMU (rotation vector)

The v2 carrier wires the BNO086 (U601) in SPI mode on SPI1 CE0 (`/dev/spidev1.0`,
mode 3), with H_INTN on GPIO12, NRST on GPIO16 (pulled down: the part stays in
reset until GPIO16 goes high) and PS0/WAKE on GPIO24 (pulled up). PS0/WAKE must
be high when NRST is released, or the part boots in another protocol. No kernel
driver is involved: the component talks SHTP to the part itself.

A cycle:

1. The first one drives WAKE high, holds NRST low for 10 ms and releases it.
2. While H_INTN is low, read one SHTP packet: a 4-byte transfer for the header,
   then, once H_INTN is low again, the whole packet in one transfer. A
   header-only transfer takes none of the cargo, so the second one starts again
   with the header. A packet longer than the 384-byte buffer is decoded as far
   as it goes; its rest comes behind a continuation header and is drained
   without decoding. Up to eight packets per cycle.
3. Until the part streams, send the SH-2 Set Feature for the rotation vector at
   5 Hz: WAKE low, H_INTN low within 10 ms, WAKE high, one full-duplex transfer.
   What the part sends during the write is decoded like any other packet.
4. After a cycle with no rotation vector, send the Set Feature again, which
   covers a reset of the part.

`schedIn` is async, so the transfers run on the component's own thread, one
cycle at a time with `POLL_SENSORS`, and a tick the queue cannot take is
dropped. A silent BNO086 counts as failed only after three cycles, the time the
part needs to leave reset and stream. SENSOR_READ_FAIL then carries the
`Drv.SpiStatus` of the step that failed:

| errCode | Meaning |
|---|---|
| SPI_OPEN_ERR (1) | `/dev/spidev1.0` or an IMU pin is not open |
| SPI_CONFIG_ERR (2) | H_INTN never answered WAKE, so no Set Feature went out |
| SPI_OTHER_ERR (5) | no rotation vector this cycle, or a transfer failed, which the SPI driver logs as SPI_WriteError |

The dev CM5 has no BNO086, so the IMU path runs against the simulated part of
the unit tests and is validated on the carrier.

The BNO086 SH-2 firmware exposes no ambient-temperature report alongside the
rotation vector, so the `imuTemp` channel is left reserved and is never sent. See #86.

## Port Descriptions
| Name | Description |
|---|---|
| schedIn | Rate-group tick that drives the read/publish cycle, on the component's thread |
| imuSpi | SHTP transfers with the BNO086 |
| imuInt / imuReset / imuWake | BNO086 H_INTN, NRST and PS0/WAKE |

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
| 2026-11 | BNO086 over SPI1 with H_INTN, NRST and PS0/WAKE on GPIO; `schedIn` async; three settle cycles |
