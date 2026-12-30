# SPDX-License-Identifier: Apache-2.0
"""Cross-check of one Basilisk run against Skyfield (SGP4) from the same initial state: eclipse entry and exit and pass
rise and set over Bern, matched event by event, with the difference per day.

Usage: python xcheck.py build/out/sso525-v1-low_power-7d sso525
"""

import csv
import json
import math
import os
import sys

import numpy as np
from skyfield.api import Loader, wgs84

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bac2u_sim import skyfield_sat  # noqa: E402


def crossings(t, y, level):
    out = []
    for i in range(1, len(t)):
        a, b = y[i - 1] - level, y[i] - level
        if a == 0 or (a < 0) == (b < 0):
            continue
        out.append((t[i - 1] + (t[i] - t[i - 1]) * a / (a - b), "up" if b > a else "down"))
    return out


def match(ref, other, kind):
    diffs = []
    for tr, d in ref:
        cands = [to for to, do in other if do == d and abs(to - tr) < 600]
        if cands:
            to = min(cands, key=lambda x: abs(x - tr))
            diffs.append((tr, to - tr))
    return diffs


def main():
    run, orbit = sys.argv[1], sys.argv[2]
    cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bac2u.json")))
    rows = list(csv.DictReader(open(os.path.join(run, "ts.csv"))))
    t = np.array([float(r["t_s"]) for r in rows])
    shadow = np.array([float(r["shadow"]) for r in rows])
    el = np.array([float(r["el"]) for r in rows])
    load = Loader(os.path.expanduser("~/.cache/skyfield"))
    ts = load.timescale()
    eph = load("de421.bsp")
    sat, _, _ = skyfield_sat(ts, eph, cfg["orbits"][orbit], cfg["epoch_utc"])
    t0 = ts.utc(*cfg["epoch_utc"])
    times = ts.tt_jd(t0.tt + t / 86400.0)
    lit = sat.at(times).is_sunlit(eph).astype(float)
    st = cfg["station"]
    stn = wgs84.latlon(st["lat_deg"], st["lon_deg"], elevation_m=st["alt_m"])
    alt = (sat - stn).at(times).altaz()[0].degrees
    res = {}
    for name, a, b, lvl_a, lvl_b in (("eclipse", shadow, lit, 0.5, 0.5), ("pass 0 deg", el, alt, 0.0, 0.0), ("pass 10 deg", el, alt, 10.0, 10.0)):
        d = match(crossings(t, a, lvl_a), crossings(t, b, lvl_b), name)
        per_day = {}
        for tr, dd in d:
            per_day.setdefault(int(tr // 86400) + 1, []).append(dd)
        res[name] = {"events": len(d), "per_day_s": {k: [round(float(np.mean(v)), 1), round(float(np.max(np.abs(v))), 1)] for k, v in sorted(per_day.items())}}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    json.dump(res, open(os.path.join(run, "xcheck.json"), "w"), ensure_ascii=False, indent=1)
    print("XCHECK END")


if __name__ == "__main__":
    main()
