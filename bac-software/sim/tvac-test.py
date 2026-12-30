#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Tests of network.py and of the chamber scenario of tvac.py with tvac.json, standard library only."""

import copy
import json
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import network as nw  # noqa: E402
import tvac  # noqa: E402

CFG = tvac.load()


class NetworkTests(unittest.TestCase):
    def test_one_node_settles_at_power_over_conductance(self):
        net = nw.Network({"a": 50.0}, {"b": 300.0}, [("a", "b", 0.5)])
        self.assertAlmostEqual(net.steady({"a": 2.0})["a"], 304.0, places=6)
        temps = {"a": 300.0}
        for _ in range(500):
            temps = net.step(temps, {"a": 2.0}, 10.0)
        self.assertAlmostEqual(temps["a"], 304.0, places=3)

    def test_a_slow_node_follows_its_exponential_in_10_s_steps(self):
        net = nw.Network({"a": 1000.0}, {"b": 300.0}, [("a", "b", 1.0)])
        temps = {"a": 310.0}
        for _ in range(100):
            temps = net.step(temps, {}, 10.0)
        self.assertAlmostEqual(temps["a"] - 300.0, 10.0 * math.exp(-1.0), delta=0.03)

    def test_internal_links_keep_the_energy(self):
        net = nw.Network({"a": 20.0, "b": 70.0, "c": 5.0}, {"z": 290.0},
                         [("a", "b", 2.0), ("b", "c", 0.7), ("c", "z", 0.3)], [("a", "c", 0.01), ("b", "z", 0.002)])
        start, power = {"a": 330.0, "b": 300.0, "c": 310.0}, {"a": 3.0, "c": 0.5}
        dt = 0.5 * net.substep_s
        end = net.step(start, power, dt)
        stored = sum(net.capacity[n] * (end[n] - start[n]) for n in net.capacity)
        lost = sum(net.flow({**start, "z": 290.0}, n, "z") for n in net.capacity)
        self.assertAlmostEqual(stored, (sum(power.values()) - lost) * dt, places=9)

    def test_a_closed_network_keeps_its_energy_over_many_substeps(self):
        net = nw.Network({"a": 20.0, "b": 70.0, "c": 5.0}, {}, [("a", "b", 2.0), ("b", "c", 0.7)], [("a", "c", 0.01)])
        start = {"a": 330.0, "b": 300.0, "c": 310.0}
        end = net.step(start, {"b": 1.5}, 7.3 * net.substep_s)
        stored = sum(net.capacity[n] * (end[n] - start[n]) for n in net.capacity)
        self.assertAlmostEqual(stored, 1.5 * 7.3 * net.substep_s, places=7)

    def test_the_steady_state_sends_the_power_to_the_boundaries(self):
        net = nw.Network({"a": 10.0, "b": 30.0}, {"y": 280.0, "z": 300.0}, [("a", "b", 0.4), ("b", "z", 0.2)],
                         [("a", "y", 0.003), ("b", "y", 0.002)])
        temps = {**net.steady({"a": 1.5, "b": 0.5}), **net.boundary}
        out = sum(net.flow(temps, n, boundary) for n in net.capacity for boundary in ("y", "z"))
        self.assertAlmostEqual(out, 2.0, places=6)

    def test_flow_changes_sign_with_the_order_and_radiation_needs_a_difference(self):
        net = nw.Network({"a": 1.0, "b": 1.0}, {}, [("a", "b", 0.5)], [("b", "a", 0.01)])
        temps = {"a": 310.0, "b": 300.0}
        self.assertAlmostEqual(net.flow(temps, "a", "b"), -net.flow(temps, "b", "a"))
        self.assertGreater(net.flow(temps, "a", "b"), 5.0)
        self.assertEqual(net.flow({"a": 300.0, "b": 300.0}, "a", "b"), 0.0)

    def test_a_stiff_link_stays_stable_with_a_long_step(self):
        net = nw.Network({"a": 1.0, "b": 100.0}, {"z": 300.0}, [("a", "b", 50.0), ("b", "z", 1.0)])
        temps = {"a": 400.0, "b": 300.0}
        for _ in range(20):
            temps = net.step(temps, {}, 60.0)
        self.assertLess(abs(temps["a"] - 300.0), 1e-3)

    def test_a_link_to_an_unknown_name_is_refused(self):
        with self.assertRaises(AssertionError):
            nw.Network({"a": 1.0}, {"z": 300.0}, [("a", "y", 1.0)])


