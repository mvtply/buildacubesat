# BacSbc::SystemdNotify

Passive component that sends `WATCHDOG=1` to the systemd notification socket each time `CdhCore.health` strokes its watchdog output, so the `WatchdogSec` of `bac-sbc.service` supervises BacSbc.

## Port

| Name | Kind | Type | Description |
|------|------|------|-------------|
| `WdogStroke` | sync input | `Svc.WatchDog` | Health's stroke, at the end of every Health cycle |

## Behaviour

- `configure()`, called from `configureTopology()`, opens one datagram socket for `NOTIFY_SOCKET`: a path, or an abstract name when it starts with `@`. Unset or empty, as outside systemd, the strokes send nothing.
- Each stroke sends `WATCHDOG=1` on that socket.
- A path longer than `sun_path` or a socket that cannot be opened raises `NOTIFY_FAILED` from `configure()`, and a send that fails raises it from the stroke, with the errno, throttled to one event until a send works again.

## Event

| Name | Severity | Arguments |
|------|----------|-----------|
| `NOTIFY_FAILED` | warning low | `err`: errno of the failed call |

## Unit tests

`test/ut`: no socket, a socket at a path, an abstract socket (Linux), a missing socket (`ENOENT`, one event for two strokes), a path too long (`ENAMETOOLONG`, from `configure()`) and a send that works after a failed one, which lets the next failure through.
