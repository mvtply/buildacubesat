# RTOS vs. State Machine

| Aspect | RTOS | State machine / super loop |
| --- | --- | --- |
| Timing behaviour | Predictable, deterministic | Depends on careful design |
| Concurrency | Built-in task scheduling | Manually managed |
| Complexity scaling | Handles growth gracefully | Grows non-linearly |
| Edge cases | Mostly handled by the OS | Must be designed explicitly |
| Interrupt handling | Structured priorities | Easy to get wrong |
| Architectural risk | Lower as system grows | Increases quickly |
| Performance | Depends on implementation | Depends on implementation |
| Failure mode | Harder to break accidentally | Easy to break subtly |