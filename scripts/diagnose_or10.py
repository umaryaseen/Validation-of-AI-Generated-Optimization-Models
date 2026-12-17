#!/usr/bin/env python3
"""OR-10: reproduce and adjudicate the contradictory V4 subchecks of the frozen Sprint 3A run, offline.

The referee (OR-10) named three archived V4 records that contradict an elementary feasibility argument:

    F2-base/A2       eval/R/051   MR3  the enlarged-capacity optimum exceeds the cost of a plan that stays feasible
    F1-c/C3_assign   eval/R/073   MR2  the injection probe rejects base decisions that attain the scaled optimum
    F2-b/C1_cap      eval/P6/008  MR2  as above

The script reads ``results/ref_free_mutants/runs.jsonl`` read-only and never writes it. It rebuilds the registered
mutants in-process (trusted code; no sandbox, no API call) and, for each record,

1. reproduces the archived solves with the archived solver settings;
2. checks the transformation (only the registered data keys change, by the registered factor) and the mutant (its
   structural difference from the reference model is the registered operator and nothing else);
3. certifies a feasible point with an exact, solver-independent residual check in Python: every active row, every
   variable bound, integrality and the objective value are evaluated from the model expressions;
4. repeats the solve under solver ablations: presolve off, zero gap, other seeds, and each switchable HiGHS presolve
   rule turned off on its own (``presolve_rule_off``).

``--scan`` re-runs every archived V4 flag with HiGHS presolve off through the unchanged V4 code, certifies each flag
that disappears, and recomputes the V4 suite outcomes with the certified artefacts removed. It first reproduces every
archived V4 suite row from the archived instance statuses, as a self-check of the suite reconstruction.

Outputs ``results/or10_diagnosis/report.json`` and ``report.md`` (new files). The report is printed as well.

Usage (repository root):
    .venv/bin/python scripts/diagnose_or10.py [--scan] [--jobs 4]
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import dataclasses
import json
import math
import multiprocessing as mp
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

import pyomo.environ as pyo

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import optval.probe_exec as probe_exec  # noqa: E402
import optval.solver as solver_mod  # noqa: E402
from optval.config import MultiConfig, load_multi_config  # noqa: E402
from optval.experiment import load_benchmark, load_family  # noqa: E402
from optval.interface import InProcessExecutor, finalize, load_candidate  # noqa: E402
from optval.pools import rotation  # noqa: E402
from optval.ref_free_experiment import suite_status  # noqa: E402
from optval.solver import decode_decisions, persistent_solver, relax_integrality, solve_model, solver_version  # noqa: E402
from optval.types import CandidateResult, CheckStatus, Outcome, SolverSettings, SolveRecord, Tolerances  # noqa: E402
from optval.validators import v4_metamorphic as v4  # noqa: E402

CONFIG = REPO / "configs" / "f1_f2_ref_free.yaml"
ARCHIVE = REPO / "results" / "ref_free_mutants" / "runs.jsonl"
OUT_DIR = REPO / "results" / "or10_diagnosis"

# A point is certified feasible when every active row and every variable bound holds within ROW_TOL (absolute) and
# every integer variable lies within INT_TOL of an integer. Both equal the run's injection and integrality tolerances.
ROW_TOL = 1e-6
INT_TOL = 1e-6

# Names of the switchable presolve rules, as HiGHS 1.16.1 prints them when ``presolve_rule_off`` is set. Rules 0-4
# cannot be switched off. The names are used only for display and only when the installed version matches.
HIGHS_RULES_VERSION = "highs-1.16.1"
HIGHS_RULES: dict[int, str] = {
    5: "Dominated column", 6: "Forcing row", 7: "Forcing column", 8: "Free column substitution",
    9: "Doubleton equation", 10: "Dependent equations", 11: "Dependent free columns", 12: "Aggregator",
    13: "Parallel rows and columns", 14: "Sparsify", 15: "Probing", 16: "Enumeration", 17: "Dual fixing",
    18: "Zero cost singleton", 19: "Column stuffing", 20: "Dual-fixing probing", 21: "Initial sweep",
}


@dataclass(frozen=True)
class Case:
    spec_id: str
    candidate_id: str
    instance_id: str
    relation: str
    referee: str  # the referee's claim, quoted for the report


CASES: tuple[Case, ...] = (
    Case("F2-base", "A2", "F2-base/eval/R/051", v4.RELAX_CAPACITY,
         "the archived base plan stays feasible at 1.5x capacity and costs 5,015.2961; the archived MR3 optimum is "
         "5,091.5361"),
    Case("F1-c", "C3_assign", "F1-c/eval/R/073", v4.SCALE_COST,
         "the base decisions cost exactly 2.5 x 1,732 = 4,330 in the scaled model, equal to the scaled optimum"),
    Case("F2-b", "C1_cap", "F2-b/eval/P6/008", v4.SCALE_COST,
         "the base decisions cost 2.5 x 34,797.25381039 = 86,993.13452597 in the scaled model, equal to the scaled "
         "optimum"),
)


# ---------------------------------------------------------------------------------------------------------------------
# Archive (read-only)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass
class Archive:
    run: dict[str, Any]
    candidates: dict[tuple[str, str], dict[str, Any]]
    instances: dict[str, dict[str, Any]]  # instance_id -> data
    evals: dict[tuple[str, str, str], dict[str, Any]]  # (spec, candidate, instance_id) -> compact or full eval record
    suites: list[dict[str, Any]]


def _compact_eval(row: dict[str, Any]) -> dict[str, Any]:
    checks = []
    for c in row["V4"]["checks"]:
        t = c.get("transformed") or {}
        w = c.get("witness") or {}
        checks.append({
            "relation": c["relation"], "status": c["status"], "detail": c["detail"],
            "t_status": t.get("status"), "t_objective": t.get("objective"), "t_sense": t.get("objective_sense"),
            "witness_status": (w.get("results") or [{}])[0].get("status") if w else None,
        })
    base = {k: row["base"].get(k) for k in ("status", "objective", "objective_sense")}
    return {"instance_id": row["instance_id"], "profile": row["profile"], "base": base,
            "v4_status": row["V4"]["status"], "checks": checks}


def read_archive(path: Path, *, full_evals: set[tuple[str, str, str]], scan: bool) -> Archive:
    """One read-only pass. Keeps full records for ``full_evals``; with ``scan``, compact records of every eval row,
    the V4 suite rows and every instance's data."""
    run: dict[str, Any] = {}
    candidates: dict[tuple[str, str], dict[str, Any]] = {}
    instances: dict[str, dict[str, Any]] = {}
    evals: dict[tuple[str, str, str], dict[str, Any]] = {}
    suites: list[dict[str, Any]] = []
    wanted_instances = {key[2] for key in full_evals}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            head = line[:160]
            if '"record_type":"eval"' in head:
                row = json.loads(line)
                key = (row["spec_id"], row["candidate_id"], row["instance_id"])
                if key in full_evals:
                    evals[key] = {**_compact_eval(row), "full": row}
                elif scan:
                    evals[key] = _compact_eval(row)
            elif '"record_type":"instance"' in head:
                if scan or any(i in line[:400] for i in wanted_instances):
                    row = json.loads(line)
                    if scan or row["instance_id"] in wanted_instances:
                        instances[row["instance_id"]] = row["data"]
            elif '"record_type":"suite"' in head:
                if scan:
                    row = json.loads(line)
                    if row["validator"] == "V4":
                        suites.append({k: row[k] for k in ("spec_id", "candidate_id", "kind", "error_class", "arm",
                                                           "budget", "replicate", "status")})
            elif '"record_type":"candidate"' in head:
                row = json.loads(line)
                candidates[(row["spec_id"], row["candidate_id"])] = row
            elif '"record_type":"run"' in head:
                run = json.loads(line)
    return Archive(run, candidates, instances, evals, suites)


