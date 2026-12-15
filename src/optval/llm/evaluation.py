"""Evaluation of generated candidates using the established G2 and Sprint 3A paths.

Reference entries are read from the G2 cache. ``preflight_cache`` is intentionally
separate so a generation run can refuse to start before making paid calls when
the required oracle and probe references are incomplete.
"""

from __future__ import annotations

from functools import lru_cache
import importlib
from pathlib import Path
from typing import Any, Iterable

from optval.experiment import (
    load_family,
    make_cache,
    make_harness,
    make_suites,
    probe_instances,
    shared_cache,
    spec_config,
    spec_pools,
    evaluate_spec_candidate,
)
from optval.pools import PROFILE_SEED_STRIDE, PROFILE_ORDER, check_disjoint, instance_hash
from optval.ref_free_experiment import evaluate_candidate as evaluate_ref_free
from optval.types import CandidateSpec, Instance, Outcome, SolveRecord
from optval.validators.core import v0


@lru_cache(maxsize=None)
def _reference_inventory(config_path: str, spec_id: str,
                         min_oracle_instances: int) -> tuple[set[tuple[str, str]], set[str]]:
    """Return required cache keys and instance hashes used by W/X/S probes."""
    cfg = spec_config(config_path, spec_id)
    pools = spec_pools(config_path, spec_id)
    oracle_pool = oracle_pool_with_floor(config_path, spec_id, min_oracle_instances)
    required = {(spec_id, inst.hash) for inst in oracle_pool + pools["eval"] + pools["dev"]}
    probe_hashes: set[str] = set()
    if cfg.probes.enabled:
        for suite in make_suites(cfg, pools["eval"]):
            probe_hashes.update(inst.hash for inst in probe_instances(cfg, suite))
        required.update((f"{spec_id}#P", h) for h in probe_hashes)
        required.update(
            (f"{spec_id}#W{k}", h)
            for h in probe_hashes
            for k in range(cfg.probes.witnesses)
        )
    return required, probe_hashes


def oracle_pool_with_floor(config_path: str | Path, spec_id: str,
                           min_oracle_instances: int = 240) -> list[Instance]:
    """Return the configured oracle pool plus deterministic R instances up to the requested floor."""
    path = str(Path(config_path).resolve())
    cfg = spec_config(path, spec_id)
    pools = spec_pools(path, spec_id)
    oracle = list(pools["oracle"])
    missing = max(0, min_oracle_instances - len(oracle))
    if not missing:
        return oracle
    generator_module = importlib.import_module(cfg.generator_module)
    sizes = generator_module.Sizes.from_config(cfg.generator)
    profile_instances = [inst for inst in oracle if inst.profile == "R"]
    start_index = len(profile_instances)
    profile_index = PROFILE_ORDER.index("R")
    seed_base = cfg.pools["oracle"].seed_base
    additions: list[Instance] = []
    for k in range(start_index, start_index + missing):
        seed = seed_base + profile_index * PROFILE_SEED_STRIDE + k
        data = generator_module.generate("R", seed, sizes, spec_id)
        additions.append(Instance(
            instance_id=f"{spec_id}/oracle/R/{k:03d}", spec_id=spec_id, pool="oracle", profile="R",
            seed=seed, hash=instance_hash(data), data=data,
        ))
    check_disjoint({"dev": pools["dev"], "oracle": oracle + additions, "eval": pools["eval"]})
    return oracle + additions


def prepare_oracle_extension(config_path: str | Path, spec_ids: Iterable[str],
                             min_oracle_instances: int = 240) -> dict[str, Any]:
    """Solve and persist only missing oracle R optima, preserving every existing cache entry."""
    path = str(Path(config_path).resolve())
    report: dict[str, Any] = {"ready": True, "specs": {}}
    wrote_cache = False
    for spec_id in spec_ids:
        cfg = spec_config(path, spec_id)
        pools = spec_pools(path, spec_id)
        oracle = oracle_pool_with_floor(path, spec_id, min_oracle_instances)
        additions = oracle[len(pools["oracle"]):]
        cache = make_cache(cfg)
        base_required = [*pools["oracle"], *pools["dev"], *pools["eval"]]
        missing_base = [inst.instance_id for inst in base_required if cache.get(spec_id, inst.hash) is None]
        if missing_base:
            raise RuntimeError(f"base reference cache incomplete for {spec_id} before extension "
                               f"({len(missing_base)} entries missing)")
        if not additions:
            report["specs"][spec_id] = {
                "existing_oracle_instances": len(pools["oracle"]),
                "extended_oracle_instances": len(oracle),
                "new_r_instances": 0,
                "new_reference_solves": 0,
                "reference_cache_entries": len(cache),
                "reference_cache": str(cfg.reference_cache_file),
            }
            continue
        family = load_family(cfg)
        harness = make_harness(cfg, family, cache, sandbox=False)
        solved = 0
        try:
            for inst in additions:
                if cache.get(spec_id, inst.hash) is not None:
                    continue
                result = harness.reference(inst)
                if result.record.status != Outcome.OPTIMAL:
                    raise RuntimeError(f"new oracle reference did not solve optimally: {inst.instance_id} "
                                       f"({result.record.status.value})")
                solved += 1
        finally:
            harness.close()
        if solved:
            cache.save()
            wrote_cache = True
        report["specs"][spec_id] = {
            "existing_oracle_instances": len(pools["oracle"]),
            "extended_oracle_instances": len(oracle),
            "new_r_instances": len(additions),
            "new_reference_solves": solved,
            "reference_cache_entries": len(cache),
            "reference_cache": str(cfg.reference_cache_file),
        }
    if wrote_cache:
        shared_cache.cache_clear()
    return report


