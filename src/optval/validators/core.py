"""Oracle (ground truth) and validators V0, V1, V2, V3 (and the G1 ``V3_preview``). Probes X, S, W: ``probes.py``.

Comparison rule (decision equivalence, D-003 "Ground truth"; comparison values per D-005, revised 2026-12-13):
- solver status of candidate and reference must agree;
- if both are optimal, (a) the candidate's own objective value, divided by its declared ``unit_factor`` (1 unless
  the benchmark declares a unit change, as for N4), must equal the reference objective within tolerance, and (b) the
  cost of the candidate's optimal decisions, recomputed by the family's independent cost function, must equal the
  reference optimum within tolerance. (a) catches objective errors that leave the optimal decisions unchanged (E1 on
  instances where dropping the fixed cost does not move the optimum); (b) catches decisions that are cheap under a
  wrong objective. The recomputed cost stays on every SolveRecord; X and V5 use it, and it is the only value check
  that is unit-independent;
- oracle only: the candidate's optimal decisions, injected into the reference model, must be feasible there
  (checked only when status and both values already agree; otherwise the instance is separated anyway). Injection
  first checks that every binary or integer reference decision gets a value within ``integrality_tol`` (1e-6) of an
  integer in its bounds ({0, 1} for binaries), then solves the minimum-distance problem of ``Harness.inject``.

``TIMEOUT`` and ``NUMERICAL_UNCERTAIN`` on either side give an ``unresolved`` alert: never a detection, a pass or a
false alarm (D-005). A candidate that fails the contract gets a ``decision_error`` alert whose detail starts with
``contract_fail``; reports count contract failures in their own column.
"""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field
from statistics import fmean
from typing import Any, Callable, Iterable

import pyomo.environ as pyo

from optval.interface import Executor, InProcessExecutor, finalize, load_candidate
from optval.solver import ReferenceCache, relax_integrality, solve_model
from optval.types import (
    AlertType,
    CandidateResult,
    CandidateSpec,
    Decisions,
    Family,
    Instance,
    Outcome,
    SolverSettings,
    SolveRecord,
    Tolerances,
    ValidatorAlert,
    ValidatorResult,
)

ExecutorFactory = Callable[[CandidateSpec], Executor]


@dataclass
class Comparison:
    candidate_id: str
    instance: Instance
    cand: SolveRecord
    ref: SolveRecord
    status_match: bool | None = None
    value_match: bool | None = None  # recomputed cost of the candidate's decisions vs reference optimum
    objective_match: bool | None = None  # candidate's own objective / unit_factor vs reference objective
    reported_consistent: bool | None = None  # diagnostic only (own objective / unit_factor vs recomputed cost)
    integrality_violations: list[str] = field(default_factory=list)
    injection_feasible: bool | None = None
    injection_distance: float | None = None  # t* of Harness.inject (relative L-infinity distance)
    injection_solves: int = 0
    alerts: list[ValidatorAlert] = field(default_factory=list)

    @property
    def decision_error(self) -> bool:
        return any(a.alert_type == AlertType.DECISION_ERROR for a in self.alerts)

    @property
    def unresolved(self) -> bool:
        return any(a.alert_type == AlertType.UNRESOLVED for a in self.alerts)

    @property
    def contract_fail(self) -> bool:
        return self.cand.status == Outcome.CONTRACT_FAIL

    def reasons(self) -> list[str]:
        return [a.detail.split(":", 1)[0] for a in self.alerts if a.alert_type == AlertType.DECISION_ERROR]

    def to_record(self) -> dict[str, Any]:
        return {
            **self.instance.meta(),
            "candidate": self.cand.to_dict(),
            "reference": {
                "status": self.ref.status.value,
                "objective": self.ref.objective,
                "recomputed_objective": self.ref.recomputed_objective,
            },
            "status_match": self.status_match,
            "value_match": self.value_match,
            "objective_match": self.objective_match,
            "integrality_violations": self.integrality_violations,
            "reported_consistent": self.reported_consistent,
            "injection_feasible": self.injection_feasible,
            "injection_distance": self.injection_distance,
            "alerts": [a.to_dict() for a in self.alerts],
        }


@dataclass
class Injection:
    feasible: bool | None  # None = unresolved
    distance: float | None  # t* of the distance problem (None if not solved)
    record: SolveRecord | None  # None if rejected by the integrality check without a solve
    integrality_violations: list[str] = field(default_factory=list)