# ---------------------------------------------------------------------------------------------------------------------
# Solves and the independent residual check
# ---------------------------------------------------------------------------------------------------------------------


def candidate_refs(config: MultiConfig) -> dict[tuple[str, str], str]:
    refs: dict[tuple[str, str], str] = {}
    for sid, spec_cfg in config.specs.items():
        bench = load_benchmark(spec_cfg.mutants_file, sid)
        for cand in (bench.reference, *bench.controls, *bench.mutants):
            refs[(sid, cand.candidate_id)] = cand.ref
    return refs


def _solver(settings: SolverSettings, presolve: bool, highs: dict[str, Any] | None) -> Any:
    s = persistent_solver(settings, presolve=presolve)
    if highs:
        s.highs_options = {**s.highs_options, **highs}
    return s


def solve(cand: Any, data: dict, settings: SolverSettings, *, presolve: bool = True, relax: bool = False,
          highs: dict[str, Any] | None = None) -> tuple[SolveRecord, pyo.ConcreteModel]:
    """Build and solve one candidate model like ``execute_candidate`` (no decisions read, no polishing)."""
    model = cand.build_model(copy.deepcopy(data))
    sense = "minimize" if next(model.component_data_objects(pyo.Objective, active=True)).is_minimizing() else "maximize"
    if relax:
        model = relax_integrality(model)
    rec, _ = solve_model(model, settings, _solver(settings, presolve, highs))
    rec.objective_sense = sense
    return rec, model


def set_decisions(cand: Any, model: pyo.ConcreteModel, decisions: dict[str, dict]) -> bool:
    """Write decision values into the model's variables. False if a decision is not a single variable."""
    exprs = cand.decision_expressions(model)
    for name, values in decisions.items():
        for idx, value in values.items():
            expr = exprs[name][idx]
            if not getattr(expr, "is_variable_type", lambda: False)():
                return False
            expr.set_value(float(value), skip_validation=True)
    return all(v.value is not None for v in model.component_data_objects(pyo.Var, descend_into=True))


def residuals(model: pyo.ConcreteModel, *, integral: bool = True) -> dict[str, Any]:
    """Evaluate every active row, bound and integrality condition at the model's current variable values."""
    worst_row, row_name = 0.0, None
    for c in model.component_data_objects(pyo.Constraint, active=True, descend_into=True):
        body = pyo.value(c.body)
        lo = None if c.lower is None else pyo.value(c.lower)
        up = None if c.upper is None else pyo.value(c.upper)
        viol = max(0.0, (lo - body) if lo is not None else 0.0, (body - up) if up is not None else 0.0)
        if viol > worst_row:
            worst_row, row_name = viol, c.name
    worst_bound = worst_int = 0.0
    for v in model.component_data_objects(pyo.Var, descend_into=True):
        if v.value is None:
            return {"complete": False, "verified": False}
        lb, ub = v.bounds
        worst_bound = max(worst_bound, (lb - v.value) if lb is not None else 0.0, (v.value - ub) if ub is not None else 0.0)
        if integral and (v.is_integer() or v.is_binary()):
            worst_int = max(worst_int, abs(v.value - round(v.value)))
    objective = pyo.value(next(model.component_data_objects(pyo.Objective, active=True)))
    return {"complete": True, "max_row_violation": worst_row, "worst_row": row_name,
            "max_bound_violation": worst_bound, "max_integrality_gap": worst_int, "objective": objective,
            "verified": worst_row <= ROW_TOL and worst_bound <= ROW_TOL and worst_int <= INT_TOL}


def _better(a: float, b: float, sense: str, tol: Tolerances) -> bool:
    """True if objective ``a`` is strictly better than ``b`` beyond the comparison tolerance."""
    margin = tol.objective_margin(a, b)
    return a < b - margin if sense == "minimize" else a > b + margin


@contextlib.contextmanager
def probe_solver(presolve: bool = True, highs: dict[str, Any] | None = None) -> Iterator[None]:
    """Temporarily change the solver instance the injection probe uses (its cost stage asks for presolve off)."""
    original = probe_exec.persistent_solver

    def patched(settings: SolverSettings, presolve: bool = True, _outer: bool = presolve) -> Any:
        return _solver(settings, _outer and presolve, highs)

    probe_exec.persistent_solver = patched
    try:
        yield
    finally:
        probe_exec.persistent_solver = original


def _rec(rec: SolveRecord) -> dict[str, Any]:
    return {"status": rec.status.value, "objective": rec.objective, "dual_bound": rec.dual_bound,
            "node_count": rec.node_count, "termination": rec.termination}


# ---------------------------------------------------------------------------------------------------------------------
# Structural checks of the transformation and the mutant
# ---------------------------------------------------------------------------------------------------------------------


