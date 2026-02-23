# Small Nodes vs. Big Nodes

| Aspect | Big Nodes (Linux-capable systems) | Integration pitfalls | Small Nodes (Microcontrollers) |
| --- | --- | --- | --- |
| Typical hardware | SBCs, FPGAs | Unclear boundaries | MCUs |
| Operating system | Linux | Boot-time mismatch | Bare metal or RTOS |
| Power consumption | Higher | Power sequencing | Lower |
| Complexity | High | Interface explosion | Low to moderate |
| Primary role | High-level tasks | Role ambiguity | Narrow, well-defined tasks |
| Typical tasks | Payload, data storage, comms | Data handoff | Timing, power control, sensors |
| Reliability model | Complex, software-heavy | Reset ownership | Simple, deterministic |
| Design focus | Capability and flexibility | Interface dominates | Predictability and robustness |