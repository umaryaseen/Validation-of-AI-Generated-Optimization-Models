"""Candidate contract and execution (D-003 item 1, D-005 ``CONTRACT_FAIL``).

A candidate is Python/Pyomo code exposing two functions:

    build_model(data: dict) -> pyomo.environ.ConcreteModel
    decision_expressions(model) -> dict[str, Mapping[index, pyomo expression]]

The harness reads a solution only through ``decision_expressions``, so a candidate may use any internal variables.

Execution is split into two steps:
1. ``execute_candidate`` (runs in-process for trusted code, or inside a sandbox worker) builds, solves and evaluates the
   decision expressions. It returns a plain dict.
2. ``finalize`` (always in the parent) enforces the contract strictly: exact decision names, exact index sets, finite
   values; then recomputes the cost with the family's independent cost function.

``SandboxExecutor`` runs step 1 in a persistent subprocess with source checks, process guards and a wall-clock
deadline. On a timeout or crash the worker is killed and the request is recorded as ``CONTRACT_FAIL`` (D-005).
"""

from __future__ import annotations

import copy
import importlib
import importlib.util
import logging
import socket
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Hashable, Mapping, Protocol

import pyomo.environ as pyo

from optval.config import SandboxConfig
from optval.probe_exec import execute_probe
from optval.sandbox import compile_candidate, decode_result, read_message, send_message, worker_environment, worker_rss_bytes
from optval.solver import polish_integer_solution, relax_integrality, solve_model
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

_LOG = logging.getLogger(__name__)
_REPORTED_MEMORY_WARNINGS: set[str] = set()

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


def load_candidate(ref: str, *, precheck_source: bool = False) -> _HasContract:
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
        if precheck_source:
            exec(compile_candidate(path), module.__dict__)
        else:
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


def execute_candidate(cand: _HasContract, data: dict, settings: SolverSettings, build_timeout_s: float, *,
                      read_decisions: bool = True, relax: bool = False) -> dict:
    """Build, solve and read the decisions of one candidate on one instance. Never raises."""
    t0 = time.perf_counter()
    try:
        model = cand.build_model(copy.deepcopy(data))
        if not isinstance(model, pyo.ConcreteModel):
            raise TypeError(f"build_model returned {type(model).__name__}, expected ConcreteModel")
        objectives = list(model.component_data_objects(pyo.Objective, active=True))
        if len(objectives) != 1:
            raise ValueError(f"model has {len(objectives)} active objectives, expected 1")
        sense = "minimize" if objectives[0].is_minimizing() else "maximize"
        collected = {}
        if read_decisions:
            exprs = cand.decision_expressions(model)
            if not isinstance(exprs, Mapping):
                raise TypeError("decision_expressions() must return a dict")
            collected = {str(name): _items(entry) for name, entry in exprs.items()}
        if relax:
            model = relax_integrality(model)
    except Exception as exc:
        return _contract_fail(f"build failed: {type(exc).__name__}: {exc}", settings, time.perf_counter() - t0)
    build_time = time.perf_counter() - t0
    if build_time > build_timeout_s:
        return _contract_fail(f"build exceeded sandbox limit ({build_time:.2f}s > {build_timeout_s}s)", settings,
                              build_time)
    rec, loaded = solve_model(model, settings)
    rec.objective_sense = sense
    if read_decisions and settings.polish_integers and rec.status == Outcome.OPTIMAL and loaded:
        polish_integer_solution(model, settings, rec)
    rec.build_time_s = build_time
    if not read_decisions:
        return {"record": rec.to_dict(), "indices": None, "values": None}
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

    def run_value(self, data: dict, *, relax: bool = False) -> SolveRecord: ...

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

    def run_value(self, data: dict, *, relax: bool = False) -> SolveRecord:
        raw = execute_candidate(self.cand, data, self.settings, self.build_timeout_s, read_decisions=False, relax=relax)
        return SolveRecord.from_dict(raw["record"])

    def close(self) -> None:
        pass