class Harness:
    """Runs candidates and the reference on instances, with caching. Family-agnostic."""

    def __init__(
        self,
        family: Family,
        settings: SolverSettings,
        tol: Tolerances,
        cache: ReferenceCache,
        executor_factory: ExecutorFactory,
    ) -> None:
        self.family = family
        self.settings = settings
        self.tol = tol
        self.cache = cache
        self.executor_factory = executor_factory
        self._ref_exec = InProcessExecutor(load_candidate(family.reference_ref), settings)
        self._executors: dict[str, Executor] = {}
        self._cand: dict[tuple[str, str], CandidateResult] = {}
        self._cmp: dict[tuple[str, str, bool], Comparison] = {}
        self.candidate_solver_calls = 0
        self.injection_solver_calls = 0
        self.probe_solver_calls = 0
        self.reference_probe_solver_calls = 0  # witnesses and polished reference optima solved here (cache misses)

    # -- solving -----------------------------------------------------------------------------------------------------

    def reference(self, inst: Instance) -> CandidateResult:
        return self.cache.get_or_solve(
            self.family.spec_id,
            inst.hash,
            lambda: finalize(self._ref_exec.run(inst.data), self.family, inst.data, self.tol),
        )

    def executor(self, spec: CandidateSpec) -> Executor:
        ex = self._executors.get(spec.candidate_id)
        if ex is None:
            ex = self._executors[spec.candidate_id] = self.executor_factory(spec)
        return ex

    def probe(self, spec: CandidateSpec, inst: Instance, request: dict[str, Any]) -> dict[str, Any]:
        """Run a probe request (``optval.probe_exec``) on the candidate's own model, in its executor (sandbox)."""
        out = self.executor(spec).run_probe(inst.data, request)
        self.probe_solver_calls += int(out.get("solver_calls", 0))
        return out

    def candidate(self, spec: CandidateSpec, inst: Instance) -> CandidateResult:
        key = (spec.candidate_id, inst.hash)
        if key not in self._cand:
            ex = self.executor(spec)
            res = finalize(ex.run(inst.data), self.family, inst.data, self.tol)
            self.candidate_solver_calls += res.record.solver_calls
            self._cand[key] = res
        return self._cand[key]

    def integrality_violations(self, exprs: dict[str, dict[Any, Any]], decisions: Decisions) -> list[str]:
        """Binary and integer reference decisions whose candidate value is not within ``integrality_tol`` of an
        integer inside the variable's bounds (for binaries: of {0, 1}). Decision expressions that are not a single
        variable are not checked here (the distance problem covers them)."""
        tol = self.tol.integrality_tol
        out: list[str] = []
        for name, mapping in exprs.items():
            for idx, e in mapping.items():
                if not (getattr(e, "is_variable_type", lambda: False)() and e.is_integer()):
                    continue
                v = float(decisions[name][idx])
                r = round(v)
                lb, ub = e.lb, e.ub
                if abs(v - r) > tol or (lb is not None and r < lb - tol) or (ub is not None and r > ub + tol):
                    rng = "{0, 1}" if e.is_binary() else f"an integer in [{lb}, {ub}]"
                    out.append(f"{name}[{idx}]={v:.6g} not within {tol:g} of {rng}")
        return out

    def inject(self, inst: Instance, decisions: Decisions) -> Injection:
        """Are the candidate's decisions feasible in the reference model?

        Step 1, integrality: every binary or integer reference decision must take a value within ``integrality_tol``
        of an integer in its bounds; otherwise infeasible without a solve (the MILP below would also reject it, but
        only up to HiGHS's own integrality tolerance).
        Step 2, distance: minimize ``t`` subject to the reference constraints and ``|e_k - v_k| <= t * max(1, |v_k|)``
        for every decision expression ``e_k`` with candidate value ``v_k``; feasible iff ``t* <= injection_tol``.
        This model is feasible whenever the reference is, which avoids false "infeasible" verdicts that HiGHS
        presolve gave on tight bands around degenerate, capacity-binding solutions (observed on
        F1-base/oracle/R/039 during the build).
        """
        m = self.family.build_model(inst.data)
        exprs = self.family.decision_expressions(m)
        viol = self.integrality_violations(exprs, decisions)
        if viol:
            return Injection(False, None, None, viol)
        for obj in m.component_data_objects(pyo.Objective, active=True):
            obj.deactivate()
        m.inj_t = pyo.Var(domain=pyo.NonNegativeReals)
        m.inj_rows = pyo.ConstraintList()
        for name, mapping in exprs.items():
            for idx, e in mapping.items():
                v = decisions[name][idx]
                s = max(1.0, abs(v))
                m.inj_rows.add(e - v <= s * m.inj_t)
                m.inj_rows.add(v - e <= s * m.inj_t)
        m.inj_obj = pyo.Objective(expr=m.inj_t, sense=pyo.minimize)
        rec, _ = solve_model(m, self.settings)
        self.injection_solver_calls += rec.solver_calls
        tol = self.tol.injection_tol
        if rec.status == Outcome.OPTIMAL and rec.primal_bound is not None and rec.primal_bound <= tol:
            return Injection(True, rec.primal_bound, rec)
        if rec.status == Outcome.OPTIMAL and rec.dual_bound is not None and rec.dual_bound > tol:
            return Injection(False, rec.primal_bound, rec)
        return Injection(None, rec.primal_bound, rec)

    def close(self) -> None:
        for ex in self._executors.values():
            ex.close()
        self._executors.clear()

    # -- comparison --------------------------------------------------------------------------------------------------

    def compare(self, spec: CandidateSpec, inst: Instance, *, with_injection: bool) -> Comparison:
        key = (spec.candidate_id, inst.hash, with_injection)
        if key in self._cmp:
            return self._cmp[key]
        ref = self.reference(inst)
        cand = self.candidate(spec, inst)
        c = Comparison(spec.candidate_id, inst, cand.record, ref.record)
        rs, cs = ref.record.status, cand.record.status
        if cs == Outcome.CONTRACT_FAIL:
            c.alerts.append(ValidatorAlert(AlertType.DECISION_ERROR, f"contract_fail: {cand.record.detail}"))
        elif rs.unresolved or cs.unresolved:
            c.alerts.append(ValidatorAlert(AlertType.UNRESOLVED, f"unresolved: candidate {cs.value}, reference {rs.value}"))
        else:
            c.status_match = cs == rs
            if not c.status_match:
                c.alerts.append(ValidatorAlert(AlertType.DECISION_ERROR, f"status: candidate {cs.value} vs reference {rs.value}"))
            elif cs == Outcome.OPTIMAL:
                a, b = cand.record.recomputed_objective, ref.record.recomputed_objective
                assert a is not None and b is not None and cand.decisions is not None
                c.value_match = self.tol.objectives_match(a, b)
                if not c.value_match:
                    c.alerts.append(ValidatorAlert(AlertType.DECISION_ERROR, f"value: recomputed cost {a:.6g} vs reference {b:.6g}"))
                own, ref_obj = cand.record.objective, ref.record.objective
                assert ref_obj is not None
                if own is None:
                    c.objective_match = False
                    c.alerts.append(ValidatorAlert(AlertType.DECISION_ERROR, "objective: candidate reports no objective value"))
                else:
                    own_n = own / spec.unit_factor
                    c.objective_match = self.tol.objectives_match(own_n, ref_obj)
                    if not c.objective_match:
                        c.alerts.append(ValidatorAlert(AlertType.DECISION_ERROR, f"objective: candidate objective {own_n:.6g} vs reference {ref_obj:.6g}"))
                    c.reported_consistent = self.tol.objectives_match(own_n, a)
                if with_injection and c.value_match and c.objective_match:  # short-circuit: only if not yet separated
                    inj = self.inject(inst, cand.decisions)
                    c.injection_feasible = inj.feasible
                    c.injection_distance = inj.distance
                    c.injection_solves = inj.record.solver_calls if inj.record else 0
                    c.integrality_violations = inj.integrality_violations
                    if inj.integrality_violations:
                        c.alerts.append(ValidatorAlert(AlertType.DECISION_ERROR, "integrality: " + "; ".join(inj.integrality_violations[:3])))
                    elif inj.feasible is False:
                        c.alerts.append(ValidatorAlert(AlertType.DECISION_ERROR, f"injection: candidate optimum infeasible in reference (distance {inj.distance:.3g})"))
                    elif inj.feasible is None:
                        assert inj.record is not None
                        c.alerts.append(ValidatorAlert(AlertType.UNRESOLVED, f"unresolved: injection {inj.record.status.value}"))
        self._cmp[key] = c
        return c


