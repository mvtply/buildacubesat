#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The 1U article of the February 2027 TVAC (BAC-TVAC-TN01) in the chamber: C1 and C2, each from 20 degC through S1 to
stabilisation, S2 for 120 min and the S1 recovery, then the extra steps of C2 (the cold point and the hot steps), and
the prediction of TC03, TC04, TC07, TC05 - TC06 and TC13 with the range the unknown interfaces of tvac.json give.
Standard library only.

Usage: tvac.py [--samples N] [--out FILE] [--series DIR] [--set NAME=VALUE ...] [--boundary C]
--set fixes a link (W/K or m2) or a factor of tvac.json for every run, like cu_bay=0.3 for a thin insulator at that
joint or shroud_finish=1 for a black shroud. --boundary puts the plate and the shroud of runs 1 to 4 at C degC, with the
article starting there. --samples 0 gives the nominal run alone, without the sensitivity.
"""

import argparse
import csv
import hashlib
import json
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from network import SIGMA, Network  # noqa: E402

HERE = Path(__file__).resolve().parent
ZERO_C = 273.15
CONFIGS = ("C1", "C2")
STATES = ("S1", "S2", "S1 recovery")
UNITS = {"conductive": "W_K", "radiative": "m2"}
TAU_MAX_S = 2e5
SENSITIVE = ("X/TC03_drop_C", "Y/TC07_C2_S2_C", "C1/S2/TC04", "C2/S2/TC05-TC06", "C2/S2/heat_sink_W",
             "C2/steady S2/boundary_at_TC03_80_C")


def load(path=HERE / "tvac.json"):
    with open(path, encoding="utf-8") as stream:
        return json.load(stream)


def fingerprint(cfg):
    """sha256 of tvac.json as data, the same whatever its line endings and layout."""
    return hashlib.sha256(json.dumps(cfg, sort_keys=True).encode("utf-8")).hexdigest()


def applies(item, config):
    return config in item.get("configs", CONFIGS)


def unknowns(cfg):
    """Links and factors given as a range, in a fixed order."""
    links = [name for kind, unit in UNITS.items() for name, link in cfg[kind].items() if isinstance(link[unit], dict)]
    factors = [name for name, factor in cfg.get("factors", {}).items() if isinstance(factor["scale"], dict)]
    return sorted(links + factors)


def value(spec, draw):
    """A fixed value, or the point `draw` (0 to 1) of a range on a log scale."""
    if not isinstance(spec, dict):
        return float(spec)
    low, high = math.log(spec["low"]), math.log(spec["high"])
    return math.exp(low + draw * (high - low))


def apply_set(cfg, items):
    """tvac.json with the links and factors of `items` (NAME=VALUE) fixed."""
    out = json.loads(json.dumps(cfg))
    for item in items:
        name, number = item.split("=", 1)
        if name in out.get("factors", {}):
            out["factors"][name]["scale"] = float(number)
            continue
        kind = next((k for k in UNITS if name in out[k]), None)
        assert kind, f"no link or factor {name} in tvac.json"
        out[kind][name][UNITS[kind]] = float(number)
    return out


def set_boundary(cfg, celsius):
    """tvac.json with the plate and the shroud of runs 1 to 4 at `celsius`."""
    out = json.loads(json.dumps(cfg))
    for boundary in out["boundaries"].values():
        boundary["C"] = float(celsius)
    return out


def network(cfg, config, draws):
    nodes = {name: node["capacity_J_K"] for name, node in cfg["nodes"].items() if applies(node, config)}
    boundary = {name: b["C"] + ZERO_C for name, b in cfg["boundaries"].items()}
    scale = {}
    for name, factor in cfg.get("factors", {}).items():
        for link in factor["links"]:
            scale[link] = scale.get(link, 1.0) * value(factor["scale"], draws.get(name, 0.5))
    links = {kind: [(*link["between"], value(link[unit], draws.get(name, 0.5)) * scale.get(name, 1.0))
                    for name, link in cfg[kind].items() if applies(link, config)] for kind, unit in UNITS.items()}
    return Network(nodes, boundary, links["conductive"], links["radiative"])


def power(cfg, state, seconds):
    """Load of each node in W, `seconds` into `state`."""
    loads = dict(cfg["loads_W"]["S2" if state == "S2" else "S1"])
    burst = cfg["loads_W"]["burst"]
    if state == burst["state"] and burst["start_s"] <= seconds < burst["start_s"] + burst["duration_s"]:
        loads[burst["node"]] = loads.get(burst["node"], 0.0) + burst["W"]
    return loads


def stable(rows, i, cfg, config):
    """Whether the stabilisation criteria of tvac.json for `config` hold at row i."""
    stab = cfg["stabilisation"]
    back = round(stab["window_s"] / cfg["profile"]["step_s"])
    if i < back:
        return False
    now, then = rows[i][2], rows[i - back][2]
    moved = [abs(max(now[n] for n in stab["hottest"]) - max(then[n] for n in stab["hottest"]))]
    if config in stab["bay_configs"]:
        moved.append(abs(now[stab["bay"]] - then[stab["bay"]]))
    return max(moved) < stab["limit_C"]


def run(cfg, config, draws):
    """The network and every row (time in s, state, node temperatures in degC) of one configuration, the first row
    being the article unpowered at the boundary temperature."""
    net, prof = network(cfg, config, draws), cfg["profile"]
    step = prof["step_s"]
    temps = dict.fromkeys(net.capacity, cfg["boundaries"]["plate"]["C"] + ZERO_C)
    rows = [(0.0, "start", {n: t - ZERO_C for n, t in temps.items()})]
    for state in STATES:
        seconds = 0
        while True:
            temps = net.step(temps, power(cfg, state, seconds), step)
            seconds += step
            rows.append((rows[-1][0] + step, state, {n: t - ZERO_C for n, t in temps.items()}))
            if state == "S1":
                if seconds >= prof["S1_max_s"] or seconds >= prof["min_soak_s"] and stable(rows, len(rows) - 1, cfg, config):
                    break
            elif seconds >= prof["S2_s" if state == "S2" else "recovery_s"]:
                break
    return net, rows


def time_constant(times, temps):
    """tau in s of temps ~ a + b exp(-t / tau), by least squares."""
    def misfit(log_tau):
        e = [math.exp(-t / math.exp(log_tau)) for t in times]
        n, se, see = len(e), sum(e), sum(x * x for x in e)
        sy, sey = sum(temps), sum(x * y for x, y in zip(e, temps))
        det = n * see - se * se
        if det <= 0:
            return math.inf
        b = (n * sey - se * sy) / det
        a = (sy - b * se) / n
        return sum((a + b * x - y) ** 2 for x, y in zip(e, temps))

    grid = [math.log(30) + i * (math.log(TAU_MAX_S) - math.log(30)) / 400 for i in range(401)]
    best = min(range(len(grid)), key=lambda i: misfit(grid[i]))
    lo, hi = grid[max(best - 1, 0)], grid[min(best + 1, len(grid) - 1)]
    ratio = (math.sqrt(5) - 1) / 2
    for _ in range(60):
        a, b = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
        if misfit(a) < misfit(b):
            hi = b
        else:
            lo = a
    return math.exp((lo + hi) / 2)


def bay_time_constant(times, temps):
    """time_constant, or NaN when tau comes out longer than the record it is fitted on."""
    tau = time_constant(times, temps)
    return tau if tau <= times[-1] - times[0] else math.nan


def summary(cfg, config, net, rows):
    """The predicted values of one run, flat: 'C2/S2/TC07' and the like, in degC, min, W/K or W."""
    prof, step = cfg["profile"], cfg["profile"]["step_s"]
    sensors = {node["sensor"]: name for name, node in cfg["nodes"].items()
               if node.get("sensor") and applies(node, config)}
    out = {}
    for state in STATES:
        index = [i for i, r in enumerate(rows) if r[1] == state]
        last = [rows[i] for i in index if rows[i][0] > rows[index[-1]][0] - prof["average_s"]]
        for tc, node in sensors.items():
            out[f"{config}/{state}/{tc}"] = statistics.fmean(r[2][node] for r in last)
        if "TC05" in sensors:
            out[f"{config}/{state}/TC05-TC06"] = out[f"{config}/{state}/TC05"] - out[f"{config}/{state}/TC06"]
        out[f"{config}/{state}/minutes"] = len(index) * step / 60
    s2 = [i for i, r in enumerate(rows) if r[1] == "S2"]
    began = rows[s2[0] - 1][0]
    settle = next((rows[i][0] - began for i in s2
                   if rows[i][0] - began >= prof["min_soak_s"] and stable(rows, i, cfg, config)), None)
    out[f"{config}/S2/stable_after_min"] = settle / 60 if settle is not None else math.nan
    stab = cfg["stabilisation"]
    back, bay = round(stab["window_s"] / step), stab["bay"]
    drift = rows[s2[-1]][2][bay] - rows[s2[-1] - back][2][bay]
    out[f"{config}/S2/{cfg['nodes'][bay]['sensor']}_change_last_{stab['window_s'] // 60}_min_C"] = drift
    end_s2 = {n: t + ZERO_C for n, t in rows[s2[-1]][2].items()}
    end_s2.update(net.boundary)
    out[f"{config}/S2/to_plate_W"] = sum(net.flow(end_s2, n, "plate") for n in net.capacity)
    out[f"{config}/S2/to_shroud_W"] = sum(net.flow(end_s2, n, "shroud") for n in net.capacity)
    if "hs_upper" in net.capacity:
        out[f"{config}/S2/heat_sink_W"] = net.flow(end_s2, "hs_lower", "hs_upper")
        out[f"{config}/S2/into_dummies_W"] = net.flow(end_s2, "hs_upper", "dummies")
        out[f"{config}/S2/into_bay_W"] = net.flow(end_s2, "hs_upper", "bay")
    c_dummies = cfg["prediction"]["dummy_capacity_J_K"]
    recovery = [r for r in rows if r[1] == "S1 recovery"]
    t07 = [r[2]["dummies"] for r in recovery]
    peak = max(range(len(t07)), key=t07.__getitem__)
    out[f"{config}/S1 recovery/TC07_change_C"] = t07[-1] - rows[s2[-1]][2]["dummies"]
    out[f"{config}/S1 recovery/TC07_peak_min"] = (peak + 1) * step / 60
    tail = recovery[peak:]
    tau = math.nan
    if len(tail) * step >= cfg["prediction"]["fit_min_s"]:
        tau = bay_time_constant([r[0] - tail[0][0] for r in tail], [r[2]["dummies"] for r in tail])
    out[f"{config}/S1 recovery/tau_TC07_min"] = tau / 60
    out[f"{config}/S1 recovery/G_from_tau_W_K"] = c_dummies / tau
    def coupling(ends):
        return sum(g for a, b, g in net.conductive if "dummies" in (a, b) and {a, b} <= ends) + sum(
            4 * SIGMA * f * end_s2["dummies"] ** 3 for a, b, f in net.radiative if "dummies" in (a, b) and {a, b} <= ends)
    out[f"{config}/S1 recovery/G_dummies_model_W_K"] = coupling(set(net.capacity) | set(net.boundary))
    g_bay = coupling({"dummies", "bay"})
    out[f"{config}/S1 recovery/G_dummies_bay_model_W_K"] = g_bay
    if config == "C1":
        steps = [r for r in rows if r[1] in ("S2", "S1 recovery")]
        num = den = 0.0
        for before, after in zip(steps, steps[1:]):
            drive = sum(r[2]["frame_mid"] - r[2]["dummies"] for r in (before, after)) / 2
            num += c_dummies * (after[2]["dummies"] - before[2]["dummies"]) / step * drive
            den += drive * drive
        out["C1/S1 recovery/G_driven_by_TC12_W_K"] = num / den
        out["C1/S1 recovery/G_driven_over_bay_model"] = num / den / g_bay
        out["C1/S2/cm5_into_dummies_W"] = sum(net.flow(end_s2, n, "dummies") for n in ("cm5_module", "cm5_board"))
        out["C1/S2/bay_into_dummies_W"] = net.flow(end_s2, "bay", "dummies")
    return out


def soak(cfg, config, net, temps, rows, label, state, boundary_c, stop=None):
    """One step of `steps`: plate and shroud to `boundary_c`, the loads of `state` without the burst, soaked as S1 is,
    to the stabilisation criteria after min_soak_s and at most S1_max_s. With `stop` (sensor: degC) the step ends
    when a sensor reaches its value, as the abort would end it. Returns the temperatures in K and the sensor that ended
    the step, or None."""
    prof, sensors = cfg["profile"], sensor_nodes(cfg, config)
    net.boundary = dict.fromkeys(net.boundary, boundary_c + ZERO_C)
    loads, seconds = cfg["loads_W"][state], 0
    while True:
        temps = net.step(temps, loads, prof["step_s"])
        seconds += prof["step_s"]
        rows.append((rows[-1][0] + prof["step_s"], label, {n: t - ZERO_C for n, t in temps.items()}))
        for tc, limit in (stop or {}).items():
            if rows[-1][2][sensors[tc]] >= limit:
                return temps, tc
        if seconds >= prof["S1_max_s"] or seconds >= prof["min_soak_s"] and stable(rows, len(rows) - 1, cfg, config):
            return temps, None


def sensor_nodes(cfg, config):
    """Each sensor of `config` and the node it sits on."""
    return {node["sensor"]: name for name, node in cfg["nodes"].items() if node.get("sensor") and applies(node, config)}


def step_values(cfg, config, rows, label, stopped, stop=None):
    """The values of one step: each sensor over its last average_s, TC05 - TC06, its minutes, the minutes to the
    stabilisation criteria (NaN when not met) and, for each sensor of `stop`, whether it ended the step (1) or not (0)."""
    prof, sensors = cfg["profile"], sensor_nodes(cfg, config)
    index = [i for i, r in enumerate(rows) if r[1] == label]
    last = [rows[i] for i in index if rows[i][0] > rows[index[-1]][0] - prof["average_s"]]
    out = {f"{label}/{tc}": statistics.fmean(r[2][node] for r in last) for tc, node in sensors.items()}
    if "TC05" in sensors:
        out[f"{label}/TC05-TC06"] = out[f"{label}/TC05"] - out[f"{label}/TC06"]
    minutes = len(index) * prof["step_s"] / 60
    out[f"{label}/minutes"] = minutes
    met = not stopped and (minutes * 60 < prof["S1_max_s"] or stable(rows, index[-1], cfg, config))
    out[f"{label}/stable_after_min"] = minutes if met else math.nan
    for tc in stop or {}:
        out[f"{label}/stopped_by_{tc}"] = 1.0 if stopped == tc else 0.0
    return out


def steady_crossing(net, loads, node, limit_c, guess=(40.0, 60.0)):
    """Plate and shroud temperature in degC at which `node` settles at `limit_c` under constant `loads`, by the
    secant method on the steady state (the rise above the boundary changes only through radiation)."""
    def excess(boundary_c):
        net.boundary = dict.fromkeys(net.boundary, boundary_c + ZERO_C)
        return net.steady(loads)[node] - ZERO_C - limit_c
    a, b = guess
    fa, fb = excess(a), excess(b)
    for _ in range(50):
        if abs(fb) < 1e-6:
            break
        a, b, fa = b, b - fb * (b - a) / (fb - fa), fb
        fb = excess(b)
    return b


def run_steps(cfg, draws):
    """The extra steps of tvac.json (TN01 Issue 0.9): the cold point and the hot steps, each from the article settled
    unpowered at 20 degC, and the boundary at which each limit would be reached in steady state."""
    steps = cfg["steps"]
    config, start_c = steps["config"], steps["start_C"]
    out = {}
    for name in ("cold", "hot"):
        net = network(cfg, config, draws)
        temps = dict.fromkeys(net.capacity, start_c + ZERO_C)
        rows = [(0.0, "start", {n: start_c for n in net.capacity})]
        spec = steps[name]
        stopped = None
        for boundary_c in spec["boundary_C"]:
            label = f"{config}/{name} {boundary_c:g}"
            if stopped:
                out.update({f"{label}/{key}": math.nan for key in step_keys(cfg, config, spec.get("stop"))})
                continue
            temps, stopped = soak(cfg, config, net, temps, rows, label, spec["state"], boundary_c, spec.get("stop"))
            out.update(step_values(cfg, config, rows, label, stopped, spec.get("stop")))
    net = network(cfg, config, draws)
    sensors = sensor_nodes(cfg, config)
    for tc, limit in steps["limits"]:
        out[f"{config}/steady {steps['hot']['state']}/boundary_at_{tc}_{limit:g}_C"] = steady_crossing(
            net, cfg["loads_W"][steps["hot"]["state"]], sensors[tc], limit)
    return out


def step_keys(cfg, config, stop=None):
    """The value names of one step, as step_values gives them."""
    keys = list(sensor_nodes(cfg, config))
    if "TC05" in keys:
        keys.append("TC05-TC06")
    return keys + ["minutes", "stable_after_min"] + [f"stopped_by_{tc}" for tc in stop or {}]


def evaluate(cfg, draws):
    """The predicted values of C1 and C2 on the same draws, with X and Y of Table 9-1, and the extra steps."""
    result = {}
    for config in CONFIGS:
        result.update(summary(cfg, config, *run(cfg, config, draws)))
    result["X/TC03_drop_C"] = result["C1/S2/TC03"] - result["C2/S2/TC03"]
    result["Y/TC07_C2_S2_C"] = result["C2/S2/TC07"]
    if "steps" in cfg:
        result.update(run_steps(cfg, draws))
    return result


def predict(cfg, samples, seed):
    """The nominal run and `samples` runs with every unknown drawn."""
    names, rng = unknowns(cfg), random.Random(seed)
    runs = [evaluate(cfg, dict.fromkeys(names, 0.5))]
    for _ in range(samples):
        runs.append(evaluate(cfg, {name: rng.random() for name in names}))
    return runs


def sensitivity(cfg, keys=SENSITIVE):
    """Change of each key from the nominal run with one unknown at the low and then the high end of its range."""
    names = unknowns(cfg)
    middle = dict.fromkeys(names, 0.5)
    base = evaluate(cfg, middle)
    out = {}
    for name in names:
        ends = [evaluate(cfg, {**middle, name: end}) for end in (0.0, 1.0)]
        out[name] = {key: [e[key] - base[key] for e in ends] for key in keys}
    return out


def table(runs):
    """Nominal value and 5th, 50th and 95th percentiles of each key over the drawn runs."""
    out = {}
    for key in runs[0]:
        drawn = [r[key] for r in runs[1:] if not math.isnan(r[key])]
        row = {"nominal": None if math.isnan(runs[0][key]) else runs[0][key], "count": len(drawn)}
        if len(drawn) >= 2:
            cuts = statistics.quantiles(drawn, n=20, method="inclusive")
            row.update(p05=cuts[0], p50=statistics.median(drawn), p95=cuts[-1])
        out[key] = row
    return out


def shares(cfg, runs):
    """Share of the drawn runs that meet each threshold of tvac.json."""
    out = {}
    for key, limit in cfg["thresholds"].items():
        drawn = [r[key] for r in runs[1:]]
        ok = [v >= limit["at_least"] if "at_least" in limit else v <= limit["at_most"] for v in drawn]
        out[key] = {**{k: v for k, v in limit.items() if k != "source"},
                    "share_met": sum(ok) / len(ok) if ok else None}
    return out


def series(cfg, directory):
    """The nominal rows of C1 and C2 as CSV, one column per sensor, for comparison with the campaign logs."""
    directory.mkdir(parents=True, exist_ok=True)
    for config in CONFIGS:
        net, rows = run(cfg, config, {})
        sensors = {node["sensor"]: name for name, node in cfg["nodes"].items()
                   if node.get("sensor") and applies(node, config)}
        with open(directory / f"tvac-{config}-nominal.csv", "w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["time_s", "state", *sorted(sensors)])
            for t, state, temps in rows:
                writer.writerow([f"{t:.0f}", state, *(f"{temps[sensors[tc]]:.3f}" for tc in sorted(sensors))])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--samples", type=int)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--series", type=Path)
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("--boundary", type=float, metavar="C")
    args = parser.parse_args()
    cfg = apply_set(load(), args.set)
    if args.boundary is not None:
        cfg = set_boundary(cfg, args.boundary)
    pred = cfg["prediction"]
    samples = pred["samples"] if args.samples is None else args.samples
    runs = predict(cfg, samples, pred["seed"])
    result = {"tvac_json": "sim/tvac.json", "tvac_json_sha256": fingerprint(load()), "set": args.set,
              "boundary_C": args.boundary,
              "samples": samples, "seed": pred["seed"],
              "unknowns": unknowns(cfg), "values": table(runs), "thresholds": shares(cfg, runs)}
    if samples:
        result["sensitivity"] = sensitivity(cfg)
    text = json.dumps(result, indent=1, sort_keys=True, allow_nan=False) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    if args.series:
        series(cfg, args.series)


if __name__ == "__main__":
    main()