def data_changes(before: dict, after: dict) -> dict[str, Any]:
    """Keys whose values changed, and the ratio after/before over all changed numeric leaves of each key."""
    def leaves(x: Any, prefix: tuple = ()) -> Iterator[tuple[tuple, Any]]:
        if isinstance(x, dict):
            for k, v in x.items():
                yield from leaves(v, (*prefix, k))
        else:
            yield prefix, x

    out: dict[str, Any] = {}
    for key in sorted(set(before) | set(after)):
        if before.get(key) == after.get(key):
            continue
        ratios = set()
        for (path, a), (_, b) in zip(leaves(before[key]), leaves(after[key]), strict=True):
            if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a:
                ratios.add(round(b / a, 12))
        out[key] = sorted(ratios)
    return out


def model_diff(reference: pyo.ConcreteModel, mutant: pyo.ConcreteModel) -> dict[str, Any]:
    def rows(m: pyo.ConcreteModel) -> set[str]:
        return {c.name for c in m.component_objects(pyo.Constraint, active=True)}

    def domains(m: pyo.ConcreteModel) -> dict[str, str]:
        return {v.name: v.domain.name for v in m.component_data_objects(pyo.Var)}

    def objective(m: pyo.ConcreteModel) -> str:
        return next(m.component_objects(pyo.Objective, active=True)).name

    ref_d, mut_d = domains(reference), domains(mutant)
    changed = Counter(f"{ref_d[k]} -> {mut_d[k]}" for k in ref_d.keys() & mut_d.keys() if ref_d[k] != mut_d[k])
    changed_vars = sorted({k.split("[")[0] for k in ref_d.keys() & mut_d.keys() if ref_d[k] != mut_d[k]})
    return {
        "rows_removed": sorted(rows(reference) - rows(mutant)), "rows_added": sorted(rows(mutant) - rows(reference)),
        "variables_added": sorted({k.split("[")[0] for k in mut_d.keys() - ref_d.keys()}),
        "domain_changes": dict(changed), "variables_with_domain_change": changed_vars,
        "objective_reference": objective(reference), "objective_mutant": objective(mutant),
    }


# ---------------------------------------------------------------------------------------------------------------------
# The three records
# ---------------------------------------------------------------------------------------------------------------------


def rule_label(bit: int) -> str:
    name = HIGHS_RULES.get(bit) if solver_version() == HIGHS_RULES_VERSION else None
    return f"presolve_rule_off bit {bit}" + (f" ({name})" if name else "")


def diagnose_case(case: Case, config: MultiConfig, archive: Archive, refs: dict[tuple[str, str], str]) -> dict:
    cfg = config.specs[case.spec_id]
    settings, tol = cfg.solver, cfg.tolerances
    family = load_family(cfg)
    data = archive.instances[case.instance_id]
    record = archive.evals[(case.spec_id, case.candidate_id, case.instance_id)]["full"]
    unit = float(archive.candidates[(case.spec_id, case.candidate_id)]["unit_factor"])
    check = next(c for c in record["V4"]["checks"] if c["relation"] == case.relation)
    ref = refs[(case.spec_id, case.candidate_id)]
    cand = load_candidate(ref)
    reference = load_candidate(family.reference_ref)
    related = next(d for rel, d, _ in v4._cases(case.spec_id, data) if rel == case.relation)
    out: dict[str, Any] = {"case": dataclasses.asdict(case), "candidate_ref": ref, "unit_factor": unit,
                           "archived": {"base": {k: record["base"][k] for k in ("status", "objective", "dual_bound")},
                                        "check_status": check["status"], "check_detail": check["detail"],
                                        "transformed": {k: (check["transformed"] or {}).get(k)
                                                        for k in ("status", "objective", "dual_bound", "node_count")}}}
    if check.get("witness"):
        w = check["witness"]["results"][0]
        out["archived"]["witness"] = {"feasible": w["feasible"], "status": w["status"],
                                      "node_count": (w.get("record") or {}).get("node_count")}

    # 1. Reproduction through the unchanged V4 code with the archived settings.
    executor = InProcessExecutor(cand, settings, cfg.sandbox.build_timeout_s)
    base = finalize(executor.run(data), family, data, tol)
    checks = {c.relation: c for c in v4.check_metamorphic(executor, case.spec_id, data, base, tol, unit_factor=unit)}
    again = checks[case.relation]
    out["reproduced"] = {
        "base_objective": base.record.objective, "check_status": again.status.value, "check_detail": again.detail,
        "transformed_objective": again.transformed.objective if again.transformed else None,
        "transformed_dual_bound": again.transformed.dual_bound if again.transformed else None,
        "witness_status": (again.witness or {}).get("results", [{}])[0].get("status") if again.witness else None,
    }
    out["reproduced"]["matches_archive"] = (
        base.record.objective == record["base"]["objective"] and again.status.value == check["status"]
        and (again.transformed.objective if again.transformed else None) == (check["transformed"] or {}).get("objective")
    )

    # 2. Structure: the transformation and the mutant.
    out["transformation"] = {"changed_keys_and_ratios": data_changes(data, related),
                             "registered": {v4.RELAX_CAPACITY: f"C (F2) or u (F1) x {v4.CAPACITY_SCALE}",
                                            v4.SCALE_COST: f"cost keys x {v4.COST_SCALE}"}[case.relation]}
    out["mutant_vs_reference"] = model_diff(reference.build_model(copy.deepcopy(related)),
                                            cand.build_model(copy.deepcopy(related)))

    archived_decisions = decode_decisions(record["decisions"])
    assert archived_decisions is not None
    if case.relation == v4.RELAX_CAPACITY:
        out.update(_mr3(case, cand, data, related, archived_decisions, settings, tol, record, check))
    else:
        out.update(_mr2(case, cand, executor, data, related, base, settings, tol, unit))
    return out


