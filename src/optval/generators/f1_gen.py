"""Seeded, feasible-by-construction instance generators for F1 (D-003 profiles R, P1-P4, P6, P7, plus ``nominal``).

Every generator guarantees ``sum_j u_j >= sum_i d_i`` (so F1-base and F1-a are feasible with all facilities open),
``d_i > 0``, ``u_j > 0``, ``f_j >= 0`` and ``c_ij >= 0``. Capacities are rounded *up* after the demand has been
rounded, so rounding never breaks the capacity ratio. Variant data are added on top (``_extras_*``) and repaired so
that the variant's feasibility certificate holds (F1-b: top-K certificate; F1-c: worst-fit single-source
certificate, see ``optval.families.f1_cflp``).

Profiles (D-003 table):
- ``R``  broad realistic baseline (RT-1): magnitudes over two to three decades, mixed integer and fractional values,
         geometric costs with noise, capacity ratio log-uniform from tight (1.05) to slack (4.0). No class-specific
         design.
- ``P1`` heterogeneous, asymmetric data: ``|I| != |J|``, non-geometric cost matrix c_ij = a_i * b_j * noise,
         dispersed demands, capacities and fixed costs (misbinding, indexing).
- ``P2`` tight capacity: ``sum u`` in ``[1.05, 1.20] * sum d`` (omitted or reversed capacity rows, over-restriction).
         F1-c capacities may be raised above this range by the single-source repair.
- ``P3`` high fixed cost relative to shipping cost, slack capacity (relaxed integrality A1, linking omission B2).
- ``P4`` concentrated demand: one dominant customer with 40-70% of total demand (big-M too small, D2).
- ``P5`` not applicable to F1 (no time index, no initial inventory).
- ``P6`` F1-a: cost asymmetry inside implication pairs (per pair either the dependent facility a is cheap and the
         required facility b expensive, so the implication binds, or the reverse); F1-b: cardinality binding
         (K = smallest feasible count, low fixed costs) or non-binding (K = |J|), 50/50. Base data as in R with
         moderate ranges. Not applicable to F1-base and F1-c.
- ``P7`` boundary values: zero fixed cost at one or all facilities, very small fractional demands (0.01-0.5) for
         some customers, zero shipping costs on some pairs, fractional data. F1 demands stay > 0 (schema).
- ``nominal`` benchmark-like ("textbook") data for V1 only: integer demands in multiples of 5, integer capacities in
         multiples of 10 with total slack ``sum u / sum d`` in [1.3, 1.6], integer transport costs from grid
         distances, integer fixed costs in multiples of 10 on one common scale.

Seeding: F1-base uses ``numpy.random.default_rng(seed)`` (unchanged since G1, so the G1 pools are reproducible);
the variants use ``default_rng([seed, code])`` with a fixed code per specification. Generators are plain functions of
a seed; ``instance_strategy`` wraps them as Hypothesis strategies for property-based tests.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable

import numpy as np
from hypothesis import strategies as st

PROFILES: tuple[str, ...] = ("R", "P1", "P2", "P3", "P4", "P6", "P7", "nominal")
SPEC_CODES: dict[str, int | None] = {"F1-base": None, "F1-a": 12, "F1-b": 13, "F1-c": 14}
# Targeted profiles that apply to each specification (V3 round-robin, D-005)
APPLICABLE_TARGETED: dict[str, tuple[str, ...]] = {
    "F1-base": ("P1", "P2", "P3", "P4", "P7"),
    "F1-a": ("P1", "P2", "P3", "P4", "P6", "P7"),
    "F1-b": ("P1", "P2", "P3", "P4", "P6", "P7"),
    "F1-c": ("P1", "P2", "P3", "P4", "P7"),
}


@dataclass(frozen=True)
class Sizes:
    facilities: tuple[int, int] = (3, 6)
    customers: tuple[int, int] = (4, 10)

    @classmethod
    def from_config(cls, gen_cfg: dict[str, Any]) -> "Sizes":
        return cls(tuple(gen_cfg["facilities"]), tuple(gen_cfg["customers"]))  # type: ignore[arg-type]


# --------------------------------------------------------------------------------------------------------------------
# Rounding helpers: mixed integer and fractional data (RT-1: no sanitized round numbers)
# --------------------------------------------------------------------------------------------------------------------


def _round_value(rng: np.random.Generator, v: float, mode: str, up: bool = False) -> float:
    """Round to an integer or to two decimals. ``mode`` is int | dec | mixed (per-value coin flip for values >= 5)."""
    use_int = mode == "int" or (mode == "mixed" and v >= 5 and rng.random() < 0.5)
    if use_int and v >= 1:
        r = math.ceil(v) if up else round(v)
        return float(max(r, 1))
    r = math.ceil(v * 100) / 100 if up else round(v, 2)
    return float(r)


def _round_mode(rng: np.random.Generator) -> str:
    return str(rng.choice(["int", "dec", "mixed"], p=[0.25, 0.35, 0.40]))


def _positive(v: float) -> float:
    return v if v > 0 else 0.01


def _sizes(rng: np.random.Generator, sizes: Sizes, distinct: bool = False) -> tuple[int, int]:
    n_j = int(rng.integers(sizes.facilities[0], sizes.facilities[1] + 1))
    while True:
        n_i = int(rng.integers(sizes.customers[0], sizes.customers[1] + 1))
        if not distinct or n_i != n_j:
            return n_i, n_j


def _assemble(
    rng: np.random.Generator,
    demand: np.ndarray,
    cap_weights: np.ndarray,
    ratio: float,
    cost: np.ndarray,
    fixed: np.ndarray,
    cap_mode: str | None = None,
) -> dict[str, Any]:
    n_i, n_j = cost.shape
    I = [f"i{k + 1}" for k in range(n_i)]
    J = [f"j{k + 1}" for k in range(n_j)]
    dm, cm, fm, um = (_round_mode(rng) for _ in range(4))
    um = cap_mode or um
    d = {I[k]: _positive(_round_value(rng, float(demand[k]), dm)) for k in range(n_i)}
    total = sum(d.values())
    w = cap_weights / cap_weights.sum()
    u = {J[k]: _positive(_round_value(rng, float(ratio * total * w[k]), um, up=True)) for k in range(n_j)}
    while sum(u.values()) < total:  # defensive; rounding up already guarantees this
        u[J[0]] += 1.0
    f = {J[k]: max(0.0, _round_value(rng, float(fixed[k]), fm)) for k in range(n_j)}
    c = {I[a]: {J[b]: max(0.0, _round_value(rng, float(cost[a, b]), cm)) for b in range(n_j)} for a in range(n_i)}
    return {"I": I, "J": J, "d": d, "u": u, "f": f, "c": c}


def _geometric_costs(rng: np.random.Generator, n_i: int, n_j: int, scale: float) -> np.ndarray:
    cust = rng.uniform(0, 100, size=(n_i, 2))
    fac = rng.uniform(0, 100, size=(n_j, 2))
    dist = np.linalg.norm(cust[:, None, :] - fac[None, :, :], axis=2)
    return scale * (dist + rng.uniform(0, 5, size=dist.shape)) * rng.lognormal(0, 0.15, size=dist.shape)


def _fixed_costs(rng: np.random.Generator, cost: np.ndarray, total_demand: float, beta: np.ndarray) -> np.ndarray:
    """Fixed cost relative to the cost of shipping one facility's share of demand at the mean unit cost."""
    n_j = cost.shape[1]
    base = float(cost.mean()) * total_demand / n_j
    return beta * base * rng.lognormal(0, 0.3, size=n_j)


