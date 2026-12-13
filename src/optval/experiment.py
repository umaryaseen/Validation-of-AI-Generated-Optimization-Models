"""Orchestration of one experiment run (used by ``experiments/run_f1_base.py`` and the tests).

Per-candidate work is a top-level function (``evaluate_candidate``) so it can run in a spawned process pool. Each
worker reloads the config, rebuilds the (deterministic) pools and reads the reference cache that the parent filled
before the pool started, so reference models are solved exactly once per ``(spec_id, instance_hash)``.
"""

from __future__ import annotations

import importlib
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from optval.config import Config, load_config
from optval.generators.f1_gen import Sizes
from optval.interface import InProcessExecutor, SandboxExecutor, load_candidate
from optval.pools import build_pool, nominal_instance, r_suite, targeted_suite
from optval.solver import ReferenceCache, solver_version
from optval.types import CandidateSpec, Family, Instance
from optval.validators.core import (
    Harness,
    differential,
    formulation_quality,
    oracle_check,
    v0,
    v1,
    v2,
    v3_preview,
)


@dataclass(frozen=True)
class Benchmark:
    spec_id: str
    reference: CandidateSpec
    mutants: list[CandidateSpec]
    controls: list[CandidateSpec]
    guards: list[CandidateSpec]
    expected_equivalent: frozenset[str] = frozenset()
    deferred: list[dict[str, Any]] = field(default_factory=list)


def load_benchmark(path: Path) -> Benchmark:
    raw = yaml.safe_load(Path(path).read_text())

    def spec(e: dict[str, Any], kind: str) -> CandidateSpec:
        return CandidateSpec(
            candidate_id=e["id"],
            kind=kind,
            ref=e["ref"],
            error_class=e.get("class"),
            site=e.get("site", ""),
            description=e.get("operator", e.get("description", "")),
            unit_factor=float(e.get("unit_factor", 1.0)),
        )

    r = raw["reference"]
    return Benchmark(
        spec_id=raw["spec_id"],
        reference=CandidateSpec(r["id"], "reference", r["ref"], description="reference model"),
        mutants=[spec(e, "mutant") for e in raw.get("mutants", [])],
        controls=[spec(e, "control") for e in raw.get("controls", [])],
        guards=[spec(e, "guard") for e in raw.get("guards", [])],
        expected_equivalent=frozenset(e["id"] for e in raw.get("guards", []) if e.get("expected_equivalent")),
        deferred=list(raw.get("deferred_sites", [])),
    )


def load_family(cfg: Config) -> Family:
    return importlib.import_module(cfg.family_module).FAMILY


def _generator(cfg: Config) -> Any:
    # Sprint 1: F1 only. F2 will add its own generator module selected by the family.
    from optval.generators.f1_gen import generate

    sizes = Sizes.from_config(cfg.generator)
    return lambda profile, seed: generate(profile, seed, sizes)


def make_pools(cfg: Config) -> dict[str, list[Instance]]:
    gen = _generator(cfg)
    return {name: build_pool(cfg.spec_id, pc, gen) for name, pc in cfg.pools.items()}


@dataclass(frozen=True)
class Suite:
    """Eval instances of one replicate: random suite (V0, V2), targeted suite (V3p), nominal instance (V1)."""

    random: list[Instance]
    targeted: list[Instance]
    nominal: Instance


def make_suites(cfg: Config, eval_pool: list[Instance]) -> list[Suite]:
    n = cfg.eval.max_budget
    return [
        Suite(
            r_suite(eval_pool, r, n),
            targeted_suite(eval_pool, r, n, cfg.eval.targeted_profiles),
            nominal_instance(eval_pool, r, cfg.eval.nominal_profile),
        )
        for r in range(cfg.eval.replicates)
    ]


def make_cache(cfg: Config, persist: bool = True) -> ReferenceCache:
    return ReferenceCache(cfg.solver.fingerprint(solver_version()), cfg.reference_cache_file if persist else None)


def make_harness(cfg: Config, family: Family, cache: ReferenceCache, sandbox: bool) -> Harness:
    def factory(spec: CandidateSpec) -> Any:
        if sandbox:
            return SandboxExecutor(spec.ref, cfg.solver, cfg.sandbox)
        return InProcessExecutor(spec.ref, cfg.solver, cfg.sandbox.build_timeout_s)

    return Harness(family, cfg.solver, cfg.tolerances, cache, factory)


def precompute_references(cfg: Config, family: Family, instances: list[Instance], cache: ReferenceCache) -> dict[str, Any]:
    harness = make_harness(cfg, family, cache, sandbox=False)
    t0 = time.perf_counter()
    misses0 = cache.misses
    for inst in instances:
        harness.reference(inst)
    cache.save()
    return {"instances": len(instances), "solved": cache.misses - misses0, "seconds": time.perf_counter() - t0}


def evaluate_candidate(config_path: str, spec: CandidateSpec, run_validators: bool, sandbox: bool) -> dict[str, Any]:
    """Oracle verdict on the oracle pool, then (optionally) V0-V3_preview on the eval suites of every replicate."""
    t0 = time.perf_counter()
    cfg = load_config(config_path)
    family = load_family(cfg)
    pools = make_pools(cfg)
    cache = make_cache(cfg)  # read-only here; filled by the parent
    harness = make_harness(cfg, family, cache, sandbox=sandbox)
    try:
        verdict, comps = oracle_check(harness, spec, pools["oracle"])
        out: dict[str, Any] = {
            "candidate_id": spec.candidate_id,
            "verdict": verdict.to_dict(),
            "oracle_records": [c.to_record() for c in comps],
            "eval_records": [],
            "validator_results": [],
        }
        if run_validators:
            seen: dict[str, Instance] = {}
            for rep, suite in enumerate(make_suites(cfg, pools["eval"])):
                rs, ts = suite.random, suite.targeted
                for n in cfg.eval.budgets:
                    out["validator_results"].append(v0(harness, spec, rs[:n], replicate=rep, budget=n).to_dict())
                out["validator_results"].append(v1(harness, spec, suite.nominal, replicate=rep).to_dict())
                for n in cfg.eval.budgets:
                    out["validator_results"].append(v2(harness, spec, rs, n, replicate=rep).to_dict())
                    out["validator_results"].append(v3_preview(harness, spec, ts, n, replicate=rep).to_dict())
                seen.update({i.hash: i for i in rs + ts + [suite.nominal]})
            out["eval_records"] = [
                harness.compare(spec, inst, with_injection=False).to_record() for inst in seen.values()
            ]
        out["reference_cache"] = {"hits": cache.hits, "misses": cache.misses}
        out["solver_calls"] = {
            "candidate": harness.candidate_solver_calls,
            "injection": harness.injection_solver_calls,
        }
    finally:
        harness.close()
    out["seconds"] = time.perf_counter() - t0
    return out


def quality_task(config_path: str, spec: CandidateSpec) -> dict[str, Any]:
    """Formulation quality (LP relaxation gap, nodes, solve time) on the oracle pool. Trusted code only."""
    cfg = load_config(config_path)
    pools = make_pools(cfg)
    return formulation_quality(load_candidate(spec.ref), spec.candidate_id, pools["oracle"], cfg.solver).to_dict()


__all__ = [
    "Benchmark",
    "Suite",
    "differential",
    "evaluate_candidate",
    "load_benchmark",
    "load_family",
    "make_cache",
    "make_harness",
    "make_pools",
    "make_suites",
    "precompute_references",
    "quality_task",
]