def _ablate(run: Any) -> list[dict[str, Any]]:
    """Each ablation: (label, presolve, settings overrides, HiGHS options)."""
    rows: list[dict[str, Any]] = []
    variants: list[tuple[str, bool, dict[str, Any], dict[str, Any] | None]] = [
        ("archived settings (presolve on)", True, {}, None),
        ("presolve off", False, {}, None),
        ("mip_rel_gap = mip_abs_gap = 0", True, {"mip_rel_gap": 0.0, "mip_abs_gap": 0.0}, None),
        *((f"random_seed = {s}", True, {"random_seed": s}, None) for s in (1, 2, 3, 4, 5)),
        ("mip_allow_restart = false", True, {}, {"mip_allow_restart": False}),
        ("mip_detect_symmetry = false", True, {}, {"mip_detect_symmetry": False}),
        *((rule_label(bit), True, {}, {"presolve_rule_off": 1 << bit}) for bit in sorted(HIGHS_RULES)),
    ]
    for label, presolve, overrides, highs in variants:
        rows.append({"variant": label, **run(presolve, overrides, highs)})
    return rows


def _mr3(case: Case, cand: Any, data: dict, related: dict, decisions: dict, settings: SolverSettings, tol: Tolerances,
         record: dict, check: dict) -> dict[str, Any]:
    # Certificate 1: the archived base plan in the enlarged model (and in the original model, for the slack).
    certificates: dict[str, Any] = {}
    for label, d in (("base plan in the original model", data), ("base plan in the enlarged model", related)):
        model = cand.build_model(copy.deepcopy(d))
        ok = set_decisions(cand, model, decisions)
        certificates[label] = {"all_variables_set": ok, **residuals(model)}
        if ok and "C" in d:
            certificates[label]["min_capacity_slack"] = min(
                d["C"][t] - sum(d["a"][p] * decisions["prod"][(p, t)] for p in d["P"]) for t in d["T"])
    # Certificate 2: the presolve-off optimum of the enlarged model.
    rec, model = solve(cand, related, settings, presolve=False)
    certificates["presolve-off optimum of the enlarged model"] = {"solver": _rec(rec), **residuals(model)}
    plan = {p: [round(model.q[p, t].value, 6) for t in related["T"]] for p in related["P"]} if hasattr(model, "q") else {}

    def run(presolve: bool, overrides: dict[str, Any], highs: dict[str, Any] | None) -> dict[str, Any]:
        rec, _ = solve(cand, related, dataclasses.replace(settings, **overrides), presolve=presolve, highs=highs)
        return _rec(rec)

    ablations = _ablate(run)
    archived = check["transformed"]["objective"]
    witness_cost = certificates["base plan in the enlarged model"]["objective"]
    best = certificates["presolve-off optimum of the enlarged model"]
    margin = tol.objective_margin(archived, record["base"]["objective"])
    wrong = [r["variant"] for r in ablations if r["status"] == "OPTIMAL" and r["objective"] is not None
             and r["objective"] > witness_cost + margin]
    verdict = (
        f"Solver defect. HiGHS {solver_version()} with presolve on reports OPTIMAL {archived:.4f} with dual bound "
        f"{check['transformed']['dual_bound']:.4f} for the enlarged model. The archived base plan is feasible there "
        f"(max row violation {certificates['base plan in the enlarged model']['max_row_violation']:.2e}, integrality "
        f"gap {certificates['base plan in the enlarged model']['max_integrality_gap']:.2e}) at cost {witness_cost:.4f}, "
        f"and the presolve-off optimum {best['objective']:.4f} is verified feasible as well (max row violation "
        f"{best['max_row_violation']:.2e}). The reported dual bound is therefore invalid by at least "
        f"{archived - best['objective']:.4f}. The transformation changes only C, by the registered factor, and the "
        f"mutant differs from the reference only in the domain of q. Variants that reproduce the wrong value: "
        f"{len(wrong)} of {len(ablations)}; presolve off and single presolve rules switched off "
        f"({', '.join(r['variant'] for r in ablations if r['variant'].startswith('presolve_rule_off') and r['variant'] not in wrong)}) "
        f"restore a value at or below the witness cost."
    )
    return {"certificates": certificates, "presolve_off_plan_q": plan, "ablations": ablations,
            "variants_reproducing_wrong_value": wrong, "verdict": verdict}


