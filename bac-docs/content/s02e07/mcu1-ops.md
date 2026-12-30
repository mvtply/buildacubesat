# MCU1 Operations
- Flight segment (MicroPython): bac-software/habSat-25.1/flight-segment/mcu-1/main.py
- Ground segment (Python): bac-software/habSat-25.1/ground-segment/lora-groundstation/lora_groundstation.py

## Flight Segment
1. Wait for GNSS lock
2. Transmit coords on LoRa
3. Log to file

## Ground Segments (Launch Site and Remote)
1. Wait for LoRa transmission
2. Decompress and parse
3. Upload to Firebase