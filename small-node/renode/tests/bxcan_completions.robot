# SPDX-License-Identifier: Apache-2.0
#
# Three CAN frames complete while the interrupt of the first one runs, and each
# send still gets its callback (can-stm32-bxcan-rqcp.patch in small-node/zephyr/).

*** Settings ***
Suite Setup      Setup
Suite Teardown   Teardown
Test Timeout     120 seconds

*** Variables ***
${ELF}           ${CURDIR}/../../app/build_bxcan/zephyr/zephyr.elf
${PLATFORM}      ${CURDIR}/../platforms/micromod_stm32f405.repl
${FIXED_CAN}     ${CURDIR}/../platforms/bac_stmcan.repl
${FIXED_CAN_CS}  ${CURDIR}/../peripherals/BacStmCan.cs

*** Test Cases ***
Three Frames Completing Together Get Three Callbacks
    Execute Command          include @${FIXED_CAN_CS}
    Execute Command          mach create "node"
    Execute Command          machine LoadPlatformDescription @${PLATFORM}
    Execute Command          sysbus Unregister sysbus.can2
    Execute Command          sysbus Unregister sysbus.can1
    Execute Command          machine LoadPlatformDescription @${FIXED_CAN}
    Execute Command          sysbus LoadELF @${ELF}
    Execute Command          sysbus.can1 Acknowledge false

    ${uart}=                 Create Terminal Tester  sysbus.usart1  machine=node  timeout=30
    Start Emulation
    Wait For Line On Uart    3 frames queued  testerId=${uart}

    Execute Command          sysbus.can1 Acknowledge true
    Wait For Line On Uart    3 of 3 callbacks  testerId=${uart}
