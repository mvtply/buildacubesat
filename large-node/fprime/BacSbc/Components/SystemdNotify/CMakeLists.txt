# SPDX-License-Identifier: Apache-2.0
register_fprime_library(
    AUTOCODER_INPUTS
        "${CMAKE_CURRENT_LIST_DIR}/SystemdNotify.fpp"
    SOURCES
        "${CMAKE_CURRENT_LIST_DIR}/SystemdNotify.cpp"
)
register_fprime_ut(
    AUTOCODER_INPUTS
        "${CMAKE_CURRENT_LIST_DIR}/SystemdNotify.fpp"
    SOURCES
        "${CMAKE_CURRENT_LIST_DIR}/test/ut/SystemdNotifyTestMain.cpp"
        "${CMAKE_CURRENT_LIST_DIR}/test/ut/SystemdNotifyTester.cpp"
    UT_AUTO_HELPERS
)
