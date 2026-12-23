# Large Node

The large node is the [{{ boards["sbc-cm5-carrier"].name }}](../reference/boards/sbc-cm5-carrier.md) with a Raspberry Pi Compute Module 5. It runs Linux and Rocinante's F Prime deployment, talks to the small nodes over CAN, and is the kit's link to your computer.

!!! note "Written for the first Rocinante release"
    The CM5 image comes with the first Rocinante release, `v1.0.0` of [bac-software]({{ repos.software.url }}), which is not out yet ([bac-software #301]({{ repos.software.url }}/issues/301)). Steps on this page may still change until then.

## Fit the CM5

The kit ships assembled, so take the carrier out of the stack first and put it back when the CM5 is on ([Assembly](assembly.md)). The official CM5 heat sink comes with thin nylon washers and M2.5 bolts with washers. The bolts go through the carrier and the CM5 into the heat sink, so the heat sink holds the CM5 down. The CM5 runs hot without it ([Safety](safety.md#power-and-heat)).

1. Put a thin nylon washer from the heat sink on each mounting hole of the CM5, between the carrier and the CM5.
2. Line the CM5 up with its two connectors on the carrier and press it down evenly until both sit fully.
3. Peel the protective film off the heat sink's thermal pads, which come fitted, and set the heat sink on the CM5.
4. From the bottom side (Zm) of the carrier, screw the M2.5 bolts with their washers through the carrier and the CM5 into the heat sink.
{{ placeholder("The CM5 on its two connectors with the nylon washers under it, the heat sink on top, and the bolts from the bottom side", kind="Drawing", ratio="4:3") }}

!!! warning "Screw the CM5 Down"
    Without the bolts, only the two connectors hold the CM5. On a v2r1 carrier, hard taps reset the IMU, and a strong flex unseated a CM5 that was not screwed down.

5. An NVMe card, if you use one, goes into the M.2 slot on the bottom side, held by one M2.5 × 5 bolt and washer from the kit. The slot takes cards of 2230, 2242 and 2260 mm.

## Switches and Buttons

| Part | Name | Positions | Use |
| --- | --- | --- | --- |
| SW103 | BOOTLDR | RUN, FLASH | FLASH to write the eMMC from your computer, RUN for everything else |
| SW201 | WDT ARM | off, on | Lets the hardware watchdog restart a hung CM5. Ships off; switch it on only with the BAC image, which feeds the watchdog |
| SW101 | PWR_BUT | – | Press briefly to switch the CM5 on or off; hold for more than 5 s to force it off |
| SW102 | RESET | – | Restarts the CM5 without cutting the board's power; use it after an OS shutdown |

{{ placeholder("The CM5 carrier from above: BOOTLDR and WDT ARM switches, the two buttons, J801, J401 and the LEDs", kind="Drawing", ratio="16:9") }}

## Power

- **In the stack**, the EPS supplies the carrier over the bacBus.
- **To write the image**, a USB port on your computer itself powers the carrier through J801; use a port on the computer, not an unpowered hub. The stack can stay off, and nothing needs to supply the bus.
- **On the bench under load**, without the stack, the USB-C port J801 powers the carrier. Use a supply that holds at least 5.0 V at 3 A at the connector, with a short cable – a 5.1 V supply such as the Raspberry Pi 27 W USB-C power supply. Plain 5 V supplies can sag below the CM5's minimum under load, and the CM5 hangs.

When both are present, the carrier takes the USB supply and falls back to the bus below about 4.4 V.

## Write the Image

The CM5's eMMC is written from your computer over USB. Raspberry Pi's `rpiboot` makes the eMMC appear as a drive, and `bmaptool` writes the image (on Debian and Ubuntu: `sudo apt install bmap-tools`). From the release you need two files, side by side: the image `core-image-minimal-bac-cm5-carrier.rootfs.wic.bz2` and its `.wic.bmap`. Writing replaces everything on the eMMC, your settings on `/data` included.

1. With the carrier off, switch BOOTLDR to FLASH.
2. Start `rpiboot` from Raspberry Pi's [usbboot](https://github.com/raspberrypi/usbboot) with the mass-storage gadget for the CM5. It waits for the board:

    ```bash
    sudo ./rpiboot -d mass-storage-gadget64
    ```

3. Connect J801 to a USB port on your computer itself (not an unpowered hub) with a USB-C data cable; that port powers the carrier. Find the new drive and write the image to it. Check twice that `/dev/sdX` is the CM5, not a disk of your computer:

    ```bash
    lsblk -o NAME,SIZE,TYPE,VENDOR,MODEL
    sudo bmaptool copy core-image-minimal-bac-cm5-carrier.rootfs.wic.bz2 /dev/sdX
    ```

    Without the `.wic.bmap` next to the image, `bmaptool` stops with "bmap file not found".

4. Put your SSH key and your Wi-Fi network on the board, before its first boot. They go on the seventh partition, which the board mounts as `/data`:

    ```bash
    sudo partprobe /dev/sdX
    sudo mount /dev/sdX7 /mnt
    sudo install -d -m 0700 /mnt/ssh
    sudo install -m 0600 ~/.ssh/id_ed25519.pub /mnt/ssh/authorized_keys
    sudo install -m 0600 wpa_supplicant-wlan0.conf /mnt/wpa_supplicant-wlan0.conf
    sudo umount /mnt
    ```

    The Wi-Fi file names your country by its two-letter code, your network and its passphrase:

    ```text
    country=CH
    network={
        ssid="your network"
        psk="your passphrase"
    }
    ```

5. Disconnect, switch BOOTLDR back to RUN, and power the carrier.

!!! warning "Without Your Key, You Cannot Log In"
    The image of the release is locked: `root` logs in over SSH with a key only, and there is no password. A board written without step 4 runs, but you cannot reach it. To add the key later, repeat steps 1 to 3 without the `bmaptool` line, then do step 4.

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

The image takes an address by DHCP on Ethernet and on the Wi-Fi network you gave it; your router's list of clients shows it. Log in with your key:

```bash
ssh root@<board>
systemctl is-system-running    # expect: running
systemctl is-active bac-sbc    # expect: active – the flight software starts by itself
```

## Network

What you set on the CM5 lives on its `/data` partition, which keeps through updates:

| What | Where |
| --- | --- |
| Wi-Fi country, network and passphrase | `/data/wpa_supplicant-wlan0.conf` |
| SSH keys for `root` | `/data/ssh/authorized_keys` |
| A fixed address | a file in `/data/network/`, named like the image's file in `/usr/lib/systemd/network` |
| Where the flight software sends telemetry | `/data/bac-sbc.env`; leave the default for [First Telemetry](first-telemetry.md) |
| Options for the CM5's `config.txt` | `/data/boot/config-user.txt`, then run `bac-config-user` and reboot |

### Wi-Fi Antenna

The image uses the CM5's own PCB antenna, which serves on the bench ([bac-hardware #96]({{ repos.hardware.url }}/issues/96)). If Wi-Fi drops packets where you work, fit an external antenna on the CM5's U.FL connector, such as the Raspberry Pi Antenna Kit ([Bring Your Own](bring-your-own.md#optional)), and switch the CM5 to it:

```bash
mkdir -p /data/boot
echo 'dtparam=ant2' >> /data/boot/config-user.txt
bac-config-user && reboot
```

The CM5 reads the antenna setting at boot only. If you build the image yourself, `BAC_RPI_WIFI_ANT = "ant2"` in `local.conf` sets the U.FL antenna in the image instead ([bac-software #288]({{ repos.software.url }}/pulls/288)).

For a steadier link than Wi-Fi, connect the Ethernet port J401 with a PicoBlade-to-RJ45 cable ([Bring Your Own](bring-your-own.md#optional)).

## Next

With the CM5 on your network, go on to [First Telemetry](first-telemetry.md).
