# Onboarding Guide Prerequisites –  Structure (bac-structure)

These are some questions that need answerable before we can write a meaningful structure dev onboarding guide. Once most of these are resolved, we can write the concept docs.

--

### Design & Tools
- What's the primary CAD tool right now? (Fusion 360 – but is it required, or can people use FreeCAD already?)
- When is the FreeCAD port expected? What's blocking it?
- Are STP and STL exports current and up to date in the repo?
- Are there design conventions (origin placement, coordinate system, part naming, assembly structure)?

### Scope & Form Factors
- Which form factors have structural designs today? (1U? 1.5U? 2U?)
- Which form factor is the Dev Kit v1?
- How does the modular structure scale across form factors – is it parametric, or separate designs per size?

### Manufacturing
- What materials and processes are documented? (FDM for prototyping, CNC aluminum for flight – but are there specific material specs, tolerances, finish requirements?)
- Are there recommended print settings for FDM prototyping?
- What's the fastener spec? (Type, size, supplier – and the flight vs. dev distinction with vibration-resistant fasteners)
- Is the adhesive recommendation documented in the repo?

### CDS Compliance
- Which CDS 14.1 requirements apply to structure specifically? (Rail dimensions, mass, center of gravity, deployment switch locations, etc.)
- Is there a compliance matrix or checklist for structural designers?

### Integration
- How does the structure interface with the hardware? (Board mounting, standoff dimensions, connector clearances, thermal paths)
- Is there an assembly guide or at least an assembly order?

### Contribution Workflow
- Does bac-structure have a CONTRIBUTING.md?
- How are CAD changes reviewed? (Fusion 360 files aren't diffable – screenshots? STP comparison? Review meetings?)
- Can someone contribute without Fusion 360 (e.g., FreeCAD-only contributors)?

### Licensing
- CERN OHL-S 2.0 switch is listed as "when FreeCAD projects are available" – is that the only blocker?