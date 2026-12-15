"""Orchestration of experiment runs (used by ``experiments/run_f1_base.py``, ``experiments/run_mutants.py`` and tests).

Per-candidate work is a top-level function (``evaluate_candidate``) so it can run in a spawned process pool. Each
worker reloads the config, rebuilds the (deterministic) pools and reads the reference cache that the parent filled
before the pool started, so reference models (and, for the probes, polished reference optima and W witnesses) are
solved exactly once per ``(key, instance_hash)``. Configs, pools and the cache are memoized per worker process.
"""

from __future__ import annotations

import functools
import importlib
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from optval.config import Config, load_config, load_spec_config
from optval.interface import InProcessExecutor, SandboxExecutor, load_candidate
from optval.pools import build_pool, nominal_instance, r_suite, targeted_suite
from optval.solver import ReferenceCache, solver_version
from optval.types import CandidateSpec, Family, Instance, ValidatorResult
from optval.validators.core import (
    Harness,
    differential,
    formulation_quality,
    oracle_check,
    v0,
    v1,
    v2,
    v3,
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
    expected_region_only: frozenset[str] = frozenset()  # controls expected to be region-different (N3)
    meta: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def all_specs(self) -> list[CandidateSpec]:
        return [self.reference, *self.controls, *self.mutants, *self.guards]


def load_benchmark(path: Path, spec_id: str | None = None) -> Benchmark:
    """Read a mutant catalogue. Multi-spec files (``specs:`` list) need ``spec_id`` (default: F1-base, the G1 slice)."""
    raw = yaml.safe_load(Path(path).read_text())
    if "specs" in raw:
        sid = spec_id or "F1-base"
        matches = [e for e in raw["specs"] if e["spec_id"] == sid]
        if not matches:
            raise KeyError(f"{sid} not in {path}")
        raw = matches[0]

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

    def meta(e: dict[str, Any]) -> dict[str, Any]:
        return {k: e[k] for k in ("visible_when", "target_profile", "expected_region_only") if k in e}

    r = raw["reference"]
    return Benchmark(
        spec_id=raw["spec_id"],
        reference=CandidateSpec(r["id"], "reference", r["ref"], description="reference model"),
        mutants=[spec(e, "mutant") for e in raw.get("mutants", [])],
        controls=[spec(e, "control") for e in raw.get("controls", [])],
        guards=[spec(e, "guard") for e in raw.get("guards", [])],
        expected_equivalent=frozenset(e["id"] for e in raw.get("guards", []) if e.get("expected_equivalent")),
        deferred=list(raw.get("deferred_sites", [])),
        expected_region_only=frozenset(e["id"] for e in raw.get("controls", []) if e.get("expected_region_only")),
        meta={e["id"]: meta(e) for e in raw.get("mutants", []) + raw.get("controls", [])},
    )


def load_family(cfg: Config) -> Family:
    mod = importlib.import_module(cfg.family_module)
    fams = getattr(mod, "FAMILIES", None)
    if fams is not None and cfg.spec_id in fams:
        return fams[cfg.spec_id]
    return mod.FAMILY


def _generator(cfg: Config) -> Any:
    mod = importlib.import_module(cfg.generator_module)
    sizes = mod.Sizes.from_config(cfg.generator)
    return lambda profile, seed: mod.generate(profile, seed, sizes, cfg.spec_id)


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
    """G1 path (single-spec config): oracle verdict on the oracle pool, then (optionally) V0-V3_preview."""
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


# ---------------------------------------------------------------------------------------------------------------------
# Sprint 2: multi-spec runs with V3 and probes X, S, W (memoized per worker process)
# ---------------------------------------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=None)
def spec_config(config_path: str, spec_id: str) -> Config:
    return load_spec_config(config_path, spec_id)


@functools.lru_cache(maxsize=None)
def spec_pools(config_path: str, spec_id: str) -> dict[str, list[Instance]]:
    return make_pools(spec_config(config_path, spec_id))


@functools.lru_cache(maxsize=None)
def shared_cache(config_path: str, spec_id: str) -> ReferenceCache:
    """Read-only per process: the parent fills and saves the cache before workers start."""
    return make_cache(spec_config(config_path, spec_id))


def probe_instances(cfg: Config, suite: Suite) -> list[Instance]:
    """Instances on which X, S, W run for one replicate: the first ``probes.max_budget`` of the R and V3 suites."""
    n = cfg.probes.max_budget
    return suite.random[:n] + suite.targeted[:n]


def precompute_spec(config_path: str, spec_id: str, with_probes: bool) -> dict[str, Any]:
    """Solve and cache every reference (oracle + eval pools) and, for probe instances, the polished reference optimum
    and the W witnesses. Returns the new cache entries (the parent merges and saves them) and statistics."""
    from optval.validators.probes import Prober

    t0 = time.perf_counter()
    cfg = spec_config(config_path, spec_id)
    family = load_family(cfg)
    pools = spec_pools(config_path, spec_id)
    cache = ReferenceCache(cfg.solver.fingerprint(solver_version()), cfg.reference_cache_file)
    before = set(cache._mem)
    harness = make_harness(cfg, family, cache, sandbox=False)
    worst_cpu, n_ref, not_opt = 0.0, 0, []
    for inst in pools["oracle"] + pools["eval"] + pools["dev"]:
        r = harness.reference(inst)
        n_ref += 1
        worst_cpu = max(worst_cpu, r.record.cpu_time_s)
        if r.record.status.value != "OPTIMAL":
            not_opt.append(inst.instance_id)
    n_probe = 0
    if with_probes and cfg.probes.enabled:
        prober = Prober(harness, cfg.probes)
        seen: set[str] = set()
        for suite in make_suites(cfg, pools["eval"]):
            for inst in probe_instances(cfg, suite):
                if inst.hash not in seen:
                    seen.add(inst.hash)
                    prober.precompute(inst)
        n_probe = len(seen)
    new = {k: v for k, v in cache._mem.items() if k not in before}
    from optval.solver import encode_decisions

    entries = [{"spec_id": k[0], "instance_hash": k[1], "record": v.record.to_dict(),
                "decisions": encode_decisions(v.decisions)} for k, v in new.items()]
    return {"spec_id": spec_id, "entries": entries, "references": n_ref, "probe_instances": n_probe,
            "worst_reference_cpu_s": worst_cpu, "reference_not_optimal": not_opt,
            "seconds": time.perf_counter() - t0}


def _combine(name: str, a: ValidatorResult, b: list[ValidatorResult]) -> ValidatorResult:
    flagged = a.flagged or any(x.flagged for x in b)
    return ValidatorResult(validator=name, candidate_id=a.candidate_id, replicate=a.replicate, budget=a.budget,
                           flagged=flagged, alerts=[], instance_ids=a.instance_ids,
                           n_unresolved=a.n_unresolved + sum(x.n_unresolved for x in b),
                           n_contract_fail=a.n_contract_fail,
                           candidate_solves=a.candidate_solves + sum(x.candidate_solves for x in b),
                           reference_solves=a.reference_solves,
                           wall_time_s=a.wall_time_s + sum(x.wall_time_s for x in b))


def _probe_result(name: str, spec: CandidateSpec, insts: list[Instance], outs: list[Any], rep: int,
                  n: int) -> ValidatorResult:
    from optval.types import AlertType, ValidatorAlert

    alerts = [ValidatorAlert(AlertType.PROBE, f"{o.probe}: {','.join(k for k, v in o.sub.items() if v)} "
                             f"[{i.instance_id}] {'; '.join(o.details[:1])}") for i, o in zip(insts, outs) if o.flagged]
    alerts += [ValidatorAlert(AlertType.UNRESOLVED, f"{o.probe}: unresolved [{i.instance_id}]")
               for i, o in zip(insts, outs) if o.unresolved and not o.flagged]
    return ValidatorResult(validator=name, candidate_id=spec.candidate_id, replicate=rep, budget=n,
                           flagged=any(o.flagged for o in outs), alerts=alerts,
                           instance_ids=[i.instance_id for i in insts],
                           n_unresolved=sum(1 for o in outs if o.unresolved and not o.flagged),
                           n_contract_fail=sum(1 for o in outs if o.na and "contract_fail" in o.details),
                           candidate_solves=sum(o.solver_calls for o in outs), reference_solves=0,
                           wall_time_s=sum(o.wall_time_s for o in outs))


def evaluate_spec_candidate(config_path: str, spec_id: str, spec: CandidateSpec, run_validators: bool,
                            sandbox: bool, with_probes: bool,
                            oracle_pool: list[Instance] | None = None,
                            directional_x: bool = False) -> dict[str, Any]:
    """Sprint 2 path: oracle verdict, then V0, V1, V2, V3 over budgets and replicates and, if enabled, the probes
    X, S, W on the first ``probes.max_budget`` instances of the R and V3 suites with combined columns
    V2+X, V2+XSW, V3+X, V3+XSW."""
    from optval.validators.probes import PROBES, ProbeOutcome, Prober

    t0 = time.perf_counter()
    cfg = spec_config(config_path, spec_id)
    family = load_family(cfg)
    pools = spec_pools(config_path, spec_id)
    cache = shared_cache(config_path, spec_id)
    h0, m0 = cache.hits, cache.misses
    harness = make_harness(cfg, family, cache, sandbox=sandbox)
    prober = Prober(harness, cfg.probes)
    probes_on = with_probes and cfg.probes.enabled and run_validators

    def run_probes(inst: Instance) -> dict[str, Any]:
        """X, S, W on one instance; skipped (outcome ``na``, detail ``value_flagged``) where the value comparison
        already flags it and ``probes.only_on_value_pass`` is set."""
        from optval.validators.probes import ProbeOutcome

        c = harness.compare(spec, inst, with_injection=False)
        if cfg.probes.only_on_value_pass and (c.decision_error or c.contract_fail):
            return {p: ProbeOutcome(p, inst.instance_id, na=True, details=["value_flagged"]) for p in PROBES}
        return prober.run_all(spec, inst)
    try:
        verdict, comps = oracle_check(harness, spec, pools["oracle"] if oracle_pool is None else oracle_pool)
        out: dict[str, Any] = {
            "spec_id": spec_id,
            "candidate_id": spec.candidate_id,
            "verdict": verdict.to_dict(),
            "oracle_records": [c.to_record() for c in comps],
            "eval_records": [],
            "validator_results": [],
        }
        if run_validators:
            seen: dict[str, Instance] = {}
            probe_out: dict[str, dict[str, Any]] = {}
            vr: list[ValidatorResult] = []
            for rep, suite in enumerate(make_suites(cfg, pools["eval"])):
                rs, ts = suite.random, suite.targeted
                for n in cfg.eval.budgets:
                    vr.append(v0(harness, spec, rs[:n], replicate=rep, budget=n))
                vr.append(v1(harness, spec, suite.nominal, replicate=rep))
                value: dict[tuple[str, int], ValidatorResult] = {}
                for n in cfg.eval.budgets:
                    value[("R", n)] = v2(harness, spec, rs, n, replicate=rep)
                    value[("T", n)] = v3(harness, spec, ts, n, replicate=rep)
                    vr += [value[("R", n)], value[("T", n)]]
                if probes_on:
                    for sname, insts, vname in (("R", rs, "V2"), ("T", ts, "V3")):
                        for inst in insts[: cfg.probes.max_budget]:
                            if inst.hash not in probe_out:
                                probe_out[inst.hash] = {k: o.to_dict() for k, o in run_probes(inst).items()}
                        for n in [b for b in cfg.eval.budgets if b <= cfg.probes.max_budget]:
                            res = {p: _probe_result(f"{p}@{sname}", spec, insts[:n],
                                                    [run_probes(i)[p] for i in insts[:n]], rep, n)
                                   for p in PROBES}
                            vr += list(res.values())
                            if directional_x:
                                x_outs = [run_probes(i)["X"] for i in insts[:n]]
                                for direction, prefixes in (("X_c2r", ("c2r_",)),
                                                            ("X_r2c", ("r2c_",))):
                                    directional_outs = []
                                    for original in x_outs:
                                        projected = ProbeOutcome(direction, original.instance_id,
                                                                 unresolved=(original.unresolved and
                                                                             (original.na or original.directional_unresolved.get(
                                                                                 direction[2:].lower(), False))),
                                                                 na=original.na,
                                                                 details=original.details,
                                                                 sub={k: v for k, v in original.sub.items()
                                                                      if k.startswith(prefixes)})
                                        directional_outs.append(projected.finish())
                                    res[direction] = _probe_result(f"{direction}@{sname}", spec, insts[:n],
                                                                   directional_outs, rep, n)
                                    vr.append(res[direction])
                            # Preserve the original aggregate X solver/time accounting and raw flag;
                            # directional rows are reporting projections, not extra probe executions.
                            vr.append(_combine(f"{vname}+X", value[(sname, n)], [res["X"]]))
                            combo_probes = [res["X"], res["S"], res["W"]]
                            vr.append(_combine(f"{vname}+XSW", value[(sname, n)], combo_probes))
                seen.update({i.hash: i for i in rs + ts + [suite.nominal]})
            out["validator_results"] = [r.to_dict() for r in vr]
            recs = []
            for h, inst in seen.items():
                rec = harness.compare(spec, inst, with_injection=False).to_record()
                if h in probe_out:
                    rec["probes"] = probe_out[h]
                recs.append(rec)
            out["eval_records"] = recs
        out["reference_cache"] = {"hits": cache.hits - h0, "misses": cache.misses - m0}
        out["solver_calls"] = {
            "candidate": harness.candidate_solver_calls,
            "injection": harness.injection_solver_calls,
            "probe_candidate_side": harness.probe_solver_calls,
            "probe_reference_side_uncached": harness.reference_probe_solver_calls,
        }
    finally:
        harness.close()
    out["seconds"] = time.perf_counter() - t0
    return out


def quality_spec_task(config_path: str, spec_id: str, spec: CandidateSpec) -> dict[str, Any]:
    """Formulation quality (LP relaxation gap, nodes, solve time) on the oracle pool. Trusted code only."""
    cfg = spec_config(config_path, spec_id)
    q = formulation_quality(load_candidate(spec.ref), spec.candidate_id, spec_pools(config_path, spec_id)["oracle"],
                            cfg.solver).to_dict()
    q["spec_id"] = spec_id
    return q


__all__ = [
    "Benchmark",
    "evaluate_spec_candidate",
    "precompute_spec",
    "quality_spec_task",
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
