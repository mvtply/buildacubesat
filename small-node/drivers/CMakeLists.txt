# SPDX-License-Identifier: Apache-2.0
if(CONFIG_ROCI_LR2021)
  zephyr_library()
  zephyr_library_sources(lr2021.c lr2021_hal.c)
  set(vendor "${CMAKE_CURRENT_LIST_DIR}/../../third-party/semtech/lr20xx")
  zephyr_include_directories(include)
  zephyr_library_include_directories("${vendor}/inc")
  foreach(part driver_version patch pram_load radio_common radio_fifo radio_lora regmem system workarounds)
    zephyr_library_sources("${vendor}/src/lr20xx_${part}.c")
  endforeach()
endif()

include(${CMAKE_CURRENT_LIST_DIR}/../zephyr/patches.cmake)