# ---------------------------------------------------------------------------------------------------------------------
# Oracle (ground truth)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass
class OracleVerdict:
    candidate_id: str
    n_instances: int = 0
    n_separating: int = 0
    n_unresolved: int = 0
    n_contract_fail: int = 0
    n_reported_inconsistent: int = 0
    n_by_profile: Counter = field(default_factory=Counter)
    separating_by_profile: Counter = field(default_factory=Counter)
    reasons: Counter = field(default_factory=Counter)
    first_separating: str | None = None

    @property
    def separated(self) -> bool:
        return self.n_separating > 0

    @property
    def label(self) -> str:
        """faulty (separated by decision equivalence) | contract_fail | equivalent_on_pool."""
        if self.n_contract_fail:
            return "contract_fail"
        return "faulty" if self.separated else "equivalent_on_pool"

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "label": self.label,
            "n_instances": self.n_instances,
            "n_separating": self.n_separating,
            "n_unresolved": self.n_unresolved,
            "n_contract_fail": self.n_contract_fail,
            "n_reported_inconsistent": self.n_reported_inconsistent,
            "n_by_profile": dict(self.n_by_profile),
            "separating_by_profile": dict(self.separating_by_profile),
            "reasons": dict(self.reasons),
            "first_separating": self.first_separating,
        }


