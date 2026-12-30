# Safety
## Pre-Flight
- Avoid obstructions at launch site
- Keep guests away from potentially falling objects
- Have fire extinguisher (lots of electronics on a hot day) and first aid kit (humans) at hand

## Flight
- Run trajectory sims to ensure LZ in low population area
- Ensure working APR-S transmitter

# Regulations (Switzerland)
- Launch site more than 5 km away from Airport
- Payload less than 2 kg
- Use helium
- Have 1M CHF personal liability insurance

# OPs
## Pre-Flight
- 07:30 Arrival at launch site, unload
- 08:00 Start setting up
- 10:00 Arrival of video crew
- 10:30 Ready for arrival of guests
- 10:45 Boot prototype and start monitoring system health
- 11:00 Planned arrival of Guests
- 11:25 Start live stream
- 11:30 Start helium loading ops
- 11:30 Start trajectory predictions in 30 min interval
- 11:30 Start monitoring ADS-B flight tracker
- 11:45 Achieve nominal neck lift
- 11:50 Go/No-Go Poll: Flight trajectory, system health, flight tracker
- 11:55 Start high-rate telemetry recording
- 12:00 Release

## Flight
- 12:00 Monitoring:
    - Ground visual via tracking platform
    - Primary and secondary video downlinks
    - LoRa telemetry downlink
- 12:10 Conclude live stream
- 12:15 Start packing up
- 13:00 Clear out, lunch break

## Recovery
- 13:30 Payload lands, start driving in direction of most recent known location
- TBD Arrival near recovery site. Determine feasibility, decide on recovery attempt
- Do not attempt recovery if there is any danger!

### Recovery Packing List
- Water, snacks
- Sun protection
- Head Lamp
- Sturdy shoes
- Rain coat
- Insect spray
- First aid kit
- Knife
- Bag for storing payload and debris
- Swimwear

# RF Notes
## Downlink From Payload
- Video Primary: RPi CM5 CAM0 over 5 GHz Wifi
- Video Secondary: DJI O4 Air Unit Pro over 5 GHz proprietary
- Telemetry during flight: LoRa on 868 MHz to two ground stations
- Telemetry after flight: LTE

## Deconflicting RF
- Use RF bands as far apart as possible:
    - Backup video in low 5 GHz range, Wifi in higher range
    - Wireless video at launch site on 2.4 GHz
    - Potentially use Starlink (Ka, Ku) for launch site connectivity
- Use narrow bandwidth
- Ask guests to turn on flight mode
- Stay firmly within legal limits for all transmitters

