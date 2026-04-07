# SatNOGS ground station setup with Discovery Drive over WiFi on Ubuntu

This guide assumes:

- Ubuntu
- Discovery Drive rotator connected over WiFi
- 70cm directional antenna mounted on the rotator
- RTL-SDR
- SatNOGS station software to be installed on the same Ubuntu machine

The [Discovery Drive wiki](https://github.com/krakenrf/discoverydish_docs/wiki/11.-Discovery-Drive:-Automatic-Motorized-Rotator) confirms that the rotator exposes a native Hamlib-compatible `rotctl` network interface over WiFi on port `4533`, and that direct network access is the recommended control method when possible.

---

## 1. Physically install and align the rotator

### 1.1 Mount the antenna correctly

The wiki notes that for boom-style antennas like Yagis, the antenna should be mounted so that it points in the direction of the arrow on the rotation plate.

Check the following:

- The antenna is clamped securely.
- The antenna forward direction matches the arrow on the rotator plate.
- Cables have enough slack for full movement.
- Nothing can snag during azimuth or elevation travel.

### 1.2 Make sure cables will not bind

Keep cables from pinching or tangling. Leave a loop if routed through a hollow mast.

- Coax does not wrap around the mast
- Power cable does not catch on bolts
- Bolt cover installed if applicable
- WiFi antenna attached

### 1.3 Connect the rotator to your WiFi

The Discovery Drive starts in hotspot mode by default:

1. Connect to `discoverydish_HOTSPOT`.
2. Open `discoverydrive.local` or `192.168.4.1`.
3. Enter your normal WiFi credentials.
4. Reconnect to your normal LAN.
5. Access the unit again at `discoverydrive.local`.

Note the rotator's LAN IP address from the web UI. Set a DHCP reservation or static lease in your router so the IP does not change.

### 1.4 Home and align the rotator to true north

The unit must be homed and physically aligned to **true north**, not magnetic north. Azimuth offset can be fine-tuned in the web UI. Do not adjust elevation offset unless necessary.

1. Open the Discovery Drive web UI.
2. Home the rotator so it is at 0°.
3. Loosen the mast clamp slightly.
4. Rotate the entire unit on the mast until it points to true north.
5. Tighten the mast clamp.
6. If needed, apply a small azimuth correction in the web UI.

If north alignment is off, satellite tracking will be wrong even if the software is perfect.

---

## 2. Update Ubuntu and install basic packages

```
sudo apt update
sudo apt upgrade -y
sudo apt install -y git curl wget hamlib-utils rtl-sdr
```

---

## 3. Verify the SDR

Plug in the RTL-SDR and test:

```
rtl_test
```

You should see the device detected with no fatal errors.

If another driver grabs the RTL-SDR, create a blacklist file:

```
sudo tee /etc/modprobe.d/blacklist-rtl.conf >/dev/null <<'EOF'
blacklist dvb_usb_rtl28xxu
blacklist rtl2832
blacklist rtl2830
EOF
```

Reboot and test again:

```
sudo reboot
rtl_test
```

---

## 4. Verify Discovery Drive network control

Replace the IP below with your rotator's actual LAN IP:

```
rotctl -m 2 -r 192.168.1.42:4533
```

At the `rotctl` prompt:

```
p           # read current azimuth/elevation
P 180 20    # move to azimuth 180°, elevation 20°
p           # confirm new position
S           # stop
K           # home
```

If this does not work, stop here and fix it first. SatNOGS will not work until direct `rotctl` control works.

---

## 5. Install SatNOGS

```
git clone https://gitlab.com/librespacefoundation/satnogs/satnogs-setup.git
cd satnogs-setup
sudo ./install.sh
```

After installation, the web UI is usually available at `http://localhost`.

---

## 6. Create a local Hamlib bridge with `rotctld`

Even though Discovery Drive already exposes a network rotator interface, it is cleaner to let SatNOGS talk to a local `rotctld` instance. This gives you a simpler local endpoint, easier debugging, and cleaner separation between SatNOGS and the WiFi-connected rotator.

### 6.1 Test the local bridge manually

```
rotctld -m 2 -r 192.168.1.42:4533 -t 4533
```

In a second terminal:

```
rotctl -m 2 -r 127.0.0.1:4533
```

```
p
P 90 15
p
S
```

If this works, the bridge is good.

### 6.2 Create a persistent systemd service

```
sudo nano /etc/systemd/system/rotctld.service
```

```
[Unit]
Description=Hamlib rotctld bridge for Discovery Drive
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/bin/rotctld -m 2 -r 192.168.1.42:4533 -t 4533
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

```
sudo systemctl daemon-reload
sudo systemctl enable rotctld
sudo systemctl start rotctld
systemctl status rotctld
```

Test again:

```
rotctl -m 2 -r 127.0.0.1:4533
```

---

## 7. Configure SatNOGS

```
sudo satnogs-setup
```

### 7.1 Rotator settings

```
SATNOGS_ROT_ENABLED=True
SATNOGS_ROT_MODEL=2
SATNOGS_ROT_HOST=127.0.0.1
SATNOGS_ROT_PORT=4533
```

### 7.2 SDR settings

```
SATNOGS_SOAPY_RX_DEVICE=driver=rtlsdr
```

### 7.3 Station location

Set latitude, longitude, and altitude. These must be correct for tracking and Doppler correction.

### 7.4 Antenna limits

For a directional antenna like an X-Quad, set a realistic minimum elevation:

```
SATNOGS_MIN_OBSERVATION_ELEVATION=10
```

Use `15` if your horizon is poor or local obstruction is significant.

### 7.5 Rotator threshold

```
SATNOGS_ROT_THRESHOLD=3
```

Raise to `5` if motion is too twitchy. Lower to `2` if tracking seems too coarse.

### 7.6 Gain

Start with moderate or automatic gain. Without an LNA, use moderate manual gain. With an LNA, use lower gain to avoid overload. Tune later once the station is operational.

---

## 8. Apply configuration

```
sudo systemctl restart satnogs-client
sudo systemctl restart satnogs-setup
systemctl status satnogs-client
```

---

## 9. Register your station in the SatNOGS Network

Enter your station ID and API token in the SatNOGS setup UI. Make sure local station coordinates match the network entry.

---

## 10. End-to-end rotator test

### 10.1 Test local rotator access

```
rotctl -m 2 -r 127.0.0.1:4533
```

```
p
P 180 30
p
K
```

### 10.2 Confirm Discovery Drive sees the client

Open the Discovery Drive web UI and confirm a rotator client appears when testing. The web UI shows the connected `rotctl` client IP when a control connection is active.

### 10.3 Verify SDR

```
rtl_test
```

### 10.4 Check SatNOGS logs

```
journalctl -u satnogs-client -f
```

Look for receiver initialization, rotator commands, and no repeated errors.

---

## 11. Run a first observation

Pick an easy, strong target – a common weather satellite or another well-supported LEO satellite in the SatNOGS Network.

Check:

- Does the rotator move when the observation starts?
- Does azimuth look reasonable?
- Does elevation look reasonable?
- Does the SDR produce usable signal or waterfall data?
- Does the rotator stop or home correctly afterward?

If tracking is consistently offset, revisit true north alignment and azimuth offset in the Discovery Drive web UI.

---

## 12. WiFi-specific recommendations

- **Fixed IP** – Set a DHCP reservation in your router.
- **Strong WiFi signal** – Poor WiFi causes delayed or failed rotator commands.
- **One control client at a time** – Do not have SatDump, GPredict, and SatNOGS all trying to control the rotator simultaneously.

---

## 13. Optional Discovery Drive settings

The web UI offers weather monitoring and emergency wind stow features, configurable with a WeatherAPI key and internet access. Worth enabling for an outdoor station, but get basic tracking working first.

---

## 14. Common problems

### Rotator does not respond over WiFi

- Correct IP address and port `4533`
- Same LAN
- Discovery Drive web UI reachable
- `rotctl -m 2 -r IP:4533` works manually

### Rotator moves but points wrong

- True north alignment
- Azimuth offset in Discovery Drive web UI
- Antenna mounted in the direction of the arrow on the rotation plate

### SatNOGS starts but rotator does not move

- `rotctld` service is running
- SatNOGS pointed to `127.0.0.1:4533`
- Local manual test through `rotctl` works
- No other software holding the rotator connection

### SDR not detected

- `rtl_test` output
- Kernel driver blacklist applied
- USB cable and port
- Power stability if using a Pi or low-power machine

### Tracking too jittery

```
SATNOGS_ROT_THRESHOLD=5
```

### Tracking too slow or coarse

```
SATNOGS_ROT_THRESHOLD=2
```

---

## 15. Reference values

```
SATNOGS_ROT_ENABLED=True
SATNOGS_ROT_MODEL=2
SATNOGS_ROT_HOST=127.0.0.1
SATNOGS_ROT_PORT=4533
SATNOGS_ROT_THRESHOLD=3
SATNOGS_MIN_OBSERVATION_ELEVATION=10
SATNOGS_SOAPY_RX_DEVICE=driver=rtlsdr
```

Local `rotctld` bridge:

```
rotctld -m 2 -r 192.168.1.42:4533 -t 4533
```

Replace `192.168.1.42` with your actual Discovery Drive IP.

---

## 16. Quick setup summary

1. Mount antenna correctly and align rotator to true north.
2. Connect Discovery Drive to WiFi and note its IP.
3. Verify direct control: `rotctl -m 2 -r ROTATOR_IP:4533`
4. Install SatNOGS on Ubuntu.
5. Create local rotctld bridge: `rotctld -m 2 -r ROTATOR_IP:4533 -t 4533`
6. Point SatNOGS to `127.0.0.1:4533` with model 2.
7. Verify RTL-SDR with `rtl_test`.
8. Run first observation and inspect logs.
9. Tune azimuth offset, gain, and rotator threshold as needed.
