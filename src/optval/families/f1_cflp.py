"""F1: capacitated facility location with side constraints (D-003, section F1). Four MUST specifications.

Sets
    I   customers (``data["I"]``, list of str)
    J   candidate facilities (``data["J"]``, list of str)
Parameters (all specifications)
    d_i  > 0   demand of customer i                             (``data["d"][i]``)
    u_j  > 0   capacity of facility j                           (``data["u"][j]``)
    f_j >= 0   fixed cost of opening facility j                 (``data["f"][j]``)
    c_ij >= 0  unit shipping cost from facility j to customer i (``data["c"][i][j]``)
Additional parameters
    F1-a   P     list of pairs [a, b]: facility a may operate only if facility b operates (``data["P"]``)
    F1-b   K     maximum number of open facilities, integer >= 1 (``data["K"]``)
           m_j   minimum total shipment of an open facility, >= 0 (``data["m"][j]``)
Variables
    y_j  in {0, 1}   facility j is open
    x_ij >= 0        quantity shipped from j to i (continuous)             F1-base, F1-a, F1-b
    z_ij in {0, 1}   customer i is served (entirely) by facility j          F1-c
Objective
    minimize  sum_j f_j y_j + sum_i sum_j c_ij x_ij           (F1-c: c_ij d_i z_ij instead of c_ij x_ij)
Constraints, F1-base
    (dem)  sum_j x_ij = d_i               for all i
    (cap)  sum_i x_ij <= u_j y_j          for all j
    (lnk)  x_ij <= min(d_i, u_j) y_j      for all i, j   (implied by dem+cap for binary y; tightens the LP relaxation)
F1-a = F1-base plus
    (impl) y_a <= y_b                     for all (a, b) in P
F1-b = F1-base plus
    (card) sum_j y_j <= K
    (min)  sum_i x_ij >= m_j y_j          for all j
F1-c (single sourcing)
    (asg)  sum_j z_ij = 1                 for all i
    (cap)  sum_i d_i z_ij <= u_j y_j      for all j
    (lnk)  z_ij <= y_j                    for all i, j   (implied by asg+cap for binary y and d_i > 0; tightens)
Assumptions
    Single period, single product. F1-base/a/b: demand may be split, sum_j u_j >= sum_i d_i (all open is feasible;
    F1-a: opening every facility satisfies every implication). F1-b: the instance generator guarantees a set S of at
    most K facilities with sum_{S} m_j <= sum_i d_i <= sum_{S} u_j (so it is feasible). F1-c: the generator
    guarantees a single-source assignment that respects capacity (checked by a worst-fit certificate).

Input format: ``data`` is a JSON-compatible dict with the keys above (c is nested: c[i][j]; P is a list of lists).
Output format (decision names fixed by the specification, D-003 item 1):
    open[j]      value of y_j                       for every j in J           (all specifications)
    ship[i,j]    quantity shipped from j to i       for every (i, j) in I x J  (F1-base, F1-a, F1-b)
    assign[i,j]  1 if i is served by j, else 0      for every (i, j) in I x J  (F1-c)
"""

from __future__ import annotations

from typing import Any, Callable

import pyomo.environ as pyo

from optval.interface import ModelCandidate
from optval.types import Decisions, Family, RequirementGroup, Row

SPEC_ID = "F1-base"
SPEC_IDS = ("F1-base", "F1-a", "F1-b", "F1-c")

_COMMON_TEXT = """\
A company must decide which of its candidate facilities to open and how to supply its customers from them.
Each customer i has a known demand d_i (a positive quantity, possibly fractional) that must be met exactly.
Each candidate facility j can be opened at a fixed cost f_j; if it is open it can ship at most u_j units in total,
and a facility that is not open cannot ship anything. Shipping one unit from facility j to customer i costs c_ij.
"""

