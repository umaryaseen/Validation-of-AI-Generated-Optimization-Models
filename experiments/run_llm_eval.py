"""Generate and evaluate the pilot or full LLM population from a versioned config."""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import yaml

from optval.config import load_multi_config, project_root
from optval.llm.evaluation import evaluate_llm_candidate, preflight_cache, prepare_oracle_extension
from optval.llm.generators import CandidateGenerator, GenerationConfig, generate_candidate_set
from optval.llm.prompts import SUPPORTED_PROMPT_VERSIONS
from optval.llm.reporting import build_summary, write_labeling_sheet, write_summary
from optval.solver import solver_version


EVALUATION_VERSION = "v2"
PILOT_SPLITS = ("pilot", "pilot_v2")


@dataclass(frozen=True)
class RunConfig:
    root: Path
    path: Path
    config_hash: str
    split: str
    prompt_version: str
    samples: int
    specs: list[str]
    reference_config: Path
    generators: list[GenerationConfig]
    candidate_dir: Path
    output_dir: Path
    jobs: int
    critic_projection: dict[str, Any]

    @property
    def planned_candidates(self) -> int:
        return len(self.specs) * len(self.generators) * self.samples


def load_config(path: str | Path) -> RunConfig:
    root = project_root()
    path = root / path
    contents = path.read_bytes()
    raw = yaml.safe_load(contents)
    if raw["split"] not in (*PILOT_SPLITS, "full"):
        raise ValueError("split must be pilot, pilot_v2 or full")
    prompt_version = raw["prompt_version"]
    if prompt_version not in SUPPORTED_PROMPT_VERSIONS:
        raise ValueError(f"prompt_version must be one of {', '.join(SUPPORTED_PROMPT_VERSIONS)}")
    specs = list(raw["specs"])
    generators = [GenerationConfig(prompt_version=prompt_version, **item) for item in raw["generators"]]
    if not specs or len(set(specs)) != len(specs):
        raise ValueError("specs must be nonempty and unique")
    if sorted(g.provider for g in generators) != ["anthropic", "gemini"]:
        raise ValueError("generators must contain one entry per provider")
    samples, jobs = raw["samples_per_spec"], raw["jobs"]
    if type(samples) is not int or type(jobs) is not int or min(samples, jobs) < 1:
        raise ValueError("samples_per_spec and jobs must be positive integers")
    return RunConfig(
        root=root, path=path, config_hash=hashlib.sha256(contents).hexdigest(),
        split=raw["split"], prompt_version=prompt_version, samples=samples, specs=specs,
        reference_config=root / raw["reference_config"], generators=generators,
        candidate_dir=root / raw["candidate_dir"], output_dir=root / raw["output_dir"],
        jobs=jobs, critic_projection=dict(raw["critic_projection"]),
    )