# --------------------------------------------------------------------------------------------------------------------
# Profiles
# --------------------------------------------------------------------------------------------------------------------


def gen_R(rng: np.random.Generator, sizes: Sizes) -> dict[str, Any]:
    n_i, n_j = _sizes(rng, sizes)
    demand = 10 ** rng.uniform(0.3, 2.7) * rng.lognormal(0, rng.uniform(0.2, 0.9), size=n_i)
    ratio = 10 ** rng.uniform(math.log10(1.05), math.log10(4.0))
    cap_w = rng.lognormal(0, rng.uniform(0.1, 0.8), size=n_j)
    cost = _geometric_costs(rng, n_i, n_j, 10 ** rng.uniform(-1.5, 0.5))
    fixed = _fixed_costs(rng, cost, float(demand.sum()), np.full(n_j, 10 ** rng.uniform(-1, 1)))
    return _assemble(rng, demand, cap_w, ratio, cost, fixed)


def gen_P1(rng: np.random.Generator, sizes: Sizes) -> dict[str, Any]:
    n_i, n_j = _sizes(rng, sizes, distinct=True)
    demand = 10 ** rng.uniform(0.5, 2.5) * rng.lognormal(0, 1.0, size=n_i)
    ratio = rng.uniform(1.3, 2.5)
    cap_w = rng.lognormal(0, 1.0, size=n_j)
    a = 10 ** rng.uniform(-0.7, 0.7, size=n_i)
    b = 10 ** rng.uniform(-0.7, 0.7, size=n_j)
    cost = 10 ** rng.uniform(-1, 1) * np.outer(a, b) * rng.lognormal(0, 0.5, size=(n_i, n_j))
    fixed = _fixed_costs(rng, cost, float(demand.sum()), 10 ** rng.uniform(-1, 1, size=n_j))
    return _assemble(rng, demand, cap_w, ratio, cost, fixed)


