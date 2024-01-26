---
markmap:
  colorFreezeLevel: 2
  initialExpandLevel: 1
  maxWidth: 300
  embedAssets: true
---

# Build a CubeSat
## CubeSat
### Publications/References
#### Standards
###### [CalPoly CubeSat Standard](https://static1.squarespace.com/static/5418c831e4b0fa4ecac1bacd/t/5f24997b6deea10cc52bb016/1596234122437/CDS%2BREV14%2B2020-07-31%2BDRAFT.pdf)
- [Air Force Space Command Manual 91-710, Range Safety User Requirements Manual (AFSPCMAN 91-710)](https://nmsu.contentdm.oclc.org/digital/collection/NMSGCBOK/id/501/)
- [General Environmental Verification Standard for GSFC Flight Programs and Projects (GSFC-STD-7000 A)](https://standards.nasa.gov/standard/GSFC/GSFC-STD-7000)
- [LSP Program Level P-POD and CubeSat Requirements Document (LSP-REQ-317.01 B)](https://www.nasa.gov/wp-content/uploads/2018/01/627972main_lsp-req-317_01a.pdf)
- [NASA Procedural Requirements for Limiting Orbital Debris (NPR 8715.6B](https://nodis3.gsfc.nasa.gov/displayDir.cfm?t=NPR&c=8715&s=6B))
- [Space and Missile Systems Center Standard Test Requirements for Launch, Upper-Stage and Space Vehicles (SMC-S-016)](https://explorers.larc.nasa.gov/2019APSMEX/MO/pdf_files/SMC-S-016_05SEP2014.pdf)
- [Standard Materials and Processes Requirements for Spacecraft (NASA-STD-6016)](https://standards.nasa.gov/standard/NASA/NASA-STD-6016)
#### Conventions
- [PC/104](https://en.wikipedia.org/wiki/PC/104)
#### Guides
- [NASA CubeSat 101](https://www.nasa.gov/wp-content/uploads/2017/03/nasa_csli_cubesat_101_508.pdf)
- [Nanoracks CubeSat Deployer Interface Definition](https://nanoracks.com/wp-content/uploads/Nanoracks-CubeSat-Deployer-NRCSD-IDD.pdf)
- [Nanoracks Lithium-Ion Batteries Test Requirements](https://nanoracks.com/wp-content/uploads/Nanoracks-Test-Requirements-for-Lithium-Ion-Batteries.pdf)
#### Resources
- [ESA Space Related Standards](https://www.esa.int/About_Us/Business_with_ESA/Space_Related_Standards2)
- [NASA Technical Standards](https://standards.nasa.gov/NASA-Technical-Standards)
### Specs
#### Bus
##### Structure
- Size: 2U, no tuna cans
- Dimensions: 227 x 100 x 100 mm
- Mass: ≤ 4 kg
##### RF
###### Low Bandwidth Amateur UHF for Beacon, TT&C
###### High Bandwidth S-Band for Payload Downlink
- Assumption: Starlink-like direct-to-cell service will be viable in LEO by 2030
##### GNC
- Positioning via GPS and Sun or Star Sensors
- Attitude determination via IMU
- Active attitude control via magnetorquers
- No Propulsion
##### Deployables
- UHF tape measure style antennae
##### Power Budget
##### Imaging Capabilities
- CCD star sensor
- EO only in payload
##### Compute Capabilities
- Nothing fancy
- Software mainly written in Python and Lua
#### Payloads
##### Primary
- Volume: 0.5U (3 PCBs: RF, Imaging, SBC)
- Power budget: 5V 3A + what the DTC modem needs
- RF: DTC high bandwidth downlink
- Compute: CM4-like
- Imaging: Along the lines of FLIR Blackfly
##### Secondary (Hosted)
- Volume: 0.25U (1-2 PCBs)
- Power Budget: 5V 1A
- RF: DTC High Bandwidth Downlink through primary payload
#### Safety and Security Features
#### Orbital Profile
#### Service Life
#### Observed Standards
#### Aspirational Financial Budget
##### Single-quantity Manufacturing: $2500
- Using a mix of low-cost manufacturing providers and in-house manufacturing
- No COTS satellite parts, only consumer-grade and hardware
##### Testing and Integration: $2000
- Thorough in-house testing to reduce cost
- Assumption: Amateur CubeSat projects will become more commonplace by then, so testing and integration will become more affordable
- Potential University Collaboration for affordable testing
##### Launch: $5000
- Assumption: Launch become dramatically less expensive in the coming decade
##### Ground Station and Operational Expenses: $500
- Recurring cost should be low
- UHF Tracking Mount and Ground Segment made in-house
- Assumption: Starlink-like direct-to-cell service will be viable in LEO by 2030

#### Aspirational Time Frame
- Launch NET 2035
### Structure
#### Mechanical Design
- Standards and Certifications
- Subsystem Definition
- Architecture
- Interfaces
#### CAD
#### Prototyping
#### Fabrication
##### Standards and Sustainability Considerations
##### COTS vs. Fab Service vs. In-house Manufacturing
- Rails
- Panels
- Deployment Switches
##### Materials Selection
- Structure
- Fasteners
##### Craftsmanship
- Inventory and Parts Tracking
- Assembly Documentation
- Workholding
- Mechanical Accuracy
- Screw Stacking and Tensioning
### Hardware
#### Electronics Design
##### Standards and Certifications
- [Sparkfun MicroMod](https://www.sparkfun.com/micromod)
##### Subsystem Definition
##### Architecture
##### Interfaces
#### Thermal Management
- Thermal Design
- Simulation
- Verification
- Implementation
#### Bus
##### EPS
###### RBF Feature
###### Deployment Switches
###### PV
###### Batteries
- Charging
- Discharging
- Protection
##### GNC
###### ADCS Design
- Physics and Maths
- PID Controller Implementation
- Simulation
###### Implementation
- Guidance: Sensors (Sun/Star, GPS, IMU)
- Navigation: Compute
- Control: Magnetorquers
##### SBC (OBC)
- Primary
- Secondary
##### Communications (C&DH)
###### Comms uC
- Primary
- Secondary
###### RF
- Amateur UHF Beacon
- Amateur UHF TT&C Low Bandwidth Downlink and Uplink
##### Deployables
- UHF tape measure style antennae
#### Payload
##### Imaging System
- Spatial Resolution
- Temporal Resolution
- Spectral Band
##### RF: High Bandwidth Downlink
##### Compute
#### Prototyping
#### Fabrication
##### Standards and Sustainability Considerations
- [RoHS](https://environment.ec.europa.eu/topics/waste-and-recycling/rohs-directive_en)
- [ECSS-Q-ST-70-61C – High reliability assembly for surface mount and through hole connections (8 April 2022)](https://ecss.nl/standard/ecss-q-st-70-61c-high-reliability-assembly-for-surface-mount-and-through-hole-connections-8-april-2022/)
##### COTS vs. Fab Service vs. In-house Manufacturing
- What has to be COTS?
- What makes sense to DIY?
- Service Provider Selection
##### Environment
- Setting Up a Reasonably Affordable, Reasonably Clean Room
- ESD Considerations
- Storage and Transportation
##### Materials Selection
###### Metal Alloys
- Aluminium 6061 for Structure
- Steel 401 for Deployable Antennae
###### PCB Substrate and Coating
###### Thermal Compounds
###### Components
###### Batteries
##### Craftsmanship
- Inventory and Parts Tracking
- Assembly Documentation
- Workholding
- Mechanical Accuracy
- Solder and Soldering
#### Testing
### Firmware (Bus)
#### Standards and Certifications
- [NASA-STD-8739.8](https://standards.nasa.gov/standard/nasa/nasa-std-87398)
#### Subsystem Definition
#### Architecture
#### Interfaces
### Software (Payload)
- Standards and Certifications
- Subsystem Definition
- Architecture
- Interfaces
### Iterations
#### HABsat
- Stratospheric exploration and learning platform
#### Flatsat
- Many iterations
#### Integrated Prototype
- Few Iterations
#### Engineering Model
- Penultimate Iteration
#### Flight Model
- Final Iteration
## Ground Segment
### Hardware
- RF (TT&C Low Bandwidth Downlink and Uplink)
- Tracking
- Compute
### Software
- Cloud Infrastructure (High Bandwidth Downlink)
- RF (TT&C Low Bandwidth Downlink and Uplink)
- Dashboard
- Backup
### Operations
- Testing
- Interpreting a TLE
- AOS
- Routine
## Launch
### Finding a Rideshare Provider
### Testing
- Mechanical (Shaker Table)
- TVAC
- EMI/EMC
### Integration
### Launch and Deployment
## Legal
- Int’l Legal Framework
- Regulations
- Legal Form
- Licensing
## Business
- Budgeting
- Financing
- Insurance
## Tools, Skills and Considerations
### Sustainability
#### Orbital Debris Mitigation
#### Deorbiting
#### Sustainable Materials
- ROHS
- Lead-free components
### Systems Engineering
### Documentation
#### Doc Requirements
- Insurance
- Licensing
- Testing
- Integration
- Launch
### Version Control
### Open Source Hardware and Software
### Software Development
### Design for Manufacturing
### Design with Redundancy
### Testing
- Holistic Approach
- CI/CD
### Electronics Design
### CAD
### CAM
### Sourcing
- Supply Chain Considerations
