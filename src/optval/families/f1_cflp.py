"""F1-base: capacitated facility location (D-003, section F1).

Sets
    I   customers (``data["I"]``, list of str)
    J   candidate facilities (``data["J"]``, list of str)
Parameters
    d_i  > 0   demand of customer i                          (``data["d"][i]``)
    u_j  > 0   capacity of facility j                        (``data["u"][j]``)
    f_j >= 0   fixed cost of opening facility j              (``data["f"][j]``)
    c_ij >= 0  unit shipping cost from facility j to customer i (``data["c"][i][j]``)
Variables
    y_j  in {0, 1}   facility j is open
    x_ij >= 0        quantity shipped from j to i (continuous)
Objective
    minimize  sum_j f_j y_j + sum_i sum_j c_ij x_ij
Constraints
    (dem)  sum_j x_ij = d_i               for all i
    (cap)  sum_i x_ij <= u_j y_j          for all j
    (lnk)  x_ij <= min(d_i, u_j) y_j      for all i, j   (implied by dem+cap for binary y; tightens the LP relaxation)
Assumptions
    single period, single product, a customer's demand may be split across facilities, sum_j u_j >= sum_i d_i
    (so every instance is feasible with all facilities open).

Input format: ``data`` is a JSON-compatible dict with keys I, J, d, u, f, c as above (c is nested: c[i][j]).
Output format (decision names fixed by the specification, D-003 item 1):
    open[j]    value of y_j                  for every j in J
    ship[i,j]  quantity shipped from j to i  for every (i, j) in I x J
"""

from __future__ import annotations

from typing import Any

import pyomo.environ as pyo

from optval.types import Decisions, Family

SPEC_ID = "F1-base"

SPEC_TEXT = """\
A company must decide which of its candidate facilities to open and how to supply its customers from them.
Each customer i has a known demand d_i (a positive quantity, possibly fractional) that must be met exactly.
Each candidate facility j can be opened at a fixed cost f_j; if it is open it can ship at most u_j units in total,
and a facility that is not open cannot ship anything. Shipping one unit from facility j to customer i costs c_ij.
A customer may be supplied by several facilities, and shipped quantities need not be integers.
Choose which facilities to open and how much to ship from each facility to each customer so that the total cost
(fixed opening costs plus shipping costs) is minimal.
Report open[j] (1 if facility j is open, else 0) for every facility and ship[i,j] (quantity shipped from j to i)
for every customer-facility pair.
"""

DATA_SCHEMA: dict[str, str] = {
    "I": "list[str]: customer identifiers",
    "J": "list[str]: candidate facility identifiers",
    "d": "dict[str, float]: demand per customer, > 0",
    "u": "dict[str, float]: capacity per facility, > 0",
    "f": "dict[str, float]: fixed opening cost per facility, >= 0",
    "c": "dict[str, dict[str, float]]: unit shipping cost c[i][j], >= 0",
}

DECISION_NAMES = ("open", "ship")


def validate_data(data: dict[str, Any]) -> None:
    """Raise ``ValueError`` if ``data`` violates the schema or the feasibility assumption."""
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


def build_model(data: dict[str, Any]) -> pyo.ConcreteModel:
    """Reference model for F1-base."""
    I, J = list(data["I"]), list(data["J"])
    d, u, f, c = data["d"], data["u"], data["f"], data["c"]

    m = pyo.ConcreteModel(name=SPEC_ID)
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


def decision_expressions(model: pyo.ConcreteModel) -> dict[str, dict]:
    return {
        "open": {j: model.y[j] for j in model.J},
        "ship": {(i, j): model.x[i, j] for i in model.I for j in model.J},
    }


def expected_indices(data: dict[str, Any]) -> dict[str, set]:
    return {
        "open": set(data["J"]),
        "ship": {(i, j) for i in data["I"] for j in data["J"]},
    }


def recompute_cost(data: dict[str, Any], decisions: Decisions) -> float:
    """Independent cost recomputation in plain Python (no Pyomo): sum_j f_j open_j + sum_ij c_ij ship_ij.

    Used as the comparison value instead of the candidate's own objective (D-005).
    """
    f, c = data["f"], data["c"]
    fixed = sum(f[j] * decisions["open"][j] for j in data["J"])
    shipping = sum(c[i][j] * decisions["ship"][(i, j)] for i in data["I"] for j in data["J"])
    return float(fixed + shipping)


FAMILY = Family(
    spec_id=SPEC_ID,
    spec_text=SPEC_TEXT,
    reference_ref="optval.families.f1_cflp",
    build_model=build_model,
    decision_expressions=decision_expressions,
    expected_indices=expected_indices,
    recompute_cost=recompute_cost,
)
