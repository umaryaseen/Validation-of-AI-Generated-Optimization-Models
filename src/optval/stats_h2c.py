"""Paired incremental summaries for the X/S/W probes in H2c."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable


PairKey = tuple[str, str, int]


def summarize_h2c(rows: Iterable[dict[str, Any]], *, budget: int = 10) -> dict[str, Any]:
    """Compare V3+XSW with V3 on paired G2 records at ``budget``.

    Rows are decoded JSONL records from the G2 ``runs.jsonl``. Incremental
    false alarms count only new flagged candidate/replicate suites. N3 flags
    are kept in the region-only column according to D-004/D-005.
    """
    oracle_labels: dict[tuple[str, str], str] = {}
    validation: dict[str, dict[PairKey, dict[str, Any]]] = {
        "V3": {}, "V3+XSW": {}
    }
    probes: dict[str, dict[PairKey, dict[str, Any]]] = {"X@T": {}, "S@T": {}, "W@T": {}}
    for row in rows:
        record_type = row.get("record_type")
        if record_type == "oracle_verdict":
            oracle_labels[(row["spec_id"], row["candidate_id"])] = row["label"]
        elif record_type == "validator" and row.get("budget") == budget:
            name = row.get("validator")
            if name in validation:
                key = (row["spec_id"], row["candidate_id"], int(row["replicate"]))
                validation[name][key] = row
            elif name in probes:
                key = (row["spec_id"], row["candidate_id"], int(row["replicate"]))
                probes[name][key] = row

    baseline, combined = validation["V3"], validation["V3+XSW"]
    common = sorted(set(baseline) & set(combined))
    if not common:
        raise ValueError(f"No paired V3/V3+XSW records found at N={budget}")
    missing_pairs = (set(baseline) ^ set(combined))
    if missing_pairs:
        raise ValueError(f"Unpaired V3/V3+XSW records at N={budget}: {len(missing_pairs)}")

    faulty_pairs = []
    controls = {name: {"strict_false_alarms": 0, "region_only_flags": 0,
                       "n_pairs": 0} for name in ("REF", "N1", "N2", "N3", "N4", "N5")}
    control_candidates: dict[str, dict[str, Any]] = {}
    increments = 0
    lost_flags = 0
    added_calls = 0
    added_wall = 0.0
    baseline_calls = combined_calls = 0
    baseline_wall = combined_wall = 0.0
    for key in common:
        old, new = baseline[key], combined[key]
        if old.get("kind") != new.get("kind") or old.get("error_class") != new.get("error_class"):
            raise ValueError(f"Candidate metadata differs between paired validators for {key}")
        if new.get("flagged") and not old.get("flagged"):
            increments += 1
        elif old.get("flagged") and not new.get("flagged"):
            lost_flags += 1
        kind = new.get("kind")
        if kind == "mutant":
            label = oracle_labels.get(key[:2])
            if label == "faulty":
                faulty_pairs.append(key)
        elif kind in {"reference", "control"}:
            control = "REF" if kind == "reference" else new.get("error_class")
            if control not in controls:
                continue
            controls[control]["n_pairs"] += 1
            candidate_id = key[:2]
            candidate_flags = control_candidates.setdefault(
                control, {}).setdefault(candidate_id, {"strict": False, "region_only": False})
            if new.get("flagged") and not old.get("flagged"):
                is_strict, is_region = _n3_components(key, probes) if control == "N3" else (True, False)
                if control == "N3" and not is_strict and not is_region:
                    # Preserve the accepted G2 convention for known N3 region changes
                    # when the older aggregate record has no component detail.
                    is_region = True
                if is_strict:
                    controls[control]["strict_false_alarms"] += 1
                if is_region:
                    controls[control]["region_only_flags"] += 1
                candidate_flags["strict"] |= is_strict
                candidate_flags["region_only"] |= is_region

        old_calls = int(old.get("candidate_solves", 0)) + int(old.get("reference_solves", 0))
        new_calls = int(new.get("candidate_solves", 0)) + int(new.get("reference_solves", 0))
        baseline_calls += old_calls
        combined_calls += new_calls
        added_calls += new_calls - old_calls
        old_wall = float(old.get("wall_time_s", 0.0))
        new_wall = float(new.get("wall_time_s", 0.0))
        baseline_wall += old_wall
        combined_wall += new_wall
        added_wall += new_wall - old_wall

    n_faulty = len(faulty_pairs)
    detected_v3 = sum(bool(baseline[key].get("flagged")) for key in faulty_pairs)
    detected_combined = sum(bool(combined[key].get("flagged")) for key in faulty_pairs)
    faulty_candidates: dict[tuple[str, str], list[PairKey]] = defaultdict(list)
    for key in faulty_pairs:
        faulty_candidates[key[:2]].append(key)
    candidate_v3 = sum(any(baseline[key].get("flagged") for key in keys)
                       for keys in faulty_candidates.values())
    candidate_combined = sum(any(combined[key].get("flagged") for key in keys)
                             for keys in faulty_candidates.values())
    candidate_incremental = sum(
        any(combined[key].get("flagged") for key in keys)
        and not any(baseline[key].get("flagged") for key in keys)
        for keys in faulty_candidates.values()
    )
    candidate_level = {}
    for label in controls:
        candidates = control_candidates.get(label, {})
        candidate_level[label] = {
            "n_candidates": len(candidates),
            "strict_false_alarm_candidates": sum(value["strict"] for value in candidates.values()),
            "region_only_flagged_candidates": sum(value["region_only"] for value in candidates.values()),
        }
    return {
        "budget": budget,
        "pairing": "(spec_id, candidate_id, replicate)",
        "paired_suite_count": len(common),
        "faulty_detection": {
            "n_pairs": n_faulty,
            "v3_detected": detected_v3,
            "v3_xsw_detected": detected_combined,
            "incremental_detection": sum(
                bool(combined[key].get("flagged")) and not bool(baseline[key].get("flagged"))
                for key in faulty_pairs),
            "lost_detections": sum(
                bool(baseline[key].get("flagged")) and not bool(combined[key].get("flagged"))
                for key in faulty_pairs),
            "v3_rate": detected_v3 / n_faulty if n_faulty else None,
            "v3_xsw_rate": detected_combined / n_faulty if n_faulty else None,
            "n_candidates": len(faulty_candidates),
            "v3_detected_candidates": candidate_v3,
            "v3_xsw_detected_candidates": candidate_combined,
            "incremental_detection_candidates": candidate_incremental,
        },
        "incremental_flagged_suites": increments,
        "lost_flagged_suites": lost_flags,
        "control_flags": controls,
        "control_candidate_flags": candidate_level,
        "solver_overhead": {
            "v3_solver_calls": baseline_calls,
            "v3_xsw_solver_calls": combined_calls,
            "added_solver_calls": added_calls,
            "mean_added_calls_per_pair": added_calls / len(common),
            "v3_wall_seconds": baseline_wall,
            "v3_xsw_wall_seconds": combined_wall,
            "added_wall_seconds": added_wall,
            "mean_added_wall_seconds_per_pair": added_wall / len(common),
        },
    }


def _n3_components(key: PairKey, probes: dict[str, dict[PairKey, dict[str, Any]]]) -> tuple[bool, bool]:
    return n3_probe_evidence(*(probes[name].get(key, {}) for name in ("X@T", "S@T", "W@T")))


def n3_probe_evidence(x: dict[str, Any], s: dict[str, Any], w: dict[str, Any]) -> tuple[bool, bool]:
    """Classify strict and region-only N3 probe evidence from archived component alerts."""
    details = [str(alert.get("detail", "")) for row in (x, s, w) for alert in row.get("alerts", [])]
    strict = bool(s.get("flagged")) or any(
        ("c2r" in detail and "infeasible" in detail) or "cost" in detail
        for detail in details
    )
    region = any(
        ("r2c" in detail and "infeasible" in detail) or
        (detail.startswith("W:") and "infeasible" in detail and "cost" not in detail)
        for detail in details
    )
    return strict, region
