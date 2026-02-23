# Deciding on a flight software approach

```mermaid
flowchart TD
    A{What do you prioritize?}

    A -- Reliability --> B[Use C++ or Rust]
    B --> C{Pick an RTOS}
    C --> D([FreeRTOS])
    C --> E([Zephyr])

    A -- Accessibility --> F[Use Python]
    F --> G{Pick a State Machine}
    G --> H([PyCubed])
    G --> I([Roll your own])
```