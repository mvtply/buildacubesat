# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
set(KCONFIG_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../app/Kconfig")
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(lr2021_driver_smoke)
if(NOT ENDPOINT MATCHES "^[12]$")
  message(FATAL_ERROR "Set -DENDPOINT=1 or -DENDPOINT=2 for the paired Renode smoke test")
endif()
target_compile_definitions(app PRIVATE ENDPOINT=${ENDPOINT})
target_include_directories(app PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/../../app/src")
target_sources(app PRIVATE src/main.c "../../app/src/services/roci_radio.c")

# Assert decoded multi-byte response values against the independent SPI model.
target_include_directories(app PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/../../../third-party/semtech/lr20xx/inc")
