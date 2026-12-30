# SPDX-License-Identifier: Apache-2.0
"""Eclipse and ground pass statistics for two candidate 2U orbits, to size the simulation plan.

Synthetic circular orbits built with sgp4init, propagated with Skyfield for DAYS days from EPOCH.
Prints per orbit case: period, eclipse length per orbit (min, median, max), share of orbits with no
eclipse, beta angle range, passes per day above 5 and 10 degrees for one ground station, pass
length and the longest gap between passes.

Usage (in a python:3.11 container with skyfield): python orbit_stats.py
"""

import math
import statistics

import numpy as np
from sgp4.api import WGS72, Satrec
from skyfield.api import EarthSatellite, load, wgs84

DAYS = 60
EPOCH = (2027, 6, 1)
STATION = ("47N 8E", 47.0, 8.0)
MU = 398600.4418
RE = 6378.137


def satellite(ts, inc_deg, alt_km, raan_deg):
    a = RE + alt_km
    n_rad_min = math.sqrt(MU / a**3) * 60.0
    t0 = ts.utc(*EPOCH)
    sat = Satrec()
    sat.sgp4init(WGS72, "i", 1, t0.tt - 2433281.5, 2.0e-5, 0.0, 0.0, 0.0001,
                 0.0, math.radians(inc_deg), 0.0, n_rad_min, math.radians(raan_deg))
    return EarthSatellite.from_satrec(sat, ts), 2 * math.pi / n_rad_min


def sso_inclination(alt_km):
    a = RE + alt_km
    j2 = 1.08263e-3
    n = math.sqrt(MU / a**3)
    rate = 2 * math.pi / (365.2422 * 86400)
    return math.degrees(math.acos(-rate / (1.5 * j2 * (RE / a) ** 2 * n)))


def eclipse_runs(sat, eph, ts, minutes):
    t0 = ts.utc(*EPOCH)
    times = ts.tt_jd(t0.tt + np.arange(int(minutes * 6)) / (1440.0 * 6))
    lit = sat.at(times).is_sunlit(eph)
    runs, start = [], None
    for i, s in enumerate(lit):
        if not s and start is None:
            start = i
        if s and start is not None:
            if start > 0:
                runs.append((start, (i - start) / 6.0))
            start = None
    return runs


def beta_angles(sat, eph, ts):
    earth, sun = eph["earth"], eph["sun"]
    out = []
    for d in range(0, DAYS, 2):
        t = ts.utc(EPOCH[0], EPOCH[1], EPOCH[2] + d)
        g = sat.at(t)
        r, v = g.position.km, g.velocity.km_per_s
        h = [r[1] * v[2] - r[2] * v[1], r[2] * v[0] - r[0] * v[2], r[0] * v[1] - r[1] * v[0]]
        hn = math.sqrt(sum(x * x for x in h))
        s = (sun - earth).at(t).position.km
        sn = math.sqrt(sum(x * x for x in s))
        out.append(math.degrees(math.asin(sum(h[i] * s[i] for i in range(3)) / (hn * sn))))
    return out


def passes(sat, ts, min_el):
    station = wgs84.latlon(STATION[1], STATION[2])
    t0 = ts.utc(*EPOCH)
    t1 = ts.utc(EPOCH[0], EPOCH[1], EPOCH[2] + DAYS)
    t, ev = sat.find_events(station, t0, t1, altitude_degrees=min_el)
    out, rise = [], None
    for ti, e in zip(t, ev):
        if e == 0:
            rise = ti
        elif e == 2 and rise is not None:
            out.append((rise.tt, (ti.tt - rise.tt) * 1440.0))
            rise = None
    return out


def report(name, sat, period, eph, ts):
    minutes = DAYS * 1440
    runs = eclipse_runs(sat, eph, ts, minutes)
    lengths = [r[1] for r in runs]
    orbits = minutes / period
    betas = beta_angles(sat, eph, ts)
    print(f"== {name}: period {period:.1f} min, {orbits:.0f} orbits in {DAYS} days")
    if lengths:
        print(f"   eclipse per orbit: min {min(lengths):.1f}, median {statistics.median(lengths):.1f}, max {max(lengths):.1f} min;"
              f" orbits with eclipse {len(lengths)} of {orbits:.0f}; sunlit share {1 - sum(lengths) / minutes:.3f}")
    else:
        print("   no eclipse in the window")
    print(f"   beta angle over the window: {min(betas):.1f} to {max(betas):.1f} deg")
    for el in (5, 10):
        p = passes(sat, ts, el)
        if not p:
            print(f"   passes above {el} deg at {STATION[0]}: none")
            continue
        durs = [x[1] for x in p]
        gaps = [(p[i + 1][0] - (p[i][0] + p[i][1] / 1440.0)) * 24 for i in range(len(p) - 1)]
        print(f"   passes above {el} deg at {STATION[0]}: {len(p) / DAYS:.1f} per day, length median {statistics.median(durs):.1f}"
              f" max {max(durs):.1f} min, contact {sum(durs) / DAYS:.0f} min per day, longest gap {max(gaps):.1f} h")


def main():
    ts = load.timescale()
    eph = load("de421.bsp")
    iss, p_iss = satellite(ts, 51.6, 410.0, 0.0)
    report("ISS like, 410 km, 51.6 deg", iss, p_iss, eph, ts)
    inc = sso_inclination(525.0)
    t0 = ts.utc(*EPOCH)
    sun = (eph["sun"] - eph["earth"]).at(t0).radec()[0].hours
    for ltan in (10.5, 6.0):
        raan = ((sun + (ltan - 12.0)) * 15.0) % 360.0
        sso, p_sso = satellite(ts, inc, 525.0, raan)
        report(f"SSO 525 km, {inc:.2f} deg, LTAN {int(ltan):02d}:{int(60 * (ltan % 1)):02d}", sso, p_sso, eph, ts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
