#!/usr/bin/env python3
"""Presolve-off re-check of the oracle's first separating instance for every oracle-faulty model (OR-10 follow-up).

The OR-10 scan (``results/or10_diagnosis/report.md``) re-ran every archived V4 flag with HiGHS presolve off. It could
not see a presolve defect in a solve the ground-truth oracle relies on. This script bounds that risk for the labels:
for each of the 118 oracle-faulty models, 106 controlled mutants and 12 held-out LLM-generated candidates, it re-runs
the oracle comparison on the first separating oracle instance with presolve off and checks the separation in Python.

Per model:

1. Rebuild the first separating oracle instance and compare its SHA-256 hash with the archive. Mutant pools are
   regenerated from their seeds. For a held-out candidate the stored counterexample data must match as well, and the
   generated module must match its archived SHA-256.
2. Re-run the unchanged oracle comparison (status, normalized own objective, recomputed cost, integrality, injection)
   with every HiGHS solve in presolve-off mode: candidate, reference, integer polishing and the injection distance
   problem. The reference is re-solved in a fresh in-memory cache, so no archived value is reused.
3. Check the returned points in Python without trusting any solver claim of optimality or infeasibility. The
   reference optimum must satisfy every stated requirement (the V5 procedural checker) and every row of the reference
   model; its cost is recomputed by the family's cost function. The candidate's optimum is checked against the same
   requirements and its cost is recomputed. For mutants, which are trusted code run in-process, the point is also
   checked against the candidate's own rows and its own objective is evaluated from the model expression.

Verdicts:

- ``python_certified``: the presolve-off comparison separates and a check on concrete points confirms it. The
  candidate's optimum violates a stated requirement, costs more than the verified reference optimum, or its own
  objective at that point differs from the specified cost of the same point.
- ``solver_status``: the presolve-off comparison separates only through a status difference. The candidate is proven
  infeasible (or unbounded) while the reference optimum is verified feasible in Python. The candidate's infeasibility
  claim itself has no Python certificate.
- ``not_reproduced`` / ``unresolved``: the presolve-off comparison passes / is unresolved.
- ``needs_review``: a contradiction. The reference optimum fails a Python check, the candidate returns a verified
  point cheaper than the reference optimum, a certificate exists without a separation, or a hash differs.

Held-out candidates are LLM-generated code and run only in the sandbox worker, with presolve switched off inside the
worker. A self-test first replays the OR-10 MR3 record (F2-base/A2 on eval/R/051 at 1.5x capacity) in-process and in
the sandbox worker: presolve on must give 5,091.5361 and presolve off 4,771.2161.

The archives are read-only. No API call is made. Outputs ``oracle_presolve_check.json`` and ``oracle_presolve_check.md``
in ``results/or10_diagnosis/`` (or ``--out``).

Usage (repository root):
    .venv/bin/python scripts/verify_oracle_presolve.py [--jobs 4] [--out results/or10_diagnosis]
"""

from __future__ import annotations

import argparse
import copy
import functools
import hashlib
import json
import multiprocessing as mp
import sys
import time
import types
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

import pyomo.environ as pyo

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import optval.interface as interface_mod  # noqa: E402
from diagnose_or10 import INT_TOL, ROW_TOL, _force_presolve_off, residuals, set_decisions  # noqa: E402
from optval.experiment import load_benchmark, load_family, spec_config, spec_pools  # noqa: E402
from optval.interface import InProcessExecutor, SandboxExecutor, load_candidate  # noqa: E402
from optval.llm.evaluation import oracle_pool_with_floor  # noqa: E402
from optval.pools import instance_hash  # noqa: E402
from optval.solver import ReferenceCache, solver_version  # noqa: E402
from optval.types import CandidateResult, CandidateSpec, Instance, Outcome, Tolerances  # noqa: E402
from optval.validators import v4_metamorphic as v4  # noqa: E402
from optval.validators.core import Harness  # noqa: E402
from optval.validators.v5_audit import audit_solution  # noqa: E402

CONFIG = REPO / "configs" / "f1_f2_mutants.yaml"  # the G2 run and the reference config of the held-out run
MUTANT_ARCHIVE = REPO / "results" / "mutants" / "runs.jsonl"
HELDOUT_ARCHIVE = REPO / "results" / "llm_full" / "runs.jsonl"
OUT_DIR = REPO / "results" / "or10_diagnosis"
HELDOUT_ORACLE_FLOOR = 240  # the held-out run extends F1-base and F1-c to 240 oracle instances

