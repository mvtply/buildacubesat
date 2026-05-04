# bac-docs MkDocs Structure
```
Build a CubeSat Docs
├── Home                            ← mission statement, current status blurb, stay up to date
│                                     (newsletter signup, YouTube, Discord, Codeberg watch),
│                                     quick links (store, roadmap, repo map). `http://docs.buildacubesat.space` links here.
│
├── Getting Started
│   ├── Welcome                     ← section 1 from onboarding concept
│   ├── How to Get Started          ← routing page: develop / use / educate
│   ├── Learn about CubeSats        ← link to relevant page on cubesat-resources.space. Mention upcoming structured course. Unstructured videos, these docs and Discord discussions for now 
│   └── Project Philosophy          ← Cover why open source, accessibility, affordability and availability. Link to about page on buildacubesat.space.
│
├── Developing with BAC             ← `http://dev.buildacubesat.space` links here.
│   ├── System Overview             ← block diagram/s (nodes, comms, software stack)
│   ├── Operating Modes             ← from SW repo
│   ├── bacBus Interconnect         ← pinout, signals, design guide
│   └── Ground Segment              ← YAMCS/fprime-gds context, planned SatNOGS compatibility, NTN downlink mention
│
├── Contributing
│   ├── Where to Contribute         ← hardware, software, structure, docs. Link to relevant onboarding guides.
│   ├── Repositories & Licensing    ← repo map, license summary
│   ├── Tools & Prerequisites       ← high level, links to repo-specific setup in onboarding guides.
│   ├── Community & Communication
│   ├── Governance
│   └── Code of Conduct
│
├── Dev Kit                         ← User story: I got a dev kit and I'm looking for instructions or support. `http://devkit.buildacubesat.space` links here.
│   ├── Overview                    ← what's in the box, what it can do, mention Dev Kit → Edu Kit → Flight Kit
│   ├── Assembly Guide              ← OHAI-style instructions
│   ├── First Boot                  ← flash firmware, power on, verify CAN, see telemetry
│   ├── Next Steps                  ← link to domain-specific onboarding in each repo
│   └── For Educators               ← course material, classroom use (placeholder for now, will move to edu kit)
│
├── Edu Kit                         ← Placeholder for now. "Get notified" link. `http://edukit.buildacubesat.space` links here. Mention upcoming course.
│
├── Flight Kit                      ← Placeholder for now, link to roadmap. "Get notified" link. `http://flightkit.buildacubesat.space` links here.
│
├── Roadmap                         ← mission-level milestones, links to domain project boards
│
├── Support
│   ├── FAQ                         ← common questions
│   └── Customer Support            ← bought a kit? contact info, store link, Discord #devkit-support
│
├── Support the Project             ← Patreon, KoFi, PayPal, invest, contribute code.
│
├── Glossary                        ← 
│
└── Links & Resources               ← links, cubesat-resources.space, YouTube, Discord
```