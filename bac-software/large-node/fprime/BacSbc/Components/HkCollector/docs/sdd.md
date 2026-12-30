# BacSbc::HkCollector

Housekeeping collector. Periodically reads the carrier's BNO086 IMU over SPI and
publishes its rotation vector (quaternion) over SHTP / SH-2 as F Prime telemetry,
and the CM5's CPU temperature from the kernel's thermal zone 0. The v2 carrier
has no power monitor of its own, so the INA260 reads of v1r1 are gone.

## Hardware notes

### BNO086 IMU (rotation vector)

The v2 carrier wires the BNO086 (U601) in SPI mode on SPI1 CE0 (`/dev/spidev1.0`,
mode 3), with H_INTN on GPIO12, NRST on GPIO16 (pulled down: the part stays in
reset until GPIO16 goes high) and PS0/WAKE on GPIO24 (pulled up). PS0/WAKE must
be high when NRST is released, or the part boots in another protocol. No kernel
driver is involved: the component talks SHTP to the part itself.

A cycle:

1. The first one drives WAKE high, holds NRST low for 10 ms and releases it.
2. While H_INTN is low, read one SHTP packet: header and cargo in one 384-byte
   transfer, under one chip select, as CEVA's SH-2 SPI HAL reads one. A packet
   longer than that is decoded as far as it goes; its rest comes behind a
   continuation header and is drained without decoding. When the part streams
   and no rotation vector came yet, H_INTN is polled every millisecond for up to
   250 ms, past the 200 ms of the stream, so a report that falls between two
   ticks is read in the cycle. Up to eight reads per cycle.
3. Until the part streams, send the SH-2 Set Feature for the rotation vector at
   5 Hz: WAKE low, H_INTN low within 10 ms, WAKE high, one full-duplex transfer.
   What the part sends during the write is decoded like any other packet.
4. Send the Set Feature again after a reset complete on channel 1, when the part
   reset itself, or after three cycles in a row with no rotation vector. One
   empty cycle sends none, since a Set Feature restarts the stream.

A reports packet is walked report by report: Base Timestamp Reference and
Timestamp Rebase are stepped over, rotation vectors decoded, the newest
winning; any other report, or a rotation vector cut short, ends the walk.

Each cycle with no rotation vector or other than one read logs IMU_CYCLE, ten
a minute at most, a diagnostic the event manager filters by default and the
console of the image shows: H_INTN at the tick, the reads, the rotation
vectors, and per read the channel and first report ID (`3/FB`), with `?ID`
where the walk of a reports packet stopped, `-` for an empty read and `SF` for
the Set Feature, so a bench run tells why a cycle had no rotation vector. One
read with two rotation vectors, which the part sends now and then, is a
normal cycle.

`schedIn` is async, so the transfers run on the component's own thread, one
cycle at a time with `POLL_SENSORS`, and a tick the queue cannot take is
dropped. A silent BNO086 counts as failed only after three cycles, the time the
part needs to leave reset and stream. SENSOR_READ_FAIL then carries the
`Drv.SpiStatus` of the step that failed:

| errCode | Meaning |
|---|---|
| SPI_OPEN_ERR (1) | `/dev/spidev1.0` or an IMU pin is not open |
| SPI_CONFIG_ERR (2) | H_INTN never answered WAKE, so no Set Feature went out |
| SPI_OTHER_ERR (5) | no rotation vector this cycle, the wait for one included, or a transfer failed, which the SPI driver logs as SPI_WriteError |

The dev CM5 has no BNO086, so the IMU path runs against the simulated part of
the unit tests and is validated on the carrier.

The BNO086 SH-2 firmware exposes no ambient-temperature report alongside the
rotation vector, so the `imuTemp` channel is left reserved and is never sent. See #86.

### CM5 CPU temperature

Each cycle reads `/sys/class/thermal/thermal_zone0/temp`, millidegrees Celsius,
and sends it as `cpuTemp` in tenths of a degree, rounded, in a packet of its own
(`CpuTemp`, id 24). Zone 0 is the CPU on the CM5 today; its `type` is read once, and a
zone 0 that is not `cpu-thermal` is never sent as the CPU, which catches a kernel
that numbers its zones another way. Until the `type` file opens and holds a line,
it is tried again each cycle. SENSOR_READ_FAIL for `CPU` carries:

| errCode | Meaning |
|---|---|
| 1 | a file of thermal zone 0 does not open, or its `type` reads empty |
| 2 | `temp` holds no temperature, one I16 cannot hold in tenths, or a line of 31 characters or more |
| 3 | zone 0 is not `cpu-thermal` |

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
| cpuTemp | CM5 CPU temperature in tenths of a degree Celsius, from thermal zone 0 |
| sensorStatus | Sensors that answered on the last cycle: bit 2 BNO086, bit 3 CPU temperature; bits 0 and 1, the INA260s of v1r1, stay unused |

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
| 2026-11 | From the bench on the v2r1 carrier: one transfer per packet, a wait for the stream's next report, the Set Feature again only after a reset complete or three empty cycles, IMU_CYCLE |
| 2026-11 | IMU_CYCLE only for a cycle with no rotation vector or other than one read, ten a minute at most (#258) |
| 2026-12 | CM5 CPU temperature from thermal zone 0 as `cpuTemp`, bit 3 of `sensorStatus`, its zone type read once (#334) |
