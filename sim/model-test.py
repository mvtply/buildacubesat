#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Tests of model.py with the 2U data sheet bac2u.json, standard library only."""

import copy
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model as m  # noqa: E402

CFG = json.loads((HERE / "bac2u.json").read_text("utf-8"))
BAT = CFG["battery"]


def power(policy, **state):
    p = m.Power(CFG, policy)
    for key, value in state.items():
        setattr(p, key, value)
    return p


class Battery(unittest.TestCase):
    def test_open_circuit_voltage(self):
        self.assertEqual(m.ocv_pack(0.0, BAT), 6.0)
        self.assertEqual(m.ocv_pack(1.0, BAT), 8.36)
        self.assertEqual(m.ocv_pack(1.2, BAT), 8.36)
        self.assertEqual(m.ocv_pack(-0.1, BAT), 6.0)
        self.assertAlmostEqual(m.ocv_pack(0.65, BAT), 7.73, places=12)

    def test_interp_matches_numpy_at_the_nodes_and_between(self):
        xs, ys = BAT["ocv_soc"], BAT["ocv_cell_V"]
        for x, y in zip(xs, ys):
            self.assertEqual(m.interp(x, xs, ys), y)
        self.assertEqual(m.interp(0.25, xs, ys), (3.60 - 3.53) / (0.30 - 0.20) * (0.25 - 0.20) + 3.53)

    def test_terminal_voltage_drops_under_load(self):
        voc, i_dis, vt = m.terminal_voltage(0.7, 3.0, 0.5, BAT)
        self.assertAlmostEqual(i_dis, 2.5 / voc)
        self.assertAlmostEqual(vt, voc - i_dis * BAT["r_pack_ohm"])
        self.assertLess(vt, voc)
        self.assertGreater(m.terminal_voltage(0.7, 0.2, 2.0, BAT)[2], voc)


class Policies(unittest.TestCase):
    def test_current_firmware_keeps_the_cm5_on(self):
        on, _ = power("current_fw").loads(0.0, -30.0, False)
        self.assertEqual(on["cm5"], 1)

    def test_mcus_only_never_powers_the_cm5(self):
        on, _ = power("mcus_only").loads(0.0, 45.0, True)
        self.assertEqual(on["cm5"], 0)

    def test_pass_policies_power_the_cm5_in_the_window(self):
        for policy in m.PASS_POLICIES:
            self.assertEqual(power(policy).loads(0.0, 45.0, True)[0]["cm5"], 1, policy)
            self.assertEqual(power(policy).loads(0.0, -30.0, False)[0]["cm5"], 0, policy)

    def test_downlink_needs_the_cm5_and_the_station_above_10_degrees(self):
        ld, rad = CFG["loads_W"], CFG["radio"]
        _, high = power("cm5_passes").loads(0.0, 10.0, True)
        _, low = power("cm5_passes").loads(0.0, 9.9, True)
        self.assertEqual(high["uhf_tx"], ld["uhf_tx_active"] * rad["uhf_downlink_duty"])
        self.assertEqual(high["sband_tx"], ld["sband_tx_active"])
        self.assertEqual(low["uhf_tx"], ld["uhf_tx_active"] * rad["beacon_airtime_s"] / rad["beacon_period_s"])
        self.assertEqual(low["sband_tx"], 0.0)

    def test_sleep_uses_the_sleep_loads(self):
        _, loads = power("sleep").loads(0.0, -30.0, False)
        self.assertEqual(loads["eps_base"], CFG["loads_sleep_W"]["eps_base"])
        self.assertEqual(loads["mcu1"], CFG["loads_sleep_W"]["mcu1_radio_rx"])

    def test_low_power_drops_mcu2_the_cm5_and_slows_the_beacon(self):
        rad = CFG["radio"]
        on, loads = power("low_power", lowpower=True).loads(0.0, 45.0, True)
        self.assertEqual((on["mcu2"], on["cm5"], on["sband_tx"]), (0, 0, 0))
        self.assertEqual(loads["uhf_tx"], CFG["loads_W"]["uhf_tx_active"] * rad["beacon_airtime_s"]
                         / rad["beacon_lowpower_period_s"])

    def test_uvlo_leaves_only_the_quiescent_load(self):
        on, loads = power("current_fw", uvlo=True).loads(0.0, 45.0, True)
        self.assertEqual([k for k, v in on.items() if v], ["quiescent"])
        self.assertEqual(loads["quiescent"], CFG["loads_W"]["quiescent_uvlo"])

    def test_rf_inhibit_after_uvlo(self):
        p = power("cm5_passes", uvlo=True)
        self.assertEqual(p.update(100.0, 7.70, 7.77, 0.68)[0][0], "uvlo_on")
        self.assertEqual(p.inhibit_until, 100.0 + CFG["thresholds"]["rf_inhibit_s"])
        on, _ = p.loads(100.0 + CFG["thresholds"]["rf_inhibit_s"] - 10, 45.0, True)
        self.assertEqual((on["uhf_tx"], on["sband_tx"]), (0, 0))
        self.assertEqual(p.loads(p.inhibit_until, 45.0, True)[0]["uhf_tx"], 1)


