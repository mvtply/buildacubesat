# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.20.0)
set(KCONFIG_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../app/Kconfig")
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(roci_forward_runtime_test)
target_include_directories(app PRIVATE ../../app/src ../../../shared/include)
target_compile_options(app PRIVATE -Wall -Wextra -Werror)
target_sources(app PRIVATE src/main.c ../../app/src/services/roci_radio_link.c
  ../../app/src/services/roci_forward_rpc.c)
