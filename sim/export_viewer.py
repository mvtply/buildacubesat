# SPDX-License-Identifier: Apache-2.0
"""Turns the simulation outputs in out/ into compact JS data files for the local viewer (plain <script> files, no fetch).
Orbit and attitude are the same for every policy and panel set of one orbit, so they go in
their own files; each run file only carries power and state.

Usage: python export_viewer.py build/out viewer/data
"""

import csv
import glob
import json
import os
import sys

ORBIT_COLS = ["t_s", "x_km", "y_km", "z_km", "lat", "lon", "shadow", "el", "range_km", "uhf_margin", "sband_gain",
              "sband_margin"]
RUN_COLS = ["t_s", "pv+X", "pv-X", "pv+Y", "pv-Y", "p_solar", "pv_avail", "p_load", "ld_eps_base", "ld_mcu1", "ld_mcu2",
            "ld_cm5", "ld_uhf_tx", "ld_sband_tx", "ld_heater", "soc", "voc", "vt", "temp_C", "temp_bat_C", "temp_cm5_C",
            "uvlo", "lowpower", "cm5", "chg_susp", "heater", "uhf_kB", "sband_kB"]
DIGITS = {"x_km": 2, "y_km": 2, "z_km": 2, "lat": 3, "lon": 3, "t_s": 0, "range_km": 1, "uhf_kB": 1, "sband_kB": 1}


def num(v, col):
    if v in ("", "nan", "NaN"):
        return None
    x = float(v)
    if x != x:
        return None
    d = DIGITS.get(col, 4)
    return int(round(x)) if d == 0 else round(x, d)


AVG = {"pv+X", "pv-X", "pv+Y", "pv-Y", "p_solar", "pv_avail"}
AVG_N = 30


def read_cols(path, cols, step_s):
    out = {c: [] for c in cols}
    hist = {c: [] for c in cols if c in AVG}
    with open(path) as f:
        for r in csv.DictReader(f):
            t = float(r["t_s"])
            for c in hist:
                hist[c].append(float(r[c]))
                if len(hist[c]) > AVG_N:
                    hist[c].pop(0)
            if round(t) % step_s:
                continue
            for c in cols:
                out[c].append(round(sum(hist[c]) / len(hist[c]), 4) if c in hist else num(r[c], c))
    return out


def write_js(path, key, kind, obj):
    with open(path, "w") as f:
        f.write("window.BAC=window.BAC||{};window.BAC.%s=window.BAC.%s||{};window.BAC.%s[%s]=" % (kind, kind, kind, json.dumps(key)))
        json.dump(obj, f, separators=(",", ":"))
        f.write(";\n")


def main():
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    runs, orbits_done, att_done = [], set(), set()
    for d in sorted(glob.glob(os.path.join(src, "*-*-*-*d"))):
        tag = os.path.basename(d)
        if not os.path.exists(os.path.join(d, "summary.json")):
            continue
        s = json.load(open(os.path.join(d, "summary.json")))
        ev = json.load(open(os.path.join(d, "events.json")))
        days = s["days"]
        step = 30 if days <= 8 else 120
        okey = "%s_%dd" % (s["orbit"], days)
        if okey not in orbits_done:
            write_js(os.path.join(dst, "orbit_%s.js" % okey), okey, "orbit", {"step_s": step, **read_cols(os.path.join(d, "ts.csv"), ORBIT_COLS, step)})
            orbits_done.add(okey)
        att = os.path.join(d, "att.csv")
        if s["orbit"] not in att_done and days <= 8 and os.path.exists(att) and os.path.getsize(att) > 1000:
            cols = ["t_s", "q0", "q1", "q2", "q3", "sun_x", "sun_y", "sun_z", "nad_x", "nad_y", "nad_z", "los_x", "los_y", "los_z"]
            write_js(os.path.join(dst, "att_%s.js" % s["orbit"]), s["orbit"], "att", {"step_s": 4, **read_cols(att, cols, 4)})
            att_done.add(s["orbit"])
        write_js(os.path.join(dst, "run_%s.js" % tag), tag, "run", {"step_s": step, **read_cols(os.path.join(d, "ts.csv"), RUN_COLS, step)})
        keep = [e for e in ev["events"] if e["kind"] not in ("sun", "eclipse", "aos10", "los10")]
        runs.append({"tag": tag, "orbit_key": okey, "summary": s, "events": keep, "passes_pred": ev["passes_pred"]})
    for r in runs:
        r["att"] = r["summary"]["orbit"] in att_done
    cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bac2u.json")))
    write_js(os.path.join(dst, "summary.js"), "all", "summary", {"runs": runs, "config": cfg})
    print("EXPORT END", len(runs), "runs,", len(orbits_done), "orbits")


if __name__ == "__main__":
    main()
