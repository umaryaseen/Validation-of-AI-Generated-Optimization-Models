"""Sprint 2 / gate G2: F1 and F2 (8 MUST specifications), all D-004 classes, controls N1-N5, V0-V3, probes X, S, W.

    python -m experiments.run_mutants --config configs/f1_f2_mutants.yaml [--jobs 8] [--in-process] [--no-probes]
                                      [--specs F1-base,F2-a]

Steps
1. Per specification: build dev, oracle and eval pools; check they are disjoint by seed and SHA-256 hash; check every
   instance against the specification's schema and feasibility certificate (``validate_data``).
2. Solve every reference once (cached by ``(spec_id, instance_hash)``); also the polished reference optimum and the
   W witnesses of every probe instance. Check that every reference is OPTIMAL and that the worst reference CPU
   time in this parallel precompute stays below ``execution.reference_cpu_limit_s`` (1.5 s in the G2 config: solo
   solves stay < 1.0 s, the margin covers contention between the workers; D-005).
3. For every candidate (reference, controls, mutants; guards oracle only): oracle verdict on the oracle pool, then
   V0, V1, V2, V3 over budgets and replicates and the probes X, S, W with the combined columns.
4. Checks: 0 oracle false alarms on REF and N1-N5; 0 strict false alarms of V0-V3/X/S/W on REF, N1, N2, N4, N5;
   N3 region-only flags expected on F2-base; every mutant separated by the oracle pool (equivalents listed); guards
   equivalent; F2-a D2_tight separated; no reference re-solves in candidate runs.
5. Raw JSONL to ``<output.dir>/<runs_file>`` (gitignored), compact ``summary.md`` / ``summary.json`` (committed).

Exit code 0 if every check passes, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any

from optval import __version__, report_mutants as R
from optval.config import load_multi_config
from optval.experiment import (
    evaluate_spec_candidate,
    load_benchmark,
    load_family,
    precompute_spec,
    quality_spec_task,
    spec_pools,
)
from optval.interface import load_candidate
from optval.pools import check_disjoint
from optval.solver import ReferenceCache, solver_version
from optval.types import CandidateSpec


PROBE_NOTE = '**Probe columns are incremental.** X, S and W run only on instances where the value comparison passes (`probes.only_on_value_pass`); instances already flagged by the value comparison are not probed. +X / +XSW columns therefore show value comparison OR probe on the same N instances, and probe-only counts (`by X/S/W`, `X@R`, ...) are increments over the value comparison, not stand-alone detection rates.'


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
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--jobs", type=int, default=0, help="parallel candidates (default: config execution.jobs)")
    ap.add_argument("--in-process", action="store_true", help="run candidates in-process (trusted code only)")
    ap.add_argument("--no-probes", action="store_true", help="skip X, S, W")
    ap.add_argument("--specs", default="", help="comma-separated subset of spec ids")
    args = ap.parse_args(argv)

    t_start = time.perf_counter()
    mc = load_multi_config(args.config)
    cfg_path = str(mc.path)
    specs = [s for s in mc.specs if not args.specs or s in args.specs.split(",")]
    jobs = args.jobs or mc.jobs
    sandbox = mc.sandbox and not args.in_process
    with_probes = not args.no_probes
    log = lambda msg: print(msg, file=sys.stderr, flush=True)  # noqa: E731
    checks: list[tuple[str, bool, str]] = []
    benches = {sid: load_benchmark(mc.specs[sid].mutants_file, sid) for sid in specs}
    cands: dict[str, CandidateSpec] = {}
    for sid, b in benches.items():
        for c in b.all_specs:
            load_candidate(c.ref)  # fail fast on a broken registry entry
            cands[R.key(sid, c.candidate_id)] = c

    # -- Step 1: pools ------------------------------------------------------------------------------------------------
    pool_sizes: dict[str, dict[str, int]] = {}
    for sid in specs:
        pools = spec_pools(cfg_path, sid)
        pool_sizes[sid] = {k: len(v) for k, v in pools.items()}
        try:
            check_disjoint(pools)
            ok, detail = True, ", ".join(f"{k}={len(v)}" for k, v in pools.items())
        except AssertionError as exc:
            ok, detail = False, str(exc)
        checks.append((f"1. {sid}: dev/oracle/eval pools disjoint (seed + SHA-256)", ok, detail))
        fam = load_family(mc.specs[sid])
        bad = []
        for insts in pools.values():
            for inst in insts:
                try:
                    fam.validate_data(inst.data) if fam.validate_data else None
                except ValueError as exc:
                    bad.append(f"{inst.instance_id}: {exc}")
        checks.append((f"1. {sid}: every instance valid and feasible by construction (certificate)", not bad,
                       f"{sum(len(v) for v in pools.values())} instances" + (f"; {bad[:2]}" if bad else "")))
        checks.append((f"1. {sid}: oracle pool >= 200 instances", len(pools["oracle"]) >= 200, str(len(pools["oracle"]))))

    # -- Step 2: references, polished optima, witnesses (parallel over specs) ----------------------------------------
    mp_ctx = mp.get_context("spawn")
    cache = ReferenceCache(mc.specs[specs[0]].solver.fingerprint(solver_version()), mc.reference_cache_file)
    pre: dict[str, dict[str, Any]] = {}
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=min(jobs, len(specs)), mp_context=mp_ctx) as pool:
        futs = {pool.submit(precompute_spec, cfg_path, sid, with_probes): sid for sid in specs}
        for f in as_completed(futs):
            r = f.result()
            pre[r["spec_id"]] = {k: v for k, v in r.items() if k != "entries"}
            from optval.solver import decode_decisions
            from optval.types import CandidateResult, SolveRecord

            for e in r["entries"]:
                cache.put(e["spec_id"], e["instance_hash"],
                          CandidateResult(SolveRecord.from_dict(e["record"]), decode_decisions(e["decisions"])))
            log(f"[refs] {r['spec_id']}: {r['references']} references, {r['probe_instances']} probe instances, "
                f"{len(r['entries'])} new cache entries, worst CPU {r['worst_reference_cpu_s']:.3f}s, {r['seconds']:.1f}s")
    cache.save()
    pre_seconds = time.perf_counter() - t0
    for sid in specs:
        p = pre[sid]
        checks.append((f"2. {sid}: every reference OPTIMAL", not p["reference_not_optimal"],
                       f"{p['references']} references" + (f"; not optimal: {p['reference_not_optimal'][:3]}" if p["reference_not_optimal"] else "")))
        lim = mc.reference_cpu_limit_s
        checks.append((f"2. {sid}: reference CPU time < {lim:g} s (parallel precompute, {jobs} workers)",
                       p["worst_reference_cpu_s"] < lim, f"worst {p['worst_reference_cpu_s']:.3f}s"))

    # -- Step 3: candidates ------------------------------------------------------------------------------------------
    tasks = []
    for sid in specs:
        b = benches[sid]
        tasks += [(sid, c, True) for c in [b.reference, *b.controls, *b.mutants]]
        tasks += [(sid, g, False) for g in b.guards]
    results: dict[str, dict[str, Any]] = {}
    quality: list[dict[str, Any]] = []
    t1 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs, mp_context=mp_ctx) as pool:
        futs = {pool.submit(evaluate_spec_candidate, cfg_path, sid, c, rv, sandbox, with_probes): R.key(sid, c.candidate_id)
                for sid, c, rv in tasks}
        qfuts = [pool.submit(quality_spec_task, cfg_path, sid, c) for sid in specs
                 for c in [benches[sid].reference, *[x for x in benches[sid].controls if x.error_class in ("N1", "N2")]]]
        done = 0
        for f in as_completed(futs):
            k = futs[f]
            results[k] = f.result()
            done += 1
            log(f"[cand {done}/{len(futs)}] {k}: {results[k]['verdict']['label']} ({results[k]['seconds']:.0f}s)")
        quality = [f.result() for f in qfuts]
    cand_seconds = time.perf_counter() - t1
    order = [R.key(sid, c.candidate_id) for sid in specs for c in benches[sid].all_specs]
    results = {k: results[k] for k in order}

    # -- Step 4: checks ----------------------------------------------------------------------------------------------
    run = R.Run(results, cands, mc.specs[specs[0]].eval.replicates, mc.specs[specs[0]].eval.budgets,
                mc.specs[specs[0]].probes.max_budget, {f: [s for s in ss if s in specs] for f, ss in mc.families.items()})
    fa_md, fa = R.false_alarms(run)
    for sid in specs:
        b = benches[sid]
        for c in [b.reference, *b.controls]:
            k = R.key(sid, c.candidate_id)
            v = results[k]["verdict"]
            checks.append((f"3. {k}: 0 oracle false alarms", v["n_separating"] == 0 and v["n_contract_fail"] == 0,
                           f"{v['n_separating']}/{v['n_instances']} separating, {v['n_unresolved']} unresolved"))
            s = fa[k]
            if s["class"] in R.STRICT_CONTROLS:
                checks.append((f"4. {k}: 0 strict false alarms (V0-V3, X, S, W)", s["strict_false_alarms"] == 0,
                               f"validators {s['validator_flags']}, probes {s['probe_flags']}"))
            elif s["class"] == "N3":
                checks.append((f"4. {k}: region-only flags expected (W), none on V0-V3", s["region_only"] > 0
                               and s["strict_false_alarms"] == 0,
                               f"region-only {s['region_only']} ({s['probe_sub']}), strict {s['strict_false_alarms']}"))
        eq = [m.candidate_id for m in b.mutants if results[R.key(sid, m.candidate_id)]["verdict"]["label"] != "faulty"]
        checks.append((f"5. {sid}: every mutant separated by the oracle pool", not eq,
                       f"{len(b.mutants) - len(eq)}/{len(b.mutants)} separated" + (f"; EQUIVALENT on pool: {', '.join(eq)}" if eq else "")))
        for g in b.guards:
            k = R.key(sid, g.candidate_id)
            exp = g.candidate_id in b.expected_equivalent
            ok = (results[k]["verdict"]["label"] == "equivalent_on_pool") == exp
            checks.append((f"5. guard {k} {'equivalent' if exp else 'separated'} as expected", ok,
                           f"{results[k]['verdict']['n_separating']}/{results[k]['verdict']['n_instances']} separating"))
    if "F2-a" in specs:
        v = results[R.key("F2-a", "D2_tight")]["verdict"]
        checks.append(("6. F2-a D2_tight (demand-tightened constant) is a real D2 error", v["label"] == "faulty",
                       f"{v['n_separating']}/{v['n_instances']} separating ({v['reasons']})"))
    misses = sum(r["reference_cache"]["misses"] for r in results.values())
    checks.append(("7. no reference re-solves in candidate runs (cache misses)", misses == 0,
                   f"misses={misses}, hits={sum(r['reference_cache']['hits'] for r in results.values())}"))

    # -- Step 5: JSONL --------------------------------------------------------------------------------------------------
    mc.output_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + mc.config_hash[:8]
    base = {"run_id": run_id, "config_hash": mc.config_hash}
    c0 = mc.specs[specs[0]]
    with mc.runs_file.open("w") as fh:
        def w(rec: dict[str, Any]) -> None:
            fh.write(json.dumps({**base, **rec}, default=str) + "\n")

        w({"record_type": "run", "timestamp": datetime.now(timezone.utc).isoformat(), "config": str(mc.path),
           "git": _git_commit(), "optval": __version__, "python": platform.python_version(), "solver": solver_version(),
           "solver_settings": c0.solver.to_dict(), "tolerances": c0.tolerances.__dict__,
           "probes": c0.probes.__dict__, "sandbox": sandbox, "jobs": jobs, "specs": specs, "precompute": pre})
        for sid in specs:
            for name, insts in spec_pools(cfg_path, sid).items():
                for inst in insts:
                    w({"record_type": "instance", "spec_id": sid, **inst.meta()})
        for k, res in results.items():
            c = cands[k]
            cm = {"spec_id": res["spec_id"], "candidate_id": c.candidate_id, "kind": c.kind, "error_class": c.error_class}
            w({"record_type": "oracle_verdict", **cm, **res["verdict"]})
            for r in res["oracle_records"]:
                w({"record_type": "solve", "purpose": "oracle", **cm, **r})
            for r in res["eval_records"]:
                w({"record_type": "solve", "purpose": "eval", **cm, **r})
            for r in res["validator_results"]:
                w({"record_type": "validator", **cm, **r})
            w({"record_type": "cost", **cm, "solver_calls": res["solver_calls"], "seconds": res["seconds"]})
        for q in quality:
            w({"record_type": "quality", **q})
        for name, ok, detail in checks:
            w({"record_type": "check", "check": name, "ok": ok, "detail": detail})

    # -- Markdown -------------------------------------------------------------------------------------------------------
    fams = [f for f in mc.families if any(s in specs for s in mc.families[f])]
    elapsed = time.perf_counter() - t_start
    n_ok = sum(1 for _, ok, _ in checks if ok)
    k2s = {f: R.k2(run, f) for f in fams}
    mas = {f: R.miss_attribution(run, f) for f in [*fams, None]}
    out = [
        f"# F1 + F2 mutant run `{run_id}`",
        "",
        f"Config `{_rel(mc.path, mc.root)}` (hash `{mc.config_hash}`), {solver_version()}, time limit "
        f"{c0.solver.time_limit_s}s, MIP gap {c0.solver.mip_rel_gap:g}; specs {', '.join(specs)}; budgets "
        f"{list(c0.eval.budgets)}, {c0.eval.replicates} replicates (V3 start profile rotated per replicate over each "
        f"spec's applicable P1-P7); probes X, S, W {'on' if with_probes else 'OFF'} at N <= {c0.probes.max_budget} "
        f"({c0.probes.witnesses} witnesses; only on value-passing instances: {c0.probes.only_on_value_pass}); "
        f"execution: {'sandbox subprocess' if sandbox else 'in-process'}, jobs={jobs}. "
        f"Wall time {elapsed:.0f}s (references and witnesses {pre_seconds:.0f}s, candidates {cand_seconds:.0f}s).",
        "",
        f"## Checks ({n_ok}/{len(checks)} pass)",
        "",
        "\n".join(f"- [{'x' if ok else ' '}] {name}: {detail}" for name, ok, detail in checks),
        "",
        "## Oracle separation (ground truth, decision equivalence, D-003)",
        "",
        R.oracle_summary(run, specs, benches),
        "",
        "Separation share = separating oracle instances / oracle pool size. Full per-candidate table at the end.",
        "",
    ]
    for f in [*fams, None]:
        name = f or "F1 + F2"
        out += [f"## Detection by class, {name} (mutant x replicate pairs flagged / pairs; value comparison)", "",
                R.detection_by_class(run, f), ""]
    for f in [*fams, None]:
        name = f or "F1 + F2"
        out += [f"## Probe increment by class, {name} (value comparison alone vs. with X, and with X, S, W; "
                "probes incremental, on value-passing instances only)", "",
                R.probe_increment_by_class(run, f), ""]
    out += [PROBE_NOTE, ""]
    out += ["## Detection by specification", "", R.detection_by_spec(run, specs), "",
            "V1 = one `nominal` instance per replicate; V2 = N random (R) eval instances; V3 = N targeted eval "
            "instances (round-robin over the spec's applicable P1-P7, rotated start); V2/V3 compare status, own "
            "objective (unit-normalized) and recomputed cost. +X / +XSW: flagged if the value comparison or the probe(s) "
            "flag any of the same N instances. Equivalent mutants are excluded from every rate.", "",
            "## False alarms: reference and negative controls", "", fa_md, "",
            "V0-V3 cells: replicates flagged / replicates. Probe cells: eval instances flagged / instances probed, "
            "i.e. value-passing instances (all of them for REF and N1-N5, which pass the value comparison) "
            "(first 10 of the R and V3 suites of each replicate; (uK) = K unresolved). Strict false alarms: any flag on "
            "REF, N1, N2, N4, N5. Region-only (D-003, RT-2): probe flags on N3, which is decision-equivalent but has a "
            "smaller feasible region by design; neither detections nor false alarms. Sub-checks in parentheses.", ""]
    for f in [*fams, None]:
        name = f or "F1 + F2"
        out += [f"## Miss attribution, {name} (faulty mutants, eval probe instances; probe columns incremental, "
                "value-passing instances only)", "", mas[f][0], ""]
    for f in [*fams, None]:
        out += [f"Replicate level, {f or 'F1 + F2'}:", "", R.replicate_misses(run, f), ""]
    out += ["*exposed_value_blind*: the value comparison passes on the instance but X, S or W flags it; "
            "*masked_by_instance*: no probe flags it either (an upper bound, W is a sample). Value-flagged instances "
            "are not probed (`only_on_value_pass`).", "",
            "## Early K2 signal (D-001)", ""]
    out += [f"- {f}: {k2s[f][0]}" for f in fams]
    out += ["", "## Formulation quality on the oracle pool (not errors; REF, N1, N2)", "", R.quality(quality), "",
            "## Runtime per check", "", R.runtime(run), "",
            "Probe rows (X@R, S@T, ...) count candidate-side solves per check, on value-passing instances only "
            "(incremental cost; instances flagged by the value comparison are not probed). Reference-side solves for witnesses and "
            "polished optima are cached and done once per instance in step 2.", "",
            "## Oracle verdicts, all candidates", "", R.oracle_full(run, order), "",
            f"Raw records: `{_rel(mc.runs_file, mc.root)}` (gitignored). Summary: `{_rel(mc.summary_md, mc.root)}`, "
            f"`{_rel(mc.summary_json, mc.root)}`."]
    text = "\n".join(out)
    print(text)

    # -- Compact JSON summary ------------------------------------------------------------------------------------------
    cols = sorted({(v, n) for (_, v, n) in run.flags})
    summary = {
        "run_id": run_id, "config": _rel(mc.path, mc.root), "config_hash": mc.config_hash, "git": _git_commit(),
        "optval": __version__, "solver": solver_version(), "solver_settings": c0.solver.to_dict(),
        "tolerances": c0.tolerances.__dict__, "probes": c0.probes.__dict__, "sandbox": sandbox, "jobs": jobs,
        "budgets": list(c0.eval.budgets), "replicates": c0.eval.replicates, "specs": specs, "pools": pool_sizes,
        "checks": [{"check": n, "ok": ok, "detail": d} for n, ok, d in checks],
        "oracle": {k: {kk: vv for kk, vv in r["verdict"].items()} for k, r in results.items()},
        "detection": {k: {f"{v}@{n}": {"flagged": sum(run.flags.get((k, v, n), [])),
                                       "n": len(run.flags.get((k, v, n), [])),
                                       "unresolved": run.unres.get((k, v, n), 0)}
                          for v, n in cols if (k, v, n) in run.flags} for k in results},
        "probe_scope": "incremental: X, S, W run only on instances where the value comparison passes "
                       "(probes.only_on_value_pass); +X/+XSW = value comparison OR probe",
        "false_alarms": fa, "miss_attribution": {f or "all": mas[f][1] for f in mas},
        "k2_early": {f: k2s[f][1] for f in fams}, "quality": quality, "precompute": pre,
        "cost": {k: {"solver_calls": r["solver_calls"], "seconds": round(r["seconds"], 1)} for k, r in results.items()},
        "wall_time_s": round(elapsed, 1),
    }
    mc.summary_md.write_text(text + "\n")
    mc.summary_json.write_text(json.dumps(summary, indent=1, default=str) + "\n")
    return 0 if all(ok for _, ok, _ in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
