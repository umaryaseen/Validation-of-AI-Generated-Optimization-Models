"""Mutants and negative controls of F1 (D-004; sites listed in ``experiments/benchmark/f1/mutants.yaml``).

Each mutant is a named variant of a reference builder: the reference model of its specification is built, then
exactly one mutation operator is applied (D-004 rules 1 and 2). Mutants keep the reference variable names, so they
reuse the reference ``decision_expressions``. Module attributes: F1-base mutants keep their G1 names (``A1``, ...);
F1-a/b/c mutants are named ``a_<id>``, ``b_<id>``, ``c_<id>``; registries ``MUTANTS``, ``CONTROLS``, ``GUARDS`` map
spec id -> {id: candidate}.

F1-base (16): A1, A2, A3, B1_cap, B1_dem, B2_link, B3, C1, C2, C2_rot, C3_agg, D2, D3, E1, E2, E3
F1-a (12):    A1, A3, B1_impl, B2_link, C3_pair, D1_rev, D1_two, D2, D3_excl, E1, E2_pair, E3
F1-b (14):    A1, A2, A3, B1_card, B1_min, B2_link, C1_card, C1_min, C2_minrot, C3_agg, D2, D4_eq, E1, E3
F1-c (12):    A1_z, A3_y, B1_cap, B2_link, B3_min2, C1_cap, C2_rot, C3_assign, D4_assign, E1, E2_unit, E3
Controls (each spec): N1 (other variable definition), N2 (weak: (lnk) deleted), N4 (objective in cents, unit factor
100), N5 (redundant loose rows).
Guards (expected decision-equivalent, oracle only): F1-base B2_cap_only (D-004 rule 5); F1-c A1_y_lnk (y relaxed
while z_ij <= y_j with binary z still forces y integral at any optimum with f_j > 0).
"""

from __future__ import annotations

from statistics import fmean
from typing import Any, Callable

import pyomo.environ as pyo

from optval.families import f1_cflp as ref
from optval.interface import ModelCandidate

Operator = Callable[[pyo.ConcreteModel, dict[str, Any]], None]
Builder = Callable[[dict[str, Any]], pyo.ConcreteModel]


def _mutant(op: Operator, builder: Builder = ref.build_model,
            dec: Callable[[pyo.ConcreteModel], dict] = ref.decision_expressions) -> ModelCandidate:
    def build_model(data: dict[str, Any]) -> pyo.ConcreteModel:
        m = builder(data)
        op(m, data)
        return m

    build_model.__doc__ = op.__doc__
    return ModelCandidate(build_model=build_model, decision_expressions=dec)


def _shift(seq: list[str], k: int = 1) -> dict[str, str]:
    """Cyclic shift map: element -> the element k positions later (subtle index misbinding)."""
    return {x: seq[(n + k) % len(seq)] for n, x in enumerate(seq)}


# --------------------------------------------------------------------------------------------------------------------
# Operators on the split-demand models (F1-base, F1-a, F1-b: variables y, x; rows dem, cap, lnk; objective obj)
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


def _op_b1_dem(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1: demand row (dem) deleted."""
    m.dem.deactivate()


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


def _op_c2_rot(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C2 (subtle): (cap) of facility j uses the capacity of the next facility u_{j+1} (cyclic)."""
    u, nxt = data["u"], _shift(list(data["J"]))
    m.cap.deactivate()
    m.cap_rot = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= u[nxt[j]] * m.y[j])


def _op_c3_agg(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C3: (cap) aggregated over facilities (one row sum_ij x_ij <= sum_j u_j y_j instead of one per j)."""
    u = data["u"]
    m.cap.deactivate()
    m.cap_agg = pyo.Constraint(expr=sum(m.x[i, j] for i in m.I for j in m.J) <= sum(u[j] * m.y[j] for j in m.J))


def _op_d2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D2: (lnk) constant min(d_i, u_j) replaced by mean demand (too small for above-average customers)."""
    dbar = fmean(data["d"].values())
    m.lnk.deactivate()
    m.lnk_mean = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.x[i, j] <= dbar * m.y[j])


