"""Build the pre-registered paired-test and cost/recall report from saved runs."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any
from optval.llm.reporting import _has_semantic_flag, _region_only
from optval.report_mutants import CONTROL_CLASSES
from optval.stats_h2c import n3_probe_evidence, summarize_h2c

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "final"
SOLVER_VARIANTS = (
    ("V0", 1),
    ("V1", 1),
    *((validator, n) for validator in ("V2", "V3") for n in (1, 5, 10, 25)),
    *((validator, 10) for validator in ("V2+X", "V2+XSW", "V3+X", "V3+XSW")),
)
REF_FREE_VARIANTS = tuple((validator, n) for validator in ("V4", "V5") for n in (5, 10))


def load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text())


def read_jsonl(path: Path, record_types: set[str]) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [
            row
            for line in handle
            if line.strip()
            if (row := json.loads(line)).get("record_type") in record_types
        ]


def exact_binomial_two_sided(k: int, n: int) -> float:
    if n == 0:
        return 1.0
    tail = min(k, n - k)
    probability = sum(math.comb(n, i) for i in range(tail + 1)) / (2**n)
    return min(1.0, 2 * probability)


def mcnemar(a: list[bool], b: list[bool]) -> dict[str, Any]:
    if len(a) != len(b):
        raise ValueError("Paired outcomes must have equal length")
    only_a = sum(x and not y for x, y in zip(a, b))
    only_b = sum(y and not x for x, y in zip(a, b))
    discordant = only_a + only_b
    p = exact_binomial_two_sided(min(only_a, only_b), discordant)
    return {
        "n_pairs": len(a),
        "b": only_a,
        "c": only_b,
        "discordant_pairs": discordant,
        "effect_rate_difference_a_minus_b": (sum(a) - sum(b)) / len(a) if a else None,
        "exact_p": p,
    }


def holm_adjust(p_values: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, returned in original order."""
    order = sorted(range(len(p_values)), key=p_values.__getitem__)
    adjusted = [1.0] * len(p_values)
    running = 0.0
    m = len(p_values)
    for rank, index in enumerate(order):
        running = max(running, (m - rank) * p_values[index])
        adjusted[index] = min(1.0, running)
    return adjusted


def wilson(k: int, n: int, z: float = 1.959963984540054) -> list[float] | None:
    if n <= 0:
        return None
    p = k / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, center - half), min(1.0, center + half)]


def tri_state(records: list[dict[str, Any]], flag: Any, *, unresolved: Any) -> bool | None:
    if any(flag(row) for row in records):
        return True
    if any(unresolved(row) for row in records):
        return None
    return False


def _incomplete(row: dict[str, Any]) -> bool:
    return row.get("status") in ("unresolved", "contract_fail", "skip") or any(
        row.get(key)
        for key in ("n_unresolved", "n_contract_fail", "unresolved_instances", "contract_instances")
    )


def aggregate_run_records(
    records: list[dict[str, Any]],
    record_type: str,
    keys: tuple[str, ...],
    flag: Any,
    unresolved: Any = lambda _row: False,
) -> dict[tuple[Any, ...], bool | None]:
    grouped: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for row in records:
        if row.get("record_type") != record_type:
            continue
        key = tuple(row.get(k) for k in keys)
        grouped.setdefault(key, []).append(row)
    return {key: tri_state(records, flag, unresolved=unresolved) for key, records in grouped.items()}


def pair_rows(
    left: dict[tuple[Any, ...], bool], right: dict[tuple[Any, ...], bool], predicate=lambda _k: True
) -> tuple[list[bool], list[bool]]:
    common = sorted(
        k
        for k in left.keys() & right.keys()
        if predicate(k) and isinstance(left[k], bool) and isinstance(right[k], bool)
    )
    return [left[k] for k in common], [right[k] for k in common]


def test_entry(name: str, a: list[bool], b: list[bool], family: str, scope: str) -> dict[str, Any]:
    row = {"name": name, "family": family, "scope": scope, **mcnemar(a, b)}
    if not a:
        row.pop("exact_p")
        row["status"] = "No resolved pairs"
    return row


def rate_row(states: list[bool | None]) -> dict[str, Any]:
    resolved = [state for state in states if state is not None]
    k, n = sum(resolved), len(resolved)
    return {
        "k": k,
        "n": n,
        "unresolved": len(states) - n,
        "rate": k / n if n else None,
        "wilson95": wilson(k, n),
    }


def _batch_cost(rows: list[dict[str, Any]]) -> float | None:
    costs = [row.get("batch_cost_usd") for row in rows]
    return sum(costs) if all(cost is not None for cost in costs) else None


def _cascade_flag(v5: bool | None, v6: dict[str, Any]) -> bool | None:
    return v6.get("flagged") if v5 is False else v5


