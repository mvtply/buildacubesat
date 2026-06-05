## UVLO: TI TPS3842A010

- Pulls LDO enable low if battery voltage drops too low
- 10% hysteresis: turn-off at **7.0 V**, turn-on at **7.7 V**
- Delay capacitors (1 µF each): ~2.86 s on both transitions
- Prevents the system from bouncing in and out of reset near the threshold
- Easy to reconfigure: change the resistor divider and/or the capacitor values