class SandboxExecutor:
    """Run a candidate in a persistent subprocess with a hard deadline per call."""

    def __init__(self, ref: str, settings: SolverSettings, sandbox: SandboxConfig) -> None:
        self.ref = ref
        self.settings = settings
        self.sandbox = sandbox
        self._proc: subprocess.Popen | None = None
        self._conn: socket.socket | None = None
        self._load_error: str | None = None
        self._watch_rss = sys.platform == "darwin"
        self._next_rss_check = 0.0
        self.restarts = 0

    @property
    def deadline_s(self) -> float:
        # A disambiguating re-solve and the integer-polishing LP can follow the MIP solve.
        solves = 3 if self.settings.polish_integers else 2
        return self.sandbox.build_timeout_s + solves * self.settings.time_limit_s + self.sandbox.grace_s

    def _start(self) -> None:
        deadline = time.monotonic() + self.sandbox.startup_timeout_s
        parent, child = socket.socketpair()
        self._conn = parent
        try:
            with child:
                self._proc = subprocess.Popen(
                    [sys.executable, "-I", "-B", "-m", "optval.sandbox", str(child.fileno())],
                    pass_fds=(child.fileno(),), env=worker_environment(), stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            send_message(parent, {"ref": self.ref, "settings": self.settings.to_dict(),
                                  "sandbox": asdict(self.sandbox)}, deadline)
            self._next_rss_check = 0.0
            ready = read_message(parent, deadline, self._check_memory if self._watch_rss else None)
            self._load_error = ready["error"]
            for warning in ready["warnings"]:
                self._watch_rss = True
                if warning not in _REPORTED_MEMORY_WARNINGS:
                    _LOG.warning("Sandbox memory guard: %s and a worker RSS watchdog", warning)
                    _REPORTED_MEMORY_WARNINGS.add(warning)
        except TimeoutError:
            self._load_error = "sandbox worker did not start in time"
        except (EOFError, OSError, ValueError, KeyError, MemoryError) as exc:
            self._load_error = f"sandbox worker failed during startup: {type(exc).__name__}: {exc}"
        if self._load_error:
            self._kill()

    def _check_memory(self) -> None:
        now = time.monotonic()
        if self._proc is not None and now >= self._next_rss_check:
            self._next_rss_check = now + 0.5
            rss = worker_rss_bytes(self._proc.pid)
            if rss is not None and rss > self.sandbox.memory_limit_mb * 1024**2:
                raise MemoryError(f"worker exceeded {self.sandbox.memory_limit_mb:g} MiB resident memory")

    def _kill(self) -> None:
        if self._conn is not None:
            self._conn.close()
        if self._proc is not None:
            if self._proc.poll() is None:
                self._proc.kill()
            self._proc.wait()
        self._proc, self._conn = None, None

    def _call(self, message: dict, deadline_s: float) -> tuple[dict | None, str | None]:
        if self._load_error is None and self._proc is None:
            self._start()
        if self._load_error is not None:
            return None, self._load_error
        assert self._conn is not None
        deadline = time.monotonic() + deadline_s
        try:
            send_message(self._conn, message, deadline)
            result = read_message(self._conn, deadline, self._check_memory if self._watch_rss else None)
            if message["op"] != "probe":
                result = decode_result(result)
            return result, None
        except TimeoutError:
            detail = f"exceeds the sandbox limit ({deadline_s:.1f}s wall clock); worker killed"
        except (EOFError, OSError, ValueError, TypeError, KeyError, RecursionError, MemoryError) as exc:
            detail = f"sandbox worker failed: {type(exc).__name__}: {exc}"
        self._kill()
        self.restarts += 1
        return None, detail

    def _solve(self, data: dict, op: str, deadline: float) -> dict:
        t0 = time.perf_counter()
        out, err = self._call({"op": op, "data": data}, deadline)
        if out is not None:
            return out
        failure = _contract_fail(err or "missing sandbox result", self.settings)
        failure["record"]["wall_time_s"] = time.perf_counter() - t0
        return failure

    def run(self, data: dict) -> dict:
        return self._solve(data, "solve", self.deadline_s)

    def run_value(self, data: dict, *, relax: bool = False) -> SolveRecord:
        deadline = self.sandbox.build_timeout_s + 2 * self.settings.time_limit_s + self.sandbox.grace_s
        raw = self._solve(data, "lp" if relax else "value", deadline)
        return SolveRecord.from_dict(raw["record"])

    def run_probe(self, data: dict, request: dict) -> dict:
        """Run a candidate-side probe under the configured multi-solve deadline."""
        solves = 2 if request.get("objective_bound") is not None else self.sandbox.probe_max_solves
        deadline = self.sandbox.build_timeout_s + solves * self.settings.time_limit_s + self.sandbox.grace_s
        t0 = time.perf_counter()
        out, err = self._call({"op": "probe", "data": data, "request": request}, deadline)
        if out is not None:
            return out
        return {"error": err, "solver_calls": 0, "wall_time_s": time.perf_counter() - t0}

    def close(self) -> None:
        if self._conn is not None:
            try:
                send_message(self._conn, {"op": "close"}, time.monotonic() + 1)
                assert self._proc is not None
                self._proc.wait(timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                pass
        self._kill()

    def __enter__(self) -> "SandboxExecutor":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()
