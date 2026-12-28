# SPDX-License-Identifier: Apache-2.0
"""BAC 2U mission in Basilisk: orbit, free tumble, four body panels, battery, node loads under an energy policy,
UVLO, passes over Bern, UHF and S band downlink and a thermal model of the structure and the battery pack, in 10 s
steps.

    python bac2u_sim.py --orbit sso525 --panels v1 --policy low_power --days 7 --patch SPHERE.csv --out DIR [--heater]
        [--finish NAME] [--cm5-duty FRACTION] [--set KEY=VALUE]... [--label TEXT]

Policies (model.POLICIES): current_fw keeps the CM5 on with no load shedding, like the firmware today; mcus_only never
powers the CM5; cm5_passes powers it around passes only; low_power adds a LOW_POWER mode with hysteresis; sleep is
low_power with the EPS and the MCUs sleeping between tasks. The charger stops delivering the panel power while the
pack temperature is out of its TS window, and --heater adds a battery heater with a thermostat. --finish picks the
surfaces of each face from bac2u.json, --cm5-duty adds a payload task of that fraction of every orbit to the passes,
--set changes a value of bac2u.json for this run, like thermal.cm5_path.to_pack_W_K=0.3 for plan A or
thermal.heatsink.enabled=true for the split heat sink, and --label names a study run in the viewer.
"""

import argparse
import csv
import json
import math
import os
import time
from pathlib import Path

import numpy as np
from Basilisk.simulation import (eclipse, groundLocation, simpleBattery, simplePowerSink, simpleSolarPanel,
                                 spacecraft)
from Basilisk.utilities import RigidBodyKinematics as rbk
from Basilisk.utilities import SimulationBaseClass, macros, simIncludeGravBody, vizSupport
from Basilisk.utilities.supportDataTools.dataFetcher import DataFile, get_path
from sgp4.api import WGS72, Satrec
from skyfield.api import EarthSatellite, Loader, wgs84

import model as m

HERE = Path(__file__).resolve().parent
PATCH = HERE.parent.parent / "bac-hardware/rf/antenna/s-band-cross-patch/generated/charts/2200/data/farfield_sphere.csv"
CTRL_S = 10.0
SETTLE_S = 3 * 3600.0
ATT_S = 2.0


def skyfield_sat(ts, eph, orb, epoch):
    t0 = ts.utc(*epoch)
    a = m.RE_KM + orb["alt_km"]
    n_rad_min = math.sqrt(m.MU / a**3) * 60.0
    if orb.get("sso"):
        inc = m.sso_inclination(orb["alt_km"])
        sun_ra_h = (eph["sun"] - eph["earth"]).at(t0).radec()[0].hours
        raan = ((sun_ra_h + orb["ltan_h"] - 12.0) * 15.0) % 360.0
    else:
        inc, raan = orb["inc_deg"], orb["raan_deg"]
    sat = Satrec()
    sat.sgp4init(WGS72, "i", 1, t0.ut1 - 2433281.5, 2.0e-5, 0.0, 0.0, 0.0001, 0.0, math.radians(inc), 0.0,
                 n_rad_min, math.radians(raan))
    return EarthSatellite.from_satrec(sat, ts), inc, raan


def pass_schedule(sat, ts, st, epoch, days):
    station = wgs84.latlon(st["lat_deg"], st["lon_deg"], elevation_m=st["alt_m"])
    t0 = ts.utc(*epoch)
    t1 = ts.tt_jd(t0.tt + days)
    t, ev = sat.find_events(station, t0, t1, altitude_degrees=0.0)
    out, aos = [], None
    for ti, e in zip(t, ev):
        sec = (ti.tt - t0.tt) * 86400.0
        if e == 0:
            aos = sec
        elif e == 2 and aos is not None:
            out.append((aos, sec))
            aos = None
    return out


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


