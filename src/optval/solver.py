"""Deterministic HiGHS wrapper and the reference-solution cache.

Every solve is classified into exactly one ``Outcome`` (D-005). The wrapper records the primal bound (incumbent),
dual bound, MIP gap, node count, wall time and the settings used. HiGHS runs single-threaded with a fixed random seed.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any, Callable, Hashable

import pyomo.environ as pyo
from pyomo.contrib.appsi.base import TerminationCondition as TC
from pyomo.contrib.appsi.solvers import Highs

from optval.types import CandidateResult, Decisions, Outcome, SolverSettings, SolveRecord


def solver_version() -> str:
    try:
        return "highs-" + ".".join(str(x) for x in Highs().version())
    except Exception:  # pragma: no cover - defensive
        return "highs-unknown"


def _make_solver(settings: SolverSettings, presolve: bool = True) -> Highs:
    s = Highs()
    s.config.time_limit = settings.time_limit_s
    s.config.mip_gap = settings.mip_rel_gap
    s.config.load_solution = False
    s.config.stream_solver = False
    opts: dict[str, Any] = {
        "threads": settings.threads,
        "random_seed": settings.random_seed,
        "mip_rel_gap": settings.mip_rel_gap,
        "mip_abs_gap": settings.mip_abs_gap,
        "primal_feasibility_tolerance": settings.primal_feasibility_tolerance,
        "mip_feasibility_tolerance": settings.mip_feasibility_tolerance,
        "output_flag": False,
    }
    if not presolve:
        opts["presolve"] = "off"
    s.highs_options = opts
    return s


def _finite(x: Any) -> float | None:
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def relax_integrality(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    """Return a clone with every integer or binary variable made continuous with the same bounds."""
    clone = model.clone()
    for v in clone.component_data_objects(pyo.Var, descend_into=True):
        if v.is_integer() or v.is_binary():
            lb, ub = v.bounds
            v.domain = pyo.Reals
            v.setlb(lb)
            v.setub(ub)
    return clone


def solve_model(model: pyo.ConcreteModel, settings: SolverSettings) -> tuple[SolveRecord, bool]:
    """Solve ``model`` with HiGHS. Returns the record and whether a solution was loaded into the model."""
    rec = SolveRecord(status=Outcome.NUMERICAL_UNCERTAIN, settings=settings.to_dict())
    loaded = False

    def _run(presolve: bool) -> tuple[Any, Highs, float, float]:
        solver = _make_solver(settings, presolve=presolve)
        t0, c0 = time.perf_counter(), time.process_time()
        res = solver.solve(model)
        return res, solver, time.perf_counter() - t0, time.process_time() - c0

    try:
        res, solver, dt, dc = _run(presolve=True)
        rec.solver_calls = 1
        rec.wall_time_s, rec.cpu_time_s = dt, dc
        tc = res.termination_condition
        if tc == TC.infeasibleOrUnbounded:  # disambiguate once without presolve
            res, solver, dt, dc = _run(presolve=False)
            rec.solver_calls += 1
            rec.wall_time_s += dt
            rec.cpu_time_s += dc
            tc = res.termination_condition
    except Exception as exc:  # solver error is unresolved, not a detection
        rec.status = Outcome.NUMERICAL_UNCERTAIN
        rec.termination = "exception"
        rec.detail = f"{type(exc).__name__}: {exc}"[:500]
        return rec, False

    rec.termination = str(getattr(tc, "name", tc))
    rec.primal_bound = _finite(res.best_feasible_objective)
    rec.dual_bound = _finite(res.best_objective_bound)
    if rec.primal_bound is not None and rec.dual_bound is not None:
        rec.mip_gap = abs(rec.primal_bound - rec.dual_bound) / max(abs(rec.primal_bound), 1e-10)
    highs = getattr(solver, "_solver_model", None)  # highspy.Highs; private attribute of APPSI
    if highs is not None:
        try:
            nodes = int(highs.getInfo().mip_node_count)
            rec.node_count = nodes if nodes >= 0 else 0
        except Exception:  # pragma: no cover - defensive
            rec.node_count = None

    if tc == TC.optimal:
        p, d = rec.primal_bound, rec.dual_bound
        allowed = max(settings.mip_abs_gap, settings.mip_rel_gap * max(abs(p or 0.0), 1.0)) * 1.5 + 1e-9
        if p is None or d is None or abs(p - d) > allowed:
            rec.status = Outcome.NUMERICAL_UNCERTAIN
            rec.detail = "optimal status but bounds inconsistent within tolerance"
        else:
            try:
                res.solution_loader.load_vars()
                loaded = True
                rec.status = Outcome.OPTIMAL
                rec.objective = p
            except Exception as exc:
                rec.status = Outcome.NUMERICAL_UNCERTAIN
                rec.detail = f"could not load solution: {exc}"[:500]
    elif tc == TC.infeasible:
        rec.status = Outcome.PROVEN_INFEASIBLE
    elif tc == TC.unbounded:
        rec.status = Outcome.PROVEN_UNBOUNDED
    elif tc == TC.maxTimeLimit:
        rec.status = Outcome.TIMEOUT
    else:
        rec.status = Outcome.NUMERICAL_UNCERTAIN
        rec.detail = rec.detail or f"termination {rec.termination}"
    return rec, loaded


# ---------------------------------------------------------------------------------------------------------------------
# Reference cache
# ---------------------------------------------------------------------------------------------------------------------


def _encode_index(idx: Hashable) -> Any:
    return list(idx) if isinstance(idx, tuple) else idx


def _decode_index(idx: Any) -> Hashable:
    return tuple(idx) if isinstance(idx, list) else idx


def encode_decisions(dec: Decisions | None) -> dict[str, list] | None:
    if dec is None:
        return None
    return {name: [[_encode_index(k), v] for k, v in vals.items()] for name, vals in dec.items()}


def decode_decisions(enc: dict[str, list] | None) -> Decisions | None:
    if enc is None:
        return None
    return {name: {_decode_index(k): float(v) for k, v in pairs} for name, pairs in enc.items()}


class ReferenceCache:
    """Reference solutions keyed by ``(spec_id, instance_hash)``.

    The solver settings fingerprint (settings + solver version) is stored with the cache; a cache written under other
    settings is discarded on load, so a key never maps to a solve made with different tolerances (D-005).
    """

    def __init__(self, fingerprint: str, path: Path | None = None) -> None:
        self.fingerprint = fingerprint
        self.path = path
        self._mem: dict[tuple[str, str], CandidateResult] = {}
        self.hits = 0
        self.misses = 0
        if path is not None and path.exists():
            self._load(path)

    def __len__(self) -> int:
        return len(self._mem)

    def _load(self, path: Path) -> None:
        try:
            blob = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            return
        if blob.get("fingerprint") != self.fingerprint:
            return
        for e in blob.get("entries", []):
            key = (e["spec_id"], e["instance_hash"])
            self._mem[key] = CandidateResult(SolveRecord.from_dict(e["record"]), decode_decisions(e["decisions"]))

    def save(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        entries = [
            {"spec_id": s, "instance_hash": h, "record": r.record.to_dict(), "decisions": encode_decisions(r.decisions)}
            for (s, h), r in sorted(self._mem.items())
        ]
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"fingerprint": self.fingerprint, "entries": entries}))
        tmp.replace(self.path)

    def get(self, spec_id: str, instance_hash: str) -> CandidateResult | None:
        r = self._mem.get((spec_id, instance_hash))
        if r is None:
            self.misses += 1
        else:
            self.hits += 1
        return r

    def put(self, spec_id: str, instance_hash: str, result: CandidateResult) -> None:
        self._mem[(spec_id, instance_hash)] = result

    def get_or_solve(self, spec_id: str, instance_hash: str, solve: Callable[[], CandidateResult]) -> CandidateResult:
        r = self.get(spec_id, instance_hash)
        if r is None:
            r = solve()
            self.put(spec_id, instance_hash, r)
        return r
