# SatNOGS Ground Station Setup – TL;DR

- **Step 1: Test rotator communication**
  - Installed **hamlib**
  - Configured `rotctl` with rotator IP
  - Worked

- **Step 2: Register SatNOGS ground station**
  - Created account on [SatNOGS network](https://network.satnogs.or)
  - Entered:
    - Station coordinates & elevation
    - Antenna type
    - Supported frequency bands
  - Left station in **“Testing” mode** (manual tasking)
  - Received **station ID** and **API key**

- **Step 3: Install SatNOGS client on Raspberry Pi**
  - Followed [official documentation](https://wiki.satnogs.org/Raspberry_Pi)
  - Configured with:
    - Station ID & API key
    - Rotator IP & `rotctl` port (from web UI)
  - Started client → ready for first observation

- **Overall setup time**
  - ~60 minutes (including antenna assembly)