def preflight_cache(config_path: str | Path, spec_ids: Iterable[str],
                    min_oracle_instances: int = 240) -> dict[str, Any]:
    """Check required cached reference solutions without solving any model.

    The check includes oracle, eval and dev instance reference solves and the
    polished reference points and W witnesses needed by enabled probes. Missing
    keys are reported to the caller, which must stop before generation.
    """
    path = str(Path(config_path).resolve())
    report: dict[str, Any] = {"ready": True, "specs": {}}
    for spec_id in spec_ids:
        cfg = spec_config(path, spec_id)
        cache = shared_cache(path, spec_id)
        required, probe_hashes = _reference_inventory(path, spec_id, min_oracle_instances)
        oracle_count = len(oracle_pool_with_floor(path, spec_id, min_oracle_instances))
        missing = sorted(f"{sid}:{instance_hash}" for sid, instance_hash in required if cache.get(sid, instance_hash) is None)
        report["specs"][spec_id] = {
            "required_entries": len(required),
            "missing_entries": len(missing),
            "probe_instances": len(probe_hashes),
            "oracle_instances": oracle_count,
            "oracle_floor": min_oracle_instances,
            "missing": missing,
            "cache_file": str(cfg.reference_cache_file),
        }
        report["ready"] = report["ready"] and not missing
    return report


