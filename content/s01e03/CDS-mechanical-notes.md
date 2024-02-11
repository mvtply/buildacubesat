# CubeSat Standard: Mechanical Specs Notes

## Investigate
- How are Total Mass Loss (TML) and Collected Volatile Condensable Material (CVCM) defined exactly?
- Passive magnets: What does 0.5 Gauss above Earth's magnetic field mean?
- What does "The CubeSat shall be designed to accommodate ascent venting per ventable volume/area of less than 50.8 meters (2000 inches)." mean?
- Does the CubeSat get integrated into the dispenser with the Z- side first. Not accounting for attitude control and tumbling, will it orbit in the Z+ direction as it probably gets deployed retrograde?
- Learn more about surface roughness, (hard) anodization and cold welding.
- Check deployment switch and separation spring location (Z+?)
- Compare mass budget for different launch providers.
- Look into separation mechanisms. Do LPs still recquire them?

## Summary
- Purpose: "... to help ensure the success and safety of the mission, as well as provide
baseline requirements for CubeSat developers to design their spacecraft, such that they will be compatible with as many CubeSat dispensers and launch opportunities as possible."
- Launch Provider specs take precedence!
- All parts of the CubeSat shall remain attached to the CubeSat. Leave no debris behind.
- Chose only low-outgassing materials. Max. total mass loss: 1% (10g per kg)
- Appendix B is your friend! Find all relevant dimensions and tolerances in the drawings there
- Coordinate system: Z is the long edge, origin is at the geometric center
- Rails are important and need to be sized and spaced correctly. Min. 8.5mm x 8.5mm with a 1mm fillet on the outside edge and a chamfer on the contacting end. Contact surface: min. 6.5mm x 6.5mm
- Protrusions: No more than 6.5mm beyond the plane of the rails. Measure according to [CIFP](https://www.cubesat.org/s/CP-CIFP-20W-Public-Version.pdf)
- Side panels may not overlap the rails
- Z- and Z+ standoffs: 0.1mm - 7.0mm
- Z- side gets inserted into the dispenser first, so Z+ will be out first
- Just looking at the [CIFP](https://www.cubesat.org/s/CP-CIFP-20W-Public-Version.pdf) makes a lot more clear
- Deployables need to be constrained to the envelope of the CubeSat when stowed. Duh.
- Deployment switches are located in the Z+ rail ends
- Maximum mass for 2U is specified to be 4kg, but this may be less. Check launch provider specs.
- Center of gravity: +/- 20mm in X and Y and +/- 45mm in Z for 2U.
- Materials for the structure: Aluminum 6061 and 7075. I will go with 6061 for the lower price. Hard anodized for sure.
- Separation spring on the Z- face: Max. 6.7N force and more than 2.5mm stroke.


