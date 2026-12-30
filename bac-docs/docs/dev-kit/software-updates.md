# Software Releases and Updates

The kit's software is Rocinante, in [bac-software]({{ repos.software.url }}). A release there holds everything that belongs together. The first release, `v1.0.0`, comes with the kit.

!!! note "Written for the first Rocinante release"
    No release of bac-software exists yet; [bac-software #301]({{ repos.software.url }}/issues/301) tracks what the first one carries. File names and steps on this page may still change until it is out.

## What a Release Holds

| File | For |
| --- | --- |
| `core-image-minimal-bac-cm5-carrier.rootfs.wic.bz2` and its `.wic.bmap` | Writing a CM5 the first time ([Large Node](large-node.md#write-the-image)) |
| `bac-update-bundle-bac-cm5-carrier-<build>.raucb` | Updating a CM5 that runs, signed with the release key |
| The dictionary, `BacSbcTopologyDictionary.json` | The GDS on your computer ([First Telemetry](first-telemetry.md)) |
| The EPS build, `.hex` and `.elf` | Flashing the kit's EPS ([Small Node](small-node.md#the-eps)) |
| The release certificate | A CM5 with an image you built yourself, so it takes release bundles |
| `SHA256SUMS` | Checking what you downloaded: `sha256sum -c SHA256SUMS` |

## Where Releases Appear

- On the [releases page]({{ repos.software.url }}/releases) of bac-software, with notes on what changed.
- On the [community]({{ links.discord }}), when a release is out.

## Large Node: Update the CM5

{{ placeholder("The two copies of the system on the CM5: an update writes the one that is not running, boots it once, and keeps it when the boot is good", kind="Diagram", ratio="16:9") }}

The CM5 is written once from your computer ([Large Node](large-node.md#write-the-image)); after that it updates itself over the network with RAUC. The CM5 holds two copies of the system. An update writes the one that is not running and boots it once; the board keeps the new copy only when that boot has come up fully. Until then, a power cycle brings the old one back.

```bash
scp bac-update-bundle-bac-cm5-carrier-<build>.raucb root@<board>:/data/
ssh root@<board>
# on the CM5: write the other copy, then boot it once
rauc install /data/bac-update-bundle-bac-cm5-carrier-<build>.raucb
reboot
# after the boot
rauc status
rm /data/bac-update-bundle-bac-cm5-carrier-<build>.raucb
```

- **Reboot, do not power cycle.** The one boot into the new copy is armed for a warm reboot only.
- **Keep the power on** until `rauc status` shows the new copy under both "Booted from" and "Activated", and `systemctl is-active rauc-mark-good` says `active`. That takes about 40 s from the start of the kernel.
- **If the board does not come back**, power it off and on: it boots the old copy as long as the new one is not marked good.
- **What stays**: everything on `/data` – your network settings, SSH keys and the options for `config.txt` ([Large Node](large-node.md#network)).
- **After every update**, copy the dictionary to your computer again, so the GDS decodes the new build ([First Telemetry](first-telemetry.md#2-copy-the-dictionary)).

The CM5 takes only bundles signed with a key it knows. A CM5 with an image you built yourself takes the release bundles too once its keyring has the release certificate; BAC-SBC-SUM-001, step 3, in bac-software has the details.

## Small Nodes: Flash New Firmware

The EPS and the MCU carriers get new firmware by flashing, with the SWD probe or over USB ([Small Node](small-node.md)):

| Node | With the probe | Over USB |
| --- | --- | --- |
| EPS | J801, the release's `.hex` with `STM32_Programmer_CLI`, or from your own build `west flash --runner stm32cubeprogrammer` (or `jlink`, `openocd`) | JP801 closed, SW801, `west flash --runner dfu-util`; not yet tried on a v2r4 |
| MCU carrier | J102, the same runners | Hold SW102, press SW101, J501, `west flash --runner dfu-util` |

Flashing keeps the STM32's option bytes, so the brown-out level set before the board ships stays set.
