# SPDX-License-Identifier: Apache-2.0
#
# An EPS alone on a bus that acknowledges nothing: its CSP sends give up after
# the CAN frame timeout, and frames flow again once the bus acknowledges.

*** Settings ***
Suite Setup      Setup
Suite Teardown   Teardown
Test Timeout     120 seconds

*** Variables ***
${EPS_ELF}       ${CURDIR}/../../app/build_eps_node/zephyr/zephyr.elf
${PLATFORM}      ${CURDIR}/../platforms/eps_stm32f405.repl
${FIXED_CAN}     ${CURDIR}/../platforms/bac_stmcan.repl
${FIXED_CAN_CS}  ${CURDIR}/../peripherals/BacStmCan.cs

*** Test Cases ***
EPS Sends Give Up On A Silent Bus And Resume Once It Acknowledges
    Execute Command          include @${FIXED_CAN_CS}
    Execute Command          mach create "eps"
    Execute Command          machine LoadPlatformDescription @${PLATFORM}
    Execute Command          sysbus Unregister sysbus.can2
    Execute Command          sysbus Unregister sysbus.can1
    Execute Command          machine LoadPlatformDescription @${FIXED_CAN}
    Execute Command          sysbus LoadELF @${EPS_ELF}
    Execute Command          cpu PerformanceInMips 72
    Execute Command          sysbus.can1 Acknowledge false

    ${eps_uart}=             Create Terminal Tester  sysbus.uart4  machine=eps  timeout=30
    Start Emulation
    Wait For Line On Uart    [CAN] no CAN frame completed in 100 ms  testerId=${eps_uart}

    Execute Command          sysbus.can1 Acknowledge true
    Wait For Line On Uart    [CAN] CAN frames complete again  testerId=${eps_uart}
