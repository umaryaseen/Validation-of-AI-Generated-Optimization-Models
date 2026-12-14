"""V4 checks the candidate's own solves on related inputs (D-005 and docs/validators/v4_relations.md)."""

from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Iterator

from optval.interface import Executor
from optval.pools import instance_hash
from optval.types import CandidateResult, CheckStatus, Outcome, SolveRecord, Tolerances

RELABEL = "MR1_relabel"
SCALE_COST = "MR2_cost_scale"
RELAX_CAPACITY = "MR3_cap_monotone"
INCREASE_COST = "MR4_cost_monotone"
LP_BOUND = "MR5_lp_bound"
ZERO_DEMAND = "MR6_zero_demand"
ADD_OPTION = "MR7_dominated_option"
COST_SCALE = 2.5
CAPACITY_SCALE = 1.5
COST_INCREASE = 1.0


@dataclass
class MetamorphicCheck:
    relation: str
    status: CheckStatus
    detail: str = ""
    input_hash: str | None = None
    transformed: SolveRecord | None = None
    witness: dict | None = None

    @property
    def solver_calls(self) -> int:
        return (self.transformed.solver_calls if self.transformed else 0) + (self.witness or {}).get("solver_calls", 0)

    def to_dict(self) -> dict[str, Any]:
        return {
            "relation": self.relation, "status": self.status.value, "detail": self.detail,
            "input_hash": self.input_hash, "transformed": self.transformed.to_dict() if self.transformed else None,
            "witness": self.witness, "solver_calls": self.solver_calls,
        }


def relabel(data: dict, *, f1: bool) -> dict:
    """Reverse the label bijections while preserving the ordered axes of the data representation."""
    out = deepcopy(data)
    if f1:
        customers = dict(zip(data["I"], reversed(data["I"])))
        facilities = dict(zip(data["J"], reversed(data["J"])))
        out["d"] = {customers[i]: v for i, v in data["d"].items()}
        for key in ("u", "f", "m"):
            if key in data:
                out[key] = {facilities[j]: v for j, v in data[key].items()}
        out["c"] = {customers[i]: {facilities[j]: v for j, v in row.items()} for i, row in data["c"].items()}
        if "P" in data:
            out["P"] = [[facilities[a], facilities[b]] for a, b in data["P"]]
    else:
        items = dict(zip(data["P"], reversed(data["P"])))
        for key in ("d", "h", "s", "a", "I0", "L"):
            if key in data:
                out[key] = {items[p]: v for p, v in out[key].items()}
        if "Q" in data:
            out["Q"] = [[items[p], items[r]] for p, r in data["Q"]]
    return out


def _change_costs(data: dict, f1: bool, *, multiplier: float = 1, increment: float = 0) -> dict:
    out = deepcopy(data)
    for key in ("f",) if f1 else ("h", "s"):
        out[key] = {idx: multiplier * value + increment for idx, value in data[key].items()}
    if f1:
        out["c"] = {i: {j: multiplier * v + increment for j, v in row.items()} for i, row in data["c"].items()}
    return out


def _increase_capacity(data: dict, f1: bool) -> dict:
    key = "u" if f1 else "C"
    return {**data, key: {idx: CAPACITY_SCALE * value for idx, value in data[key].items()}}


def _zero_demand(data: dict, f1: bool) -> tuple[dict | None, str]:
    if f1:
        return None, "D-003 requires strictly positive F1 demand"
    if any(data["I0"][p] > 0 and data["h"][p] > 0 for p in data["P"]):
        return None, "initial stock with positive holding cost cannot be discarded"
    return {**data, "d": {p: dict.fromkeys(data["T"], 0.0) for p in data["P"]}}, ""


def _fresh_label(labels: list[str], prefix: str) -> str:
    n = len(labels) + 1
    while f"{prefix}{n}" in labels:
        n += 1
    return f"{prefix}{n}"


def add_dominated_option(data: dict, *, f1: bool) -> dict:
    """Add an optional facility with worse costs or a costlier item with no demand and no starting stock."""
    out = deepcopy(data)
    if f1:
        j = data["J"][0]
        new = _fresh_label(data["J"], "j")
        out["J"].append(new)
        out["u"][new] = data["u"][j]
        out["f"][new] = data["f"][j] + max(1.0, data["f"][j])
        for row in out["c"].values():
            row[new] = row[j] + max(1.0, row[j])
        if "m" in data:
            out["m"][new] = data["m"][j]
        if "P" in data:
            out["P"].extend([new, b] for a, b in data["P"] if a == j)
    else:
        p = data["P"][0]
        new = _fresh_label(data["P"], "p")
        out["P"].append(new)
        for key in ("h", "s"):
            largest = max(data[key].values())
            out[key][new] = largest + max(1.0, largest)
        out["I0"][new] = 0.0
        out["d"][new] = dict.fromkeys(data["T"], 0.0)
        out["a"][new] = data["a"][p]
        if "L" in data:
            out["L"][new] = data["L"][p]
    return out