class States(unittest.TestCase):
    def test_uvlo_trips_below_7_06_and_waits_for_7_77(self):
        p = power("current_fw")
        self.assertEqual(p.update(0.0, 7.07, 7.2, 0.3), [])
        self.assertEqual([e[0] for e in p.update(10.0, 7.05, 7.2, 0.3)], ["uvlo_off"])
        self.assertEqual(p.update(20.0, 7.70, 7.76, 0.6), [])
        self.assertTrue(p.uvlo)
        self.assertEqual([e[0] for e in p.update(30.0, 7.70, 7.77, 0.68)], ["uvlo_on"])
        self.assertFalse(p.uvlo)

    def test_low_power_hysteresis(self):
        p = power("low_power")
        self.assertEqual(p.update(0.0, 7.31, 7.4, 0.5), [])
        self.assertEqual([e[0] for e in p.update(10.0, 7.29, 7.4, 0.5)], ["lowpower_on"])
        self.assertEqual(p.update(20.0, 7.50, 7.54, 0.5), [])
        self.assertEqual([e[0] for e in p.update(30.0, 7.50, 7.55, 0.5)], ["lowpower_off"])
        self.assertEqual([e[0] for e in power("sleep").update(0.0, 7.6, 7.6, 0.34)], ["lowpower_on"])

    def test_low_power_belongs_to_its_policies(self):
        for policy in ("current_fw", "mcus_only", "cm5_passes"):
            self.assertEqual(power(policy).update(0.0, 7.10, 7.2, 0.2), [], policy)

    def test_pass_window_margins(self):
        passes = [(1000.0, 1500.0)]
        self.assertTrue(m.in_pass_window(passes, 1000.0 - m.PASS_LEAD_S))
        self.assertFalse(m.in_pass_window(passes, 1000.0 - m.PASS_LEAD_S - 1))
        self.assertTrue(m.in_pass_window(passes, 1500.0 + m.PASS_LAG_S))
        self.assertFalse(m.in_pass_window(passes, 1500.0 + m.PASS_LAG_S + 1))