def _progress(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _relative(path: Path, root: Path) -> str:
    return str(path.relative_to(root)) if path.is_relative_to(root) else str(path)


def _generate(config: RunConfig, *, resume: bool) -> list[dict]:
    calls = []
    for settings in config.generators:
        _progress(f"[generation] {settings.model_id}")
        batch = generate_candidate_set(
            CandidateGenerator(settings), specs=config.specs, samples_per_spec=config.samples,
            split=config.split, output_root=config.candidate_dir, resume=resume,
        )
        for item in batch:
            calls.append({
                "provider": settings.provider, "model_id": settings.model_id,
                **{name: value for name, value in item.items() if name not in ("raw_response", "source", "prompt")},
            })
        cached = sum(bool(item.get("cache_hit")) for item in batch)
        errors = sum(bool(item.get("error")) for item in batch)
        _progress(f"[generation] {settings.model_id} finished {len(batch)} slots ({cached} cached, {errors} errors)")
    return calls


def _evaluate(config: RunConfig, calls: list[dict], cached: dict[str, dict]) -> list[dict]:
    candidates = []
    tasks = []
    for call in calls:
        path = Path(call["candidate_path"])
        spec_id, model = call["spec"], call["model_id"]
        candidate_id = f"{config.split}/{call['provider']}/{spec_id}/{path.stem}"
        record = {
            "candidate_id": candidate_id, "spec_id": spec_id, "generator": model,
            "provider": call["provider"], "sample": call["sample"],
            "candidate_path": _relative(path, config.root),
            "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None,
            "prompt_hash": call.get("prompt_hash"),
        }
        previous = cached.get(candidate_id)
        if call.get("error") or not path.is_file() or path.stat().st_size == 0:
            record.update(v0_status="generation_fail" if call.get("error") else "syntax_extraction_fail",
                          oracle_label="not_evaluated", validator_results=[],
                          generation_error=call.get("error"), generation_error_status=call.get("error_status"))
        elif previous and all(previous.get(field) == record[field]
                              for field in ("source_sha256", "prompt_hash", "generator")):
            record = previous | record | {"evaluation_cache_hit": True}
        else:
            tasks.append((len(candidates), spec_id, path, candidate_id, model))
        candidates.append(record)

    reused = sum(bool(record.get("evaluation_cache_hit")) for record in candidates)
    if reused:
        _progress(f"[evaluation] Reused {reused} completed evaluations")
    if tasks:
        with ProcessPoolExecutor(max_workers=min(config.jobs, len(tasks)),
                                 mp_context=multiprocessing.get_context("spawn")) as workers:
            pending = {
                workers.submit(evaluate_llm_candidate, str(config.reference_config), sid, path, cid, model): index
                for index, sid, path, cid, model in tasks
            }
            for done, future in enumerate(as_completed(pending), 1):
                result = future.result()
                index = pending[future]
                candidates[index] = result | candidates[index]
                _progress(f"[evaluation {done}/{len(tasks)}] {result['candidate_id']} "
                          f"{result['v0_status']} / {result['oracle_label']}")
    return candidates


_DETAIL_RECORDS = {"oracle_records": "oracle", "eval_records": "comparison", "ref_free_eval": "reference_free"}


def _write_replay(path: Path, metadata: dict, calls: list[dict], candidates: list[dict]) -> None:
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, suffix=".jsonl", delete=False) as handle:
            temporary = Path(handle.name)

            def write(record_type: str, record: dict) -> None:
                handle.write(json.dumps({**record, "record_type": record_type, "run_id": metadata["run_id"]},
                                        allow_nan=False, separators=(",", ":")) + "\n")

            write("run", metadata)
            for call in calls:
                write("generation", call)
            for candidate in candidates:
                write("candidate", {k: v for k, v in candidate.items() if k not in _DETAIL_RECORDS})
                for key, record_type in _DETAIL_RECORDS.items():
                    for row in candidate.get(key, ()):
                        write(record_type, {**row, "candidate_id": candidate["candidate_id"],
                                            "spec_id": candidate["spec_id"]})
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _read_replay(path: Path, config: RunConfig, *, include_details: bool = False) -> tuple[dict, list[dict], list[dict]]:
    with path.open(encoding="utf-8") as handle:
        header = json.loads(handle.readline())
        if header.pop("record_type") != "run" or header["config_hash"] != config.config_hash:
            raise ValueError("replay must use the original LLM config")
        calls, candidates = [], []
        details = {value: key for key, value in _DETAIL_RECORDS.items()}
        by_candidate = {}
        for line in handle:
            row = json.loads(line)
            record_type = row.pop("record_type")
            row.pop("run_id")
            if record_type == "generation":
                calls.append(row)
            elif record_type == "candidate":
                candidates.append(row)
                by_candidate[row["candidate_id"]] = row
            elif include_details and record_type in details:
                candidate = by_candidate[row.pop("candidate_id")]
                row.pop("spec_id")
                candidate.setdefault(details[record_type], []).append(row)
    return header, calls, candidates


def _resume_evaluation(config: RunConfig, reference_hash: str, oracle_sizes: dict[str, int]) -> tuple[dict, dict]:
    path = config.output_dir / "runs.jsonl"
    if not path.is_file():
        return {}, {}
    try:
        header, _, candidates = _read_replay(path, config, include_details=True)
    except (ValueError, KeyError):
        return {}, {}
    if (header["reference_config_hash"] != reference_hash or header["solver"] != solver_version()
            or header.get("evaluation_version", "v1") != EVALUATION_VERSION):
        return {}, {}
    completed = {}
    for candidate in candidates:
        if candidate["v0_status"] == "generation_fail":
            continue
        if candidate["v0_status"] == "pass" and (
            len(candidate.get("oracle_records", ())) != oracle_sizes[candidate["spec_id"]]
            or not candidate.get("eval_records")
            or not candidate.get("ref_free_eval")
        ):
            continue
        for validator in candidate["validator_results"]:
            if validator["validator"].startswith("V2+"):
                validator["profile"] = "R"
            elif validator["validator"].startswith("V3+"):
                validator["profile"] = "T"
        completed[candidate["candidate_id"]] = candidate
    return header, completed


