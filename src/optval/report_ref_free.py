"""Descriptive tables for the Sprint 3A benchmark (D-005)."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Iterable

from optval.ref_free_experiment import suite_status
from optval.report_mutants import CLASSES, CONTROL_CLASSES, md, pct
from optval.types import CheckStatus


def _wilson(k: int, n: int) -> list[float] | None:
    if n == 0:
        return None
    p, z = k / n, 1.959963984540054
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [max(0.0, center - half), min(1.0, center + half)]


def _counts(statuses: Iterable[str]) -> dict:
    counts = Counter(statuses)
    flagged, unresolved, contract = (counts[s.value] for s in
                                     (CheckStatus.FLAG, CheckStatus.UNRESOLVED, CheckStatus.CONTRACT_FAIL))
    total = sum(counts.values())
    resolved = total - unresolved - contract
    return {"flagged": flagged, "resolved": resolved, "total": total, "unresolved": unresolved,
            "contract_fail": contract, "skipped": counts[CheckStatus.SKIP.value],
            "rate": flagged / resolved if resolved else None}


def _metric(rows: list[tuple[str, dict]], *, faulty: bool) -> dict:
    grouped: dict[str, list[str]] = defaultdict(list)
    for key, row in rows:
        grouped[key].append(row["status"])
    reps = _counts(row["status"] for _, row in rows)
    models = _counts(suite_status(statuses) for statuses in grouped.values())
    models["wilson95"] = _wilson(models["flagged"], models["resolved"])
    return {
        "replicates": reps, "models": models, "raw_alerts": sum(row["raw_alerts"] for _, row in rows),
        "confirmed_decision_errors": reps["flagged"] if faulty else 0,
        "false_alarms": 0 if faulty else reps["flagged"], "region_only": 0,
        "unresolved_instances": sum(row["unresolved_instances"] for _, row in rows),
        "contract_fail_instances": sum(row["contract_instances"] for _, row in rows),
    }


def aggregate(results: dict[str, dict], specs: list[str], budgets: tuple[int, ...]) -> dict:
    """Use published G2 labels only after both validators have run."""
    classes = defaultdict(list)
    controls = defaultdict(list)
    by_spec = defaultdict(list)
    quality = {}
    costs = Counter()
    for key, entry in sorted(results.items()):
        costs.update(entry["cost"])
        if entry["quality"] is not None:
            quality[key] = entry["quality"]
        for row in entry["suites"]:
            cell = (row["validator"], f"{row['arm']}@{row['budget']}")
            if entry["label"] == "faulty":
                classes[(*cell, entry["error_class"])].append((key, row))
                by_spec[(*cell, entry["spec_id"])].append((key, row))
            elif entry["kind"] in ("control", "reference"):
                controls[(*cell, entry["error_class"] or "REF")].append((key, row))
    methods = ("V4", "V5")
    cols = [f"{arm}@{n}" for arm in ("R", "T") for n in budgets]

    def table(source: dict, groups: Iterable[str], *, faulty: bool) -> dict:
        return {v: {label: {col: _metric(source.get((v, col, label), []), faulty=faulty) for col in cols}
                    for label in groups} for v in methods}

    return {
        "classes": table(classes, CLASSES, faulty=True),
        "specs": table(by_spec, specs, faulty=True),
        "controls": table(controls, CONTROL_CLASSES, faulty=False),
        "quality": quality,
        "cost": {
            **costs, "reference_solves": 0, "unique_solver_calls": costs["base_calls"] + costs["v4_extra_calls"],
            "V4_solver_calls": costs["base_calls"] + costs["v4_extra_calls"], "V5_solver_calls": costs["base_calls"],
        },
    }


def _rate(metric: dict) -> str:
    r = metric["replicates"]
    result = pct(r["flagged"], r["resolved"])
    if r["unresolved"] or r["contract_fail"]:
        result += f" · {r['unresolved']} U, {r['contract_fail']} C"
    return result


def _control_rate(metric: dict) -> str:
    r = metric["replicates"]
    result = f"{r['flagged']}/{r['resolved']}"
    if r["unresolved"] or r["contract_fail"]:
        result += f" · {r['unresolved']} U, {r['contract_fail']} C"
    return result


def render(summary: dict) -> str:
    budgets = summary["budgets"]
    cols = [f"{arm}@{n}" for arm in ("R", "T") for n in budgets]
    largest = f"@{max(budgets)}"
    cost = summary["metrics"]["cost"]
    controls = summary["metrics"]["controls"]
    text = [
        "# Sprint 3A reference-free benchmark",
        f"Run `{summary['run_id']}` with {summary['mutants']} oracle-faulty mutants and {summary['controls']} "
        f"reference or control models across {len(summary['specs'])} specifications. Labels are from G2 "
        f"run `{summary['ground_truth_run']}`. The run used {summary['jobs']} workers and {summary['solver']}.",
        "R uses random eval instances. T uses the applicable P1–P7 profiles with a rotated start. Columns report "
        "resolved candidate × replicate pairs with at least one flag. Replicates of the same model are dependent. "
        "U marks unresolved pairs and C marks contract failures. Both are excluded from rate denominators. "
        "Summary JSON also reports model-level counts and Wilson intervals for detection on at least one replicate.",
    ]
    for method in ("V4", "V5"):
        cells = summary["metrics"]["classes"][method]
        text.extend((f"## {method} class-wise detection",
                     md(["Class", *cols], [[c, *(_rate(cells[c][col]) for col in cols)] for c in CLASSES])))
    text.extend(("## Detection by specification at the largest budget",
                 md(["Specification", "V4 R" + largest, "V4 T" + largest, "V5 R" + largest, "V5 T" + largest],
                    [[spec, *(_rate(summary["metrics"]["specs"][v][spec][arm + largest])
                              for v in ("V4", "V5") for arm in ("R", "T"))] for spec in summary["specs"]]),
                 "## False alarms at the largest budget",
                 "N3 applies to F2-base. Any V4 or V5 flag on N3 counts as a false alarm. Counts for all budgets "
                 "and each control model are in the summary JSON.",
                 md(["Control", "Models", "V4 R" + largest, "V4 T" + largest, "V5 R" + largest, "V5 T" + largest],
                    [[c, controls["V4"][c]["R" + largest]["models"]["total"],
                      *(_control_rate(controls[v][c][arm + largest]) for v in ("V4", "V5") for arm in ("R", "T"))]
                     for c in CONTROL_CLASSES]),
                 "## Solver calls and runtime",
                 f"V4 used {cost['V4_solver_calls']:,} solver calls including {cost['v4_extra_calls']:,} additional "
                 f"calls for the relations. V5 used the {cost['V5_solver_calls']:,} shared base calls and "
                 f"{cost['v5_extra_s']:.2f} s of summed audit time. The combined run used "
                 f"{cost['unique_solver_calls']:,} unique calls, with {cost['reference_solves']} separate reference "
                 f"solves. End-to-end wall time was **{summary['wall_time_s']:.1f} s**.",
                 "## Benchmark checks",
                 "\n".join(f"- {'PASS' if ok else 'FAIL'} {name}" for name, ok in summary["checks"].items())))
    if summary["control_issues"]:
        text.extend(("## Control findings", "\n".join(f"- {item}" for item in summary["control_issues"])))
    return "\n\n".join(text) + "\n"