P2_RATIO = (1.05, 1.20)


def gen_P2(rng: np.random.Generator, sizes: Sizes) -> dict[str, Any]:
    # Capacities are rounded up to two decimals; the draw is repeated (same rng, so still deterministic) in the rare
    # case that rounding pushes sum(u) / sum(d) outside [1.05, 1.20].
    lo, hi = P2_RATIO
    while True:
        n_i, n_j = _sizes(rng, sizes)
        demand = 10 ** rng.uniform(0.5, 2.5) * rng.lognormal(0, 0.5, size=n_i)
        ratio = rng.uniform(lo, hi)
        cap_w = rng.lognormal(0, 0.5, size=n_j)
        cost = _geometric_costs(rng, n_i, n_j, 10 ** rng.uniform(-1, 0.5))
        fixed = _fixed_costs(rng, cost, float(demand.sum()), np.full(n_j, 10 ** rng.uniform(-1, 0.7)))
        data = _assemble(rng, demand, cap_w, ratio, cost, fixed, cap_mode="dec")
        r = sum(data["u"].values()) / sum(data["d"].values())
        if lo <= r <= hi:
            return data


def gen_P3(rng: np.random.Generator, sizes: Sizes) -> dict[str, Any]:
    n_i, n_j = _sizes(rng, sizes)
    demand = 10 ** rng.uniform(0.5, 2.5) * rng.lognormal(0, 0.5, size=n_i)
    ratio = rng.uniform(2.0, 4.0)
    cap_w = rng.lognormal(0, 0.3, size=n_j)
    cost = _geometric_costs(rng, n_i, n_j, 10 ** rng.uniform(-1.5, 0))
    fixed = _fixed_costs(rng, cost, float(demand.sum()), np.full(n_j, 10 ** rng.uniform(1, 2)))
    return _assemble(rng, demand, cap_w, ratio, cost, fixed)


def gen_P4(rng: np.random.Generator, sizes: Sizes) -> dict[str, Any]:
    n_i, n_j = _sizes(rng, sizes)
    others = 10 ** rng.uniform(0.3, 2.0) * rng.lognormal(0, 0.4, size=n_i - 1)
    share = rng.uniform(0.4, 0.7)
    dominant = share / (1 - share) * others.sum()
    demand = np.insert(others, int(rng.integers(0, n_i)), dominant)
    ratio = rng.uniform(1.2, 2.5)
    cap_w = rng.lognormal(0, 0.5, size=n_j)
    cost = _geometric_costs(rng, n_i, n_j, 10 ** rng.uniform(-1, 0.5))
    fixed = _fixed_costs(rng, cost, float(demand.sum()), np.full(n_j, 10 ** rng.uniform(-0.5, 1)))
    return _assemble(rng, demand, cap_w, ratio, cost, fixed)


NOMINAL_RATIO = (1.3, 1.6)


def gen_nominal(rng: np.random.Generator, sizes: Sizes) -> dict[str, Any]:
    """Round, homogeneous data in the style of textbook CFLP examples; no rounding modes, no heavy tails."""
    lo, hi = NOMINAL_RATIO
    while True:  # same rng, so still deterministic; repeats only if rounding moves the ratio out of [lo, hi]
        n_i, n_j = _sizes(rng, sizes)
        I = [f"i{k + 1}" for k in range(n_i)]
        J = [f"j{k + 1}" for k in range(n_j)]
        d = {i: float(5 * rng.integers(2, 21)) for i in I}  # 10, 15, ..., 100
        total = sum(d.values())
        ratio = rng.uniform(lo, hi)
        w = rng.uniform(0.8, 1.2, size=n_j)
        w = w / w.sum()
        u = {J[k]: float(10 * math.ceil(ratio * total * w[k] / 10)) for k in range(n_j)}
        r = sum(u.values()) / total
        if not lo <= r <= hi:
            continue
        cust = rng.integers(0, 101, size=(n_i, 2))
        fac = rng.integers(0, 101, size=(n_j, 2))
        dist = np.linalg.norm(cust[:, None, :] - fac[None, :, :], axis=2)
        c = {I[a]: {J[b]: float(max(1, round(dist[a, b] / 5))) for b in range(n_j)} for a in range(n_i)}
        mean_c = float(np.mean([v for row in c.values() for v in row.values()]))
        scale = mean_c * total / n_j  # same reference scale as _fixed_costs
        f = {j: float(max(10, 10 * round(scale * rng.uniform(0.5, 1.5) / 10))) for j in J}
        return {"I": I, "J": J, "d": d, "u": u, "f": f, "c": c}


