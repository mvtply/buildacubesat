# SPDX-License-Identifier: Apache-2.0

register_fprime_config(
    "RociConfig"
    CONFIGURATION_OVERRIDES
        "${CMAKE_CURRENT_LIST_DIR}/ComCcsdsConfig.fpp"
        "${CMAKE_CURRENT_LIST_DIR}/CdhCoreTlmConfig.fpp"
        "${CMAKE_CURRENT_LIST_DIR}/CdhCoreConfig.fpp"
        "${CMAKE_CURRENT_LIST_DIR}/ComLoggerTeeConfig.fpp"
        "${CMAKE_CURRENT_LIST_DIR}/FileHandlingConfig.fpp"
        "${CMAKE_CURRENT_LIST_DIR}/DataProductsConfig.fpp"
    EXCLUDE_FROM_ALL
    INTERFACE
)
