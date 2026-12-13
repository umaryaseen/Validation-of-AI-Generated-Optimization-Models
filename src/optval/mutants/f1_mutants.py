"""Mutants and negative controls of F1-base (D-004; sites listed in ``experiments/benchmark/f1/mutants.yaml``).

Each mutant is a named variant of the reference builder: the reference model is built, then exactly one mutation
operator is applied (D-004 rule 1 and 2). Mutants keep the reference variable names, so they reuse the reference
``decision_expressions`` unless stated otherwise.

Mutants (10, one per D-004 class):
    A1       y_j in [0, 1] (integrality dropped)
    A2       x_ij integer (integrality imposed)
    A3       y_j general non-negative integer (upper bound dropped)
    B1_cap   (cap) deleted; (lnk) still couples x to y with bound min(d_i, u_j)
    B2_link  whole linking coupling removed: y_j dropped from (cap) AND (lnk) deleted (D-004 rule 5)
    B3       spurious single sourcing: x_ij = d_i z_ij, sum_j z_ij = 1, z binary
    C1       (cap) reversed: sum_i x_ij >= u_j y_j
    C2       (cap) bound to the wrong parameter: sum_i x_ij <= f_j y_j
    D2       (lnk) big-M replaced by mean demand: x_ij <= mean(d) y_j
    E1       fixed-cost term dropped from the objective

Negative controls (correct models; must never be flagged as decision errors):
    N1  share variables w_ij = x_ij / d_i in [0, 1]
    N2  weak but correct: (lnk) deleted
    N5  redundant loose rows: x_ij <= (sum_i d_i) y_j and sum_i x_ij <= sum_i d_i

Guard (not a benchmark mutant; demonstrates D-004 rule 5):
    B2_cap_only  y_j removed from (cap) only; (lnk) still forces x_ij = 0 when y_j = 0, so it is decision-equivalent
                 to the reference (only the LP relaxation is weaker).
"""

from __future__ import annotations

from statistics import fmean
from typing import Any, Callable

import pyomo.environ as pyo

from optval.families import f1_cflp as ref
from optval.interface import ModelCandidate

Operator = Callable[[pyo.ConcreteModel, dict[str, Any]], None]


def _mutant(op: Operator) -> ModelCandidate:
    def build_model(data: dict[str, Any]) -> pyo.ConcreteModel:
        m = ref.build_model(data)
        op(m, data)
        return m

    build_model.__doc__ = op.__doc__
    return ModelCandidate(build_model=build_model, decision_expressions=ref.decision_expressions)


# --------------------------------------------------------------------------------------------------------------------
# Mutation operators
# --------------------------------------------------------------------------------------------------------------------


def _op_a1(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """A1: y_j continuous in [0, 1]."""
    for j in m.J:
        m.y[j].domain = pyo.UnitInterval


def _op_a2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """A2: x_ij non-negative integer."""
    for idx in m.x:
        m.x[idx].domain = pyo.NonNegativeIntegers


def _op_a3(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """A3: y_j general non-negative integer (upper bound 1 dropped)."""
    for j in m.J:
        m.y[j].domain = pyo.NonNegativeIntegers


def _op_b1_cap(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1: capacity row (cap) deleted."""
    m.cap.deactivate()


def _op_b2_link(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B2: whole linking coupling removed: (cap) without y_j and (lnk) deleted."""
    u = data["u"]
    m.cap.deactivate()
    m.lnk.deactivate()
    m.cap_nolink = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= u[j])


def _op_b3(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B3: spurious single sourcing (each customer served by exactly one facility)."""
    d = data["d"]
    m.z = pyo.Var(m.I, m.J, domain=pyo.Binary)
    m.ss_assign = pyo.Constraint(m.I, rule=lambda m, i: sum(m.z[i, j] for j in m.J) == 1)
    m.ss_link = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.x[i, j] == d[i] * m.z[i, j])


def _op_c1(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C1: (cap) direction reversed."""
    u = data["u"]
    m.cap.deactivate()
    m.cap_rev = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) >= u[j] * m.y[j])


def _op_c2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C2: (cap) uses the fixed cost f_j instead of the capacity u_j."""
    f = data["f"]
    m.cap.deactivate()
    m.cap_mis = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= f[j] * m.y[j])


def _op_d2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D2: (lnk) constant min(d_i, u_j) replaced by mean demand (too small for above-average customers)."""
    dbar = fmean(data["d"].values())
    m.lnk.deactivate()
    m.lnk_mean = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.x[i, j] <= dbar * m.y[j])


