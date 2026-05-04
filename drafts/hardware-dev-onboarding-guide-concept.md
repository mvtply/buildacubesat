# Onboarding Guide Prerequisites – Hardware (bac-hardware)

These are some questions that need answerable before we can write a meaningful hardware dev onboarding guide. Once most of these are resolved, we can write the concept docs.

---

### Design & Tools
- What KiCad version is the baseline? (10 seems obvious, but 9 might be safer)
- Are there project-level KiCad conventions (library management, schematic style, naming, layer usage)?
- Is there a shared symbol/footprint library, or does each board use local libs?
- What's the PCB review process – DRC only, or also manual review by a second person?

### Board Status & Scope
- Which boards exist today, and what's their revision status? (EPS v?, CM5 carrier v1r1, MCU carrier archived/redesign – but a clear table would help)
- Which boards are in scope for the Dev Kit v1?
- What does "contributing to hardware" look like concretely right now – designing new boards, reviewing existing ones, fixing issues, writing docs, or something else?

### Manufacturing & BOM
- What's the manufacturing workflow? (KiCad → Gerbers/pick-and-place → PCBWay?)
- Are BOMs managed in KiCad or externally?
- Are there component selection guidelines (preferred suppliers, avoid list, automotive/space-rated parts vs. commercial)?

### bacBus
- Is the bacBus pinout (v4r1) documented in bac-hardware, or only in the software docs?
- Is there a bacBus design guide for people who want to make compatible boards?

### Contribution Workflow
- Does bac-hardware have a CONTRIBUTING.md?
- How should schematic/PCB changes be reviewed in PRs? (KiCad diffs are hard to read – is there a process?)
- Are there any export/rendering scripts for review (like the KiCad exporters in bac-software/utilities)?

### Licensing
- CERN OHL-S 2.0 switch is listed as "imminent" – when does it happen?