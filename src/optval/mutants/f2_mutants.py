"""Mutants and negative controls of F2 (D-004; sites listed in ``experiments/benchmark/f2/mutants.yaml``).

Each mutant builds the reference model of its specification and applies exactly one mutation operator (D-004 rules
1 and 2). Module attributes are named ``<tag>_<id>`` with tag ``base``, ``a``, ``b``, ``c``; registries ``MUTANTS``,
``CONTROLS`` map spec id -> {id: candidate}.

F2-base (16): A1, A2, A3_inv, B1_cap, B2_set, B3_inv, C1_cap, C2_rot, C3_off, C3_I0, C3_cap, D2_dem, D3, E1_setup,
              E2_hq, E3
F2-a (12):    A1, A3_inv, B1_lot, B2_set, C1_lot, C2_lot, C3_I0, D2_tight, D3_lot, E1_hold, E2_srot, E3
F2-b (12):    A1, A3_inv, B1_inc, B2_set, C1_cap, C2_rot, C3_inc_t, D2_dem, D3_inc, D4_xor, E1_setup, E3
F2-c (12):    A1, A2, B1_card, B2_set, C1_card, C3_card, C3_I0, D2_dem, D4_eq, E1_hold, E2_hq, E3
Controls: N1 (cumulative production form, no inventory variables), N2 (loose setup constant max_t C_t / a_p),
N3 (demand-tightened setup constant min(C_t / a_p, sum_{tau >= t} d_p,tau); F2-base only, optimality-preserving
tightening), N4 (objective in cents, unit factor 100), N5 (redundant rows) on every spec.
D2_tight on F2-a uses the same demand-tightened constant as N3: with a minimum lot L_p above the remaining demand it
removes the only feasible or the only optimal plans (D-003 note), so it is a real D2 error there.
"""

from __future__ import annotations

from typing import Any, Callable

import pyomo.environ as pyo

from optval.families import f2_clsp as ref
from optval.interface import ModelCandidate

Operator = Callable[[pyo.ConcreteModel, dict[str, Any]], None]


def _mutant(op: Operator, builder: Callable[[dict[str, Any]], pyo.ConcreteModel]) -> ModelCandidate:
    def build_model(data: dict[str, Any]) -> pyo.ConcreteModel:
        m = builder(data)
        op(m, data)
        return m

    build_model.__doc__ = op.__doc__
    return ModelCandidate(build_model=build_model, decision_expressions=ref.decision_expressions)


def _shift(seq: list[str], k: int = 1) -> dict[str, str]:
    return {x: seq[(n + k) % len(seq)] for n, x in enumerate(seq)}


def _remaining(data: dict[str, Any]) -> dict[tuple[str, str], float]:
    """sum_{tau >= t} d_p,tau."""
    T = list(data["T"])
    out: dict[tuple[str, str], float] = {}
    for p in data["P"]:
        acc = 0.0
        for t in reversed(T):
            acc += data["d"][p][t]
            out[(p, t)] = acc
    return out


# --------------------------------------------------------------------------------------------------------------------
# Operators (reference variables q, inv, z; rows bal, cap, set; variant rows lot, inc, card; objective obj)
# --------------------------------------------------------------------------------------------------------------------