# OR-10 record used as the self-test: (spec, mutant, eval instance, presolve-on optimum, presolve-off optimum).
SELF_TEST = ("F2-base", "A2", "F2-base/eval/R/051", 5091.5361, 4771.2161)
SELF_TEST_TOL = 1e-3

VERDICTS = ("python_certified", "solver_status", "not_reproduced", "unresolved", "needs_review")
CERTIFICATES = ("requirement_violation", "costlier_than_verified_reference", "objective_mismatch_at_point")


# ---------------------------------------------------------------------------------------------------------------------
# Presolve-off sandbox worker
# ---------------------------------------------------------------------------------------------------------------------

# Runs the unchanged sandbox worker module after switching off presolve in every HiGHS instance it builds.
_WORKER_PRESOLVE_OFF = (
    "import runpy\n"
    "import optval.solver as solver\n"
    "_make = solver._make_solver\n"
    "solver._make_solver = lambda settings, presolve=True: _make(settings, presolve=False)\n"
    "runpy.run_module('optval.sandbox', run_name='__main__', alter_sys=True)\n"
)


class PresolveOffSandboxExecutor(SandboxExecutor):
    """The production sandbox worker (same source checks, process guards and limits) with presolve off."""

    def _start(self) -> None:
        real = interface_mod.subprocess
        shim = types.ModuleType("subprocess")
        shim.__dict__.update(real.__dict__)

        def popen(args: list[str], **kwargs: Any) -> Any:
            args = list(args)
            i = args.index("-m")
            if args[i + 1] != "optval.sandbox":
                raise RuntimeError(f"unexpected sandbox worker command {args!r}")
            args[i:i + 2] = ["-c", _WORKER_PRESOLVE_OFF]
            return real.Popen(args, **kwargs)

        shim.Popen = popen  # type: ignore[attr-defined]
        interface_mod.subprocess = shim  # type: ignore[assignment]
        try:
            super()._start()
        finally:
            interface_mod.subprocess = real


# ---------------------------------------------------------------------------------------------------------------------
# Archives (read-only)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass
class Target:
    population: str  # mutant | held_out
    spec_id: str
    candidate_id: str
    label: str  # D-004 class (mutant) or generator (held-out)
    ref: str  # registry reference or path of the generated module
    unit_factor: float
    instance_id: str
    instance_hash: str  # archived
    archived: dict[str, Any]  # archived oracle comparison on that instance
    data: dict[str, Any] | None = None  # held-out: stored counterexample data
    source_sha256: str | None = None  # held-out: archived hash of the generated module


def iter_records(path: Path, kinds: tuple[str, ...]) -> Iterator[dict[str, Any]]:
    """Stream the records of the given types (both JSON separator styles occur in the archives)."""
    markers = [f'"record_type":"{k}"' for k in kinds] + [f'"record_type": "{k}"' for k in kinds]
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if any(m in line for m in markers):
                record = json.loads(line)
                if record.get("record_type") in kinds:
                    yield record


def comparison_summary(record: dict[str, Any]) -> dict[str, Any]:
    """The oracle comparison of one archived record, in the form also used for the presolve-off result."""
    errors = [a["detail"] for a in record["alerts"] if a["alert_type"] == "decision_error"]
    return {
        "reasons": sorted({d.split(":", 1)[0] for d in errors}),
        "alerts": [a["detail"] for a in record["alerts"]][:3],
        "candidate_status": record["candidate"]["status"],
        "candidate_objective": record["candidate"].get("objective"),
        "candidate_recomputed": record["candidate"].get("recomputed_objective"),
        "reference_status": record["reference"]["status"],
        "reference_objective": record["reference"].get("objective"),
    }


@functools.lru_cache(maxsize=None)
def benchmark_specs(spec_id: str) -> dict[str, CandidateSpec]:
    bench = load_benchmark(spec_config(str(CONFIG), spec_id).mutants_file, spec_id)
    return {s.candidate_id: s for s in (bench.reference, *bench.mutants, *bench.controls, *bench.guards)}


