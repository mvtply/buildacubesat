# SPDX-License-Identifier: Apache-2.0
"""Joins the Basilisk input and what the EPS firmware sent in one eps_sensors.py play run, on the mission time axis,
into the viewer data and a summary of the run.

Usage: python fsw_export.py RUN_DIR SCHEDULE.jsonl OUT.js SUMMARY.json RENODE_VERSION
RUN_DIR holds decoded.json and steps.jsonl of eps_sensors.py play; the schedule has its .meta.json next to it.
"""

import json
import sys
from collections import Counter
from pathlib import Path

ALERT_TYPES = {0: "undervoltage", 1: "overvoltage", 2: "overcurrent", 3: "overtemperature"}
RAILS = {0: "3V3_MAIN", 1: "3V3_BKP", 2: "VBAT", 3: "5V_MAIN"}
STATES = {0: "BOOT", 1: "NOMINAL", 2: "SAFE", 3: "ERROR"}
SENSORS = {1: "TMP1075", 2: "charger INA219", 3: "3V3 INA219", 4: "5V INA219", 5: "ADS1115"}
STALE = {1: "temperature", 2: "battery", 4: "charger", 8: "3V3 rail", 16: "5V rail"}


def reading(alert_type, value):
    """A power alert value in its unit: mV, mA, or 0.1 C for the temperature."""
    return "%.1f C" % (value / 10) if alert_type == 3 else "%d %s" % (value, "mA" if alert_type == 2 else "mV")


def main():
    run, sched, out, summary_path, version = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5]
    meta = json.loads(Path(str(sched) + ".meta.json").read_text())
    t_start, step_s = meta["start_s"], meta["step_s"]
    steps = {s["step"]: s for s in map(json.loads, (run / "steps.jsonl").read_text().splitlines())}
    first = min(steps)
    model = {"t_s": [], "v": [], "ichg": [], "temp": [], "i5": []}
    for k, line in enumerate(sched.read_text().splitlines()):
        v = json.loads(line)["set"]
        model["t_s"].append(t_start + k * step_s)
        model["v"].append(v["battery"])
        model["ichg"].append(v["inaChg.Current"])
        model["temp"].append(v["temperature"])
        model["i5"].append(v["ina5v.Current"])

    def mission_t(row):
        k = row.get("step")
        if k is None or row.get("vt") is None:
            return None
        return t_start + (k - first) * step_s + (row["vt"] - steps[k]["vt_start"])

    data = json.loads((run / "decoded.json").read_text())
    complete = [r for r in data["hk"] if "seq" in r]
    if not complete:
        raise SystemExit("no complete housekeeping packet in %s" % run)
    hk = {"t_s": [], "v": [], "ichg": [], "temp": [], "state": [], "stale": []}
    last_step = None
    for row in complete:
        t = mission_t(row)
        if t is None:
            continue
        point = (t, row["vbus_mV"] / 1000.0, row["ibus_mA"] / 1000.0, row["mcu_temp_dC"] / 10.0, row["node_state"],
                 row["sensor_stale"])
        if row["step"] != last_step:
            for key in hk:
                hk[key].append(None)
        for key, value in zip(hk, point):
            hk[key][-1] = value
        last_step = row["step"]
    alerts = []
    for row in data["pwr_alert"]:
        t = mission_t(row)
        if t is not None and "alert_type" in row:
            alerts.append({"t": t, "kind": "pwr", "text": "%s on %s" % (ALERT_TYPES.get(row["alert_type"], row["alert_type"]),
                                                                       RAILS.get(row["rail_id"], row["rail_id"])),
                           "measured": reading(row["alert_type"], row["measured"]),
                           "threshold": reading(row["alert_type"], row["threshold"])})
    for row in data["fdir"]:
        t = mission_t(row)
        if t is None or "severity" not in row:
            continue
        sub, code, ctx = row["subsystem"], row["error_code"], row["context"]
        errno = ctx - (1 << 32) if ctx > (1 << 31) else ctx
        if sub == 0x20:
            kind, text = "sensor", "%s read failed (errno %d)" % (SENSORS.get(code, code), errno)
        else:
            kind = "fdir_err" if row["severity"] >= 2 else "fdir_warn"
            text = "BOR level 0 in the option bytes (Renode artifact)" if (sub, code) == (0x12, 1) else \
                "FDIR subsystem 0x%02x code %s" % (sub, code)
        alerts.append({"t": t, "kind": kind, "text": text, "measured": "", "threshold": ""})
    alerts.sort(key=lambda a: a["t"])
    states = sorted({STATES.get(s, s) for s in hk["state"]})
    hours = (model["t_s"][-1] + step_s - t_start) / 3600.0
    scenario = meta["source"].split("/")[-2]
    seqs = [r["seq"] for r in complete]
    first_step, last = steps[first], steps[max(steps)]
    summary = {
        "renode": version, "scenario": scenario, "start_h": t_start / 3600.0, "hours": hours, "steps": len(steps),
        "virtual_s": round(last["vt_end"] - first_step["vt_start"], 3),
        "host_s": round(last["host_end"] - first_step["host_start"], 1),
        "hk_complete": len(complete), "hk_seq_missing": sum(((b - a) & 0xFFFF) - 1 for a, b in zip(seqs, seqs[1:])),
        "hk_vbus_zero": sum(r["vbus_mV"] == 0 for r in complete),
        "hk_temp_zero": sum(r["mcu_temp_dC"] == 0 for r in complete),
        "hk_stale": {name: sum(bool(r["sensor_stale"] & bit) for r in complete) for bit, name in STALE.items()},
        "states": states,
        "alerts": [{**a, "t_h": round(a["t"] / 3600.0, 3)} for a in alerts if a["kind"] != "sensor"],
        "sensor_failures": dict(Counter(a["text"] for a in alerts if a["kind"] == "sensor").most_common()),
    }
    sub = ("The flight ELF on Renode %s with the sensor models, quantum 100 µs, at wall clock pace. "
           "Every 10 s the harness set the sensors to the values of scenario %s, from %.1f h to %.1f h of the mission. "
           "%d housekeeping packets, %d alerts, EPS states: %s."
           % (version, scenario, t_start / 3600.0, t_start / 3600.0 + hours, len(complete), len(alerts), ", ".join(states)))
    obj = {"orbit_key": scenario.split("-")[0] + "_" + scenario.split("-")[-1], "t0": t_start, "t1": t_start + hours * 3600.0,
           "sub": sub, "model": model, "hk": hk, "alerts": alerts}
    summary_path.write_text(json.dumps(summary, indent=1) + "\n")
    out.write_text("window.BAC=window.BAC||{};window.BAC.fsw=window.BAC.fsw||{};window.BAC.fsw.eps="
                   + json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + ";\n", encoding="utf-8")
    print("FSW EXPORT", len(hk["t_s"]), "steps with housekeeping,", len(alerts), "alerts,", states)


if __name__ == "__main__":
    main()
