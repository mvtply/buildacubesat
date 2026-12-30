# SPDX-License-Identifier: Apache-2.0
"""Turns a window of a Basilisk run (ts.csv, 10 s rows) into a eps_sensors.py play schedule: every step sets the EPS sensors
from the simulated orbit and runs the firmware for the same 10 s.

Mapping (battery side powers from the simulation):
  battery and charger bus voltage = terminal voltage vt
  charger current = p_solar / vt (panel power after the charger flows into VBAT)
  load switch current = p_load / vt
  3V3 rail current = (EPS + MCU1 + MCU2) / 3.3 V, 5 V rail current = (CM5 + UHF TX + S-band TX) / 5.0 V
  temperature = temp_C; PGOOD high; CHG_STAT low while charging
Usage: python to_schedule.py ts.csv START_H HOURS out.jsonl
"""

import csv
import json
import sys


def main():
    src, start_h, hours, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    t0, t1 = start_h * 3600.0, (start_h + hours) * 3600.0
    n = 0
    with open(src) as f, open(out, "w") as o:
        for r in csv.DictReader(f):
            t = float(r["t_s"])
            if t < t0 or t >= t1:
                continue
            vt = float(r["vt"])
            if int(r["uvlo"]):
                raise SystemExit("window crosses UVLO at t=%.0f s; the EPS would be off" % t)
            p_solar, p_load = float(r["p_solar"]), float(r["p_load"])
            i3 = (float(r["ld_eps_base"]) + float(r["ld_mcu1"]) + float(r["ld_mcu2"])) / 3.3
            i5 = (float(r["ld_cm5"]) + float(r["ld_uhf_tx"]) + float(r["ld_sband_tx"])) / 5.0
            step = {
                "label": "t=%.0f" % t,
                "set": {"battery": round(vt, 4), "inaChg.BusVoltage": round(vt, 4), "inaChg.Current": round(p_solar / vt, 4),
                        "load_switch": round(p_load / vt, 4), "ina3v3.BusVoltage": 3.30, "ina3v3.Current": round(i3, 4),
                        "ina5v.BusVoltage": 5.05, "ina5v.Current": round(i5, 4), "temperature": round(float(r["temp_C"]), 2)},
                "gpio": {"VREG_2_PGOOD": True, "VREG_1_PGOOD": True, "CHG_STAT": p_solar <= 0.02},
                "run": 10.0,
            }
            o.write(json.dumps(step) + "\n")
            n += 1
    json.dump({"source": src, "start_s": t0, "hours": hours, "steps": n, "step_s": 10.0}, open(out + ".meta.json", "w"))
    print("SCHEDULE", n, "steps from", t0, "to", t1)


if __name__ == "__main__":
    main()
