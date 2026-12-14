"""Eval-pool execution for V4 and V5. Both validators share each polished base solve."""

from __future__ import annotations

import time
from statistics import fmean
from typing import Iterable

from optval.config import Config
from optval.experiment import Suite, load_family
from optval.interface import Executor, InProcessExecutor, SandboxExecutor, finalize
from optval.solver import encode_decisions
from optval.types import CandidateSpec, CheckStatus, Family, Instance, Outcome
from optval.validators.v4_metamorphic import LP_BOUND, check_metamorphic
from optval.validators.v5_audit import check_audit


def suite_status(statuses: Iterable[str]) -> str:
    """A proved violation suffices. Without a flag, an incomplete suite remains unresolved or contract-failed."""
    present = set(statuses)
    for status in (CheckStatus.FLAG, CheckStatus.CONTRACT_FAIL, CheckStatus.UNRESOLVED, CheckStatus.PASS):
        if status.value in present:
            return status.value
    return CheckStatus.SKIP.value


def evaluate_instance(executor: Executor, cfg: Config, family: Family,
                      candidate: CandidateSpec, instance: Instance) -> dict:
    t0 = time.perf_counter()
    base = finalize(executor.run(instance.data), family, instance.data, cfg.tolerances)
    t1 = time.perf_counter()
    audit = check_audit(family, instance.data, base, cfg.tolerances, unit_factor=candidate.unit_factor)
    t2 = time.perf_counter()
    metamorphic = check_metamorphic(executor, family.spec_id, instance.data, base, cfg.tolerances,
                                    unit_factor=candidate.unit_factor)
    t3 = time.perf_counter()
    v4_calls = sum(check.solver_calls for check in metamorphic)
    return {
        "record_type": "eval", "spec_id": family.spec_id, "candidate_id": candidate.candidate_id, **instance.meta(),
        "base": base.record.to_dict(), "decisions": encode_decisions(base.decisions),
        "V4": {"status": suite_status(check.status.value for check in metamorphic),
               "checks": [check.to_dict() for check in metamorphic]},
        "V5": audit.to_dict(),
        "cost": {"base_calls": base.record.solver_calls, "v4_extra_calls": v4_calls,
                 "base_s": t1 - t0, "v4_extra_s": t3 - t2, "v5_extra_s": t2 - t1},
    }


def _suite_row(records: list[dict], method: str, arm: str, n: int, rep: int) -> dict:
    statuses = [row[method]["status"] for row in records]
    return {
        "validator": method, "arm": arm, "budget": n, "replicate": rep, "status": suite_status(statuses),
        "unresolved_instances": sum(s == CheckStatus.UNRESOLVED.value for s in statuses),
        "contract_instances": sum(s == CheckStatus.CONTRACT_FAIL.value for s in statuses),
        "skipped_instances": sum(s == CheckStatus.SKIP.value for s in statuses),
        "raw_alerts": sum(s == CheckStatus.FLAG.value for s in statuses),
        "solver_calls": sum(row["cost"]["base_calls"] + (row["cost"]["v4_extra_calls"] if method == "V4" else 0)
                            for row in records),
        "wall_time_s": sum(row["cost"]["base_s"] + row["cost"][f"{method.lower()}_extra_s"] for row in records),
    }


def _quality(records: Iterable[dict]) -> dict:
    gaps: list[float] = []
    nodes: list[int] = []
    for row in records:
        base = row["base"]
        lp = next(check["transformed"] for check in row["V4"]["checks"] if check["relation"] == LP_BOUND)
        if lp and lp["status"] == base["status"] == Outcome.OPTIMAL.value:
            gaps.append((base["objective"] - lp["objective"]) / max(abs(base["objective"]), 1e-9))
        if base["node_count"] is not None:
            nodes.append(base["node_count"])
    return {
        "n_lp_gaps": len(gaps), "mean_lp_gap": fmean(gaps) if gaps else None,
        "max_lp_gap": max(gaps, default=None), "n_node_counts": len(nodes),
        "mean_mip_nodes": fmean(nodes) if nodes else None,
    }


def evaluate_candidate(cfg: Config, suites: list[Suite], candidate: CandidateSpec, sandbox: bool) -> dict:
    """Run each evaluated base once and derive all nested budget results from those records."""
    family = load_family(cfg)
    start = time.perf_counter()
    records: dict[str, dict] = {}
    suite_rows: list[dict] = []
    executor: Executor = (SandboxExecutor(candidate.ref, cfg.solver, cfg.sandbox) if sandbox
                          else InProcessExecutor(candidate.ref, cfg.solver, cfg.sandbox.build_timeout_s))
    try:
        for rep, suite in enumerate(suites):
            for arm, instances in (("R", suite.random), ("T", suite.targeted)):
                for inst in instances:
                    if inst.hash not in records:
                        records[inst.hash] = evaluate_instance(executor, cfg, family, candidate, inst)
                for n in cfg.eval.budgets:
                    prefix = [records[inst.hash] for inst in instances[:n]]
                    suite_rows.extend(_suite_row(prefix, method, arm, n, rep) for method in ("V4", "V5"))
    finally:
        executor.close()
    costs = {key: sum(record["cost"][key] for record in records.values())
             for key in ("base_calls", "v4_extra_calls", "base_s", "v4_extra_s", "v5_extra_s")}
    costs["worker_s"] = time.perf_counter() - start
    return {
        "eval": list(records.values()), "suites": suite_rows, "cost": costs,
        "quality": _quality(records.values()) if candidate.error_class in ("N1", "N2") else None,
    }