def mutant_targets(path: Path = MUTANT_ARCHIVE) -> list[Target]:
    verdicts = {(r["spec_id"], r["candidate_id"]): r for r in iter_records(path, ("oracle_verdict",))
                if r["kind"] == "mutant" and r["label"] == "faulty"}
    wanted = {(s, c, v["first_separating"]) for (s, c), v in verdicts.items()}
    records: dict[tuple[str, str], dict[str, Any]] = {}
    for r in iter_records(path, ("solve",)):
        key = (r["spec_id"], r["candidate_id"], r["instance_id"])
        if r.get("purpose") == "oracle" and key in wanted:
            records[key[:2]] = r
    targets = []
    for (sid, cid), verdict in sorted(verdicts.items()):
        record, spec = records[(sid, cid)], benchmark_specs(sid)[cid]
        targets.append(Target("mutant", sid, cid, verdict["error_class"], spec.ref, spec.unit_factor,
                              record["instance_id"], record["instance_hash"], comparison_summary(record)))
    return targets


def heldout_targets(path: Path = HELDOUT_ARCHIVE) -> list[Target]:
    candidates = {r["candidate_id"]: r for r in iter_records(path, ("candidate",))
                  if r["oracle_label"] == "oracle_faulty"}
    wanted = {(cid, r["first_counterexample"]) for cid, r in candidates.items()}
    records = {r["candidate_id"]: r for r in iter_records(path, ("oracle",))
               if (r["candidate_id"], r["instance_id"]) in wanted}
    targets = []
    for cid, cand in sorted(candidates.items()):
        record = records[cid]
        targets.append(Target("held_out", cand["spec_id"], cid, cand["generator"], str(REPO / cand["candidate_path"]),
                              1.0, record["instance_id"], record["instance_hash"], comparison_summary(record),
                              data=cand["first_counterexample_data"], source_sha256=cand["source_sha256"]))
    return targets


# ---------------------------------------------------------------------------------------------------------------------
# Python checks on concrete points
# ---------------------------------------------------------------------------------------------------------------------


def point_in_model(cand: Any, data: dict, decisions: dict[str, dict]) -> dict[str, Any]:
    """Row, bound and integrality residuals of a decision point in a model, evaluated from its expressions."""
    model = cand.build_model(copy.deepcopy(data))
    if not set_decisions(cand, model, decisions):
        return {"complete": False, "verified": False, "note": "the model has variables that are not decisions"}
    return residuals(model)


_RESIDUAL_KEYS = ("complete", "verified", "max_row_violation", "worst_row", "max_bound_violation", "max_integrality_gap")


def violation_text(res: dict[str, Any]) -> str:
    """The dominant reason a point fails a model, from ``residuals``."""
    if (res.get("max_row_violation") or 0.0) > ROW_TOL:
        return f"violates row `{res['worst_row']}` by {_num(res['max_row_violation'])}"
    if (res.get("max_integrality_gap") or 0.0) > INT_TOL:
        return f"violates integrality (largest gap {_num(res['max_integrality_gap'])})"
    if (res.get("max_bound_violation") or 0.0) > ROW_TOL:
        return f"violates a variable bound by {_num(res['max_bound_violation'])}"
    return "satisfies every row, bound and integrality condition"


def classify(*, separated: bool, unresolved: bool, reasons: list[str], reference_verified: bool,
             cheaper_verified_point: bool, certificates: list[str], hashes_ok: bool) -> str:
    """Verdict of one presolve-off re-check (see the module docstring)."""
    if not hashes_ok or not reference_verified or cheaper_verified_point:
        return "needs_review"
    if separated:
        if certificates:
            return "python_certified"
        return "solver_status" if "status" in reasons else "needs_review"
    if certificates:
        return "needs_review"
    return "unresolved" if unresolved else "not_reproduced"


