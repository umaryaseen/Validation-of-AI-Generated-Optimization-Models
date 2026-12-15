"""LLM candidate generation, response accounting, and resumable artifact storage."""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from optval.llm.prompts import PROMPT_VERSION, build_prompt, prompt_hash

DEFAULT_MODELS = {"anthropic": "claude-haiku-5-5", "gemini": "gemini-3.5-flash-lite"}
# Approximate USD per million tokens. Exposed as configuration because provider prices change.
DEFAULT_PRICES = {
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50},
    "claude-sonnet-5-5": {"input": 2.0, "output": 10.0},
    "gemini-3.5-flash-lite": {"input": 0.3, "output": 2.5},
    "gemini-3.8-flash": {"input": 0.75, "output": 3.75},
}


@dataclass(frozen=True)
class GenerationConfig:
    provider: str
    model: str | None = None
    temperature: float | None = 0.7
    prompt_version: str = PROMPT_VERSION
    min_delay_s: float = 4.5
    max_retries: int = 6
    backoff_initial_s: float = 1.0
    backoff_max_s: float = 60.0
    prices_per_million: dict[str, float] | None = None
    supports_temperature: bool | None = None
    request_timeout_s: float = 90.0

    @property
    def model_id(self) -> str:
        return self.model or DEFAULT_MODELS[self.provider]

    @property
    def applies_temperature(self) -> bool:
        if self.temperature is None:
            return False
        if self.supports_temperature is not None:
            return self.supports_temperature
        return self.provider != "anthropic"


@dataclass(frozen=True)
class GenerationResult:
    provider: str
    model_id: str
    requested_temperature: float | None
    applied_temperature: float | None
    prompt_version: str
    prompt_hash: str
    raw_response: str
    source: str | None
    input_tokens: int
    output_tokens: int
    thinking_tokens: int | None
    latency_s: float
    estimated_usd: float
    attempts: int
    vendor_model_version: str | None = None
    error: str | None = None
    error_status: int | None = None


