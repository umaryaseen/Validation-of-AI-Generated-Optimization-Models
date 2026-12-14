"""Run V4 and V5 on the eight-specification Gate G2 benchmark."""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

from optval.config import MultiConfig, load_multi_config
from optval.experiment import Suite, load_benchmark, load_family, make_pools, make_suites
from optval.pools import check_disjoint
from optval.ref_free_experiment import evaluate_candidate
from optval.report_mutants import key
from optval.report_ref_free import aggregate, render
from optval.solver import solver_version
from optval.types import CandidateSpec, CheckStatus, Instance
from optval.validators.v4_metamorphic import CAPACITY_SCALE, COST_INCREASE, COST_SCALE


_CONFIG: MultiConfig
_SUITES: dict[str, list[Suite]]


def _init(config: MultiConfig, suites: dict[str, list[Suite]]) -> None:
    global _CONFIG, _SUITES
    _CONFIG, _SUITES = config, suites


def _evaluate(sid: str, candidate: CandidateSpec) -> dict:
    return evaluate_candidate(_CONFIG.specs[sid], _SUITES[sid], candidate, _CONFIG.sandbox)


def _problem(row: dict, method: str) -> str:
    report = row[method]
    finding = CheckStatus.FLAG.value if report["status"] == CheckStatus.FLAG.value else CheckStatus.CONTRACT_FAIL.value
    if method == "V4":
        details = [f"{c['relation']} {c['detail']}" for c in report["checks"] if c["status"] == finding]
    else:
        details = [f"{issue['component']} {issue['detail']}" for issue in report["issues"]] or [report["detail"]]
    return f"{row['spec_id']}/{row['candidate_id']} {method} {row['instance_id']} {' / '.join(details[:3])}"


def _pools(config: MultiConfig) -> tuple[dict[str, list[Suite]], dict[str, list[Instance]]]:
    suites, selected = {}, {}
    for sid, spec_cfg in config.specs.items():
        pools = make_pools(spec_cfg)
        check_disjoint(pools)
        family = load_family(spec_cfg)
        if family.validate_data is not None:
            for instance in pools["eval"]:
                family.validate_data(instance.data)
        suites[sid] = make_suites(spec_cfg, pools["eval"])
        selected[sid] = list({i.hash: i for s in suites[sid] for i in [*s.random, *s.targeted]}.values())
    return suites, selected


def _write_summary(path: Path, text: str) -> None:
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as out:
        out.write(text)
    Path(out.name).replace(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    args = parser.parse_args(argv)
    start = time.perf_counter()
    config = load_multi_config(args.config)
    if config.ground_truth_summary is None:
        parser.error("ground_truth_summary must point to the Gate G2 summary")
    oracle_bytes = config.ground_truth_summary.read_bytes()
    oracle = json.loads(oracle_bytes)
    ground_truth = oracle["oracle"]
    tasks = []
    for sid, spec_cfg in config.specs.items():
        bench = load_benchmark(spec_cfg.mutants_file, sid)
        tasks.extend((sid, c) for c in (bench.reference, *bench.controls, *bench.mutants))
    for sid, cand in tasks:
        if key(sid, cand.candidate_id) not in ground_truth:
            parser.error(f"missing G2 oracle result for {sid}/{cand.candidate_id}")

    suites, selected = _pools(config)
    specs = list(config.specs)
    cfg = config.specs[specs[0]]
    config.output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc)
    run_id = timestamp.strftime("%Y%m%dT%H%M%SZ") + "-" + config.config_hash[:8]
    metadata = {
        "run_id": run_id, "config_hash": config.config_hash,
        "config": str(config.path.relative_to(config.root)) if config.path.is_relative_to(config.root) else args.config,
        "ground_truth_run": oracle["run_id"], "ground_truth_sha256": hashlib.sha256(oracle_bytes).hexdigest(),
        "solver": solver_version(), "solver_settings": cfg.solver.to_dict(), "tolerances": asdict(cfg.tolerances),
        "sandbox": asdict(cfg.sandbox) if config.sandbox else None, "jobs": config.jobs,
        "timestamp_utc": timestamp.isoformat(), "specs": specs, "budgets": list(cfg.eval.budgets),
        "replicates": cfg.eval.replicates, "metamorphic": {
            "cost_scale": COST_SCALE, "capacity_scale": CAPACITY_SCALE, "cost_increase": COST_INCREASE,
        },
    }
    results: dict[str, dict] = {}
    control_issues: list[str] = []
    relation_counts: dict[str, Counter] = defaultdict(Counter)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=config.output_dir, suffix=".jsonl", delete=False) as raw:
        def write(row: dict) -> None:
            raw.write(json.dumps({"run_id": run_id, "config_hash": config.config_hash, **row},
                                 separators=(",", ":"), allow_nan=False) + "\n")

        write({"record_type": "run", **metadata})
        for sid, instances in selected.items():
            for instance in instances:
                write({"record_type": "instance", "spec_id": sid, **instance.meta(), "data": instance.data})
        with ProcessPoolExecutor(max_workers=config.jobs, mp_context=mp.get_context("spawn"),
                                 initializer=_init, initargs=(config, suites)) as pool:
            futures = {pool.submit(_evaluate, sid, cand): (sid, cand) for sid, cand in tasks}
            for done, future in enumerate(as_completed(futures), 1):
                sid, cand = futures.pop(future)
                cid = key(sid, cand.candidate_id)
                result = future.result()
                label = ground_truth[cid]["label"]
                entry = {"spec_id": sid, "candidate_id": cand.candidate_id, "kind": cand.kind,
                         "error_class": cand.error_class, "label": label, "unit_factor": cand.unit_factor}
                write({"record_type": "candidate", **entry})
                for row in result.pop("eval"):
                    write(row)
                    for check in row["V4"]["checks"]:
                        relation_counts[check["relation"]][check["status"]] += 1
                    if cand.kind in ("reference", "control"):
                        for method in ("V4", "V5"):
                            if row[method]["status"] in (CheckStatus.FLAG.value, CheckStatus.CONTRACT_FAIL.value):
                                control_issues.append(_problem(row, method))
                for row in result["suites"]:
                    write({"record_type": "suite", **entry, **row})
                results[cid] = {**entry, **result}
                print(f"[{done}/{len(tasks)}] {cid} ({result['cost']['worker_s']:.1f} s)", file=sys.stderr, flush=True)
    Path(raw.name).replace(config.runs_file)

    n_faulty = sum(r["kind"] == "mutant" and r["label"] == "faulty" for r in results.values())
    controls = {cid: entry for cid, entry in sorted(results.items()) if entry["kind"] in ("control", "reference")}
    checks = {
        "8 specifications and 106 G2-confirmed faulty mutants": len(specs) == 8 and n_faulty == 106,
        "All 41 reference and control models have G2 decision-equivalence labels":
            len(controls) == 41 and all(r["label"] == "equivalent_on_pool" for r in controls.values()),
        "Zero V4 and V5 false alarms or contract failures on REF and N1–N5": not control_issues,
    }
    summary = {
        **metadata, "mutants": n_faulty, "controls": len(controls), "checks": checks,
        "metrics": aggregate(results, specs, cfg.eval.budgets), "relation_counts": dict(sorted(relation_counts.items())),
        "control_issues": sorted(control_issues),
        "candidates": dict(sorted(results.items())), "wall_time_s": time.perf_counter() - start,
    }
    markdown = render(summary)
    _write_summary(config.summary_json, json.dumps(summary, indent=2, allow_nan=False) + "\n")
    _write_summary(config.summary_md, markdown)
    print(markdown, end="")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