def _n3_outcome(
    variants: dict[tuple[str, str, int, int, str], dict[str, Any]],
    key: tuple[str, str],
    validator: str,
    n: int,
    flagged: bool | None,
) -> tuple[bool | None, bool]:
    if flagged is not True:
        return flagged, False
    baseline, probes = validator.split("+", 1)
    arm = "R" if baseline == "V2" else "T"
    strict = region = False
    for replicate in range(4):
        prefix = (*key, replicate, n)
        solver = variants.get((*prefix, baseline), {})
        alerts = [variants.get((*prefix, f"{probe}@{arm}"), {}) if probe in probes else {} for probe in "XSW"]
        strict_probe, region_probe = n3_probe_evidence(*alerts)
        strict |= solver.get("flagged") is True or strict_probe
        region |= region_probe
    return strict, region or not strict


def _pareto_frontier(rows: list[dict[str, Any]]) -> None:
    """Compare measured rows with complete, like-for-like cohort outcomes."""
    coordinates = []
    for row in rows:
        controls = row["per_control_false_alarm_rates"]
        axes = [row.get(key) for key in ("solver_calls", "latency_s", "cost_usd", "recall")]
        complete = (
            row.get("n") == row.get("eligible_n")
            and all(value is not None for value in axes)
            and all(
                controls.get(key, {}).get("unresolved") == 0 and controls[key]["rate"] is not None
                for key in CONTROL_CLASSES
            )
        )
        if not complete:
            coordinates.append(None)
            continue
        calls, latency, cost, recall = axes
        coordinates.append(
            (calls, latency, cost, -recall, *(controls[key]["rate"] for key in CONTROL_CLASSES))
        )
    for row, axes in zip(rows, coordinates, strict=True):
        if axes is None:
            row["pareto_frontier"] = None
            continue
        row["pareto_frontier"] = not any(
            peer is not None
            and other["cohort"] == row["cohort"]
            and other["n"] == row["n"]
            and peer != axes
            and all(a <= b for a, b in zip(peer, axes, strict=True))
            for other, peer in zip(rows, coordinates, strict=True)
        )


