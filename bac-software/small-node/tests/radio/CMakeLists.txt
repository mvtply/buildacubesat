# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
set(KCONFIG_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../app/Kconfig")
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(roci_radio_service_test)

target_include_directories(app PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/../../app/src")
target_compile_options(app PRIVATE -Wall -Wextra -Werror -Wshadow)
target_sources(app PRIVATE src/main.c "../../app/src/services/roci_radio.c")
