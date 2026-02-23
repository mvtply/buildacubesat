# How I decide on a flight software approach

```mermaid
flowchart TD
    A{What tools do you know?}

    A -- C / C++ / Rust --> B{Go for reliability;</br>Pick an RTOS}
    B --> C([FreeRTOS])
    B --> D([Zephyr])

    A -- Python --> F{Go for accessibility;</br>Pick a state machine}
    F --> H([PyCubed])
    F --> I([Roll your own])
```