def python_checks(target: Target, family: Any, inst: Instance, ref: CandidateResult, cand: CandidateResult,
                  tol: Tolerances) -> dict[str, Any]:
    out: dict[str, Any] = {"reference_verified": False, "certificates": [], "cheaper_verified_point": False}
    if ref.record.status != Outcome.OPTIMAL or ref.decisions is None:
        out["reference_note"] = f"reference {ref.record.status.value}"
        return out
    audit = audit_solution(family, inst.data, ref.decisions, ref.record.objective, tol,
                           objective_sense=ref.record.objective_sense)
    rows = point_in_model(load_candidate(family.reference_ref), inst.data, ref.decisions)
    out["reference"] = {"cost": audit.recomputed_cost, "issues": [i.detail for i in audit.issues][:3],
                        "max_row_violation": rows.get("max_row_violation"), "rows_complete": rows["complete"]}
    out["reference_verified"] = not audit.issues and (rows["verified"] or not rows["complete"])
    z_ref = audit.recomputed_cost
    assert z_ref is not None
    trusted = target.population == "mutant"  # only trusted code is built in this process
    status = cand.record.status
    if status == Outcome.OPTIMAL and cand.decisions is not None:
        c_audit = audit_solution(family, inst.data, cand.decisions, cand.record.objective, tol,
                                 unit_factor=target.unit_factor, objective_sense=cand.record.objective_sense)
        requirement = [i.detail for i in c_audit.issues if i.component not in ("objective", "objective_sense")]
        cost = c_audit.recomputed_cost
        assert cost is not None
        own = None if cand.record.objective is None else cand.record.objective / target.unit_factor
        own_source = "reported by the solver"
        if trusted:
            cand_obj = load_candidate(target.ref)
            own_rows = point_in_model(cand_obj, inst.data, cand.decisions)
            out["candidate_point_in_own_model"] = {k: own_rows.get(k) for k in _RESIDUAL_KEYS}
            if own_rows["complete"]:
                own, own_source = own_rows["objective"] / target.unit_factor, "evaluated in Python"
        margin = tol.objective_margin(cost, z_ref)
        certificates = []
        if requirement:
            certificates.append("requirement_violation")
        if out["reference_verified"] and cost > z_ref + margin:
            certificates.append("costlier_than_verified_reference")
        if own is not None and not tol.objectives_match(own, cost):
            certificates.append("objective_mismatch_at_point")
        out["certificates"] = certificates
        out["cheaper_verified_point"] = bool(out["reference_verified"] and not requirement and cost < z_ref - margin)
        out["candidate"] = {"cost": cost, "own_objective": own, "own_objective_source": own_source,
                            "requirement_issues": requirement[:3], "n_requirement_issues": len(requirement),
                            "objective_sense": cand.record.objective_sense}
    elif status == Outcome.PROVEN_INFEASIBLE and trusted:
        rows = point_in_model(load_candidate(target.ref), inst.data, ref.decisions)
        out["reference_point_in_candidate"] = {k: rows.get(k) for k in _RESIDUAL_KEYS}
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Re-check of one model
# ---------------------------------------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=None)
def _reference_cache(spec_id: str) -> ReferenceCache:
    """One in-memory cache per process and specification, filled by presolve-off solves only."""
    return ReferenceCache(spec_config(str(CONFIG), spec_id).solver.fingerprint(solver_version()), path=None)


def rebuild_instance(target: Target) -> tuple[Instance | None, dict[str, bool]]:
    config = str(CONFIG)
    if target.population == "mutant":
        pool = spec_pools(config, target.spec_id)["oracle"]
    else:
        pool = oracle_pool_with_floor(config, target.spec_id, HELDOUT_ORACLE_FLOOR)
    inst = next((i for i in pool if i.instance_id == target.instance_id), None)
    hashes = {"regenerated_instance": inst is not None and inst.hash == target.instance_hash}
    if target.data is not None:
        hashes["stored_counterexample"] = instance_hash(target.data) == target.instance_hash
    if target.source_sha256 is not None:
        hashes["generated_module"] = hashlib.sha256(Path(target.ref).read_bytes()).hexdigest() == target.source_sha256
    return inst, hashes


