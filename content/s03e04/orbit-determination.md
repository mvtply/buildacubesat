# Orbit Determination Procedure

```mermaid
flowchart TD
    A[Pre-launch: Operator receives expected TLEs from launch provider/broker]
    
    A --> B[Launch & CubeSat deployment]
    B --> C[Tracked from ground by NORAD]

    C --> D[TLEs published on CelesTrak]
    D --> E[Orbit estimates improve over several orbits]

    E --> F[Operator acquires RF beacon]
    F --> G[Begin commissioning]
    G --> H[Satellite brought online]
```