def _op_a1(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """A1: setup z_pt continuous in [0, 1]."""
    for idx in m.z:
        m.z[idx].domain = pyo.UnitInterval


def _op_a2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """A2: production q_pt integer."""
    for idx in m.q:
        m.q[idx].domain = pyo.NonNegativeIntegers


def _op_a3_inv(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """A3: non-negativity of inventory dropped (backlogging becomes possible)."""
    for idx in m.inv:
        m.inv[idx].domain = pyo.Reals


def _op_b1_cap(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1: capacity rows deleted."""
    m.cap.deactivate()


def _op_b2_set(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B2: setup link (set) deleted (the only row coupling q_pt to z_pt in F2-base, b, c; D-004 rule 5)."""
    m.set.deactivate()


def _op_b3_inv(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B3: spurious rule "stock may not exceed next period's demand" (inv_pt <= d_p,t+1; no end stock)."""
    T, d = list(data["T"]), data["d"]
    m.inv_cap = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.inv[p, t] <= (
        d[p][T[T.index(t) + 1]] if T.index(t) + 1 < len(T) else 0.0))


def _op_c1_cap(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C1: capacity reversed: sum_p a_p q_pt >= C_t."""
    a, C = data["a"], data["C"]
    m.cap.deactivate()
    m.cap_rev = pyo.Constraint(m.T, rule=lambda m, t: sum(a[p] * m.q[p, t] for p in m.P) >= C[t])


def _op_c2_rot(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C2 (subtle): capacity use of item p bound to a_{p+1} (cyclic)."""
    a, C, nxt = data["a"], data["C"], _shift(list(data["P"]))
    m.cap.deactivate()
    m.cap_rot = pyo.Constraint(m.T, rule=lambda m, t: sum(a[nxt[p]] * m.q[p, t] for p in m.P) <= C[t])


def _op_c3_off(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C3 (off-by-one): production enters the balance one period late: inv_pt = inv_p,t-1 + q_p,t-1 - d_pt."""
    T, d = list(data["T"]), data["d"]
    m.bal.deactivate()

    def rule(m: pyo.ConcreteModel, p: str, t: str) -> Any:
        k = T.index(t)
        q_prev = m.q[p, T[k - 1]] if k > 0 else 0.0
        return ref.prev_inv(m, data, p, t) + q_prev - d[p][t] == m.inv[p, t]

    m.bal_off = pyo.Constraint(m.P, m.T, rule=rule)


def _op_c3_i0(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C3 (boundary): initial inventory dropped (inv_p,0 = 0)."""
    T, d = list(data["T"]), data["d"]
    m.bal.deactivate()
    m.bal_noi0 = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: (
        0.0 if T.index(t) == 0 else m.inv[p, T[T.index(t) - 1]]) + m.q[p, t] - d[p][t] == m.inv[p, t])


def _op_c3_cap(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C3 (aggregation): capacity per item (a_p q_pt <= C_t for each p) instead of summed over items."""
    a, C = data["a"], data["C"]
    m.cap.deactivate()
    m.cap_item = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: a[p] * m.q[p, t] <= C[t])


def _op_d2_dem(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D2: setup constant = period demand: q_pt <= d_pt z_pt (no production ahead of demand)."""
    d = data["d"]
    m.set.deactivate()
    m.set_dem = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] <= d[p][t] * m.z[p, t])


def _op_d2_tight(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D2 (F2-a): demand-tightened setup constant min(C_t / a_p, remaining demand), invalid with minimum lots."""
    a, C, rem = data["a"], data["C"], _remaining(data)
    m.set.deactivate()
    m.set_tight = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] <= min(C[t] / a[p], rem[(p, t)]) * m.z[p, t])


def _op_d3(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D3: indicator on the wrong side: q_pt <= (C_t / a_p)(1 - z_pt)."""
    a, C = data["a"], data["C"]
    m.set.deactivate()
    m.set_inv = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] <= (C[t] / a[p]) * (1 - m.z[p, t]))


def _obj(m: pyo.ConcreteModel, data: dict[str, Any], s: dict[str, float] | None = None, h_on_q: bool = False,
         setup: bool = True, hold: bool = True) -> None:
    s = s or data["s"]
    h = data["h"]
    m.obj.deactivate()
    hold_var = m.q if h_on_q else m.inv
    m.obj_mut = pyo.Objective(expr=sum((s[p] * m.z[p, t] if setup else 0.0) + (h[p] * hold_var[p, t] if hold else 0.0)
                                       for p in m.P for t in m.T), sense=pyo.minimize)


def _op_e1_setup(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E1: setup-cost term dropped."""
    _obj(m, data, setup=False)


def _op_e1_hold(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E1: holding-cost term dropped."""
    _obj(m, data, hold=False)


def _op_e2_hq(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E2: holding cost applied to production q_pt instead of inventory (D-004 example)."""
    _obj(m, data, h_on_q=True)


def _op_e2_srot(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E2: setup cost of item p bound to s_{p+1} (cyclic)."""
    nxt = _shift(list(data["P"]))
    _obj(m, data, s={p: data["s"][nxt[p]] for p in data["P"]})


def _op_e3(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """E3: objective sense flipped (maximize)."""
    m.obj.sense = pyo.maximize


# F2-a (m.lot)


def _op_b1_lot(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1 (missing constraint): minimum-lot rows deleted."""
    m.lot.deactivate()


def _op_c1_lot(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C1: minimum lot reversed: q_pt <= L_p z_pt."""
    L = data["L"]
    m.lot.deactivate()
    m.lot_rev = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] <= L[p] * m.z[p, t])


def _op_c2_lot(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C2 (subtle): minimum lot of p bound to L_{p+1} (cyclic)."""
    L, nxt = data["L"], _shift(list(data["P"]))
    m.lot.deactivate()
    m.lot_rot = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] >= L[nxt[p]] * m.z[p, t])


def _op_d3_lot(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D3: minimum lot with the indicator on the wrong side: q_pt >= L_p (1 - z_pt)."""
    L = data["L"]
    m.lot.deactivate()
    m.lot_inv = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] >= L[p] * (1 - m.z[p, t]))


# F2-b (m.inc over (p, r) in Q and t)


def _op_b1_inc(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1 (missing constraint): incompatibility rows deleted."""
    m.inc.deactivate()


def _op_c3_inc_t(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C3 (index): incompatibility across adjacent periods: z_pt + z_r,t+1 <= 1 (instead of the same period)."""
    T = list(data["T"])
    m.inc.deactivate()
    m.inc_shift = pyo.ConstraintList()
    for p, r in data["Q"]:
        for k in range(len(T) - 1):
            m.inc_shift.add(m.z[p, T[k]] + m.z[r, T[k + 1]] <= 1)


def _op_d3_inc(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D3: exclusion encoded with the indicator on the wrong side: z_pt <= z_rt (instead of z_pt <= 1 - z_rt)."""
    m.inc.deactivate()
    m.inc_imp = pyo.Constraint(m.Q, m.T, rule=lambda m, p, r, t: m.z[p, t] <= m.z[r, t])


def _op_d4_xor(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D4: "not both" read as "exactly one": z_pt + z_rt = 1 (D-004 example)."""
    m.inc.deactivate()
    m.inc_xor = pyo.Constraint(m.Q, m.T, rule=lambda m, p, r, t: m.z[p, t] + m.z[r, t] == 1)


# F2-c (m.card over t)


def _op_b1_card(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """B1 (missing constraint): setup-limit rows deleted."""
    m.card.deactivate()


def _op_c1_card(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C1: setup limit reversed: sum_p z_pt >= S."""
    S = int(data["S"])
    m.card.deactivate()
    m.card_rev = pyo.Constraint(m.T, rule=lambda m, t: sum(m.z[p, t] for p in m.P) >= S)


def _op_c3_card(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """C3 (aggregation): setup limit summed over all periods (one row) instead of one row per period."""
    S = int(data["S"])
    m.card.deactivate()
    m.card_all = pyo.Constraint(expr=sum(m.z[p, t] for p in m.P for t in m.T) <= S)


def _op_d4_eq(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """D4: "at most S" read as "exactly S": sum_p z_pt = S."""
    S = int(data["S"])
    m.card.deactivate()
    m.card_eq = pyo.Constraint(m.T, rule=lambda m, t: sum(m.z[p, t] for p in m.P) == S)


# --------------------------------------------------------------------------------------------------------------------
# Negative controls
# --------------------------------------------------------------------------------------------------------------------


def _build_n1(data: dict[str, Any], variant: str) -> pyo.ConcreteModel:
    """N1: cumulative production form; inventory eliminated: I0_p + sum_{tau <= t} (q_p,tau - d_p,tau) >= 0."""
    P, T = list(data["P"]), list(data["T"])
    d, h, s, a, C, I0 = data["d"], data["h"], data["s"], data["a"], data["C"], data["I0"]
    m = pyo.ConcreteModel(name=f"{variant}-N1-cumulative")
    m.P = pyo.Set(initialize=P, ordered=True)
    m.T = pyo.Set(initialize=T, ordered=True)
    m.q = pyo.Var(m.P, m.T, domain=pyo.NonNegativeReals)
    m.z = pyo.Var(m.P, m.T, domain=pyo.Binary)
    cumd = {(p, T[k]): sum(d[p][T[x]] for x in range(k + 1)) for p in P for k in range(len(T))}

    def stock(m: pyo.ConcreteModel, p: str, t: str) -> Any:
        k = T.index(t)
        return I0[p] + sum(m.q[p, T[x]] for x in range(k + 1)) - cumd[(p, t)]

    m.stock_expr = stock  # plain attribute used by the decision expressions
    m.cum = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: stock(m, p, t) >= 0)
    m.cap = pyo.Constraint(m.T, rule=lambda m, t: sum(a[p] * m.q[p, t] for p in m.P) <= C[t])
    m.set = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] <= (C[t] / a[p]) * m.z[p, t])
    if variant == "F2-a":
        m.lot = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] >= data["L"][p] * m.z[p, t])
    if variant == "F2-b":
        m.inc = pyo.ConstraintList()
        for p, r in data["Q"]:
            for t in T:
                m.inc.add(m.z[p, t] + m.z[r, t] <= 1)
    if variant == "F2-c":
        m.card = pyo.Constraint(m.T, rule=lambda m, t: sum(m.z[p, t] for p in m.P) <= int(data["S"]))
    m.obj = pyo.Objective(expr=sum(s[p] * m.z[p, t] + h[p] * stock(m, p, t) for p in m.P for t in m.T),
                          sense=pyo.minimize)
    return m


def _dec_n1(m: pyo.ConcreteModel) -> dict[str, dict]:
    return {
        "prod": {(p, t): m.q[p, t] for p in m.P for t in m.T},
        "inv": {(p, t): m.stock_expr(m, p, t) for p in m.P for t in m.T},
        "setup": {(p, t): m.z[p, t] for p in m.P for t in m.T},
    }


def _op_n2(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N2: loose but valid setup constant max_t C_t / a_p (weak but correct)."""
    a, C = data["a"], data["C"]
    big = {p: max(C[t] for t in data["T"]) / a[p] for p in data["P"]}
    m.set.deactivate()
    m.set_loose = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] <= big[p] * m.z[p, t])


def _op_n3(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N3 (F2-base only): demand-tightened setup constant min(C_t / a_p, sum_{tau >= t} d_p,tau). Removes feasible
    plans that overproduce, keeps an optimal plan (holding cost >= 0): decision-equivalent, region-different."""
    _op_d2_tight(m, data)


def _op_n4(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N4: objective expressed in cents (x 100); declared unit factor 100."""
    expr = m.obj.expr
    m.obj.deactivate()
    m.obj_cents = pyo.Objective(expr=100.0 * expr, sense=pyo.minimize)


def _op_n5(m: pyo.ConcreteModel, data: dict[str, Any]) -> None:
    """N5: redundant rows sum_t q_pt <= sum_t C_t / a_p and inv_pt <= I0_p + sum_{tau <= t} C_tau / a_p."""
    T, a, C, I0 = list(data["T"]), data["a"], data["C"], data["I0"]
    m.loose_total = pyo.Constraint(m.P, rule=lambda m, p: sum(m.q[p, t] for t in m.T) <= sum(C[t] for t in T) / a[p])
    m.loose_inv = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.inv[p, t] <= I0[p] + sum(
        C[T[x]] for x in range(T.index(t) + 1)) / a[p])


# --------------------------------------------------------------------------------------------------------------------
# Registries
# --------------------------------------------------------------------------------------------------------------------

_BUILD = {"F2-base": ref.build_model, "F2-a": ref.build_a, "F2-b": ref.build_b, "F2-c": ref.build_c}

_OPS: dict[str, dict[str, Operator]] = {
    "F2-base": {
        "A1": _op_a1, "A2": _op_a2, "A3_inv": _op_a3_inv, "B1_cap": _op_b1_cap, "B2_set": _op_b2_set,
        "B3_inv": _op_b3_inv, "C1_cap": _op_c1_cap, "C2_rot": _op_c2_rot, "C3_off": _op_c3_off, "C3_I0": _op_c3_i0,
        "C3_cap": _op_c3_cap, "D2_dem": _op_d2_dem, "D3": _op_d3, "E1_setup": _op_e1_setup, "E2_hq": _op_e2_hq,
        "E3": _op_e3,
    },
    "F2-a": {
        "A1": _op_a1, "A3_inv": _op_a3_inv, "B1_lot": _op_b1_lot, "B2_set": _op_b2_set, "C1_lot": _op_c1_lot,
        "C2_lot": _op_c2_lot, "C3_I0": _op_c3_i0, "D2_tight": _op_d2_tight, "D3_lot": _op_d3_lot,
        "E1_hold": _op_e1_hold, "E2_srot": _op_e2_srot, "E3": _op_e3,
    },
    "F2-b": {
        "A1": _op_a1, "A3_inv": _op_a3_inv, "B1_inc": _op_b1_inc, "B2_set": _op_b2_set, "C1_cap": _op_c1_cap,
        "C2_rot": _op_c2_rot, "C3_inc_t": _op_c3_inc_t, "D2_dem": _op_d2_dem, "D3_inc": _op_d3_inc,
        "D4_xor": _op_d4_xor, "E1_setup": _op_e1_setup, "E3": _op_e3,
    },
    "F2-c": {
        "A1": _op_a1, "A2": _op_a2, "B1_card": _op_b1_card, "B2_set": _op_b2_set, "C1_card": _op_c1_card,
        "C3_card": _op_c3_card, "C3_I0": _op_c3_i0, "D2_dem": _op_d2_dem, "D4_eq": _op_d4_eq,
        "E1_hold": _op_e1_hold, "E2_hq": _op_e2_hq, "E3": _op_e3,
    },
}

_TAG = {"F2-base": "base_", "F2-a": "a_", "F2-b": "b_", "F2-c": "c_"}

MUTANTS: dict[str, dict[str, ModelCandidate]] = {
    spec: {mid: _mutant(op, _BUILD[spec]) for mid, op in ops.items()} for spec, ops in _OPS.items()
}

CONTROLS: dict[str, dict[str, ModelCandidate]] = {}
for _spec in _OPS:
    CONTROLS[_spec] = {
        "N1": ModelCandidate(build_model=lambda data, _s=_spec: _build_n1(data, _s), decision_expressions=_dec_n1),
        "N2": _mutant(_op_n2, _BUILD[_spec]),
        **({"N3": _mutant(_op_n3, _BUILD[_spec])} if _spec == "F2-base" else {}),
        "N4": _mutant(_op_n4, _BUILD[_spec]),
        "N5": _mutant(_op_n5, _BUILD[_spec]),
    }

GUARDS: dict[str, dict[str, ModelCandidate]] = {}

for _spec, _reg in list(MUTANTS.items()) + list(CONTROLS.items()):
    for _mid, _cand in _reg.items():
        globals()[_TAG[_spec] + _mid] = _cand
