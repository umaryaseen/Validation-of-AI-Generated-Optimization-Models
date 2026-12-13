"""Structured records shared by every layer (D-005, "Solver outcomes and recorded quantities")."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Callable, Hashable, Mapping

# A decision assignment: decision name -> index -> value, e.g. {"open": {"j1": 1.0}, "ship": {("i1", "j1"): 3.5}}
Decisions = dict[str, dict[Hashable, float]]


class Outcome(str, Enum):
    """Exactly one outcome per solve (D-005).

    ``PROVEN_UNBOUNDED`` is NOT in the D-005 table (which lists five outcomes). It is added because an unbounded
    candidate against a bounded reference is a proven status difference; folding it into ``NUMERICAL_UNCERTAIN``
    would hide a detection as "unresolved". Proposed amendment to D-005 (open until ``protocol-v1``).
    """

    CONTRACT_FAIL = "CONTRACT_FAIL"
    PROVEN_INFEASIBLE = "PROVEN_INFEASIBLE"
    PROVEN_UNBOUNDED = "PROVEN_UNBOUNDED"
    OPTIMAL = "OPTIMAL"
    TIMEOUT = "TIMEOUT"
    NUMERICAL_UNCERTAIN = "NUMERICAL_UNCERTAIN"

    @property
    def unresolved(self) -> bool:
        """TIMEOUT and NUMERICAL_UNCERTAIN are never a detection, a pass or a false alarm (D-005)."""
        return self in (Outcome.TIMEOUT, Outcome.NUMERICAL_UNCERTAIN)


class AlertType(str, Enum):
    """What kind of discrepancy a validator claims (D-005 reporting columns)."""

    DECISION_ERROR = "decision_error"  # status or optimal value or decision feasibility differs
    REGION_ONLY = "region_only"  # feasible region differs, optimal decisions do not (probes S, W; not built yet)
    QUALITY_ONLY = "quality_only"  # formulation quality (LP gap, nodes); never an error
    UNRESOLVED = "unresolved"  # TIMEOUT or NUMERICAL_UNCERTAIN on either side


@dataclass(frozen=True)
class ValidatorAlert:
    alert_type: AlertType
    detail: str

    def to_dict(self) -> dict[str, str]:
        return {"alert_type": self.alert_type.value, "detail": self.detail}


@dataclass(frozen=True)
class SolverSettings:
    """HiGHS settings; their fingerprint is part of every cache key and JSONL record."""

    time_limit_s: float = 5.0
    mip_rel_gap: float = 1e-6
    mip_abs_gap: float = 1e-9
    primal_feasibility_tolerance: float = 1e-7
    mip_feasibility_tolerance: float = 1e-6
    threads: int = 1
    random_seed: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def fingerprint(self, solver_version: str = "") -> str:
        payload = json.dumps({"settings": self.to_dict(), "solver": solver_version}, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Tolerances:
    objective_rel: float = 1e-5
    objective_abs: float = 1e-6
    injection_tol: float = 1e-6  # max relative L-inf distance |e_k - v_k| / max(1, |v_k|) for "feasible in reference"
    integrality_tol: float = 1e-6  # injected value of a binary/integer reference decision must lie this close to an integer
    finite_max_abs: float = 1e12

    def objectives_match(self, a: float, b: float) -> bool:
        return abs(a - b) <= max(self.objective_abs, self.objective_rel * max(abs(a), abs(b), 1.0))


@dataclass
class SolveRecord:
    """One solve of one model on one instance."""

    status: Outcome
    objective: float | None = None  # value of the model's own objective (compared with the reference objective, after unit_factor)
    recomputed_objective: float | None = None  # independent cost recomputation from the decisions (also compared; used by X/V5, N4)
    primal_bound: float | None = None
    dual_bound: float | None = None
    mip_gap: float | None = None
    wall_time_s: float = 0.0  # solver wall time
    cpu_time_s: float = 0.0  # process CPU time of the solve (HiGHS runs in-process, single-threaded); load-insensitive
    solver_calls: int = 0
    build_time_s: float = 0.0
    node_count: int | None = None
    termination: str = ""  # raw solver termination condition
    detail: str = ""  # contract failure reason, error text, etc.
    settings: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["status"] = self.status.value
        return d

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "SolveRecord":
        kw = dict(d)
        kw["status"] = Outcome(kw["status"])
        return cls(**kw)


@dataclass
class CandidateResult:
    """A solve record plus the decision values read through ``decision_expressions``."""

    record: SolveRecord
    decisions: Decisions | None = None


@dataclass(frozen=True)
class Instance:
    instance_id: str
    spec_id: str
    pool: str  # dev | oracle | eval
    profile: str  # R | P1 | ... | P4
    seed: int
    hash: str  # SHA-256 of the canonical JSON of ``data``
    data: dict[str, Any] = field(compare=False, hash=False, repr=False)

    def meta(self) -> dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "pool": self.pool,
            "profile": self.profile,
            "seed": self.seed,
            "instance_hash": self.hash,
        }


@dataclass(frozen=True)
class CandidateSpec:
    """A candidate under test: reference, mutant, negative control or (later) LLM-generated model."""

    candidate_id: str
    kind: str  # reference | mutant | control | llm
    ref: str  # "package.module:attribute" or a path to a .py file
    error_class: str | None = None  # D-004 class for mutants, N1..N5 for controls
    site: str = ""
    description: str = ""
    unit_factor: float = 1.0  # declared objective unit factor (N4); reported objective / unit_factor = reference units


@dataclass(frozen=True)
class Family:
    """Everything the harness needs to know about one specification."""

    spec_id: str
    spec_text: str
    reference_ref: str
    build_model: Callable[[dict], Any]
    decision_expressions: Callable[[Any], dict]
    expected_indices: Callable[[dict], dict[str, set]]
    recompute_cost: Callable[[dict, Decisions], float]


@dataclass
class ValidatorResult:
    validator: str
    candidate_id: str
    replicate: int | None
    budget: int | None
    flagged: bool
    alerts: list[ValidatorAlert]
    instance_ids: list[str]
    n_unresolved: int = 0
    n_contract_fail: int = 0
    candidate_solves: int = 0
    reference_solves: int = 0  # reference solves needed (cache misses + hits)
    wall_time_s: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["alerts"] = [a.to_dict() for a in self.alerts]
        return d


def is_finite_number(v: Any, bound: float) -> bool:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return False
    return math.isfinite(x) and abs(x) <= bound