def extract_python_source(response: str) -> str:
    """Extract a single Python module, removing a surrounding Markdown fence."""
    text = response.strip()
    fenced = re.fullmatch(r"```(?:python|py)?\s*\n?(.*?)\n?```", text, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        return fenced.group(1).strip() + "\n"
    # If prose surrounds a fence, use the first Python-labelled fence.
    fenced = re.search(r"```(?:python|py)\s*\n(.*?)\n```", text, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        return fenced.group(1).strip() + "\n"
    return text + ("\n" if text else "")


def _usage(response: Any, provider: str) -> tuple[int, int, int | None]:
    if provider == "anthropic":
        usage = getattr(response, "usage", None)
        return (int(getattr(usage, "input_tokens", 0) or 0),
                int(getattr(usage, "output_tokens", 0) or 0),
                (int(usage.thinking_tokens) if getattr(usage, "thinking_tokens", None) is not None else None))
    usage = getattr(response, "usage_metadata", None)
    if usage is None:  # compatibility with simple test doubles
        usage = getattr(response, "usage", None)
    return (int(getattr(usage, "prompt_token_count", 0) or 0),
            int(getattr(usage, "candidates_token_count", 0) or 0),
            (int(usage.thoughts_token_count) if getattr(usage, "thoughts_token_count", None) is not None else None))


def _response_text(response: Any, provider: str) -> str:
    if provider == "anthropic":
        return "\n".join(block.text for block in response.content if getattr(block, "type", None) == "text")
    return str(getattr(response, "text", "") or "")


def _error_status(exc: Exception) -> int | None:
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if isinstance(status, int):
        return status
    response = getattr(exc, "response", None)
    response_status = getattr(response, "status_code", None)
    return response_status if isinstance(response_status, int) else None


class CandidateGenerator:
    """Provider-neutral generation facade; SDK clients are initialized lazily."""

    def __init__(self, config: GenerationConfig, *, client: Any | None = None,
                 sleep: Callable[[float], None] = time.sleep):
        if config.provider not in DEFAULT_MODELS:
            raise ValueError(f"Unsupported provider {config.provider!r}")
        if config.min_delay_s < 0 or config.max_retries < 0:
            raise ValueError("delay and retry settings must be non-negative")
        if config.request_timeout_s <= 0:
            raise ValueError("request_timeout_s must be positive")
        if config.prompt_version not in {"v1", "v2"}:
            raise ValueError(f"Unsupported prompt version {config.prompt_version!r}")
        self.config = config
        self._client = client
        self._sleep = sleep
        self._last_request_at: float | None = None

    def _client_for_provider(self) -> Any:
        if self._client is not None:
            return self._client
        if self.config.provider == "anthropic":
            key = os.environ.get("ANTHROPIC_API_KEY")
            if not key:
                raise RuntimeError("ANTHROPIC_API_KEY is required")
            from anthropic import Anthropic
            self._client = Anthropic(api_key=key, max_retries=0, timeout=self.config.request_timeout_s)
        else:
            key = os.environ.get("GEMINI_API_KEY")
            if not key:
                raise RuntimeError("GEMINI_API_KEY is required")
            from google import genai
            from google.genai import types
            self._client = genai.Client(api_key=key, vertexai=False,
                                        http_options=types.HttpOptions(
                                            timeout=int(self.config.request_timeout_s * 1000),
                                            retry_options=types.HttpRetryOptions(attempts=1)))
        return self._client

    def _pace(self) -> None:
        if self.config.provider == "gemini" and self._last_request_at is not None:
            delay = self.config.min_delay_s - (time.monotonic() - self._last_request_at)
            if delay > 0:
                self._sleep(delay)

    def generate(self, spec_id: str) -> GenerationResult:
        prompt = build_prompt(spec_id, self.config.prompt_version)
        digest = prompt_hash(prompt)
        try:
            client = self._client_for_provider()
        except Exception as exc:
            return GenerationResult(self.config.provider, self.config.model_id, self.config.temperature,
                                    self.config.temperature if self.config.applies_temperature else None,
                                    self.config.prompt_version, digest, "", None, 0, 0, None, 0.0, 0.0, 0,
                                    error="MissingAPIKey" if "API_KEY" in str(exc) else type(exc).__name__,
                                    error_status=_error_status(exc))
        started = time.monotonic()
        last_error: Exception | None = None
        attempts = 0
        for attempt in range(self.config.max_retries + 1):
            attempts += 1
            self._pace()
            try:
                if self.config.provider == "anthropic":
                    request = {"model": self.config.model_id, "max_tokens": 8192,
                               "messages": [{"role": "user", "content": prompt}]}
                    if self.config.applies_temperature:
                        request["temperature"] = self.config.temperature
                    response = client.messages.create(**request)
                else:
                    response = client.models.generate_content(
                        model=self.config.model_id, contents=prompt,
                        config=({"temperature": self.config.temperature} if self.config.applies_temperature else {}),
                    )
                self._last_request_at = time.monotonic()
                raw = _response_text(response, self.config.provider)
                in_tokens, out_tokens, thinking_tokens = _usage(response, self.config.provider)
                prices = self.config.prices_per_million or DEFAULT_PRICES.get(self.config.model_id, {})
                applied_temperature = self.config.temperature if self.config.applies_temperature else None
                if self.config.provider == "gemini":
                    billable_output_tokens = out_tokens + (thinking_tokens or 0)
                else:
                    billable_output_tokens = out_tokens
                return GenerationResult(self.config.provider, self.config.model_id, self.config.temperature,
                                        applied_temperature, self.config.prompt_version, digest,
                                        raw, extract_python_source(raw), in_tokens, out_tokens, thinking_tokens,
                                        time.monotonic() - started,
                                        (in_tokens * prices.get("input", 0.0) +
                                         billable_output_tokens * prices.get("output", 0.0)) / 1_000_000,
                                        attempts,
                                        getattr(response, "model", None) or getattr(response, "model_version", None))
            except Exception as exc:
                last_error = exc
                # Retry throttling and transient provider failures. A 503 may
                # occur while the provider is serving other pilot requests.
                if _error_status(exc) not in {429, 502, 503, 504} or attempt >= self.config.max_retries:
                    break
                self._last_request_at = time.monotonic()
                self._sleep(min(self.config.backoff_initial_s * (2 ** attempt), self.config.backoff_max_s))
        # Do not include provider exception strings because they can contain request headers.
        return GenerationResult(self.config.provider, self.config.model_id, self.config.temperature,
                                self.config.temperature if self.config.applies_temperature else None,
                                self.config.prompt_version, digest,
                                "", None, 0, 0, None, time.monotonic() - started, 0.0, attempts,
                                error=type(last_error).__name__ if last_error else "GenerationError",
                                error_status=_error_status(last_error) if last_error else None)


def candidate_path(root: Path, split: str, generator: str, spec: str, sample: int) -> Path:
    if split not in {"pilot", "pilot_v2", "full"}:
        raise ValueError("split must be pilot, pilot_v2, or full")
    safe_generator = generator.replace("/", "_").replace(":", "_")
    return root / split / safe_generator / spec / f"sample_{sample:02d}.py"


def generate_candidate_set(generator: CandidateGenerator, *, specs: list[str], samples_per_spec: int,
                           split: str, output_root: Path,
                           manifest_path: Path | None = None, resume: bool = False) -> list[dict[str, Any]]:
    """Generate artifacts and append one JSONL record per attempt/result.

    Source files are atomically written. Existing non-empty files are skipped only with resume enabled.
    """
    if samples_per_spec < 1:
        raise ValueError("samples_per_spec must be positive")
    manifest = manifest_path or output_root / split / generator.config.provider / "manifest.jsonl"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    previous: dict[str, dict[str, Any]] = {}
    provider_blocked: tuple[int | None, str] | None = None
    if manifest.exists():
        with manifest.open(encoding="utf-8") as handle:
            for line in handle:
                try:
                    item = json.loads(line)
                    if "candidate_path" in item:
                        previous[item["candidate_path"]] = item
                except json.JSONDecodeError:
                    continue
    for spec in specs:
        for sample in range(1, samples_per_spec + 1):
            path = candidate_path(output_root, split, generator.config.provider, spec, sample)
            prompt = build_prompt(spec, generator.config.prompt_version)
            expected_metadata = {
                "provider": generator.config.provider,
                "model_id": generator.config.model_id,
                "requested_temperature": generator.config.temperature,
                "applied_temperature": (generator.config.temperature if generator.config.applies_temperature else None),
                "prompt_version": generator.config.prompt_version,
                "prompt_hash": prompt_hash(prompt),
            }
            previous_record = previous.get(str(path))
            if path.exists():
                if not resume:
                    raise FileExistsError(f"Candidate already exists: {path}. Use resume=True to skip it.")
                if previous_record is None:
                    raise ValueError(f"Candidate has no manifest identity and cannot be resumed safely: {path}")
                _verify_cache_identity(previous_record, expected_metadata, path)
                cached_source = previous_record.get("source")
                if cached_source is not None and path.read_text(encoding="utf-8") != cached_source:
                    raise ValueError(f"Candidate source differs from its manifest record: {path}")
                cached = dict(previous_record)
                cached.update({"split": split, "spec": spec, "sample": sample,
                               "candidate_path": str(path), "cache_hit": True})
                records.append(cached)
                continue
            # A crash after manifest append but before candidate replacement is recovered without another API call.
            if resume and previous_record is not None and previous_record.get("error") is None \
                    and previous_record.get("source") is not None:
                _verify_cache_identity(previous_record, expected_metadata, path)
                path.parent.mkdir(parents=True, exist_ok=True)
                _write_source_atomically(path, previous_record["source"])
                recovered = dict(previous_record)
                recovered.update({"split": split, "spec": spec, "sample": sample,
                                  "candidate_path": str(path), "cache_hit": True, "recovered_source": True})
                records.append(recovered)
                continue
            timestamp = datetime.now(timezone.utc).isoformat()
            if provider_blocked is not None:
                blocked_status, blocked_error = provider_blocked
                prompt = build_prompt(spec, generator.config.prompt_version)
                result = GenerationResult(generator.config.provider, generator.config.model_id,
                                          generator.config.temperature,
                                          generator.config.temperature if generator.config.applies_temperature else None,
                                          generator.config.prompt_version, prompt_hash(prompt), "", None, 0, 0, None, 0.0, 0.0, 0,
                                          error=f"ProviderBlocked:{blocked_error}", error_status=blocked_status)
            else:
                result = generator.generate(spec)
                if result.error_status in {401, 403, 404} or result.error == "MissingAPIKey":
                    provider_blocked = (result.error_status, result.error)
            record = asdict(result) | {"split": split, "spec": spec, "sample": sample,
                                       "timestamp_utc": timestamp, "prompt": prompt,
                                       "candidate_path": str(path), "cache_hit": False}
            with manifest.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, sort_keys=True) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            # Manifest-first ordering lets --resume recreate a missing source after interruption.
            if result.source is not None:
                path.parent.mkdir(parents=True, exist_ok=True)
                _write_source_atomically(path, result.source)
            records.append(record)
    return records


def _verify_cache_identity(record: dict[str, Any], expected: dict[str, Any], path: Path) -> None:
    for field, value in expected.items():
        if record.get(field) != value:
            raise ValueError(f"Cached candidate {path} has stale {field}")


def _write_source_atomically(path: Path, source: str) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(source, encoding="utf-8")
    temporary.replace(path)


__all__ = ["CandidateGenerator", "GenerationConfig", "GenerationResult", "candidate_path",
           "extract_python_source", "generate_candidate_set"]