def check_target(target: Target) -> dict[str, Any]:
    _force_presolve_off()
    t0 = time.perf_counter()
    cfg = spec_config(str(CONFIG), target.spec_id)
    family = load_family(cfg)
    row: dict[str, Any] = {"population": target.population, "spec_id": target.spec_id,
                           "candidate_id": target.candidate_id, "label": target.label,
                           "instance_id": target.instance_id, "archived": target.archived}
    inst, hashes = rebuild_instance(target)
    row["hashes"] = hashes
    if inst is None or not all(hashes.values()):
        row["verdict"] = "needs_review"
        row["note"] = "instance or module hash differs from the archive; not re-run"
        return row
    kind = "mutant" if target.population == "mutant" else "llm"
    spec = CandidateSpec(target.candidate_id, kind, target.ref, unit_factor=target.unit_factor)

    def executor(s: CandidateSpec) -> Any:
        if target.population == "held_out":
            return PresolveOffSandboxExecutor(s.ref, cfg.solver, cfg.sandbox)
        return InProcessExecutor(s.ref, cfg.solver, cfg.sandbox.build_timeout_s)

    harness = Harness(family, cfg.solver, cfg.tolerances, _reference_cache(target.spec_id), executor)
    try:
        comparison = harness.compare(spec, inst, with_injection=True)
        ref, cand = harness.reference(inst), harness.candidate(spec, inst)
    finally:
        harness.close()
    reasons = sorted(set(comparison.reasons()))
    row["presolve_off"] = {
        "reasons": reasons,
        "alerts": [a.detail for a in comparison.alerts][:3],
        "separated": comparison.decision_error,
        "unresolved": comparison.unresolved,
        "candidate_status": cand.record.status.value,
        "candidate_objective": cand.record.objective,
        "candidate_recomputed": cand.record.recomputed_objective,
        "reference_status": ref.record.status.value,
        "reference_objective": ref.record.objective,
        "injection_distance": comparison.injection_distance,
    }
    py = python_checks(target, family, inst, ref, cand, cfg.tolerances)
    row["python"] = py
    row["verdict"] = classify(separated=comparison.decision_error, unresolved=comparison.unresolved, reasons=reasons,
                              reference_verified=py["reference_verified"],
                              cheaper_verified_point=py["cheaper_verified_point"], certificates=py["certificates"],
                              hashes_ok=True)
    archived_ref = target.archived["reference_objective"]
    row["same_reasons"] = reasons == target.archived["reasons"]
    row["same_candidate_status"] = cand.record.status.value == target.archived["candidate_status"]
    row["reference_objective_shift"] = (None if archived_ref is None or ref.record.objective is None
                                        else abs(ref.record.objective - archived_ref))
    row["seconds"] = round(time.perf_counter() - t0, 3)
    return row


# ---------------------------------------------------------------------------------------------------------------------
# Self-test: the presolve switch reaches the in-process solves and the sandbox worker
# ---------------------------------------------------------------------------------------------------------------------


def self_test() -> dict[str, Any]:
    """Run before ``_force_presolve_off`` in this process: the in-process presolve-on solve must use presolve."""
    sid, cid, iid, on_value, off_value = SELF_TEST
    cfg = spec_config(str(CONFIG), sid)
    inst = next(i for i in spec_pools(str(CONFIG), sid)["eval"] if i.instance_id == iid)
    related = next(d for rel, d, _ in v4._cases(sid, inst.data) if rel == v4.RELAX_CAPACITY)
    assert related is not None
    ref = benchmark_specs(sid)[cid].ref
    runs: list[tuple[str, Any, float]] = [
        ("in-process, presolve on", lambda: InProcessExecutor(ref, cfg.solver, cfg.sandbox.build_timeout_s), on_value),
        ("sandbox worker, presolve on", lambda: SandboxExecutor(ref, cfg.solver, cfg.sandbox), on_value),
        ("sandbox worker, presolve off", lambda: PresolveOffSandboxExecutor(ref, cfg.solver, cfg.sandbox), off_value),
        ("in-process, presolve off", lambda: InProcessExecutor(ref, cfg.solver, cfg.sandbox.build_timeout_s),
         off_value),
    ]
    rows = []
    for name, make, expected in runs:
        if name == "in-process, presolve off":
            _force_presolve_off()
        executor = make()
        try:
            rec = executor.run_value(copy.deepcopy(related))
        finally:
            executor.close()
        ok = rec.status == Outcome.OPTIMAL and rec.objective is not None and abs(rec.objective - expected) <= SELF_TEST_TOL
        rows.append({"run": name, "status": rec.status.value, "objective": rec.objective, "expected": expected,
                     "ok": ok})
    return {"case": f"{sid}/{cid} on {iid} under {v4.RELAX_CAPACITY}", "runs": rows,
            "passed": all(r["ok"] for r in rows)}


