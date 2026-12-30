# SPDX-License-Identifier: Apache-2.0
"""Energy, policy, link and thermal model of the BAC 2U, standard library only; bac2u_sim.py drives it from Basilisk."""

import bisect
import csv
import json
import math

MU = 398600.4418
RE_KM = 6378.137
SOLAR = 1361.0
AU_M = 149597870693.0
SIGMA = 5.670374e-8
FACES = ("+X", "-X", "+Y", "-Y", "+Z", "-Z")
SINKS = ("eps_base", "mcu1", "mcu2", "cm5", "uhf_tx", "sband_tx", "heater", "quiescent")
POLICIES = ("current_fw", "mcus_only", "cm5_passes", "low_power", "sleep")
PASS_POLICIES = ("cm5_passes", "low_power", "sleep")
LP_POLICIES = ("low_power", "sleep")
LP_ENTER_V, LP_ENTER_SOC, LP_EXIT_V = 7.30, 0.35, 7.55
PASS_LEAD_S, PASS_LAG_S = 300.0, 120.0


def sso_inclination(alt_km):
    a = RE_KM + alt_km
    n = math.sqrt(MU / a**3)
    rate = 2 * math.pi / (365.2422 * 86400)
    return math.degrees(math.acos(-rate / (1.5 * 1.08263e-3 * (RE_KM / a) ** 2 * n)))


def orbit_period_s(alt_km):
    return 2 * math.pi * math.sqrt((RE_KM + alt_km) ** 3 / MU)


def in_task(sec, period_s, duty):
    """True during the first duty fraction of every orbit period from the start, when the CM5 runs a payload task."""
    return duty > 0 and sec % period_s < duty * period_s


def apply_overrides(cfg, items):
    """cfg with each 'dotted.key=value' of items set, the value read as JSON when it parses; the key must exist."""
    for item in items:
        path, raw = item.split("=", 1)
        *parents, key = path.split(".")
        node = cfg
        for name in parents:
            node = node[name]
        if key not in node:
            raise KeyError(path)
        try:
            node[key] = json.loads(raw)
        except json.JSONDecodeError:
            node[key] = raw
    return cfg


