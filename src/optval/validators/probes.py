"""Probes X, S and W (D-005, add-ons to V2 and V3); trusted side.

Every probe runs on one eval instance and returns a ``ProbeOutcome`` with named sub-checks. A probe flag is a *raw
alert* (``AlertType.PROBE``); reports classify it with the oracle label of the candidate (D-005 reporting columns):
a detection on an oracle-faulty candidate, a region-only discrepancy on an oracle-equivalent control that is
region-different by design (N3), and a strict false alarm on the reference and on N1, N2, N4, N5.

X  cross-injection, both directions
   c2r_infeasible  the candidate's optimum is infeasible in the reference (integrality within 1e-6, then minimum
                   distance <= 1e-6; ``Harness.inject``)
   c2r_cost        the recomputed cost of the candidate's optimum differs from the reference optimum (the value check)
   r2c_infeasible  the reference optimum (polished: integer variables rounded, LP re-solve) is infeasible in the
                   candidate (integrality of the candidate's integer decision variables, then minimum distance)
   r2c_cost        the candidate's own objective at the reference optimum, divided by the declared unit factor,
                   differs from the reference cost of that point (also: unbounded there)
S  separation: maximize each requirement group's violation over the candidate's feasible set (``probe_exec``);
   sub-check ``s_<group>`` per requirement group and ``s_integrality`` for binary decisions
W  witnesses: reference optima under ``witnesses`` deterministic random objective vectors (polished, cached), each
   injected into the candidate
   infeasible      a witness is infeasible in the candidate (the candidate forbids a decision the specification allows)
   cost            the candidate's own objective at a witness, divided by the unit factor, differs from the reference
                   cost of the witness. D-005 says W "must stay feasible and return the same cost", and also that S and
                   W do not see objective errors; the cost sub-check is therefore reported separately (TODO confirm
                   in protocol-v1).

Random witness objectives: coefficient ``U(-1, 1) / max(1, bound_name)`` per decision entry, with ``bound_name``
the family's valid decision bound, seeded by the instance hash and the witness index. Witnesses and polished
reference optima are cached in the ``ReferenceCache`` under the keys ``<spec>#W<k>`` and ``<spec>#P``.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Hashable

import numpy as np
import pyomo.environ as pyo

from optval.config import ProbeConfig
from optval.solver import solve_model
from optval.types import CandidateResult, CandidateSpec, Decisions, Family, Instance, Outcome, SolverSettings, SolveRecord
from optval.validators.core import Harness

PROBES = ("X", "S", "W")


@dataclass
class ProbeOutcome:
    probe: str
    instance_id: str
    flagged: bool = False
    unresolved: bool = False
    na: bool = False  # not applicable (contract failure, reference not optimal)
    sub: dict[str, bool] = field(default_factory=dict)
    directional_unresolved: dict[str, bool] = field(default_factory=dict)
    details: list[str] = field(default_factory=list)
    solver_calls: int = 0
    wall_time_s: float = 0.0

    def finish(self) -> "ProbeOutcome":
        self.flagged = any(self.sub.values())
        return self

    def to_dict(self) -> dict[str, Any]:
        result = {"probe": self.probe, "flagged": self.flagged, "unresolved": self.unresolved, "na": self.na,
                "sub": {k: v for k, v in self.sub.items() if v}, "details": self.details[:5],
                "solver_calls": self.solver_calls, "wall_time_s": round(self.wall_time_s, 4)}
        if self.directional_unresolved:
            result["directional_unresolved"] = dict(self.directional_unresolved)
        return result


# ---------------------------------------------------------------------------------------------------------------------
# Reference-side points (trusted)
# ---------------------------------------------------------------------------------------------------------------------


def _entries(family: Family, data: dict[str, Any]) -> list[tuple[str, Hashable]]:
    exp = family.expected_indices(data)
    return [(n, i) for n in sorted(exp) for i in sorted(exp[n], key=repr)]


def polished_solve(family: Family, data: dict[str, Any], settings: SolverSettings,
                   objective: dict[tuple[str, Hashable], float] | None = None) -> CandidateResult:
    """Solve the reference (optionally under a replacement objective over the decisions), then fix its integer
    variables to their rounded values and re-solve the LP, so the returned point has exact integer values."""
    m = family.build_model(data)
    exprs = family.decision_expressions(m)
    if objective is not None:
        for o in m.component_data_objects(pyo.Objective, active=True):
            o.deactivate()
        m.wit_obj = pyo.Objective(expr=sum(c * exprs[n][i] for (n, i), c in objective.items()), sense=pyo.minimize)
    rec, loaded = solve_model(m, settings)
    if rec.status != Outcome.OPTIMAL or not loaded:
        return CandidateResult(rec)
    ints = [v for v in m.component_data_objects(pyo.Var, descend_into=True) if v.is_integer() or v.is_binary()]
    for v in ints:
        v.fix(float(round(v.value)) if v.value is not None else 0.0)
    rec2, loaded2 = solve_model(m, settings)
    rec.solver_calls += rec2.solver_calls
    if rec2.status != Outcome.OPTIMAL or not loaded2:
        rec.status = Outcome.NUMERICAL_UNCERTAIN
        rec.detail = f"polishing failed: {rec2.status.value}"
        return CandidateResult(rec)
    dec: Decisions = {n: {i: float(pyo.value(e)) for i, e in vals.items()} for n, vals in exprs.items()}
    rec.objective = rec2.objective
    return CandidateResult(rec, dec)


def witness_objective(family: Family, inst: Instance, k: int) -> dict[tuple[str, Hashable], float]:
    bounds = family.decision_bounds(inst.data) if family.decision_bounds else {}
    rng = np.random.default_rng([int(inst.hash[:15], 16), k])
    ents = _entries(family, inst.data)
    coefs = rng.uniform(-1.0, 1.0, size=len(ents))
    return {e: float(c) / max(1.0, float(bounds.get(e[0], 1.0))) for e, c in zip(ents, coefs)}


class Prober:
    def __init__(self, harness: Harness, cfg: ProbeConfig) -> None:
        self.h = harness
        self.cfg = cfg
        self.family = harness.family
        self._memo: dict[tuple[str, str, str], ProbeOutcome] = {}

    # -- reference-side points, cached --------------------------------------------------------------------------------

    def reference_point(self, inst: Instance) -> CandidateResult:
        key = f"{self.family.spec_id}#P"

        def solve() -> CandidateResult:
            r = polished_solve(self.family, inst.data, self.h.settings)
            self.h.reference_probe_solver_calls += r.record.solver_calls
            return r

        return self.h.cache.get_or_solve(key, inst.hash, solve)

    def witnesses(self, inst: Instance) -> list[CandidateResult]:
        out = []
        for k in range(self.cfg.witnesses):
            key = f"{self.family.spec_id}#W{k}"

            def solve(k: int = k) -> CandidateResult:
                r = polished_solve(self.family, inst.data, self.h.settings, witness_objective(self.family, inst, k))
                self.h.reference_probe_solver_calls += r.record.solver_calls
                return r

            out.append(self.h.cache.get_or_solve(key, inst.hash, solve))
        return out

    def precompute(self, inst: Instance) -> None:
        self.reference_point(inst)
        self.witnesses(inst)

    # -- helpers ------------------------------------------------------------------------------------------------------

    def _inject_request(self, inst: Instance, points: list[Decisions], cost: bool = True) -> dict[str, Any]:
        keys = _entries(self.family, inst.data)
        return {"kind": "inject", "keys": keys, "points": [[p[n][i] for n, i in keys] for p in points],
                "cost": cost, "tol": self.h.tol.injection_tol, "int_tol": self.h.tol.integrality_tol}

    def _cost_mismatch(self, spec: CandidateSpec, r: dict[str, Any], ref_cost: float) -> tuple[bool | None, str]:
        """Compare the candidate's own objective at a fixed point with the reference cost of that point."""
        if r.get("objective") is not None:
            own = float(r["objective"]) / spec.unit_factor
            ok = self.h.tol.objectives_match(own, ref_cost)
            return (not ok), f"own objective {own:.6g} vs reference cost {ref_cost:.6g}"
        status = r.get("objective_status", "")
        if status == Outcome.PROVEN_UNBOUNDED.value:
            return True, "candidate objective unbounded with the decisions fixed"
        # PROVEN_INFEASIBLE cannot be a finding here: the injection stage already found a candidate-feasible point
        # in the cost stage's region, so infeasibility is a solver contradiction (probe_exec falls back to an LP with
        # fixed integers first) and stays unresolved.
        return None, f"cost stage unresolved: {status}"

    def _base_checks(self, spec: CandidateSpec, inst: Instance, name: str) -> tuple[ProbeOutcome, CandidateResult, CandidateResult] | ProbeOutcome:
        o = ProbeOutcome(name, inst.instance_id)
        ref = self.h.reference(inst)
        cand = self.h.candidate(spec, inst)
        if cand.record.status == Outcome.CONTRACT_FAIL:
            o.na = True
            o.details.append("contract_fail")
            return o
        if ref.record.status != Outcome.OPTIMAL:
            o.na = True
            o.details.append(f"reference {ref.record.status.value}")
            return o
        return o, ref, cand

    def _memoized(self, spec: CandidateSpec, inst: Instance, name: str, fn: Any) -> ProbeOutcome:
        key = (spec.candidate_id, inst.hash, name)
        if key not in self._memo:
            t0 = time.perf_counter()
            calls0 = self.h.probe_solver_calls + self.h.injection_solver_calls
            o = fn(spec, inst)
            o.wall_time_s = time.perf_counter() - t0
            o.solver_calls = self.h.probe_solver_calls + self.h.injection_solver_calls - calls0
            self._memo[key] = o.finish()
        return self._memo[key]

    # -- X ------------------------------------------------------------------------------------------------------------

    def x(self, spec: CandidateSpec, inst: Instance) -> ProbeOutcome:
        return self._memoized(spec, inst, "X", self._x)

    def _x(self, spec: CandidateSpec, inst: Instance) -> ProbeOutcome:
        base = self._base_checks(spec, inst, "X")
        if isinstance(base, ProbeOutcome):
            return base
        o, ref, cand = base
        cs = cand.record.status
        if cs.unresolved:
            o.unresolved = True
            o.directional_unresolved["c2r"] = True
            o.directional_unresolved["r2c"] = True  # legacy X exits here before either injection direction runs
            o.details.append("c2r unresolved: candidate optimum unavailable")
            o.details.append("r2c unresolved: skipped because candidate optimum is unavailable")
            return o
        # candidate optimum -> reference
        if cs == Outcome.OPTIMAL:
            assert cand.decisions is not None and cand.record.recomputed_objective is not None
            o.sub["c2r_cost"] = not self.h.tol.objectives_match(cand.record.recomputed_objective,
                                                                ref.record.recomputed_objective)
            inj = self.h.inject(inst, cand.decisions)
            if inj.feasible is None:
                o.unresolved = True
                o.directional_unresolved["c2r"] = True
                o.details.append("c2r unresolved: injected point feasibility unavailable")
            o.sub["c2r_infeasible"] = inj.feasible is False
            if inj.feasible is False:
                o.details.append("c2r: " + ("; ".join(inj.integrality_violations[:2]) or f"distance {inj.distance:.3g}"))
        # reference optimum -> candidate
        pt = self.reference_point(inst)
        if pt.decisions is None:
            o.unresolved = True
            o.directional_unresolved["r2c"] = True
            o.details.append("r2c unresolved: reference optimum unavailable")
            return o
        resp = self.h.probe(spec, inst, self._inject_request(inst, [pt.decisions]))
        if "error" in resp:
            o.unresolved = True
            o.directional_unresolved["r2c"] = True
            o.details.append("r2c unresolved: " + resp["error"][:200])
            o.details.append("r2c probe error: " + resp["error"][:200])
            return o
        r = resp["results"][0]
        if r["feasible"] is False:
            o.sub["r2c_infeasible"] = True
            o.details.append("r2c: " + ("; ".join(r["integrality_violations"][:2]) or f"distance {r['distance']}"))
        elif r["feasible"] is True:
            mis, det = self._cost_mismatch(spec, r, self.family.recompute_cost(inst.data, pt.decisions))
            if mis is None:
                o.unresolved = True
                o.directional_unresolved["r2c"] = True
                o.details.append("r2c unresolved: objective comparison unavailable")
            o.sub["r2c_cost"] = bool(mis)
            if mis:
                o.details.append("r2c cost: " + det)
        else:
            o.unresolved = True
            o.directional_unresolved["r2c"] = True
            o.details.append("r2c unresolved: injected feasibility unavailable")
        return o

    # -- W ------------------------------------------------------------------------------------------------------------

    def w(self, spec: CandidateSpec, inst: Instance) -> ProbeOutcome:
        return self._memoized(spec, inst, "W", self._w)

    def _w(self, spec: CandidateSpec, inst: Instance) -> ProbeOutcome:
        base = self._base_checks(spec, inst, "W")
        if isinstance(base, ProbeOutcome):
            return base
        o, _, _ = base
        pts = [w.decisions for w in self.witnesses(inst) if w.decisions is not None]
        if len(pts) < self.cfg.witnesses:
            o.unresolved = True
            o.details.append(f"only {len(pts)} witnesses solved")
        if not pts:
            return o
        resp = self.h.probe(spec, inst, self._inject_request(inst, pts))
        if "error" in resp:
            o.unresolved = True
            o.details.append("probe error: " + resp["error"][:200])
            return o
        inf = cost = False
        for k, (pt, r) in enumerate(zip(pts, resp["results"])):
            if r["feasible"] is False:
                inf = True
                o.details.append(f"w{k} infeasible: " + ("; ".join(r["integrality_violations"][:1]) or f"distance {r['distance']}"))
            elif r["feasible"] is True:
                mis, det = self._cost_mismatch(spec, r, self.family.recompute_cost(inst.data, pt))
                if mis is None:
                    o.unresolved = True
                if mis:
                    cost = True
                    o.details.append(f"w{k} cost: " + det)
            else:
                o.unresolved = True
        o.sub["infeasible"] = inf
        o.sub["cost"] = cost
        return o

    # -- S ------------------------------------------------------------------------------------------------------------

    def separation_request(self, inst: Instance) -> dict[str, Any]:
        fam = self.family
        assert fam.requirements is not None, f"{fam.spec_id} has no requirement rows"
        rows = []
        for g in fam.requirements(inst.data):
            for row in g.rows:
                for name, terms, rhs in row.as_leq():
                    scale = max(1.0, abs(rhs), max((abs(c) for _, _, c in terms), default=1.0))
                    rows.append({"group": g.name, "name": name, "terms": [list(t) for t in terms], "rhs": rhs,
                                 "scale": scale})
        exp = fam.expected_indices(inst.data)
        binary = [(n, i) for n in fam.binary_decisions for i in sorted(exp[n], key=repr)]
        bounds = fam.decision_bounds(inst.data) if fam.decision_bounds else {}
        box = {n: self.cfg.box_factor * max(1.0, float(bounds.get(n, 1.0))) for n in exp}
        return {"kind": "separation", "rows": rows, "binary": binary, "box": box,
                "tol": self.cfg.separation_tol, "max_retries": self.cfg.max_retries}

    def s(self, spec: CandidateSpec, inst: Instance) -> ProbeOutcome:
        return self._memoized(spec, inst, "S", self._s)

    def _s(self, spec: CandidateSpec, inst: Instance) -> ProbeOutcome:
        o = ProbeOutcome("S", inst.instance_id)
        if self.h.candidate(spec, inst).record.status == Outcome.CONTRACT_FAIL:
            o.na = True
            return o
        resp = self.h.probe(spec, inst, self.separation_request(inst))
        if "error" in resp:
            o.unresolved = True
            o.details.append("probe error: " + resp["error"][:200])
            return o
        for g in resp["groups"]:
            o.sub[f"s_{g['group']}"] = bool(g["flag"])
            if g["flag"]:
                o.details.append(f"{g['group']}: {g['row']} violated by {g['violation']:.3g}")
            if str(g.get("status", "")).startswith("unresolved"):
                o.unresolved = True
        return o

    def run_all(self, spec: CandidateSpec, inst: Instance) -> dict[str, ProbeOutcome]:
        return {"X": self.x(spec, inst), "S": self.s(spec, inst), "W": self.w(spec, inst)}


def reference_solve_record(res: CandidateResult) -> SolveRecord:  # pragma: no cover - convenience for reports
    return res.record