def _cases(spec_id: str, data: dict) -> Iterator[tuple[str, dict | None, str]]:
    f1 = spec_id.startswith("F1-")
    yield RELABEL, relabel(data, f1=f1), ""
    yield SCALE_COST, _change_costs(data, f1, multiplier=COST_SCALE), ""
    yield RELAX_CAPACITY, _increase_capacity(data, f1), ""
    yield INCREASE_COST, _change_costs(data, f1, increment=COST_INCREASE), ""
    yield LP_BOUND, data, ""
    zero_data, reason = _zero_demand(data, f1)
    yield ZERO_DEMAND, zero_data, reason
    yield ADD_OPTION, add_dominated_option(data, f1=f1), ""


def _scaling_witness(executor: Executor, data: dict, base: CandidateResult, scaled: SolveRecord,
                     tol: Tolerances, unit_factor: float) -> tuple[CheckStatus, str, dict | None]:
    assert base.decisions is not None and base.record.objective is not None and scaled.objective is not None
    expected = COST_SCALE * base.record.objective / unit_factor
    optimum = scaled.objective / unit_factor
    slack = unit_factor * tol.objective_margin(expected, optimum)
    bound = scaled.objective + (slack if scaled.objective_sense == "minimize" else -slack)
    keys = [(name, idx) for name, entries in base.decisions.items() for idx in entries]
    raw = executor.run_probe(data, {
        "kind": "inject", "keys": keys, "points": [[base.decisions[name][idx] for name, idx in keys]],
        "tol": tol.injection_tol, "int_tol": tol.integrality_tol, "cost": False, "objective_bound": bound,
    })
    if "error" in raw:
        return CheckStatus.CONTRACT_FAIL, raw["error"], raw
    witness = raw["results"][0]
    if witness["feasible"] is False:
        return CheckStatus.FLAG, "base decisions have no witness in the scaled optimal objective band", raw
    if witness["feasible"] is None:
        return CheckStatus.UNRESOLVED, f"scaled decision witness: {witness['status']}", raw
    return CheckStatus.PASS, "", raw


def _compare(relation: str, base: SolveRecord, other: SolveRecord, tol: Tolerances,
             unit_factor: float) -> tuple[CheckStatus, str]:
    if other.status == Outcome.CONTRACT_FAIL:
        return CheckStatus.CONTRACT_FAIL, other.detail
    if other.status.unresolved:
        return CheckStatus.UNRESOLVED, other.status.value

    invariant = relation in (RELABEL, SCALE_COST)
    if invariant and base.status == other.status and other.status != Outcome.OPTIMAL:
        return CheckStatus.PASS, f"preserved {base.status.value}"
    if relation == LP_BOUND and other.status == Outcome.PROVEN_UNBOUNDED and other.objective_sense == "minimize":
        return CheckStatus.SKIP, "unbounded LP supplies only a trivial lower bound"
    if other.status != Outcome.OPTIMAL or (invariant and base.status != Outcome.OPTIMAL):
        expected = base.status.value if invariant else Outcome.OPTIMAL.value
        return CheckStatus.FLAG, f"transformed solve is {other.status.value}, expected {expected}"

    assert other.objective is not None
    actual = other.objective / unit_factor
    if relation == ZERO_DEMAND:
        target = 0.0
    else:
        assert base.objective is not None
        target = base.objective / unit_factor
    if relation == SCALE_COST:
        target *= COST_SCALE

    eps = tol.objective_margin(actual, target)
    if relation in (RELAX_CAPACITY, LP_BOUND, ADD_OPTION):
        valid, operator = actual <= target + eps, "<="
    elif relation == INCREASE_COST:
        valid, operator = actual >= target - eps, ">="
    else:
        valid, operator = abs(actual - target) <= eps, "=="
    if valid:
        return CheckStatus.PASS, ""
    return CheckStatus.FLAG, f"transformed objective {actual:.8g}, expected {operator} {target:.8g} (tol {eps:.3g})"


def check_metamorphic(executor: Executor, spec_id: str, data: dict, base: CandidateResult,
                      tol: Tolerances = Tolerances(), *, unit_factor: float = 1.0) -> list[MetamorphicCheck]:
    """Evaluate the seven relations on one base instance using only the candidate's executor."""
    if not math.isfinite(unit_factor) or unit_factor <= 0:
        raise ValueError("objective unit factor must be finite and positive")
    checks: list[MetamorphicCheck] = []
    for relation, related, reason in _cases(spec_id, data):
        check = MetamorphicCheck(relation, CheckStatus.SKIP, reason)
        checks.append(check)
        if related is None:
            continue
        if base.record.status == Outcome.CONTRACT_FAIL:
            check.status, check.detail = CheckStatus.CONTRACT_FAIL, "base solve failed the candidate contract"
            continue
        if relation != ZERO_DEMAND and base.record.status.unresolved:
            check.status, check.detail = CheckStatus.UNRESOLVED, f"base solve: {base.record.status.value}"
            continue
        if relation not in (RELABEL, SCALE_COST, ZERO_DEMAND) and base.record.status != Outcome.OPTIMAL:
            check.detail = f"requires a base optimum (base solve: {base.record.status.value})"
            continue
        check.input_hash = instance_hash(related)
        check.transformed = executor.run_value(related, relax=relation == LP_BOUND)
        check.status, check.detail = _compare(relation, base.record, check.transformed, tol, unit_factor)
        if relation == SCALE_COST and check.status == CheckStatus.PASS and base.record.status == Outcome.OPTIMAL:
            check.status, check.detail, check.witness = _scaling_witness(executor, related, base,
                                                                       check.transformed, tol, unit_factor)
    return checks
