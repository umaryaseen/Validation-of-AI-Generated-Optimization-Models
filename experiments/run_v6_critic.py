"""Submit, collect or replay the protocol-v1 critic. Smoke uses separate artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Iterator

import fcntl
import yaml

from optval.config import project_root
from optval.llm.critic_reporting import TOKEN_FIELDS, render, summarize
from optval.validators.v6_critic import MODEL_ID as MODEL
from optval.validators.v6_critic import VOTES_PER_CANDIDATE, build_batch_requests, load_candidate_cohort, make_custom_id


PROTOCOL = "protocol-v1"
COHORT_SIZES = {"mutant": 106, "control": 41, "llm": 113}


@dataclass(frozen=True)
class Config:
    root: Path
    directory: Path
    scope: str
    config_hash: str
    poll_interval_s: float
    request_timeout_s: float
    prices: dict[str, float]
    batch_multiplier: float


def load_config(path: str, scope: str) -> Config:
    root = project_root()
    contents = (root / path).read_bytes()
    settings = yaml.safe_load(contents)
    if settings["model"] != MODEL or settings["protocol"] != PROTOCOL:
        raise ValueError(f"{PROTOCOL} requires {MODEL}")
    prices = settings["price_usd_per_million"]
    if set(prices) != set(TOKEN_FIELDS) or any(not math.isfinite(rate) or rate < 0 for rate in prices.values()):
        raise ValueError("Invalid USD per million token rates")
    interval, timeout = settings["poll_interval_s"], settings["request_timeout_s"]
    if not 0 < interval <= 60 or not 0 < timeout <= 60:
        raise ValueError("Poll interval and request timeout must be between 0 and 60 seconds")
    multiplier = settings["batch_price_multiplier"]
    if not 0 < multiplier <= 1:
        raise ValueError("Batch price multiplier must be greater than 0 and at most 1")
    directory = root / settings["output_dir"]
    return Config(root, directory / "smoke" if scope == "smoke" else directory, scope,
                  hashlib.sha256(contents).hexdigest(), interval, timeout, prices, multiplier)


def _json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


@contextmanager
def _atomic_file(path: Path) -> Iterator[Any]:
    temp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temp = Path(handle.name)
            yield handle
        temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    with _atomic_file(path) as handle:
        json.dump(payload, handle, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        handle.write("\n")


@contextmanager
def _lock(directory: Path) -> Iterator[None]:
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".batch.lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def _state(config: Config) -> dict[str, Any]:
    path = config.directory / "batch_state.json"
    if not path.is_file():
        return {}
    state = json.loads(path.read_text(encoding="utf-8"))
    if state["config_hash"] != config.config_hash or state["scope"] != config.scope:
        raise ValueError("Resume with the original V6 config and scope")
    return state


def _save_state(config: Config, state: dict[str, Any]) -> None:
    _write_json(config.directory / "batch_state.json", state)


def prepare(config: Config) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    cohort = sorted(load_candidate_cohort(config.root), key=lambda row: (row.cohort, row.candidate_id))
    for group, expected in COHORT_SIZES.items():
        if sum(row.cohort == group for row in cohort) != expected:
            raise ValueError(f"V6 requires {expected} models in the {group} cohort")
    llm_counts = {label: sum(row.cohort == "llm" and row.label == label for row in cohort)
                  for label in ("oracle_faulty", "oracle_equivalent")}
    if llm_counts != {"oracle_faulty": 12, "oracle_equivalent": 101} or len(cohort) != 260:
        raise ValueError(f"Unexpected V6 cohort composition: {llm_counts}")
    if config.scope == "smoke":
        selectors = (("mutant", None), ("control", "REF"), ("control", "N2"),
                     ("llm", "oracle_faulty"), ("llm", "oracle_equivalent"))
        cohort = [next(row for row in cohort if row.cohort == group and (label is None or row.label == label))
                  for group, label in selectors]

    requests = build_batch_requests(cohort)
    models = [{
        "candidate_id": row.candidate_id, "spec_id": row.spec_id, "cohort": row.cohort, "label": row.label,
        "vote_ids": [make_custom_id(row.candidate_id, index) for index in range(VOTES_PER_CANDIDATE)],
    } for row in cohort]
    manifest_ids = [custom_id for model in models for custom_id in model["vote_ids"]]
    if len(set(manifest_ids)) != len(requests) or set(manifest_ids) != {row["custom_id"] for row in requests}:
        raise ValueError("V6 request IDs do not match the manifest")
    manifest = {
        "protocol": PROTOCOL, "scope": config.scope, "model": MODEL, "config_hash": config.config_hash,
        "request_hash": hashlib.sha256(_json(requests).encode()).hexdigest(),
        "price_usd_per_million": config.prices, "batch_price_multiplier": config.batch_multiplier,
        "models": models,
    }
    return manifest, requests


def _client(config: Config) -> Any:
    from anthropic import Anthropic

    # A connection loss during create has an ambiguous outcome. Record it for
    # recovery by batch ID and avoid automatically issuing another create.
    return Anthropic(max_retries=0, timeout=config.request_timeout_s)


def _prime(client: Any, params: dict[str, Any]) -> dict[str, Any]:
    started = time.monotonic()
    result = client.messages.create(**{
        **params, "max_tokens": 1, "messages": [{"role": "user", "content": "warmup"}],
    })
    return {"message": result.model_dump(mode="json"), "latency_s": time.monotonic() - started}


def submit(config: Config, *, prime: bool = False, client: Any = None) -> str:
    with _lock(config.directory):
        state = _state(config)
        if state.get("batch_id"):
            return state["batch_id"]
        if state.get("status") == "submitting":
            raise ValueError("A previous create had an unknown outcome. Use poll --batch-id with the "
                             "verified Anthropic batch ID")
        manifest, requests = prepare(config)
        if state and state["request_hash"] != manifest["request_hash"]:
            raise ValueError("The V6 inputs changed after this batch was prepared")
        _write_json(config.directory / "id_manifest.json", manifest)
        with _atomic_file(config.directory / "requests.jsonl") as handle:
            for request in requests:
                handle.write(_json(request) + "\n")
        if client is None:
            client = _client(config)
        state = {
            "scope": config.scope, "config_hash": config.config_hash, "request_hash": manifest["request_hash"],
            "status": "prepared", "priming": state.get("priming"),
        }
        _save_state(config, state)
        if prime and state["priming"] is None:
            state["priming"] = _prime(client, requests[0]["params"])
            _save_state(config, state)
        state["status"] = "submitting"
        _save_state(config, state)
        try:
            result = client.messages.batches.create(requests=requests)
        except Exception as exc:
            if getattr(exc, "status_code", None) in {400, 401, 403, 404, 413, 422, 429}:
                state["status"] = "prepared"
                _save_state(config, state)
            raise
        state.update(batch_id=result.id, status=result.processing_status)
        _save_state(config, state)
    print(f"Submitted {len(requests)} V6 votes for {len(manifest['models'])} {config.scope} models.", flush=True)
    return result.id


def poll(config: Config, *, batch_id: str | None = None, client: Any = None) -> bool:
    with _lock(config.directory):
        state = _state(config)
        if not state or state["status"] == "prepared":
            raise ValueError(f"No {config.scope} V6 batch has been submitted")
        if state.get("batch_id") and batch_id and state["batch_id"] != batch_id:
            raise ValueError("The supplied batch ID differs from the saved ID")
        known_id = state.get("batch_id") or batch_id
        if not known_id:
            raise ValueError("Use poll --batch-id with the verified Anthropic batch ID to recover this submission")
        if (config.directory / "raw.jsonl").is_file():
            return True
        manifest = json.loads((config.directory / "id_manifest.json").read_text(encoding="utf-8"))
        if manifest["request_hash"] != state["request_hash"]:
            raise ValueError("V6 state and ID manifest describe different requests")
        if client is None:
            client = _client(config)
        batch = client.messages.batches.retrieve(known_id).model_dump(mode="json")
        counts = batch["request_counts"]
        expected = VOTES_PER_CANDIDATE * len(manifest["models"])
        if sum(counts.values()) != expected:
            raise ValueError("Provider batch request count differs from the local ID manifest")
        print(f"V6 {config.scope} batch {batch['processing_status']} • {counts}", flush=True)
        if batch["processing_status"] != "ended":
            return False
        allowed = {custom_id for model in manifest["models"] for custom_id in model["vote_ids"]}
        seen: set[str] = set()
        header = {"manifest": manifest, "batch": batch, "priming": state.get("priming")}
        with _atomic_file(config.directory / "raw.jsonl") as handle:
            handle.write(_json(header) + "\n")
            for result in client.messages.batches.results(known_id):
                record = result.model_dump(mode="json")
                custom_id = record["custom_id"]
                if custom_id not in allowed or custom_id in seen:
                    raise ValueError("Provider results have an unknown or duplicate V6 custom ID")
                seen.add(custom_id)
                handle.write(_json(record) + "\n")
        state.update(batch_id=known_id, status="downloaded")
        _save_state(config, state)
        return True


def replay(config: Config) -> dict[str, Any]:
    with _lock(config.directory):
        path = config.directory / "raw.jsonl"
        if not path.is_file():
            raise ValueError(f"No raw V6 {config.scope} results to summarize")
        with path.open(encoding="utf-8") as handle:
            header = json.loads(handle.readline())
            if header["manifest"]["scope"] != config.scope or header["manifest"]["protocol"] != PROTOCOL:
                raise ValueError("V6 raw archive scope or protocol mismatch")
            summary = summarize(header, [json.loads(line) for line in handle if line.strip()])
        _write_json(config.directory / "summary.json", summary)
        with _atomic_file(config.directory / "summary.md") as handle:
            handle.write(render(summary))
    costs = summary["accounting"]
    print(f"V6 {config.scope} • {summary['vote_status_counts']} • list-rate cost "
          f"${costs['total_cost_usd']:.8f} • {costs['batch_latency_s']:.3f} s batch latency", flush=True)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/v6_critic.yaml")
    parser.add_argument("--mode", required=True, choices=("smoke", "submit", "poll", "summarize"))
    parser.add_argument("--scope", default="full", choices=("full", "smoke"), help="Archive for poll or summarize")
    parser.add_argument("--prime", action="store_true", help="Send one synchronous cache-priming request")
    parser.add_argument("--wait", action="store_true", help="Keep polling until the batch ends")
    parser.add_argument("--batch-id", help="Adopt a verified provider batch ID after an ambiguous create")
    parser.add_argument("--dry-run", action="store_true", help="Check request construction locally")
    args = parser.parse_args()
    if args.scope == "smoke" and args.mode == "submit":
        parser.error("Use --mode smoke to submit a smoke batch")
    if args.batch_id and args.mode != "poll":
        parser.error("--batch-id is only supported in poll mode")
    if (args.prime or args.dry_run) and args.mode not in ("submit", "smoke"):
        parser.error("--prime and --dry-run are only supported in submit or smoke mode")
    from anthropic import APIError, AnthropicError

    try:
        config = load_config(args.config, "smoke" if args.mode == "smoke" else args.scope)
        if args.dry_run:
            manifest, requests = prepare(config)
            print(f"Validated {len(requests)} V6 requests for {len(manifest['models'])} {config.scope} models locally.")
            return 0
        if args.mode in ("submit", "smoke"):
            batch_id = submit(config, prime=args.prime)
            print(f"V6 {config.scope} batch {batch_id}", flush=True)
        if args.mode == "smoke" or args.mode == "poll":
            while not poll(config, batch_id=args.batch_id):
                if args.mode == "poll" and not args.wait:
                    return 0
                time.sleep(config.poll_interval_s)
        if args.mode != "submit":
            summary = replay(config)
            if config.scope == "smoke" and summary["vote_status_counts"] != {"valid": 25}:
                print("V6 smoke requires 25 valid structured outputs. See its raw archive for individual slots.",
                      file=sys.stderr)
                return 1
    except APIError as exc:
        print(f"V6 provider error: {type(exc).__name__} (HTTP {getattr(exc, 'status_code', 'unavailable')}).",
              file=sys.stderr)
        return 1
    except (AnthropicError, OSError, ValueError) as exc:
        print(f"V6: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
