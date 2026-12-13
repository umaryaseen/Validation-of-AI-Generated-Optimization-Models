"""Importable task functions for the G2 ground-truth checks (used by ``tests/test_g2_sweep.py`` in a process pool).

Each task builds its own in-process harness with an in-memory reference cache (one per process and specification),
so the checks do not depend on ``results/`` and run in spawned worker processes. Trusted benchmark code only: the
sandbox path is covered separately (``tests/test_probes.py``).
"""

from __future__ import annotations

import functools
from typing import Any

from optval.experiment import (
    Benchmark,
    load_benchmark,
    load_family,
    make_harness,
    make_suites,
    probe_instances,
    spec_config,
    spec_pools,
)
from optval.solver import ReferenceCache, solver_version
from optval.types import CandidateSpec
from optval.validators.core import Harness, oracle_check, v0, v1, v2, v3


@functools.lru_cache(maxsize=None)
def benchmark(config_path: str, spec_id: str) -> Benchmark:
    return load_benchmark(spec_config(config_path, spec_id).mutants_file, spec_id)


@functools.lru_cache(maxsize=None)
def _cache(config_path: str, spec_id: str) -> ReferenceCache:
    return ReferenceCache(spec_config(config_path, spec_id).solver.fingerprint(solver_version()), path=None)


def harness(config_path: str, spec_id: str, sandbox: bool = False) -> Harness:
    cfg = spec_config(config_path, spec_id)
    return make_harness(cfg, load_family(cfg), _cache(config_path, spec_id), sandbox=sandbox)


def candidate(config_path: str, spec_id: str, cid: str) -> CandidateSpec:
    b = benchmark(config_path, spec_id)
    for s in [b.reference, *b.mutants, *b.controls, *b.guards]:
        if s.candidate_id == cid:
            return s
    raise KeyError(f"{spec_id}/{cid}")


def oracle_task(config_path: str, spec_id: str, cid: str, stop_at_first: bool = False) -> dict[str, Any]:
    """Oracle verdict of one candidate on the spec's oracle pool."""
    h = harness(config_path, spec_id)
    try:
        verdict, comps = oracle_check(h, candidate(config_path, spec_id, cid), spec_pools(config_path, spec_id)["oracle"],
                                      stop_at_first=stop_at_first)
        out = verdict.to_dict()
        out["first_alerts"] = next(([a.detail for a in c.alerts] for c in comps if c.decision_error), [])
    finally:
        h.close()
    out["spec_id"] = spec_id
    return out


def validators_task(config_path: str, spec_id: str, cid: str, replicate: int = 0,
                    n_probe: int | None = None) -> dict[str, Any]:
    """V0-V3 at the largest budget and probes X, S, W (always run, no ``only_on_value_pass`` skip) on the probe
    instances of one replicate. Returns flag and unresolved counts per validator, with the first alerts/details."""
    from optval.validators.probes import Prober

    cfg = spec_config(config_path, spec_id)
    spec = candidate(config_path, spec_id, cid)
    suite = make_suites(cfg, spec_pools(config_path, spec_id)["eval"])[replicate]
    n = cfg.eval.max_budget
    h = harness(config_path, spec_id)
    out: dict[str, Any] = {"spec_id": spec_id, "candidate_id": cid, "flags": {}, "unresolved": {}, "details": {}}
    try:
        for r in (v0(h, spec, suite.random[:n], replicate=replicate, budget=n), v1(h, spec, suite.nominal),
                  v2(h, spec, suite.random, n), v3(h, spec, suite.targeted, n)):
            out["flags"][r.validator] = int(r.flagged)
            out["unresolved"][r.validator] = r.n_unresolved
            if r.flagged:
                out["details"][r.validator] = [a.detail for a in r.alerts[:2]]
        prober = Prober(h, cfg.probes)
        insts = probe_instances(cfg, suite)[:n_probe]
        out["n_probe_instances"] = len(insts)
        for p in ("X", "S", "W"):
            out["flags"][p] = out["unresolved"][p] = 0
        for inst in insts:
            for p, o in prober.run_all(spec, inst).items():
                out["flags"][p] += int(o.flagged)
                out["unresolved"][p] += int(o.unresolved)
                if o.flagged:
                    out["details"].setdefault(p, []).extend(
                        [f"{inst.instance_id}: {','.join(k for k, v in o.sub.items() if v)} {'; '.join(o.details[:1])}"])
    finally:
        h.close()
    return out


__all__ = ["benchmark", "candidate", "harness", "oracle_task", "validators_task"]
