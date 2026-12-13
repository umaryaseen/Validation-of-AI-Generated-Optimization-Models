"""F2: multi-item capacitated lot sizing with setups (D-003, section F2). Four MUST specifications.

Sets
    P   items (``data["P"]``, list of str)
    T   periods (``data["T"]``, list of str in time order; position k = 1..n)
Parameters (all specifications)
    d_pt  >= 0   demand of item p in period t                 (``data["d"][p][t]``)
    h_p   >= 0   holding cost per unit and period             (``data["h"][p]``)
    s_p   >= 0   setup cost per setup                         (``data["s"][p]``)
    a_p   >  0   capacity use per unit produced               (``data["a"][p]``)
    C_t   >  0   capacity of period t                         (``data["C"][t]``)
    I0_p  >= 0   initial inventory of item p                  (``data["I0"][p]``)
Additional parameters
    F2-a   L_p >= 0   minimum lot size when item p is produced            (``data["L"][p]``)
    F2-b   Q          list of pairs [p, r] that cannot both be set up in the same period (``data["Q"]``)
    F2-c   S          maximum number of setups per period, integer >= 1   (``data["S"]``)
Variables
    q_pt   >= 0       production of p in t (continuous)
    inv_pt >= 0       inventory of p at the end of t (continuous)
    z_pt   in {0, 1}  setup of p in t
Objective
    minimize  sum_p sum_t (s_p z_pt + h_p inv_pt)        (no production cost)
Constraints, F2-base
    (bal)  inv_{p,t-1} + q_pt - d_pt = inv_pt      for all p, t, with inv_{p,0} = I0_p
    (cap)  sum_p a_p q_pt <= C_t                    for all t
    (set)  q_pt <= (C_t / a_p) z_pt                 for all p, t
F2-a = F2-base plus  (lot)  q_pt >= L_p z_pt                    for all p, t
F2-b = F2-base plus  (inc)  z_pt + z_rt <= 1                    for all (p, r) in Q, t
F2-c = F2-base plus  (card) sum_p z_pt <= S                     for all t
Assumptions
    No backlogging, no production cost, no setup carry-over, inventory cannot be disposed of. The instance generator
    guarantees feasibility: F2-base by cumulative capacity covering cumulative net demand in capacity units (exact for
    one shared resource); F2-a/b/c by a constructive witness plan that respects every side constraint (checked by
    ``witness_plan``).

Input format: JSON-compatible dict with the keys above (d is nested d[p][t]; Q is a list of lists).
Output format (decision names fixed by the specification, D-003 item 1):
    prod[p,t]   production q_pt      for every (p, t) in P x T
    inv[p,t]    end inventory inv_pt for every (p, t) in P x T
    setup[p,t]  setup z_pt (0 or 1)  for every (p, t) in P x T
"""

from __future__ import annotations

from typing import Any, Callable

import pyomo.environ as pyo

from optval.interface import ModelCandidate
from optval.types import Decisions, Family, RequirementGroup, Row

SPEC_IDS = ("F2-base", "F2-a", "F2-b", "F2-c")
DECISION_NAMES = ("prod", "inv", "setup")

_COMMON_TEXT = """\
A plant produces several items on one shared resource over a planning horizon of consecutive periods.
Item p has demand d_pt in period t, which must be met in that period from production or from stock; backlogging is
not allowed. Item p starts with an initial inventory I0_p. Units left at the end of a period are carried to the next
period at a holding cost h_p per unit; stock cannot be discarded. Producing one unit of p uses a_p units of the
resource, and the resource has capacity C_t in period t. An item can be produced in a period only if it is set up in
that period, which costs s_p per setup; setups do not carry over between periods. There is no production cost, and
quantities need not be integers.
"""

_REPORT = """\
Report prod[p,t] (quantity produced), inv[p,t] (inventory at the end of period t) and setup[p,t] (1 if item p is set
up in period t, else 0) for every item and period.
"""