def _run(config: RunConfig, *, resume: bool, started: float) -> tuple[dict, list[dict], list[dict]]:
    g2 = load_multi_config(config.reference_config)
    if not set(config.specs) <= g2.specs.keys():
        raise ValueError("all requested specifications must be in the G2 config")
    _progress("[preflight] Checking the G2 reference and witness cache")
    preflight = preflight_cache(config.reference_config, config.specs, min_oracle_instances=0)
    if not preflight["ready"]:
        missing = ", ".join(f"{sid} ({entry['missing_entries']} missing)"
                            for sid, entry in preflight["specs"].items() if entry["missing_entries"])
        raise ValueError(f"G2 cache incomplete: {missing}. Expected {g2.reference_cache_file}")
    extension = prepare_oracle_extension(config.reference_config, config.specs)
    appended = sum(item["new_reference_solves"] for item in extension["specs"].values())
    if appended:
        _progress(f"[preflight] Cached {appended} optima for new oracle instances")
    preflight = preflight_cache(config.reference_config, config.specs)
    if not preflight["ready"]:
        raise ValueError("extended oracle reference cache incomplete")
    stamp = datetime.now(timezone.utc)
    oracle_sizes = {spec: r["oracle_instances"] for spec, r in preflight["specs"].items()}
    previous, cached = _resume_evaluation(config, g2.config_hash, oracle_sizes) if resume else ({}, {})
    calls = _generate(config, resume=resume)
    candidates = _evaluate(config, calls, cached)
    for call in calls:
        call["candidate_path"] = _relative(Path(call["candidate_path"]), config.root)
    first = g2.specs[config.specs[0]]
    metadata = {
        "run_id": f"{stamp:%Y%m%dT%H%M%SZ}-{config.config_hash[:8]}",
        "timestamp_utc": stamp.isoformat(), "config_hash": config.config_hash,
        "config": _relative(config.path, config.root), "split": config.split,
        "reference_config": _relative(config.reference_config, config.root),
        "reference_config_hash": g2.config_hash,
        "reference_cache": _relative(g2.reference_cache_file, config.root),
        "reference_entries_checked": sum(r["required_entries"] for r in preflight["specs"].values()),
        "oracle_pool_sizes": oracle_sizes, "evaluation_version": EVALUATION_VERSION,
        "oracle_extension_reference_solves": appended,
        "prompt_version": config.prompt_version, "solver": solver_version(),
        "solver_settings": first.solver.to_dict(), "tolerances": asdict(first.tolerances),
        "sandbox": asdict(first.sandbox), "replicates": first.eval.replicates,
        "budgets": list(first.eval.budgets), "probe_max_budget": first.probes.max_budget,
        "specs": config.specs, "planned_candidates": config.planned_candidates,
        "critic_projection": config.critic_projection, "wall_time_s": time.perf_counter() - started,
    }
    if any(candidate.get("evaluation_cache_hit") for candidate in candidates):
        metadata["resumed_from"] = {"run_id": previous["run_id"], "wall_time_s": previous["wall_time_s"]}
    config.output_dir.mkdir(parents=True, exist_ok=True)
    _write_replay(config.output_dir / "runs.jsonl", metadata, calls, candidates)
    return metadata, calls, candidates


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true", help="reuse generated sources and their manifest records")
    mode.add_argument("--replay", action="store_true", help="regenerate summaries from the local run JSONL")
    args = parser.parse_args(argv)
    started = time.perf_counter()
    try:
        config = load_config(args.config)
        if args.replay:
            metadata, calls, candidates = _read_replay(config.output_dir / "runs.jsonl", config)
        else:
            metadata, calls, candidates = _run(config, resume=args.resume, started=started)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    except KeyboardInterrupt:
        _progress("Pilot interrupted. Use --resume to reuse completed samples.")
        return 130
    compact = [{k: v for k, v in candidate.items() if k not in _DETAIL_RECORDS} for candidate in candidates]
    summary = build_summary(compact, calls, mode=config.split, wall_time_s=metadata["wall_time_s"],
                            critic_batch_calls=metadata["critic_projection"]["calls"],
                            metadata=metadata, critic_projection=metadata["critic_projection"])
    markdown, _ = write_summary(config.output_dir, summary)
    if config.split in PILOT_SPLITS:
        write_labeling_sheet(config.output_dir / "labeling_sheet.csv", compact)
    print(markdown.read_text(encoding="utf-8"), end="")
    return int(any(candidate["v0_status"] == "generation_fail" for candidate in candidates))


if __name__ == "__main__":
    raise SystemExit(main())