def zero_loads(cfg):
    out = copy.deepcopy(cfg)
    for state in ("S1", "S2"):
        out["loads_W"][state] = dict.fromkeys(out["loads_W"][state], 0.0)
    out["loads_W"]["burst"]["W"] = 0.0
    return out


class ArticleTests(unittest.TestCase):
    def test_every_link_joins_known_ends_and_has_a_source(self):
        names = set(CFG["nodes"]) | set(CFG["boundaries"])
        for kind, unit in tvac.UNITS.items():
            for name, link in CFG[kind].items():
                with self.subTest(link=name):
                    a, b = link["between"]
                    self.assertTrue({a, b} <= names and a != b)
                    self.assertTrue(link["source"])
                    spec = link[unit]
                    if isinstance(spec, dict):
                        self.assertTrue(0 < spec["low"] < spec["high"])
                    else:
                        self.assertGreater(spec, 0)
                    configs = set(link.get("configs", tvac.CONFIGS))
                    for end in (a, b):
                        if end in CFG["nodes"]:
                            self.assertLessEqual(configs, set(CFG["nodes"][end].get("configs", tvac.CONFIGS)))

    def test_every_node_reaches_a_boundary_in_each_configuration(self):
        for config in tvac.CONFIGS:
            net = tvac.network(CFG, config, {})
            reached, frontier = set(net.boundary), set(net.boundary)
            while frontier:
                frontier = {x for a, b, _ in (*net.conductive, *net.radiative) for x, y in ((a, b), (b, a))
                            if y in frontier and x not in reached}
                reached |= frontier
            with self.subTest(config=config):
                self.assertEqual(set(net.capacity) - reached, set())

    def test_c1_has_no_heat_sink(self):
        net = tvac.network(CFG, "C1", {})
        self.assertFalse({"hs_lower", "hs_upper"} & set(net.capacity))
        self.assertLessEqual({"hs_lower", "hs_upper"}, set(tvac.network(CFG, "C2", {}).capacity))

    def test_the_heat_capacities_follow_the_masses_of_the_plan(self):
        nodes = {name: node["capacity_J_K"] for name, node in CFG["nodes"].items()}
        self.assertAlmostEqual(nodes["hs_lower"] + nodes["hs_upper"], 205.0, delta=1.0)
        self.assertAlmostEqual(nodes["dummies"] + nodes["bay"], 4 * 46.2 * 0.896 + 67.4 * 0.896 + 36.8 * 1.32, delta=0.2)
        frame = nodes["frame_zm"] + nodes["frame_mid"] + nodes["frame_zp"]
        self.assertAlmostEqual(frame, (521.4 - 4 * 46.2 - 67.4 - 36.8) * 0.896, delta=0.2)

    def test_the_rails_conduct_through_the_harmonic_mean_of_their_section(self):
        for name in ("rails_zm_mid", "rails_mid_zp"):
            with self.subTest(link=name):
                self.assertAlmostEqual(CFG["conductive"][name]["W_K"], 4 * 167 * 87.8e-6 / 0.03783, delta=0.005)
                self.assertFalse(any(name in factor["links"] for factor in CFG["factors"].values()))

    def test_the_rail_ends_follow_the_sections_of_the_cad(self):
        block, pocket = 4 * 167 * 107e-6 / 0.0071, 4 * 167 * 41.6e-6 / 0.01182
        spec = CFG["conductive"]["rail_ends"]["W_K"]
        for end, contact in (("low", 0.35), ("high", 3.5)):
            with self.subTest(end=end):
                self.assertAlmostEqual(spec[end], 1 / (1 / contact + 1 / block + 1 / pocket), delta=0.005)

    def test_only_the_rails_take_the_black_finish(self):
        factor = CFG["factors"]["rail_finish"]
        self.assertEqual(set(factor["links"]), {"frame_zm_shroud", "frame_mid_shroud", "frame_zp_shroud"})
        self.assertAlmostEqual(0.88 * factor["scale"]["low"], 0.78, delta=0.001)
        self.assertEqual(factor["scale"]["high"], 1.0)
        for name in factor["links"]:
            with self.subTest(link=name):
                self.assertAlmostEqual(CFG["radiative"][name]["m2"], 4219e-6 * 0.88, delta=0.00005)
        names = [name for name, link in CFG["radiative"].items() if tvac.applies(link, "C1")]
        low, high = (tvac.network(CFG, "C1", {"rail_finish": end}) for end in (0.0, 1.0))
        for name, (_, _, f_low), (_, _, f_high) in zip(names, low.radiative, high.radiative):
            with self.subTest(link=name):
                self.assertAlmostEqual(f_low / f_high, factor["scale"]["low"] if name in factor["links"] else 1.0)
        self.assertEqual(low.conductive, high.conductive)

    def test_the_clear_parts_take_the_clear_range(self):
        frame = CFG["radiative"]["zp_end_frame_shroud"]["m2"]
        self.assertAlmostEqual(frame["low"], 35e-4 * 0.5, delta=0.00006)
        self.assertAlmostEqual(frame["high"], 35e-4 * 0.8, delta=0.00006)
        board = CFG["radiative"]["cm5_board_end_plate"]["m2"]
        squares = 0.086 ** 2 * 0.69
        self.assertAlmostEqual(board["high"], squares / (1 / 0.9 + 1 / 0.8 - 1), delta=0.0001)
        self.assertLess(board["low"], squares / (1 / 0.9 + 1 / 0.5 - 1))

    def test_the_runs_pass_their_configuration_to_the_criterion(self):
        for config in tvac.CONFIGS:
            seen = []

            def spy(rows, i, cfg, asked, real=tvac.stable):
                seen.append(asked)
                return real(rows, i, cfg, asked)
            with self.subTest(config=config), mock.patch.object(tvac, "stable", spy):
                tvac.summary(CFG, config, *tvac.run(CFG, config, {}))
                self.assertEqual(set(seen), {config})

    def test_the_committed_prediction_belongs_to_this_tvac_json(self):
        pred = json.loads((Path(__file__).resolve().parent / "results" / "tvac-prediction.json").read_text("utf-8"))
        self.assertEqual(pred["tvac_json_sha256"], tvac.fingerprint(CFG))
        self.assertEqual((pred["samples"], pred["seed"], pred["set"]),
                         (CFG["prediction"]["samples"], CFG["prediction"]["seed"], []))
        self.assertEqual(pred["unknowns"], tvac.unknowns(CFG))
        nominal = tvac.evaluate(CFG, dict.fromkeys(tvac.unknowns(CFG), 0.5))
        self.assertEqual(set(pred["values"]), set(nominal))
        for key, value in nominal.items():
            with self.subTest(key=key):
                kept = pred["values"][key]["nominal"]
                if kept is None:
                    self.assertTrue(math.isnan(value))
                else:
                    self.assertAlmostEqual(kept, value, delta=1e-6 * max(1.0, abs(value)))

    def test_the_eps_conducts_only_into_the_bay_and_its_two_cards(self):
        links = {name for name, link in CFG["conductive"].items() if "eps" in link["between"]}
        self.assertEqual(links, {"eps_bay", "card_eps_cm5", "card_mcu_eps"})

    def test_the_loads_add_up_to_those_of_rd20(self):
        loads = json.loads((Path(__file__).resolve().parent / "bac2u.json").read_text(encoding="utf-8"))["loads_W"]
        self.assertIn("sets cm5_on to 6.7 W", loads["source"])
        rest = loads["eps_base"] + loads["mcu1_radio_rx"]
        self.assertAlmostEqual(sum(CFG["loads_W"]["S1"].values()), loads["cm5_on"] + rest, places=9)
        self.assertAlmostEqual(sum(CFG["loads_W"]["S2"].values()), 6.7 + rest, places=9)

    def test_the_burst_heats_the_mcu_carrier_in_s2_only(self):
        self.assertAlmostEqual(tvac.power(CFG, "S2", 1800)["mcu"], 0.53)
        self.assertAlmostEqual(tvac.power(CFG, "S2", 2280)["mcu"], 0.18)
        self.assertAlmostEqual(tvac.power(CFG, "S1 recovery", 1800)["mcu"], 0.18)
        self.assertEqual(tvac.power(CFG, "S1 recovery", 0), CFG["loads_W"]["S1"])

    def test_an_unpowered_article_stays_at_the_boundary(self):
        _, rows = tvac.run(zero_loads(CFG), "C2", {})
        self.assertLess(max(abs(t - 20.0) for _, _, temps in rows for t in temps.values()), 1e-9)

    def test_the_states_last_as_the_profile_says(self):
        _, rows = tvac.run(CFG, "C1", {})
        count = {state: sum(1 for r in rows if r[1] == state) for state in tvac.STATES}
        self.assertGreaterEqual(count["S1"] * 10, CFG["profile"]["min_soak_s"])
        self.assertEqual((count["S2"] * 10, count["S1 recovery"] * 10), (7200, 3600))
        self.assertEqual([r[0] for r in rows], [10.0 * i for i in range(len(rows))])

    def test_the_steady_state_of_s2_sends_the_load_to_the_boundaries(self):
        for config in tvac.CONFIGS:
            net = tvac.network(CFG, config, {})
            temps = {**net.steady(tvac.power(CFG, "S2", 0)), **net.boundary}
            out = sum(net.flow(temps, n, b) for n in net.capacity for b in net.boundary)
            with self.subTest(config=config):
                self.assertAlmostEqual(out, 7.08, places=5)

    def test_the_fit_recovers_the_time_constant_of_an_exponential(self):
        times = [10.0 * i for i in range(1, 361)]
        temps = [25.0 + 8.0 * math.exp(-t / 1500.0) for t in times]
        self.assertAlmostEqual(tvac.time_constant(times, temps), 1500.0, delta=1.0)

    def test_a_time_constant_longer_than_its_record_is_not_fitted(self):
        times = [10.0 * i for i in range(1, 181)]
        for tau, fitted in ((600.0, True), (20000.0, False)):
            with self.subTest(tau=tau):
                found = tvac.bay_time_constant(times, [25.0 + 8.0 * math.exp(-t / tau) for t in times])
                self.assertEqual(not math.isnan(found), fitted)

    def test_the_stabilisation_criterion(self):
        def rows(hot_per_min, bay_per_min=0.0):
            return [(10.0 * i, "S1", {"cm5_board": 40 + hot_per_min * i / 6, "cm5_module": 35.0,
                                      "dummies": 25.0 + bay_per_min * i / 6}) for i in range(70)]
        for config in tvac.CONFIGS:
            with self.subTest(config=config):
                self.assertFalse(tvac.stable(rows(0.06), 69, CFG, config))
                self.assertTrue(tvac.stable(rows(0.04), 69, CFG, config))
                self.assertFalse(tvac.stable(rows(0.0), 59, CFG, config))
        self.assertTrue(tvac.stable(rows(0.0, 0.06), 69, CFG, "C1"))
        self.assertFalse(tvac.stable(rows(0.0, 0.06), 69, CFG, "C2"))

    def test_set_fixes_a_link_or_a_factor_and_refuses_an_unknown_name(self):
        cfg = tvac.apply_set(CFG, ["cu_bay=0.3", "shroud_finish=1"])
        self.assertEqual(cfg["conductive"]["cu_bay"]["W_K"], 0.3)
        self.assertEqual(cfg["factors"]["shroud_finish"]["scale"], 1.0)
        self.assertFalse({"cu_bay", "shroud_finish"} & set(tvac.unknowns(cfg)))
        self.assertLessEqual({"cu_bay", "shroud_finish"}, set(tvac.unknowns(CFG)))
        with self.assertRaises(AssertionError):
            tvac.apply_set(CFG, ["no_such_link=1"])

    def test_a_factor_scales_every_link_it_lists_by_one_draw(self):
        factor = CFG["factors"]["shroud_finish"]
        self.assertTrue(factor["links"] and factor["source"])
        low, high = (tvac.network(CFG, "C2", {"shroud_finish": end}) for end in (0.0, 1.0))
        for (a, b, f_low), (_, _, f_high) in zip(low.radiative, high.radiative):
            listed = any(set(CFG["radiative"][n]["between"]) == {a, b} for n in factor["links"])
            with self.subTest(link=(a, b)):
                ratio = factor["scale"]["low"] / factor["scale"]["high"] if listed else 1.0
                self.assertAlmostEqual(f_low / f_high, ratio)
        self.assertEqual(low.conductive, high.conductive)
        to_shroud = {name for name, link in CFG["radiative"].items() if "shroud" in link["between"]}
        self.assertEqual(to_shroud, set(factor["links"]))

    def test_the_dummies_radiate_no_more_than_their_surface_allows(self):
        for config in tvac.CONFIGS:
            total = sum(f for a, b, f in tvac.network(CFG, config, {}).radiative if "dummies" in (a, b))
            with self.subTest(config=config):
                self.assertLessEqual(total, 0.0149 * 0.09)

    def test_the_summary_takes_the_heat_sink_flow_at_the_end_of_s2(self):
        net, rows = tvac.run(CFG, "C2", {})
        end = [r for r in rows if r[1] == "S2"][-1][2]
        g = next(g for a, b, g in net.conductive if {a, b} == {"hs_lower", "hs_upper"})
        result = tvac.summary(CFG, "C2", net, rows)
        self.assertAlmostEqual(result["C2/S2/heat_sink_W"], g * (end["hs_lower"] - end["hs_upper"]), places=9)
        last = [r[2]["dummies"] for r in rows if r[1] == "S2"][-60:]
        self.assertAlmostEqual(result["C2/S2/TC07"], sum(last) / len(last), places=9)

    def test_c1_and_c2_take_the_same_draws(self):
        seen, real = [], tvac.run

        def spy(cfg, config, draws):
            seen.append((config, dict(draws)))
            return real(cfg, config, draws)
        tvac.run = spy
        try:
            tvac.predict(CFG, 1, 3)
        finally:
            tvac.run = real
        self.assertEqual([config for config, _ in seen], ["C1", "C2", "C1", "C2"])
        self.assertEqual(seen[2][1], seen[3][1])
        self.assertNotEqual(seen[0][1], seen[2][1])

    def test_the_prediction_pairs_c1_and_c2(self):
        runs = tvac.predict(CFG, 2, 7)
        for r in runs:
            self.assertAlmostEqual(r["X/TC03_drop_C"], r["C1/S2/TC03"] - r["C2/S2/TC03"])
            self.assertEqual(r["Y/TC07_C2_S2_C"], r["C2/S2/TC07"])
        table = tvac.table(runs)
        self.assertEqual(table["C2/S2/TC07"]["count"], 2)
        self.assertLessEqual(table["C2/S2/TC07"]["p05"], table["C2/S2/TC07"]["p95"])
        self.assertNotIn("C1/S2/heat_sink_W", table)
        self.assertIn("C2/S2/heat_sink_W", table)

    def test_a_better_copper_to_bay_joint_cools_the_bay_in_c2(self):
        cfg = copy.deepcopy(CFG)
        for kind, unit in tvac.UNITS.items():
            for name, link in cfg[kind].items():
                if name != "cu_bay" and isinstance(link[unit], dict):
                    link[unit] = math.sqrt(link[unit]["low"] * link[unit]["high"])
        for factor in cfg["factors"].values():
            factor["scale"] = math.sqrt(factor["scale"]["low"] * factor["scale"]["high"])
        result = tvac.sensitivity(cfg, ("Y/TC07_C2_S2_C", "C1/S2/TC04"))
        self.assertEqual(list(result), ["cu_bay"])
        y, c1 = result["cu_bay"]["Y/TC07_C2_S2_C"], result["cu_bay"]["C1/S2/TC04"]
        self.assertGreater(y[0], 0.0)
        self.assertLess(y[1], 0.0)
        self.assertEqual(c1, [0.0, 0.0])

    def test_shares_count_the_drawn_runs_that_meet_each_threshold(self):
        nominal = {key: 0.0 for key in CFG["thresholds"]}
        drawn = [{**nominal, "X/TC03_drop_C": x, "Y/TC07_C2_S2_C": y} for x, y in ((12.0, 44.0), (9.0, 46.0))]
        result = tvac.shares(CFG, [nominal, *drawn])
        self.assertEqual(set(result), set(CFG["thresholds"]))
        self.assertEqual((result["X/TC03_drop_C"]["share_met"], result["Y/TC07_C2_S2_C"]["share_met"]), (0.5, 0.5))
        self.assertEqual(result["C1/S2/TC03"]["share_met"], 1.0)
        self.assertIsNone(tvac.shares(CFG, [nominal])["X/TC03_drop_C"]["share_met"])

    def test_the_extra_steps_follow_tn01_issue_0_9(self):
        steps = CFG["steps"]
        self.assertEqual((steps["config"], steps["start_C"]), ("C2", 20.0))
        self.assertEqual((steps["cold"]["boundary_C"], steps["cold"]["state"]), ([0.0], "S1"))
        hot = steps["hot"]["boundary_C"]
        self.assertEqual((hot[:2], steps["hot"]["state"]), ([40.0, 50.0], "S2"))
        self.assertEqual([b - a for a, b in zip(hot[1:], hot[2:])], [5.0] * (len(hot) - 2))
        self.assertEqual(steps["hot"]["stop"], {"TC03": 80.0, "TC13": 95.0})
        self.assertEqual(CFG["nodes"]["eps"]["sensor"], "TC13")

    def test_the_cold_point_cools_down_to_the_rises_of_c2_s1(self):
        result = tvac.evaluate(CFG, {})
        nodes = tvac.sensor_nodes(CFG, "C2")
        net = tvac.network(CFG, "C2", {})

        def rises(boundary):
            net.boundary = dict.fromkeys(net.boundary, boundary + tvac.ZERO_C)
            temps = net.steady(CFG["loads_W"]["S1"])
            return {tc: temps[node] - tvac.ZERO_C - boundary for tc, node in nodes.items()}
        cold, warm = rises(0.0), rises(20.0)
        for tc in ("TC03", "TC04", "TC07", "TC13"):
            with self.subTest(sensor=tc):
                # Radiation alone moves the steady rise, a little more at the colder boundary.
                self.assertTrue(0.0 < cold[tc] - warm[tc] < 1.0)
                # The cold point comes down from 20 degC and S1 up from it, so the criterion meets them on either side.
                self.assertTrue(0.0 < result[f"C2/cold 0/{tc}"] - cold[tc] < 2.0)
                self.assertTrue(0.0 < warm[tc] - (result[f"C2/S1/{tc}"] - 20.0) < 2.0)

    def test_the_hot_steps_stop_where_a_sensor_reaches_its_stop(self):
        result = tvac.evaluate(CFG, {})
        stop = CFG["steps"]["hot"]["stop"]
        labels = [f"C2/hot {b:g}" for b in CFG["steps"]["hot"]["boundary_C"]]

        def stopped(label):
            return [tc for tc in stop if result[f"{label}/stopped_by_{tc}"] == 1.0]
        ended = [label for label in labels if not math.isnan(result[f"{label}/TC03"]) and stopped(label)]
        self.assertEqual(len(ended), 1)
        last = labels.index(ended[0])
        self.assertEqual(len(stopped(ended[0])), 1)
        self.assertTrue(math.isnan(result[f"{ended[0]}/stable_after_min"]))
        for label in labels[:last]:
            with self.subTest(step=label):
                self.assertEqual(stopped(label), [])
                self.assertEqual(result[f"{label}/stable_after_min"], result[f"{label}/minutes"])
                self.assertTrue(all(result[f"{label}/{tc}"] < limit for tc, limit in stop.items()))
        for label in labels[last + 1:]:
            with self.subTest(step=label):
                self.assertTrue(all(math.isnan(result[f"{label}/{key}"])
                                    for key in tvac.step_keys(CFG, "C2", stop)))

    def test_a_stop_ends_the_step_at_the_first_row_over_it(self):
        net = tvac.network(CFG, "C2", {})
        temps = dict.fromkeys(net.capacity, 20.0 + tvac.ZERO_C)
        rows = [(0.0, "start", dict.fromkeys(net.capacity, 20.0))]
        _, stopped = tvac.soak(CFG, "C2", net, temps, rows, "a", "S2", 70.0, {"TC03": 75.0})
        self.assertEqual(stopped, "TC03")
        self.assertGreaterEqual(rows[-1][2]["cm5_board"], 75.0)
        self.assertLess(rows[-2][2]["cm5_board"], 75.0)

    def test_a_step_soaks_until_its_criterion_and_starts_where_the_last_one_ended(self):
        net = tvac.network(CFG, "C2", {})
        temps = dict.fromkeys(net.capacity, 20.0 + tvac.ZERO_C)
        rows = [(0.0, "start", dict.fromkeys(net.capacity, 20.0))]
        temps, stopped = tvac.soak(CFG, "C2", net, temps, rows, "a", "S2", 40.0)
        first = len(rows)
        self.assertIsNone(stopped)
        self.assertTrue(tvac.stable(rows, first - 1, CFG, "C2"))
        self.assertGreaterEqual((first - 1) * 10, CFG["profile"]["min_soak_s"])
        tvac.soak(CFG, "C2", net, temps, rows, "b", "S2", 50.0)
        self.assertLess(abs(rows[first][2]["cm5_board"] - rows[first - 1][2]["cm5_board"]), 0.5)
        self.assertEqual(net.boundary, dict.fromkeys(net.boundary, 50.0 + tvac.ZERO_C))

    def test_the_boundary_at_a_limit_puts_that_sensor_on_it_in_steady_state(self):
        result = tvac.evaluate(CFG, {})
        nodes = tvac.sensor_nodes(CFG, "C2")
        loads = CFG["loads_W"]["S2"]
        for tc, limit in CFG["steps"]["limits"]:
            boundary = result[f"C2/steady S2/boundary_at_{tc}_{limit:g}_C"]
            net = tvac.network(CFG, "C2", {})
            net.boundary = dict.fromkeys(net.boundary, boundary + tvac.ZERO_C)
            with self.subTest(sensor=tc):
                self.assertAlmostEqual(net.steady(loads)[nodes[tc]] - tvac.ZERO_C, limit, places=4)

    def test_boundary_moves_the_plate_the_shroud_and_the_start(self):
        warm = tvac.set_boundary(CFG, 40.0)
        self.assertEqual({b["C"] for b in warm["boundaries"].values()}, {40.0})
        self.assertEqual({b["C"] for b in CFG["boundaries"].values()}, {20.0})
        _, rows = tvac.run(zero_loads(warm), "C1", {})
        self.assertLess(max(abs(t - 40.0) for _, _, temps in rows for t in temps.values()), 1e-9)

    def test_a_value_never_fitted_is_null_in_strict_json(self):
        rows = tvac.table([{"k": math.nan}, {"k": 1.0}, {"k": math.nan}, {"k": 2.0}])
        self.assertEqual((rows["k"]["nominal"], rows["k"]["count"]), (None, 2))
        json.dumps(rows, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
