"""HiGHS wrapper: outcomes, solve time, reference cache."""

from __future__ import annotations

from pathlib import Path

import pyomo.environ as pyo

from optval.families.f1_cflp import FAMILY, build_model
from optval.interface import InProcessExecutor, finalize
from optval.solver import ReferenceCache, solve_model, solver_version
from optval.types import Outcome


def test_reference_solves_under_one_second(cfg, pools):
    """D-003 target: small instances solve in under one second (CPU time; wall time depends on machine load)."""
    for inst in pools["dev"]:
        rec, loaded = solve_model(build_model(inst.data), cfg.solver)
        assert rec.status == Outcome.OPTIMAL and loaded, inst.instance_id
        assert rec.cpu_time_s < 1.0, f"{inst.instance_id}: {rec.cpu_time_s:.2f}s CPU"
        assert rec.mip_gap is not None and rec.mip_gap <= cfg.solver.mip_rel_gap * 1.5 + 1e-9


def test_outcome_classification(cfg):
    m = pyo.ConcreteModel()
    m.x = pyo.Var(domain=pyo.NonNegativeReals)
    m.c = pyo.Constraint(expr=m.x <= -1)
    m.o = pyo.Objective(expr=m.x)
    assert solve_model(m, cfg.solver)[0].status == Outcome.PROVEN_INFEASIBLE

    u = pyo.ConcreteModel()
    u.x = pyo.Var(domain=pyo.Reals)
    u.o = pyo.Objective(expr=u.x)
    assert solve_model(u, cfg.solver)[0].status == Outcome.PROVEN_UNBOUNDED


def test_reference_objective_equals_independent_cost(cfg, pools):
    ex = InProcessExecutor(FAMILY.reference_ref, cfg.solver)
    for inst in pools["dev"][:20]:
        r = finalize(ex.run(inst.data), FAMILY, inst.data, cfg.tolerances)
        assert r.record.status == Outcome.OPTIMAL
        assert cfg.tolerances.objectives_match(r.record.objective, r.record.recomputed_objective)


def test_reference_cache_hits_and_persistence(cfg, pools, tmp_path: Path):
    inst = pools["dev"][0]
    calls = {"n": 0}
    ex = InProcessExecutor(FAMILY.reference_ref, cfg.solver)

    def solve():
        calls["n"] += 1
        return finalize(ex.run(inst.data), FAMILY, inst.data, cfg.tolerances)

    fp = cfg.solver.fingerprint(solver_version())
    path = tmp_path / "cache.json"
    cache = ReferenceCache(fp, path)
    first = cache.get_or_solve(FAMILY.spec_id, inst.hash, solve)
    second = cache.get_or_solve(FAMILY.spec_id, inst.hash, solve)
    assert calls["n"] == 1 and cache.misses == 1 and cache.hits == 1
    assert second is first
    cache.save()

    reloaded = ReferenceCache(fp, path)
    hit = reloaded.get(FAMILY.spec_id, inst.hash)
    assert hit is not None and reloaded.hits == 1
    assert hit.record.objective == first.record.objective
    assert hit.decisions == first.decisions  # tuple keys survive the JSON round trip

    other_settings = ReferenceCache("different-fingerprint", path)
    assert len(other_settings) == 0  # cache written under other solver settings is discarded


def test_harness_uses_cache(harness, pools):
    inst = pools["dev"][1]
    harness.reference(inst)
    hits = harness.cache.hits
    harness.reference(inst)
    assert harness.cache.hits == hits + 1