SPEC_TEXTS: dict[str, str] = {
    "F1-base": _COMMON_TEXT + """\
A customer may be supplied by several facilities, and shipped quantities need not be integers.
Choose which facilities to open and how much to ship from each facility to each customer so that the total cost
(fixed opening costs plus shipping costs) is minimal.
Report open[j] (1 if facility j is open, else 0) for every facility and ship[i,j] (quantity shipped from j to i)
for every customer-facility pair.
""",
    "F1-a": _COMMON_TEXT + """\
A customer may be supplied by several facilities, and shipped quantities need not be integers.
In addition, some facilities depend on others: for every pair (a, b) in the list P, facility a may be opened only
if facility b is also opened (b may be open without a).
Choose which facilities to open and how much to ship so that the total cost (fixed opening costs plus shipping
costs) is minimal. Report open[j] for every facility and ship[i,j] for every customer-facility pair.
""",
    "F1-b": _COMMON_TEXT + """\
A customer may be supplied by several facilities, and shipped quantities need not be integers.
In addition, at most K facilities may be opened, and every facility that is opened must ship at least m_j units in
total (a facility that is not opened ships nothing).
Choose which facilities to open and how much to ship so that the total cost (fixed opening costs plus shipping
costs) is minimal. Report open[j] for every facility and ship[i,j] for every customer-facility pair.
""",
    "F1-c": _COMMON_TEXT + """\
Each customer must be served by exactly one open facility, which then delivers the customer's entire demand
(single sourcing); serving customer i from facility j costs c_ij per unit, that is c_ij * d_i in total.
The total demand of the customers assigned to a facility must not exceed its capacity u_j.
Choose which facilities to open and which facility serves each customer so that the total cost (fixed opening
costs plus delivery costs) is minimal. Report open[j] for every facility and assign[i,j] (1 if customer i is served
by facility j, else 0) for every customer-facility pair.
""",
}
SPEC_TEXT = SPEC_TEXTS["F1-base"]

DATA_SCHEMA: dict[str, str] = {
    "I": "list[str]: customer identifiers",
    "J": "list[str]: candidate facility identifiers",
    "d": "dict[str, float]: demand per customer, > 0",
    "u": "dict[str, float]: capacity per facility, > 0",
    "f": "dict[str, float]: fixed opening cost per facility, >= 0",
    "c": "dict[str, dict[str, float]]: unit shipping cost c[i][j], >= 0",
    "P": "F1-a only. list[list[str, str]]: pairs [a, b], facility a may open only if b is open",
    "K": "F1-b only. int >= 1: maximum number of open facilities",
    "m": "F1-b only. dict[str, float]: minimum total shipment of an open facility, >= 0",
}

DECISION_NAMES = ("open", "ship")
DECISION_NAMES_BY_SPEC: dict[str, tuple[str, ...]] = {
    "F1-base": ("open", "ship"), "F1-a": ("open", "ship"), "F1-b": ("open", "ship"), "F1-c": ("open", "assign"),
}


# ---------------------------------------------------------------------------------------------------------------------
# Data validation (schema + feasibility assumptions)
# ---------------------------------------------------------------------------------------------------------------------


def validate_data(data: dict[str, Any]) -> None:
    """F1-base schema: raise ``ValueError`` if ``data`` violates the schema or the feasibility assumption."""
    I, J = data["I"], data["J"]
    if len(set(I)) != len(I) or len(set(J)) != len(J) or not I or not J:
        raise ValueError("I and J must be non-empty lists of unique ids")
    if set(data["d"]) != set(I) or set(data["u"]) != set(J) or set(data["f"]) != set(J) or set(data["c"]) != set(I):
        raise ValueError("parameter keys do not match the index sets")
    if any(set(data["c"][i]) != set(J) for i in I):
        raise ValueError("c[i] keys must equal J for every i")
    if any(data["d"][i] <= 0 for i in I) or any(data["u"][j] <= 0 for j in J):
        raise ValueError("demands and capacities must be positive")
    if any(data["f"][j] < 0 for j in J) or any(data["c"][i][j] < 0 for i in I for j in J):
        raise ValueError("costs must be non-negative")
    if sum(data["u"].values()) < sum(data["d"].values()):
        raise ValueError("total capacity below total demand (instance infeasible by assumption)")


def validate_a(data: dict[str, Any]) -> None:
    validate_data(data)
    J = set(data["J"])
    pairs = [tuple(p) for p in data["P"]]
    if not pairs:
        raise ValueError("F1-a needs at least one pair in P")
    if any(len(p) != 2 or p[0] == p[1] or p[0] not in J or p[1] not in J for p in pairs):
        raise ValueError("P must contain pairs [a, b] of distinct facilities")
    if len(set(pairs)) != len(pairs):
        raise ValueError("duplicate pairs in P")


def topk_certificate(data: dict[str, Any]) -> list[str]:
    """F1-b feasibility certificate: the K facilities with the largest capacity (ties by id)."""
    return sorted(data["J"], key=lambda j: (-data["u"][j], j))[: int(data["K"])]


