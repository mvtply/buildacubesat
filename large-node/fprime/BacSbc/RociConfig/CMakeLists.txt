# SPDX-License-Identifier: Apache-2.0

register_fprime_config(
    "RociConfig"
    CONFIGURATION_OVERRIDES
        "${CMAKE_CURRENT_LIST_DIR}/ComCcsdsConfig.fpp"
    EXCLUDE_FROM_ALL
    INTERFACE
)
