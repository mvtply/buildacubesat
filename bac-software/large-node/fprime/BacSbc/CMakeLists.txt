# SPDX-License-Identifier: Apache-2.0

#####
# 'BacSbc' Deployment:
#
# This registers the 'BacSbc' deployment to the build system.
# Custom components that have not been added at the project-level should be added to
# the list below.
#
#####

###
# Topology and Components
###

# Before Top/: config overrides apply in order of detection.
add_fprime_subdirectory("${CMAKE_CURRENT_LIST_DIR}/RociConfig/")
add_fprime_subdirectory("${CMAKE_CURRENT_LIST_DIR}/Os/Linux/")
add_fprime_subdirectory("${CMAKE_CURRENT_LIST_DIR}/Components/")
add_fprime_subdirectory("${CMAKE_CURRENT_LIST_DIR}/Top/")

# On Linux the deployment takes the Os::Memory of Os/Linux/, which counts used memory as total less free.
# F Prime's own Linux Os::Memory counts it the same way from v4.3.0 on.
if (FPRIME_PLATFORM STREQUAL "Linux")
    set(BACSBC_IMPLEMENTATIONS CHOOSES_IMPLEMENTATIONS BacSbc_Os_Memory_Linux)
endif()

register_fprime_deployment(
    SOURCES
        "${CMAKE_CURRENT_LIST_DIR}/Main.cpp"
    DEPENDS
        ${FPRIME_CURRENT_MODULE}_Top
    ${BACSBC_IMPLEMENTATIONS}
)