class Geometry(unittest.TestCase):
    def test_slant_range(self):
        self.assertAlmostEqual(m.slant_range_km(450.0, 90.0), 450.0, places=6)
        self.assertGreater(m.slant_range_km(450.0, 10.0), m.slant_range_km(450.0, 30.0))

    def test_margins_are_the_fitted_ones_at_10_degrees(self):
        rad = CFG["radio"]
        r10 = m.slant_range_km(450.0, rad["uhf_min_elev_deg"])
        uhf, sband = m.margins(10.0, r10, rad["sband_min_gain_dBic"], 450.0, rad)
        self.assertAlmostEqual(uhf, rad["uhf_margin_at_10deg_dB"])
        self.assertAlmostEqual(sband, 0.0)
        self.assertTrue(all(math.isnan(x) for x in m.margins(-5.0, r10, 0.0, 450.0, rad)))

    def test_geodetic_inverts_a_wgs84_position(self):
        a, f = 6378137.0, 1 / 298.257223563
        e2 = f * (2 - f)
        lat, lon, h = math.radians(45.0), math.radians(30.0), 450e3
        n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        got = m.geodetic(((n + h) * math.cos(lat) * math.cos(lon), (n + h) * math.cos(lat) * math.sin(lon),
                          (n * (1 - e2) + h) * math.sin(lat)))
        self.assertAlmostEqual(got[0], 45.0, places=9)
        self.assertAlmostEqual(got[1], 30.0, places=9)
        self.assertAlmostEqual(got[2], 450e3, places=3)

    def test_sun_synchronous_inclination(self):
        self.assertAlmostEqual(m.sso_inclination(450.0), 97.214, places=3)

    def test_patch_gain_is_bilinear_and_wraps_in_phi(self):
        rows = ["theta_deg,phi_deg,gain_co_dbic"]
        for theta in (0.0, 10.0):
            for phi in (0.0, 120.0, 240.0):
                rows.append("%s,%s,%s" % (theta, phi, theta + phi / 120.0))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sphere.csv"
            path.write_text("\n".join(rows) + "\n")
            tab = m.load_patch(path)
        self.assertEqual(m.patch_gain(tab, 0.0, 0.0), 0.0)
        self.assertAlmostEqual(m.patch_gain(tab, 5.0, 60.0), 5.5)
        self.assertAlmostEqual(m.patch_gain(tab, 10.0, 300.0), 11.0)
        self.assertAlmostEqual(m.patch_gain(tab, 30.0, -60.0), m.patch_gain(tab, 10.0, 300.0))


def thermal(**cm5_path):
    th = copy.deepcopy(CFG["thermal"])
    th["cm5_path"].update(cm5_path)
    return th