def _op_d3(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D3: link mis-encoded: closed facilities may ship, open ones may not ((cap) without y_j, x_ij <= M (1 - y_j))."""
    d, u = data["d"], data["u"]
    m.cap.deactivate()
    m.lnk.deactivate()
    m.cap_noy = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= u[j])
    m.lnk_inv = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.x[i, j] <= min(d[i], u[j]) * (1 - m.y[j]))


def _op_e1(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E1: fixed-cost term sum_j f_j y_j dropped from the objective."""
    c = data["c"]
    m.obj.deactivate()
    m.obj_ship = pyo.Objective(expr=sum(c[i][j] * m.x[i, j] for i in m.I for j in m.J), sense=pyo.minimize)


def _op_e2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E2: shipping cost bound to the wrong facility index (c_{i, j+1} for x_ij, cyclic)."""
    f, c, nxt = data["f"], data["c"], _shift(list(data["J"]))
    m.obj.deactivate()
    m.obj_mis = pyo.Objective(
        expr=sum(f[j] * m.y[j] for j in m.J) + sum(c[i][nxt[j]] * m.x[i, j] for i in m.I for j in m.J),
        sense=pyo.minimize)


def _op_e3(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E3: objective sense flipped (maximize)."""
    m.obj.sense = pyo.maximize


def _op_b2_cap_only(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """Guard: y_j removed from (cap) only; (lnk) kept (equivalent by D-004 rule 5)."""
    u = data["u"]
    m.cap.deactivate()
    m.cap_nolink = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= u[j])


# F1-a operators (implication rows m.impl indexed by pairs (a, b))


def _pairs(data: dict[str, Any]) -> list[tuple[str, str]]:
    return [(a, b) for a, b in data["P"]]


def _op_b1_impl(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1 (missing constraint): implication rows deleted."""
    m.impl.deactivate()


def _op_c3_pair(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C3: implication indexed with the wrong facility: y_a <= y_{b'} with b' the facility after b (skipping a)."""
    J = list(data["J"])
    m.impl.deactivate()
    rows = []
    for a, b in _pairs(data):
        k = (J.index(b) + 1) % len(J)
        if J[k] == a:
            k = (k + 1) % len(J)
        rows.append((a, J[k]))
    m.impl_mis = pyo.ConstraintList()
    for a, b2 in rows:
        m.impl_mis.add(m.y[a] <= m.y[b2])


def _op_d1_rev(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D1: implication reversed: y_b <= y_a."""
    m.impl.deactivate()
    m.impl_rev = pyo.Constraint(m.P, rule=lambda m, a, b: m.y[b] <= m.y[a])


def _op_d1_two(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D1: implication made two-way: y_a = y_b."""
    m.impl.deactivate()
    m.impl_eq = pyo.Constraint(m.P, rule=lambda m, a, b: m.y[a] == m.y[b])


def _op_d3_excl(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D3: indicator on the wrong side: y_a <= 1 - y_b (exclusion instead of implication)."""
    m.impl.deactivate()
    m.impl_excl = pyo.Constraint(m.P, rule=lambda m, a, b: m.y[a] <= 1 - m.y[b])


def _op_e2_pair(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E2: fixed costs of the two facilities of each pair swapped in the objective."""
    f, c = dict(data["f"]), data["c"]
    for a, b in _pairs(data):
        f[a], f[b] = data["f"][b], data["f"][a]
    m.obj.deactivate()
    m.obj_mis = pyo.Objective(
        expr=sum(f[j] * m.y[j] for j in m.J) + sum(c[i][j] * m.x[i, j] for i in m.I for j in m.J), sense=pyo.minimize)


# F1-b operators (m.card, m.minship)


def _op_b1_card(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1 (missing constraint): cardinality row deleted."""
    m.card.deactivate()


def _op_b1_min(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1 (missing constraint): minimum-shipment rows deleted."""
    m.minship.deactivate()


def _op_c1_card(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C1: cardinality reversed: sum_j y_j >= K."""
    m.card.deactivate()
    m.card_rev = pyo.Constraint(expr=sum(m.y[j] for j in m.J) >= int(data["K"]))


def _op_c1_min(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C1: minimum shipment reversed: sum_i x_ij <= m_j y_j."""
    mm = data["m"]
    m.minship.deactivate()
    m.minship_rev = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= mm[j] * m.y[j])


def _op_c2_minrot(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C2 (subtle): minimum shipment of j uses m_{j+1} (cyclic)."""
    mm, nxt = data["m"], _shift(list(data["J"]))
    m.minship.deactivate()
    m.minship_rot = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) >= mm[nxt[j]] * m.y[j])


def _op_d4_eq(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D4: "at most K" read as "exactly K": sum_j y_j = K."""
    m.card.deactivate()
    m.card_eq = pyo.Constraint(expr=sum(m.y[j] for j in m.J) == int(data["K"]))


# --------------------------------------------------------------------------------------------------------------------
# Operators on F1-c (variables y, z; rows asg, cap, lnk)
# --------------------------------------------------------------------------------------------------------------------


def _op_c_a1_z(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """A1: assignment z_ij continuous in [0, 1] (demand may be split)."""
    for idx in m.z:
        m.z[idx].domain = pyo.UnitInterval


def _op_c_a1_y(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """Guard (A1 on y): y_j continuous; z_ij <= y_j with binary z keeps every used facility at y_j = 1."""
    for j in m.J:
        m.y[j].domain = pyo.UnitInterval


def _op_c_a3_y(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """A3: y_j general non-negative integer (capacity can be multiplied)."""
    for j in m.J:
        m.y[j].domain = pyo.NonNegativeIntegers


def _op_c_b1_cap(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1: capacity row deleted (z_ij <= y_j remains)."""
    m.cap.deactivate()


def _op_c_b2_link(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B2: whole coupling removed: (cap) without y_j and (lnk) deleted."""
    d, u = data["d"], data["u"]
    m.cap.deactivate()
    m.lnk.deactivate()
    m.cap_noy = pyo.Constraint(m.J, rule=lambda m, j: sum(d[i] * m.z[i, j] for i in m.I) <= u[j])


def _op_c_b3_min2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B3: spurious requirement "open at least two facilities"."""
    m.min2 = pyo.Constraint(expr=sum(m.y[j] for j in m.J) >= 2)


def _op_c_c1_cap(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C1: (cap) reversed: sum_i d_i z_ij >= u_j y_j."""
    d, u = data["d"], data["u"]
    m.cap.deactivate()
    m.cap_rev = pyo.Constraint(m.J, rule=lambda m, j: sum(d[i] * m.z[i, j] for i in m.I) >= u[j] * m.y[j])


def _op_c_c2_rot(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C2 (subtle): (cap) of j uses u_{j+1} (cyclic)."""
    d, u, nxt = data["d"], data["u"], _shift(list(data["J"]))
    m.cap.deactivate()
    m.cap_rot = pyo.Constraint(m.J, rule=lambda m, j: sum(d[i] * m.z[i, j] for i in m.I) <= u[nxt[j]] * m.y[j])


def _op_c_c3_assign(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C3: assignment row indexed by facility instead of customer: sum_i z_ij = 1 for all j."""
    m.asg.deactivate()
    m.asg_j = pyo.Constraint(m.J, rule=lambda m, j: sum(m.z[i, j] for i in m.I) == 1)


def _op_c_d4_assign(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D4: "exactly one facility" read as "at most one": sum_j z_ij <= 1."""
    m.asg.deactivate()
    m.asg_le = pyo.Constraint(m.I, rule=lambda m, i: sum(m.z[i, j] for j in m.J) <= 1)


def _op_c_e1(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E1: fixed-cost term dropped."""
    c, d = data["c"], data["d"]
    m.obj.deactivate()
    m.obj_serve = pyo.Objective(expr=sum(c[i][j] * d[i] * m.z[i, j] for i in m.I for j in m.J), sense=pyo.minimize)


def _op_c_e2_unit(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E2 (unit): unit cost c_ij charged once per assignment instead of per unit (c_ij z_ij, d_i missing)."""
    f, c = data["f"], data["c"]
    m.obj.deactivate()
    m.obj_unit = pyo.Objective(expr=sum(f[j] * m.y[j] for j in m.J) + sum(c[i][j] * m.z[i, j] for i in m.I for j in m.J),
                               sense=pyo.minimize)


# --------------------------------------------------------------------------------------------------------------------
# Negative controls
# --------------------------------------------------------------------------------------------------------------------


def _build_n1(data: dict[str, Any], variant: str = "F1-base") -> pyo.ConcreteModel:
    """N1: share variables w_ij = x_ij / d_i in [0, 1] (plus the variant's side rows on y and on d_i w_ij)."""
    I, J = list(data["I"]), list(data["J"])
    d, u, f, c = data["d"], data["u"], data["f"], data["c"]
    m = pyo.ConcreteModel(name=f"{variant}-N1-shares")
    m.I = pyo.Set(initialize=I, ordered=True)
    m.J = pyo.Set(initialize=J, ordered=True)
    m.y = pyo.Var(m.J, domain=pyo.Binary)
    m.w = pyo.Var(m.I, m.J, bounds=(0.0, 1.0))
    m.assign = pyo.Constraint(m.I, rule=lambda m, i: sum(m.w[i, j] for j in m.J) == 1)
    m.cap = pyo.Constraint(m.J, rule=lambda m, j: sum(d[i] * m.w[i, j] for i in m.I) <= u[j] * m.y[j])
    m.lnk = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.w[i, j] <= min(1.0, u[j] / d[i]) * m.y[j])
    if variant == "F1-a":
        m.impl = pyo.ConstraintList()
        for a, b in data["P"]:
            m.impl.add(m.y[a] <= m.y[b])
    if variant == "F1-b":
        mm = data["m"]
        m.card = pyo.Constraint(expr=sum(m.y[j] for j in m.J) <= int(data["K"]))
        m.minship = pyo.Constraint(m.J, rule=lambda m, j: sum(d[i] * m.w[i, j] for i in m.I) >= mm[j] * m.y[j])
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


def _build_n1_c(data: dict[str, Any]) -> pyo.ConcreteModel:
    """N1 for F1-c: complement binaries (closed_j = 1 - y_j, unserved_ij = 1 - z_ij)."""
    I, J = list(data["I"]), list(data["J"])
    d, u, f, c = data["d"], data["u"], data["f"], data["c"]
    m = pyo.ConcreteModel(name="F1-c-N1-complement")
    m.I = pyo.Set(initialize=I, ordered=True)
    m.J = pyo.Set(initialize=J, ordered=True)
    m.closed = pyo.Var(m.J, domain=pyo.Binary)
    m.unserved = pyo.Var(m.I, m.J, domain=pyo.Binary)
    m.asg = pyo.Constraint(m.I, rule=lambda m, i: sum(m.unserved[i, j] for j in m.J) == len(J) - 1)
    m.cap = pyo.Constraint(m.J, rule=lambda m, j: sum(d[i] * (1 - m.unserved[i, j]) for i in m.I) <= u[j] * (1 - m.closed[j]))
    m.lnk = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.closed[j] <= m.unserved[i, j])
    m.obj = pyo.Objective(
        expr=sum(f[j] * (1 - m.closed[j]) for j in m.J) + sum(c[i][j] * d[i] * (1 - m.unserved[i, j]) for i in m.I for j in m.J),
        sense=pyo.minimize,
    )
    return m


def _dec_n1_c(m: pyo.ConcreteModel) -> dict[str, dict]:
    return {
        "open": {j: 1 - m.closed[j] for j in m.J},
        "assign": {(i, j): 1 - m.unserved[i, j] for i in m.I for j in m.J},
    }


def _op_n2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N2: (lnk) deleted (weak but correct)."""
    m.lnk.deactivate()


def _op_n4(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N4: objective expressed in cents (x 100); declared unit factor 100 in the benchmark metadata."""
    expr = m.obj.expr
    m.obj.deactivate()
    m.obj_cents = pyo.Objective(expr=100.0 * expr, sense=pyo.minimize)


def _op_n5(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N5: redundant loose rows (valid at every feasible point)."""
    total = sum(data["d"].values())
    m.loose_lnk = pyo.Constraint(m.I, m.J, rule=lambda m, i, j: m.x[i, j] <= total * m.y[j])
    m.loose_cap = pyo.Constraint(m.J, rule=lambda m, j: sum(m.x[i, j] for i in m.I) <= total)
    if hasattr(m, "impl"):
        m.loose_impl = pyo.Constraint(m.P, rule=lambda m, a, b: m.y[a] <= 1)
    if hasattr(m, "card"):
        m.loose_card = pyo.Constraint(expr=sum(m.y[j] for j in m.J) <= len(data["J"]))


def _op_n5_c(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N5 for F1-c: sum_i z_ij <= |I| y_j and sum_j y_j >= 1 (both implied by asg and lnk)."""
    n_i = len(data["I"])
    m.loose_cnt = pyo.Constraint(m.J, rule=lambda m, j: sum(m.z[i, j] for i in m.I) <= n_i * m.y[j])
    m.loose_one = pyo.Constraint(expr=sum(m.y[j] for j in m.J) >= 1)


# --------------------------------------------------------------------------------------------------------------------
# Registries
# --------------------------------------------------------------------------------------------------------------------

_BUILD = {"F1-base": ref.build_model, "F1-a": ref.build_a, "F1-b": ref.build_b, "F1-c": ref.build_c}

_OPS: dict[str, dict[str, Operator]] = {
    "F1-base": {
        "A1": _op_a1, "A2": _op_a2, "A3": _op_a3, "B1_cap": _op_b1_cap, "B1_dem": _op_b1_dem,
        "B2_link": _op_b2_link, "B3": _op_b3, "C1": _op_c1, "C2": _op_c2, "C2_rot": _op_c2_rot,
        "C3_agg": _op_c3_agg, "D2": _op_d2, "D3": _op_d3, "E1": _op_e1, "E2": _op_e2, "E3": _op_e3,
    },
    "F1-a": {
        "A1": _op_a1, "A3": _op_a3, "B1_impl": _op_b1_impl, "B2_link": _op_b2_link, "C3_pair": _op_c3_pair,
        "D1_rev": _op_d1_rev, "D1_two": _op_d1_two, "D2": _op_d2, "D3_excl": _op_d3_excl, "E1": _op_e1,
        "E2_pair": _op_e2_pair, "E3": _op_e3,
    },
    "F1-b": {
        "A1": _op_a1, "A2": _op_a2, "A3": _op_a3, "B1_card": _op_b1_card, "B1_min": _op_b1_min,
        "B2_link": _op_b2_link, "C1_card": _op_c1_card, "C1_min": _op_c1_min, "C2_minrot": _op_c2_minrot,
        "C3_agg": _op_c3_agg, "D2": _op_d2, "D4_eq": _op_d4_eq, "E1": _op_e1, "E3": _op_e3,
    },
    "F1-c": {
        "A1_z": _op_c_a1_z, "A3_y": _op_c_a3_y, "B1_cap": _op_c_b1_cap, "B2_link": _op_c_b2_link,
        "B3_min2": _op_c_b3_min2, "C1_cap": _op_c_c1_cap, "C2_rot": _op_c_c2_rot, "C3_assign": _op_c_c3_assign,
        "D4_assign": _op_c_d4_assign, "E1": _op_c_e1, "E2_unit": _op_c_e2_unit, "E3": _op_e3,
    },
}

_TAG = {"F1-base": "", "F1-a": "a_", "F1-b": "b_", "F1-c": "c_"}


def _dec(spec: str) -> Callable[[pyo.ConcreteModel], dict]:
    return ref.decision_expressions_c if spec == "F1-c" else ref.decision_expressions


MUTANTS: dict[str, dict[str, ModelCandidate]] = {
    spec: {mid: _mutant(op, _BUILD[spec], _dec(spec)) for mid, op in ops.items()} for spec, ops in _OPS.items()
}


def _n1(spec: str) -> ModelCandidate:
    if spec == "F1-c":
        return ModelCandidate(build_model=_build_n1_c, decision_expressions=_dec_n1_c)
    return ModelCandidate(build_model=lambda data, _s=spec: _build_n1(data, _s), decision_expressions=_dec_n1)


CONTROLS: dict[str, dict[str, ModelCandidate]] = {
    spec: {
        "N1": _n1(spec),
        "N2": _mutant(_op_n2, _BUILD[spec], _dec(spec)),
        "N4": _mutant(_op_n4, _BUILD[spec], _dec(spec)),
        "N5": _mutant(_op_n5_c if spec == "F1-c" else _op_n5, _BUILD[spec], _dec(spec)),
    }
    for spec in _OPS
}

GUARDS: dict[str, dict[str, ModelCandidate]] = {
    "F1-base": {"B2_cap_only": _mutant(_op_b2_cap_only)},
    "F1-c": {"A1_y_lnk": _mutant(_op_c_a1_y, ref.build_c, ref.decision_expressions_c)},
}

# Module attributes for ``load_candidate("optval.mutants.f1_mutants:<name>")``: F1-base keeps the G1 names.
for _spec, _reg in list(MUTANTS.items()) + list(CONTROLS.items()) + list(GUARDS.items()):
    for _mid, _cand in _reg.items():
        globals()[_TAG[_spec] + _mid] = _cand