def gen_P6(rng: np.random.Generator, sizes: Sizes) -> dict[str, Any]:
    """Base data for P6 (the pair and cardinality design is applied by the variant extras): R-like, moderate ranges."""
    n_i, n_j = _sizes(rng, sizes)
    demand = 10 ** rng.uniform(0.5, 2.0) * rng.lognormal(0, 0.5, size=n_i)
    ratio = rng.uniform(1.5, 3.0)
    cap_w = rng.lognormal(0, 0.4, size=n_j)
    cost = _geometric_costs(rng, n_i, n_j, 10 ** rng.uniform(-1, 0.3))
    fixed = _fixed_costs(rng, cost, float(demand.sum()), np.full(n_j, 10 ** rng.uniform(-0.5, 0.7)))
    return _assemble(rng, demand, cap_w, ratio, cost, fixed)


def gen_P7(rng: np.random.Generator, sizes: Sizes) -> dict[str, Any]:
    """Boundary values: zero fixed costs, tiny fractional demands, zero shipping costs, fractional data."""
    n_i, n_j = _sizes(rng, sizes)
    demand = 10 ** rng.uniform(0.3, 2.0) * rng.lognormal(0, 0.6, size=n_i)
    tiny = rng.random(n_i) < 0.3
    demand[tiny] = rng.uniform(0.01, 0.5, size=int(tiny.sum()))
    ratio = 10 ** rng.uniform(math.log10(1.05), math.log10(3.0))
    cap_w = rng.lognormal(0, 0.5, size=n_j)
    cost = _geometric_costs(rng, n_i, n_j, 10 ** rng.uniform(-1, 0.3))
    cost[rng.random(cost.shape) < 0.15] = 0.0
    fixed = _fixed_costs(rng, cost, float(demand.sum()), np.full(n_j, 10 ** rng.uniform(-0.7, 0.7)))
    if rng.random() < 0.3:
        fixed[:] = 0.0
    else:
        fixed[rng.integers(0, n_j)] = 0.0
    data = _assemble(rng, demand, cap_w, ratio, cost, fixed, cap_mode="dec")
    for i in data["I"]:  # fractional data: keep two decimals, never integers by construction
        data["d"][i] = max(0.01, round(data["d"][i] + (0.37 if data["d"][i] == int(data["d"][i]) else 0.0), 2))
    total = sum(data["d"].values())
    while sum(data["u"].values()) < total:
        data["u"][data["J"][0]] = round(data["u"][data["J"][0]] + 1.0, 2)
    return data


GENERATORS: dict[str, Callable[[np.random.Generator, Sizes], dict[str, Any]]] = {
    "R": gen_R,
    "P1": gen_P1,
    "P2": gen_P2,
    "P3": gen_P3,
    "P4": gen_P4,
    "P6": gen_P6,
    "P7": gen_P7,
    "nominal": gen_nominal,
}


# --------------------------------------------------------------------------------------------------------------------
# Variant extras (F1-a pairs, F1-b cardinality and minimum shipments, F1-c single-source repair)
# --------------------------------------------------------------------------------------------------------------------


def _floor2(v: float) -> float:
    return math.floor(v * 100) / 100


def _ceil2(v: float) -> float:
    return math.ceil(v * 100 - 1e-9) / 100