class Thermal(unittest.TestCase):
    TH = CFG["thermal"]
    DIMS = CFG["body"]["dims_m"]
    UNIFORM = m.face_optics(CFG["thermal"], "uniform", CFG["body"]["dims_m"])

    def area(self):
        return sum(m.face_areas(self.DIMS).values())

    def emits(self, optics):
        return m.SIGMA * sum(a * eps for a, _, eps in optics.values())

    def test_the_sun_on_one_face_adds_its_flux(self):
        for finish in self.TH["finishes"]:
            optics = m.face_optics(self.TH, finish, self.DIMS)
            sunlit = m.absorbed_W((1.0, 0.0, 0.0), 1.0, -1.0, optics, self.TH)
            shadowed = m.absorbed_W((1.0, 0.0, 0.0), 0.0, -1.0, optics, self.TH)
            area, alpha, _ = optics["+X"]
            self.assertAlmostEqual(sunlit - shadowed, alpha * m.SOLAR * area, msg=finish)

    def test_the_uniform_finish_gives_the_single_surface_formulas(self):
        th, area, s = self.TH, self.area(), self.TH["surfaces"]["uniform"]
        dx, dy, dz = self.DIMS
        projected = dy * dz * 0.6 + dx * dz * 0.8
        old = (s["alpha"] * m.SOLAR * 0.7 * projected + s["alpha"] * m.SOLAR * th["albedo"] * th["view_factor_earth"]
               * area * 0.5 + s["epsilon"] * th["earth_ir_W_m2"] * th["view_factor_earth"] * area)
        self.assertAlmostEqual(m.absorbed_W((0.6, -0.8, 0.0), 0.7, 0.5, self.UNIFORM, th), old, places=12)
        self.assertAlmostEqual(self.emits(self.UNIFORM), s["epsilon"] * m.SIGMA * area, places=18)

    def test_albedo_has_the_form_of_the_earth_infrared(self):
        th = self.TH
        for finish in th["finishes"]:
            optics = m.face_optics(th, finish, self.DIMS)
            q_ir = m.absorbed_W((1.0, 0.0, 0.0), 0.0, -1.0, optics, th)
            q_alb = m.absorbed_W((1.0, 0.0, 0.0), 0.0, 1.0, optics, th) - q_ir
            self.assertAlmostEqual(q_alb / q_ir, sum(a * al for a, al, _ in optics.values()) * m.SOLAR * th["albedo"]
                                   / (sum(a * e for a, _, e in optics.values()) * th["earth_ir_W_m2"]), msg=finish)

    def test_the_step_keeps_the_energy_balance(self):
        th, dt = self.TH, 10.0
        c_b = th["battery_heat_capacity_J_K"]
        optics = m.face_optics(th, "as_built", self.DIMS)
        t_s, t_b, t_c = m.thermal_step((260.0, 275.0, 290.0), 25.0, 0.4, 2.0, optics, th, dt, 2.8)
        stored = (th["heat_capacity_J_K"] - c_b) * (t_s - 260.0) + c_b * (t_b - 275.0)
        self.assertAlmostEqual(stored, (25.0 + 0.4 - self.emits(optics) * 260.0 ** 4) * dt, places=9)
        self.assertTrue(math.isnan(t_c))

    def test_the_pack_follows_the_structure_and_the_heater(self):
        th = self.TH
        q_out = self.emits(self.UNIFORM) * 270.0 ** 4
        self.assertEqual(m.thermal_step((270.0, 270.0, 270.0), q_out, 0.0, 0.0, self.UNIFORM, th, 10.0)[1], 270.0)
        self.assertLess(m.thermal_step((270.0, 280.0, 270.0), q_out, 0.0, 0.0, self.UNIFORM, th, 10.0)[1], 280.0)
        warmed = m.thermal_step((270.0, 280.0, 270.0), q_out, 0.0, 2.0, self.UNIFORM, th, 10.0)[1]
        gain = (2.0 - th["battery_coupling_W_K"] * 10.0) / th["battery_heat_capacity_J_K"] * 10.0
        self.assertAlmostEqual(warmed - 280.0, gain)

    def test_plan_a_keeps_the_energy_of_the_three_nodes(self):
        th = thermal(to_pack_W_K=5.0)
        dark = {face: (a, al, 0.0) for face, (a, al, _) in self.UNIFORM.items()}
        c_b, c_c = th["battery_heat_capacity_J_K"], th["cm5_path"]["heat_capacity_J_K"]
        t_s, t_b, t_c = m.thermal_step((260.0, 275.0, 300.0), 25.0, 3.0, 2.0, dark, th, 10.0, 2.8)
        stored = ((th["heat_capacity_J_K"] - c_b - c_c) * (t_s - 260.0) + c_b * (t_b - 275.0)
                  + c_c * (t_c - 300.0))
        self.assertAlmostEqual(stored, (25.0 + 3.0) * 10.0, places=9)
        self.assertLess(t_c, 300.0)
        self.assertGreater(t_b, 275.0)

    def test_plan_a_reaches_the_steady_state_of_its_conductances(self):
        g_cb, g_cs, p = 0.3, 0.1, 2.0
        th = thermal(to_pack_W_K=g_cb, to_structure_W_K=g_cs)
        th["heat_capacity_J_K"] = 1e12
        g_sb = th["battery_coupling_W_K"]
        dark = {face: (a, al, 0.0) for face, (a, al, _) in self.UNIFORM.items()}
        temps = (260.0, 260.0, 260.0)
        for _ in range(30000):
            temps = m.thermal_step(temps, 0.0, p, 0.0, dark, th, 10.0, p)
        rise = p / (g_sb + g_cs * (g_sb + g_cb) / g_cb)
        self.assertAlmostEqual(temps[1] - temps[0], rise, places=6)
        self.assertAlmostEqual(temps[2] - temps[0], rise * (g_sb + g_cb) / g_cb, places=6)

    def test_a_stiff_plan_a_path_stays_stable(self):
        th = thermal(to_pack_W_K=50.0)
        coarse = fine = (260.0, 260.0, 300.0)
        for _ in range(100):
            coarse = m.thermal_step(coarse, 0.0, 0.0, 0.0, self.UNIFORM, th, 10.0, 0.0)
        for _ in range(2000):
            fine = m.thermal_step(fine, 0.0, 0.0, 0.0, self.UNIFORM, th, 0.5, 0.0)
        for a, b in zip(coarse, fine):
            self.assertAlmostEqual(a, b, delta=0.01)
        self.assertLess(coarse[2] - coarse[1], 0.1)


