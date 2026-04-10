# SatNOGS Ground Station Setup – Lab Notes

**Station ID:** 4777
**Date:** April 7-9, 2026
**Location:** Bern, Switzerland
**Hardware:** Discovery Drive rotator (prototype unit), Nooelec RTL-SDR (R820T), Wimo X-Quad 70 cm directional antenna, K&M 21435 speaker stand for mobile use, Framework 13 laptop running Ubuntu 24.04, Raspberry Pi 5 running Debian Bookworm lite

---

## Background

The goal was to set up a SatNOGS ground station using a Discovery Drive WiFi rotator and an RTL-SDR on an Ubuntu 24.04 PC. The physical installation, RTL-SDR verification, and rotator control via Hamlib `rotctl` worked correctly. The SatNOGS software installation did not.

---

## Attempt 1 – Ubuntu 24.04 with `satnogs-setup` Git Clone

First try was cloning `satnogs-setup` from GitLab and running `install.sh`. This repo does not contain a working installer for Ubuntu and appears to be outdated or intended for a different deployment model.

**Result:** Dead end.

---

## Attempt 2 – Ubuntu 24.04 with the Official Docker Installer

The current official SatNOGS installation method uses a one-line Docker-based installer:

```
curl -sfL https://satno.gs/install | sh -s --
```

**Result:** `ERROR: Unsupported distribution!` – The installer does not support Ubuntu 24.04. It targets Debian and Raspbian.

---

## Attempt 3 – Ubuntu 24.04 with the Manual Installation Snippet (May 2025)

A GitLab snippet linked from the SatNOGS wiki (Linux Desktop page) describes manual installation without Docker, using the `satnogs-unstable2` OBS package repository:

- Repository: `https://download.opensuse.org/repositories/home:/librespace:/satnogs-unstable2/Debian_12/`
- Snippet: https://gitlab.com/librespacefoundation/satnogs/satnogs-docs/-/snippets/4842563

The snippet installs `gr-satnogs` and `satnogs-flowgraphs` from Debian 12 packages and `satnogs-client` from source in a Python venv.

**satnogs-client installed and ran successfully.** Configuration was written to `~/satnogs-client/.env`. The client started, connected to the SatNOGS network, and received a scheduled job.

**gr-satnogs failed to install** due to dependency mismatches between Debian 12 packages and Ubuntu 24.04:

- Packages require `python3 (< 3.12)` – Ubuntu 24.04 ships Python 3.12
- Packages require `libgnuradio-fec3.10.5`, `libgnuradio-pmt3.10.5`, `libgnuradio-runtime3.10.5` – not available on Ubuntu 24.04

Without gr-satnogs and satnogs-flowgraphs, the GNURadio flowgraph could not start and no observation data could be recorded.

**Rotator connection partially worked.** satnogs-client connected to the Discovery Drive via `rotctld` and queried position, but az/el values appeared swapped (elevation reported as 357.45°). This issue did not reproduce later on the Raspberry Pi.

**Result:** No usable observation. GNURadio dependency wall on Ubuntu 24.04.

---

## Attempt 4 – Raspberry Pi 5 with Official Raspbian Image

Switched to a Raspberry Pi 5 with the official SatNOGS Raspbian image. The Docker-based installer and `satnogs-setup` Ansible provisioning ran cleanly.

### SatNOGS Network Registration