def validate_b(data: dict[str, Any]) -> None:
    validate_data(data)
    K = data["K"]
    if not isinstance(K, int) or not 1 <= K <= len(data["J"]):
        raise ValueError("K must be an integer in [1, |J|]")
    if set(data["m"]) != set(data["J"]) or any(data["m"][j] < 0 for j in data["J"]):
        raise ValueError("m must be non-negative for every facility")
    S = topk_certificate(data)
    D = sum(data["d"].values())
    if sum(data["u"][j] for j in S) < D - 1e-9 or sum(data["m"][j] for j in S) > D + 1e-9:
        raise ValueError("F1-b certificate fails: top-K capacity below demand or minimum shipments above demand")
    if any(data["m"][j] > data["u"][j] + 1e-9 for j in data["J"]):
        raise ValueError("minimum shipment above capacity")


def single_source_certificate(data: dict[str, Any]) -> dict[str, str] | None:
    """Worst-fit decreasing assignment (largest demand first, to the facility with the largest residual capacity).
    Returns the assignment if it respects every capacity, else ``None`` (a sufficient feasibility certificate)."""
    res = dict(data["u"])
    out: dict[str, str] = {}
    for i in sorted(data["I"], key=lambda i: (-data["d"][i], i)):
        j = max(sorted(res), key=lambda j: res[j])
        if res[j] < data["d"][i] - 1e-9:
            return None
        res[j] -= data["d"][i]
        out[i] = j
    return out


def validate_c(data: dict[str, Any]) -> None:
    validate_data(data)
    if single_source_certificate(data) is None:
        raise ValueError("F1-c: no single-source certificate (worst-fit decreasing fails)")


# ---------------------------------------------------------------------------------------------------------------------
# Reference models
# ---------------------------------------------------------------------------------------------------------------------


def _base(data: dict[str, Any], name: str) -> pyo.ConcreteModel:
    I, J = list(data["I"]), list(data["J"])
    d, u, f, c = data["d"], data["u"], data["f"], data["c"]
    m = pyo.ConcreteModel(name=name)
    m.I = pyo.Set(initialize=I, ordered=True)
    m.J = pyo.Set(initialize=J, ordered=True)
    m.y = pyo.Var(m.J, domain=pyo.Binary)
    m.x = pyo.Var(m.I, m.J, domain=pyo.NonNegativeReals)
    m.dem = pyo.Constraint(m.I, rule=lambda m, i: sum(m.x[i, j] for j in m.J) == d[i])
    m.cap = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= u[j] * m.y[j])
    m.lnk = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.x[i, j] <= min(d[i], u[j]) * m.y[j])
    m.obj = pyo.Objective(
        expr=sum(f[j] * m.y[j] for j in m.J) + sum(c[i][j] * m.x[i, j] for i in m.I for j in m.J),
        sense=pyo.minimize,
    )
    return m


def build_model(data: dict[str, Any]) -> pyo.ConcreteModel:
    """Reference model for F1-base."""
    return _base(data, "F1-base")


def build_a(data: dict[str, Any]) -> pyo.ConcreteModel:
    """Reference model for F1-a: F1-base plus (impl) y_a <= y_b for every pair (a, b) in P."""
    m = _base(data, "F1-a")
    m.P = pyo.Set(initialize=[tuple(p) for p in data["P"]], dimen=2, ordered=True)
    m.impl = pyo.Constraint(m.P, rule=lambda m, a, b: m.y[a] <= m.y[b])
    return m


def build_b(data: dict[str, Any]) -> pyo.ConcreteModel:
    """Reference model for F1-b: F1-base plus (card) sum_j y_j <= K and (min) sum_i x_ij >= m_j y_j."""
    m = _base(data, "F1-b")
    K, mm = int(data["K"]), data["m"]
    m.card = pyo.Constraint(expr=sum(m.y[j] for j in m.J) <= K)
    m.minship = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) >= mm[j] * m.y[j])
    return m