def split(**heatsink):
    th = copy.deepcopy(CFG["thermal"])
    th["heatsink"].update(enabled=True, **heatsink)
    return th


def settle(th, p, steps=20000):
    th["heat_capacity_J_K"] = 1e12
    temps, dark = (260.0,) * 5, SplitHeatsink.DARK
    for _ in range(steps):
        temps, t_x, flows = m.split_heatsink_step(temps, 0.0, p, 0.0, dark, th, 10.0, p)
    return temps, t_x, flows


class SplitHeatsink(unittest.TestCase):
    DARK = {face: (a, al, 0.0) for face, (a, al, _) in
            m.face_optics(CFG["thermal"], "uniform", CFG["body"]["dims_m"]).items()}

    def test_it_stays_off_unless_a_run_turns_it_on(self):
        self.assertIs(CFG["thermal"]["heatsink"]["enabled"], False)

    def test_the_step_keeps_the_energy_of_the_five_nodes(self):
        th = split()
        hs, c_b = th["heatsink"], th["battery_heat_capacity_J_K"]
        caps = (th["heat_capacity_J_K"] - c_b - hs["cm5_J_K"] - hs["heatsink_J_K"] - hs["bay_J_K"], c_b, hs["cm5_J_K"],
                hs["heatsink_J_K"], hs["bay_J_K"])
        before = (260.0, 275.0, 300.0, 290.0, 270.0)
        after, _, _ = m.split_heatsink_step(before, 25.0, 3.0, 2.0, self.DARK, th, 10.0, 2.8)
        stored = sum(c * (b - a) for c, a, b in zip(caps, before, after))
        self.assertAlmostEqual(stored, (25.0 + 3.0) * 10.0, places=9)

    def test_the_steady_state_sends_the_cm5_heat_along_its_paths(self):
        th, p = split(joint_W_K=0.5), 2.8
        hs = th["heatsink"]
        (t_s, t_b, t_c, t_h, t_y), t_x, (into_b, into_y, to_s) = settle(th, p)
        self.assertAlmostEqual(into_b, th["battery_coupling_W_K"] * (t_b - t_y), places=6)
        self.assertAlmostEqual(into_b + into_y + to_s, p, places=6)
        self.assertAlmostEqual(to_s, hs["cm5_to_structure_W_K"] * (t_c - t_s), places=6)
        self.assertAlmostEqual(hs["bay_bolts_W_K"] * (t_y - t_s), into_b + into_y, places=6)
        self.assertAlmostEqual(hs["soc_pad_W_K"] * (t_x - t_h) + hs["soc_package_W_K"] * (t_x - t_c),
                               hs["soc_share"] * p, places=6)
        self.assertGreater(t_x, t_h)

    def test_a_stiffer_joint_takes_the_cm5_heat_into_the_bay(self):
        (low, x_low, f_low), (high, x_high, f_high) = (settle(split(joint_W_K=g), 2.8) for g in (0.05, 5.0))
        self.assertGreater(low[1], high[1])
        self.assertGreater(x_low, x_high)
        self.assertLess(f_low[1], f_high[1])
        self.assertGreater(f_low[0], f_high[0])

    def test_the_flows_are_the_means_over_the_substeps(self):
        th = split(joint_W_K=50.0)
        hs = th["heatsink"]
        before = (260.0, 275.0, 300.0, 290.0, 270.0)
        after, _, (into_b, into_y, to_s) = m.split_heatsink_step(before, 0.0, 0.0, 0.0, self.DARK, th, 10.0, 2.8)
        stored = hs["cm5_J_K"] * (after[2] - before[2]) + hs["heatsink_J_K"] * (after[3] - before[3])
        self.assertAlmostEqual(stored, (2.8 - into_b - into_y - to_s) * 10.0, places=9)

    def test_the_structure_radiates_from_its_own_temperature(self):
        th = split(joint_W_K=1.0)
        uniform = m.face_optics(CFG["thermal"], "uniform", CFG["body"]["dims_m"])
        hs, c_b = th["heatsink"], th["battery_heat_capacity_J_K"]
        caps = (th["heat_capacity_J_K"] - c_b - hs["cm5_J_K"] - hs["heatsink_J_K"] - hs["bay_J_K"], c_b, hs["cm5_J_K"],
                hs["heatsink_J_K"], hs["bay_J_K"])
        before = (260.0, 275.0, 300.0, 290.0, 270.0)
        after, _, _ = m.split_heatsink_step(before, 25.0, 3.0, 2.0, uniform, th, 10.0, 2.8)
        stored = sum(c * (b - a) for c, a, b in zip(caps, before, after))
        radiated = m.SIGMA * sum(a * e for a, _, e in uniform.values()) * 260.0 ** 4
        self.assertAlmostEqual(stored, (25.0 + 3.0 - radiated) * 10.0, places=6)

    def test_a_stiff_joint_stays_stable_in_10_s_steps(self):
        th = split(joint_W_K=50.0)
        coarse = fine = (260.0, 270.0, 300.0, 290.0, 265.0)
        for _ in range(100):
            coarse = m.split_heatsink_step(coarse, 0.0, 0.0, 0.0, self.DARK, th, 10.0)[0]
        for _ in range(2000):
            fine = m.split_heatsink_step(fine, 0.0, 0.0, 0.0, self.DARK, th, 0.5)[0]
        for a, b in zip(coarse, fine):
            self.assertAlmostEqual(a, b, delta=0.05)