def interp(x, xs, ys):
    """numpy.interp of one point, with its arithmetic."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    j = bisect.bisect_right(xs, x) - 1
    if xs[j] == x:
        return ys[j]
    return (ys[j + 1] - ys[j]) / (xs[j + 1] - xs[j]) * (x - xs[j]) + ys[j]


def ocv_pack(soc, bat):
    """Open circuit voltage of the 2S pack in V."""
    return 2.0 * float(interp(min(max(soc, 0.0), 1.0), bat["ocv_soc"], bat["ocv_cell_V"]))


def terminal_voltage(soc, p_load, p_solar, bat):
    """Open circuit voltage, discharge current and terminal voltage of the pack."""
    voc = ocv_pack(soc, bat)
    i_dis = (p_load - p_solar) / voc
    return voc, i_dis, voc - i_dis * bat["r_pack_ohm"]


def slant_range_km(alt_km, el_deg):
    r = RE_KM + alt_km
    e = math.radians(el_deg)
    return math.sqrt(r * r - (RE_KM * math.cos(e)) ** 2) - RE_KM * math.sin(e)


def margins(el_deg, range_km, gain_dbic, alt_km, rad):
    """UHF and S band margins over the station in dB, NaN with the station at -5 degrees or lower."""
    if el_deg <= -5:
        return float("nan"), float("nan")
    scale = 20 * math.log10(slant_range_km(alt_km, rad["uhf_min_elev_deg"]) / range_km)
    return rad["uhf_margin_at_10deg_dB"] + scale, gain_dbic - rad["sband_min_gain_dBic"] + scale


def load_patch(path):
    """theta and phi axes in degrees and the RHCP gain table in dBic of a far field sphere CSV."""
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    th = sorted({float(r["theta_deg"]) for r in rows})
    ph = sorted({float(r["phi_deg"]) for r in rows})
    ti = {v: i for i, v in enumerate(th)}
    pi = {v: i for i, v in enumerate(ph)}
    g = [[-40.0] * len(ph) for _ in th]
    for r in rows:
        g[ti[float(r["theta_deg"])]][pi[float(r["phi_deg"])]] = float(r["gain_co_dbic"])
    return th, ph, g


def patch_gain(tab, theta, phi):
    """Bilinear gain in dBic at theta from the patch normal and phi around it, in degrees."""
    th, ph, g = tab
    theta = min(max(theta, th[0]), th[-1])
    phi = phi % 360.0
    i = min(max(bisect.bisect_left(th, theta) - 1, 0), len(th) - 2)
    step = ph[1] - ph[0]
    j = int(phi // step) % len(ph)
    j2 = (j + 1) % len(ph)
    ft = (theta - th[i]) / (th[i + 1] - th[i])
    fp = (phi - ph[j]) / step if j2 != 0 else (phi - ph[j]) / (360.0 - ph[j])
    a = g[i][j] * (1 - fp) + g[i][j2] * fp
    b = g[i + 1][j] * (1 - fp) + g[i + 1][j2] * fp
    return float(a * (1 - ft) + b * ft)


def geodetic(r):
    """WGS84 latitude and longitude in degrees and altitude in m of an Earth fixed position in m."""
    a, f = 6378137.0, 1 / 298.257223563
    e2 = f * (2 - f)
    x, y, z = r
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1 - e2))
    for _ in range(5):
        n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        alt = p / math.cos(lat) - n
        lat = math.atan2(z, p * (1 - e2 * n / (n + alt)))
    return math.degrees(lat), math.degrees(lon), alt


def in_pass_window(passes, sec):
    return any(aos - PASS_LEAD_S <= sec <= los + PASS_LAG_S for aos, los in passes)


def face_areas(dims):
    dx, dy, dz = dims
    return dict(zip(FACES, (dy * dz, dy * dz, dx * dz, dx * dz, dx * dy, dx * dy)))


def face_optics(th, finish, dims):
    """Area in m2, absorptivity and emissivity of each face for a finish of bac2u.json, the mean of its surfaces
    weighted by their areas."""
    spec = th["finishes"][finish]
    if "all" in spec:
        layout = {face: {spec["all"]: area} for face, area in face_areas(dims).items()}
    else:
        layout = th["finishes"][spec.get("from", finish)]["faces"]
    swap = spec.get("swap", {})
    optics = {}
    for face in FACES:
        parts = [(th["surfaces"][swap.get(name, name)], area) for name, area in layout[face].items()]
        area = sum(a for _, a in parts)
        alpha, eps = (sum(s[key] * a for s, a in parts) / area for key in ("alpha", "epsilon"))
        optics[face] = (area, alpha, eps)
    return optics


def absorbed_W(sun_b, shadow, cos_zen, optics, th):
    """Sun, albedo and Earth infrared absorbed by the outer surface in W, sun_b being the unit Sun vector in the body
    frame and optics the area, absorptivity and emissivity of each face (face_optics)."""
    cos_face = dict(zip(FACES, (sun_b[0], -sun_b[0], sun_b[1], -sun_b[1], sun_b[2], -sun_b[2])))
    q_sun = SOLAR * shadow * sum(a * alpha * max(0.0, cos_face[f]) for f, (a, alpha, _) in optics.items())
    q_alb = SOLAR * th["albedo"] * th["view_factor_earth"] * max(0.0, cos_zen) * sum(a * alpha for a, alpha, _ in
                                                                                    optics.values())
    q_ir = th["earth_ir_W_m2"] * th["view_factor_earth"] * sum(a * eps for a, _, eps in optics.values())
    return q_sun + q_alb + q_ir


def panel_power(sun_b, shadow, sun_dist_m, areas, normals, eff):
    """Power of each panel in W with the formula of the Basilisk simpleSolarPanel, sun_b being the unit Sun vector in
    the body frame."""
    flux = SOLAR * (AU_M / sun_dist_m) ** 2 * shadow
    return {k: flux * areas[k] * eff * max(0.0, sum(s * n for s, n in zip(sun_b, normals[k]))) for k in areas}


def thermal_step(temps_k, q_abs, q_inside, q_heater, optics, th, dt, q_cm5=0.0):
    """Structure, battery and CM5 temperatures in K after dt seconds, from the absorbed heat, the heat released inside
    (loads minus what the battery stores), the battery heater and the CM5 load, in W. The CM5 is a node of its own
    only with a plan A path to the pack (cm5_path), and its temperature is NaN without one."""
    t_s, t_b, t_c = temps_k
    c_b, path = th["battery_heat_capacity_J_K"], th["cm5_path"]
    g_sb, g_cb, g_cs = th["battery_coupling_W_K"], path["to_pack_W_K"], path["to_structure_W_K"]
    radiates = SIGMA * sum(a * eps for a, _, eps in optics.values())
    if not g_cb:
        q_sb = g_sb * (t_b - t_s)
        return (t_s + (q_abs + q_inside - q_heater + q_sb - radiates * t_s ** 4) / (th["heat_capacity_J_K"] - c_b) * dt,
                t_b + (q_heater - q_sb) / c_b * dt, math.nan)
    c_c = path["heat_capacity_J_K"]
    c_s = th["heat_capacity_J_K"] - c_b - c_c
    n = math.ceil(dt / (0.5 * min(c_c / (g_cb + g_cs), c_b / (g_cb + g_sb))))
    h = dt / n
    if math.isnan(t_c):
        t_c = t_s
    for _ in range(n):
        q_sb, q_cb, q_cs = g_sb * (t_b - t_s), g_cb * (t_c - t_b), g_cs * (t_c - t_s)
        t_s, t_b, t_c = (t_s + (q_abs + q_inside - q_heater - q_cm5 + q_sb + q_cs - radiates * t_s ** 4) / c_s * h,
                         t_b + (q_heater - q_sb + q_cb) / c_b * h,
                         t_c + (q_cm5 - q_cb - q_cs) / c_c * h)
    return t_s, t_b, t_c


def split_heatsink_step(temps_k, q_abs, q_inside, q_heater, optics, th, dt, q_cm5=0.0):
    """Structure, pack, CM5, heat sink and EPS bay temperatures in K after dt seconds with the split heat sink of
    thermal.heatsink, then the SoC temperature in K, and the mean flows over the step in W into the pack through the
    cradles, into the bay through the joint of the upper part and from the CM5 straight into the structure."""
    hs = th["heatsink"]
    t_s, t_b, t_c, t_h, t_y = temps_k
    c_b, c_c, c_h, c_y = th["battery_heat_capacity_J_K"], hs["cm5_J_K"], hs["heatsink_J_K"], hs["bay_J_K"]
    c_s = th["heat_capacity_J_K"] - c_b - c_c - c_h - c_y
    g_by, g_ys, g_cs = th["battery_coupling_W_K"], hs["bay_bolts_W_K"], hs["cm5_to_structure_W_K"]
    g_ch, g_xh, g_xc = hs["cm5_pads_W_K"], hs["soc_pad_W_K"], hs["soc_package_W_K"]
    g_hb, g_hy = hs["cradle_W_K"], hs["joint_W_K"]
    q_x = hs["soc_share"] * q_cm5
    radiates = SIGMA * sum(a * eps for a, _, eps in optics.values())
    n = math.ceil(dt / (0.5 * min(c_b / (g_hb + g_by), c_c / (g_cs + g_ch + g_xc), c_h / (g_ch + g_xh + g_hb + g_hy),
                                  c_y / (g_by + g_ys + g_hy))))
    h = dt / n
    into_b = into_y = to_s = 0.0
    for _ in range(n):
        t_x = (q_x + g_xc * t_c + g_xh * t_h) / (g_xc + g_xh)
        q_hb, q_hy, q_cs = g_hb * (t_h - t_b), g_hy * (t_h - t_y), g_cs * (t_c - t_s)
        q_by, q_ys, q_ch = g_by * (t_b - t_y), g_ys * (t_y - t_s), g_ch * (t_c - t_h)
        q_xc, q_xh = g_xc * (t_x - t_c), g_xh * (t_x - t_h)
        t_s, t_b, t_c, t_h, t_y = (
            t_s + (q_abs + q_inside - q_heater - q_cm5 + q_cs + q_ys - radiates * t_s ** 4) / c_s * h,
            t_b + (q_heater + q_hb - q_by) / c_b * h,
            t_c + (q_cm5 - q_x + q_xc - q_ch - q_cs) / c_c * h,
            t_h + (q_ch + q_xh - q_hb - q_hy) / c_h * h,
            t_y + (q_hy + q_by - q_ys) / c_y * h)
        into_b, into_y, to_s = into_b + q_hb * h / dt, into_y + q_hy * h / dt, to_s + q_cs * h / dt
    t_x = (q_x + g_xc * t_c + g_xh * t_h) / (g_xc + g_xh)
    return (t_s, t_b, t_c, t_h, t_y), t_x, (into_b, into_y, to_s)


class Charger:
    """Charge suspension of the BQ25306 while the pack temperature on its TS pin is out of the window."""

    def __init__(self, cfg):
        self.ts, self.suspended, self.hot = cfg["charger"], False, False

    def update(self, temp_c):
        """New state from the pack temperature in degC; returns the event kind or None. hot tells a suspension above
        the window from one below it."""
        ts = self.ts
        if self.suspended and ts["cold_resume_C"] <= temp_c <= ts["hot_resume_C"]:
            self.suspended = self.hot = False
            return "charge_resume"
        if not self.suspended and not ts["cold_suspend_C"] <= temp_c <= ts["hot_suspend_C"]:
            self.suspended, self.hot = True, temp_c > ts["hot_suspend_C"]
            return "charge_suspend"
        return None


class Heater:
    """Battery heater with a thermostat on the pack temperature, powered by the EPS."""

    def __init__(self, cfg, enabled):
        self.cfg, self.enabled, self.on = cfg["thermal"]["heater"], enabled, False

    def update(self, temp_c, eps_on):
        """True while it heats."""
        if not (self.enabled and eps_on):
            self.on = False
        elif temp_c < self.cfg["on_C"]:
            self.on = True
        elif temp_c > self.cfg["off_C"]:
            self.on = False
        return self.on


class Power:
    """EPS state (UVLO, LOW_POWER, RF inhibit) and the loads a policy switches on."""

    def __init__(self, cfg, policy):
        assert policy in POLICIES, policy
        self.cfg, self.policy = cfg, policy
        self.uvlo = self.lowpower = False
        self.inhibit_until = 0.0

    def update(self, t, vt, voc, soc):
        """New state at t seconds from the pack voltages; returns the events as (kind, detail)."""
        thr, events = self.cfg["thresholds"], []
        if not self.uvlo and vt < thr["uvlo_off_V"]:
            self.uvlo = True
            events.append(("uvlo_off", "Vt %.3f V, SoC %.3f" % (vt, soc)))
        elif self.uvlo and voc >= thr["uvlo_on_V"]:
            self.uvlo = self.lowpower = False
            self.inhibit_until = t + thr["rf_inhibit_s"]
            events.append(("uvlo_on", "Voc %.3f V, SoC %.3f" % (voc, soc)))
        if self.policy in LP_POLICIES and not self.uvlo:
            if not self.lowpower and (vt < LP_ENTER_V or soc < LP_ENTER_SOC):
                self.lowpower = True
                events.append(("lowpower_on", "Vt %.3f V, SoC %.3f" % (vt, soc)))
            elif self.lowpower and voc >= LP_EXIT_V:
                self.lowpower = False
                events.append(("lowpower_off", "Voc %.3f V, SoC %.3f" % (voc, soc)))
        return events

    def loads(self, sec, el_deg, in_window, heater_on=False, task=False):
        """On flag and power in W of every sink at sec, with the station at el_deg; task turns the CM5 on outside the
        passes too (in_task)."""
        ld, rad = self.cfg["loads_W"], self.cfg["radio"]
        on, power = dict.fromkeys(SINKS, 0), dict.fromkeys(SINKS, 0.0)
        if self.uvlo:
            on["quiescent"], power["quiescent"] = 1, ld["quiescent_uvlo"]
            return on, power
        base = self.cfg["loads_sleep_W"] if self.policy == "sleep" else ld
        on["eps_base"], power["eps_base"] = 1, base["eps_base"]
        on["mcu1"], power["mcu1"] = 1, base["mcu1_radio_rx"]
        if heater_on:
            on["heater"], power["heater"] = 1, self.cfg["thermal"]["heater"]["power_W"]
        if not self.lowpower:
            on["mcu2"], power["mcu2"] = 1, base["mcu2"]
        cm5 = self.policy == "current_fw" or (self.policy in PASS_POLICIES and (in_window or task)
                                              and not self.lowpower)
        if cm5:
            on["cm5"], power["cm5"] = 1, ld["cm5_on"]
        rf_ok = sec >= self.inhibit_until
        link = el_deg >= rad["uhf_min_elev_deg"]
        if rf_ok and cm5 and link:
            on["uhf_tx"], power["uhf_tx"] = 1, ld["uhf_tx_active"] * rad["uhf_downlink_duty"]
        elif rf_ok:
            period = rad["beacon_lowpower_period_s"] if self.lowpower else rad["beacon_period_s"]
            on["uhf_tx"], power["uhf_tx"] = 1, ld["uhf_tx_active"] * rad["beacon_airtime_s"] / period
        if rf_ok and cm5 and link and self.policy in PASS_POLICIES:
            on["sband_tx"], power["sband_tx"] = 1, ld["sband_tx_active"]
        return on, power
