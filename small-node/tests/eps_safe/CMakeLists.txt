# SPDX-License-Identifier: Apache-2.0

cmake_minimum_required(VERSION 3.20.0)

# Before find_package(Zephyr), which processes Kconfig.
set(KCONFIG_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../app/Kconfig")

set(DTC_OVERLAY_FILE
    "${CMAKE_CURRENT_SOURCE_DIR}/../common/eps_emul.overlay"
    "${CMAKE_CURRENT_SOURCE_DIR}/fake_can.overlay"
)

find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(roci_small_node_eps_safe_test)

set(BAC_APP_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../../app")

# Same warning set as small-node/app/CMakeLists.txt.
target_compile_options(app PRIVATE
    -Wall
    -Wextra
    -Werror
    -Wshadow
    -Wdouble-promotion
    -Wformat=2
    -Wformat-truncation
    -Wundef
    -Wconversion
    -Wno-error=conversion
    -Wno-error=sign-conversion
    -Wno-unused-parameter
    -fno-common
)

target_include_directories(app PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/../../../shared/include"
    "${BAC_APP_DIR}/src"
)

target_sources(app PRIVATE
    src/main.c
    "${BAC_APP_DIR}/src/eps_node.c"
    "${BAC_APP_DIR}/src/services/power.c"
)
