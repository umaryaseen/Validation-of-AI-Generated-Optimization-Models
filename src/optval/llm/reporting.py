"""Pilot and full-run summaries for generated optimization-model candidates.

The functions accept plain dictionaries so reporting remains independent from the
generation SDKs and solver workers. Candidate records retain D-005's distinct
outcomes and per-control false-alarm denominators.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def _validator_key(record: dict[str, Any]) -> str:
    name = str(record.get("validator", ""))
    budget = record.get("budget")
    profile = record.get("profile")
    if name == "V0" and profile is None:
        profile = "nominal" if any("/nominal/" in instance for instance in record.get("instance_ids", ())) else "R"
    if name in {"V1"}:
        return name
    key = f"{name}@{budget}" if budget is not None else name
    return f"{key}:{profile}" if profile else key


def _rate(numerator: int, denominator: int) -> dict[str, Any]:
    return {"numerator": numerator, "denominator": denominator,
            "rate": numerator / denominator if denominator else None}


def _candidate_validators(candidate: dict[str, Any]) -> list[dict[str, Any]]:
    return list(candidate.get("validator_results", []))


def _w_subflags(result: dict[str, Any]) -> set[str]:
    flags = set()
    for alert in result.get("alerts", []):
        detail = str(alert.get("detail", ""))
        if detail.startswith("W:"):
            flags.update(detail[2:].split("[", 1)[0].strip().split(","))
    return flags


def _region_only(candidate: dict[str, Any], result: dict[str, Any]) -> bool:
    """Count region-only components separately from strict components for equivalents."""
    if candidate.get("oracle_label") != "oracle_equivalent" or not result.get("flagged"):
        return False
    name = str(result.get("validator", ""))
    alerts = result.get("alerts", [])
    if name.startswith("X_r2c@"):
        return bool(alerts)
    if name.startswith("S@"):
        if candidate.get("directional_x"):
            return False
        return True
    if name.startswith("W@"):
        flags = _w_subflags(result)
        if not candidate.get("directional_x"):
            return "infeasible" in flags and "cost" not in flags
        return "infeasible" in flags
    if name.endswith(("+XSW", "+X")):
        rows = candidate.get("validator_results", [])
        rep, budget, profile = result.get("replicate"), result.get("budget"), result.get("profile")
        relevant = [row for row in rows if row.get("replicate") == rep and row.get("budget") == budget
                    and row.get("profile") == profile]
        if not candidate.get("directional_x"):
            if any(row.get("validator") == ("V2" if profile == "R" else "V3") and row.get("flagged")
                   for row in relevant):
                return False
            if any(str(row.get("validator", "")).startswith("X@") and row.get("flagged") for row in relevant):
                return False
            if any(str(row.get("validator", "")).startswith("W@") and row.get("flagged") and
                   not _region_only(candidate, row) for row in relevant):
                return False
            return any(_region_only(candidate, row) for row in relevant
                       if str(row.get("validator", "")).startswith(("S@", "W@")))
        prefixes = ("X_r2c@", "W@") if name.endswith("+XSW") else ("X_r2c@",)
        return any(_region_only(candidate, row) for row in relevant
                   if str(row.get("validator", "")).startswith(prefixes))
    return False


def _has_semantic_flag(candidate: dict[str, Any], result: dict[str, Any]) -> bool:
    if not result.get("flagged", False):
        return False
    name = str(result.get("validator", ""))
    if name.startswith("X_r2c@"):
        return candidate.get("oracle_label") == "oracle_faulty"
    if name.startswith("W@"):
        if candidate.get("oracle_label") == "oracle_faulty":
            return True
        return bool(candidate.get("directional_x") and "cost" in _w_subflags(result))
    if name.endswith(("+X", "+XSW")):
        rows = candidate.get("validator_results", [])
        relevant = [row for row in rows if row.get("replicate") == result.get("replicate")
                    and row.get("budget") == result.get("budget")
                    and row.get("profile") == result.get("profile")]
        if not any(str(row.get("validator", "")).startswith("X_c2r@") for row in relevant):
            # Archived v1 records predate directional X rows; retain their original semantics.
            return not _region_only(candidate, result)
        base_name = "V2" if result.get("profile") == "R" else "V3"
        if any(_has_semantic_flag(candidate, row) for row in relevant if row.get("validator") == base_name):
            return True
        if any(row.get("flagged") and str(row.get("validator", "")).startswith("X_c2r@")
               for row in relevant):
            return True
        if candidate.get("oracle_label") == "oracle_faulty" and any(
                row.get("flagged") and str(row.get("validator", "")).startswith("X_r2c@")
                for row in relevant):
            return True
        if name.endswith("+XSW"):
            if any(row.get("flagged") for row in relevant if str(row.get("validator", "")).startswith("S@")):
                return True
            if any(_has_semantic_flag(candidate, row) for row in relevant
                   if str(row.get("validator", "")).startswith("W@")):
                return True
        return False
    if int(result.get("n_contract_fail", result.get("contract_instances", 0)) or 0):
        return any(a.get("alert_type") in {"decision_error", "probe"} and
                   not str(a.get("detail", "")).startswith("contract_fail:")
                   for a in result.get("alerts", []))
    return True


def _resolved_for_rate(candidate: dict[str, Any], result: dict[str, Any]) -> bool:
    return (not _unresolved(result) or _has_semantic_flag(candidate, result)) and result.get("status") != "skip"


def _unresolved(result: dict[str, Any]) -> bool:
    if (int(result.get("n_unresolved", result.get("unresolved_instances", 0)) or 0)
            or int(result.get("n_contract_fail", result.get("contract_instances", 0)) or 0)
            or result.get("status") in {"unresolved", "contract_fail"}):
        return True
    return any(a.get("alert_type") in {"unresolved", "contract_fail"} for a in result.get("alerts", []))


def _generation_completed(record: dict[str, Any]) -> bool:
    status = str(record.get("status", "")).lower()
    if record.get("error") or status in {"error", "failed", "incomplete"}:
        return False
    return bool(record.get("cache_hit") or record.get("attempts") or record.get("raw_response") or record.get("source")
                or status in {"complete", "completed", "generated", "success", "succeeded"})


def _usage_cost(record: dict[str, Any]) -> float:
    return float(record.get("estimated_usd", record.get("estimated_cost_usd", record.get("cost_usd", 0.0))) or 0.0)


def gate_checks(candidates: list[dict[str, Any]], *, planned_candidates: int = 128,
                planned_candidates_by_generator: dict[str, int] | None = None) -> dict[str, Any]:
    """Compute pilot K2 and K3 indicators on resolved oracle labels."""
    faulty = [c for c in candidates if c.get("oracle_label") == "oracle_faulty"]
    equivalent = [c for c in candidates if c.get("oracle_label") == "oracle_equivalent"]
    k2_by_family: dict[str, list[tuple[dict[str, Any] | None, dict[str, Any] | None]]] = defaultdict(list)
    for candidate in faulty:
        family = "F1" if str(candidate.get("spec_id", "")).lower().startswith("f1") else (
            "F2" if str(candidate.get("spec_id", "")).lower().startswith("f2") else "unknown"
        )
        validators = candidate.get("validator_results", [])
        replicates = sorted({int(v.get("replicate", 0)) for v in validators
                             if v.get("validator") in {"V1", "V2"}}) or [0]
        for replicate in replicates:
            same_rep = [v for v in validators if int(v.get("replicate", 0)) == replicate]
            v1 = next((v for v in same_rep if v.get("validator") == "V1"), None)
            v2 = next((v for v in same_rep if v.get("validator") == "V2" and v.get("budget") == 5), None)
            k2_by_family[family].append((v1, v2))

    def k2_stats(rows: list[tuple[dict[str, Any] | None, dict[str, Any] | None]]) -> dict[str, Any]:
        v1_pairs = [(candidate_v1, candidate_v2) for candidate_v1, candidate_v2 in rows
                    if candidate_v1 is not None and (not _unresolved(candidate_v1) or candidate_v1.get("flagged", False))]
        v2_pairs = [(candidate_v1, candidate_v2) for candidate_v1, candidate_v2 in rows if candidate_v2 is not None]
        v1_pass = sum(not bool(v1.get("flagged", False)) for v1, _ in v1_pairs)
        v2_detected = sum(bool(v2.get("flagged", False)) for _, v2 in v2_pairs)
        v2_resolved = [(v1, v2) for v1, v2 in v2_pairs if not _unresolved(v2) or v2.get("flagged", False)]
        v2_detected = sum(bool(v2.get("flagged", False)) for _, v2 in v2_resolved)
        v1share = _rate(v1_pass, len(v1_pairs))
        v2rate = _rate(v2_detected, len(v2_resolved))
        evaluable = bool(v1_pairs and v2_resolved)
        return {"faulty_candidate_replicate_pairs": len(rows), "v1_pass": v1share,
                "v2_at_5_detection": v2rate,
                "status": "not_evaluable" if not evaluable else
                ("fires" if v1share["rate"] < 0.10 and v2rate["rate"] >= 0.95 else "does_not_fire"),
                "thresholds": {"v1_pass_share_lt": 0.10, "v2_at_5_detection_gte": 0.95}}

    k2 = {family: k2_stats(k2_by_family.get(family, [])) for family in ("F1", "F2")}
    pooled_k2 = k2_stats([row for rows in k2_by_family.values() for row in rows])

    k3_metrics: dict[str, Any] = {}
    for validator in ("V4", "V5"):
        observed: list[tuple[bool, str]] = []
        for candidate in equivalent:
            for result in _candidate_validators(candidate):
                if (str(result.get("validator", "")).startswith(validator)
                        and result.get("budget") == 25
                        and _resolved_for_rate(candidate, result)):
                    observed.append((_has_semantic_flag(candidate, result),
                                     str(result.get("profile", result.get("arm", ""))).upper()))
        for profile in ("R", "T"):
            vals = [flag for flag, found_profile in observed if found_profile.endswith(profile)]
            k3_metrics[f"{validator}_{profile}"] = _rate(sum(vals), len(vals))
    k3_metrics["status"] = "evaluable" if any(
        value["denominator"] for name, value in k3_metrics.items() if name != "status"
    ) else "not_evaluable_at_N25"
    by_generator: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        by_generator[str(candidate.get("generator", "unknown"))].append(candidate)
    planned_candidates_by_generator = planned_candidates_by_generator or {
        generator: planned_candidates / max(1, len(by_generator)) for generator in by_generator
    }
    projection_by_generator: dict[str, Any] = {}
    projected_faulty = 0.0
    projection_complete = bool(by_generator)
    for generator, rows in by_generator.items():
        n = len(rows)
        n_faulty = sum(r.get("oracle_label") == "oracle_faulty" for r in rows)
        target = int(planned_candidates_by_generator.get(generator, 0))
        projection = (n_faulty / n * target) if n and target else None
        projection_by_generator[generator] = {"observed_faulty": n_faulty, "observed_candidates": n,
                                              "planned_candidates": target, "projected_faulty": projection}
        if projection is None:
            projection_complete = False
        else:
            projected_faulty += projection
    k3_original_status = ("threshold_met" if len(candidates) >= planned_candidates and len(faulty) >= 25 else
                          "below_threshold" if len(candidates) >= planned_candidates else
                          "pilot_sample_only")
    return {"K2_by_family": k2, "K2_pooled_early": pooled_k2,
            "K3_early_false_alarm_signal": {"budget": 25, **k3_metrics},
            "K3_natural_fault_count": len(faulty),
            "K3_faulty_candidate_projection": {"projected_faulty_in_full": projected_faulty if projection_complete else None,
                                               "status": "pilot_extrapolation" if projection_complete and len(candidates) < planned_candidates else
                                               "observed_full_run" if len(candidates) >= planned_candidates else "unavailable",
                                               "by_generator": projection_by_generator},
            "K3_original_gate": {"threshold_faulty_candidates": 25, "planned_candidates": planned_candidates,
                                 "observed_candidates": len(candidates), "actual_faulty_candidates": len(faulty),
                                 "status": k3_original_status,
                                 "decision": "continue_with_llm_candidates" if k3_original_status == "threshold_met" else
                                 "use_mutant_evaluation_as_primary" if k3_original_status == "below_threshold" else
                                 "insufficient_pilot_sample"}}


def build_summary(candidates: list[dict[str, Any]], generation_calls: list[dict[str, Any]], *,
                  mode: str, wall_time_s: float, critic_batch_calls: int = 1375,
                  metadata: dict[str, Any] | None = None,
                  critic_projection: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build machine-readable aggregate results without discarding candidate-level records."""
    by_generator: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        by_generator[str(candidate.get("generator", "unknown"))].append(candidate)
    v0: dict[str, Any] = {}
    oracle: dict[str, Any] = {}
    validators: dict[str, Any] = {}
    for generator, rows in sorted(by_generator.items()):
        statuses = Counter(str(r.get("v0_status", "unknown")) for r in rows)
        labels = Counter(str(r.get("oracle_label", "not_evaluated")) for r in rows)
        v0[generator] = {"counts": dict(sorted(statuses.items())),
                         "pass_rate": _rate(sum(r.get("v0_status") == "pass" for r in rows), len(rows)),
                         "n_candidates": len(rows)}
        passing = [r for r in rows if r.get("v0_status") == "pass"]
        oracle[generator] = {"counts": dict(sorted(labels.items())),
                             "faulty_share_of_v0_pass": _rate(sum(r.get("oracle_label") == "oracle_faulty" for r in passing), len(passing)),
                             "n_v0_pass": len(passing)}
    validator_names = sorted({_validator_key(v) for c in candidates for v in c.get("validator_results", [])})
    for name in validator_names:
        vals = [(c, v) for c in candidates for v in c.get("validator_results", []) if _validator_key(v) == name]
        faulty = [(c, v) for c, v in vals if c.get("oracle_label") == "oracle_faulty"]
        equivalent = [(c, v) for c, v in vals if c.get("oracle_label") == "oracle_equivalent"]
        faulty_resolved = [(c, v) for c, v in faulty if _resolved_for_rate(c, v)]
        equivalent_resolved = [(c, v) for c, v in equivalent
                               if (not _region_only(c, v) or _has_semantic_flag(c, v))
                               and _resolved_for_rate(c, v)]
        validators[name] = {"faulty_detection": _rate(sum(_has_semantic_flag(c, v) for c, v in faulty_resolved), len(faulty_resolved)),
                            "equivalent_false_alarm": _rate(sum(_has_semantic_flag(c, v) for c, v in equivalent_resolved), len(equivalent_resolved)),
                            "raw_alerts": sum(bool(v.get("flagged")) for _, v in vals),
                            "region_only": sum(_region_only(c, v) for c, v in equivalent),
                            "strict_false_alarm": sum(_has_semantic_flag(c, v) for c, v in equivalent_resolved),
                            "raw_flags_on_equivalent": sum(bool(v.get("flagged")) for _, v in equivalent),
                            "unresolved": sum(int(v.get("n_unresolved", v.get("unresolved_instances", 0)) or 0) for _, v in vals),
                            "unresolved_records": sum(bool(int(v.get("n_unresolved", 0) or 0)) for _, v in vals),
                            "n_records": len(vals)}
    completed_calls = [call for call in generation_calls if _generation_completed(call)]
    uncached_calls = [call for call in generation_calls if not call.get("cache_hit", False)]
    incurred_calls = [call for call in uncached_calls if int(call.get("attempts", 0) or 0) > 0
                      or (not call.get("error") and not call.get("error_status"))]
    cohort_list_price = sum(_usage_cost(call) for call in completed_calls)
    incurred_cost = sum(_usage_cost(call) for call in incurred_calls)
    cohort_tokens = {
        token_name: sum(int(call.get(token_name, 0) or 0) for call in completed_calls)
        for token_name in ("input_tokens", "output_tokens", "thinking_tokens")
    }
    generated_n = len(generation_calls)
    api_slots = len(completed_calls)
    total_latency = sum(float(call.get("latency_s", 0.0) or 0.0) for call in completed_calls)
    status_counts = Counter(str(call.get("status", "cache_hit" if call.get("cache_hit") else
                                        "error" if call.get("error") else "generated"))
                            for call in generation_calls)
    attempt_count = sum(int(call.get("attempts", 0) or 0) for call in incurred_calls)
    provider_records: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for call in generation_calls:
        provider_records[str(call.get("provider", call.get("generator", "unknown")))].append(call)
    is_pilot = mode in {"pilot", "pilot_v2"}
    expected_cohort = int((metadata or {}).get("planned_candidates", 16 if is_pilot else 128))
    planned_full_total = 128
    complete_cohort = len(completed_calls) == expected_cohort and len(generation_calls) == expected_cohort
    expected_provider_count = 8 if is_pilot else 64
    provider_coverage = set(provider_records) == {"anthropic", "gemini"} and all(
        len(rows) == expected_provider_count
        and all(_generation_completed(record) for record in rows)
        for rows in provider_records.values()
    )
    projected_full_cost = None
    if complete_cohort and provider_coverage:
        projected_full_cost = sum(
            sum(_usage_cost(record) for record in rows) / len(rows) * (planned_full_total // 2)
            for rows in provider_records.values()
        )
    projection_status = ("complete_cohort_projection" if projected_full_cost is not None else
                         "suppressed_incomplete_or_failed_cohort")
    critic_projection = critic_projection or {}
    critic_cost = None
    if all(key in critic_projection for key in ("input_tokens_per_call", "output_tokens_per_call",
                                                  "input_usd_per_million", "output_usd_per_million")):
        critic_cost = critic_batch_calls * (
            float(critic_projection["input_tokens_per_call"]) * float(critic_projection["input_usd_per_million"])
            + float(critic_projection["output_tokens_per_call"]) * float(critic_projection["output_usd_per_million"])
        ) / 1_000_000
    observed_faulty = sum(r.get("oracle_label") == "oracle_faulty" for r in candidates)
    v0_pass_count = sum(r.get("v0_status") == "pass" for r in candidates)
    faulty_share = observed_faulty / v0_pass_count if v0_pass_count else None
    summary = {
        "mode": mode, "candidate_count": len(candidates), "generation_call_count": generated_n,
        "wall_time_s": wall_time_s,
        "cohort_observed_list_price_usd": cohort_list_price,
        "cohort_token_usage": cohort_tokens,
        "cohort_cost_basis": "sum of provider usage-based list-price estimates over every completed pilot record, including cached records",
        "new_incurred_api_call_records": len(incurred_calls),
        "new_incurred_api_attempts": attempt_count,
        "new_incurred_estimated_usd": incurred_cost,
        "api_cost_note": "List-price usage estimates are not account billing. Cached cohort records are included in observed cohort cost and latency, then excluded from newly incurred cost.",
        "generation_status_counts": dict(sorted(status_counts.items())),
        "completed_cohort_records": api_slots, "expected_cohort_records": expected_cohort,
        "cohort_complete": complete_cohort,
        "generation_latency_s": total_latency,
        "generation_latency_mean_s": total_latency / api_slots if api_slots else None,
        "cache_hits": sum(bool(call.get("cache_hit", False)) for call in generation_calls),
        "projected_full_128_cost_usd": projected_full_cost,
        "full_run_cost_projection_status": projection_status,
        "full_run_cost_projection_basis": "per-provider mean observed cost across the complete 16-record pilot cohort multiplied by planned 64 candidates per provider" if projected_full_cost is not None else "suppressed because the pilot cohort has missing or failed records or provider coverage is incomplete",
        "projected_critic_batch_cost_usd": critic_cost,
        "critic_batch_calls_assumption": critic_batch_calls,
        "critic_projection_assumptions": critic_projection,
        "observed_faulty_share_of_v0_passing": faulty_share,
        "metadata": metadata or {},
        "v0_by_generator": v0, "oracle_by_generator": oracle, "validators": validators,
        "gate_checks": gate_checks(
            candidates,
            planned_candidates=planned_full_total,
        ),
        "candidates": candidates,
    }
    return summary


def write_labeling_sheet(path: str | Path, candidates: list[dict[str, Any]]) -> None:
    """Write one row per oracle-faulty candidate for primary and secondary D-004 labeling."""
    columns = ["candidate_id", "source_sha256", "spec_id", "generator", "first_counterexample_instance",
               "primary_class", "secondary_classes", "validator_flags"]
    target = Path(path)
    previous: dict[tuple[str, str], dict[str, str]] = {}
    if target.exists():
        with target.open(newline="", encoding="utf-8") as handle:
            previous = {(row.get("candidate_id", ""), row.get("source_sha256", "")): row
                        for row in csv.DictReader(handle)}
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for candidate in candidates:
            if candidate.get("oracle_label") != "oracle_faulty":
                continue
            source_sha256 = str(candidate.get("source_sha256", candidate.get("source_digest", "")))
            if not source_sha256 and candidate.get("candidate_path"):
                try:
                    source_sha256 = hashlib.sha256(Path(candidate["candidate_path"]).read_bytes()).hexdigest()
                except OSError:
                    source_sha256 = ""
            flags = [{"validator": _validator_key(v), "replicate": v.get("replicate"),
                      "flagged": bool(v.get("flagged", False))}
                     for v in candidate.get("validator_results", [])]
            prior = previous.get((str(candidate.get("candidate_id", "")), source_sha256), {})
            first_counterexample = candidate.get("first_counterexample", "")
            if isinstance(first_counterexample, (dict, list)):
                first_counterexample = json.dumps(first_counterexample, sort_keys=True)
            writer.writerow({"candidate_id": candidate.get("candidate_id", ""),
                             "source_sha256": source_sha256,
                             "spec_id": candidate.get("spec_id", ""),
                             "generator": candidate.get("generator", ""),
                             "first_counterexample_instance": first_counterexample,
                             "primary_class": prior.get("primary_class", ""),
                             "secondary_classes": prior.get("secondary_classes", ""),
                             "validator_flags": json.dumps(flags, sort_keys=True)})


def write_summary(directory: str | Path, summary: dict[str, Any]) -> tuple[Path, Path]:
    """Write summary.json and a concise human-readable summary.md."""
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    json_path, md_path = out / "summary.json", out / "summary.md"
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [f"# LLM candidate evaluation ({summary['mode']})", "",
             f"Candidates: {summary['candidate_count']}",
             f"Generation records captured: {summary['generation_call_count']}",
             f"Observed cohort list-price estimate: ${summary['cohort_observed_list_price_usd']:.6f}",
             f"Wall time: {summary['wall_time_s']:.1f} s", "", "## V0 pass rate by generator", "",
             "| Generator | Pass | Other V0 outcomes |", "|---|---:|---|"]
    for generator, result in summary["v0_by_generator"].items():
        rate = result["pass_rate"]
        value = "n/a" if rate["rate"] is None else f"{100*rate['rate']:.1f}%"
        breakdown = ", ".join(f"{count} {status.replace('_', ' ')}"
                              for status, count in result["counts"].items() if status != "pass") or "None"
        lines.append(f"| {generator} | {value} ({rate['numerator']}/{rate['denominator']}) | {breakdown} |")
    lines.extend(["", "## Oracle labels by generator", "", "| Generator | Faulty | Equivalent | Unresolved | V0 passing |", "|---|---:|---:|---:|---:|"])
    for generator, result in summary["oracle_by_generator"].items():
        rate = result["faulty_share_of_v0_pass"]
        value = "n/a" if rate["rate"] is None else f"{100*rate['rate']:.1f}%"
        counts = result["counts"]
        lines.append(f"| {generator} | {counts.get('oracle_faulty', 0)} ({value}) | {counts.get('oracle_equivalent', 0)} | {counts.get('unresolved', 0)} | {result['n_v0_pass']} |")
    lines.extend(["", "## Validator rates per candidate and replicate", "",
                  "| Validator | Raw flags | Faulty detection | Strict false alarms | Region only | Unresolved |",
                  "|---|---:|---:|---:|---:|---:|"])
    for name, result in summary["validators"].items():
        def display(rate: dict[str, Any]) -> str:
            return "n/a" if rate["rate"] is None else f"{100*rate['rate']:.1f}% ({rate['numerator']}/{rate['denominator']})"
        lines.append(f"| {name} | {result['raw_alerts']} | {display(result['faulty_detection'])} | "
                     f"{display(result['equivalent_false_alarm'])} | {result['region_only']} | "
                     f"{result['unresolved']} ({result['unresolved_records']} records) |")
    gates = summary["gate_checks"]
    k3_rates = gates["K3_early_false_alarm_signal"]
    k3_detail = ", ".join(
        f"{name} {rate['numerator']}/{rate['denominator']}" if rate["rate"] is not None else f"{name} n/a"
        for name, rate in k3_rates.items() if name not in {"status", "budget"}
    )
    def k2_line(label: str, result: dict[str, Any]) -> str:
        v1 = result["v1_pass"]
        v2 = result["v2_at_5_detection"]
        v1_text = f"{v1['numerator']}/{v1['denominator']}" if v1["rate"] is not None else "n/a"
        v2_text = f"{v2['numerator']}/{v2['denominator']}" if v2["rate"] is not None else "n/a"
        return f"- {label} **{result['status']}** (V1 pass {v1_text}, V2@5 detection {v2_text})"
    k2_rows = [k2_line(f"K2 {family}", result) for family, result in gates["K2_by_family"].items()]
    k2_rows.append(k2_line("Pooled early K2 signal", gates["K2_pooled_early"]))
    projection = gates["K3_faulty_candidate_projection"]
    projected_value = (f"{projection['projected_faulty_in_full']:.1f} of 128, pilot extrapolation"
                       if projection['projected_faulty_in_full'] is not None else "unavailable")
    lines.extend(["", "## G3 Pilot Gate Checks", "", *k2_rows,
                  f"- K3 natural faulty candidates: **{gates['K3_natural_fault_count']}**, with a 25-candidate threshold",
                  f"- K3 gate status: **{gates['K3_original_gate']['status']}** ({gates['K3_original_gate']['decision']})",
                  f"- Projected faulty candidates across full-run generator strata: {projected_value}",
                  f"- Early K3 V4/V5 equivalent-candidate false alarms at N=25: **{k3_rates['status']}** ({k3_detail})",
                  "", "## Measured and projected costs", "",
                  f"- Observed cohort list-price estimate: ${summary['cohort_observed_list_price_usd']:.6f} across {summary['completed_cohort_records']}/{summary['expected_cohort_records']} completed records, including cached outputs",
                  f"- Cohort tokens: input {summary['cohort_token_usage']['input_tokens']}, output {summary['cohort_token_usage']['output_tokens']}, thinking {summary['cohort_token_usage']['thinking_tokens']}",
                  f"- Newly incurred calls: {summary['new_incurred_api_call_records']} records, {summary['new_incurred_api_attempts']} attempts, estimated ${summary['new_incurred_estimated_usd']:.6f}",
                  f"- Projected cost for 128 candidates ({summary['full_run_cost_projection_status']}): ${summary['projected_full_128_cost_usd']:.6f}" if summary['projected_full_128_cost_usd'] is not None else "- Projected cost for 128 candidates: unavailable",
                  f"- Projected cost for {summary['critic_batch_calls_assumption']} critic Batch calls under configured token and price assumptions: ${summary['projected_critic_batch_cost_usd']:.6f}" if summary['projected_critic_batch_cost_usd'] is not None else "- Critic Batch cost projection: unavailable",
                  "", summary.get("api_cost_note", ""),
                  f"Cohort generation latency totals {summary['generation_latency_s']:.1f} s over completed records, including cached outputs. Mean {summary['generation_latency_mean_s']:.1f} s per record." if summary['generation_latency_mean_s'] is not None else "Cohort generation latency is unavailable."])
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md_path, json_path