class Finishes(unittest.TestCase):
    TH = CFG["thermal"]
    DIMS = CFG["body"]["dims_m"]

    def test_every_finish_covers_each_face_once(self):
        areas = m.face_areas(self.DIMS)
        for finish in self.TH["finishes"]:
            optics = m.face_optics(self.TH, finish, self.DIMS)
            self.assertEqual(set(optics), set(m.FACES), finish)
            for face, (area, alpha, eps) in optics.items():
                self.assertAlmostEqual(area, areas[face], places=12, msg=(finish, face))
                self.assertTrue(0.0 < alpha <= 1.0 and 0.0 < eps <= 1.0, (finish, face))

    def test_the_built_long_faces_carry_the_v1_cells_between_the_rails(self):
        faces = self.TH["finishes"]["as_built"]["faces"]
        rails = 2 * 0.0085 * self.DIMS[2]
        for face, area in CFG["panels"]["v1"]["area_m2"].items():
            self.assertEqual(faces[face]["cells"], area, face)
            self.assertAlmostEqual(faces[face]["anodize_black_iii"], rails, places=12)

    def test_a_swap_changes_only_its_surface(self):
        built = m.face_optics(self.TH, "as_built", self.DIMS)
        black = m.face_optics(self.TH, "black_mask", self.DIMS)
        enig = m.face_optics(self.TH, "enig", self.DIMS)
        for face in ("+Z", "-Z"):
            self.assertEqual(black[face], built[face])
            self.assertEqual(enig[face], built[face])
        self.assertGreater(black["+X"][1], built["+X"][1])
        self.assertLess(enig["+X"][2], built["+X"][2])
        self.assertLess(m.face_optics(self.TH, "enig_alodine_z", self.DIMS)["+Z"][2], built["+Z"][2])


