"""V5 audits one concrete solution against the requirements of D-003."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Hashable, Mapping

from optval.types import CandidateResult, CheckStatus, Decisions, Family, Outcome, Tolerances, is_finite_number


@dataclass(frozen=True)
class AuditIssue:
    component: str
    detail: str


@dataclass
class SolutionAudit:
    status: CheckStatus
    issues: list[AuditIssue] = field(default_factory=list)
    recomputed_cost: float | None = None
    detail: str = ""

    def to_dict(self) -> dict:
        return {
            "status": self.status.value, "issues": [asdict(issue) for issue in self.issues],
            "recomputed_cost": self.recomputed_cost, "detail": self.detail,
        }


def _binary_values(name: str, values: Mapping[Hashable, float], eps: float,
                   issues: list[AuditIssue]) -> dict[Hashable, int | None]:
    bits: dict[Hashable, int | None] = {}
    for idx, value in values.items():
        if -eps <= value <= eps:
            bits[idx] = 0
        elif 1 - eps <= value <= 1 + eps:
            bits[idx] = 1
        else:
            bits[idx] = None
            issues.append(AuditIssue("integrality", f"{name}[{idx!r}] = {value:.8g}, expected 0 or 1"))
    return bits


def _check_f1(spec_id: str, data: dict, decisions: Decisions, bits: dict[str, dict[Hashable, int | None]],
              eps: float, issues: list[AuditIssue]) -> None:
    customers, facilities = data["I"], data["J"]
    opened = bits["open"]
    if spec_id == "F1-c":
        assigned = bits["assign"]
        for i in customers:
            choices = [assigned[i, j] for j in facilities]
            if None not in choices and choices.count(1) != 1:
                issues.append(AuditIssue("assignment", f"customer {i!r} must have exactly one supplier"))
        loads = {j: math.fsum(data["d"][i] for i in customers if assigned[i, j] == 1) for j in facilities}
        for i in customers:
            for j in facilities:
                if assigned[i, j] == 1 and opened[j] == 0:
                    issues.append(AuditIssue("service_link", f"customer {i!r} is assigned to closed facility {j!r}"))
    else:
        ship = decisions["ship"]
        for i in customers:
            total = math.fsum(ship[i, j] for j in facilities)
            if abs(total - data["d"][i]) > eps:
                issues.append(AuditIssue("demand", f"customer {i!r} receives {total:.8g}, demand {data['d'][i]:.8g}"))
        loads = {j: math.fsum(ship[i, j] for i in customers) for j in facilities}
        for j in facilities:
            if opened[j] == 0 and any(ship[i, j] > eps for i in customers):
                issues.append(AuditIssue("open_link", f"closed facility {j!r} ships a positive quantity"))

    for j in facilities:
        if loads[j] > data["u"][j] + eps:
            issues.append(AuditIssue("capacity", f"facility {j!r} ships {loads[j]:.8g}, capacity {data['u'][j]:.8g}"))
    if spec_id == "F1-a":
        for a, b in data["P"]:
            if opened[a] == 1 and opened[b] == 0:
                issues.append(AuditIssue("implication", f"facility {a!r} is open without required facility {b!r}"))
    if spec_id == "F1-b":
        count = list(opened.values()).count(1)
        if count > data["K"]:
            issues.append(AuditIssue("cardinality", f"{count} facilities are open, limit {data['K']}"))
        for j in facilities:
            if opened[j] == 1 and loads[j] < data["m"][j] - eps:
                issues.append(AuditIssue("min_shipment", f"facility {j!r} ships {loads[j]:.8g}, minimum {data['m'][j]:.8g}"))


def _check_f2(spec_id: str, data: dict, decisions: Decisions, setup: Mapping[Hashable, int | None],
              eps: float, issues: list[AuditIssue]) -> None:
    items, periods = data["P"], data["T"]
    prod, inv = decisions["prod"], decisions["inv"]
    for p in items:
        previous = data["I0"][p]
        for t in periods:
            key = p, t
            expected = math.fsum((previous, prod[key], -data["d"][p][t]))
            if abs(expected - inv[key]) > eps:
                issues.append(AuditIssue("balance", f"inventory {key!r} = {inv[key]:.8g}, expected {expected:.8g}"))
            previous = inv[key]
            if setup[key] == 0 and prod[key] > eps:
                issues.append(AuditIssue("setup_link", f"positive production {key!r} requires a setup"))
            if spec_id == "F2-a" and setup[key] == 1 and prod[key] < data["L"][p] - eps:
                issues.append(AuditIssue("min_lot", f"production {key!r} = {prod[key]:.8g}, minimum {data['L'][p]:.8g}"))
    for t in periods:
        load = math.fsum(data["a"][p] * prod[p, t] for p in items)
        if load > data["C"][t] + eps:
            issues.append(AuditIssue("capacity", f"period {t!r} uses {load:.8g}, capacity {data['C'][t]:.8g}"))
        if spec_id == "F2-b":
            for p, r in data["Q"]:
                if setup[p, t] == setup[r, t] == 1:
                    issues.append(AuditIssue("incompatibility", f"items {p!r} and {r!r} are both set up in {t!r}"))
        if spec_id == "F2-c":
            count = sum(setup[p, t] == 1 for p in items)
            if count > data["S"]:
                issues.append(AuditIssue("max_setups", f"period {t!r} uses {count} setups, limit {data['S']}"))


def audit_solution(family: Family, data: dict, decisions: Decisions, candidate_obj: float | None,
                   tol: Tolerances = Tolerances(), *, unit_factor: float = 1.0,
                   objective_sense: str | None = None) -> SolutionAudit:
    """Check a concrete decision assignment and objective using only the data and the specification."""
    if not math.isfinite(unit_factor) or unit_factor <= 0:
        raise ValueError("objective unit factor must be finite and positive")
    expected = family.expected_indices(data)
    if decisions.keys() != expected.keys():
        return SolutionAudit(CheckStatus.CONTRACT_FAIL, detail="decision names differ from the specification")

    issues: list[AuditIssue] = []
    bits: dict[str, dict[Hashable, int | None]] = {}
    eps = tol.integrality_tol
    for name, entries in decisions.items():
        if entries.keys() != expected[name]:
            return SolutionAudit(CheckStatus.CONTRACT_FAIL, detail=f"{name} indices differ from the specification")
        if any(not is_finite_number(v, tol.finite_max_abs) for v in entries.values()):
            return SolutionAudit(CheckStatus.CONTRACT_FAIL, detail=f"{name} has a missing or invalid value")
        if name in family.binary_decisions:
            bits[name] = _binary_values(name, entries, eps, issues)
        else:
            issues.extend(AuditIssue("domain", f"{name}[{idx!r}] = {value:.8g}, expected a nonnegative value")
                          for idx, value in entries.items() if value < -eps)

    if family.spec_id.startswith("F1-"):
        _check_f1(family.spec_id, data, decisions, bits, eps, issues)
    elif family.spec_id.startswith("F2-"):
        _check_f2(family.spec_id, data, decisions, bits["setup"], eps, issues)
    else:
        raise ValueError(f"V5 has no audit for {family.spec_id}")

    recomputed = family.recompute_cost(data, decisions)
    amount = candidate_obj / unit_factor if candidate_obj is not None else math.nan
    if not math.isfinite(amount) or not tol.objectives_match(recomputed, amount):
        issues.append(AuditIssue("objective", f"reported objective {amount:.8g}, recomputed cost {recomputed:.8g}"))
    if objective_sense is not None and objective_sense != "minimize":
        issues.append(AuditIssue("objective_sense", f"candidate objective sense is {objective_sense}, expected minimize"))
    return SolutionAudit(CheckStatus.FLAG if issues else CheckStatus.PASS, issues, recomputed)


def check_audit(family: Family, data: dict, result: CandidateResult, tol: Tolerances = Tolerances(), *,
                unit_factor: float = 1.0) -> SolutionAudit:
    """Audit the optimal solution read by the G2 solve path, including its integer polishing."""
    record = result.record
    if record.status == Outcome.CONTRACT_FAIL:
        return SolutionAudit(CheckStatus.CONTRACT_FAIL, detail=record.detail)
    if record.status.unresolved:
        return SolutionAudit(CheckStatus.UNRESOLVED, detail=record.status.value)
    if result.decisions is None:
        return SolutionAudit(CheckStatus.SKIP, detail=f"no optimal decisions ({record.status.value})")
    return audit_solution(family, data, result.decisions, record.objective, tol, unit_factor=unit_factor,
                          objective_sense=record.objective_sense)
