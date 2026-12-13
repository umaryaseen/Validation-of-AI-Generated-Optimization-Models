"""Sprint 1 / gate G1: F1-base vertical slice.

    python -m experiments.run_f1_base --config configs/f1_base.yaml [--jobs 4] [--in-process]

Steps
1. Build dev, oracle and eval pools and assert they are disjoint by seed and by SHA-256 instance hash.
2. Solve every reference once (cached by (spec_id, instance_hash)); run the reference and controls N1, N2, N5 through
   the oracle and require 0 false alarms; log formulation quality (LP gap, nodes, solve time) for REF, N1, N2.
3. Require every mutant to be separated by the oracle pool, or mark it as equivalent; the B2 guard must be equivalent.
4. Run V0, V1, V2 and V3_preview over budgets and replicates using the cached reference solves.
5. Write JSONL raw records to ``<output.dir>/<output.runs_file>`` (gitignored), a compact ``summary.md`` and
   ``summary.json`` (committed), and print the Markdown tables.

Exit code 0 if every check in steps 1-3 passes, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from typing import Any

from optval import __version__
from optval.config import load_config
from optval.experiment import (
    evaluate_candidate,
    load_benchmark,
    load_family,
    make_cache,
    make_pools,
    precompute_references,
    quality_task,
)
from optval.interface import load_candidate
from optval.pools import check_disjoint
from optval.report import (
    Index,
    detection_summary,
    detection_table,
    false_alarm_table,
    k2_check,
    oracle_table,
    quality_table,
    runtime_table,
)
from optval.solver import solver_version


def _git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=5)
        dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, timeout=5).stdout.strip()
        return out.stdout.strip() + ("-dirty" if dirty else "")
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _rel(path: Any, root: Any) -> str:
    return str(path.relative_to(root)) if path.is_relative_to(root) else str(path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--jobs", type=int, default=1, help="candidates evaluated in parallel (default 1)")
    ap.add_argument("--in-process", action="store_true",
                    help="run benchmark candidates in-process instead of the sandbox (trusted code only; faster)")
    args = ap.parse_args(argv)

    t_start = time.perf_counter()
    cfg = load_config(args.config)
    family = load_family(cfg)
    bench = load_benchmark(cfg.mutants_file)
    sandbox = not args.in_process
    checks: list[tuple[str, bool, str]] = []
    log = lambda msg: print(msg, file=sys.stderr, flush=True)  # noqa: E731 - progress goes to stderr

    # -- Step 1: pools -----------------------------------------------------------------------------------------------
    pools = make_pools(cfg)
    try:
        check_disjoint(pools)
        checks.append(("1. dev/oracle/eval pools disjoint (seed + SHA-256)", True,
                       ", ".join(f"{k}={len(v)}" for k, v in pools.items())))
    except AssertionError as exc:
        checks.append(("1. dev/oracle/eval pools disjoint (seed + SHA-256)", False, str(exc)))
    for s in [bench.reference, *bench.mutants, *bench.controls, *bench.guards]:
        load_candidate(s.ref)  # fail fast on a broken registry entry

    # -- Reference solves (once) -------------------------------------------------------------------------------------
    cache = make_cache(cfg)
    ref_stats = precompute_references(cfg, family, pools["oracle"] + pools["eval"], cache)
    log(f"[refs] {ref_stats['instances']} instances, {ref_stats['solved']} solved now "
        f"(rest from cache), {ref_stats['seconds']:.1f}s")

    # -- Candidates (parallel over candidates) -----------------------------------------------------------------------
    tasks = [(bench.reference, True)] + [(c, True) for c in bench.controls] + [(m, True) for m in bench.mutants]
    tasks += [(g, False) for g in bench.guards]
    quality_specs = [bench.reference] + [c for c in bench.controls if c.error_class in ("N1", "N2")]
    results: dict[str, dict[str, Any]] = {}
    quality: list[dict[str, Any]] = []
    cfg_path = str(cfg.path)
    if args.jobs > 1:
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=mp.get_context("spawn")) as pool:
            futs = {pool.submit(evaluate_candidate, cfg_path, s, rv, sandbox): s.candidate_id for s, rv in tasks}
            qfuts = [pool.submit(quality_task, cfg_path, s) for s in quality_specs]
            for f, cid in futs.items():
                results[cid] = f.result()
                log(f"[cand] {cid}: {results[cid]['verdict']['label']} ({results[cid]['seconds']:.1f}s)")
            quality = [f.result() for f in qfuts]
    else:
        for s, rv in tasks:
            results[s.candidate_id] = evaluate_candidate(cfg_path, s, rv, sandbox)
            log(f"[cand] {s.candidate_id}: {results[s.candidate_id]['verdict']['label']} "
                f"({results[s.candidate_id]['seconds']:.1f}s)")
        quality = [quality_task(cfg_path, s) for s in quality_specs]

    # -- Step 2: 0 false alarms on REF + controls --------------------------------------------------------------------
    for s in [bench.reference, *bench.controls]:
        v = results[s.candidate_id]["verdict"]
        ok = v["n_separating"] == 0 and v["n_contract_fail"] == 0
        checks.append((f"2. {s.candidate_id}: 0 oracle false alarms", ok,
                       f"{v['n_separating']}/{v['n_instances']} separating, {v['n_unresolved']} unresolved"))
    # -- Step 3: mutants separated; guard equivalent -----------------------------------------------------------------
    for s in bench.mutants:
        v = results[s.candidate_id]["verdict"]
        ok = v["label"] == "faulty"
        checks.append((f"3. {s.candidate_id} ({s.error_class}) separated by oracle", ok,
                       f"{v['n_separating']}/{v['n_instances']}" + ("" if ok else " -> EQUIVALENT on pool (excluded)")))
    for s in bench.guards:
        v = results[s.candidate_id]["verdict"]
        expect_eq = s.candidate_id in bench.expected_equivalent
        ok = (v["label"] == "equivalent_on_pool") == expect_eq
        checks.append((f"3. guard {s.candidate_id} {'equivalent' if expect_eq else 'separated'} as expected", ok,
                       f"{v['n_separating']}/{v['n_instances']} separating"))
    cache_misses = sum(r["reference_cache"]["misses"] for r in results.values())
    checks.append(("4. no redundant reference solves in candidate runs (cache misses)", cache_misses == 0,
                   f"misses={cache_misses}, hits={sum(r['reference_cache']['hits'] for r in results.values())}"))

    # -- Step 5: JSONL ------------------------------------------------------------------------------------------------
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + cfg.config_hash[:8]
    base = {"run_id": run_id, "config_hash": cfg.config_hash, "spec_id": cfg.spec_id}
    specs = {s.candidate_id: s for s in [bench.reference, *bench.controls, *bench.mutants, *bench.guards]}
    with cfg.runs_file.open("w") as fh:
        def w(rec: dict[str, Any]) -> None:
            fh.write(json.dumps({**base, **rec}, default=str) + "\n")

        w({"record_type": "run", "timestamp": datetime.now(timezone.utc).isoformat(), "config": str(cfg.path),
           "git": _git_commit(), "optval": __version__, "python": platform.python_version(),
           "solver": solver_version(), "solver_settings": cfg.solver.to_dict(),
           "tolerances": cfg.tolerances.__dict__, "sandbox": sandbox, "jobs": args.jobs,
           "budgets": list(cfg.eval.budgets), "replicates": cfg.eval.replicates,
           "reference_precompute": ref_stats})
        for name, insts in pools.items():
            for inst in insts:
                w({"record_type": "instance", **inst.meta()})
        for cid, res in results.items():
            s = specs[cid]
            cmeta = {"candidate_id": cid, "kind": s.kind, "error_class": s.error_class}
            w({"record_type": "oracle_verdict", **cmeta, **res["verdict"]})
            for r in res["oracle_records"]:
                w({"record_type": "solve", "purpose": "oracle", **cmeta, **r})
            for r in res["eval_records"]:
                w({"record_type": "solve", "purpose": "eval", **cmeta, **r})
            for r in res["validator_results"]:
                w({"record_type": "validator", **cmeta, **r})
        for q in quality:
            w({"record_type": "quality", **q})
        for name, ok, detail in checks:
            w({"record_type": "check", "check": name, "ok": ok, "detail": detail})

    # -- Markdown ------------------------------------------------------------------------------------------------------
    idx = Index(results)
    budgets, reps = cfg.eval.budgets, cfg.eval.replicates
    profiles = list(cfg.pools["oracle"].per_profile)
    k2_text, k2 = k2_check(bench.mutants, results, idx, reps)
    elapsed = time.perf_counter() - t_start
    out = [
        f"# F1-base detection run `{run_id}`",
        "",
        f"Config `{args.config}` (hash `{cfg.config_hash}`), {solver_version()}, time limit {cfg.solver.time_limit_s}s, "
        f"MIP gap {cfg.solver.mip_rel_gap:g}, budgets {list(budgets)}, {reps} replicates "
        f"(V3p start profile rotates {' -> '.join(cfg.eval.targeted_profiles)}), "
        f"execution: {'sandbox subprocess' if sandbox else 'in-process'}, jobs={args.jobs}.",
        "",
        "## Checks",
        "",
        "\n".join(f"- [{'x' if ok else ' '}] {name}: {detail}" for name, ok, detail in checks),
        "",
        "## Ground truth: oracle pool (decision equivalence, D-003)",
        "",
        oracle_table([specs[c] for c in results], results, profiles),
        "",
        "Per-profile cells: separating instances / pool instances of that profile. *Reasons* count instances by the "
        "check that separated them (status; objective = candidate's own objective / unit factor vs reference "
        "objective; value = recomputed cost of the candidate's decisions vs reference optimum; integrality = a "
        "binary/integer reference decision not within 1e-6 of {0,1}/an integer; injection = candidate optimum "
        "infeasible in the reference by min-distance; integrality and injection are checked only if status, objective "
        "and value agree). *Own-obj inconsistent*: own objective differs from the recomputed cost (diagnostic only).",
        "",
        "## Detection: mutants (replicates flagged / replicates)",
        "",
        detection_table(bench.mutants, results, idx, budgets, reps),
        "",
        "V0 = execution + contract on N eval R instances (no reference); V1 = nominal check on one benchmark-like eval "
        "instance (profile `nominal`: integer data, slack 1.3-1.6x), one per replicate; V2 = differential on N eval R "
        "instances; V3p = differential on N targeted eval instances (round-robin P1-P4, rotated start). V1, V2, V3p "
        "compare status, own objective and recomputed cost (no injection). "
        "Cells pool replicates; replicates share mutants, so they are not independent observations (no CI given). "
        "(uK) = K unresolved solves (TIMEOUT/NUMERICAL_UNCERTAIN), never counted as detections.",
        "",
        "## False alarms: reference and negative controls (replicates flagged / replicates)",
        "",
        false_alarm_table([bench.reference, *bench.controls], idx, budgets),
        "",
        "Region-only discrepancies (probes S, W) are not built in Sprint 1; that column is empty by construction.",
        "",
        "## Formulation quality on the oracle pool (not errors; N1, N2 vs. reference)",
        "",
        quality_table(quality),
        "",
        "## Runtime per check",
        "",
        runtime_table(idx, budgets),
        "",
        f"Reference solves: {ref_stats['instances']} instances, {ref_stats['solved']} solved in this run "
        f"({ref_stats['seconds']:.1f}s); candidate runs: 0 reference re-solves expected (see check 4). "
        f"Total wall time {elapsed:.0f}s.",
        "",
        "## Early K2 check (D-001)",
        "",
        k2_text,
        "",
        f"Raw records: `{_rel(cfg.runs_file, cfg.root)}` (gitignored). Summary: `{_rel(cfg.summary_md, cfg.root)}`, "
        f"`{_rel(cfg.summary_json, cfg.root)}`.",
    ]
    md = "\n".join(out)
    print(md)

    # -- Compact summaries (committed; raw JSONL and cache stay out of Git) ------------------------------------------
    faulty = [m.candidate_id for m in bench.mutants if results[m.candidate_id]["verdict"]["label"] == "faulty"]
    det = detection_summary([s.candidate_id for s in [bench.reference, *bench.controls, *bench.mutants]], idx, budgets)
    rates = {}
    for col in next(iter(det.values())):
        k = sum(det[c][col]["flagged"] for c in faulty)
        n = sum(det[c][col]["n"] for c in faulty)
        rates[col] = {"flagged": k, "n": n, "rate": k / n if n else None}
    summary = {
        "run_id": run_id, "config": _rel(cfg.path, cfg.root), "config_hash": cfg.config_hash, "git": _git_commit(),
        "optval": __version__, "solver": solver_version(), "solver_settings": cfg.solver.to_dict(),
        "tolerances": cfg.tolerances.__dict__, "sandbox": sandbox, "budgets": list(budgets), "replicates": reps,
        "pools": {k: len(v) for k, v in pools.items()},
        "checks": [{"check": n, "ok": ok, "detail": d} for n, ok, d in checks],
        "oracle": {cid: {k: v for k, v in res["verdict"].items()} for cid, res in results.items()},
        "detection": det, "detection_rate_faulty": rates, "k2_early": k2, "quality": quality,
        "reference_precompute": ref_stats, "wall_time_s": round(elapsed, 1),
    }
    cfg.summary_md.write_text(md + "\n")
    cfg.summary_json.write_text(json.dumps(summary, indent=1, default=str) + "\n")
    return 0 if all(ok for _, ok, _ in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