SPEC_TEXTS: dict[str, str] = {
    "F2-base": _COMMON_TEXT + """\
Choose a production plan that minimizes total setup and holding cost.
""" + _REPORT,
    "F2-a": _COMMON_TEXT + """\
In addition, whenever item p is produced in a period, at least L_p units must be produced in that period (minimum
lot size). Choose a production plan that minimizes total setup and holding cost.
""" + _REPORT,
    "F2-b": _COMMON_TEXT + """\
In addition, for every pair (p, r) in the list Q, items p and r cannot both be set up in the same period (either one
alone is allowed). Choose a production plan that minimizes total setup and holding cost.
""" + _REPORT,
    "F2-c": _COMMON_TEXT + """\
In addition, at most S items can be set up in any one period. Choose a production plan that minimizes total setup
and holding cost.
""" + _REPORT,
}

DATA_SCHEMA: dict[str, str] = {
    "P": "list[str]: item identifiers",
    "T": "list[str]: period identifiers in time order",
    "d": "dict[str, dict[str, float]]: demand d[p][t] >= 0",
    "h": "dict[str, float]: holding cost per unit and period, >= 0",
    "s": "dict[str, float]: setup cost, >= 0",
    "a": "dict[str, float]: capacity use per unit, > 0",
    "C": "dict[str, float]: capacity per period, > 0",
    "I0": "dict[str, float]: initial inventory, >= 0",
    "L": "F2-a only. dict[str, float]: minimum lot size, >= 0",
    "Q": "F2-b only. list[list[str, str]]: incompatible item pairs",
    "S": "F2-c only. int >= 1: maximum number of setups per period",
}


# ---------------------------------------------------------------------------------------------------------------------
# Feasibility certificates (used by the generator and by validate_*)
# ---------------------------------------------------------------------------------------------------------------------


def cumulative_requirement(data: dict[str, Any]) -> list[float]:
    """R(t) = sum_p a_p max(0, sum_{tau <= t} d_p,tau - I0_p): cumulative net demand in capacity units."""
    out: list[float] = []
    cum = {p: 0.0 for p in data["P"]}
    for t in data["T"]:
        for p in data["P"]:
            cum[p] += data["d"][p][t]
        out.append(sum(data["a"][p] * max(0.0, cum[p] - data["I0"][p]) for p in data["P"]))
    return out


def cumulative_ok(data: dict[str, Any], eps: float = 1e-9) -> bool:
    """F2-base feasibility (exact for one shared resource and no setup times): cumulative capacity >= R(t)."""
    capsum = 0.0
    for t, r in zip(data["T"], cumulative_requirement(data)):
        capsum += data["C"][t]
        if capsum < r - eps * max(1.0, r):
            return False
    return True


def setup_groups(data: dict[str, Any], spec_id: str) -> list[list[str]]:
    """Groups of items that may be set up together in one period, cycled over the periods by the witness plan.

    F2-b: greedy colouring of the conflict graph Q (items in a group are pairwise compatible); items in no pair are
    added to every group. F2-c: consecutive chunks of at most S items. Otherwise one group with all items."""
    P = list(data["P"])
    if spec_id == "F2-b":
        conflict = {p: set() for p in P}
        for p, r in data["Q"]:
            conflict[p].add(r)
            conflict[r].add(p)
        paired = [p for p in P if conflict[p]]
        free = [p for p in P if not conflict[p]]
        colours: list[list[str]] = []
        for p in paired:
            for g in colours:
                if not (conflict[p] & set(g)):
                    g.append(p)
                    break
            else:
                colours.append([p])
        return [g + free for g in colours] if colours else [free]
    if spec_id == "F2-c":
        S = int(data["S"])
        return [P[k : k + S] for k in range(0, len(P), S)]
    return [P]


