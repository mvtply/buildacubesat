# Build a CubeSat Docs

Build a CubeSat (BAC) is an open-source CubeSat platform: modular electronics, structural parts, the Rocinante flight software, and the tools and documentation around them. This site explains how the parts fit together and how to work with them.

Unless a release says otherwise, BAC hardware and software are for development, education and lab testing, not for orbital flight. Every board and part carries a [status label](reference/status-labels.md) that says how far it is.

## Where to Start

- [Getting Started](getting-started/index.md) – what BAC is and which part of this site fits what you want to do
- [Architecture](architecture/index.md) – node classes, Rocinante, bacBus and the coordinate frame
- [Dev Kit](dev-kit/index.md) – what is in the box, assembly and first steps per node
- [Reference](reference/index.md) – pinout, ports and IDs, hardware and structure index
- [Troubleshooting](troubleshooting.md) – known problems and their fixes
- [Contributing](contributing/index.md) – repositories, licenses, conventions and how changes land

## Where the Designs Live

This site links to the repositories and does not copy from them: a board's README and its release notes are the authority on that board.

{{ repo_table() }}

## Follow the Project

Development is public: the [YouTube channel]({{ links.youtube }}) documents design decisions, failures and tests, and the [Discord]({{ links.discord }}) is where current work is discussed.