# ---------------------------------------------------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------------------------------------------------


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_pop: dict[str, Counter] = {}
    for r in rows:
        by_pop.setdefault(r["population"], Counter())[r["verdict"]] += 1
    certs = Counter(c for r in rows for c in r.get("python", {}).get("certificates", []))
    shifts = [r["reference_objective_shift"] for r in rows if r.get("reference_objective_shift") is not None]
    reproduced = [r for r in rows if r.get("presolve_off", {}).get("separated")]
    own = [r for r in rows if "candidate_point_in_own_model" in r.get("python", {})]
    checkable = [r for r in own if r["python"]["candidate_point_in_own_model"]["complete"]]
    return {
        "models": len(rows),
        "verdicts": {pop: {v: c[v] for v in VERDICTS} for pop, c in sorted(by_pop.items())},
        "verdicts_all": {v: sum(c[v] for c in by_pop.values()) for v in VERDICTS},
        "separation_reproduced": len(reproduced),
        "same_reasons": sum(bool(r.get("same_reasons")) for r in rows),
        "same_candidate_status": sum(bool(r.get("same_candidate_status")) for r in rows),
        "reference_verified": sum(bool(r.get("python", {}).get("reference_verified")) for r in rows),
        "certificates": {c: certs[c] for c in CERTIFICATES},
        "max_reference_objective_shift": max(shifts) if shifts else None,
        "hashes_ok": sum(all(r["hashes"].values()) for r in rows),
        "candidate_point_verified": sum(bool(r["python"]["candidate_point_in_own_model"]["verified"])
                                        for r in checkable),
        "candidate_point_checked": len(checkable),
        "candidate_point_not_checkable": sorted(f"{r['spec_id']}/{r['candidate_id']}" for r in own
                                                if r not in checkable),
    }


def _num(x: Any) -> str:
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:,.6g}"
    return str(x)