def witness_plan(data: dict[str, Any], spec_id: str) -> dict[str, dict[str, float]] | None:
    """Constructive witness: item p may be set up in period k iff p is in group ``k mod G``; in such a period it
    produces what it needs until its next allowed period (at least L_p in F2-a). Returns the lots, or ``None`` if
    initial inventory does not cover the demand before an item's first allowed period. The lots ignore capacity; the
    generator raises C_t to the witness load where needed, and ``witness_ok`` checks capacity."""
    T, P = list(data["T"]), list(data["P"])
    groups = setup_groups(data, spec_id)
    G = len(groups)
    L = data.get("L", {}) if spec_id == "F2-a" else {}
    lots: dict[str, dict[str, float]] = {p: {t: 0.0 for t in T} for p in P}
    for p in P:
        allowed = [k for k in range(len(T)) if p in groups[k % G]]
        inv = float(data["I0"][p])
        for k, t in enumerate(T):
            if k in allowed:
                nxt = next((a for a in allowed if a > k), len(T))
                req = sum(data["d"][p][T[x]] for x in range(k, nxt))
                need = req - inv
                if need > 1e-12:
                    lot = max(need, float(L.get(p, 0.0)))
                    lots[p][t] = lot
                    inv += lot
            inv -= data["d"][p][t]
            if inv < -1e-9:
                return None
    return lots


def witness_ok(data: dict[str, Any], spec_id: str, eps: float = 1e-9) -> bool:
    lots = witness_plan(data, spec_id)
    if lots is None:
        return False
    for t in data["T"]:
        load = sum(data["a"][p] * lots[p][t] for p in data["P"])
        if load > data["C"][t] * (1 + eps) + eps:
            return False
    return True


def _validate_common(data: dict[str, Any]) -> None:
    P, T = data["P"], data["T"]
    if not P or not T or len(set(P)) != len(P) or len(set(T)) != len(T):
        raise ValueError("P and T must be non-empty lists of unique ids")
    for key in ("h", "s", "a", "I0"):
        if set(data[key]) != set(P):
            raise ValueError(f"{key} keys must equal P")
    if set(data["C"]) != set(T) or set(data["d"]) != set(P) or any(set(data["d"][p]) != set(T) for p in P):
        raise ValueError("C keys must equal T and d[p] keys must equal T")
    if any(data["d"][p][t] < 0 for p in P for t in T):
        raise ValueError("demand must be non-negative")
    if any(data[k][p] < 0 for k in ("h", "s", "I0") for p in P) or any(data["a"][p] <= 0 for p in P):
        raise ValueError("h, s, I0 must be >= 0 and a > 0")
    if any(data["C"][t] <= 0 for t in T):
        raise ValueError("capacity must be positive")


def validate_base(data: dict[str, Any]) -> None:
    _validate_common(data)
    if not cumulative_ok(data):
        raise ValueError("cumulative capacity does not cover cumulative net demand")


def validate_a(data: dict[str, Any]) -> None:
    _validate_common(data)
    if set(data["L"]) != set(data["P"]) or any(data["L"][p] < 0 for p in data["P"]):
        raise ValueError("L must be >= 0 for every item")
    if not witness_ok(data, "F2-a"):
        raise ValueError("F2-a witness plan infeasible")


def validate_b(data: dict[str, Any]) -> None:
    _validate_common(data)
    P = set(data["P"])
    pairs = [tuple(q) for q in data["Q"]]
    if not pairs or any(len(q) != 2 or q[0] == q[1] or q[0] not in P or q[1] not in P for q in pairs):
        raise ValueError("Q must contain pairs of distinct items")
    if not witness_ok(data, "F2-b"):
        raise ValueError("F2-b witness plan infeasible")


def validate_c(data: dict[str, Any]) -> None:
    _validate_common(data)
    if not isinstance(data["S"], int) or not 1 <= data["S"] <= len(data["P"]):
        raise ValueError("S must be an integer in [1, |P|]")
    if not witness_ok(data, "F2-c"):
        raise ValueError("F2-c witness plan infeasible")


# ---------------------------------------------------------------------------------------------------------------------
# Reference models
# ---------------------------------------------------------------------------------------------------------------------


def prev_inv(m: pyo.ConcreteModel, data: dict[str, Any], p: str, t: str) -> Any:
    """inv_{p,t-1}, with inv_{p,0} = I0_p."""
    k = m.T.ord(t)
    return data["I0"][p] if k == 1 else m.inv[p, m.T.at(k - 1)]