def build_c(data: dict[str, Any]) -> pyo.ConcreteModel:
    """Reference model for F1-c (single sourcing with binary assignment z_ij)."""
    I, J = list(data["I"]), list(data["J"])
    d, u, f, c = data["d"], data["u"], data["f"], data["c"]
    m = pyo.ConcreteModel(name="F1-c")
    m.I = pyo.Set(initialize=I, ordered=True)
    m.J = pyo.Set(initialize=J, ordered=True)
    m.y = pyo.Var(m.J, domain=pyo.Binary)
    m.z = pyo.Var(m.I, m.J, domain=pyo.Binary)
    m.asg = pyo.Constraint(m.I, rule=lambda m, i: sum(m.z[i, j] for j in m.J) == 1)
    m.cap = pyo.Constraint(m.J, rule=lambda m, j: sum(d[i] * m.z[i, j] for i in m.I) <= u[j] * m.y[j])
    m.lnk = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.z[i, j] <= m.y[j])
    m.obj = pyo.Objective(
        expr=sum(f[j] * m.y[j] for j in m.J) + sum(c[i][j] * d[i] * m.z[i, j] for i in m.I for j in m.J),
        sense=pyo.minimize,
    )
    return m


def decision_expressions(model: pyo.ConcreteModel) -> dict[str, dict]:
    """F1-base, F1-a, F1-b."""
    return {
        "open": {j: model.y[j] for j in model.J},
        "ship": {(i, j): model.x[i, j] for i in model.I for j in model.J},
    }


def decision_expressions_c(model: pyo.ConcreteModel) -> dict[str, dict]:
    return {
        "open": {j: model.y[j] for j in model.J},
        "assign": {(i, j): model.z[i, j] for i in model.I for j in model.J},
    }


def expected_indices(data: dict[str, Any]) -> dict[str, set]:
    return {"open": set(data["J"]), "ship": {(i, j) for i in data["I"] for j in data["J"]}}


def expected_indices_c(data: dict[str, Any]) -> dict[str, set]:
    return {"open": set(data["J"]), "assign": {(i, j) for i in data["I"] for j in data["J"]}}


def recompute_cost(data: dict[str, Any], decisions: Decisions) -> float:
    """Independent cost recomputation in plain Python (no Pyomo): sum_j f_j open_j + sum_ij c_ij ship_ij."""
    f, c = data["f"], data["c"]
    fixed = sum(f[j] * decisions["open"][j] for j in data["J"])
    shipping = sum(c[i][j] * decisions["ship"][(i, j)] for i in data["I"] for j in data["J"])
    return float(fixed + shipping)


def recompute_cost_c(data: dict[str, Any], decisions: Decisions) -> float:
    """F1-c: sum_j f_j open_j + sum_ij c_ij d_i assign_ij (plain Python)."""
    f, c, d = data["f"], data["c"], data["d"]
    fixed = sum(f[j] * decisions["open"][j] for j in data["J"])
    serve = sum(c[i][j] * d[i] * decisions["assign"][(i, j)] for i in data["I"] for j in data["J"])
    return float(fixed + serve)


# ---------------------------------------------------------------------------------------------------------------------
# Requirement rows over the decision names (probe S; written from the specification text, D-005)
# ---------------------------------------------------------------------------------------------------------------------


def _rows_base(data: dict[str, Any]) -> list[RequirementGroup]:
    I, J, d, u = data["I"], data["J"], data["d"], data["u"]
    dem = tuple(Row(f"dem[{i}]", tuple(("ship", (i, j), 1.0) for j in J), "==", float(d[i])) for i in I)
    cap = tuple(Row(f"cap[{j}]", tuple(("ship", (i, j), 1.0) for i in I) + (("open", j, -float(u[j])),), "<=", 0.0)
                for j in J)
    dom = tuple(Row(f"ship[{i},{j}]>=0", (("ship", (i, j), 1.0),), ">=", 0.0) for i in I for j in J)
    dom += tuple(Row(f"open[{j}]>=0", (("open", j, 1.0),), ">=", 0.0) for j in J)
    dom += tuple(Row(f"open[{j}]<=1", (("open", j, 1.0),), "<=", 1.0) for j in J)
    return [RequirementGroup("demand", dem), RequirementGroup("capacity", cap), RequirementGroup("domains", dom)]


def requirements_base(data: dict[str, Any]) -> list[RequirementGroup]:
    return _rows_base(data)


def requirements_a(data: dict[str, Any]) -> list[RequirementGroup]:
    impl = tuple(Row(f"impl[{a},{b}]", (("open", a, 1.0), ("open", b, -1.0)), "<=", 0.0) for a, b in data["P"])
    return _rows_base(data) + [RequirementGroup("implication", impl)]


