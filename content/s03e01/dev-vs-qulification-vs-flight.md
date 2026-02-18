# Build a CubeSat Development Kit vs. Qualification vs. Flight Hardware: Requirement Comparison

| Aspect | Development Hardware | Qualification Hardware | Flight Hardware |
|------|----------------------|------------------------|-----------------|
| Intended use | Prototyping, iteration, learning | Environmental and functional verification | On-orbit operation |
| Mechanical tolerances | Relaxed (ISO 2768-1 medium) | CDS-compliant (±0.1mm) | CDS-compliant (±0.1mm), documented |
| Outgassing considerations | Not controlled | Assessed for critical materials | Low-outgassing materials only (TML/CVCM CDS-compliant) |
| Structural materials | Aluminium, FDM plastics | Aluminium, PEEK | Aluminium, PEEK |
| Fastener materials | Steel | Stainless A2/304 | Stainless A2/304, A4/316 |
| Plastics | PLA, PETG, PHA etc. | PEEK | PEEK |
| Anodizing | Type II | Type III | Type III |
| Rail surface roughness | As-machined (~6.3µm) | CDS-compliant (1.6µm) | CDS-compliant (1.6µm), documented |
| Fasteners | Non-locking | Locking where needed, torque-controlled | Locking, torque-controlled, safety-treated, documented |
| Connector & component staking | Not applied | Selective staking (silicone / epoxy) | Mandatory staking with qualified adhesive, documented |
| Adhesives | Any | Space-compatible candidates | Space-qualified, documented |
| Electronic components | Consumer / industrial | Industrial / automotive | Industrial / automotive (non-rad-hard) / space (rad-hard) |
| EMC / EMI considerations | Best effort | Reviewed | Verified, documented |
| Inhibits | Optional / partial | Implemented and tested | CDS-compliant |
| Redundancy | Optional | Subsystem-dependent | Expected where feasible |
| Assembly workmanship | Informal | IPC-guided | IPC-class workmanship |
| Documentation & traceability | Minimal | Partial | Full traceability |
| Test environment | Bench testing | Vibration, TVAC | Qualified by test heritage |
| Lifetime assumptions | Weeks | Months | Years |
| Risk tolerance | High | Medium | Low |