def _op_e1(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E1: fixed-cost term sum_j f_j y_j dropped from the objective."""
    c = data["c"]
    m.obj.deactivate()
    m.obj_ship = pyo.Objective(expr=sum(c[i][j] * m.x[i, j] for i in m.I for j in m.J), sense=pyo.minimize)


def _op_b2_cap_only(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """Guard: y_j removed from (cap) only; (lnk) kept (equivalent by D-004 rule 5)."""
    u = data["u"]
    m.cap.deactivate()
    m.cap_nolink = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= u[j])


A1 = _mutant(_op_a1)
A2 = _mutant(_op_a2)
A3 = _mutant(_op_a3)
B1_cap = _mutant(_op_b1_cap)
B2_link = _mutant(_op_b2_link)
B3 = _mutant(_op_b3)
C1 = _mutant(_op_c1)
C2 = _mutant(_op_c2)
D2 = _mutant(_op_d2)
E1 = _mutant(_op_e1)
B2_cap_only = _mutant(_op_b2_cap_only)

# --------------------------------------------------------------------------------------------------------------------
# Negative controls
# --------------------------------------------------------------------------------------------------------------------


def _build_n1(data: dict[str, Any]) -> pyo.ConcreteModel:
    """N1: share variables w_ij = x_ij / d_i in [0, 1]."""
    I, J = list(data["I"]), list(data["J"])
    d, u, f, c = data["d"], data["u"], data["f"], data["c"]
    m = pyo.ConcreteModel(name="F1-base-N1-shares")
    m.I = pyo.Set(initialize=I, ordered=True)
    m.J = pyo.Set(initialize=J, ordered=True)
    m.y = pyo.Var(m.J, domain=pyo.Binary)
    m.w = pyo.Var(m.I, m.J, bounds=(0.0, 1.0))
    m.assign = pyo.Constraint(m.I, rule=lambda m, i: sum(m.w[i, j] for j in m.J) == 1)
    m.cap = pyo.Constraint(m.J, rule=lambda m, j: sum(d[i] * m.w[i, j] for i in m.I) <= u[j] * m.y[j])
    m.lnk = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.w[i, j] <= min(1.0, u[j] / d[i]) * m.y[j])
    m.obj = pyo.Objective(
        expr=sum(f[j] * m.y[j] for j in m.J) + sum(c[i][j] * d[i] * m.w[i, j] for i in m.I for j in m.J),
        sense=pyo.minimize,
    )
    m.d_param = dict(d)  # plain attribute, used by the decision expressions
    return m


def _dec_n1(m: pyo.ConcreteModel) -> dict[str, dict]:
    return {
        "open": {j: m.y[j] for j in m.J},
        "ship": {(i, j): m.d_param[i] * m.w[i, j] for i in m.I for j in m.J},
    }


def _op_n2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N2: (lnk) deleted (weak but correct)."""
    m.lnk.deactivate()


def _op_n5(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N5: redundant loose rows."""
    total = sum(data["d"].values())
    m.loose_lnk = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.x[i, j] <= total * m.y[j])
    m.loose_cap = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= total)


N1 = ModelCandidate(build_model=_build_n1, decision_expressions=_dec_n1)
N2 = _mutant(_op_n2)
N5 = _mutant(_op_n5)

MUTANTS: dict[str, ModelCandidate] = {
    "A1": A1, "A2": A2, "A3": A3, "B1_cap": B1_cap, "B2_link": B2_link,
    "B3": B3, "C1": C1, "C2": C2, "D2": D2, "E1": E1,
}
CONTROLS: dict[str, ModelCandidate] = {"N1": N1, "N2": N2, "N5": N5}
GUARDS: dict[str, ModelCandidate] = {"B2_cap_only": B2_cap_only}
