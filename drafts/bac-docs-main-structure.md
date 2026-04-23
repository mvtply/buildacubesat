# bac-docs MkDocs Structure
```
Build a CubeSat Docs
├── Home                            ← mission statement, current status blurb, stay up to date
│                                     (newsletter signup, YouTube, Discord, Codeberg watch),
│                                     quick links (store, roadmap, repo map)
│
├── Getting Started
│   ├── Welcome                     ← section 1 from onboarding concept
│   ├── How to Get Started          ← routing page: develop / use / educate
│   ├── What is a CubeSat?
│   └── Project Philosophy
│
├── Architecture
│   ├── System Overview             ← block diagram/s (nodes, comms, software stack)
│   ├── Operating Modes
│   ├── bacBus Interconnect         ← pinout, signals, design guide
│   └── Ground Segment              ← YAMCS/fprime-gds context, planned SatNOGS compatibility, NTN downlink mention
│
├── Contributing
│   ├── Where to Contribute         ← hardware, software, structure, docs
│   ├── Repositories & Licensing    ← repo map, license summary
│   ├── Tools & Prerequisites       ← high level, links to repo-specific setup
│   ├── Community & Communication
│   ├── Governance
│   └── Code of Conduct
│
├── Dev Kit                         ← "How to use BAC"
│   ├── Overview                    ← what's in the box, what it can do, mention Dev Kit → Edu Kit → Flight Kit
│   ├── Assembly Guide              ← OHAI-style instructions
│   ├── First Boot                  ← flash firmware, power on, verify CAN, see telemetry
│   ├── Next Steps                  ← link to domain-specific onboarding in each repo
│   └── For Educators               ← course material, classroom use (placeholder for now)
│
├── Roadmap                         ← mission-level milestones, links to domain project boards
│
├── Support
│   ├── FAQ                         ← common questions
│   └── Customer Support            ← bought a kit? contact info, store link, Discord #support
│
├── Support the Project             ← Patreon, KoFi, PayPal, contribute code
│
├── Glossary
│
└── Links & Resources               ← links, cubesat-resources.space, YouTube, Discord
```