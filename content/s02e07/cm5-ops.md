# CM5 Operations
- Flight segment (Python): bac-software/habSat-25.1/flight-segment/sbc/flight_ops.py
- Ground segment: None, straight to Firebase if WiFi is connected

## Flight Segment
1. flight_ops.py runs on boot as systemd service
2. Checks for WiFi
3. Updates flight times if Wifi is present, otherwise defaults to saved times
4. Action according to flight phase

| Phase      | Logging Rate | Cam0 (Still) | Cam1 (Still) | Cam1 (Stream) | Wi-Fi Required | Special Behavior            |
|------------|--------------|--------------|--------------|---------------|----------------|-----------------------------|
| Ground     | Low (default 60s or 300s for stills) | Captures stills every 300s | Captures stills every 300s | Off           | No             | Normal idle operation       |
| Countdown  | Medium (default 60s) | Captures stills every 30s  | Off             | Starts video stream over UDP | Yes            | Pre-launch data capture     |
| Flight     | High (default 10s)   | Captures stills every 10s  | Off             | Continues streaming if Wi-Fi | Dynamic | Critical flight data logging |
| LOS (Loss of Signal) | High (default 30s for stills) | Captures stills every 30s  | Captures stills every 30s | Off           | No             | Operates offline            |