Before configuring the client, create an account on [network.satnogs.org](https://network.satnogs.org) (top right: "Sign Up / Log In") and register a ground station there. This gives you the station ID and API token needed for the client config. Set the station coordinates and antenna type to match your physical setup. Without this step, the client has nothing to connect to.

### Configuration

Basic settings configured via `sudo satnogs-setup`:

```
satnogs_station_id: 4777
satnogs_soapy_rx_device: driver=rtlsdr
satnogs_rx_samp_rate: 2.048e6
satnogs_antenna: RX
satnogs_station_lat: 46.92
satnogs_station_lon: 7.47
satnogs_station_elev: 535
```

Rotator settings (Advanced > Rotator):

```
satnogs_rot_enabled: true
satnogs_rot_model: ROT_MODEL_NETROTCTL
satnogs_rot_port: 192.168.1.239:4533
satnogs_rot_threshold: 3
```

Hamlib settings (Advanced > Hamlib):

```
hamlib_utils_rot_enabled: true
hamlib_utils_rot_opts: -m 2 -r 192.168.1.239:4533 -T 127.0.0.1
```

### Rotator Connection

The Docker-based SatNOGS setup does not create a `rotctld` container, despite the `hamlib_utils_rot_opts` setting. This appears related to a known issue (satnogs-ansible #146) where rotator support in the Docker deployment lacks full functionality.

**Workaround:** Set `satnogs_rot_port` directly to the Discovery Drive's LAN IP (`192.168.1.239:4533`). The satnogs-client container connects to the rotator over the network without a local `rotctld` bridge. Network connectivity was verified from inside the container:

```
sudo docker exec satnogs_satnogs-client python3 -c "
import socket; s=socket.create_connection(('192.168.1.239', 4533), timeout=3); print('OK'); s.close()
"
```

### RTL-SDR

Verified from inside the Docker container:

```
sudo docker exec satnogs_satnogs-client SoapySDRUtil --find
```

RTL-SDR detected as `Generic RTL2832U OEM :: 00000001` with Rafael Micro R820T tuner. Various Avahi, ALSA, and PulseAudio warnings in the output are harmless.

### Docker Containers Running

```
satnogs_satnogs-client   Up
satnogs_rigctld          Up
ansible_satnogs-config   Up
```

Note: No `satnogs_rotctld` container present.

---

## First Observation

Scheduled a test observation via network.satnogs.org (station 4777, Future Passes tab).

### What worked

- satnogs-client picked up the scheduled job
- RTL-SDR opened and recorded data
- Rotator moved to the satellite's rise azimuth before the pass started
- Observation uploaded to the network with a waterfall image
- Az/el values were correct (no swap issue seen on the Pi)

### What didn't work well

- Rotator tracking was intermittent – pauses of 15 seconds to 1 minute between position updates
- Rotator stopped tracking after the satellite passed zenith and did not follow the descending arc
- Possible causes: WiFi latency to the Discovery Drive, connection timeouts blocking subsequent commands, or the lack of a local `rotctld` bridge causing less responsive command handling

### Open items for follow-up

- Enable `SATNOGS_ROT_FLIP` for high-elevation passes through zenith
- Set `SATNOGS_RF_GAIN` to `32.8` (was unset/default during first observation)
- Set `SATNOGS_GAIN_MODE` to `Overall`
- Investigate whether a host-side `rotctld` systemd service on the Pi (outside Docker) improves rotator responsiveness
- Consider setting a DHCP reservation for the Discovery Drive to prevent IP changes
- Test with stronger WiFi signal at the rotator location
- Try serial connection to the Discovery Drive instead of WiFi, once serial device access is supported in the Docker deployment (tracked in satnogs-ansible #146)

---

## Key Takeaways

1. **SatNOGS does not support Ubuntu.** Neither the Docker installer nor the Debian 12 packages work on Ubuntu 24.04. Manual from-source builds are theoretically possible but unsupported and fragile.

2. **Raspberry Pi is the path of least resistance.** The official Raspbian image and Ansible provisioning work out of the box. Use this unless there's a compelling reason not to.

3. **The Docker-based deployment has rotator limitations.** The `hamlib_utils_rot_opts` setting does not create a `rotctld` container. For network-based rotators like the Discovery Drive, pointing `satnogs_rot_port` directly to the device IP works as a functional bypass.

4. **The Discovery Drive's native rotctl interface works well with SatNOGS.** No protocol translation or special drivers needed – `ROT_MODEL_NETROTCTL` connects directly. WiFi reliability is the main concern.

5. **The old Ubuntu wiki guide (November 2022) is outdated.** It targets Ubuntu 20.04 with a manual from-source build. The May 2025 GitLab snippet is more current but still Debian 12 only.
