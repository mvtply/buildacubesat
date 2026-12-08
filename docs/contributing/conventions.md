# Conventions

The conventions are written down once, in the guides in [bac-design]({{ links.guides }}), and every repository follows them.

| Guide | Covers |
| --- | --- |
| [BAC Project & Tooling Guide]({{ links.tooling_guide }}) | Licensing, contributions and sign-off, versioning, repositories, data formats, status labels, tools and the documentation process |
| [BAC Identity Guide]({{ links.identity_guide }}) | Brand, voice, typography, color, form and imagery |
| [BAC Interface Design Guide]({{ links.interface_guide }}) | Interaction, the five-state system, accessibility, components and data visualization |
| [BAC Trademark Policy]({{ links.trademark_policy }}) | How others may use the Build a CubeSat and Rocinante names and marks |

## The Rules You Meet First

- Headings are in Title Case, and the spelling is American.
- No emoji. A status is a [status label](../reference/status-labels.md).
- Axes and faces are written with letters: Xm, Xp, Ym, Yp, Zm, Zp (see [Coordinate Frame](../architecture/coordinate-frame.md)).
- Hardware and parts are versioned `v<version>r<revision>`, such as v4r2; software follows Semantic Versioning.

## Templates

The templates for board READMEs, release summaries, and fabrication and assembly instructions are in bac-design, in [`templates/hardware/`]({{ links.templates }}).
