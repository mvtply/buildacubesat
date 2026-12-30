# SPDX-License-Identifier: Apache-2.0
module BacSbc {

    @ Sends WATCHDOG=1 to the systemd notification socket on each watchdog stroke of Health,
    @ so systemd restarts BacSbc when the strokes stop (WatchdogSec of bac-sbc.service).
    passive component SystemdNotify {

        @ A notification that did not reach systemd
        event NOTIFY_FAILED(
            err: I32 @< errno of the failed call
        ) \
            severity warning low \
            format "SystemdNotify: WATCHDOG=1 not sent, errno {}" \
            throttle 1

        @ Watchdog stroke of Health, once per Health cycle
        sync input port WdogStroke: Svc.WatchDog

        @ Port for requesting the current time
        time get port timeGetOut

        @ Enables event handling
        import Fw.Event
    }
}
