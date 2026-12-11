# SPDX-License-Identifier: Apache-2.0
"""Lumped thermal network, standard library only: nodes with a heat capacity, boundaries held at a temperature,
conductive links in W/K and radiative links in m2 (area times exchange factor), stepped with explicit Euler in
substeps short enough for its fastest node."""

import math

SIGMA = 5.670374419e-8
# Radiative links count with their slope at this temperature when the substep is chosen.
T_STEP_K = 400.0


class Network:
    def __init__(self, capacity, boundary, conductive, radiative=()):
        """`capacity` maps each node to its heat capacity in J/K, `boundary` each boundary to its temperature in K,
        `conductive` holds (a, b, W/K) and `radiative` holds (a, b, m2)."""
        self.capacity, self.boundary = dict(capacity), dict(boundary)
        assert not set(self.capacity) & set(self.boundary), "a name is both a node and a boundary"
        assert all(c > 0 for c in self.capacity.values()), self.capacity
        names = set(self.capacity) | set(self.boundary)
        self.conductive, self.radiative = tuple(conductive), tuple(radiative)
        for a, b, value in (*self.conductive, *self.radiative):
            assert a in names and b in names and a != b and value >= 0, (a, b, value)
        slope = dict.fromkeys(self.capacity, 0.0)
        for links, per_unit in ((self.conductive, 1.0), (self.radiative, 4 * SIGMA * T_STEP_K ** 3)):
            for a, b, value in links:
                for name in (a, b):
                    if name in slope:
                        slope[name] += value * per_unit
        self.substep_s = 0.5 * min((self.capacity[n] / s for n, s in slope.items() if s > 0), default=math.inf)

    def flows(self, temps):
        """Heat flowing into each node in W through its links, for temperatures in K of the nodes and boundaries."""
        into = dict.fromkeys(self.capacity, 0.0)
        for a, b, g in self.conductive:
            self._add(into, a, b, g * (temps[b] - temps[a]))
        for a, b, f in self.radiative:
            self._add(into, a, b, SIGMA * f * (temps[b] ** 4 - temps[a] ** 4))
        return into

    def flow(self, temps, a, b):
        """Heat in W going from a to b through the links between them."""
        pair = ((a, b), (b, a))
        q = sum(g * (temps[a] - temps[b]) for x, y, g in self.conductive if (x, y) in pair)
        return q + sum(SIGMA * f * (temps[a] ** 4 - temps[b] ** 4) for x, y, f in self.radiative if (x, y) in pair)

    def step(self, temps, power, dt):
        """Node temperatures in K after dt seconds, with `power` in W released in the nodes it names."""
        assert set(power) <= set(self.capacity), set(power) - set(self.capacity)
        n = max(1, math.ceil(dt / self.substep_s))
        h = dt / n
        t = {**{name: temps[name] for name in self.capacity}, **self.boundary}
        for _ in range(n):
            into = self.flows(t)
            for name, c in self.capacity.items():
                t[name] += (power.get(name, 0.0) + into[name]) / c * h
        return {name: t[name] for name in self.capacity}

    def steady(self, power, tolerance_k=1e-9, start_k=300.0):
        """Steady node temperatures in K for constant `power`, by Gauss-Seidel on the heat balance of each node."""
        t = {**dict.fromkeys(self.capacity, start_k), **self.boundary}
        for _ in range(200000):
            worst = 0.0
            for name in self.capacity:
                g_sum, g_t = 0.0, power.get(name, 0.0)
                for a, b, g in self.conductive:
                    if name in (a, b):
                        other = b if a == name else a
                        g_sum, g_t = g_sum + g, g_t + g * t[other]
                for a, b, f in self.radiative:
                    if name in (a, b):
                        other = b if a == name else a
                        slope = 4 * SIGMA * f * t[name] ** 3
                        g_sum += slope
                        g_t += slope * t[name] - SIGMA * f * (t[name] ** 4 - t[other] ** 4)
                assert g_sum > 0, f"{name} has no link"
                new = g_t / g_sum
                worst = max(worst, abs(new - t[name]))
                t[name] = new
            if worst < tolerance_k:
                return {name: t[name] for name in self.capacity}
        raise RuntimeError("steady state did not converge")

    @staticmethod
    def _add(into, a, b, q):
        if a in into:
            into[a] += q
        if b in into:
            into[b] -= q