def _extras_a(rng: np.random.Generator, data: dict[str, Any], profile: str) -> dict[str, Any]:
    J = list(data["J"])
    n_pairs = 1 if len(J) <= 3 else int(rng.integers(1, 3))
    pairs: list[list[str]] = []
    while len(pairs) < n_pairs:
        a, b = (str(x) for x in rng.choice(J, size=2, replace=False))
        if [a, b] not in pairs and [b, a] not in pairs:
            pairs.append([a, b])
    data["P"] = pairs
    if profile == "P6":  # cost asymmetry inside the pairs
        for a, b in pairs:
            base = max(data["f"][a], data["f"][b], 1.0)
            if rng.random() < 0.5:  # dependent facility attractive, required facility expensive: implication binds
                data["f"][a] = round(base * rng.uniform(0.05, 0.3), 2)
                data["f"][b] = round(base * rng.uniform(2.0, 4.0), 2)
                for i in data["I"]:
                    data["c"][i][a] = round(data["c"][i][a] * rng.uniform(0.3, 0.7), 2)
            else:  # reverse asymmetry: implication typically slack
                data["f"][a] = round(base * rng.uniform(2.0, 4.0), 2)
                data["f"][b] = round(base * rng.uniform(0.05, 0.3), 2)
    return data


def _extras_b(rng: np.random.Generator, data: dict[str, Any], profile: str) -> dict[str, Any]:
    J = list(data["J"])
    D = sum(data["d"].values())
    by_cap = sorted(J, key=lambda j: (-data["u"][j], j))
    acc, k_min = 0.0, len(J)
    for k, j in enumerate(by_cap, start=1):
        acc += data["u"][j]
        if acc >= D:
            k_min = k
            break
    if profile == "P6":
        if rng.random() < 0.5:  # binding: smallest feasible K and cheap facilities (the optimum wants more)
            K = k_min
            for j in J:
                data["f"][j] = round(data["f"][j] * rng.uniform(0.05, 0.2), 2)
        else:
            K = len(J)
    elif profile == "nominal":
        K = int(rng.integers(k_min, len(J) + 1))
    else:
        K = int(rng.integers(k_min, len(J) + 1))
    data["K"] = int(K)
    frac = rng.uniform(0.05, 0.5, size=len(J))
    mm: dict[str, float] = {}
    for k, j in enumerate(J):
        v = frac[k] * min(data["u"][j], D / K)
        if profile == "nominal":
            mm[j] = float(5 * math.floor(v / 5))
        elif profile == "P7" and rng.random() < 0.3:
            mm[j] = 0.0
        else:
            mm[j] = _floor2(v)
    data["m"] = mm
    return data


def _extras_c(rng: np.random.Generator, data: dict[str, Any], profile: str) -> dict[str, Any]:
    """Raise capacities until the worst-fit decreasing single-source certificate succeeds (deterministic)."""
    step = 10.0 if profile == "nominal" else 0.01
    while True:
        res = dict(data["u"])
        failed: tuple[str, float] | None = None
        for i in sorted(data["I"], key=lambda i: (-data["d"][i], i)):
            j = max(sorted(res), key=lambda j: res[j])
            if res[j] < data["d"][i] - 1e-9:
                failed = (j, data["d"][i] - res[j])
                break
            res[j] -= data["d"][i]
        if failed is None:
            return data
        j, deficit = failed
        data["u"][j] = round(data["u"][j] + step * math.ceil(deficit / step - 1e-9), 2)


EXTRAS: dict[str, Callable[[np.random.Generator, dict[str, Any], str], dict[str, Any]]] = {
    "F1-a": _extras_a, "F1-b": _extras_b, "F1-c": _extras_c,
}


def generate(profile: str, seed: int, sizes: Sizes = Sizes(), spec_id: str = "F1-base") -> dict[str, Any]:
    """Deterministic: the same ``(profile, seed, sizes, spec_id)`` always gives the same instance."""
    if profile not in GENERATORS:
        raise KeyError(f"unknown F1 profile {profile!r}; F1 has {PROFILES} (P5 does not apply to F1)")
    code = SPEC_CODES[spec_id]
    rng = np.random.default_rng(seed if code is None else [seed, code])
    data = GENERATORS[profile](rng, sizes)
    if spec_id in EXTRAS:
        data = EXTRAS[spec_id](rng, data, profile)
    return data


def instance_strategy(profile: str, sizes: Sizes = Sizes(), spec_id: str = "F1-base") -> st.SearchStrategy[dict[str, Any]]:
    """Hypothesis strategy over seeds (shrinking acts on the seed, not on the data)."""
    return st.integers(min_value=0, max_value=2**31 - 1).map(lambda s: generate(profile, s, sizes, spec_id))