def _base(data: dict[str, Any], name: str) -> pyo.ConcreteModel:
    P, T = list(data["P"]), list(data["T"])
    d, h, s, a, C = data["d"], data["h"], data["s"], data["a"], data["C"]
    m = pyo.ConcreteModel(name=name)
    m.P = pyo.Set(initialize=P, ordered=True)
    m.T = pyo.Set(initialize=T, ordered=True)
    m.q = pyo.Var(m.P, m.T, domain=pyo.NonNegativeReals)
    m.inv = pyo.Var(m.P, m.T, domain=pyo.NonNegativeReals)
    m.z = pyo.Var(m.P, m.T, domain=pyo.Binary)
    m.bal = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: prev_inv(m, data, p, t) + m.q[p, t] - d[p][t] == m.inv[p, t])
    m.cap = pyo.Constraint(m.T, rule=lambda m, t: sum(a[p] * m.q[p, t] for p in m.P) <= C[t])
    m.set = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] <= (C[t] / a[p]) * m.z[p, t])
    m.obj = pyo.Objective(expr=sum(s[p] * m.z[p, t] + h[p] * m.inv[p, t] for p in m.P for t in m.T),
                          sense=pyo.minimize)
    return m


def build_model(data: dict[str, Any]) -> pyo.ConcreteModel:
    """Reference model for F2-base."""
    return _base(data, "F2-base")


def build_a(data: dict[str, Any]) -> pyo.ConcreteModel:
    """F2-a: F2-base plus (lot) q_pt >= L_p z_pt."""
    m = _base(data, "F2-a")
    L = data["L"]
    m.lot = pyo.Constraint(m.P, m.T, rule=lambda m, p, t: m.q[p, t] >= L[p] * m.z[p, t])
    return m


def build_b(data: dict[str, Any]) -> pyo.ConcreteModel:
    """F2-b: F2-base plus (inc) z_pt + z_rt <= 1 for (p, r) in Q."""
    m = _base(data, "F2-b")
    m.Q = pyo.Set(initialize=[tuple(q) for q in data["Q"]], dimen=2, ordered=True)
    m.inc = pyo.Constraint(m.Q, m.T, rule=lambda m, p, r, t: m.z[p, t] + m.z[r, t] <= 1)
    return m


def build_c(data: dict[str, Any]) -> pyo.ConcreteModel:
    """F2-c: F2-base plus (card) sum_p z_pt <= S."""
    m = _base(data, "F2-c")
    S = int(data["S"])
    m.card = pyo.Constraint(m.T, rule=lambda m, t: sum(m.z[p, t] for p in m.P) <= S)
    return m


def decision_expressions(model: pyo.ConcreteModel) -> dict[str, dict]:
    return {
        "prod": {(p, t): model.q[p, t] for p in model.P for t in model.T},
        "inv": {(p, t): model.inv[p, t] for p in model.P for t in model.T},
        "setup": {(p, t): model.z[p, t] for p in model.P for t in model.T},
    }


def expected_indices(data: dict[str, Any]) -> dict[str, set]:
    pt = {(p, t) for p in data["P"] for t in data["T"]}
    return {"prod": set(pt), "inv": set(pt), "setup": set(pt)}


def recompute_cost(data: dict[str, Any], decisions: Decisions) -> float:
    """Independent cost recomputation (plain Python): sum_pt s_p setup_pt + h_p inv_pt."""
    s, h = data["s"], data["h"]
    return float(sum(s[p] * decisions["setup"][(p, t)] + h[p] * decisions["inv"][(p, t)]
                     for p in data["P"] for t in data["T"]))


# ---------------------------------------------------------------------------------------------------------------------
# Requirement rows (probe S)
# ---------------------------------------------------------------------------------------------------------------------


