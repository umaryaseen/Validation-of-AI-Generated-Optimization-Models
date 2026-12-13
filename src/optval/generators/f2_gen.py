"""Seeded, feasible-by-construction instance generators for F2 (D-003 profiles R, P1-P7, plus ``nominal``).

Every instance satisfies the schema of ``optval.families.f2_clsp`` (d >= 0, h >= 0, s >= 0, a > 0, C > 0, I0 >= 0)
and is feasible by construction:
- F2-base: capacities are repaired so that cumulative capacity covers the cumulative net demand in capacity units,
  ``sum_{tau <= t} C_tau >= sum_p a_p max(0, sum_{tau <= t} d_p,tau - I0_p)`` for every t (exact for one shared
  resource without setup times).
- F2-a/b/c: a constructive witness plan (``f2_clsp.witness_plan``) respects the minimum lots, incompatible pairs or
  the setup limit; initial inventories are raised where an item cannot be set up before its first demand, and C_t
  is raised to the witness load where needed. ``f2_clsp.validate_*`` re-checks the certificate.

Profiles (D-003 table):
- ``R``  broad realistic baseline: item demand levels over two decades, per-period noise, occasional zero-demand
         periods, mixed integer/fractional rounding, setup-to-holding ratios giving time-between-orders of about 1-20
         periods, capacity ratio log-uniform 1.05-3.0 of the mean load, I0 = 0 in 60% of items.
- ``P1`` heterogeneous, asymmetric: dispersed a_p, h_p, s_p and demand levels per item (|P| != |T| always holds).
- ``P2`` tight capacity: flat capacity at 1.05-1.20 x the mean load (repairs may add capacity in early periods).
- ``P3`` high setup cost relative to holding (time between orders 20-100 periods, so plans batch), slack capacity.
- ``P4`` concentrated demand: one peak period per item with 40-70% of its demand; flat capacity below the peak load,
         so plans must build ahead (big-M too small, D2).
- ``P5`` non-stationary demand (trend and seasonality), non-zero initial inventory for every item (off-by-one and
         boundary errors, C3).
- ``P6`` F2-b: cost asymmetry inside incompatible pairs (setup cost ratio 5-20, different holding costs); F2-c:
         setup limit binding (S = 1) or non-binding (S = |P|), 50/50. Base data as in R. Not applicable to F2-base
         and F2-a.
- ``P7`` boundary values: zero-demand periods for every item (one item all zero with probability 0.2), zero setup
         cost for one item, zero holding cost for one item, fractional data.
- ``nominal`` benchmark-like data for V1 only: integer demands in multiples of 5 (10-100), unit capacity use,
         h_p in {1, 2, 3}, setup costs in multiples of 10, flat capacity in multiples of 10 at 1.3-1.6 x the mean
         load, I0 = 0 (raised only where a variant's witness needs it).

Seeding: ``numpy.random.default_rng([seed, code])`` with a fixed code per specification.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable

import numpy as np
from hypothesis import strategies as st

from optval.families import f2_clsp
from optval.generators.f1_gen import _round_mode, _round_value

PROFILES: tuple[str, ...] = ("R", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "nominal")
SPEC_CODES: dict[str, int] = {"F2-base": 21, "F2-a": 22, "F2-b": 23, "F2-c": 24}
APPLICABLE_TARGETED: dict[str, tuple[str, ...]] = {
    "F2-base": ("P1", "P2", "P3", "P4", "P5", "P7"),
    "F2-a": ("P1", "P2", "P3", "P4", "P5", "P7"),
    "F2-b": ("P1", "P2", "P3", "P4", "P5", "P6", "P7"),
    "F2-c": ("P1", "P2", "P3", "P4", "P5", "P6", "P7"),
}
P2_RATIO = (1.05, 1.20)


@dataclass(frozen=True)
class Sizes:
    items: tuple[int, int] = (2, 3)
    periods: tuple[int, int] = (4, 8)

    @classmethod
    def from_config(cls, gen_cfg: dict[str, Any]) -> "Sizes":
        return cls(tuple(gen_cfg["items"]), tuple(gen_cfg["periods"]))  # type: ignore[arg-type]


@dataclass
class Draw:
    """Unrounded draw of one instance."""

    demand: np.ndarray  # (n_p, n_t)
    h: np.ndarray
    s: np.ndarray
    a: np.ndarray
    cap: np.ndarray  # (n_t,)
    I0: np.ndarray
    mode: str = "mixed"  # rounding mode for demands and costs
    integer: bool = False  # nominal: integer data throughout


def _sizes(rng: np.random.Generator, sizes: Sizes) -> tuple[int, int]:
    return int(rng.integers(sizes.items[0], sizes.items[1] + 1)), int(rng.integers(sizes.periods[0], sizes.periods[1] + 1))


def _levels(rng: np.random.Generator, n_p: int, lo: float = 0.5, hi: float = 2.5) -> np.ndarray:
    return 10 ** rng.uniform(lo, hi, size=n_p)


def _demand(rng: np.random.Generator, mu: np.ndarray, n_t: int, sigma: float, p_zero: float) -> np.ndarray:
    d = mu[:, None] * rng.lognormal(0, sigma, size=(len(mu), n_t))
    d[rng.random(d.shape) < p_zero] = 0.0
    return d


def _setup_costs(rng: np.random.Generator, h: np.ndarray, mu: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """s_p = h_p * mu_p * 10^U(lo, hi): the time between orders grows with the ratio."""
    return h * mu * 10 ** rng.uniform(lo, hi, size=len(h))


def _mean_load(a: np.ndarray, d: np.ndarray) -> float:
    return float((a[:, None] * d).sum(axis=0).mean())


def _I0(rng: np.random.Generator, d: np.ndarray, p_zero: float, lo: float, hi: float) -> np.ndarray:
    out = rng.uniform(lo, hi, size=d.shape[0]) * d[:, : min(2, d.shape[1])].sum(axis=1) / 2
    out[rng.random(d.shape[0]) < p_zero] = 0.0
    return out


# --------------------------------------------------------------------------------------------------------------------
# Profiles
# --------------------------------------------------------------------------------------------------------------------


def draw_R(rng: np.random.Generator, sizes: Sizes) -> Draw:
    n_p, n_t = _sizes(rng, sizes)
    mu = _levels(rng, n_p)
    d = _demand(rng, mu, n_t, rng.uniform(0.2, 0.8), 0.1)
    a = 10 ** rng.uniform(-0.3, 0.3, size=n_p)
    h = 10 ** rng.uniform(-1.5, 0.5, size=n_p)
    s = _setup_costs(rng, h, mu, 0.0, 1.3)
    ratio = 10 ** rng.uniform(math.log10(1.05), math.log10(3.0))
    cap = ratio * _mean_load(a, d) * rng.lognormal(0, 0.15, size=n_t)
    return Draw(d, h, s, a, cap, _I0(rng, d, 0.6, 0.0, 1.5), _round_mode(rng))


def draw_P1(rng: np.random.Generator, sizes: Sizes) -> Draw:
    n_p, n_t = _sizes(rng, sizes)
    mu = _levels(rng, n_p, 0.3, 2.7)
    d = _demand(rng, mu, n_t, 1.0, 0.1)
    a = 10 ** rng.uniform(-0.7, 0.7, size=n_p)
    h = 10 ** rng.uniform(-1.5, 0.7, size=n_p)
    s = _setup_costs(rng, h, mu, -0.5, 2.0)
    cap = rng.uniform(1.3, 2.5) * _mean_load(a, d) * rng.lognormal(0, 0.3, size=n_t)
    return Draw(d, h, s, a, cap, _I0(rng, d, 0.5, 0.0, 1.5), _round_mode(rng))


def draw_P2(rng: np.random.Generator, sizes: Sizes) -> Draw:
    n_p, n_t = _sizes(rng, sizes)
    mu = _levels(rng, n_p, 0.5, 2.0)
    d = _demand(rng, mu, n_t, 0.4, 0.05)
    a = 10 ** rng.uniform(-0.3, 0.3, size=n_p)
    h = 10 ** rng.uniform(-1.0, 0.5, size=n_p)
    s = _setup_costs(rng, h, mu, 0.0, 1.0)
    cap = np.full(n_t, rng.uniform(*P2_RATIO) * _mean_load(a, d))
    return Draw(d, h, s, a, cap, np.zeros(n_p), "dec")


def draw_P3(rng: np.random.Generator, sizes: Sizes) -> Draw:
    n_p, n_t = _sizes(rng, sizes)
    mu = _levels(rng, n_p, 0.5, 2.0)
    d = _demand(rng, mu, n_t, 0.4, 0.05)
    a = 10 ** rng.uniform(-0.3, 0.3, size=n_p)
    h = 10 ** rng.uniform(-1.0, 0.3, size=n_p)
    s = _setup_costs(rng, h, mu, 1.3, 2.0)
    cap = rng.uniform(2.0, 4.0) * _mean_load(a, d) * rng.lognormal(0, 0.1, size=n_t)
    return Draw(d, h, s, a, cap, _I0(rng, d, 0.7, 0.0, 1.0), _round_mode(rng))


def draw_P4(rng: np.random.Generator, sizes: Sizes) -> Draw:
    n_p, n_t = _sizes(rng, sizes)
    mu = _levels(rng, n_p, 0.5, 2.0)
    d = _demand(rng, mu, n_t, 0.3, 0.0)
    for p in range(n_p):  # one peak period per item with 40-70% of its total demand
        share = rng.uniform(0.4, 0.7)
        k = int(rng.integers(1, n_t)) if n_t > 1 else 0  # not in period 1, so building ahead is possible
        others = d[p].sum() - d[p, k]
        d[p, k] = share / (1 - share) * others
    a = 10 ** rng.uniform(-0.3, 0.3, size=n_p)
    h = 10 ** rng.uniform(-1.5, 0.0, size=n_p)
    s = _setup_costs(rng, h, mu, 0.0, 1.0)
    cap = np.full(n_t, rng.uniform(1.2, 2.0) * _mean_load(a, d))
    return Draw(d, h, s, a, cap, np.zeros(n_p), _round_mode(rng))


def draw_P5(rng: np.random.Generator, sizes: Sizes) -> Draw:
    n_p, n_t = _sizes(rng, sizes)
    mu = _levels(rng, n_p, 0.5, 2.0)
    k = np.arange(n_t)
    d = np.zeros((n_p, n_t))
    for p in range(n_p):
        trend = rng.uniform(-1.2, 1.2) * (k - (n_t - 1) / 2) / max(n_t - 1, 1)
        season = rng.uniform(0.0, 0.6) * np.sin(2 * np.pi * k / rng.integers(3, 6) + rng.uniform(0, 2 * np.pi))
        d[p] = np.clip(mu[p] * (1 + trend + season) * rng.lognormal(0, 0.15, size=n_t), 0.0, None)
    a = 10 ** rng.uniform(-0.3, 0.3, size=n_p)
    h = 10 ** rng.uniform(-1.5, 0.3, size=n_p)
    s = _setup_costs(rng, h, mu, 0.0, 1.3)
    cap = rng.uniform(1.2, 2.5) * _mean_load(a, d) * rng.lognormal(0, 0.15, size=n_t)
    I0 = rng.uniform(0.3, 1.5, size=n_p) * d[:, : min(2, n_t)].sum(axis=1)
    I0 = np.maximum(I0, 0.05 * mu)  # strictly positive for every item
    return Draw(d, h, s, a, cap, I0, _round_mode(rng))


def draw_P6(rng: np.random.Generator, sizes: Sizes) -> Draw:
    return draw_R(rng, sizes)  # pair / setup-limit design is applied by the variant extras


def draw_P7(rng: np.random.Generator, sizes: Sizes) -> Draw:
    n_p, n_t = _sizes(rng, sizes)
    mu = _levels(rng, n_p, 0.0, 2.0)
    d = _demand(rng, mu, n_t, 0.6, 0.0)
    for p in range(n_p):  # at least one zero-demand period per item
        d[p, rng.choice(n_t, size=int(rng.integers(1, max(2, n_t // 2) + 1)), replace=False)] = 0.0
    if rng.random() < 0.2:
        d[int(rng.integers(0, n_p))] = 0.0
    a = 10 ** rng.uniform(-0.3, 0.3, size=n_p)
    h = 10 ** rng.uniform(-1.5, 0.3, size=n_p)
    s = _setup_costs(rng, h, mu, 0.0, 1.3)
    zs, zh = rng.integers(0, n_p), rng.integers(0, n_p)
    s[zs] = 0.0
    h[zh] = 0.0
    cap = 10 ** rng.uniform(math.log10(1.05), math.log10(3.0)) * max(_mean_load(a, d), 1.0) * rng.lognormal(0, 0.2, size=n_t)
    return Draw(d, h, s, a, cap, _I0(rng, d, 0.5, 0.0, 1.0), "dec")


def draw_nominal(rng: np.random.Generator, sizes: Sizes) -> Draw:
    n_p, n_t = _sizes(rng, sizes)
    d = 5.0 * rng.integers(2, 21, size=(n_p, n_t))
    a = np.ones(n_p)
    h = rng.integers(1, 4, size=n_p).astype(float)
    s = 10.0 * rng.integers(5, 31, size=n_p)
    cap = np.full(n_t, 10.0 * math.ceil(rng.uniform(1.3, 1.6) * _mean_load(a, d) / 10))
    return Draw(d, h, s, a, cap, np.zeros(n_p), "int", integer=True)


DRAWS: dict[str, Callable[[np.random.Generator, Sizes], Draw]] = {
    "R": draw_R, "P1": draw_P1, "P2": draw_P2, "P3": draw_P3, "P4": draw_P4, "P5": draw_P5, "P6": draw_P6,
    "P7": draw_P7, "nominal": draw_nominal,
}


# --------------------------------------------------------------------------------------------------------------------
# Assembly, variant extras, feasibility repair
# --------------------------------------------------------------------------------------------------------------------


def _ceil2(v: float) -> float:
    return math.ceil(v * 100 - 1e-9) / 100


def _assemble(rng: np.random.Generator, dr: Draw) -> dict[str, Any]:
    n_p, n_t = dr.demand.shape
    P = [f"p{k + 1}" for k in range(n_p)]
    T = [f"t{k + 1}" for k in range(n_t)]

    def rv(v: float, mode: str, up: bool = False) -> float:
        if dr.integer:
            return float(math.ceil(v) if up else round(v))
        if v <= 0:
            return 0.0
        return _round_value(rng, float(v), mode, up=up)

    d = {P[p]: {T[t]: rv(dr.demand[p, t], dr.mode) for t in range(n_t)} for p in range(n_p)}
    h = {P[p]: rv(dr.h[p], "dec") for p in range(n_p)}
    s = {P[p]: rv(dr.s[p], dr.mode) for p in range(n_p)}
    a = {P[p]: (1.0 if dr.integer else max(0.01, round(float(dr.a[p]), 2))) for p in range(n_p)}
    if dr.integer:
        C = {T[t]: float(10 * math.ceil(dr.cap[t] / 10)) for t in range(n_t)}
    else:
        C = {T[t]: max(0.01, _ceil2(float(dr.cap[t]))) for t in range(n_t)}
    I0 = {P[p]: rv(dr.I0[p], "dec", up=True) for p in range(n_p)}
    return {"P": P, "T": T, "d": d, "h": h, "s": s, "a": a, "C": C, "I0": I0}


def _cap_step(data: dict[str, Any], integer: bool, deficit: float) -> float:
    return float(10 * math.ceil(deficit / 10 - 1e-9)) if integer else _ceil2(deficit)


def repair_cumulative(data: dict[str, Any], integer: bool = False) -> dict[str, Any]:
    """Raise C_t (earliest first) until cumulative capacity covers the cumulative net requirement."""
    capsum = 0.0
    for t, r in zip(data["T"], f2_clsp.cumulative_requirement(data)):
        capsum += data["C"][t]
        if capsum < r:
            add = _cap_step(data, integer, r - capsum)
            data["C"][t] = round(data["C"][t] + add, 2)
            capsum += add
    return data


def repair_witness(data: dict[str, Any], spec_id: str, integer: bool = False) -> dict[str, Any]:
    """Raise I0 where an item cannot be set up before its first demand, then raise C_t to the witness load."""
    groups = f2_clsp.setup_groups(data, spec_id)
    G = len(groups)
    for p in data["P"]:
        first = next(k for k in range(len(data["T"])) if p in groups[k % G])
        before = sum(data["d"][p][data["T"][k]] for k in range(first))
        if data["I0"][p] < before:
            data["I0"][p] = float(math.ceil(before)) if integer else _ceil2(before)
    lots = f2_clsp.witness_plan(data, spec_id)
    assert lots is not None, "witness must exist after the I0 repair"
    for t in data["T"]:
        load = sum(data["a"][p] * lots[p][t] for p in data["P"])
        if load > data["C"][t]:
            data["C"][t] = round(data["C"][t] + _cap_step(data, integer, load - data["C"][t]), 2)
    return data


def _extras_a(rng: np.random.Generator, data: dict[str, Any], profile: str, integer: bool) -> None:
    L: dict[str, float] = {}
    for p in data["P"]:
        pos = [v for v in data["d"][p].values() if v > 0]
        mean_pos = sum(pos) / len(pos) if pos else 10.0
        v = rng.uniform(0.3, 1.5) * mean_pos
        L[p] = float(5 * max(1, round(v / 5))) if integer else round(v, 2)
    if profile == "P7":
        L[data["P"][int(rng.integers(0, len(data["P"])))]] = 0.0
    data["L"] = L


def _extras_b(rng: np.random.Generator, data: dict[str, Any], profile: str, integer: bool) -> None:
    P = list(data["P"])
    if len(P) == 2:
        Q = [[P[0], P[1]]]
    else:
        allp = [[P[i], P[j]] for i in range(len(P)) for j in range(i + 1, len(P))]
        n = int(rng.integers(1, 3))
        Q = [allp[k] for k in sorted(rng.choice(len(allp), size=n, replace=False))]
    data["Q"] = Q
    if profile == "P6":  # cost asymmetry inside the pairs
        for p, r in Q:
            if rng.random() < 0.5:
                p, r = r, p
            data["s"][p] = round(max(data["s"][p], data["s"][r], 1.0) * rng.uniform(5.0, 20.0), 2)
            data["h"][r] = round(max(data["h"][p], data["h"][r], 0.01) * rng.uniform(3.0, 10.0), 2)


def _extras_c(rng: np.random.Generator, data: dict[str, Any], profile: str, integer: bool) -> None:
    n = len(data["P"])
    if profile == "P6":
        data["S"] = 1 if rng.random() < 0.5 else n
    elif rng.random() < 0.8:
        data["S"] = int(rng.integers(1, n))  # 1 .. |P| - 1: the limit can bind
    else:
        data["S"] = n


EXTRAS: dict[str, Callable[[np.random.Generator, dict[str, Any], str, bool], None]] = {
    "F2-a": _extras_a, "F2-b": _extras_b, "F2-c": _extras_c,
}


def generate(profile: str, seed: int, sizes: Sizes = Sizes(), spec_id: str = "F2-base") -> dict[str, Any]:
    """Deterministic: the same ``(profile, seed, sizes, spec_id)`` always gives the same instance."""
    if profile not in DRAWS:
        raise KeyError(f"unknown F2 profile {profile!r}; F2 has {PROFILES}")
    rng = np.random.default_rng([seed, SPEC_CODES[spec_id]])
    dr = DRAWS[profile](rng, sizes)
    data = _assemble(rng, dr)
    if spec_id in EXTRAS:
        EXTRAS[spec_id](rng, data, profile, dr.integer)
        repair_witness(data, spec_id, dr.integer)
    else:
        repair_cumulative(data, dr.integer)
    return data


def instance_strategy(profile: str, sizes: Sizes = Sizes(), spec_id: str = "F2-base") -> st.SearchStrategy[dict[str, Any]]:
    return st.integers(min_value=0, max_value=2**31 - 1).map(lambda s: generate(profile, s, sizes, spec_id))