class Payload(unittest.TestCase):
    def test_the_task_window_repeats_every_orbit(self):
        period = m.orbit_period_s(450.0)
        self.assertAlmostEqual(period, 5615.19, places=2)
        self.assertTrue(m.in_task(0.0, period, 0.25))
        self.assertFalse(m.in_task(0.25 * period, period, 0.25))
        self.assertTrue(m.in_task(3 * period + 10.0, period, 0.25))
        self.assertFalse(m.in_task(0.0, period, 0.0))

    def test_a_task_powers_the_cm5_outside_the_passes(self):
        for policy in m.PASS_POLICIES:
            self.assertEqual(power(policy).loads(0.0, -30.0, False, task=True)[0]["cm5"], 1, policy)
        self.assertEqual(power("low_power", lowpower=True).loads(0.0, -30.0, False, task=True)[0]["cm5"], 0)
        self.assertEqual(power("mcus_only").loads(0.0, -30.0, False, task=True)[0]["cm5"], 0)
        self.assertEqual(power("cm5_passes", uvlo=True).loads(0.0, -30.0, False, task=True)[0]["cm5"], 0)

    def test_overrides_set_a_value_that_exists(self):
        cfg = m.apply_overrides(copy.deepcopy(CFG), ["thermal.cm5_path.to_pack_W_K=0.3", "loads_W.cm5_on=6.7",
                                                      "thermal.finish=enig"])
        self.assertEqual((cfg["thermal"]["cm5_path"]["to_pack_W_K"], cfg["loads_W"]["cm5_on"]), (0.3, 6.7))
        self.assertEqual(cfg["thermal"]["finish"], "enig")
        with self.assertRaises(KeyError):
            m.apply_overrides(copy.deepcopy(CFG), ["thermal.cm5_path.to_pack=0.3"])


class Charging(unittest.TestCase):
    TS = CFG["charger"]

    def test_the_charger_suspends_out_of_the_window_with_hysteresis(self):
        ts, c = self.TS, m.Charger(CFG)
        self.assertIsNone(c.update(ts["cold_suspend_C"]))
        self.assertEqual(c.update(ts["cold_suspend_C"] - 0.01), "charge_suspend")
        self.assertIsNone(c.update(ts["cold_resume_C"] - 0.01))
        self.assertTrue(c.suspended)
        self.assertEqual(c.update(ts["cold_resume_C"]), "charge_resume")
        self.assertIsNone(c.update(ts["hot_suspend_C"]))
        self.assertEqual(c.update(ts["hot_suspend_C"] + 0.01), "charge_suspend")
        self.assertIsNone(c.update(ts["hot_resume_C"] + 0.01))
        self.assertEqual(c.update(ts["hot_resume_C"]), "charge_resume")

    def test_the_charger_tells_a_hot_suspension_from_a_cold_one(self):
        ts, c = self.TS, m.Charger(CFG)
        c.update(ts["hot_suspend_C"] + 0.01)
        self.assertTrue(c.suspended and c.hot)
        c.update(ts["hot_resume_C"])
        self.assertFalse(c.suspended or c.hot)
        c.update(ts["cold_suspend_C"] - 0.01)
        self.assertTrue(c.suspended)
        self.assertFalse(c.hot)

    def test_the_heater_follows_its_thermostat_and_needs_the_eps(self):
        hc = CFG["thermal"]["heater"]
        h = m.Heater(CFG, True)
        self.assertTrue(h.update(hc["on_C"] - 0.1, True))
        self.assertTrue(h.update(hc["off_C"], True))
        self.assertFalse(h.update(hc["off_C"] + 0.1, True))
        self.assertFalse(h.update(hc["on_C"], True))
        self.assertFalse(h.update(hc["on_C"] - 0.1, False))
        self.assertFalse(m.Heater(CFG, False).update(hc["on_C"] - 10.0, True))

    def test_the_heater_is_a_load_off_in_uvlo(self):
        on, loads = power("cm5_passes").loads(0.0, -30.0, False, True)
        self.assertEqual((on["heater"], loads["heater"]), (1, CFG["thermal"]["heater"]["power_W"]))
        self.assertEqual(power("cm5_passes").loads(0.0, -30.0, False)[1]["heater"], 0.0)
        self.assertEqual(power("cm5_passes", uvlo=True).loads(0.0, -30.0, False, True)[1]["heater"], 0.0)

    def test_panel_power_is_the_basilisk_formula(self):
        normals, area = CFG["panels"]["faces_B"], CFG["panels"]["v1"]["area_m2"]
        got = m.panel_power((0.6, -0.8, 0.0), 1.0, m.AU_M, area, normals, 0.135)
        self.assertAlmostEqual(got["+X"], m.SOLAR * area["+X"] * 0.135 * 0.6)
        self.assertAlmostEqual(got["-Y"], m.SOLAR * area["-Y"] * 0.135 * 0.8)
        self.assertEqual((got["-X"], got["+Y"]), (0.0, 0.0))
        half = m.panel_power((0.6, -0.8, 0.0), 0.5, 2 * m.AU_M, area, normals, 0.135)
        self.assertAlmostEqual(half["+X"], got["+X"] / 8)