def oracle_check(
    harness: Harness, spec: CandidateSpec, oracle_pool: Iterable[Instance], *, stop_at_first: bool = False
) -> tuple[OracleVerdict, list[Comparison]]:
    """Decision-equivalence oracle: status, own objective and recomputed optimal value, and feasibility (integrality,
    then distance) of the candidate's optimal decisions in the reference, on every instance of the oracle pool."""
    v = OracleVerdict(spec.candidate_id)
    comps: list[Comparison] = []
    for inst in oracle_pool:
        c = harness.compare(spec, inst, with_injection=True)
        comps.append(c)
        v.n_instances += 1
        v.n_by_profile[inst.profile] += 1
        if c.contract_fail:
            v.n_contract_fail += 1
        elif c.decision_error:
            v.n_separating += 1
            v.separating_by_profile[inst.profile] += 1
            v.reasons.update(set(c.reasons()))
            v.first_separating = v.first_separating or inst.instance_id
        elif c.unresolved:
            v.n_unresolved += 1
        if c.reported_consistent is False:
            v.n_reported_inconsistent += 1
        if stop_at_first and (c.decision_error or c.contract_fail):
            break
    return v, comps


# ---------------------------------------------------------------------------------------------------------------------
# Validators
# ---------------------------------------------------------------------------------------------------------------------


def _summarize(
    name: str, spec: CandidateSpec, insts: list[Instance], alerts: list[ValidatorAlert], n_unres: int, n_cf: int,
    wall: float, replicate: int | None, budget: int | None, ref_solves: int,
) -> ValidatorResult:
    return ValidatorResult(
        validator=name,
        candidate_id=spec.candidate_id,
        replicate=replicate,
        budget=budget,
        flagged=any(a.alert_type == AlertType.DECISION_ERROR for a in alerts),
        alerts=alerts,
        instance_ids=[i.instance_id for i in insts],
        n_unresolved=n_unres,
        n_contract_fail=n_cf,
        candidate_solves=len(insts),
        reference_solves=ref_solves,
        wall_time_s=wall,
    )


def v0(harness: Harness, spec: CandidateSpec, instances: list[Instance], *, replicate: int | None = None,
       budget: int | None = None) -> ValidatorResult:
    """V0, execution and contract: builds, honours the contract, solves to optimality within the time limit.
    Needs no reference."""
    alerts: list[ValidatorAlert] = []
    n_unres = n_cf = 0
    wall = 0.0
    for inst in instances:
        rec = harness.candidate(spec, inst).record
        wall += rec.wall_time_s + rec.build_time_s
        if rec.status == Outcome.CONTRACT_FAIL:
            n_cf += 1
            alerts.append(ValidatorAlert(AlertType.DECISION_ERROR, f"contract_fail: {rec.detail} [{inst.instance_id}]"))
        elif rec.status.unresolved:
            n_unres += 1
            alerts.append(ValidatorAlert(AlertType.UNRESOLVED, f"unresolved: {rec.status.value} [{inst.instance_id}]"))
        elif rec.status != Outcome.OPTIMAL:
            alerts.append(ValidatorAlert(AlertType.DECISION_ERROR, f"status: {rec.status.value} [{inst.instance_id}]"))
    return _summarize("V0", spec, instances, alerts, n_unres, n_cf, wall, replicate, budget, 0)


