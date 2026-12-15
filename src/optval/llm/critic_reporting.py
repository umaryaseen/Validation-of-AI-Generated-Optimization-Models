"""Replay the frozen V6 vote slots and account for observed API usage."""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from datetime import datetime
from decimal import Decimal
from typing import Any

from optval.report_mutants import CLASSES, CONTROL_CLASSES, md
from optval.report_ref_free import _wilson
from optval.validators.v6_critic import CriticVerdict, aggregate_votes, parse_critic_response


TOKEN_FIELDS = (
    "input_tokens",
    "output_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
)


def message_usage(message: dict[str, Any]) -> dict[str, int] | None:
    usage = message.get("usage")
    if not isinstance(usage, dict):
        return None
    counts = {field: usage.get(field) for field in TOKEN_FIELDS}
    for field in TOKEN_FIELDS[2:]:
        if counts[field] is None:
            counts[field] = 0
    if any(type(n) is not int or n < 0 for n in counts.values()):
        return None
    return counts


def _cost(usage: dict[str, int], rates: dict[str, float], multiplier: float) -> Decimal:
    return (sum(Decimal(str(rates[key])) * usage[key] for key in TOKEN_FIELDS)
            * Decimal(str(multiplier)) / 1_000_000)


def _result_vote(item: dict[str, Any] | None) -> tuple[str, CriticVerdict | None]:
    if item is None:
        return "missing", None
    result = item["result"]
    if result["type"] != "succeeded":
        return result["type"], None
    message = result["message"]
    stop_reason = message.get("stop_reason")
    if stop_reason != "end_turn":
        return str(stop_reason or "invalid"), None
    text = "\n".join(block["text"] for block in message["content"] if block["type"] == "text")
    try:
        vote = parse_critic_response(text)
    except ValueError:
        return "invalid", None
    return ("valid", vote) if vote is not None else ("invalid", None)


def _rate(k: int, n: int, *, total: int | None = None) -> dict[str, Any]:
    return {"k": k, "n": n, "total": n if total is None else total,
            "rate": k / n if n else None, "wilson95": _wilson(k, n)}


def _flag_rate(models: list[dict[str, Any]]) -> dict[str, Any]:
    resolved = [row for row in models if row["flagged"] is not None]
    return _rate(sum(row["flagged"] for row in resolved), len(resolved), total=len(models))


def summarize(header: dict[str, Any], records: list[dict[str, Any]]) -> dict[str, Any]:
    """Rebuild the summary from the raw archive, including unresolved vote slots."""
    manifest = header["manifest"]
    by_id = {item["custom_id"]: item for item in records}
    planned_ids = {custom_id for model in manifest["models"] for custom_id in model["vote_ids"]}
    if len(by_id) != len(records) or not by_id.keys() <= planned_ids:
        raise ValueError("V6 results contain duplicate or unknown custom IDs")
    if len(planned_ids) != len(manifest["models"]) * 5:
        raise ValueError("V6 manifest must have five distinct vote slots per model")
    rates, multiplier = manifest["price_usd_per_million"], manifest["batch_price_multiplier"]
    counts: Counter[str] = Counter()
    tokens: Counter[str] = Counter({field: 0 for field in TOKEN_FIELDS})
    split_counts: Counter[str] = Counter({"3–2": 0, "4–1": 0, "5–0": 0, "incomplete": 0})
    versions: Counter[str] = Counter()
    priced_requests = cache_hit_requests = 0
    models = []
    for planned in manifest["models"]:
        votes, statuses = [], []
        cost_complete = True
        model_tokens: Counter[str] = Counter({field: 0 for field in TOKEN_FIELDS})
        for custom_id in planned["vote_ids"]:
            item = by_id.get(custom_id)
            status, vote = _result_vote(item)
            votes.append(vote)
            statuses.append(status)
            counts[status] += 1
            if item is None:
                cost_complete = False
                continue
            if item["result"]["type"] != "succeeded":
                continue
            message = item["result"]["message"]
            versions[str(message.get("model", "unknown"))] += 1
            if (usage := message_usage(message)) is None:
                cost_complete = False
                continue
            priced_requests += 1
            cache_hit_requests += usage["cache_read_input_tokens"] > 0
            model_tokens.update(usage)
        tokens.update(model_tokens)
        result = aggregate_votes(votes)
        valid = [vote for vote in votes if vote is not None]
        faulty = sum(vote.verdict == "faulty" for vote in valid)
        strongest = max(faulty, len(valid) - faulty)
        split = f"{strongest}–{5 - strongest}" if len(valid) == 5 else "incomplete"
        split_counts[split] += 1
        models.append({
            **{name: planned[name] for name in ("candidate_id", "spec_id", "cohort", "label")},
            "verdict": result.verdict or "unresolved",
            "flagged": None if result.verdict is None else result.verdict == "faulty",
            "primary_class": result.primary_class,
            "vote_split": split,
            "votes": [{"status": status, **(asdict(vote) if vote is not None else {})}
                      for status, vote in zip(statuses, votes, strict=True)],
            "solver_calls": 0,
            "batch_cost_usd": float(_cost(dict(model_tokens), rates, multiplier)) if cost_complete else None,
        })

    mutants = [row for row in models if row["cohort"] == "mutant"]
    detected = [row for row in mutants if row["flagged"]]
    llm = [row for row in models if row["cohort"] == "llm"]
    prime = header.get("priming")
    prime_usage = message_usage(prime["message"]) if prime is not None else None
    prime_cost = _cost(prime_usage, rates, 1.0) if prime_usage is not None else Decimal(0)
    batch_cost = _cost(dict(tokens), rates, multiplier)
    batch = header["batch"]
    latency = (datetime.fromisoformat(batch["ended_at"]) - datetime.fromisoformat(batch["created_at"])).total_seconds()
    record_counts = Counter(row["result"]["type"] for row in records)
    cost_complete = len(by_id) == len(planned_ids) and priced_requests == record_counts["succeeded"]
    full_votes = len(models) - split_counts["incomplete"]
    return {
        "protocol": manifest["protocol"],
        "scope": manifest["scope"],
        "config_hash": manifest["config_hash"],
        "request_hash": manifest["request_hash"],
        "model": manifest["model"],
        "provider_model_versions": dict(sorted(versions.items())),
        "models": models,
        "mutant_detection": {label: _flag_rate([row for row in mutants if row["label"] == label])
                             for label in CLASSES},
        "mutant_top1": _rate(sum(row["primary_class"] == row["label"] for row in detected), len(detected)) | {
            "unresolved_localization": sum(row["primary_class"] in (None, "none") for row in detected)},
        "control_false_alarms": {
            label: _flag_rate([row for row in models if row["cohort"] == "control" and row["label"] == label])
            for label in CONTROL_CLASSES},
        "llm_fault_detection": _flag_rate([row for row in llm if row["label"] == "oracle_faulty"]),
        "llm_equivalent_false_alarms": _flag_rate([row for row in llm if row["label"] == "oracle_equivalent"]),
        "vote_split_counts": dict(split_counts),
        "vote_disagreement": _rate(split_counts["3–2"] + split_counts["4–1"], full_votes, total=len(models)),
        "vote_status_counts": dict(sorted(counts.items())),
        "accounting": {
            "requests": len(planned_ids),
            "result_counts": dict(sorted(record_counts.items())),
            "requests_with_usage": priced_requests,
            "batch_tokens": dict(tokens),
            "batch_cache_hit_requests": cache_hit_requests,
            "batch_cache_hit_rate": cache_hit_requests / priced_requests if priced_requests else None,
            "batch_cache_hit_input_token_share": (
                tokens["cache_read_input_tokens"] / sum(tokens[key] for key in TOKEN_FIELDS if key != "output_tokens")
                if sum(tokens[key] for key in TOKEN_FIELDS if key != "output_tokens") else None),
            "batch_cost_usd": float(batch_cost),
            "priming_tokens": prime_usage,
            "priming_cost_usd": float(prime_cost) if prime_usage is not None else None,
            "priming_latency_s": prime["latency_s"] if prime is not None else None,
            "total_cost_usd": float(batch_cost + prime_cost),
            "cost_complete": cost_complete and (prime is None or prime_usage is not None),
            "batch_latency_s": latency,
            "price_usd_per_million": rates,
            "batch_price_multiplier": multiplier,
        },
    }


