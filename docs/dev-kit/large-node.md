# Large Node

The large node is the [{{ boards["sbc-cm5-carrier"].name }}](../reference/boards/sbc-cm5-carrier.md) with a Raspberry Pi Compute Module 5. It runs Linux and Rocinante's F Prime deployment, talks to the small nodes over CAN, and is the kit's link to your computer.

!!! note "Written for the first Rocinante release"
    The CM5 image comes with the first Rocinante release of [bac-software]({{ repos.software.url }}), which is not out yet. Steps on this page may still change until then.

## Fit the CM5

1. Press the heat sink onto the CM5 first; the CM5 runs hot without it ([Safety](safety.md#power-and-heat)).
2. Line the CM5 up with its two connectors on the carrier and press it down evenly until both sit fully.
3. An NVMe card, if you use one, goes into the M.2 slot on the bottom side, held by one M2.5 × 5 bolt and washer from the kit. The slot takes cards of 2230, 2242 and 2260 mm.

## Switches and Buttons

| Part | Name | Positions | Use |
| --- | --- | --- | --- |
| SW103 | BOOTLDR | RUN, FLASH | FLASH to write the eMMC from your computer, RUN for everything else |
| SW201 | WDT ARM | off, on | Lets the hardware watchdog restart a hung CM5. Ships off; switch it on only with the BAC image, which feeds the watchdog |
| SW101 | PWR_BUT | – | Press briefly to switch the CM5 on or off; hold for more than 5 s to force it off |
| SW102 | RESET | – | Restarts the CM5 without cutting the board's power; use it after an OS shutdown |

## Power

- **In the stack**, the EPS supplies the carrier over the bacBus.
- **On the bench**, without the stack, the USB-C port J801 powers the carrier. Use a supply that holds at least 5.0 V at 3 A at the connector, with a short cable – a 5.1 V supply such as the Raspberry Pi 27 W USB-C power supply. Plain 5 V supplies can sag below the CM5's minimum under load, and the CM5 hangs.

When both are present, the carrier takes the USB supply and falls back to the bus below about 4.4 V.

## Write the Image

The CM5's eMMC is written from your computer over USB. Raspberry Pi's `rpiboot` makes the eMMC appear as a drive, and `bmaptool` writes the image (on Debian and Ubuntu: `sudo apt install bmap-tools`).

1. Switch BOOTLDR to FLASH.
2. Connect J801 to your computer with a USB-C data cable.
3. Start `rpiboot` from Raspberry Pi's [usbboot](https://github.com/raspberrypi/usbboot) with the mass-storage gadget for the CM5:

    ```bash
    sudo ./rpiboot -d mass-storage-gadget64
    ```

4. Find the new drive with `lsblk` and write the image of the release to it. Check twice that `/dev/sdX` is the CM5, not a disk of your computer:

    ```bash
    sudo bmaptool copy core-image-minimal-bac-cm5-carrier.rootfs.wic.bz2 /dev/sdX
    ```

5. Disconnect, switch BOOTLDR back to RUN, and power the carrier.

## First Boot

The LEDs show how far the board got:

| LED | Color | On means |
| --- | --- | --- |
| D102 | White | 5 V present after the eFuse |
| D101 | White | The CM5 has power |
| D103 | White | The CM5 is running |
| D104 | Green | CM5 activity |
| D105 | Green | Ethernet traffic |
| D106 | Green | M.2 card activity |

The image takes an address by DHCP on Ethernet and on Wi-Fi; your router's list of clients shows it. For the first connection Ethernet is the simpler way, since the Wi-Fi settings are not yours yet.

```bash
ssh root@<board>
systemctl is-system-running    # expect: running
systemctl is-active bac-sbc    # expect: active – the flight software starts by itself
```

!!! warning "A development image"
    The image of the first release is a development image: `root` logs in over SSH without a password. Put your key into `/data/ssh/authorized_keys` and set a root password (`passwd`) before the board goes on a network that others share.

## Network

What you set on the CM5 lives on its `/data` partition, which keeps through updates:

| What | Where |
| --- | --- |
| Wi-Fi network and passphrase | `/data/wpa_supplicant-wlan0.conf` |
| SSH keys for `root` | `/data/ssh/authorized_keys` |
| A fixed address | a file in `/data/network/`, named like the image's file in `/usr/lib/systemd/network` |
| Where the flight software sends telemetry | `/data/bac-sbc.env`; leave the default for [First Telemetry](first-telemetry.md) |
| Options for the CM5's `config.txt` | `/data/boot/config-user.txt`, then run `bac-config-user` and reboot |

### Wi-Fi Antenna

On the carrier, the CM5's own PCB antenna loses packets: on a v2r1 board about one in five, enough to stall SSH ([bac-hardware #96]({{ repos.hardware.url }}/issues/96)). An external antenna on the CM5's U.FL connector fixes it. Switch the CM5 to it with:

```bash
mkdir -p /data/boot
echo 'dtparam=ant2' >> /data/boot/config-user.txt
bac-config-user && reboot
```

For a steadier link than Wi-Fi, connect the Ethernet port J401 with a PicoBlade-to-RJ45 cable ([Bring Your Own](bring-your-own.md#optional)).

## Next

With the CM5 on your network, go on to [First Telemetry](first-telemetry.md).
