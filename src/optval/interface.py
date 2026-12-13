"""Candidate contract and execution (D-003 item 1, D-005 ``CONTRACT_FAIL``).

A candidate is Python/Pyomo code exposing two functions:

    build_model(data: dict) -> pyomo.environ.ConcreteModel
    decision_expressions(model) -> dict[str, Mapping[index, pyomo expression]]

The harness reads a solution only through ``decision_expressions``, so a candidate may use any internal variables.

Execution is split in two steps so that untrusted code never touches the verdict:
1. ``execute_candidate`` (runs in-process for trusted code, or inside a sandbox worker) builds, solves and evaluates the
   decision expressions. It returns a plain, picklable dict.
2. ``finalize`` (always in the parent) enforces the contract strictly: exact decision names, exact index sets, finite
   values; then recomputes the cost with the family's independent cost function.

``SandboxExecutor`` runs step 1 in a persistent spawned subprocess with a hard wall-clock deadline. On a timeout or a
crash the worker is killed and restarted, and the solve is recorded as ``CONTRACT_FAIL`` ("exceeds the sandbox limit").
Limitations (TODO before LLM candidates are executed): no network isolation and no memory limit are enforced yet.
"""

from __future__ import annotations

import copy
import importlib
import importlib.util
import multiprocessing as mp
import sys
import time
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Hashable, Mapping, Protocol

import pyomo.environ as pyo

from optval.config import SandboxConfig
from optval.probe_exec import execute_probe
from optval.solver import polish_integer_solution, solve_model
from optval.types import (
    CandidateResult,
    Decisions,
    Family,
    Outcome,
    SolverSettings,
    SolveRecord,
    Tolerances,
    is_finite_number,
)

# ---------------------------------------------------------------------------------------------------------------------
# Loading candidates
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ModelCandidate:
    """Bundle of the two contract functions; mutants and controls are instances of this class."""

    build_model: Callable[[dict], pyo.ConcreteModel]
    decision_expressions: Callable[[pyo.ConcreteModel], dict]


class _HasContract(Protocol):
    build_model: Callable[[dict], Any]
    decision_expressions: Callable[[Any], dict]