def _display_rows(data: dict[str, Any]) -> list[list[str | int]]:
    rows = []
    for key, cell in data.items():
        bounds = cell["wilson95"]
        rows.append([key, f"{cell['k']}/{cell['n']}", cell["total"], cell["total"] - cell["n"],
                     f"{bounds[0]:.1%}–{bounds[1]:.1%}" if bounds else "—"])
    return rows


def render(summary: dict[str, Any]) -> str:
    header = ["Group", "Flags / resolved", "Cohort size", "Unresolved", "Wilson 95% CI"]
    top1 = summary["mutant_top1"]
    split = summary["vote_split_counts"]
    disagreement = summary["vote_disagreement"]
    count_text = ", ".join(f"{key} {count}" for key, count in summary["vote_status_counts"].items())
    accounting = summary["accounting"]
    tokens = accounting["batch_tokens"]
    cache_hits = accounting["batch_cache_hit_requests"]
    requests_with_usage = accounting["requests_with_usage"]
    return "\n\n".join([
        f"# V6 critic — {summary['scope']}",
        f"`{summary['protocol']}` • `{summary['model']}` • {len(summary['models'])} models • "
        f"{accounting['requests']} planned votes",
        "## Mutant detection", md(header, _display_rows(summary["mutant_detection"])),
        f"Top-1 class localization matched **{top1['k']}/{top1['n']}** detected mutants. "
        f"{top1['unresolved_localization']} had tied class votes.",
        "## Control false alarms", md(header, _display_rows(summary["control_false_alarms"])),
        "## Held-out LLM candidates", md(header, _display_rows({
            "Fault detection": summary["llm_fault_detection"],
            "Equivalent false alarms": summary["llm_equivalent_false_alarms"],
        })),
        "## Votes",
        f"{split['3–2']} split 3–2, {split['4–1']} split 4–1, {split['5–0']} unanimous and "
        f"{split['incomplete']} had fewer than five valid votes. "
        f"Disagreement occurred on {disagreement['k']}/{disagreement['n']} models with five valid votes. "
        f"Vote slots included {count_text}.",
        "## Usage, cost and latency",
        f"Anthropic returned {tokens['input_tokens']:,} uncached input tokens, "
        f"{tokens['cache_creation_input_tokens']:,} cache-write tokens, "
        f"{tokens['cache_read_input_tokens']:,} cache-read tokens and "
        f"{tokens['output_tokens']:,} output tokens. "
        f"{cache_hits}/{requests_with_usage} responses with usage recorded a cache hit.",
        f"Observed token usage at configured list prices totaled **${accounting['total_cost_usd']:.8f}**"
        f"{'' if accounting['cost_complete'] else ' across records with usage available'}. "
        f"Provider batch elapsed time was **{accounting['batch_latency_s']:.3f} s**. "
        "The API reports latency at batch level.",
    ]) + "\n"