def differential(harness: Harness, spec: CandidateSpec, instances: list[Instance], name: str, *,
                 replicate: int | None = None, budget: int | None = None) -> ValidatorResult:
    """Value comparison against the reference on each instance: status, own objective (unit-normalized) and
    recomputed cost of the candidate's optimal decisions. No injection (that is the oracle's, and later X's, job)."""
    alerts: list[ValidatorAlert] = []
    n_unres = n_cf = 0
    wall = 0.0
    for inst in instances:
        c = harness.compare(spec, inst, with_injection=False)
        wall += c.cand.wall_time_s + c.cand.build_time_s + c.ref.wall_time_s + c.ref.build_time_s
        n_cf += int(c.contract_fail)
        n_unres += int(c.unresolved)
        alerts.extend(ValidatorAlert(a.alert_type, f"{a.detail} [{inst.instance_id}]") for a in c.alerts)
    return _summarize(name, spec, instances, alerts, n_unres, n_cf, wall, replicate, budget, len(instances))


def v1(harness: Harness, spec: CandidateSpec, nominal: Instance, *, replicate: int | None = None) -> ValidatorResult:
    """V1, nominal objective ("execution accuracy"): one benchmark-like instance from the eval pool's ``nominal``
    profile (round integer data, moderate slack), not from the strengthened profile R. Its status check subsumes V0
    on that instance (a contract failure or a non-optimal status is flagged)."""
    return differential(harness, spec, [nominal], "V1", replicate=replicate, budget=1)


def v2(harness: Harness, spec: CandidateSpec, r_suite: list[Instance], n: int, *, replicate: int | None = None) -> ValidatorResult:
    """V2, differential on the first ``n`` instances of a random (R) eval suite."""
    return differential(harness, spec, r_suite[:n], "V2", replicate=replicate, budget=n)


def v3(harness: Harness, spec: CandidateSpec, targeted: list[Instance], n: int, *,
       replicate: int | None = None) -> ValidatorResult:
    """V3, differential on the first ``n`` instances of a targeted round-robin suite over the applicable profiles of
    P1-P7 (starting profile rotated per replicate, D-005)."""
    return differential(harness, spec, targeted[:n], "V3", replicate=replicate, budget=n)


def v3_preview(harness: Harness, spec: CandidateSpec, targeted: list[Instance], n: int, *,
               replicate: int | None = None) -> ValidatorResult:
    """V3 preview, differential on the first ``n`` instances of a targeted round-robin suite over P1-P4
    (rotated start per replicate). Preview because P5-P7 are not built in Sprint 1."""
    return differential(harness, spec, targeted[:n], "V3p", replicate=replicate, budget=n)


# ---------------------------------------------------------------------------------------------------------------------
# Formulation quality (reported for N1 and N2 only, D-004; never an error)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass
class QualityStats:
    candidate_id: str
    n: int
    mean_lp_gap: float  # (z_MIP - z_LP) / max(|z_MIP|, 1e-9), on the candidate's own objective
    max_lp_gap: float
    mean_nodes: float
    mean_solve_time_s: float  # wall clock
    max_solve_time_s: float
    mean_cpu_time_s: float  # process CPU time (insensitive to machine load)
    max_cpu_time_s: float

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def formulation_quality(cand: Any, candidate_id: str, instances: list[Instance], settings: SolverSettings) -> QualityStats:
    """Trusted code only (runs in-process): reference and correct controls."""
    gaps: list[float] = []
    nodes: list[float] = []
    times: list[float] = []
    cpus: list[float] = []
    for inst in instances:
        model = cand.build_model(inst.data)
        mip, _ = solve_model(model, settings)
        lp, _ = solve_model(relax_integrality(cand.build_model(inst.data)), settings)
        if mip.status == Outcome.OPTIMAL and lp.status == Outcome.OPTIMAL:
            assert mip.objective is not None and lp.objective is not None
            gaps.append((mip.objective - lp.objective) / max(abs(mip.objective), 1e-9))
        nodes.append(float(mip.node_count or 0))
        times.append(mip.wall_time_s)
        cpus.append(mip.cpu_time_s)
    return QualityStats(
        candidate_id=candidate_id,
        n=len(instances),
        mean_lp_gap=fmean(gaps) if gaps else float("nan"),
        max_lp_gap=max(gaps) if gaps else float("nan"),
        mean_nodes=fmean(nodes) if nodes else float("nan"),
        mean_solve_time_s=fmean(times) if times else float("nan"),
        max_solve_time_s=max(times) if times else float("nan"),
        mean_cpu_time_s=fmean(cpus) if cpus else float("nan"),
        max_cpu_time_s=max(cpus) if cpus else float("nan"),
    )


def timed(fn: Callable[[], Any]) -> tuple[Any, float]:
    t0 = time.perf_counter()
    out = fn()
    return out, time.perf_counter() - t0