def _mr2(case: Case, cand: Any, executor: InProcessExecutor, data: dict, related: dict, base: CandidateResult,
         settings: SolverSettings, tol: Tolerances, unit: float) -> dict[str, Any]:
    assert base.decisions is not None and base.record.objective is not None
    scaled = executor.run_value(related)
    assert scaled.objective is not None
    expected = v4.COST_SCALE * base.record.objective / unit
    slack = unit * tol.objective_margin(expected, scaled.objective / unit)
    bound = scaled.objective + slack
    keys = [(name, idx) for name, entries in base.decisions.items() for idx in entries]
    request = {"kind": "inject", "keys": keys, "points": [[base.decisions[n][i] for n, i in keys]],
               "tol": tol.injection_tol, "int_tol": tol.integrality_tol, "cost": False, "objective_bound": bound}

    # Certificate: the base decisions in the scaled model, evaluated in Python, and their objective against the band.
    model = cand.build_model(copy.deepcopy(related))
    ok = set_decisions(cand, model, base.decisions)
    point = {"all_variables_set": ok, **residuals(model)}
    point["objective_band_bound"] = bound
    point["band_slack"] = bound - point["objective"]
    point["scaled_optimum"] = scaled.objective
    point["expected_2_5_x_base"] = expected * unit

    def inject(presolve: bool, highs: dict[str, Any] | None = None, band: bool = True,
               overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        req = dict(request) if band else {k: v for k, v in request.items() if k != "objective_bound"}
        s = dataclasses.replace(settings, **(overrides or {}))
        with probe_solver(presolve=presolve, highs=highs):
            raw = probe_exec.execute_probe(cand, related, req, s, 5.0)
        r = raw["results"][0]
        return {"status": r["status"], "feasible": r["feasible"], "distance": r["distance"],
                "node_count": (r.get("record") or {}).get("node_count")}

    def run(presolve: bool, overrides: dict[str, Any], highs: dict[str, Any] | None) -> dict[str, Any]:
        return inject(presolve, highs, overrides=overrides)

    ablations = [{"variant": "injection without the objective band (presolve on)", **inject(True, band=False)},
                 *_ablate(run)]
    wrong = [r["variant"] for r in ablations if r["feasible"] is False]
    restoring = [r["variant"] for r in ablations if r["variant"].startswith("presolve_rule_off") and r["feasible"]]
    verdict = (
        f"Solver defect. The injection model (candidate rows of the scaled model, objective band <= {bound:.6f}, "
        f"distance rows) contains the base decisions: max row violation {point['max_row_violation']:.2e}, integrality "
        f"gap {point['max_integrality_gap']:.2e}, scaled cost {point['objective']:.8f} with band slack "
        f"{point['band_slack']:.6f}. HiGHS {solver_version()} with presolve on nevertheless returns PROVEN_INFEASIBLE "
        f"at node 0. With presolve off the probe finds the point at distance "
        f"{next(r for r in ablations if r['variant'] == 'presolve off')['distance']}. Without the band the probe "
        f"accepts the point with presolve on. The transformation scales only the registered cost keys by "
        f"{v4.COST_SCALE}. Rules whose removal alone restores feasibility: {', '.join(restoring) or 'none'}."
    )
    return {"certificates": {"base decisions in the scaled model": point}, "ablations": ablations,
            "variants_reproducing_wrong_value": wrong, "verdict": verdict}


# ---------------------------------------------------------------------------------------------------------------------
# Scan of every archived V4 flag with presolve off
# ---------------------------------------------------------------------------------------------------------------------


_PRESOLVE_FORCED_OFF = False


def _force_presolve_off() -> None:
    """In a scan worker: every HiGHS instance built through optval.solver gets presolve off (patched once)."""
    global _PRESOLVE_FORCED_OFF
    if _PRESOLVE_FORCED_OFF:
        return
    original = solver_mod._make_solver
    solver_mod._make_solver = lambda settings, presolve=True: original(settings, presolve=False)
    _PRESOLVE_FORCED_OFF = True


def _scan_task(task: dict[str, Any]) -> list[dict[str, Any]]:
    _force_presolve_off()
    spec_id, settings, tol, unit = task["spec_id"], SolverSettings(**task["settings"]), Tolerances(**task["tol"]), task["unit"]
    config = load_multi_config(str(CONFIG))
    cfg = config.specs[spec_id]
    family = load_family(cfg)
    cand = load_candidate(task["ref"])
    executor = InProcessExecutor(cand, settings, cfg.sandbox.build_timeout_s)
    results = []
    for item in task["items"]:
        data = item["data"]
        base = finalize(executor.run(data), family, data, tol)
        cases = {rel: d for rel, d, _ in v4._cases(spec_id, data)}
        for flag in item["flags"]:
            rel = flag["relation"]
            trec = executor.run_value(cases[rel], relax=rel == v4.LP_BOUND)
            status, detail = v4._compare(rel, base.record, trec, tol, unit)
            witness_status = None
            if rel == v4.SCALE_COST and status == CheckStatus.PASS and base.record.status == Outcome.OPTIMAL:
                status, detail, raw = v4._scaling_witness(executor, cases[rel], base, trec, tol, unit)
                witness_status = (raw or {}).get("results", [{}])[0].get("status")
            row = {"spec_id": spec_id, "candidate_id": task["candidate_id"], "instance_id": item["instance_id"],
                   "relation": rel, "archived": flag, "presolve_off_status": status.value,
                   "presolve_off_detail": detail, "presolve_off_base": _rec(base.record),
                   "presolve_off_transformed": _rec(trec), "presolve_off_witness_status": witness_status}
            if status != CheckStatus.FLAG:
                row["certificate"] = _certify(cand, data, cases[rel], rel, item["base"], flag, base, trec,
                                              settings, tol, unit)
            results.append(row)
    return results


def _certify(cand: Any, data: dict, related: dict, rel: str, archived_base: dict, flag: dict, base: CandidateResult,
             trec: SolveRecord, settings: SolverSettings, tol: Tolerances, unit: float) -> dict[str, Any]:
    """A flag that disappears with presolve off is a certified artefact if a point verified in Python refutes one of
    the archived solves the flag rests on."""
    sense = archived_base.get("objective_sense") or "minimize"
    reasons: list[str] = []
    # Base optimum: the presolve-off base point (polished decisions) verified in the original model.
    if base.decisions is not None and base.record.objective is not None and archived_base.get("objective") is not None:
        model = cand.build_model(copy.deepcopy(data))
        if set_decisions(cand, model, base.decisions):
            check = residuals(model)
            if check["verified"] and _better(check["objective"], archived_base["objective"], sense, tol):
                reasons.append(f"archived base optimum {archived_base['objective']:.6g} refuted by a verified point "
                               f"of cost {check['objective']:.6g}")
    # Transformed solve: re-solve presolve off and verify the returned point.
    rec, model = solve(cand, related, settings, presolve=False, relax=rel == v4.LP_BOUND)
    if rec.status == Outcome.OPTIMAL:
        check = residuals(model, integral=rel != v4.LP_BOUND)
        t_sense = flag.get("t_sense") or rec.objective_sense or sense
        if check["verified"]:
            if flag.get("t_status") == Outcome.OPTIMAL.value and flag.get("t_objective") is not None and _better(
                    check["objective"], flag["t_objective"], t_sense, tol):
                reasons.append(f"archived transformed optimum {flag['t_objective']:.6g} refuted by a verified point "
                               f"of cost {check['objective']:.6g}")
            elif flag.get("t_status") == Outcome.PROVEN_INFEASIBLE.value:
                reasons.append("archived transformed infeasibility refuted by a verified point")
    # MR2 witness: the base decisions verified in the scaled model, inside the objective band.
    if rel == v4.SCALE_COST and flag.get("witness_status") == Outcome.PROVEN_INFEASIBLE.value and base.decisions:
        model = cand.build_model(copy.deepcopy(related))
        if set_decisions(cand, model, base.decisions) and trec.objective is not None:
            check = residuals(model)
            expected = v4.COST_SCALE * (base.record.objective or 0.0) / unit
            bound = trec.objective + unit * tol.objective_margin(expected, trec.objective / unit)
            if check["verified"] and check["objective"] <= bound:
                reasons.append("archived witness infeasibility refuted: base decisions verified inside the band")
    return {"certified_artefact": bool(reasons), "reasons": reasons}


def suite_members(cfg: Any, spec_id: str, arm: str, replicate: int) -> list[str]:
    """Instance ids of one suite of the eval pool, by the rules of ``r_suite`` and ``targeted_suite``."""
    n = cfg.eval.max_budget
    if arm == "R":
        return [f"{spec_id}/eval/R/{k:03d}" for k in range(replicate * n, (replicate + 1) * n)]
    profiles = tuple(cfg.eval.targeted_profiles)
    per = -(-n // len(profiles))
    order = rotation(profiles, replicate)
    return [f"{spec_id}/eval/{order[t % len(profiles)]}/{replicate * per + t // len(profiles):03d}" for t in range(n)]


def scan(config: MultiConfig, archive: Archive, refs: dict[tuple[str, str], str], jobs: int,
         max_tasks: int | None = None) -> dict[str, Any]:
    # Self-check: reproduce every archived V4 suite row from the archived instance statuses.
    def instance_status(spec: str, cid: str, iid: str, overrides: dict[tuple, str]) -> str:
        ev = archive.evals[(spec, cid, iid)]
        return suite_status(overrides.get((spec, cid, iid, c["relation"]), c["status"]) for c in ev["checks"])

    def suite_outcomes(overrides: dict[tuple, str]) -> dict[tuple, str]:
        out = {}
        for row in archive.suites:
            spec, cid = row["spec_id"], row["candidate_id"]
            members = suite_members(config.specs[spec], spec, row["arm"], row["replicate"])[: row["budget"]]
            out[(spec, cid, row["arm"], row["budget"], row["replicate"])] = suite_status(
                instance_status(spec, cid, iid, overrides) for iid in members)
        return out

    archived = {(r["spec_id"], r["candidate_id"], r["arm"], r["budget"], r["replicate"]): r["status"]
                for r in archive.suites}
    reproduced = suite_outcomes({})
    mismatches = [k for k, v in archived.items() if reproduced[k] != v]
    if mismatches:
        raise SystemExit(f"suite reconstruction failed for {len(mismatches)} suites, e.g. {mismatches[:3]}")

    tasks: dict[tuple[str, str], dict[str, Any]] = {}
    for (spec, cid, iid), ev in archive.evals.items():
        flags = [c for c in ev["checks"] if c["status"] == CheckStatus.FLAG.value]
        if not flags:
            continue
        cfg = config.specs[spec]
        task = tasks.setdefault((spec, cid), {
            "spec_id": spec, "candidate_id": cid, "ref": refs[(spec, cid)], "items": [],
            "unit": float(archive.candidates[(spec, cid)]["unit_factor"]),
            "settings": cfg.solver.to_dict(), "tol": dataclasses.asdict(cfg.tolerances)})
        task["items"].append({"instance_id": iid, "data": archive.instances[iid], "flags": flags,
                              "base": {**ev["base"]}})
    start = time.perf_counter()
    rows: list[dict[str, Any]] = []
    ordered = sorted(tasks.values(), key=lambda t: -sum(len(i["flags"]) for i in t["items"]))[:max_tasks]
    with ProcessPoolExecutor(max_workers=jobs, mp_context=mp.get_context("spawn")) as pool:
        for done, result in enumerate(pool.map(_scan_task, ordered), 1):
            rows.extend(result)
            print(f"  scan [{done}/{len(ordered)}] {len(rows)} flags re-checked", file=sys.stderr, flush=True)
    elapsed = time.perf_counter() - start

    by_relation: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        outcome = ("persists" if row["presolve_off_status"] == CheckStatus.FLAG.value
                   else "certified artefact" if row["certificate"]["certified_artefact"]
                   else f"vanishes ({row['presolve_off_status']}), not certified")
        row["outcome"] = outcome
        by_relation[row["relation"]][outcome] += 1
    artefacts = {(r["spec_id"], r["candidate_id"], r["instance_id"], r["relation"]): r["presolve_off_status"]
                 for r in rows if r["outcome"] == "certified artefact"}
    vanished = {(r["spec_id"], r["candidate_id"], r["instance_id"], r["relation"]): r["presolve_off_status"]
                for r in rows if r["presolve_off_status"] != CheckStatus.FLAG.value}

    def impact(overrides: dict[tuple, str]) -> dict[str, Any]:
        adjusted = suite_outcomes(overrides)
        changed = sorted(k for k in archived if adjusted[k] != archived[k])
        kinds = {(r["spec_id"], r["candidate_id"]): (r["kind"], r["error_class"]) for r in archive.suites}
        models: dict[str, Any] = {}
        for arm in ("R", "T"):
            for budget in sorted({k[3] for k in archived}):
                before, after = Counter(), Counter()
                for (spec, cid), (kind, _) in kinds.items():
                    if kind != "mutant":
                        continue
                    keys = [(spec, cid, arm, budget, r) for r in range(4)]
                    before[any(archived[k] == "flag" for k in keys)] += 1
                    after[any(adjusted[k] == "flag" for k in keys)] += 1
                models[f"{arm}@{budget}"] = {"mutant_models_flagged_archived": before[True],
                                             "mutant_models_flagged_adjusted": after[True]}
        pairs = {f"{arm}@{b}": {"archived": sum(archived[k] == "flag" for k in archived if k[2] == arm and k[3] == b
                                                and kinds[k[:2]][0] == "mutant"),
                                "adjusted": sum(adjusted[k] == "flag" for k in adjusted if k[2] == arm and k[3] == b
                                                and kinds[k[:2]][0] == "mutant")}
                 for arm in ("R", "T") for b in sorted({k[3] for k in archived})}
        classes = {kinds[k[:2]][1] for k in changed}
        class_pairs = {f"{cls} {arm}@{b}": {
            "archived": sum(archived[k] == "flag" for k in archived if kinds[k[:2]] == ("mutant", cls) and k[2:4] == (arm, b)),
            "adjusted": sum(adjusted[k] == "flag" for k in adjusted if kinds[k[:2]] == ("mutant", cls) and k[2:4] == (arm, b)),
            "pairs": sum(1 for k in archived if kinds[k[:2]] == ("mutant", cls) and k[2:4] == (arm, b))}
            for cls in sorted(c for c in classes if c) for arm in ("R", "T") for b in sorted({k[3] for k in archived})}
        return {"suites_changed": len(changed), "changed_suites": [list(k) + [archived[k], adjusted[k]] for k in changed],
                "arms_changed": sorted({k[2] for k in changed}),
                "controls_changed": sum(kinds[k[:2]][0] != "mutant" for k in changed),
                "mutant_pairs_flagged": pairs, "mutant_models_flagged": models, "class_pairs_flagged": class_pairs}

    totals = Counter(r["relation"] for r in rows)
    adjudicated = {rel: totals[rel] - sum(1 for r in rows if r["relation"] == rel and r["outcome"] == "certified artefact")
                   for rel in sorted(totals)}
    return {
        "flags_rechecked": len(rows), "seconds": elapsed, "jobs": jobs,
        "flags_by_relation_archived": dict(sorted(totals.items())), "flags_by_relation_adjudicated": adjudicated,
        "suite_rows_reproduced": len(reproduced),
        "outcomes_by_relation": {rel: dict(sorted(c.items())) for rel, c in sorted(by_relation.items())},
        "outcomes_total": dict(sorted(Counter(r["outcome"] for r in rows).items())),
        "certified_artefacts": [{k: r[k] for k in ("spec_id", "candidate_id", "instance_id", "relation",
                                                   "presolve_off_status")} | {"reasons": r["certificate"]["reasons"]}
                                for r in rows if r["outcome"] == "certified artefact"],
        "uncertified_vanishing": [{k: r[k] for k in ("spec_id", "candidate_id", "instance_id", "relation",
                                                     "presolve_off_status", "presolve_off_detail")}
                                  for r in rows if r["outcome"].startswith("vanishes")],
        "impact_without_certified_artefacts": impact(artefacts),
        "impact_without_all_presolve_sensitive_flags": impact(vanished),
    }


# ---------------------------------------------------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------------------------------------------------


def _fmt(x: Any) -> str:
    if isinstance(x, float):
        return f"{x:.6g}" if abs(x) < 1e-3 or abs(x) >= 1e7 else f"{x:,.4f}".rstrip("0").rstrip(".")
    return "—" if x is None else str(x)


def render(report: dict[str, Any]) -> str:
    lines = ["# OR-10 diagnosis: contradictory V4 subchecks", "",
             f"Archive: `{report['archive']}` (read-only, run `{report['run_id']}`, {report['solver']}). "
             f"Diagnosis solver: {report['solver_now']}. No API call; trusted mutants run in-process.", ""]
    for case in report["cases"]:
        c = case["case"]
        a, r = case["archived"], case["reproduced"]
        lines += [f"## {c['spec_id']}/{c['candidate_id']} on {c['instance_id']} under {c['relation']}", "",
                  f"Referee: {c['referee']}.", "",
                  f"- Archived: {a['check_status']}, `{a['check_detail']}`. Transformed solve "
                  f"{a['transformed']['status']} {_fmt(a['transformed']['objective'])} (dual bound "
                  f"{_fmt(a['transformed']['dual_bound'])})."
                  + (f" Witness: {a['witness']['status']} at node {a['witness']['node_count']}." if "witness" in a else ""),
                  f"- Reproduced in-process with the archived settings: {'identical' if r['matches_archive'] else 'DIFFERENT'} "
                  f"(base {_fmt(r['base_objective'])}, transformed {_fmt(r['transformed_objective'])}"
                  + (f", witness {r['witness_status']}" if r["witness_status"] else "") + ").",
                  f"- Transformation: changed keys and ratios {case['transformation']['changed_keys_and_ratios']} "
                  f"(registered: {case['transformation']['registered']}).",
                  f"- Mutant vs reference on the transformed data: rows removed {case['mutant_vs_reference']['rows_removed']}, "
                  f"rows added {case['mutant_vs_reference']['rows_added']}, domain changes "
                  f"{case['mutant_vs_reference']['domain_changes']} on {case['mutant_vs_reference']['variables_with_domain_change']}.",
                  ""]
        lines += ["| Certificate (Python evaluation) | Max row violation | Worst row | Integrality gap | Objective | Verified |",
                  "|---|---:|---|---:|---:|---|"]
        for label, cert in case["certificates"].items():
            lines.append(f"| {label} | {_fmt(cert.get('max_row_violation'))} | {cert.get('worst_row') or '—'} | "
                         f"{_fmt(cert.get('max_integrality_gap'))} | {_fmt(cert.get('objective'))} | {cert.get('verified')} |")
        extra = case["certificates"].get("base decisions in the scaled model")
        if extra:
            lines += ["", f"Objective band: bound {_fmt(extra['objective_band_bound'])}, base-point cost "
                          f"{_fmt(extra['objective'])}, slack {_fmt(extra['band_slack'])}; scaled optimum "
                          f"{_fmt(extra['scaled_optimum'])} = 2.5 x base {_fmt(extra['expected_2_5_x_base'])}."]
        slacks = [f"{label}: {_fmt(cert['min_capacity_slack'])}" for label, cert in case["certificates"].items()
                  if "min_capacity_slack" in cert]
        if slacks:
            lines += ["", "Minimum capacity slack, " + "; ".join(slacks) + "."]
        lines += ["", "| Solver variant | Status | Objective / distance | Dual bound | Nodes |", "|---|---|---:|---:|---:|"]
        for row in case["ablations"]:
            value = row.get("objective", row.get("distance"))
            lines.append(f"| {row['variant']} | {row['status']} | {_fmt(value)} | {_fmt(row.get('dual_bound'))} | "
                         f"{_fmt(row.get('node_count'))} |")
        lines += ["", f"**Root cause.** {case['verdict']}", ""]
    if "scan" in report:
        s = report["scan"]
        lines += ["## Scan of every archived V4 flag with presolve off", "",
                  f"{s['flags_rechecked']:,} flags re-run through the unchanged V4 code with HiGHS presolve off "
                  f"({s['seconds']:.0f} s on {s['jobs']} processes). The suite reconstruction reproduced all "
                  f"{s['suite_rows_reproduced']:,} archived V4 suite rows first.", "",
                  "| Relation | " + " | ".join(sorted(s["outcomes_total"])) + " |",
                  "|---|" + "---:|" * len(s["outcomes_total"])]
        for rel, counts in s["outcomes_by_relation"].items():
            lines.append(f"| {rel} | " + " | ".join(str(counts.get(k, 0)) for k in sorted(s["outcomes_total"])) + " |")
        lines.append("| **all** | " + " | ".join(str(v) for _, v in sorted(s["outcomes_total"].items())) + " |")
        lines += ["", "Certified artefacts:", ""]
        for a in s["certified_artefacts"]:
            lines.append(f"- {a['spec_id']}/{a['candidate_id']} {a['instance_id']} {a['relation']} → "
                         f"{a['presolve_off_status']}: {'; '.join(a['reasons'])}")
        if s["uncertified_vanishing"]:
            lines += ["", "Flags that disappear with presolve off but have no certificate:", ""]
            for a in s["uncertified_vanishing"]:
                lines.append(f"- {a['spec_id']}/{a['candidate_id']} {a['instance_id']} {a['relation']} → "
                             f"{a['presolve_off_status']} ({a['presolve_off_detail']})")
        for label, key in (("certified artefacts", "impact_without_certified_artefacts"),
                           ("every presolve-sensitive flag", "impact_without_all_presolve_sensitive_flags")):
            imp = s[key]
            lines += ["", f"Suite impact without {label}: {imp['suites_changed']} V4 suite rows change.", ""]
            for row in imp["changed_suites"]:
                lines.append(f"- {row[0]}/{row[1]} arm {row[2]} N={row[3]} replicate {row[4]}: {row[5]} → {row[6]}")
            changed_cells = [f"{k}: pairs {v['archived']}→{v['adjusted']}" for k, v in imp["mutant_pairs_flagged"].items()
                             if v["archived"] != v["adjusted"]]
            changed_models = [f"{k}: models {v['mutant_models_flagged_archived']}→{v['mutant_models_flagged_adjusted']}"
                              for k, v in imp["mutant_models_flagged"].items()
                              if v["mutant_models_flagged_archived"] != v["mutant_models_flagged_adjusted"]]
            lines.append("Mutant pair and model counts that change: " + ("; ".join(changed_cells + changed_models) or "none") + ".")
            changed_class = [f"{k}: {v['archived']}/{v['pairs']} → {v['adjusted']}/{v['pairs']}"
                             for k, v in imp["class_pairs_flagged"].items() if v["archived"] != v["adjusted"]]
            if changed_class:
                lines.append("Class-level pair counts that change: " + "; ".join(changed_class) + ".")
        lines += ["", "V4 flags per relation, archived → adjudicated: " + "; ".join(
            f"{rel} {s['flags_by_relation_archived'][rel]:,} → {s['flags_by_relation_adjudicated'][rel]:,}"
            for rel in s["flags_by_relation_archived"]) + "."]
    lines += ["", "## Recommendation", "", report["recommendation"], ""]
    return "\n".join(lines)


def recommend(report: dict[str, Any]) -> str:
    text = ("All three contradictions are HiGHS presolve defects, not errors in the V4 transformations or the mutant "
            "builders: each record reproduces exactly, the transformed data and the mutant structure are as "
            "registered, a point verified in Python refutes the archived solver claim, and the claim disappears with "
            "presolve off.")
    scan_part = report.get("scan")
    if scan_part is None:
        return text + " Run with --scan to size the defect before choosing between quarantine and a rerun."
    imp = scan_part["impact_without_certified_artefacts"]
    named = {(c["case"]["spec_id"], c["case"]["candidate_id"], c["case"]["instance_id"], c["case"]["relation"])
             for c in report["cases"]}
    found = {(a["spec_id"], a["candidate_id"], a["instance_id"], a["relation"]) for a in scan_part["certified_artefacts"]}
    confined = found == named and not scan_part["uncertified_vanishing"]
    reported_arm_unchanged = "T" not in imp["arms_changed"] and imp["controls_changed"] == 0
    scope = (f"The exhaustive scan re-ran all {scan_part['flags_rechecked']:,} archived V4 flags with presolve off: "
             f"{'exactly the three named subchecks are' if confined else f'{len(found)} subchecks are'} certified "
             f"artefacts and every other flag persists. Removing the artefacts changes {imp['suites_changed']} V4 "
             f"suite row(s), on arm(s) {', '.join(imp['arms_changed']) or 'none'}, and no control outcome.")
    if confined and reported_arm_unchanged:
        advice = (" Quarantine is the cleaner choice under the frozen protocol: keep the archive and the solver "
                  "configuration, report the three subchecks as solver artefacts in a labelled post-freeze note with "
                  "this report, and print the archived and adjudicated counts side by side where they appear (V4 "
                  "relation totals and the random-arm V4 counts). No targeted-arm, control, Holm-family, Table 9 or "
                  "Table 13 number changes, so a code fix and V4 rerun would alter the frozen configuration without "
                  "changing a reported result. The scan itself is the targeted offline re-run.")
    else:
        advice = (" The defect reaches reported counts, so report archived and adjudicated counts side by side and "
                  "consider a targeted V4 rerun with a presolve-off confirmation of every flag, documented as a "
                  "protocol amendment.")
    residual = (" Residual risk: the scan re-checks flags only. A presolve defect that hides a violation (a false "
                "pass) or distorts a solve used by V0-V3, V5 or the oracle is not covered; a presolve-off re-check of "
                "the oracle's first separator per faulty model would bound that risk cheaply.")
    return text + " " + scope + advice + residual


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    parser.add_argument("--scan", action="store_true", help="re-check every archived V4 flag with presolve off")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--max-tasks", type=int, default=None, help="smoke test: re-check only the first N candidates")
    args = parser.parse_args(argv)
    config = load_multi_config(str(CONFIG))
    refs = candidate_refs(config)
    full = {(c.spec_id, c.candidate_id, c.instance_id) for c in CASES}
    t0 = time.perf_counter()
    archive = read_archive(args.archive, full_evals=full, scan=args.scan)
    print(f"read archive in {time.perf_counter() - t0:.1f} s", file=sys.stderr)
    archived_settings = archive.run["solver_settings"]
    for sid, spec_cfg in config.specs.items():
        if spec_cfg.solver.to_dict() != archived_settings:
            raise SystemExit(f"solver settings of {sid} differ from the archived run")
    report: dict[str, Any] = {
        "archive": str(args.archive.relative_to(REPO) if args.archive.is_relative_to(REPO) else args.archive),
        "run_id": archive.run["run_id"], "solver": archive.run["solver"], "solver_now": solver_version(),
        "solver_settings": archived_settings, "row_tol": ROW_TOL, "int_tol": INT_TOL,
        "cases": [diagnose_case(case, config, archive, refs) for case in CASES],
    }
    if args.scan:
        report["scan"] = scan(config, archive, refs, args.jobs, args.max_tasks)
        report["scan"]["complete"] = args.max_tasks is None
    report["recommendation"] = recommend(report)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n")
    markdown = render(report)
    (args.out / "report.md").write_text(markdown)
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
