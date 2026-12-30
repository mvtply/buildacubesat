# MCU2 Operations
- Flight segment (MicroPython): bac-software/habSat-25.1/flight-segment/mcu-2/main.py
- Ground segment (Python): bac-software/habSat-25.1/ground-segment/notehub-firebase/main.py

## Flight Segment
1. Try to get GNSS lock
2. Try to connect to LTE
2. On motion: Send coordinates to Notehub
3. Log to file

## Ground Segments (Launch Site and Remote)
1. Google Cloud Function waits for new entry on Notehub
2. Forwards to Firebase