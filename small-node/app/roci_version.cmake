# SPDX-License-Identifier: Apache-2.0
# Writes ROCI_VERSION to OUT, from git describe as the projectVersion of BacSbc. F Prime also passes --broken,
# which in git 2.39 takes a file with a new time stamp for a changed one.

cmake_minimum_required(VERSION 3.20.0)
execute_process(
    COMMAND git describe --tags --always --dirty
    WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
    OUTPUT_VARIABLE ROCI_VERSION
    OUTPUT_STRIP_TRAILING_WHITESPACE
)
if(NOT ROCI_VERSION)
    set(ROCI_VERSION "unknown")
endif()
file(CONFIGURE OUTPUT ${OUT} CONTENT "#define ROCI_VERSION \"@ROCI_VERSION@\"\n" @ONLY)