def requirements_b(data: dict[str, Any]) -> list[RequirementGroup]:
    J, I = data["J"], data["I"]
    card = (Row("card", tuple(("open", j, 1.0) for j in J), "<=", float(data["K"])),)
    mins = tuple(Row(f"min[{j}]", tuple(("ship", (i, j), 1.0) for i in I) + (("open", j, -float(data["m"][j])),),
                     ">=", 0.0) for j in J)
    return _rows_base(data) + [RequirementGroup("cardinality", card), RequirementGroup("min_shipment", mins)]


def requirements_c(data: dict[str, Any]) -> list[RequirementGroup]:
    I, J, d, u = data["I"], data["J"], data["d"], data["u"]
    asg = tuple(Row(f"asg[{i}]", tuple(("assign", (i, j), 1.0) for j in J), "==", 1.0) for i in I)
    cap = tuple(Row(f"cap[{j}]", tuple(("assign", (i, j), float(d[i])) for i in I) + (("open", j, -float(u[j])),),
                    "<=", 0.0) for j in J)
    srv = tuple(Row(f"serve_open[{i},{j}]", (("assign", (i, j), 1.0), ("open", j, -1.0)), "<=", 0.0)
                for i in I for j in J)
    dom = tuple(Row(f"assign[{i},{j}]>=0", (("assign", (i, j), 1.0),), ">=", 0.0) for i in I for j in J)
    dom += tuple(Row(f"assign[{i},{j}]<=1", (("assign", (i, j), 1.0),), "<=", 1.0) for i in I for j in J)
    dom += tuple(Row(f"open[{j}]>=0", (("open", j, 1.0),), ">=", 0.0) for j in J)
    dom += tuple(Row(f"open[{j}]<=1", (("open", j, 1.0),), "<=", 1.0) for j in J)
    return [RequirementGroup("assignment", asg), RequirementGroup("capacity", cap),
            RequirementGroup("service_link", srv), RequirementGroup("domains", dom)]


def bounds_ship(data: dict[str, Any]) -> dict[str, float]:
    """Valid bounds at every allowed point: open in [0, 1], 0 <= ship_ij <= d_i <= sum_i d_i."""
    return {"open": 1.0, "ship": float(sum(data["d"].values()))}


def bounds_assign(data: dict[str, Any]) -> dict[str, float]:
    return {"open": 1.0, "assign": 1.0}


# ---------------------------------------------------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------------------------------------------------

REF_BASE = ModelCandidate(build_model=build_model, decision_expressions=decision_expressions)
REF_A = ModelCandidate(build_model=build_a, decision_expressions=decision_expressions)
REF_B = ModelCandidate(build_model=build_b, decision_expressions=decision_expressions)
REF_C = ModelCandidate(build_model=build_c, decision_expressions=decision_expressions_c)

BUILDERS: dict[str, Callable[[dict[str, Any]], pyo.ConcreteModel]] = {
    "F1-base": build_model, "F1-a": build_a, "F1-b": build_b, "F1-c": build_c,
}


def _family(spec_id: str, ref: str, build: Callable, dec: Callable, exp: Callable, cost: Callable, req: Callable,
            binaries: tuple[str, ...], bounds: Callable, validate: Callable) -> Family:
    return Family(spec_id=spec_id, spec_text=SPEC_TEXTS[spec_id], reference_ref=ref, build_model=build,
                  decision_expressions=dec, expected_indices=exp, recompute_cost=cost, requirements=req,
                  binary_decisions=binaries, decision_bounds=bounds, validate_data=validate)


FAMILIES: dict[str, Family] = {
    "F1-base": _family("F1-base", "optval.families.f1_cflp", build_model, decision_expressions, expected_indices,
                       recompute_cost, requirements_base, ("open",), bounds_ship, validate_data),
    "F1-a": _family("F1-a", "optval.families.f1_cflp:REF_A", build_a, decision_expressions, expected_indices,
                    recompute_cost, requirements_a, ("open",), bounds_ship, validate_a),
    "F1-b": _family("F1-b", "optval.families.f1_cflp:REF_B", build_b, decision_expressions, expected_indices,
                    recompute_cost, requirements_b, ("open",), bounds_ship, validate_b),
    "F1-c": _family("F1-c", "optval.families.f1_cflp:REF_C", build_c, decision_expressions_c, expected_indices_c,
                    recompute_cost_c, requirements_c, ("open", "assign"), bounds_assign, validate_c),
}
FAMILY = FAMILIES["F1-base"]