def load_candidate(ref: str) -> _HasContract:
    """Resolve ``"pkg.module:attr"``, ``"pkg.module"``, ``"path/to/file.py"`` or ``"path/to/file.py:attr"``."""
    target, _, attr = ref.rpartition(":") if ":" in ref and not ref.endswith(".py") else (ref, "", "")
    if target.endswith(".py"):
        path = Path(target).resolve()
        name = f"optval_candidate_{abs(hash(str(path)))}"
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load candidate file {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    else:
        module = importlib.import_module(target)
    obj: Any = getattr(module, attr) if attr else module
    for fn in ("build_model", "decision_expressions"):
        if not callable(getattr(obj, fn, None)):
            raise AttributeError(f"candidate {ref!r} has no callable {fn}()")
    return obj


# ---------------------------------------------------------------------------------------------------------------------
# Step 1: execute (untrusted side)
# ---------------------------------------------------------------------------------------------------------------------


def _contract_fail(detail: str, settings: SolverSettings, build_time_s: float = 0.0) -> dict[str, Any]:
    rec = SolveRecord(status=Outcome.CONTRACT_FAIL, detail=detail[:1000], settings=settings.to_dict(),
                      build_time_s=build_time_s)
    return {"record": rec.to_dict(), "indices": None, "values": None}


def _items(obj: Any) -> list[tuple[Hashable, Any]]:
    if isinstance(obj, Mapping) or hasattr(obj, "items"):
        return list(obj.items())
    raise TypeError(f"decision entry of type {type(obj).__name__} is not a mapping from index to expression")


def execute_candidate(cand: _HasContract, data: dict, settings: SolverSettings, build_timeout_s: float) -> dict:
    """Build, solve and read the decisions of one candidate on one instance. Never raises."""
    t0 = time.perf_counter()
    try:
        model = cand.build_model(copy.deepcopy(data))
        exprs = cand.decision_expressions(model)
        if not isinstance(exprs, Mapping):
            raise TypeError("decision_expressions() must return a dict")
        collected = {str(name): _items(entry) for name, entry in exprs.items()}
    except Exception as exc:
        return _contract_fail(f"build failed: {type(exc).__name__}: {exc}", settings, time.perf_counter() - t0)
    build_time = time.perf_counter() - t0
    if build_time > build_timeout_s:
        return _contract_fail(f"build exceeded sandbox limit ({build_time:.2f}s > {build_timeout_s}s)", settings,
                              build_time)
    if not isinstance(model, pyo.ConcreteModel):
        return _contract_fail(f"build_model returned {type(model).__name__}, not ConcreteModel", settings, build_time)
    n_obj = sum(1 for _ in model.component_data_objects(pyo.Objective, active=True))
    if n_obj != 1:
        return _contract_fail(f"model has {n_obj} active objectives, expected 1", settings, build_time)

    rec, loaded = solve_model(model, settings)
    if settings.polish_integers and rec.status == Outcome.OPTIMAL and loaded:
        polish_integer_solution(model, settings, rec)
    rec.build_time_s = build_time
    indices = {name: [idx for idx, _ in items] for name, items in collected.items()}
    values: dict[str, dict[Hashable, float | None]] | None = None
    if rec.status == Outcome.OPTIMAL and loaded:
        try:
            values = {
                name: {idx: (None if (v := pyo.value(e, exception=False)) is None else float(v)) for idx, e in items}
                for name, items in collected.items()
            }
        except Exception as exc:
            return _contract_fail(f"decision expressions not evaluable: {type(exc).__name__}: {exc}", settings,
                                  build_time)
    return {"record": rec.to_dict(), "indices": indices, "values": values}


# ---------------------------------------------------------------------------------------------------------------------
# Step 2: finalize (trusted side)
# ---------------------------------------------------------------------------------------------------------------------


def _show(items: set, k: int = 3) -> str:
    return ", ".join(repr(x) for x in sorted(items, key=repr)[:k]) + (" ..." if len(items) > k else "")


def check_index_sets(indices: Mapping[str, list] | None, expected: Mapping[str, set]) -> str | None:
    if indices is None:
        return "no decision indices returned"
    got_names, exp_names = set(indices), set(expected)
    if got_names != exp_names:
        return f"decision names {sorted(got_names)} != expected {sorted(exp_names)}"
    for name, exp in expected.items():
        got = list(indices[name])
        got_set = set(got)
        if len(got) != len(got_set):
            return f"{name}: duplicate indices"
        if got_set != exp:
            return f"{name}: index set mismatch (missing: {_show(exp - got_set)}; extra: {_show(got_set - exp)})"
    return None


def check_values(values: Mapping[str, Mapping[Hashable, Any]] | None, bound: float) -> tuple[Decisions | None, str | None]:
    if values is None:
        return None, "no decision values returned for an optimal solve"
    out: Decisions = {}
    for name, vals in values.items():
        out[name] = {}
        for idx, v in vals.items():
            if v is None:
                return None, f"{name}[{idx!r}] has no value (variable not in the solved model)"
            if not is_finite_number(v, bound):
                return None, f"{name}[{idx!r}] = {v!r} is not finite or exceeds {bound:g}"
            out[name][idx] = float(v)
    return out, None


def finalize(raw: Mapping[str, Any], family: Family, data: dict, tol: Tolerances) -> CandidateResult:
    rec = SolveRecord.from_dict(raw["record"])
    if rec.status == Outcome.CONTRACT_FAIL:
        return CandidateResult(rec)
    err = check_index_sets(raw.get("indices"), family.expected_indices(data))
    if err is None and rec.status == Outcome.OPTIMAL:
        decisions, err = check_values(raw.get("values"), tol.finite_max_abs)
        if err is None and decisions is not None:
            rec.recomputed_objective = float(family.recompute_cost(data, decisions))
            return CandidateResult(rec, decisions)
    if err is not None:
        rec.status = Outcome.CONTRACT_FAIL
        rec.detail = err[:1000]
    return CandidateResult(rec)


# ---------------------------------------------------------------------------------------------------------------------
# Executors
# ---------------------------------------------------------------------------------------------------------------------


class Executor(Protocol):
    def run(self, data: dict) -> dict: ...

    def run_probe(self, data: dict, request: dict) -> dict: ...

    def close(self) -> None: ...


class InProcessExecutor:
    """For trusted code only (reference models, unit tests)."""

    def __init__(self, cand: _HasContract | str, settings: SolverSettings, build_timeout_s: float = 5.0) -> None:
        self.cand = load_candidate(cand) if isinstance(cand, str) else cand
        self.settings = settings
        self.build_timeout_s = build_timeout_s

    def run(self, data: dict) -> dict:
        return execute_candidate(self.cand, data, self.settings, self.build_timeout_s)

    def run_probe(self, data: dict, request: dict) -> dict:
        return execute_probe(self.cand, data, request, self.settings, self.build_timeout_s)

    def close(self) -> None:
        pass


def _worker_main(conn: Any, ref: str, settings: SolverSettings, build_timeout_s: float) -> None:  # pragma: no cover
    """Sandbox worker loop (runs in a spawned subprocess)."""
    try:
        cand = load_candidate(ref)
    except BaseException as exc:
        conn.send(("ready", f"load failed: {type(exc).__name__}: {exc}"))
        conn.close()
        return
    conn.send(("ready", None))
    while True:
        try:
            msg = conn.recv()
        except EOFError:
            break
        if msg is None:
            break
        try:
            if isinstance(msg, tuple) and msg and msg[0] == "probe":
                conn.send(execute_probe(cand, msg[1], msg[2], settings, build_timeout_s))
            else:
                conn.send(execute_candidate(cand, msg, settings, build_timeout_s))
        except BaseException:
            if isinstance(msg, tuple):
                conn.send({"error": "worker error: " + traceback.format_exc(limit=3), "solver_calls": 0,
                           "wall_time_s": 0.0})
            else:
                conn.send(_contract_fail("worker error: " + traceback.format_exc(limit=3), settings))
    conn.close()


class SandboxExecutor:
    """Runs a candidate in a persistent spawned subprocess with a hard deadline per call."""

    def __init__(self, ref: str, settings: SolverSettings, sandbox: SandboxConfig) -> None:
        self.ref = ref
        self.settings = settings
        self.sandbox = sandbox
        self._ctx = mp.get_context("spawn")
        self._proc: Any = None
        self._conn: Any = None
        self._load_error: str | None = None
        self.restarts = 0

    @property
    def deadline_s(self) -> float:
        # build + up to two solver runs (infeasible-or-unbounded is re-solved once without presolve) + grace
        return self.sandbox.build_timeout_s + 2 * self.settings.time_limit_s + self.sandbox.grace_s

    def _start(self) -> None:
        parent, child = self._ctx.Pipe()
        proc = self._ctx.Process(
            target=_worker_main, args=(child, self.ref, self.settings, self.sandbox.build_timeout_s), daemon=True
        )
        proc.start()
        child.close()
        self._proc, self._conn = proc, parent
        if not parent.poll(self.sandbox.startup_timeout_s):
            self._kill()
            self._load_error = "sandbox worker did not start in time"
            return
        try:
            _, err = parent.recv()
        except EOFError:
            err = "sandbox worker died during startup"
        if err:
            self._load_error = err
            self._kill()

    def _kill(self) -> None:
        if self._proc is not None:
            if self._proc.is_alive():
                self._proc.kill()
            self._proc.join(timeout=5)
        if self._conn is not None:
            self._conn.close()
        self._proc, self._conn = None, None

    def _call(self, msg: Any, deadline_s: float) -> tuple[Any, str | None]:
        if self._load_error is None and self._proc is None:
            self._start()
        if self._load_error is not None:
            return None, self._load_error
        try:
            self._conn.send(msg)
            if self._conn.poll(deadline_s):
                return self._conn.recv(), None
            detail = f"exceeds the sandbox limit ({deadline_s:.1f}s wall clock); worker killed"
        except (EOFError, OSError, BrokenPipeError) as exc:
            detail = f"sandbox worker crashed: {type(exc).__name__}"
        self._kill()
        self.restarts += 1
        return None, detail

    def run(self, data: dict) -> dict:
        t0 = time.perf_counter()
        out, err = self._call(data, self.deadline_s)
        if err is None:
            return out
        out = _contract_fail(err, self.settings)
        out["record"]["wall_time_s"] = time.perf_counter() - t0
        return out

    def run_probe(self, data: dict, request: dict) -> dict:
        """Probe request (``optval.probe_exec``). Deadline: build plus ``probe_max_solves`` solver time limits."""
        deadline = self.sandbox.build_timeout_s + self.sandbox.probe_max_solves * self.settings.time_limit_s + self.sandbox.grace_s
        out, err = self._call(("probe", data, request), deadline)
        if err is None:
            return out
        return {"error": err, "solver_calls": 0, "wall_time_s": 0.0}

    def close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.send(None)
            except (OSError, BrokenPipeError):
                pass
        if self._proc is not None:
            self._proc.join(timeout=5)
        self._kill()

    def __enter__(self) -> "SandboxExecutor":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()