def _flatten_validator_results(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    flattened: list[dict[str, Any]] = []
    for row in records:
        item = dict(row)
        if "arm" in item:  # V4/V5 rows name their instance arm as R or T.
            item["profile"] = item["arm"]
            item["flagged"] = item.get("status") == "flag"
            item.setdefault("alerts", [])
        else:
            validator = str(item.get("validator", ""))
            item["profile"] = "nominal" if validator == "V1" else (
                "R" if validator.endswith("@R") or validator == "V2" or validator.startswith("V2+") else
                "T" if validator.endswith("@T") or validator == "V3" or validator.startswith("V3+") else None
            )
        flattened.append(item)
    return flattened


def _v0_status(record: SolveRecord) -> str:
    if record.status != Outcome.CONTRACT_FAIL:
        return {
            Outcome.OPTIMAL: "pass",
            Outcome.PROVEN_INFEASIBLE: "infeasible",
            Outcome.PROVEN_UNBOUNDED: "unbounded",
            Outcome.TIMEOUT: "timeout",
            Outcome.NUMERICAL_UNCERTAIN: "numerical_uncertain",
        }[record.status]

    detail = record.detail.lower()
    if detail.startswith(("load failed: syntaxerror", "load failed: indentationerror", "load failed: taberror")):
        return "syntax_extraction_fail"
    if any(fragment in detail for fragment in ("exceeds the sandbox limit", "build exceeded sandbox limit",
                                               "did not start in time")):
        return "timeout"
    if any(fragment in detail for fragment in ("has no callable", "expected concretemodel",
                                               "active objectives, expected", "decision_expressions() must",
                                               "decision entry", "decision expressions", "decision indices",
                                               "decision names", "index set mismatch", "duplicate indices",
                                               "decision values", "has no value", "is not finite or exceeds")):
        return "contract_index_fail"
    if detail.startswith(("load failed:", "sandbox worker failed", "worker error: permissionerror")):
        return "sandbox_import_fail"
    return "runtime_error"


def evaluate_llm_candidate(
    config_path: str | Path,
    spec_id: str,
    candidate_path: str | Path,
    candidate_id: str,
    generator: str,
    min_oracle_instances: int = 240,
) -> dict[str, Any]:
    """Run V0, oracle, V1–V3, X/S/W, V4 and V5 on one generated module.

    Sandbox execution is mandatory. The G2 evaluator handles V0 through V3 and
    X/S/W. The Sprint 3A evaluator handles V4 and V5 over the same G2 eval
    suites. Reference solutions and probe witnesses are expected to have been
    precomputed in the fingerprinted cache; no reference cache misses are
    permitted here.
    """
    path = str(Path(config_path).resolve())
    cfg = spec_config(path, spec_id)
    cache = shared_cache(path, spec_id)
    required, _ = _reference_inventory(path, spec_id, min_oracle_instances)
    missing_before = [key for key in required if cache.get(*key) is None]
    if missing_before:
        raise RuntimeError(
            f"reference cache for {spec_id} is incomplete ({len(missing_before)} required entries missing); "
            "run preflight_cache before candidate generation"
        )

    candidate = CandidateSpec(candidate_id, "llm", str(Path(candidate_path).resolve()),
                              description=f"LLM candidate from {generator}")
    # Apply the D-005 V0 gate on the dedicated nominal instance before the
    # larger oracle sweep. The choice of instance matches V1's dedicated
    # nominal profile while keeping semantic value comparison out of the V0 gate.
    family = load_family(cfg)
    pools = spec_pools(path, spec_id)
    oracle_pool = oracle_pool_with_floor(path, spec_id, min_oracle_instances)
    gate_harness = make_harness(cfg, family, cache, sandbox=True)
    nominal = make_suites(cfg, pools["eval"])[0].nominal
    try:
        gate_v0 = v0(gate_harness, candidate, [nominal], replicate=0, budget=1)
        gate_record = gate_harness.candidate(candidate, nominal).record
    finally:
        gate_harness.close()
    gate_rows = [gate_v0.to_dict()]
    gate_status = _v0_status(gate_record)
    gate = {"instance_id": nominal.instance_id, "instance_hash": nominal.hash, "record": gate_record.to_dict()}
    if gate_status != "pass":
        return {
            "spec_id": spec_id,
            "generator": generator,
            "candidate_id": candidate_id,
            "candidate_path": str(Path(candidate_path).resolve()),
            "v0_status": gate_status,
            "v0": gate,
            "oracle_label": "not_evaluated",
            "first_counterexample": None,
            "first_counterexample_data": None,
            "verdict": None,
            "oracle_records": [],
            "eval_records": [],
            "validator_results": _flatten_validator_results(gate_rows),
            "ref_free_eval": [],
            "cost": {"g2_seconds": 0.0, "v4_v5": {}},
            "reference_cache": {"hits": 0, "misses": 0},
            "solver_calls": {"candidate": gate_record.solver_calls, "injection": 0},
            "reference_cache_misses_during_preflight": 0,
        }
    original_get_or_solve = cache.get_or_solve

    def cached_reference_only(cache_spec_id: str, instance_hash: str, solve: Any) -> Any:
        result = cache.get(cache_spec_id, instance_hash)
        if result is None:
            raise RuntimeError(
                f"unexpected reference cache miss after preflight: {cache_spec_id}:{instance_hash}"
            )
        return result

    # Make the no-reference-resolve guarantee hold even if a future evaluator
    # accidentally requests a cache key outside the preflight inventory.
    cache.get_or_solve = cached_reference_only  # type: ignore[method-assign]
    try:
        base = evaluate_spec_candidate(path, spec_id, candidate, run_validators=True, sandbox=True,
                                       with_probes=cfg.probes.enabled, oracle_pool=oracle_pool,
                                       directional_x=True)
        ref_free = evaluate_ref_free(cfg, make_suites(cfg, pools["eval"]), candidate, sandbox=True)
    finally:
        cache.get_or_solve = original_get_or_solve  # type: ignore[method-assign]

    verdict = base["verdict"]
    oracle_label = (
        "oracle_faulty" if verdict["n_separating"] > 0 else
        "unresolved" if verdict["n_unresolved"] > 0 or verdict["n_contract_fail"] > 0 else
        "oracle_equivalent"
    )
    validator_rows = _flatten_validator_results([*gate_rows, *base["validator_results"]])
    # Keep the direction-agnostic X aggregates in the G2 evaluator for its callers,
    # but report the two explicit directions for LLM candidates.
    validator_rows = [row for row in validator_rows
                      if not str(row.get("validator", "")).startswith("X@")]
    validator_rows.extend(_flatten_validator_results(ref_free["suites"]))
    faulty = oracle_label == "oracle_faulty"
    first_counterexample = verdict.get("first_separating") if faulty else None
    counterexample_data = None
    if first_counterexample:
        counterexample = next((i for i in oracle_pool if i.instance_id == first_counterexample), None)
        if counterexample is not None:
            counterexample_data = counterexample.data
    return {
        "spec_id": spec_id,
        "directional_x": True,
        "generator": generator,
        "candidate_id": candidate_id,
        "candidate_path": str(Path(candidate_path).resolve()),
        "v0_status": gate_status,
        "v0": gate,
        "oracle_label": oracle_label,
        "first_counterexample": first_counterexample,
        "first_counterexample_data": counterexample_data,
        "verdict": verdict,
        "oracle_records": base["oracle_records"],
        "eval_records": base["eval_records"],
        "validator_results": validator_rows,
        "ref_free_eval": ref_free["eval"],
        "cost": {"g2_seconds": base["seconds"], "v4_v5": ref_free["cost"]},
        "reference_cache": base["reference_cache"],
        "solver_calls": {**base["solver_calls"], "v0_gate": gate_record.solver_calls},
        "reference_cache_misses_during_preflight": 0,
    }


__all__ = ["evaluate_llm_candidate", "oracle_pool_with_floor", "prepare_oracle_extension", "preflight_cache"]
