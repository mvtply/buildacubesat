# Glossary

The terms BAC uses in its own way. General spaceflight and CubeSat terms are in the [CubeSat Resources glossary]({{ links.glossary }}).

BAC
:   Build a CubeSat, the project and the platform.

bacBus
:   The BAC board-to-board interconnect standard, on the M.2 Key-M form factor. See [bacBus](architecture/bacbus.md).

BAC Ground
:   The ground software of BAC. See [Ground Segment](architecture/ground-segment.md).

CDS
:   CubeSat Design Specification. BAC uses the coordinate system of CDS 14.1.

CSP
:   CubeSat Space Protocol, the main transport between nodes, carried over CAN.

Dev Kit
:   A BAC development kit: development hardware for the bench. See [Dev Kit](dev-kit/index.md).

EPS
:   Electrical power system: battery, charging, regulation, switching, monitoring and protection.

F Prime
:   NASA's flight software framework. Medium and large nodes run it.

Large node
:   A node that runs Linux and F Prime on a single-board computer. See [Node Classes](architecture/node-classes.md).

Medium node
:   A node that runs Zephyr and F Prime on a larger microcontroller; a planned class.

MicroMod
:   SparkFun's form factor for processor boards. The BAC microcontroller carriers take MicroMod processor boards.

Node
:   One computer on the satellite's bus. See [Node Classes](architecture/node-classes.md).

Rocinante
:   The BAC flight software, Roci for short. See [Rocinante](architecture/rocinante.md).

Small node
:   A node that runs Zephyr on a small microcontroller, such as the EPS.

Status label
:   One of seven uppercase words that say how far a board or part is. See [Status Labels](reference/status-labels.md).

Xm, Xp, Ym, Yp, Zm, Zp
:   The six faces and directions of the satellite, m for minus and p for plus. See [Coordinate Frame](architecture/coordinate-frame.md).

Zephyr
:   The real-time operating system that small and medium nodes run.