def _rows_base(data: dict[str, Any]) -> list[RequirementGroup]:
    P, T, d, a, C, I0 = data["P"], data["T"], data["d"], data["a"], data["C"], data["I0"]
    bal = []
    for p in P:
        for k, t in enumerate(T):
            terms: tuple = (("prod", (p, t), 1.0), ("inv", (p, t), -1.0))
            rhs = float(d[p][t])
            if k == 0:
                rhs -= float(I0[p])
            else:
                terms += (("inv", (p, T[k - 1]), 1.0),)
            bal.append(Row(f"bal[{p},{t}]", terms, "==", rhs))
    cap = tuple(Row(f"cap[{t}]", tuple(("prod", (p, t), float(a[p])) for p in P), "<=", float(C[t])) for t in T)
    link = tuple(Row(f"set[{p},{t}]", (("prod", (p, t), 1.0), ("setup", (p, t), -float(C[t]) / float(a[p]))), "<=", 0.0)
                 for p in P for t in T)
    dom = tuple(Row(f"{n}[{p},{t}]>=0", ((n, (p, t), 1.0),), ">=", 0.0) for n in DECISION_NAMES for p in P for t in T)
    dom += tuple(Row(f"setup[{p},{t}]<=1", (("setup", (p, t), 1.0),), "<=", 1.0) for p in P for t in T)
    return [RequirementGroup("balance", tuple(bal)), RequirementGroup("capacity", cap),
            RequirementGroup("setup_link", link), RequirementGroup("domains", dom)]


def requirements_base(data: dict[str, Any]) -> list[RequirementGroup]:
    return _rows_base(data)


def requirements_a(data: dict[str, Any]) -> list[RequirementGroup]:
    lot = tuple(Row(f"lot[{p},{t}]", (("prod", (p, t), 1.0), ("setup", (p, t), -float(data["L"][p]))), ">=", 0.0)
                for p in data["P"] for t in data["T"])
    return _rows_base(data) + [RequirementGroup("min_lot", lot)]


def requirements_b(data: dict[str, Any]) -> list[RequirementGroup]:
    inc = tuple(Row(f"inc[{p},{r},{t}]", (("setup", (p, t), 1.0), ("setup", (r, t), 1.0)), "<=", 1.0)
                for p, r in data["Q"] for t in data["T"])
    return _rows_base(data) + [RequirementGroup("incompatibility", inc)]


def requirements_c(data: dict[str, Any]) -> list[RequirementGroup]:
    card = tuple(Row(f"card[{t}]", tuple(("setup", (p, t), 1.0) for p in data["P"]), "<=", float(data["S"]))
                 for t in data["T"])
    return _rows_base(data) + [RequirementGroup("max_setups", card)]


def decision_bounds(data: dict[str, Any]) -> dict[str, float]:
    """Valid bounds at every allowed point: q_pt <= C_t / a_p; inv_pt <= I0_p + sum_t C_t / a_p; setup in [0, 1]."""
    qmax = max(data["C"][t] / data["a"][p] for p in data["P"] for t in data["T"])
    imax = max(data["I0"][p] + sum(data["C"][t] / data["a"][p] for t in data["T"]) for p in data["P"])
    return {"prod": float(qmax), "inv": float(imax), "setup": 1.0}


# ---------------------------------------------------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------------------------------------------------

REF_BASE = ModelCandidate(build_model=build_model, decision_expressions=decision_expressions)
REF_A = ModelCandidate(build_model=build_a, decision_expressions=decision_expressions)
REF_B = ModelCandidate(build_model=build_b, decision_expressions=decision_expressions)
REF_C = ModelCandidate(build_model=build_c, decision_expressions=decision_expressions)

BUILDERS: dict[str, Callable[[dict[str, Any]], pyo.ConcreteModel]] = {
    "F2-base": build_model, "F2-a": build_a, "F2-b": build_b, "F2-c": build_c,
}


def _family(spec_id: str, attr: str, build: Callable, req: Callable, validate: Callable) -> Family:
    return Family(spec_id=spec_id, spec_text=SPEC_TEXTS[spec_id], reference_ref=f"optval.families.f2_clsp:{attr}",
                  build_model=build, decision_expressions=decision_expressions, expected_indices=expected_indices,
                  recompute_cost=recompute_cost, requirements=req, binary_decisions=("setup",),
                  decision_bounds=decision_bounds, validate_data=validate)


FAMILIES: dict[str, Family] = {
    "F2-base": _family("F2-base", "REF_BASE", build_model, requirements_base, validate_base),
    "F2-a": _family("F2-a", "REF_A", build_a, requirements_a, validate_a),
    "F2-b": _family("F2-b", "REF_B", build_b, requirements_b, validate_b),
    "F2-c": _family("F2-c", "REF_C", build_c, requirements_c, validate_c),
}
FAMILY = FAMILIES["F2-base"]