def render(report: dict[str, Any]) -> str:
    s = report["summary"]
    out = ["# Oracle re-check with HiGHS presolve off (OR-10 follow-up)", ""]
    out.append(f"Archives (read-only): `{report['archives']['mutants']}`, `{report['archives']['held_out']}`. "
               f"Config: `{report['config']}`. Solver: {report['solver']}. No API call. Generated modules ran only "
               f"in the sandbox worker; trusted mutants ran in-process.")
    out.append("")
    st = report["self_test"]
    out.append(f"**Self-test ({'passed' if st['passed'] else 'FAILED'}).** {st['case']}:")
    out.append("")
    out.append("| Run | Status | Objective | Expected |")
    out.append("|---|---|---:|---:|")
    for r in st["runs"]:
        out.append(f"| {r['run']} | {r['status']} | {_num(r['objective'])} | {_num(r['expected'])} |")
    out.append("")
    out.append("## Summary")
    out.append("")
    out.append(f"{s['models']} oracle-faulty models re-checked on their first separating instance "
               f"({report['seconds']:.0f} s, {report['jobs']} processes). Hashes matched for {s['hashes_ok']}/"
               f"{s['models']} (instances; for held-out candidates also the stored counterexample and the module).")
    out.append("")
    out.append("| Population | " + " | ".join(VERDICTS) + " |")
    out.append("|---|" + "---:|" * len(VERDICTS))
    for pop, counts in s["verdicts"].items():
        out.append(f"| {pop} | " + " | ".join(str(counts[v]) for v in VERDICTS) + " |")
    out.append("| **all** | " + " | ".join(str(s["verdicts_all"][v]) for v in VERDICTS) + " |")
    out.append("")
    out.append(f"- Separation reproduced with presolve off: {s['separation_reproduced']}/{s['models']}; same "
               f"separation reasons as archived: {s['same_reasons']}/{s['models']}; same candidate status: "
               f"{s['same_candidate_status']}/{s['models']}.")
    out.append(f"- Reference optimum verified in Python (V5 requirements and reference-model rows): "
               f"{s['reference_verified']}/{s['models']}. Largest change of the reference optimum against the "
               f"archive: {_num(s['max_reference_objective_shift'])}.")
    skipped = s["candidate_point_not_checkable"]
    out.append(f"- Candidate optima verified feasible in their own model (Python, trusted mutants with an optimum): "
               f"{s['candidate_point_verified']}/{s['candidate_point_checked']}"
               + (f"; not checkable because the model has variables outside the decision mapping: "
                  f"{', '.join(skipped)}." if skipped else "."))
    out.append("- Python certificates (a model can have several): "
               + ", ".join(f"{c.replace('_', ' ')} {n}" for c, n in s["certificates"].items()) + ".")
    out.append("")
    out.append("## Per model")
    out.append("")
    out.append("| Population | Spec | Model | Class / generator | First separator | Archived reasons | Presolve-off "
               "reasons | Python certificate | Verdict |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for r in report["rows"]:
        off = r.get("presolve_off", {})
        certs = r.get("python", {}).get("certificates", [])
        model = r["candidate_id"].replace("full/", "")
        out.append(f"| {r['population']} | {r['spec_id']} | {model} | {r['label']} | "
                   f"{r['instance_id'].split('/', 2)[-1]} | {', '.join(r['archived']['reasons'])} | "
                   f"{', '.join(off.get('reasons', []))} | {', '.join(certs) or '—'} | {r['verdict']} |")
    status_rows = [r for r in report["rows"] if r["verdict"] == "solver_status"]
    if status_rows:
        out.append("")
        out.append("## Status separations")
        out.append("")
        for r in status_rows:
            py = r["python"]
            rp = py.get("reference_point_in_candidate")
            if rp and rp.get("complete"):
                support = f"in the candidate model the verified reference optimum {violation_text(rp)} (Python)"
            else:
                support = "no Python check of the candidate's rows (sandboxed module)"
            out.append(f"- {r['spec_id']} {r['candidate_id']} on {r['instance_id']}: candidate "
                       f"{r['presolve_off']['candidate_status']} with presolve off; reference optimum "
                       f"{_num(py['reference']['cost'])} verified feasible in Python; {support}.")
    review = [r for r in report["rows"] if r["verdict"] in ("needs_review", "not_reproduced", "unresolved")]
    out.append("")
    out.append("## Conclusion")
    out.append("")
    if not review:
        out.append(f"Every one of the {s['models']} oracle-faulty labels survives the presolve-off re-check of its "
                   f"first separating instance: {s['verdicts_all']['python_certified']} separations are certified "
                   f"by Python checks on concrete points and {s['verdicts_all']['solver_status']} rest on a "
                   "presolve-off status proof against a Python-verified reference optimum. No ground-truth label "
                   "depends on the presolve defects documented in `report.md`. The check covers the oracle's first "
                   "separator only; it does not re-check validator solves or oracle passes.")
    else:
        out.append(f"{len(review)} model(s) need adjudication: "
                   + "; ".join(f"{r['spec_id']} {r['candidate_id']} ({r['verdict']})" for r in review) + ".")
    return "\n".join(out) + "\n"


def run(targets: list[Target], jobs: int) -> list[dict[str, Any]]:
    if jobs <= 1:
        return [check_target(t) for t in targets]
    with ProcessPoolExecutor(max_workers=jobs, mp_context=mp.get_context("spawn")) as pool:
        return list(pool.map(check_target, targets))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=OUT_DIR, help="output directory")
    parser.add_argument("--jobs", type=int, default=4, help="worker processes")
    args = parser.parse_args(argv)
    t0 = time.perf_counter()
    test = self_test()
    if not test["passed"]:
        print(json.dumps(test, indent=2))
        print("Self-test failed: the presolve switch does not reach every solve. Nothing written.", file=sys.stderr)
        return 1
    targets = mutant_targets() + heldout_targets()
    rows = run(targets, args.jobs)
    rows.sort(key=lambda r: (r["population"] != "mutant", r["spec_id"], r["candidate_id"]))
    report = {
        "archives": {"mutants": str(MUTANT_ARCHIVE.relative_to(REPO)),
                     "held_out": str(HELDOUT_ARCHIVE.relative_to(REPO))},
        "config": str(CONFIG.relative_to(REPO)),
        "solver": solver_version(),
        "jobs": args.jobs,
        "seconds": round(time.perf_counter() - t0, 1),
        "self_test": test,
        "summary": summarize(rows),
        "rows": rows,
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "oracle_presolve_check.json").write_text(json.dumps(report, indent=2, default=str) + "\n",
                                                         encoding="utf-8")
    text = render(report)
    (args.out / "oracle_presolve_check.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


__all__ = ["PresolveOffSandboxExecutor", "Target", "check_target", "classify", "comparison_summary"]

if __name__ == "__main__":
    raise SystemExit(main())