def build_report() -> dict[str, Any]:
    g2 = load_json(ROOT / "results/mutants/summary.json") or {}
    rf = load_json(ROOT / "results/ref_free_mutants/summary.json") or {}
    llm = load_json(ROOT / "results/llm_full/summary.json") or {}
    v6 = load_json(ROOT / "results/v6_critic/summary.json") or {}
    if v6 and v6.get("scope") != "full":
        raise ValueError("The canonical V6 summary must describe the full cohort")
    mutant_raw = read_jsonl(ROOT / "results/mutants/runs.jsonl", {"validator", "oracle_verdict"})
    faulty_ids = {
        (r.get("spec_id"), r.get("candidate_id"))
        for r in mutant_raw
        if r.get("record_type") == "oracle_verdict" and r.get("label") == "faulty"
    }
    h2c = summarize_h2c(mutant_raw, budget=10)
    ref_free_raw = read_jsonl(ROOT / "results/ref_free_mutants/runs.jsonl", {"suite"})
    mutants = aggregate_run_records(
        mutant_raw,
        "validator",
        ("spec_id", "candidate_id", "validator", "budget"),
        lambda r: r.get("flagged") is True,
        lambda r: bool(r.get("n_unresolved") or r.get("n_contract_fail")),
    )
    suite_groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for row in ref_free_raw:
        if row.get("record_type") == "suite":
            key = tuple(row.get(k) for k in ("spec_id", "candidate_id", "validator", "arm", "budget"))
            suite_groups.setdefault(key, []).append(row)
    suites = {
        key: tri_state(
            records,
            lambda r: r.get("status") == "flag",
            unresolved=_incomplete,
        )
        for key, records in suite_groups.items()
    }
    oracle_models = [r for r in mutant_raw if r.get("record_type") == "oracle_verdict"]
    control_models = [r for r in oracle_models if r.get("kind") in ("reference", "control")]
    control_keys = {
        label: [
            (row["spec_id"], row["candidate_id"])
            for row in control_models
            if (row["error_class"] or "REF") == label
        ]
        for label in CONTROL_CLASSES
    }
    n3_rows = {
        (row["spec_id"], row["candidate_id"], row["replicate"], row["budget"], row["validator"]): row
        for row in mutant_raw
        if row["record_type"] == "validator" and row["error_class"] == "N3"
    }
    control_false_alarm_rates = {}
    for validator, budget in (*SOLVER_VARIANTS, *REF_FREE_VARIANTS, ("V3 + W (OR)", 10)):
        per_control = {}
        for control, keys in control_keys.items():
            outcomes = []
            region_count = 0
            for key in keys:
                if validator in ("V4", "V5"):
                    outcome = suites.get((*key, validator, "T", budget))
                elif validator == "V3 + W (OR)":
                    left = mutants.get((*key, "V3", budget))
                    right = mutants.get((*key, "W@T", budget))
                    outcome = (
                        True if left is True or right is True else None if None in (left, right) else False
                    )
                else:
                    outcome = mutants.get((*key, validator, budget))
                if control == "N3" and "+" in validator:
                    probes = "V3+W" if validator == "V3 + W (OR)" else validator
                    outcome, region = _n3_outcome(n3_rows, key, probes, budget, outcome)
                    region_count += region
                outcomes.append(outcome)
            per_control[control] = rate_row(outcomes) | {"region_only": region_count}
        control_false_alarm_rates[f"{validator}@{budget}"] = per_control

    def select(data, validator, budget, arm="T"):
        selected = {}
        for key, value in data.items():
            spec, candidate_id, observed_validator = key[:3]
            if len(key) == 4:
                observed_arm, observed_budget = None, key[3]
            else:
                observed_arm, observed_budget = key[3], key[4]
            if (
                observed_validator == validator
                and observed_budget == budget
                and (observed_arm == arm or observed_arm is None)
            ):
                selected[(spec, candidate_id)] = value
        return selected

    v2_10 = select(mutants, "V2", 10)
    v3_10 = select(mutants, "V3", 10)
    v1 = select(mutants, "V1", 1)
    xsw10 = select(mutants, "V3+XSW", 10)
    v2_5 = select(mutants, "V2", 5)
    v3_5 = select(mutants, "V3", 5)

    confirmatory: list[dict[str, Any]] = []
    a, b = pair_rows(v3_10, v2_10, lambda k: v1.get(k) is False and k in faulty_ids)
    row = test_entry("V3@10 vs V2@10, V1-pass faulty mutants", a, b, "D005-1", "controlled mutants")
    row["eligible_n"] = sum(k in faulty_ids and v1.get(k) is False for k in v3_10.keys() & v2_10.keys())
    row["excluded_unresolved_or_missing"] = row["eligible_n"] - row["n_pairs"]
    confirmatory.append(row)

    v4_10 = select(suites, "V4", 10, "T")
    v5_10 = select(suites, "V5", 10, "T")
    v4_5 = select(suites, "V4", 5, "T")
    v5_5 = select(suites, "V5", 5, "T")
    # For ref-free runs the T arm is the targeted pool. Restrict to the pre-registered classes.
    classes = {"B2", "D1", "D2", "D3", "D4"}
    a, b = pair_rows(v5_5, v4_5, lambda k: k[1].split("/")[-1].split("_")[0] in classes)
    row = test_entry("V5@T@5 vs V4@T@5, B2 and D1-D4", a, b, "D005-2", "controlled mutants")
    row["eligible_n"] = sum(k[1].split("/")[-1].split("_")[0] in classes for k in v5_5.keys() & v4_5.keys())
    row["excluded_unresolved_or_missing"] = row["eligible_n"] - row["n_pairs"]
    confirmatory.append(row)

    # The V6 record schema is owned by run_v6_critic. Defer cleanly until its model rows exist.
    v6_rows = v6.get("models", [])
    v6_models = {r.get("candidate_id"): r for r in v6_rows}

    def v6_key(row):
        spec = row.get("spec_id", "")
        candidate_id = row.get("candidate_id", "")
        prefix = f"{spec}/"
        if spec and candidate_id.startswith(prefix):
            candidate_id = candidate_id[len(prefix) :]
        return spec, candidate_id

    v6_by_pair = {v6_key(row): row for row in v6_rows}
    v6_cohort_summary = {}
    for cohort_name, label in (("mutant", None), ("llm", "oracle_faulty"), ("llm", "oracle_equivalent")):
        rows = [
            r
            for r in v6_rows
            if r.get("cohort") == cohort_name and (label is None or r.get("label") == label)
        ]
        splits = {
            split: sum(row.get("vote_split") == split for row in rows)
            for split in ("5–0", "4–1", "3–2", "incomplete")
        }
        v6_cohort_summary[f"{cohort_name}:{label or 'all'}"] = rate_row(
            [row.get("flagged") for row in rows]
        ) | {
            "eligible_n": len(rows),
            "vote_disagreement_n": splits["4–1"] + splits["3–2"],
            "vote_disagreement_denominator": splits["5–0"] + splits["4–1"] + splits["3–2"],
            "vote_splits": splits,
        }
    if v6_rows:
        v6_controls = {}
        for control in CONTROL_CLASSES:
            rows = [r for r in v6_rows if r.get("cohort") == "control" and r.get("label") == control]
            resolved = [r for r in rows if isinstance(r.get("flagged"), bool)]
            k = sum(r["flagged"] for r in resolved)
            n = len(resolved)
            v6_controls[control] = {
                "k": k,
                "n": n,
                "unresolved": len(rows) - n,
                "rate": k / n if n else None,
                "wilson95": wilson(k, n),
            }
        control_false_alarm_rates["V6"] = v6_controls

    llm_faulty = [
        c
        for c in llm.get("candidates", [])
        if c.get("oracle_label") == "oracle_faulty" and c.get("v0_status") == "pass"
    ]
    llm_equivalent = [
        c
        for c in llm.get("candidates", [])
        if c.get("oracle_label") == "oracle_equivalent" and c.get("v0_status") == "pass"
    ]
    llm_rates = {}
    for candidate_group, cohort_name in ((llm_faulty, "faulty"), (llm_equivalent, "equivalent")):
        observations: dict[str, dict[str, bool | None]] = {}
        for candidate in candidate_group:
            grouped_records: dict[str, list[dict[str, Any]]] = {}
            for record in candidate.get("validator_results", []):
                key = record.get("validator", "")
                if key in ("V4", "V5"):
                    key += f"@{record['profile']}"
                if record.get("budget") is not None:
                    key = f"{key}@{record['budget']}"
                grouped_records.setdefault(key, []).append(record)
            per_candidate = {}
            for key, records in grouped_records.items():
                strict = tri_state(
                    records,
                    lambda r: _has_semantic_flag(candidate, r),
                    unresolved=_incomplete,
                )
                region = tri_state(
                    records,
                    lambda r: _region_only(candidate, r),
                    unresolved=_incomplete,
                )
                per_candidate[f"strict:{key}"] = strict
                per_candidate[f"region:{key}"] = region
            observations[candidate.get("candidate_id", "")] = per_candidate
        validators = sorted({v for row in observations.values() for v in row})
        llm_rates[cohort_name] = {}
        for validator in validators:
            values = [row.get(validator) for row in observations.values() if validator in row]
            resolved = [value for value in values if isinstance(value, bool)]
            k = sum(resolved)
            n = len(resolved)
            llm_rates[cohort_name][validator] = {
                "k": k,
                "n": n,
                "eligible_n": len(values),
                "unresolved": len(values) - n,
                "rate": k / n if n else None,
                "wilson95": wilson(k, n),
            }

    def llm_flag(candidate: dict[str, Any], validator: str, budget: int, profile: str) -> bool | None:
        selected = [
            row
            for row in candidate.get("validator_results", [])
            if row.get("validator") == validator
            and row.get("budget") == budget
            and row.get("profile") == profile
        ]
        if not selected:
            return None
        return tri_state(
            selected,
            lambda row: _has_semantic_flag(candidate, row),
            unresolved=_incomplete,
        )

    llm_v5_flags = {c.get("candidate_id"): llm_flag(c, "V5", 10, "T") for c in llm_faulty + llm_equivalent}
    llm_v3v2 = [
        c
        for c in llm_faulty
        if any(
            r.get("validator") == "V3" and r.get("budget") == 5 and r.get("profile") == "T"
            for r in c.get("validator_results", [])
        )
        and any(
            r.get("validator") == "V2" and r.get("budget") == 5 and r.get("profile") == "R"
            for r in c.get("validator_results", [])
        )
    ]
    if v6_rows:
        v6_a = []
        v5_b = []
        for key, v5_flag in v5_10.items():
            row = v6_by_pair.get(key)
            if (
                key in faulty_ids
                and row
                and row.get("cohort") == "mutant"
                and isinstance(row.get("flagged"), bool)
                and isinstance(v5_flag, bool)
            ):
                v6_a.append(row["flagged"])
                v5_b.append(v5_flag)
        row = test_entry("V6 vs V5@T@10 detection", v6_a, v5_b, "D005-3", "106 controlled faulty mutants")
        row["eligible_n"] = sum(key in faulty_ids for key in v5_10)
        row["excluded_unresolved_or_missing"] = row["eligible_n"] - row["n_pairs"]
        confirmatory.append(row)
    else:
        confirmatory.append(
            {"name": "V6 vs V5@T@10 detection", "status": "deferred until V6 summary is generated"}
        )

    false_alarm_rows = []
    reference_false_alarm_comparison = None
    if v6_models:
        for control in ("N1", "N2", "N3", "N4", "N5"):
            v6_control = [r for r in v6_rows if r.get("cohort") == "control" and r.get("label") == control]
            pairs = [(r, v5_10.get(v6_key(r))) for r in v6_control]
            pairs = [
                (r, v5_flag)
                for r, v5_flag in pairs
                if isinstance(r.get("flagged"), bool) and isinstance(v5_flag, bool)
            ]
            comparison = mcnemar([r["flagged"] for r, _ in pairs], [v5_flag for _, v5_flag in pairs])
            false_alarm_rows.append(
                {
                    "control": control,
                    "n": len(pairs),
                    "v6_only": comparison["b"],
                    "v5_only": comparison["c"],
                    "effect_rate_difference_v6_minus_v5": comparison["effect_rate_difference_a_minus_b"],
                }
            )
        ref_rows = [r for r in v6_rows if r.get("cohort") == "control" and r.get("label") == "REF"]
        ref_pairs = [(r, v5_10.get(v6_key(r))) for r in ref_rows]
        ref_pairs = [
            (r, v5_flag)
            for r, v5_flag in ref_pairs
            if isinstance(r.get("flagged"), bool) and v5_flag is not None
        ]
        if ref_pairs:
            reference_false_alarm_comparison = {
                "n": len(ref_pairs),
                "v6_flagged": sum(r["flagged"] for r, _ in ref_pairs),
                "v5_flagged": sum(flag for _, flag in ref_pairs),
            }
        # Pooled across control rows constitutes the fourth confirmatory test.
        flat5 = []
        flat6 = []
        for row in v6_rows:
            if row.get("cohort") == "control" and row.get("label") in ("N1", "N2", "N3", "N4", "N5"):
                k = v6_key(row)
                if isinstance(v5_10.get(k), bool) and isinstance(row.get("flagged"), bool):
                    flat5.append(v5_10[k])
                    flat6.append(row["flagged"])
        row = test_entry(
            "V6 vs V5@T@10 false alarms, pooled N1-N5 controls", flat6, flat5, "D005-4", "N1-N5 controls"
        )
        row["eligible_n"] = sum(
            r.get("cohort") == "control" and r.get("label") in ("N1", "N2", "N3", "N4", "N5") for r in v6_rows
        )
        row["excluded_unresolved_or_missing"] = row["eligible_n"] - row["n_pairs"]
        confirmatory.append(row)
    else:
        confirmatory.append(
            {
                "name": "V6 vs V5@T@10 false alarms, pooled controls",
                "status": "deferred until V6 summary is generated",
            }
        )

    # Probe comparison paired model-level summaries. Probe outputs are additional flags on V3 value-pass suites.
    a, b = pair_rows(xsw10, v3_10, lambda k: v1.get(k) is False and k in faulty_ids)
    row = test_entry("V3+XSW@10 vs V3@10, V1-pass faulty mutants", a, b, "D005-5", "controlled mutants")
    row["eligible_n"] = sum(k in faulty_ids and v1.get(k) is False for k in xsw10.keys() & v3_10.keys())
    row["excluded_unresolved_or_missing"] = row["eligible_n"] - row["n_pairs"]
    confirmatory.append(row)

    # Additional contrasts named in the Sprint 4 task are retained as exploratory
    # rows and are excluded from the frozen five-test Holm family above.
    exploratory: list[dict[str, Any]] = []
    a, b = pair_rows(v2_5, v1, faulty_ids.__contains__)
    exploratory.append(test_entry("V2@5 vs V1", a, b, "exploratory", "controlled mutants"))
    a, b = pair_rows(v3_5, v2_5, faulty_ids.__contains__)
    exploratory.append(test_entry("V3@5 vs V2@5", a, b, "exploratory", "controlled mutants"))
    llm_v3_flags = []
    llm_v2_flags = []
    for candidate in llm_v3v2:
        left = llm_flag(candidate, "V3", 5, "T")
        right = llm_flag(candidate, "V2", 5, "R")
        if isinstance(left, bool) and isinstance(right, bool):
            llm_v3_flags.append(left)
            llm_v2_flags.append(right)
    llm_v3_v2 = mcnemar(llm_v3_flags, llm_v2_flags)
    exploratory.append(
        {
            "name": "V3@5 vs V2@5, V0-passing faulty LLM candidates",
            "family": "descriptive only",
            "scope": "natural LLM candidates, sparse cohort",
            "n_pairs": llm_v3_v2["n_pairs"],
            "excluded_unresolved_or_missing": len(llm_faulty) - llm_v3_v2["n_pairs"],
            "b": llm_v3_v2["b"],
            "c": llm_v3_v2["c"],
            "effect_rate_difference_a_minus_b": llm_v3_v2["effect_rate_difference_a_minus_b"],
            "exact_p": None,
            "note": "No p-value is reported for the sparse natural-fault cohort.",
        }
    )
    # T@10 was requested as a secondary budget sensitivity view.
    a, b = pair_rows(v5_10, v4_10, lambda k: k[1].split("/")[-1].split("_")[0] in classes)
    exploratory.append(
        test_entry("V5@T@10 vs V4@T@10, B2 and D1-D4", a, b, "exploratory", "controlled mutants")
    )
    # Keep the frozen multiplicity family at five even before the two V6 tests
    # exist. A pending hypothesis is assigned p=1 for conservative step-down values.
    family_p = [r.get("exact_p", 1.0) for r in confirmatory]
    adjusted = holm_adjust(family_p)
    for row, adjusted_p in zip(confirmatory, adjusted):
        row["holm_adjusted_p"] = adjusted_p
        row[
            "shared_spec_dependence_note"
        ] = "Mutants from one specification share specification, template, and reference. Treat paired-test inference as benchmark-specific."
        if "exact_p" not in row:
            row["holm_status"] = "provisional conservative adjustment using p=1 for deferred tests"

    pareto = []
    for validator, budget in SOLVER_VARIANTS:
        candidate_values = [
            value
            for key, value in mutants.items()
            if key[2] == validator and key[-1] == budget and key[:2] in faulty_ids
        ]
        vals = [value for value in candidate_values if isinstance(value, bool)]
        measured = [
            r
            for r in mutant_raw
            if r.get("record_type") == "validator"
            and r.get("validator") == validator
            and r.get("budget") == budget
            and (r.get("spec_id"), r.get("candidate_id")) in faulty_ids
        ]
        if vals:
            pareto.append(
                {
                    "validator": validator,
                    "cohort": "controlled mutants",
                    "budget": budget,
                    "detected": sum(vals),
                    "n": len(vals),
                    "eligible_n": len(candidate_values),
                    "unresolved": len(candidate_values) - len(vals),
                    "recall": sum(vals) / len(vals),
                    "solver_calls": sum(
                        r.get("candidate_solves", 0) + r.get("reference_solves", 0) for r in measured
                    ),
                    "latency_s": sum(r.get("wall_time_s", 0) for r in measured),
                }
            )

    # V3+W is an OR decision at model level. W records already obey the
    # registered value-pass instance gate; costs below sum observed V3 and W calls.
    w10 = select(mutants, "W@T", 10)
    v3w_states = []
    for k in sorted(faulty_ids & v3_10.keys()):
        left, right = v3_10[k], w10.get(k)
        state = True if left is True or right is True else (None if left is None or right is None else False)
        v3w_states.append(state)
    v3w_pairs = [value for value in v3w_states if isinstance(value, bool)]
    v3w_detected = sum(v3w_pairs)
    v3w_records = [
        r
        for r in mutant_raw
        if r.get("record_type") == "validator"
        and (r.get("spec_id"), r.get("candidate_id")) in faulty_ids
        and r.get("budget") == 10
        and r.get("validator") in ("V3", "W@T")
    ]
    pareto.append(
        {
            "validator": "V3 + W (OR)",
            "cohort": "controlled mutants",
            "budget": 10,
            "detected": v3w_detected,
            "n": len(v3w_pairs),
            "eligible_n": len(v3w_states),
            "unresolved": len(v3w_states) - len(v3w_pairs),
            "recall": v3w_detected / len(v3w_pairs) if v3w_pairs else None,
            "solver_calls": sum(
                r.get("candidate_solves", 0) + r.get("reference_solves", 0) for r in v3w_records
            ),
            "latency_s": sum(r.get("wall_time_s", 0) for r in v3w_records),
            "cost_usd": None,
            "note": "W runs on its recorded value-pass instance gate. Model-level outcome is any V3 or W flag.",
        }
    )
    for validator in ("V4", "V5"):
        for budget in (5, 10):
            candidate_values = [
                x
                for (spec, cid, v, arm, n), x in suites.items()
                if v == validator and arm == "T" and n == budget and (spec, cid) in faulty_ids
            ]
            vals = [x for x in candidate_values if isinstance(x, bool)]
            raw_suites = [
                r
                for r in ref_free_raw
                if r.get("record_type") == "suite"
                and r.get("validator") == validator
                and r.get("arm") == "T"
                and r.get("budget") == budget
                and (r.get("spec_id"), r.get("candidate_id")) in faulty_ids
            ]
            if vals:
                pareto.append(
                    {
                        "validator": validator,
                        "cohort": "controlled mutants",
                        "budget": budget,
                        "detected": sum(vals),
                        "n": len(vals),
                        "eligible_n": len(candidate_values),
                        "unresolved": len(candidate_values) - len(vals),
                        "recall": sum(vals) / len(vals),
                        "solver_calls": sum(r.get("solver_calls", 0) for r in raw_suites),
                        "latency_s": sum(r.get("wall_time_s", 0) for r in raw_suites),
                    }
                )
    if v6_models:
        for cohort, keys, v5, measured in (
            (
                "controlled mutants",
                sorted(faulty_ids),
                v5_10,
                [
                    row
                    for row in ref_free_raw
                    if row["validator"] == "V5"
                    and row["arm"] == "T"
                    and row["budget"] == 10
                    and (row["spec_id"], row["candidate_id"]) in faulty_ids
                ],
            ),
            (
                "faulty LLM candidates",
                [(row["spec_id"], row["candidate_id"]) for row in llm_faulty],
                {
                    (row["spec_id"], row["candidate_id"]): llm_v5_flags[row["candidate_id"]]
                    for row in llm_faulty
                },
                [
                    result
                    for row in llm_faulty
                    for result in row["validator_results"]
                    if result["validator"] == "V5" and result["profile"] == "T" and result["budget"] == 10
                ],
            ),
        ):
            critic_rows = [v6_by_pair.get(key, {}) for key in keys]
            routed_rows = [v6_by_pair.get(key, {}) for key in keys if v5.get(key) is False]
            for name, outcomes, priced, solver_calls in (
                ("V6", [row.get("flagged") for row in critic_rows], critic_rows, 0),
                (
                    "V5 + V6 (OR gate)",
                    [_cascade_flag(v5.get(key), row) for key, row in zip(keys, critic_rows, strict=True)],
                    routed_rows,
                    sum(row["solver_calls"] for row in measured),
                ),
            ):
                counts = rate_row(outcomes)
                pareto.append(
                    {
                        "validator": name,
                        "cohort": cohort,
                        "budget": None,
                        "detected": counts["k"],
                        "n": counts["n"],
                        "eligible_n": len(keys),
                        "unresolved": counts["unresolved"],
                        "recall": counts["rate"],
                        "solver_calls": solver_calls,
                        "v6_api_requests": 5 * len(priced),
                        "cost_usd": _batch_cost(priced),
                        "latency_s": None,
                        "note": (
                            "Routed API cost estimated from the observed V6 usage of V5 passes."
                            if name != "V6"
                            else "Per-model API usage priced at the batch list rates."
                        ),
                    }
                )
        control_false_alarm_rates["V5 + V6 (OR gate)"] = {
            label: rate_row([_cascade_flag(v5_10.get(key), v6_by_pair.get(key, {})) for key in keys])
            for label, keys in control_keys.items()
        }
        for row in pareto:
            if row["cohort"] != "faulty LLM candidates":
                continue
            name = row["validator"]
            equivalents = [(c["spec_id"], c["candidate_id"]) for c in llm_equivalent]
            row["equivalent_false_alarms"] = rate_row(
                [
                    v6_by_pair.get(key, {}).get("flagged")
                    if name == "V6"
                    else _cascade_flag(llm_v5_flags.get(key[1]), v6_by_pair.get(key, {}))
                    for key in equivalents
                ]
            )
    else:
        pareto.append(
            {
                "validator": "V6",
                "cohort": "all planned models",
                "budget": None,
                "detected": None,
                "n": None,
                "recall": None,
                "solver_calls": None,
                "latency_s": None,
                "cost_usd": None,
                "note": "Full V6 summary unavailable in pre-V6 replay.",
            }
        )
        pareto.append(
            {
                "validator": "V5 + V6 (OR gate)",
                "cohort": "faulty models",
                "budget": None,
                "detected": None,
                "n": None,
                "recall": None,
                "solver_calls": None,
                "latency_s": None,
                "cost_usd": None,
                "note": "V6 values pending full batch summary.",
            }
        )
    for row in pareto:
        validator, budget = row["validator"], row.get("budget")
        metrics_key = f"{validator}@{budget}" if budget is not None else validator
        row["per_control_false_alarm_rates"] = (
            control_false_alarm_rates.get(metrics_key, {}) if row["cohort"] == "controlled mutants" else {}
        )
        if row["cohort"] == "controlled mutants" and row.get("latency_s") is not None:
            row["cost_usd"] = 0.0  # Solver runs record calls and time; they incur no LLM API charge.
    _pareto_frontier(pareto)
    return {
        "protocol": "D-005 protocol-v1",
        "inference_note": "Exact paired McNemar tests use model-level outcomes aggregated as any detection across registered replicates. Models sharing a specification are dependent, so results are benchmark-specific.",
        "confirmatory_family": "D-005's five pre-registered comparisons",
        "confirmatory_tests": confirmatory,
        "exploratory_comparisons": exploratory,
        "control_false_alarm_comparisons": false_alarm_rows,
        "descriptive_control_false_alarm_rates": control_false_alarm_rates,
        "reference_false_alarm_comparison": reference_false_alarm_comparison,
        "h2c": h2c,
        "pareto": pareto,
        "input_status": {"g2": bool(g2), "ref_free": bool(rf), "llm_full": bool(llm), "v6": bool(v6_models)},
        "v6_status": "available" if v6_models else "skipped: no V6 summary",
        "natural_llm": {
            "oracle_faulty_v0_passing": len(llm_faulty),
            "equivalent_v0_passing": len(llm_equivalent),
            "v0_failures": sum(c.get("v0_status") != "pass" for c in llm.get("candidates", [])),
            "unresolved": sum(c.get("oracle_label") == "unresolved" for c in llm.get("candidates", [])),
            "candidate_level_rates": llm_rates,
        },
        "v6_cohort_summary": v6_cohort_summary,
        "source_costs": {
            "mutants": g2.get("cost", {}),
            "ref_free": rf.get("metrics", {}).get("cost", {}),
            "v6": v6.get("accounting", {}),
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Pre-registered statistical and cost–recall summary",
        "",
        f"{report['protocol']}. {report['inference_note']}",
        "",
        "## Confirmatory paired tests",
        "",
        "| Comparison | Resolved / eligible | b | c | Effect (A−B) | Exact p | Holm p |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in report["confirmatory_tests"]:
        if "exact_p" not in r:
            lines.append(f"| {r['name']} | — | — | — | — | {r['status']} | {r['holm_adjusted_p']:.6g}* |")
        else:
            lines.append(
                f"| {r['name']} | {r['n_pairs']}/{r['eligible_n']} | {r['b']} | {r['c']} | "
                f"{r['effect_rate_difference_a_minus_b']:.3f} | {r['exact_p']:.6g} | {r['holm_adjusted_p']:.6g} |"
            )
    lines += [
        "",
        "## Cost–latency–recall–false-alarm Pareto table",
        "",
        "Each solver row sums calls and recorded wall time over the faulty models and their four replicates. "
        "USD covers LLM API usage. Frontier comparisons require complete, comparable measures, and use each "
        "control type's strict false-alarm rate as its own dimension.",
        "",
        "| Validator | Cohort | Budget | Detected / resolved | Recall | Strict false alarms | Region-only N3 | "
        "Solver calls | Wall time (s) | API cost (USD) | Frontier |",
        "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|",
    ]
    for r in report["pareto"]:
        recall = f"{r['recall']:.3f}" if isinstance(r.get("recall"), (int, float)) else "—"
        controls = r.get("per_control_false_alarm_rates", {})
        control_text = (
            " · ".join(f"{name} {metric['k']}/{metric['n']}" for name, metric in controls.items()) or "—"
        )
        if metrics := r.get("equivalent_false_alarms"):
            control_text = f"Oracle-equivalent {metrics['k']}/{metrics['n']}"
        budget = r.get("budget") or "—"
        calls = f"{r['solver_calls']:,}" if r.get("solver_calls") is not None else "—"
        latency = f"{r['latency_s']:.2f}" if r.get("latency_s") is not None else "—"
        usd = f"{r['cost_usd']:.6f}" if r.get("cost_usd") is not None else "—"
        frontier = {True: "Yes", False: "Dominated", None: "—"}[r["pareto_frontier"]]
        coverage = f"{r['detected']}/{r['n']}" if r.get("n") is not None else "—"
        region = controls.get("N3", {}).get("region_only", "—")
        lines.append(
            f"| {r['validator']} | {r['cohort']} | {budget} | {coverage} | {recall} | {control_text} | "
            f"{region} | {calls} | {latency} | {usd} | {frontier} |"
        )
    if (batch_latency := report["source_costs"]["v6"].get("batch_latency_s")) is not None:
        lines.extend(
            (
                "",
                f"The full V6 batch took {batch_latency:.3f} s at the provider. "
                "The API supplies elapsed time for the batch as a whole.",
            )
        )
    lines += [
        "",
        "## Additional comparisons outside the Holm family",
        "",
        "| Comparison | n | b | c | Effect (A−B) | Exact p |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in report["exploratory_comparisons"]:
        effect = (
            f"{r['effect_rate_difference_a_minus_b']:.3f}"
            if r.get("effect_rate_difference_a_minus_b") is not None
            else "—"
        )
        p_value = f"{r['exact_p']:.6g}" if isinstance(r.get("exact_p"), (int, float)) else "—"
        lines.append(f"| {r['name']} | {r['n_pairs']} | {r['b']} | {r['c']} | {effect} | {p_value} |")
    natural = report["natural_llm"]
    lines += [
        "",
        "## Natural LLM cohort",
        "",
        f"Among the V0 passes, the oracle found {natural['oracle_faulty_v0_passing']} faulty candidates "
        f"and {natural['equivalent_v0_passing']} provisionally equivalent candidates. "
        f"V0 failed for {natural['v0_failures']} candidates. The oracle left {natural['unresolved']} unresolved. "
        "The JSON reports model-level rates and Wilson 95% intervals.",
    ]
    if report["input_status"]["v6"]:
        lines += [
            "",
            "## V6 pooled LLM results",
            "",
            "| Label | k/n | Wilson 95% | Vote split disagreement |",
            "|---|---:|---:|---:|",
        ]
        for key in ("llm:oracle_faulty", "llm:oracle_equivalent"):
            value = report["v6_cohort_summary"].get(key, {})
            interval = value.get("wilson95")
            ci = f"[{interval[0]:.3f}, {interval[1]:.3f}]" if interval else "—"
            disagreement = (
                f"{value.get('vote_disagreement_n',0)}/{value.get('vote_disagreement_denominator',0)}"
            )
            lines.append(
                f"| {key.split(':')[1]} | {value.get('k','—')}/{value.get('n','—')} | {ci} | {disagreement} |"
            )
    h2c = report["h2c"]
    det = h2c["faulty_detection"]
    overhead = h2c["solver_overhead"]
    lines += [
        "",
        "## H2c incremental probe results",
        "",
        f"At N=10, X/S/W added {det['incremental_detection_candidates']} detected mutant model "
        f"and {det['incremental_detection']} detected candidate-replicate suites. "
        f"Across the paired suites, the probes added {overhead['added_solver_calls']:,} solver calls "
        f"and {overhead['added_wall_seconds']:.2f} recorded wall seconds. "
        "The JSON lists each control's strict and region-only counts.",
        "",
    ]
    if any("exact_p" not in row for row in report["confirmatory_tests"]):
        lines += [
            "Deferred comparisons enter the provisional Holm adjustment at p=1. "
            "An asterisk marks these placeholder values.",
            "",
        ]
    lines += ["## V6 status", "", report["v6_status"], ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT)
    args = parser.parse_args()
    report = build_report()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "stats_summary.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    (args.output_dir / "stats_summary.md").write_text(render_markdown(report))
    print(f"Wrote {args.output_dir/'stats_summary.md'}")
    print(
        f"Confirmatory tests: {sum('exact_p' in x for x in report['confirmatory_tests'])}/5 currently calculable; V6 {report['v6_status']}"
    )


if __name__ == "__main__":
    main()
