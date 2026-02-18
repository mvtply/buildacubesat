# Build a CubeSat Development Kit vs. Flight Hardware: Requirement Comparison

| Aspect | Development Hardware | Flight Hardware |
|------|----------------------|-----------------|
| Intended use | Prototyping, iteration | On-orbit operation |
| Mechanical tolerances | Relaxed (ISO 2768-1 medium) | CDS-compliant (±0.1 mm) |
| Outgassing | Not controlled | CDS-compliant (low-outgassing materials only) |
| Structural materials | Aluminium, FDM plastics | Aluminium, PEEK |
| Plastics | PLA, PETG, PHA, etc. | PEEK only |
| Anodizing | Type II | Type III |
| Fasteners | Non-locking | Locking, torque-controlled, safety-treated |
| Connector & component staking | Not applied | Required for connectors and vibration-sensitive components |
| Electronic components | Consumer / industrial | Industrial / automotive / space (rad-hard where required) |
| EMC / EMI considerations | Best effort | Verified, documented |
| Inhibits | Optional / partial | CDS-compliant |
| Redundancy | Optional | Expected where feasible |
| Risk tolerance | High | Low |
