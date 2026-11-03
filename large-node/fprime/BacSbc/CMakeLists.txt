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
add_fprime_subdirectory("${CMAKE_CURRENT_LIST_DIR}/Components/")
add_fprime_subdirectory("${CMAKE_CURRENT_LIST_DIR}/Top/")

register_fprime_deployment(
    SOURCES
        "${CMAKE_CURRENT_LIST_DIR}/Main.cpp"
    DEPENDS
        ${FPRIME_CURRENT_MODULE}_Top
)
