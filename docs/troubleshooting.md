# Troubleshooting

Known problems with the Dev Kit boards, what they look like, and what helps. For anything not listed, search the issues of the repository the problem belongs to, or ask on the [Discord]({{ links.discord }}).

## EPS

**The MCU does not start.**
The RBF jumper (JP101) is fitted: with it in place the EPS cannot start ([Safety](dev-kit/safety.md#the-inhibits)). Remove it once the stack is assembled.

**Flashing stops halfway with `Mass erase operation failed`.**
The external watchdog resets the MCU while no firmware feeds it. Keep JP803 open while you flash and debug; the board ships that way ([bac-hardware #49]({{ repos.hardware.url }}/issues/49)).

**The clock starts over after a power cycle.**
No RTC backup cell is fitted, and none ships with the board. Fit a rechargeable Seiko MS621T ([Bring Your Own](dev-kit/bring-your-own.md#optional)).

## CM5 Carrier

**SSH stalls over Wi-Fi, pings get lost.**
The CM5's own PCB antenna can lose packets where you work. Use an external antenna on the U.FL connector with `dtparam=ant2`, or Ethernet ([Large Node](dev-kit/large-node.md#wi-fi-antenna), [bac-hardware #96]({{ repos.hardware.url }}/issues/96)).

**The CM5 hangs on a bench USB supply.**
A plain 5 V supply sags below the CM5's minimum under load. Use a supply that holds 5.0 V at 3 A at the connector, such as a 5.1 V Raspberry Pi supply, with a short cable ([Large Node](dev-kit/large-node.md#power)).

**The board boots with a date in the past.**
Without a charged RTC backup cell the CM5 starts with an old clock. The image is set up so that this does not stop the boot; fit a cell, or let the board take the time from the network.

**After an update the old version is back.**
The power went off before the new copy was marked good. Install the bundle again and keep the power on until `rauc status` shows it as booted and activated ([Software Releases and Updates](dev-kit/software-updates.md#large-node-update-the-cm5)).

## The Stack

**The GDS shows no telemetry.**
Check, in this order: the SSH tunnel is open; the dictionary is the one from the CM5 now running; `comm.py.log` shows the CM5 connecting ([First Telemetry](dev-kit/first-telemetry.md)).

**A node is missing from `aliveNodes`.**
The MCU carriers ship without firmware, so their bits stay empty until it is out. For the EPS: its firmware is flashed, and the CAN bus is terminated at both ends ([Assembly](dev-kit/assembly.md#can-termination)).

## Repositories

{{ repo_table() }}