class DataSheet(unittest.TestCase):
    def test_every_panel_set_has_an_area_for_each_face(self):
        faces = set(CFG["panels"]["faces_B"])
        for name in ("v1", "full"):
            self.assertEqual(set(CFG["panels"][name]["area_m2"]), faces, name)

    def test_the_hatch_on_xm_leaves_six_v1_cells_of_eight(self):
        area = CFG["panels"]["v1"]["area_m2"]
        self.assertEqual({area[k] for k in ("+X", "+Y", "-Y")}, {0.01288})
        self.assertAlmostEqual(area["-X"], area["+X"] * 6 / 8, places=12)

    def test_every_value_the_model_reads_is_there(self):
        for key in ("fw_bat_uv_mV", "uvlo_off_V", "uvlo_on_V", "rf_inhibit_s"):
            self.assertIn(key, CFG["thresholds"])
        for key in ("eps_base", "mcu1_radio_rx", "mcu2"):
            self.assertIn(key, CFG["loads_sleep_W"])
        self.assertEqual(len(BAT["ocv_soc"]), len(BAT["ocv_cell_V"]))
        self.assertEqual(BAT["ocv_soc"], sorted(BAT["ocv_soc"]))
        self.assertLess(CFG["thresholds"]["uvlo_off_V"], m.LP_ENTER_V)
        self.assertLess(m.LP_ENTER_V, m.LP_EXIT_V)
        self.assertLess(m.LP_EXIT_V, CFG["thresholds"]["uvlo_on_V"])
        ts, hc = CFG["charger"], CFG["thermal"]["heater"]
        self.assertLess(ts["cold_suspend_C"], ts["cold_resume_C"])
        self.assertLess(ts["cold_resume_C"], ts["hot_resume_C"])
        self.assertLess(ts["hot_resume_C"], ts["hot_suspend_C"])
        self.assertLessEqual(ts["cold_resume_C"], hc["on_C"])
        self.assertLess(hc["on_C"], hc["off_C"])
        th = CFG["thermal"]
        self.assertIn(th["finish"], th["finishes"])
        for spec in th["finishes"].values():
            names = set(spec.get("swap", {}).values()) | ({spec["all"]} if "all" in spec else set())
            for faces in spec.get("faces", {}).values():
                names |= set(faces)
            self.assertLessEqual(names, set(th["surfaces"]))
        for key in ("to_pack_W_K", "to_structure_W_K", "heat_capacity_J_K"):
            self.assertIn(key, th["cm5_path"])


if __name__ == "__main__":
    unittest.main()
