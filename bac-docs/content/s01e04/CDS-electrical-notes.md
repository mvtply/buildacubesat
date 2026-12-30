# CubeSat Standard: Electrical Specs Notes

## Investigate
- Inhibits: What exactly is a physical device? Does this just mean hardware, not software? Is a FET enough or does it have to be a relay?
- Not defined in the CDS: How much electrical power may a CubeSat store? May be defined in LP specs?

## Summary
- CubeSat needs to be electrically inert (except for a battery protection circuit and a real time clock (RTC) that may be powered) until it is deployed.
- RTC frequency shall be less than 320 kHz and it shall draw less than 10 mA.
- This is done with 2 mechanisms: The remove before flight (RBF) feature and 1 or more deployment switches (number depending on LP requirements).
- Deployment switches are momentary switches that are actuated using spring loaded plungers that protrude through the Z+ faces of the rails. As the CubeSat is deployed, the switch may actuate and activate power to the system.
- Deployment switch actuation needs to reset the deployment timers.
- Deployment timers are used to delay the activation of the RF system and deployables after the CubeSat has left the dispenser in order for it to gain some distance to the spacecraft.
- Deployables like antennas can be activated 30 minutes after deployment of the CubeSat.
- The RF system can be activated 45 minutes after deployment.
- The CubeSat itself may power up and boot directly after deployment.
- Umbilical Connectors (aka. power and data cables that need to be accessible on the ground) as well as the RBF feature should all be on the same side. Check LP specs for this.
- Use a battery protection system / battery management system (BPS / BMS) for charging and discharging. Duh.
- Only use [UL-listed](https://en.wikipedia.org/wiki/UL_%28safety_organization%29) batteries.
- RF systems and deployables need at least 3 independent inhibits. TBD what exactly counts as an inhibit. Deployment timers are not inhibits.
- Testing and dispensers will be discussed in a future video.
