# SPDX-License-Identifier: Apache-2.0

# Os::Memory for Linux as F Prime's, with the used memory as total less free; the deployment chooses it.
restrict_platforms(Linux)

register_fprime_module(
    BacSbc_Os_Memory_Linux_Implementation
  SOURCES
    "${CMAKE_CURRENT_LIST_DIR}/Memory.cpp"
  DEPENDS
    Fw_Time
    Fw_Types
    Os_Memory
)

register_fprime_implementation(
    BacSbc_Os_Memory_Linux
  SOURCES
    "${CMAKE_CURRENT_LIST_DIR}/DefaultMemory.cpp"
  IMPLEMENTS
    Os_Memory
  DEPENDS
    Fw_Time
    Fw_Types
    BacSbc_Os_Memory_Linux_Implementation
)

register_fprime_ut(
    BacSbcLinuxMemoryTest
  SOURCES
    "${FPRIME_FRAMEWORK_PATH}/Os/test/ut/memory/CommonMemoryTests.cpp"
    "${CMAKE_CURRENT_LIST_DIR}/test/ut/BacSbcMemoryTests.cpp"
  CHOOSES_IMPLEMENTATIONS
    BacSbc_Os_Memory_Linux
  DEPENDS
    Fw_Types
    Fw_Time
    STest
)