def run(args):
    cfg = m.apply_overrides(json.load(open(args.config)), args.set)
    orb = cfg["orbits"][args.orbit]
    pan = cfg["panels"][args.panels]
    bat, thr, ld, rad, st, th = (cfg[k] for k in ("battery", "thresholds", "loads_W", "radio", "station", "thermal"))
    epoch = cfg["epoch_utc"]
    os.makedirs(args.out, exist_ok=True)
    days = args.days
    total_s = days * 86400.0

    load = Loader(os.path.expanduser("~/.cache/skyfield"))
    ts = load.timescale()
    eph = load("de421.bsp")
    sat, inc, raan = skyfield_sat(ts, eph, orb, epoch)
    t0 = ts.utc(*epoch)
    g0 = sat.at(t0)
    r0 = g0.position.m
    v0 = g0.velocity.m_per_s
    passes = pass_schedule(sat, ts, st, epoch, days)

    sim = SimulationBaseClass.SimBaseClass()
    proc = sim.CreateNewProcess("dyn")
    proc.addTask(sim.CreateNewTask("dynTask", macros.sec2nano(1.0)))

    sc = spacecraft.Spacecraft()
    sc.ModelTag = "bac2u"
    mass = cfg["body"]["mass_kg"]
    dx, dy, dz = cfg["body"]["dims_m"]
    finish = args.finish or th["finish"]
    optics = m.face_optics(th, finish, (dx, dy, dz))
    period_s = m.orbit_period_s(orb["alt_km"])
    sc.hub.mHub = mass
    sc.hub.IHubPntBc_B = [[mass / 12 * (dy**2 + dz**2), 0, 0], [0, mass / 12 * (dx**2 + dz**2), 0],
                          [0, 0, mass / 12 * (dx**2 + dy**2)]]
    rng = np.random.default_rng(cfg["tumble"]["seed"])
    w_axis = unit(rng.normal(size=3))
    sc.hub.r_CN_NInit = [[x] for x in r0]
    sc.hub.v_CN_NInit = [[x] for x in v0]
    sc.hub.sigma_BNInit = [[x] for x in (rng.uniform(-0.4, 0.4, 3))]
    sc.hub.omega_BN_BInit = [[x] for x in (w_axis * math.radians(cfg["tumble"]["rate_deg_s"]))]

    grav = simIncludeGravBody.gravBodyFactory()
    earth = grav.createEarth()
    earth.isCentralBody = True
    earth.useSphericalHarmonicsGravityModel(str(get_path(DataFile.LocalGravData.GGM03S_J2_only)), 2)
    grav.createSun()
    grav.addBodiesTo(sc)
    month = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"][epoch[1] - 1]
    utc = "%04d %s %02d %02d:%02d:%06.3f (UTC)" % (epoch[0], month, epoch[2], epoch[3], epoch[4], epoch[5])
    spice = grav.createSpiceInterface(time=utc, epochInMsg=True)
    spice.zeroBase = "Earth"
    sim.AddModelToTask("dynTask", spice, 100)
    sim.AddModelToTask("dynTask", sc, 90)

    ecl = eclipse.Eclipse()
    ecl.ModelTag = "eclipse"
    ecl.addSpacecraftToModel(sc.scStateOutMsg)
    ecl.addPlanetToModel(spice.planetStateOutMsgs[0])
    ecl.sunInMsg.subscribeTo(spice.planetStateOutMsgs[1])
    sim.AddModelToTask("dynTask", ecl, 80)

    panels = {}
    eff = pan["efficiency"] * cfg["panels"]["charger_efficiency"]
    normals = cfg["panels"]["faces_B"]
    for name, n_b in normals.items():
        p = simpleSolarPanel.SimpleSolarPanel()
        p.ModelTag = "panel" + name
        p.stateInMsg.subscribeTo(sc.scStateOutMsg)
        p.sunEclipseInMsg.subscribeTo(ecl.eclipseOutMsgs[0])
        p.sunInMsg.subscribeTo(spice.planetStateOutMsgs[1])
        p.setPanelParameters(n_b, pan["area_m2"][name], eff)
        sim.AddModelToTask("dynTask", p, 70)
        panels[name] = p

    sinks = {}
    for name in m.SINKS:
        s = simplePowerSink.SimplePowerSink()
        s.ModelTag = name
        s.nodePowerOut = 0.0
        s.powerStatus = 1
        sim.AddModelToTask("dynTask", s, 70)
        sinks[name] = s

    battery = simpleBattery.SimpleBattery()
    battery.ModelTag = "battery"
    cap = bat["capacity_Wh"] * 3600.0
    battery.storageCapacity = cap
    battery.storedCharge_Init = cap * bat["initial_soc"]
    for p in panels.values():
        battery.addPowerNodeToModel(p.nodePowerOutMsg)
    for s in sinks.values():
        battery.addPowerNodeToModel(s.nodePowerOutMsg)
    sim.AddModelToTask("dynTask", battery, 60)

    gs = groundLocation.GroundLocation()
    gs.ModelTag = st["name"]
    gs.planetRadius = m.RE_KM * 1e3
    gs.specifyLocation(math.radians(st["lat_deg"]), math.radians(st["lon_deg"]), st["alt_m"])
    gs.planetInMsg.subscribeTo(spice.planetStateOutMsgs[0])
    gs.minimumElevation = math.radians(-5.0)
    gs.addSpacecraftToModel(sc.scStateOutMsg)
    sim.AddModelToTask("dynTask", gs, 60)

    att_until = min(args.att_hours * 3600.0, total_s)
    rec_sc = sc.scStateOutMsg.recorder(macros.sec2nano(ATT_S))
    rec_sun = spice.planetStateOutMsgs[1].recorder(macros.sec2nano(ATT_S))
    rec_gs = gs.currentGroundStateOutMsg.recorder(macros.sec2nano(ATT_S))
    for r in (rec_sc, rec_sun, rec_gs):
        sim.AddModelToTask("dynTask", r)

    if args.vizard:
        proc.addTask(sim.CreateNewTask("vizTask", macros.sec2nano(args.vizard_step)))
        viz = vizSupport.enableUnityVisualization(sim, "vizTask", sc, saveFile=args.vizard)
        vizSupport.createCustomModel(viz, modelPath="CUBE", simBodiesToModify=[sc.ModelTag],
                                     scale=[dx, dy, dz], color=vizSupport.toRGBA255("silver"))
        vizSupport.addLocation(viz, stationName=st["name"], parentBodyName="earth",
                               r_GP_P=list(np.array(wgs84.latlon(st["lat_deg"], st["lon_deg"],
                                                                 elevation_m=st["alt_m"]).itrs_xyz.m)),
                               fieldOfView=math.radians(160.0), color="green", range=3000e3)
        viz.settings.orbitLinesOn = 1
        viz.settings.spacecraftShadowBrightness = 0.3

    patch = m.load_patch(args.patch)
    cam_b = np.array(cfg["body"]["camera_face_normal_B"], float)
    px_b = np.array(cfg["body"]["patch_x_B"], float)
    py_b = np.array(cfg["body"]["patch_y_B"], float)

    sim.InitializeSimulation()

    power = m.Power(cfg, args.policy)
    charger = m.Charger(cfg)
    heater = m.Heater(cfg, args.heater)
    split = th.get("heatsink", {}).get("enabled", False)
    assert not (split and th["cm5_path"]["to_pack_W_K"]), "plan A and the split heat sink exclude each other"
    temps = (th["initial_C"] + 273.15,) * (5 if split else 3)
    e_prev = cap * bat["initial_soc"]
    pv_err = 0.0
    rows, events = [], []
    uhf_kB = sband_kB = 0.0
    prev = {}
    t = 0.0
    wall0 = time.time()

    def event(sec, kind, detail=""):
        events.append({"t_s": round(sec, 1), "kind": kind, "detail": detail})

    on, loads = power.loads(0.0, -90.0, m.in_pass_window(passes, 0.0), task=m.in_task(0.0, period_s, args.cm5_duty))
    heater_w, cm5_w = loads["heater"], loads["cm5"]
    for k, s in sinks.items():
        s.powerStatus = on[k]
        s.nodePowerOut = -loads[k]

    while t < total_s - 1e-6:
        t_next = min(t + CTRL_S, total_s)
        sim.ConfigureStopTime(macros.sec2nano(t_next))
        sim.ExecuteSimulation()
        t = t_next

        scs = sc.scStateOutMsg.read()
        r_n = np.array(scs.r_BN_N)
        bn = np.array(rbk.MRP2C(scs.sigma_BN))
        pn = np.array(spice.planetStateOutMsgs[0].read().J20002Pfix)
        sun_n = np.array(spice.planetStateOutMsgs[1].read().PositionVector)
        shadow = ecl.eclipseOutMsgs[0].read().shadowFactor
        acc = gs.accessOutMsgs[0].read()
        el = math.degrees(acc.elevation)
        rng_km = acc.slantRange / 1e3
        los_b = bn @ unit(np.array(gs.currentGroundStateOutMsg.read().r_LN_N) - r_n)
        theta = math.degrees(math.acos(float(np.clip(los_b @ cam_b, -1.0, 1.0))))
        phi = math.degrees(math.atan2(float(los_b @ py_b), float(los_b @ px_b)))
        gain = m.patch_gain(patch, theta, phi)
        pv = {k: p.nodePowerOutMsg.read().netPower for k, p in panels.items()}
        p_solar = sum(pv.values())
        sun_b = bn @ unit(sun_n - r_n)
        p_avail = sum(m.panel_power(sun_b, shadow, float(np.linalg.norm(sun_n - r_n)), pan["area_m2"], normals,
                                    eff).values())
        if not charger.suspended:
            pv_err = max(pv_err, abs(p_avail - p_solar))
        p_load = sum(-s.nodePowerOutMsg.read().netPower for s in sinks.values())
        e_now = battery.batPowerOutMsg.read().storageLevel
        soc = e_now / cap
        voc, i_dis, vt = m.terminal_voltage(soc, p_load, p_solar, bat)

        cos_zen = float(np.dot(unit(r_n), unit(sun_n)))
        q_abs = m.absorbed_W(sun_b, shadow, cos_zen, optics, th)
        if split:
            temps, t_soc, flows = m.split_heatsink_step(temps, q_abs, (e_prev - e_now) / CTRL_S, heater_w, optics, th,
                                                        CTRL_S, cm5_w)
        else:
            temps = m.thermal_step(temps, q_abs, (e_prev - e_now) / CTRL_S, heater_w, optics, th, CTRL_S, cm5_w)
        e_prev = e_now
        t_pack = temps[1] - 273.15
        kind = charger.update(t_pack)
        if kind:
            event(t, kind, "pack %.1f degC" % t_pack)
            for p in panels.values():
                p.panelEfficiency = 0.0 if charger.suspended else eff

        link = el >= rad["uhf_min_elev_deg"]
        uhf_margin, sband_margin = m.margins(el, rng_km, gain, orb["alt_km"], rad)
        if sinks["uhf_tx"].powerStatus and link and sinks["cm5"].powerStatus:
            uhf_kB += rad["uhf_effective_kbps"] * CTRL_S / 8.0
        if sinks["sband_tx"].powerStatus and link and sband_margin >= 0.0:
            sband_kB += rad["sband_effective_kbps"] * CTRL_S / 8.0

        for kind, detail in power.update(t, vt, voc, soc):
            event(t, kind, detail)
        uv = (not power.uvlo) and vt * 1000 < thr["fw_bat_uv_mV"]
        if uv != prev.get("uv", False):
            event(t, "fw_uv_alert" if uv else "fw_uv_clear", "Vt %.3f V" % vt)
        sunlit = shadow > 0.5
        if "sunlit" in prev and sunlit != prev["sunlit"]:
            event(t, "sun" if sunlit else "eclipse")
        if "link" in prev and link != prev["link"]:
            event(t, "aos10" if link else "los10", "el %.1f" % el)
        prev.update(uv=uv, sunlit=sunlit, link=link)

        heater_on = heater.update(t_pack, not power.uvlo)
        on, loads = power.loads(t, el, m.in_pass_window(passes, t), heater_on, m.in_task(t, period_s, args.cm5_duty))
        heater_w, cm5_w = loads["heater"], loads["cm5"]
        for k, s in sinks.items():
            if s.powerStatus != on[k] and k == "cm5":
                event(t, "cm5_on" if on[k] else "cm5_off")
            s.powerStatus = on[k]
            s.nodePowerOut = -loads[k]

        ecef = pn @ r_n
        lat, lon, alt = m.geodetic(ecef)
        rows.append({
            "t_s": round(t, 1), "x_km": ecef[0] / 1e3, "y_km": ecef[1] / 1e3, "z_km": ecef[2] / 1e3,
            "lat": lat, "lon": lon, "alt_km": alt / 1e3, "shadow": shadow,
            **{"pv" + k: v for k, v in pv.items()}, "p_solar": p_solar, "p_load": p_load,
            **{"ld_" + k: (-s.nodePowerOutMsg.read().netPower) for k, s in sinks.items()},
            "soc": soc, "voc": voc, "vt": vt, "i_dis": i_dis,
            "temp_C": temps[0] - 273.15, "temp_bat_C": t_pack, "temp_cm5_C": temps[2] - 273.15, "pv_avail": p_avail,
            "chg_susp": int(charger.suspended), "chg_hot": int(charger.suspended and charger.hot),
            "heater": int(heater_on),
            **({"temp_hs_C": temps[3] - 273.15, "temp_bay_C": temps[4] - 273.15, "temp_soc_C": t_soc - 273.15,
                "q_cradle_W": flows[0], "q_joint_W": flows[1], "q_cm5_struct_W": flows[2]} if split else {}),
            "uvlo": int(power.uvlo), "lowpower": int(power.lowpower), "cm5": int(on["cm5"]),
            "el": el, "range_km": rng_km, "uhf_margin": uhf_margin, "sband_gain": gain, "sband_margin": sband_margin,
            "uhf_kB": uhf_kB, "sband_kB": sband_kB,
        })

    wall = time.time() - wall0
    with open(os.path.join(args.out, "ts.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()})

    t_att = np.array(rec_sc.times()) * 1e-9
    sig = np.array(rec_sc.sigma_BN)
    rsc = np.array(rec_sc.r_BN_N)
    sun_pos = np.array(rec_sun.PositionVector)
    gsr = np.array(rec_gs.r_LN_N)
    with open(os.path.join(args.out, "att.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "q0", "q1", "q2", "q3", "sun_x", "sun_y", "sun_z", "nad_x", "nad_y", "nad_z", "los_x", "los_y",
                    "los_z"])
        for i in range(len(t_att)):
            if t_att[i] > att_until:
                break
            bn = np.array(rbk.MRP2C(sig[i]))
            q = rbk.C2EP(bn)
            s_b = bn @ unit(sun_pos[i] - rsc[i])
            n_b = bn @ unit(-rsc[i])
            l_b = bn @ unit(gsr[i] - rsc[i])
            w.writerow([round(float(t_att[i]), 1)] + [round(float(x), 5) for x in list(q) + list(s_b) + list(n_b) + list(l_b)])

    soc_arr = np.array([r["soc"] for r in rows])
    vt_arr = np.array([r["vt"] for r in rows])
    temp_arr = np.array([r["temp_C"] for r in rows])
    tbat_arr = np.array([r["temp_bat_C"] for r in rows])
    ps = np.array([r["p_solar"] for r in rows])
    pl = np.array([r["p_load"] for r in rows])
    ecl_runs, cur = [], None
    for r in rows:
        if r["shadow"] < 0.5 and cur is None:
            cur = r["t_s"]
        elif r["shadow"] >= 0.5 and cur is not None:
            ecl_runs.append((r["t_s"] - cur) / 60.0)
            cur = None
    links = [e["t_s"] for e in events if e["kind"] in ("aos10", "los10")]
    contact = sum(CTRL_S for r in rows if r["el"] >= rad["uhf_min_elev_deg"]) / 60.0
    later = [r for r in rows if r["t_s"] > 86400.0] or rows
    cm5_max = max(r["temp_cm5_C"] for r in rows)
    summary = {
        "orbit": args.orbit, "panels": args.panels, "policy": args.policy, "days": days, "variant": args.label,
        "finish": finish, "cm5_duty": args.cm5_duty, "overrides": args.set,
        "inclination_deg": inc, "raan_deg": raan, "epoch_utc": epoch, "wall_s": round(wall, 1),
        "soc_min": float(soc_arr.min()), "soc_end": float(soc_arr[-1]), "vt_min": float(vt_arr.min()),
        "hours_below_fw_uv": float(np.sum(vt_arr < thr["fw_bat_uv_mV"] / 1000.0) * CTRL_S / 3600.0),
        "uvlo_trips": sum(1 for e in events if e["kind"] == "uvlo_off"),
        "hours_uvlo": float(sum(r["uvlo"] for r in rows) * CTRL_S / 3600.0),
        "lowpower_entries": sum(1 for e in events if e["kind"] == "lowpower_on"),
        "cm5_hours": float(sum(r["cm5"] for r in rows) * CTRL_S / 3600.0),
        "solar_mean_W": float(ps.mean()), "load_mean_W": float(pl.mean()),
        "eclipses": len(ecl_runs), "eclipse_mean_min": float(np.mean(ecl_runs)) if ecl_runs else 0.0,
        "eclipse_max_min": float(np.max(ecl_runs)) if ecl_runs else 0.0,
        "passes_10deg_per_day": len(links) / 2.0 / days, "contact_10deg_min_per_day": contact / days,
        "uhf_kB_per_day": uhf_kB / days, "sband_kB_per_day": sband_kB / days,
        "temp_min_C": float(temp_arr.min()), "temp_max_C": float(temp_arr.max()), "temp_mean_C": float(temp_arr.mean()),
        "temp_bat_min_C": float(tbat_arr.min()), "temp_bat_max_C": float(tbat_arr.max()),
        "temp_bat_mean_C": float(tbat_arr.mean()), "heater": bool(args.heater),
        "temp_mean_after_day1_C": float(np.mean([r["temp_C"] for r in later])),
        "temp_bat_mean_after_day1_C": float(np.mean([r["temp_bat_C"] for r in later])),
        "temp_cm5_max_C": None if math.isnan(cm5_max) else float(cm5_max),
        "hours_charge_suspended": float(sum(r["chg_susp"] for r in rows) * CTRL_S / 3600.0),
        "hours_charge_suspended_hot": float(sum(r["chg_hot"] for r in rows) * CTRL_S / 3600.0),
        "charge_suspensions": sum(1 for e in events if e["kind"] == "charge_suspend"),
        "solar_avail_mean_W": float(np.mean([r["pv_avail"] for r in rows])),
        "heater_mean_W": float(np.mean([r["ld_heater"] for r in rows])), "pv_check_max_W": pv_err,
        "passes_predicted": len(passes),
    }
    if split:
        # The first hours still carry the 15 degC start, and UVLO turns the heater, the CM5 and charging off.
        on = [r for r in rows if not r["uvlo"] and r["t_s"] > SETTLE_S]

        def mean(key):
            return float(np.mean([r[key] for r in on])) if on else None

        def peak(key):
            return float(max(r[key] for r in on)) if on else None

        orbits = {}
        for r in on:
            orbits.setdefault(int(r["t_s"] // period_s), []).append(r["temp_bat_C"])
        whole = [t for t in orbits.values() if len(t) * CTRL_S >= period_s - CTRL_S]

        def envelope(temps):
            return [float(min(temps)), float(np.mean(temps)), float(max(temps))] if temps else None

        def first(kind):
            return next((e["t_s"] / 3600.0 for e in events if e["kind"] == kind), None)
        summary.update({
            "joint_W_K": th["heatsink"]["joint_W_K"],
            "uvlo_first_h": first("uvlo_off"), "charge_suspend_first_h": first("charge_suspend"),
            "hours_on_after_3h": len(on) * CTRL_S / 3600.0, "orbits_on_after_3h": len(whole),
            "pack_hottest_orbit_C": envelope(max(whole, key=max) if whole else []),
            "pack_coldest_orbit_C": envelope(min(whole, key=min) if whole else []),
            "heater_on_W": mean("ld_heater"), "heater_duty_on": mean("heater"),
            "cm5_heat_on_W": mean("ld_cm5"), "into_pack_on_W": mean("q_cradle_W"),
            "into_bay_on_W": mean("q_joint_W"), "cm5_to_structure_on_W": mean("q_cm5_struct_W"),
            "temp_cm5_max_on_C": peak("temp_cm5_C"), "temp_soc_max_on_C": peak("temp_soc_C"),
            "temp_hs_max_on_C": peak("temp_hs_C"),
        })
    json.dump(summary, open(os.path.join(args.out, "summary.json"), "w"), indent=1)
    json.dump({"events": events, "passes_pred": passes}, open(os.path.join(args.out, "events.json"), "w"), indent=1)
    print("SIM END", json.dumps(summary), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(HERE / "bac2u.json"))
    ap.add_argument("--patch", default=str(PATCH), help="far field sphere CSV of the S band patch, from bac-hardware")
    ap.add_argument("--orbit", default="sso525")
    ap.add_argument("--panels", default="v1")
    ap.add_argument("--policy", default="low_power", choices=m.POLICIES)
    ap.add_argument("--days", type=float, default=3.0)
    ap.add_argument("--att-hours", type=float, default=24.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--vizard", default="")
    ap.add_argument("--vizard-step", type=float, default=5.0)
    ap.add_argument("--heater", action="store_true", help="battery heater with the thermostat of bac2u.json")
    ap.add_argument("--finish", default="", help="a finish of thermal.finishes in bac2u.json, thermal.finish if empty")
    ap.add_argument("--cm5-duty", type=float, default=0.0, help="fraction of every orbit with a CM5 payload task")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="bac2u.json value for this run")
    ap.add_argument("--label", default="", help="name of a study run in the viewer")
    run(ap.parse_args())


if __name__ == "__main__":
    main()
