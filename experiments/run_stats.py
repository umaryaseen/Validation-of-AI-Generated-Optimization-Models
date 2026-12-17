"""Build the pre-registered paired-test and cost/recall report from saved runs.

Offline replay only: the script reads the saved archives and summaries and makes no solver or API call.

Inputs (read-only):
    results/mutants/runs.jsonl, reference_cache.json   G2 run (V0-V3, probes X, S, W; reference cache)
    results/ref_free_mutants/runs.jsonl                Sprint 3A run (V4, V5)
    results/llm_full/summary.json                      held-out LLM cohort
    results/v6_critic/summary.json                     V6 critic batch
    results/or10_diagnosis/report.json                 optional: post-freeze adjudication of three V4 subchecks

Cost units (OR-19). The draft charged one candidate and one reference solve per instance comparison and summed the
recorded times, including the reference time reused from the cache. The report keeps that *draft* convention for
traceability and adds physical counts: candidate solves including integer polishing, online probe (or V4
transformation) solves, reference-cache lookups, hits and construction solves, and summed compute time (solve wall
time plus model build). Summed compute time is not end-to-end latency: configurations share solves inside one parallel
run, so per-configuration elapsed time is not identifiable from the archive.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence
from optval.llm.reporting import _has_semantic_flag, _region_only, _resolved_for_rate, _validator_key
from optval.report_mutants import CLASSES, CONTROL_CLASSES
from optval.stats_h2c import n3_probe_evidence, summarize_h2c

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "final"
SPECS = ("F1-base", "F1-a", "F1-b", "F1-c", "F2-base", "F2-a", "F2-b", "F2-c")
BUDGETS = (1, 5, 10, 25)
PROBE_BUDGETS = (1, 5, 10)
PROBE_VARIANTS = ("V2+X", "V2+XSW", "V3+X", "V3+XSW")
# Registered search space of the cost-recall frontier (OR-18): every executed reference-based configuration of the
# D-005 grid (probes are capped at N = 10 by the protocol) and the two pre-registered reference-free budgets.
SOLVER_VARIANTS = (
    ("V0", 1),
    ("V1", 1),
    *((validator, n) for validator in ("V2", "V3") for n in BUDGETS),
    *((validator, n) for validator in PROBE_VARIANTS for n in PROBE_BUDGETS),
)
REF_FREE_VARIANTS = tuple((validator, n) for validator in ("V4", "V5") for n in (5, 10))
# Executed configurations outside the registered grid, used as a sensitivity check of frontier membership.
EXTENDED_SOLVER_VARIANTS = tuple(("V0", n) for n in BUDGETS[1:])
EXTENDED_REF_FREE_VARIANTS = tuple(
    (validator, arm, n)
    for validator in ("V4", "V5")
    for arm in ("R", "T")
    for n in BUDGETS
    if not (arm == "T" and n in (5, 10))
)
SEARCH_SPACE_NOTE = (
    "Registered search space: V0 at N=1, V1, V2 and V3 at N in {1, 5, 10, 25}, V2/V3 with X or XSW at N in "
    "{1, 5, 10} (the protocol caps probes at 10), the derived V3+W (OR) at N=10, and V4 and V5 on the targeted arm "
    "at N in {5, 10}. Probe-only rows (X, S, W alone) are excluded because the probes run only where the value "
    "comparison passes, so they are not stand-alone validators. V6 and the V5->V6 cascade are listed with their API "
    "cost but not ranked: their time is provider batch time, not solver compute, and the cascade's coverage is "
    "conditional on V5. Extended sensitivity: V0 at N in {5, 10, 25} and V4/V5 on both arms at the other budgets."
)
REGION_ONLY_NOTE = (
    "Primary frontiers do not treat N3 region-only alerts as an objective: D-005 reports region-only discrepancies "
    "in their own column, not as false alarms. The '+r.o.' frontiers add the N3 region-only model alert as one "
    "more objective to minimise."
)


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


COST_CONVENTIONS: dict[str, tuple[str, str]] = {
    "draft": ("draft_calls", "draft_seconds"),
    "warm": ("warm_calls", "warm_compute_s"),
    "cold": ("cold_calls", "cold_compute_s"),
}
FRONTIER_VARIANTS = ("draft", "warm", "cold", "warm+r.o.", "cold+r.o.")


def frontier_axes(row: dict[str, Any], variant: str) -> tuple[float, ...] | None:
    """Objective vector of one row (all minimised) or None if the row cannot be ranked.

    A row is ranked only with complete coverage (resolved n equal to the eligible n), solver costs in the requested
    convention, a known API cost, and resolved strict false-alarm rates for every control type.
    """
    convention, _, extra = variant.partition("+")
    costs = row.get("costs")
    controls = row.get("per_control_false_alarm_rates") or {}
    if (
        costs is None
        or row.get("n") is None
        or row.get("n") != row.get("eligible_n")
        or row.get("recall") is None
        or row.get("cost_usd") is None
        or not all(
            controls.get(key, {}).get("unresolved") == 0 and controls[key].get("rate") is not None
            for key in CONTROL_CLASSES
        )
    ):
        return None
    calls_key, seconds_key = COST_CONVENTIONS[convention]
    axes = (costs[calls_key], costs[seconds_key], row["cost_usd"], -row["recall"])
    axes += tuple(controls[key]["rate"] for key in CONTROL_CLASSES)
    if extra == "r.o.":
        axes += (controls.get("N3", {}).get("region_only", 0),)
    return axes


def frontier_membership(rows: Sequence[dict[str, Any]], variant: str) -> list[bool | None]:
    """Pareto membership within the same cohort and denominator: True on the frontier, False dominated, None not
    ranked. Rows with identical objective vectors do not dominate each other."""
    coordinates = [frontier_axes(row, variant) for row in rows]
    out: list[bool | None] = []
    for row, axes in zip(rows, coordinates, strict=True):
        if axes is None:
            out.append(None)
            continue
        out.append(
            not any(
                peer is not None
                and other["cohort"] == row["cohort"]
                and other["n"] == row["n"]
                and peer != axes
                and all(a <= b for a, b in zip(peer, axes, strict=True))
                for other, peer in zip(rows, coordinates, strict=True)
            )
        )
    return out


def _pareto_frontier(rows: list[dict[str, Any]]) -> None:
    """Attach frontier membership under every convention; ``pareto_frontier`` is the primary (warm-cache) one."""
    memberships = {variant: frontier_membership(rows, variant) for variant in FRONTIER_VARIANTS}
    for index, row in enumerate(rows):
        row["frontier"] = {variant: memberships[variant][index] for variant in FRONTIER_VARIANTS}
        row["pareto_frontier"] = row["frontier"]["warm"]


def frontier_names(rows: Iterable[dict[str, Any]], variant: str) -> list[str]:
    return [row["config"] for row in rows if row.get("frontier", {}).get(variant) is True]


def sign_flip_p(differences: Sequence[int]) -> tuple[int, int]:
    """Exact two-sided sign-flip permutation test of a zero mean over independent units.

    Returns (k, 2**m): k sign assignments of the m unit-level differences reach an absolute sum at least as large as
    the observed one. Units with a zero difference contribute both signs, as in the full permutation set.
    """
    observed = abs(sum(differences))
    k = sum(
        abs(sum(sign * d for sign, d in zip(signs, differences))) >= observed
        for signs in itertools.product((1, -1), repeat=len(differences))
    )
    return k, 2 ** len(differences)


def paired_keys(
    left: dict[tuple[Any, ...], bool | None],
    right: dict[tuple[Any, ...], bool | None],
    predicate: Callable[[tuple[Any, ...]], bool] = lambda _k: True,
) -> list[tuple[tuple[Any, ...], bool, bool]]:
    """``pair_rows`` with the model keys kept (same order and selection)."""
    common = sorted(
        k
        for k in left.keys() & right.keys()
        if predicate(k) and isinstance(left[k], bool) and isinstance(right[k], bool)
    )
    return [(k, left[k], right[k]) for k in common]


def spec_effects(pairs: Sequence[tuple[tuple[Any, ...], bool, bool]]) -> dict[str, dict[str, int]]:
    """Discordant counts per specification: b (A only), c (B only) and the net difference b - c."""
    out = {spec: {"b": 0, "c": 0, "pairs": 0} for spec in SPECS}
    for key, a, b in pairs:
        cell = out[key[0]]
        cell["pairs"] += 1
        cell["b"] += int(a and not b)
        cell["c"] += int(b and not a)
    for cell in out.values():
        cell["net"] = cell["b"] - cell["c"]
    return out


def classify_v0(candidate: dict[str, Any]) -> str:
    """V0 outcome of one held-out candidate in the hierarchy of OR-14 (contract failures split by cause)."""
    status = candidate.get("v0_status")
    detail = str(((candidate.get("v0") or {}).get("record") or {}).get("detail", ""))
    if status == "pass":
        return "optimal"
    if status == "infeasible":
        return "proven_infeasible"
    if status == "runtime_error":
        return "contract_fail:runtime"
    if status == "sandbox_import_fail":
        if "source check rejected import" in detail:
            return "contract_fail:prohibited_import"
        if "cannot import name" in detail:
            return "contract_fail:missing_imported_name"
        return "contract_fail:import_other"
    return f"other:{status}"


# ---------------------------------------------------------------------------------------------------------------------
# Archive replay for the cost accounting (OR-19) and the probe miss attribution (OR-06)
# ---------------------------------------------------------------------------------------------------------------------


def scan_mutant_archive(path: Path) -> tuple[list[dict[str, Any]], dict[tuple[str, str, str], dict[str, Any]]]:
    """One pass over the G2 archive.

    Returns the validator and oracle-verdict rows in full, and a compact view of every eval solve record keyed by
    (spec, candidate, instance): candidate solver calls and seconds (solve wall time plus build, polishing included),
    the value-comparison alerts and, where probes ran, each probe's calls, seconds and outcome.
    """
    rows: list[dict[str, Any]] = []
    solves: dict[tuple[str, str, str], dict[str, Any]] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not ('"validator"' in line or '"oracle_verdict"' in line or ('"solve"' in line and '"eval"' in line)):
                continue
            record = json.loads(line)
            kind = record.get("record_type")
            if kind in ("validator", "oracle_verdict"):
                rows.append(record)
            elif kind == "solve" and record.get("purpose") == "eval":
                candidate = record["candidate"]
                probes = record.get("probes") or {}
                solves[(record["spec_id"], record["candidate_id"], record["instance_id"])] = {
                    "instance_hash": record["instance_hash"],
                    "calls": int(candidate["solver_calls"]),
                    "seconds": float(candidate["wall_time_s"]) + float(candidate.get("build_time_s") or 0.0),
                    "alerts": [alert["alert_type"] for alert in record.get("alerts", [])],
                    "probes": {
                        name: {
                            "calls": int(probe["solver_calls"]),
                            "seconds": float(probe["wall_time_s"]),
                            "na": bool(probe["na"]),
                            "flagged": bool(probe["flagged"]),
                            "unresolved": bool(probe["unresolved"]),
                            "sub": sorted(key for key, value in probe["sub"].items() if value),
                        }
                        for name, probe in probes.items()
                    },
                }
    return rows, solves


def scan_ref_free_archive(path: Path) -> tuple[list[dict[str, Any]], dict[tuple[str, str, str], dict[str, Any]]]:
    """One pass over the Sprint 3A archive: suite rows in full and per-instance solve costs of V4 and V5."""
    suites: list[dict[str, Any]] = []
    costs: dict[tuple[str, str, str], dict[str, Any]] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if '"suite"' not in line and '"eval"' not in line:
                continue
            record = json.loads(line)
            kind = record.get("record_type")
            if kind == "suite":
                suites.append(record)
            elif kind == "eval":
                base = record["base"]
                v4_seconds = 0.0
                for check in record["V4"]["checks"]:
                    if transformed := check.get("transformed"):
                        v4_seconds += float(transformed["wall_time_s"]) + float(transformed.get("build_time_s") or 0.0)
                    if isinstance(witness := check.get("witness"), dict):
                        v4_seconds += float(witness.get("wall_time_s") or 0.0)
                v4_calls = int(record["cost"]["v4_extra_calls"])
                if v4_calls != sum(int(check["solver_calls"]) for check in record["V4"]["checks"]):
                    raise ValueError(f"V4 calls of {record['candidate_id']} on {record['instance_id']} do not add up")
                costs[(record["spec_id"], record["candidate_id"], record["instance_id"])] = {
                    "base_calls": int(base["solver_calls"]),
                    "base_seconds": float(base["wall_time_s"]) + float(base.get("build_time_s") or 0.0),
                    "v4_calls": v4_calls,
                    "v4_seconds": v4_seconds,
                    "v5_seconds": float(record["cost"]["v5_extra_s"]),
                }
    return suites, costs


def load_reference_cache(path: Path) -> dict[tuple[str, str], tuple[int, float]]:
    """Solver calls and seconds (solve wall time plus build) of every cached reference entry, keyed by
    (cache spec key, instance hash); probe entries use the keys ``<spec>#P`` and ``<spec>#W<k>``."""
    entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
    return {
        (entry["spec_id"], entry["instance_hash"]): (
            int(entry["record"]["solver_calls"]),
            float(entry["record"]["wall_time_s"]) + float(entry["record"].get("build_time_s") or 0.0),
        )
        for entry in entries
    }


def _close(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def solver_config_cost(
    base_rows: Sequence[dict[str, Any]],
    probe_rows: Sequence[dict[str, Any]],
    solves: dict[tuple[str, str, str], dict[str, Any]],
    cache: dict[tuple[str, str], tuple[int, float]],
) -> dict[str, Any]:
    """Cost of one reference-based configuration over a cohort, in every convention.

    ``base_rows`` are the V0-V3 validator rows (one per model and replicate) and ``probe_rows`` the X/S/W rows of the
    same models, arm and budget. The reference cache is shared by all candidates of a specification, so its
    construction cost counts each distinct entry once; a probe reads ``<spec>#P`` (X) or the witnesses ``<spec>#W<k>``
    (W) only where it ran (not ``na``).
    """
    witnesses = 1 + max(int(key.rsplit("#W", 1)[1]) for key, _ in cache if "#W" in key)
    logical = physical = lookups = probe_calls = 0
    candidate_seconds = reused_seconds = probe_seconds = 0.0
    entries: dict[tuple[str, str], tuple[int, float]] = {}
    for row in base_rows:
        spec, candidate = row["spec_id"], row["candidate_id"]
        for instance in row["instance_ids"]:
            solve = solves[(spec, candidate, instance)]
            logical += 1
            physical += solve["calls"]
            candidate_seconds += solve["seconds"]
            if row["reference_solves"]:
                key = (spec, solve["instance_hash"])
                lookups += 1
                reused_seconds += cache[key][1]
                entries[key] = cache[key]
    for row in probe_rows:
        probe = row["validator"].split("@", 1)[0]
        spec, candidate = row["spec_id"], row["candidate_id"]
        probe_calls += int(row["candidate_solves"])
        probe_seconds += float(row["wall_time_s"])
        replayed = 0
        for instance in row["instance_ids"]:
            solve = solves[(spec, candidate, instance)]
            outcome = solve["probes"].get(probe)
            if outcome is None:
                continue
            replayed += outcome["calls"]
            if outcome["na"]:
                continue
            keys = (
                [(f"{spec}#P", solve["instance_hash"])]
                if probe == "X"
                else [(f"{spec}#W{k}", solve["instance_hash"]) for k in range(witnesses)]
                if probe == "W"
                else []
            )
            for key in keys:
                lookups += 1
                entries[key] = cache[key]
        if replayed != int(row["candidate_solves"]):
            raise ValueError(f"probe calls of {spec}/{candidate} {row['validator']} do not replay")
    draft_calls = sum(int(r["candidate_solves"]) + int(r["reference_solves"]) for r in base_rows) + probe_calls
    draft_seconds = sum(float(r["wall_time_s"]) for r in base_rows) + probe_seconds
    if not _close(draft_seconds, candidate_seconds + reused_seconds + probe_seconds):
        raise ValueError("draft seconds do not decompose into candidate, reused reference and probe time")
    cache_calls = sum(calls for calls, _ in entries.values())
    cache_seconds = sum(seconds for _, seconds in entries.values())
    warm_calls = physical + probe_calls
    warm_seconds = candidate_seconds + probe_seconds
    return {
        "logical_comparisons": logical,
        "draft_calls": draft_calls,
        "draft_seconds": draft_seconds,
        "physical_candidate_solves": physical,
        "online_extra_solves": probe_calls,
        "online_extra_kind": "probes" if probe_rows else "none",
        "reference_lookups": lookups,
        "reference_cache_entries": len(entries),
        "reference_cache_hits": lookups - len(entries),
        "reference_cache_solves": cache_calls,
        "candidate_seconds": candidate_seconds,
        "online_extra_seconds": probe_seconds,
        "reused_reference_seconds": reused_seconds,
        "reference_cache_seconds": cache_seconds,
        "warm_calls": warm_calls,
        "cold_calls": warm_calls + cache_calls,
        "warm_compute_s": warm_seconds,
        "cold_compute_s": warm_seconds + cache_seconds,
    }


def ref_free_config_cost(
    suite_rows: Sequence[dict[str, Any]],
    members: dict[tuple[str, str, int], list[str]],
    instance_costs: dict[tuple[str, str, str], dict[str, Any]],
) -> dict[str, Any]:
    """Cost of one V4 or V5 configuration; no reference model is involved, so warm and cold coincide."""
    logical = physical = extra_calls = 0
    candidate_seconds = extra_seconds = 0.0
    for row in suite_rows:
        spec, candidate, validator = row["spec_id"], row["candidate_id"], row["validator"]
        suite = members[(spec, row["arm"], row["replicate"])][: row["budget"]]
        calls = 0
        for instance in suite:
            cost = instance_costs[(spec, candidate, instance)]
            logical += 1
            physical += cost["base_calls"]
            candidate_seconds += cost["base_seconds"]
            calls += cost["base_calls"]
            if validator == "V4":
                extra_calls += cost["v4_calls"]
                extra_seconds += cost["v4_seconds"]
                calls += cost["v4_calls"]
            else:
                extra_seconds += cost["v5_seconds"]
        if calls != int(row["solver_calls"]):
            raise ValueError(f"suite membership of {spec}/{candidate} {validator} does not replay its solver calls")
    warm_calls = physical + extra_calls
    warm_seconds = candidate_seconds + extra_seconds
    return {
        "logical_comparisons": logical,
        "draft_calls": sum(int(r["solver_calls"]) for r in suite_rows),
        "draft_seconds": sum(float(r["wall_time_s"]) for r in suite_rows),
        "physical_candidate_solves": physical,
        "online_extra_solves": extra_calls,
        "online_extra_kind": "V4 transformations and witnesses" if extra_calls else "V5 audit (no solves)",
        "reference_lookups": 0,
        "reference_cache_entries": 0,
        "reference_cache_hits": 0,
        "reference_cache_solves": 0,
        "candidate_seconds": candidate_seconds,
        "online_extra_seconds": extra_seconds,
        "reused_reference_seconds": 0.0,
        "reference_cache_seconds": 0.0,
        "warm_calls": warm_calls,
        "cold_calls": warm_calls,
        "warm_compute_s": warm_seconds,
        "cold_compute_s": warm_seconds,
    }


# ---------------------------------------------------------------------------------------------------------------------
# Report blocks for the referee revision (Pass 1)
# ---------------------------------------------------------------------------------------------------------------------

LLM_TABLE_KEYS = ("V1", "V2@10:R", "V3@10:T", "V2+XSW@1:R", "V3+XSW@1:T", "W@T@10:T", "V4@25:T", "V5@25:T")
CLASS_TABLE_VALIDATORS = ("V1", "V2@5", "V3@5", "V2+XSW@5", "V3+XSW@5", "V4@T@25", "V5@T@25", "V6")
SQ3_CLASSES = ("B2", "D1", "D2", "D3", "D4")


def v5_yield_report(
    suite_rows: Sequence[dict[str, Any]],
    suites: dict[tuple[Any, ...], bool | None],
    mutant_class: dict[tuple[str, str], str],
    llm_candidates: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """V5 flag, pass and skip counts per scheduled pair (OR-12, ED-15).

    Scheduled yield divides the alerts by every scheduled model x replicate pair; auditable yield divides them by the
    pairs whose audit completed (flag or pass), because a skip leaves no optimal decision to audit. At model level a
    flag in any replicate counts as detection; without a flag, a skipped or unresolved suite makes the model
    unavailable to paired comparisons.
    """

    def tally(rows: Sequence[dict[str, Any]], keys: Sequence[tuple[str, str]], arm: str, budget: int) -> dict[str, Any]:
        status = Counter(row["status"] for row in rows)
        scheduled = len(rows)
        auditable = status["flag"] + status["pass"]
        states = [suites.get((*key, "V5", arm, budget)) for key in keys]
        return {
            "scheduled": scheduled,
            "flag": status["flag"],
            "pass": status["pass"],
            "skip": status["skip"],
            "unresolved": status["unresolved"] + status["contract_fail"],
            "auditable": auditable,
            "scheduled_yield": status["flag"] / scheduled if scheduled else None,
            "auditable_yield": status["flag"] / auditable if auditable else None,
            "models": {
                "flag": sum(state is True for state in states),
                "pass": sum(state is False for state in states),
                "unavailable": sum(state is None for state in states),
            },
        }

    def rows_for(keys: set[tuple[str, str]], arm: str, budget: int) -> list[dict[str, Any]]:
        return [
            row
            for row in suite_rows
            if row.get("record_type") == "suite"
            and row["validator"] == "V5"
            and row["arm"] == arm
            and row["budget"] == budget
            and (row["spec_id"], row["candidate_id"]) in keys
        ]

    faulty = set(mutant_class)
    out: dict[str, Any] = {"mutants": {}, "by_class_T25": {}, "sq3_T5": None, "held_out": {}}
    for arm in ("R", "T"):
        for budget in BUDGETS:
            out["mutants"][f"{arm}@{budget}"] = tally(rows_for(faulty, arm, budget), sorted(faulty), arm, budget)
    for cls in CLASSES:
        keys = {key for key, c in mutant_class.items() if c == cls}
        out["by_class_T25"][cls] = tally(rows_for(keys, "T", 25), sorted(keys), "T", 25)
    sq3 = {key for key, c in mutant_class.items() if c in SQ3_CLASSES}
    out["sq3_T5"] = tally(rows_for(sq3, "T", 5), sorted(sq3), "T", 5) | {"classes": list(SQ3_CLASSES)}
    for label in ("oracle_faulty", "oracle_equivalent"):
        group = [c for c in llm_candidates if c.get("oracle_label") == label and c.get("v0_status") == "pass"]
        for arm in ("R", "T"):
            for budget in BUDGETS:
                records = [
                    r
                    for c in group
                    for r in c.get("validator_results", [])
                    if r.get("validator") == "V5" and r.get("profile") == arm and r.get("budget") == budget
                ]
                status = Counter(r.get("status") for r in records)
                out["held_out"][f"{label}:{arm}@{budget}"] = {
                    "scheduled": len(records),
                    "flag": status["flag"],
                    "pass": status["pass"],
                    "skip": status["skip"],
                    "unresolved": status["unresolved"] + status["contract_fail"],
                    "auditable": status["flag"] + status["pass"],
                }
    return out


def llm_unconditional_report(llm_candidates: Sequence[dict[str, Any]], v6_rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Held-out cohort with unconditional denominators (ED-14, Q5).

    Every pair-level row keeps all 404 negative pairs (101 provisionally equivalent models x 4 replicates); strict and
    region-only alerts are counted separately on that same denominator. Model level: a model counts if any replicate
    alerts.
    """
    faulty = [c for c in llm_candidates if c.get("oracle_label") == "oracle_faulty" and c.get("v0_status") == "pass"]
    equivalent = [
        c for c in llm_candidates if c.get("oracle_label") == "oracle_equivalent" and c.get("v0_status") == "pass"
    ]
    rows: dict[str, Any] = {}
    for key in LLM_TABLE_KEYS:
        def records(group: Sequence[dict[str, Any]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
            return [(c, r) for c in group for r in c.get("validator_results", []) if _validator_key(r) == key]

        on_faulty, on_equivalent = records(faulty), records(equivalent)
        strict = [(c, r) for c, r in on_equivalent if _has_semantic_flag(c, r)]
        region = [(c, r) for c, r in on_equivalent if _region_only(c, r) and not _has_semantic_flag(c, r)]
        detected = [(c, r) for c, r in on_faulty if _has_semantic_flag(c, r)]
        unresolved_faulty = [(c, r) for c, r in on_faulty if not _resolved_for_rate(c, r)]
        rows[key] = {
            "faulty_pairs": {"k": len(detected), "n": len(on_faulty), "unresolved": len(unresolved_faulty)},
            "faulty_models": {"k": len({c["candidate_id"] for c, _ in detected}), "n": len(faulty)},
            "strict_pairs": {"k": len(strict), "n": len(on_equivalent)},
            "region_only_pairs": {"k": len(region), "n": len(on_equivalent)},
            "strict_models": {"k": len({c["candidate_id"] for c, _ in strict}), "n": len(equivalent)},
            "region_only_models": {"k": len({c["candidate_id"] for c, _ in region}), "n": len(equivalent)},
            "draft_conditional_denominator": len(on_equivalent) - len(region),
        }
    w = rows["W@T@10:T"]
    flagged_negatives = w["strict_models"]["k"] + w["region_only_models"]["k"]
    reviews = w["faulty_models"]["k"] + flagged_negatives
    held_out_v6 = [r for r in v6_rows if r.get("cohort") == "llm"]
    v6_faulty = [r for r in held_out_v6 if r.get("label") == "oracle_faulty"]
    v6_equivalent = [r for r in held_out_v6 if r.get("label") == "oracle_equivalent"]
    return {
        "rows": rows,
        "v6": {
            "faulty_models": {"k": sum(r.get("flagged") is True for r in v6_faulty), "n": len(v6_faulty)},
            "strict_models": {"k": sum(r.get("flagged") is True for r in v6_equivalent), "n": len(v6_equivalent)},
        },
        "w_review_workload": {
            "validator": "W@T@10",
            "models_flagged": reviews,
            "faulty_models_flagged": w["faulty_models"]["k"],
            "negative_models_flagged": flagged_negatives,
            "precision": w["faulty_models"]["k"] / reviews if reviews else None,
            "precision_wilson95": wilson(w["faulty_models"]["k"], reviews),
            "negative_workload": flagged_negatives / w["region_only_models"]["n"],
            "negative_workload_wilson95": wilson(flagged_negatives, w["region_only_models"]["n"]),
        },
    }


def v0_failure_report(llm_candidates: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """V0 outcomes of the held-out cohort in the OR-14 hierarchy, overall and per generator."""
    overall = Counter(classify_v0(c) for c in llm_candidates)
    statuses = Counter(
        str(((c.get("v0") or {}).get("record") or {}).get("status", "missing")) for c in llm_candidates
    )
    per_generator: dict[str, dict[str, int]] = {}
    for c in llm_candidates:
        cell = per_generator.setdefault(str(c.get("generator", "unknown")), {})
        outcome = classify_v0(c)
        cell[outcome] = cell.get(outcome, 0) + 1
    contract = {k: v for k, v in overall.items() if k.startswith("contract_fail:")}
    return {
        "candidates": len(llm_candidates),
        "outcomes": dict(sorted(overall.items())),
        "record_status": dict(sorted(statuses.items())),
        "contract_fail_total": sum(contract.values()),
        "per_generator": {g: dict(sorted(v.items())) for g, v in sorted(per_generator.items())},
    }


def probe_attribution_report(
    mutant_solves: dict[tuple[str, str, str], dict[str, Any]],
    faulty_ids: set[tuple[str, str]],
    published: dict[str, Any] | None,
) -> dict[str, Any]:
    """Probe alerts on the baseline-passing probe instances of the faulty mutants (OR-06).

    Instance level, not model level. 'Direct' means the candidate's returned optimum failed injection into the
    reference (X_c2r_infeasible), a decision witness of a semantic difference on that instance. 'Other alert' means
    X_r2c, S or W alerted without that direct witness: a regional difference that need not change the optimum.
    'No alert' bounds nothing without further soundness assumptions.
    """
    probed = [solve for key, solve in mutant_solves.items() if key[:2] in faulty_ids and solve["probes"]]
    passes = [solve for solve in probed if not solve["alerts"]]

    def flagged(solve: dict[str, Any], probe: str) -> bool:
        return solve["probes"][probe]["flagged"]

    def sub(solve: dict[str, Any], probe: str) -> set[str]:
        return set(solve["probes"][probe]["sub"])

    direct = [s for s in passes if "c2r_infeasible" in sub(s, "X")]
    any_alert = [s for s in passes if any(flagged(s, p) for p in ("X", "S", "W"))]
    unresolved = [
        s for s in passes if not any(flagged(s, p) for p in ("X", "S", "W"))
        and any(s["probes"][p]["unresolved"] for p in ("X", "S", "W"))
    ]
    w_only = [s for s in passes if flagged(s, "W") and not flagged(s, "X") and not flagged(s, "S")]
    out = {
        "probe_instances": len(probed),
        "value_flagged_not_probed": len(probed) - len(passes),
        "value_pass": len(passes),
        "direct_x_c2r": len(direct),
        "other_alert_only": len(any_alert) - len(direct),
        "no_alert": len(passes) - len(any_alert) - len(unresolved),
        "unresolved": len(unresolved),
        "alerts_by_probe": {
            "X": sum(flagged(s, "X") for s in passes),
            "X_c2r_infeasible": len(direct),
            "X_r2c_infeasible": sum("r2c_infeasible" in sub(s, "X") for s in passes),
            "X_both_directions": sum({"c2r_infeasible", "r2c_infeasible"} <= sub(s, "X") for s in passes),
            "S": sum(flagged(s, "S") for s in passes),
            "W": sum(flagged(s, "W") for s in passes),
        },
        "w_only_infeasible_only": sum(sub(s, "W") == {"infeasible"} for s in w_only),
        "w_only_with_cost": sum("cost" in sub(s, "W") for s in w_only),
    }
    if published:
        reference = published.get("all", {}).get("**all**") or {}
        expected = {"probe_instances": reference.get("inst"), "value_flagged_not_probed": reference.get("vflag"),
                    "value_pass": reference.get("pass"), "no_alert": reference.get("masked"),
                    "unresolved": reference.get("unres")}
        for key, value in expected.items():
            if value is not None and out[key] != value:
                raise ValueError(f"probe attribution {key}: {out[key]} != published {value}")
        if reference.get("exposed") is not None and reference["exposed"] != len(any_alert):
            raise ValueError("probe attribution: alerts do not match the published exposed count")
    return out


def class_model_report(
    mutant_class: dict[tuple[str, str], str], validators: dict[str, dict[tuple[str, str], bool | None]]
) -> dict[str, Any]:
    """Model-level detection per D-004 class with 95% Wilson intervals (ED-13). A model counts as detected if any
    replicate flags; models without a flag and with a skipped or unresolved suite are excluded from n."""
    out: dict[str, Any] = {}
    for cls in (*CLASSES, None):
        keys = sorted(key for key, c in mutant_class.items() if cls is None or c == cls)
        out[cls or "all"] = {
            "models": len(keys),
            **{name: rate_row([states.get(key) for key in keys]) for name, states in validators.items()},
        }
    return out


def or10_report(path: Path) -> dict[str, Any] | None:
    """Post-freeze adjudication of the three contradictory V4 subchecks (OR-10), if the diagnosis was run."""
    report = load_json(path)
    if not report or "scan" not in report:
        return None
    scan = report["scan"]
    impact = scan["impact_without_certified_artefacts"]
    return {
        "source": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
        "complete_scan": scan.get("complete", False),
        "flags_rechecked": scan["flags_rechecked"],
        "certified_artefacts": [
            {k: a[k] for k in ("spec_id", "candidate_id", "instance_id", "relation")}
            for a in scan["certified_artefacts"]
        ],
        "flags_by_relation_archived": scan["flags_by_relation_archived"],
        "flags_by_relation_adjudicated": scan["flags_by_relation_adjudicated"],
        "arms_changed": impact["arms_changed"],
        "controls_changed": impact["controls_changed"],
        "mutant_pairs_flagged": {
            k: v for k, v in impact["mutant_pairs_flagged"].items() if v["archived"] != v["adjusted"]
        },
        "mutant_models_flagged": {
            k: v
            for k, v in impact["mutant_models_flagged"].items()
            if v["mutant_models_flagged_archived"] != v["mutant_models_flagged_adjusted"]
        },
        "class_pairs_flagged": {
            k: v for k, v in impact["class_pairs_flagged"].items() if v["archived"] != v["adjusted"]
        },
        "policy": "Archived outcomes stay the reported values under protocol-v1; adjudicated values are shown "
        "alongside where they differ.",
    }


def build_report() -> dict[str, Any]:
    g2 = load_json(ROOT / "results/mutants/summary.json") or {}
    rf = load_json(ROOT / "results/ref_free_mutants/summary.json") or {}
    llm = load_json(ROOT / "results/llm_full/summary.json") or {}
    v6 = load_json(ROOT / "results/v6_critic/summary.json") or {}
    if v6 and v6.get("scope") != "full":
        raise ValueError("The canonical V6 summary must describe the full cohort")
    mutant_raw, mutant_solves = scan_mutant_archive(ROOT / "results/mutants/runs.jsonl")
    reference_cache = load_reference_cache(ROOT / "results/mutants/reference_cache.json")
    faulty_ids = {
        (r.get("spec_id"), r.get("candidate_id"))
        for r in mutant_raw
        if r.get("record_type") == "oracle_verdict" and r.get("label") == "faulty"
    }
    mutant_class = {
        (r["spec_id"], r["candidate_id"]): r["error_class"]
        for r in mutant_raw
        if r.get("record_type") == "oracle_verdict" and r.get("label") == "faulty"
    }
    if not all(cls in CLASSES for cls in mutant_class.values()):
        raise ValueError("every faulty mutant must carry a D-004 class")
    h2c = summarize_h2c(mutant_raw, budget=10)
    ref_free_raw, ref_free_costs = scan_ref_free_archive(ROOT / "results/ref_free_mutants/runs.jsonl")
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
    def control_outcomes(validator: str, budget: int, arm: str = "T") -> dict[str, Any]:
        per_control = {}
        for control, keys in control_keys.items():
            outcomes = []
            region_count = 0
            for key in keys:
                if validator in ("V4", "V5"):
                    outcome = suites.get((*key, validator, arm, budget))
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
        return per_control

    control_false_alarm_rates = {
        f"{validator}@{budget}": control_outcomes(validator, budget)
        for validator, budget in (*SOLVER_VARIANTS, *REF_FREE_VARIANTS, ("V3 + W (OR)", 10))
    }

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
    test_pairs: dict[str, list[tuple[tuple[Any, ...], bool, bool]]] = {}
    test_pairs["D005-1"] = paired_keys(v3_10, v2_10, lambda k: v1.get(k) is False and k in faulty_ids)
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
    test_pairs["D005-2"] = paired_keys(v5_5, v4_5, lambda k: k[1].split("/")[-1].split("_")[0] in classes)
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
        test_pairs["D005-3"] = []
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
                test_pairs["D005-3"].append((key, row["flagged"], v5_flag))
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
        test_pairs["D005-4"] = []
        flat6 = []
        for row in v6_rows:
            if row.get("cohort") == "control" and row.get("label") in ("N1", "N2", "N3", "N4", "N5"):
                k = v6_key(row)
                if isinstance(v5_10.get(k), bool) and isinstance(row.get("flagged"), bool):
                    flat5.append(v5_10[k])
                    flat6.append(row["flagged"])
                    test_pairs["D005-4"].append((k, row["flagged"], v5_10[k]))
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
    test_pairs["D005-5"] = paired_keys(xsw10, v3_10, lambda k: v1.get(k) is False and k in faulty_ids)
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

    exploratory_index = 0
    for row in exploratory:
        if row["family"].startswith("descriptive"):
            row["label"] = "D"
        else:
            exploratory_index += 1
            row["label"] = f"E{exploratory_index}"

    # Specification-level sensitivity (OR-16, Q2): an exploratory sign-flip over the eight specifications, assuming
    # independent, sign-symmetric specification effects. It illustrates dependence on the unit of analysis; it is not
    # a replacement population test.
    spec_sensitivity = []
    for row in confirmatory:
        pairs = test_pairs.get(row["family"], [])
        effects = spec_effects(pairs)
        if "b" in row and (
            sum(cell["b"] for cell in effects.values()) != row["b"]
            or sum(cell["c"] for cell in effects.values()) != row["c"]
        ):
            raise ValueError(f"specification split of {row['family']} does not add up")
        nets = [effects[spec]["net"] for spec in SPECS]
        k, total = sign_flip_p(nets)
        spec_sensitivity.append(
            {
                "family": row["family"],
                "name": row["name"],
                "specs": list(SPECS),
                "by_spec": effects,
                "net": nets,
                "net_total": sum(nets),
                "sign_flip_k": k,
                "sign_flip_assignments": total,
                "sign_flip_p": k / total,
            }
        )
    for entry, adjusted_p in zip(spec_sensitivity, holm_adjust([e["sign_flip_p"] for e in spec_sensitivity])):
        entry["sign_flip_holm_p"] = adjusted_p

    # Cost-recall rows (OR-18, OR-19). Validator rows of the faulty cohort, and the instances of each suite.
    g2_rows: dict[tuple[str, int], list[dict[str, Any]]] = {}
    members: dict[tuple[str, str, int], list[str]] = {}
    for record in mutant_raw:
        if record.get("record_type") != "validator":
            continue
        if (record["spec_id"], record["candidate_id"]) in faulty_ids:
            g2_rows.setdefault((record["validator"], record["budget"]), []).append(record)
        if record["budget"] == max(BUDGETS) and record["validator"] in ("V2", "V3"):
            key = (record["spec_id"], "R" if record["validator"] == "V2" else "T", record["replicate"])
            if members.setdefault(key, record["instance_ids"]) != record["instance_ids"]:
                raise ValueError(f"suite membership of {key} differs between candidates")
    w10 = select(mutants, "W@T", 10)

    def config_label(validator: str, arm: str | None, budget: int | None) -> str:
        name = validator.replace(" + W (OR)", "+W (OR)").replace("V5 + V6 (OR gate)", "V5+V6 (OR gate)")
        if budget is None:
            return name
        return f"{name} nominal" if arm == "nominal" else f"{name} {arm}@{budget}"

    def outcome_fields(states: list[bool | None]) -> dict[str, Any]:
        resolved = [state for state in states if isinstance(state, bool)]
        return {
            "detected": sum(resolved),
            "n": len(resolved),
            "eligible_n": len(states),
            "unresolved": len(states) - len(resolved),
            "recall": sum(resolved) / len(resolved) if resolved else None,
        }

    def solver_row(validator: str, budget: int, registered: bool = True) -> dict[str, Any]:
        if validator == "V3 + W (OR)":
            base, probes = "V3", "W"
            states = []
            for key in sorted(faulty_ids & v3_10.keys()):
                left, right = v3_10[key], w10.get(key)
                states.append(
                    True if left is True or right is True else None if left is None or right is None else False
                )
        else:
            base, _, probes = validator.partition("+")
            states = [
                value
                for key, value in mutants.items()
                if key[2] == validator and key[-1] == budget and key[:2] in faulty_ids
            ]
        arm = {"V0": "R", "V1": "nominal", "V2": "R", "V3": "T"}[base]
        probe_rows = [r for probe in probes for r in g2_rows[(f"{probe}@{arm}", budget)]]
        costs = solver_config_cost(g2_rows[(base, budget)], probe_rows, mutant_solves, reference_cache)
        if validator in PROBE_VARIANTS:
            combined = g2_rows[(validator, budget)]
            if sum(int(r["candidate_solves"]) + int(r["reference_solves"]) for r in combined) != costs[
                "draft_calls"
            ] or not _close(sum(float(r["wall_time_s"]) for r in combined), costs["draft_seconds"]):
                raise ValueError(f"{validator}@{budget} does not decompose into its base and probe rows")
        per_control = control_false_alarm_rates.get(f"{validator}@{budget}") or control_outcomes(validator, budget)
        return {
            "config": config_label(validator, arm, budget),
            "validator": validator,
            "arm": arm,
            "budget": budget,
            "cohort": "controlled mutants",
            "registered": registered,
            **outcome_fields(states),
            "costs": costs,
            "cost_usd": 0.0,
            "per_control_false_alarm_rates": per_control,
            **(
                {"note": "Derived OR of V3 and W at model level; W runs on its recorded value-pass instance gate."}
                if validator == "V3 + W (OR)"
                else {}
            ),
        }

    def ref_free_row(validator: str, arm: str, budget: int, registered: bool = True) -> dict[str, Any]:
        states = [
            value
            for (spec, candidate_id, observed, observed_arm, n), value in suites.items()
            if observed == validator and observed_arm == arm and n == budget and (spec, candidate_id) in faulty_ids
        ]
        rows = [
            r
            for r in ref_free_raw
            if r.get("record_type") == "suite"
            and r["validator"] == validator
            and r["arm"] == arm
            and r["budget"] == budget
            and (r["spec_id"], r["candidate_id"]) in faulty_ids
        ]
        return {
            "config": config_label(validator, arm, budget),
            "validator": validator,
            "arm": arm,
            "budget": budget,
            "cohort": "controlled mutants",
            "registered": registered,
            **outcome_fields(states),
            "costs": ref_free_config_cost(rows, members, ref_free_costs),
            "cost_usd": 0.0,
            "per_control_false_alarm_rates": control_outcomes(validator, budget, arm),
        }

    pareto = [solver_row(validator, budget) for validator, budget in SOLVER_VARIANTS]
    pareto.append(solver_row("V3 + W (OR)", 10))
    pareto += [ref_free_row(validator, "T", budget) for validator, budget in REF_FREE_VARIANTS]
    cascade_savings: dict[str, Any] = {}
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
                pareto.append(
                    {
                        "config": config_label(name, None, None),
                        "validator": name,
                        "arm": "T" if name != "V6" else None,
                        "budget": None,
                        "cohort": cohort,
                        "registered": True,
                        **outcome_fields(outcomes),
                        "costs": None,
                        "v5_solver_calls": solver_calls,
                        "v6_api_requests": 5 * len(priced),
                        "cost_usd": _batch_cost(priced),
                        "note": (
                            "Routed API cost estimated from the observed V6 usage of V5 passes; coverage is "
                            "conditional on V5 resolving the model."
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

        # Matched-denominator savings of the cascade (OR-20): retrospective projections from the observed per-model
        # V6 usage, assuming unchanged cache pricing.
        def priced(keys: Iterable[tuple[str, str]]) -> float:
            return sum(v6_by_pair[key]["batch_cost_usd"] for key in keys)

        faulty_keys = sorted(faulty_ids)
        passes = [key for key in faulty_keys if v5_10.get(key) is False]
        unresolved_keys = [key for key in faulty_keys if v5_10.get(key) is None]
        resolved_keys = [key for key in faulty_keys if v5_10.get(key) is not None]
        control_all = [key for keys in control_keys.values() for key in keys]
        control_routed = [key for key in control_all if v5_10.get(key) is not True]
        v6_all, v6_resolved = priced(faulty_keys), priced(resolved_keys)
        routed_pass, routed_unresolved = priced(passes), priced(unresolved_keys)
        v6_controls, routed_controls = priced(control_all), priced(control_routed)
        held_out = [(c["spec_id"], c["candidate_id"]) for c in llm_faulty + llm_equivalent]
        llm_v5_calls = {
            label: sum(
                result["solver_calls"]
                for c in group
                for result in c["validator_results"]
                if result["validator"] == "V5" and result["profile"] == "T" and result["budget"] == 10
            )
            for label, group in (("faulty", llm_faulty), ("equivalent", llm_equivalent))
        }
        held_out_routed = [
            (c["spec_id"], c["candidate_id"])
            for c in llm_faulty + llm_equivalent
            if llm_v5_flags.get(c["candidate_id"]) is not True
        ]
        cascade_savings = {
            "basis": "Retrospective projection from observed per-model V6 usage at batch list rates, assuming "
            "unchanged cache pricing. V5 is V5@T@10.",
            "mutants": {
                "models": len(faulty_keys),
                "v5_flagged": sum(v5_10.get(key) is True for key in faulty_keys),
                "v5_passed": len(passes),
                "v5_unresolved": len(unresolved_keys),
                "v5_solver_calls": sum(
                    row["solver_calls"]
                    for row in ref_free_raw
                    if row["validator"] == "V5"
                    and row["arm"] == "T"
                    and row["budget"] == 10
                    and (row["spec_id"], row["candidate_id"]) in faulty_ids
                ),
                "v6_all_usd": v6_all,
                "v6_resolved_usd": v6_resolved,
                "cascade_passes_usd": routed_pass,
                "unresolved_usd": routed_unresolved,
                "cascade_routing_unresolved_usd": routed_pass + routed_unresolved,
                "saving_cross_denominator": 1 - routed_pass / v6_all,
                "saving_matched_resolved": 1 - routed_pass / v6_resolved,
                "saving_matched_all": 1 - (routed_pass + routed_unresolved) / v6_all,
                "coverage_matched_resolved": f"{len(resolved_keys)}/{len(faulty_keys)}",
                "coverage_matched_all": f"{len(faulty_keys)}/{len(faulty_keys)}",
            },
            "mutants_and_controls": {
                "models": len(faulty_keys) + len(control_all),
                "v6_controls_usd": v6_controls,
                "controls_routed": len(control_routed),
                "routed_controls_usd": routed_controls,
                "saving_all_routed": 1
                - (routed_pass + routed_unresolved + routed_controls) / (v6_all + v6_controls),
            },
            "held_out": {
                "v0_passes": len(held_out),
                "v6_all_usd": priced(held_out),
                "v6_faulty_usd": priced((c["spec_id"], c["candidate_id"]) for c in llm_faulty),
                "v5_calls_faulty": llm_v5_calls["faulty"],
                "v5_calls_equivalent": llm_v5_calls["equivalent"],
                "v5_calls_all": llm_v5_calls["faulty"] + llm_v5_calls["equivalent"],
                "v5_flagged_faulty": sum(llm_v5_flags.get(c["candidate_id"]) is True for c in llm_faulty),
                "v5_flagged_equivalent": sum(
                    llm_v5_flags.get(c["candidate_id"]) is True for c in llm_equivalent
                ),
                "routed_to_v6": len(held_out_routed),
                "cascade_usd": priced(held_out_routed),
                "saving": 1 - priced(held_out_routed) / priced(held_out),
            },
        }
    else:
        for name in ("V6", "V5 + V6 (OR gate)"):
            pareto.append(
                {
                    "config": config_label(name, None, None),
                    "validator": name,
                    "arm": None,
                    "budget": None,
                    "cohort": "controlled mutants",
                    "registered": True,
                    "detected": None,
                    "n": None,
                    "eligible_n": None,
                    "unresolved": None,
                    "recall": None,
                    "costs": None,
                    "cost_usd": None,
                    "note": "Full V6 summary unavailable in pre-V6 replay.",
                }
            )
    for row in pareto:
        if "per_control_false_alarm_rates" in row:
            continue
        validator, budget = row["validator"], row.get("budget")
        metrics_key = f"{validator}@{budget}" if budget is not None else validator
        row["per_control_false_alarm_rates"] = (
            control_false_alarm_rates.get(metrics_key, {}) if row["cohort"] == "controlled mutants" else {}
        )
    _pareto_frontier(pareto)

    # Extended search space: executed configurations outside the registered grid. They are ranked together with the
    # registered rows to check whether frontier membership depends on the stated search space.
    extended = [solver_row(validator, budget, registered=False) for validator, budget in EXTENDED_SOLVER_VARIANTS]
    extended += [
        ref_free_row(validator, arm, budget, registered=False)
        for validator, arm, budget in EXTENDED_REF_FREE_VARIANTS
    ]
    pooled = [dict(row) for row in pareto] + extended
    _pareto_frontier(pooled)
    frontier_summary = {
        variant: {
            "registered": frontier_names(pareto, variant),
            "registered_plus_extended": frontier_names(pooled, variant),
        }
        for variant in FRONTIER_VARIANTS
    }
    by_config = {row["config"]: row for row in pareto if row["cohort"] == "controlled mutants"}
    base_cost, probe_cost = by_config["V3 T@10"]["costs"], by_config["V3+XSW T@10"]["costs"]
    h2c_mutant_increment = {
        "scope": "106 faulty mutants x 4 replicates (424 suites); the draft's H2c totals cover 588 suites "
        "including the reference and control models.",
        "draft_calls": probe_cost["draft_calls"] - base_cost["draft_calls"],
        "draft_seconds": probe_cost["draft_seconds"] - base_cost["draft_seconds"],
        "online_probe_solves": probe_cost["online_extra_solves"],
        "probe_compute_s": probe_cost["online_extra_seconds"],
        "probe_reference_cache_solves": probe_cost["reference_cache_solves"] - base_cost["reference_cache_solves"],
    }
    llm_candidates = llm.get("candidates", [])
    class_model = class_model_report(
        mutant_class,
        {
            "V1": v1,
            "V2@5": v2_5,
            "V3@5": v3_5,
            "V2+XSW@5": select(mutants, "V2+XSW", 5),
            "V3+XSW@5": select(mutants, "V3+XSW", 5),
            "V4@T@25": select(suites, "V4", 25, "T"),
            "V5@T@25": select(suites, "V5", 25, "T"),
            "V6": {v6_key(r): r.get("flagged") for r in v6_rows if r.get("cohort") == "mutant"},
        },
    )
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
        "h2c_mutant_increment": h2c_mutant_increment,
        "pareto": pareto,
        "pareto_extended": [row for row in pooled if not row["registered"]],
        "pareto_frontiers": frontier_summary,
        "pareto_conventions": {
            "search_space": SEARCH_SPACE_NOTE,
            "region_only": REGION_ONLY_NOTE,
            "draft": "Calls = logged candidate plus reference solves per instance comparison (one each, even on "
            "cache hits); seconds = logged times summed, including the reference time reused from the cache.",
            "warm": "Calls = physical candidate solves (integer polishing included) plus online probe or V4 "
            "solves; the reference cache is prebuilt, so reference lookups cost nothing. Seconds = summed compute "
            "time of those solves (solve wall time plus model build).",
            "cold": "Warm plus building, once per specification and instance, every reference-cache entry the "
            "configuration reads (reference optima for value comparisons, polished optima for X, witnesses for W).",
            "latency": "Summed compute time is not end-to-end latency; per-configuration elapsed time is not "
            "identifiable because configurations share solves inside one parallel run.",
            "run_wall_time_s": {"g2": g2.get("wall_time_s"), "ref_free": rf.get("wall_time_s")},
        },
        "cascade_savings": cascade_savings,
        "v5_yield": v5_yield_report(ref_free_raw, suites, mutant_class, llm_candidates),
        "llm_unconditional": llm_unconditional_report(llm_candidates, v6_rows),
        "v0_failures": v0_failure_report(llm_candidates),
        "probe_miss_attribution": probe_attribution_report(mutant_solves, faulty_ids, g2.get("miss_attribution")),
        "spec_sensitivity": spec_sensitivity,
        "class_model_wilson": class_model,
        "or10_adjudication": or10_report(ROOT / "results/or10_diagnosis/report.json"),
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


def _pct(k: int, n: int, digits: int = 1) -> str:
    return f"{100 * k / n:.{digits}f}%" if n else "—"


def _ci(interval: Sequence[float] | None) -> str:
    return f"[{100 * interval[0]:.1f}, {100 * interval[1]:.1f}]" if interval else "—"


def _membership(value: bool | None) -> str:
    return {True: "yes", False: "–", None: "n.r."}[value]


def _strict_text(row: dict[str, Any]) -> str:
    if metrics := row.get("equivalent_false_alarms"):
        return f"eq. {metrics['k']}/{metrics['n']}"
    controls = row.get("per_control_false_alarm_rates") or {}
    if not controls:
        return "—"
    k = sum(controls[c]["k"] for c in CONTROL_CLASSES if c in controls)
    n = sum(controls[c]["n"] for c in CONTROL_CLASSES if c in controls)
    unresolved = sum(controls[c].get("unresolved", 0) for c in CONTROL_CLASSES if c in controls)
    return f"{k}/{n}" + (f" ({unresolved} unres.)" if unresolved else "")


def _solver_table(rows: Sequence[dict[str, Any]]) -> list[str]:
    lines = [
        "| Configuration | Det. / res. / elig. | Recall | Strict FA | N3 r.o. | Logical | Draft calls | Draft s | "
        "Physical cand. | Online extra | Ref. lookups (hits) | Cache entries / solves | Warm calls | Warm s | "
        "Cold calls | Cold s | Frontier draft · warm · cold · warm+r.o. · cold+r.o. |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        c = r["costs"]
        n3 = (r.get("per_control_false_alarm_rates") or {}).get("N3", {}).get("region_only", "—")
        frontier = " · ".join(_membership(r["frontier"][v]) for v in FRONTIER_VARIANTS)
        lines.append(
            f"| {r['config']} | {r['detected']}/{r['n']}/{r['eligible_n']} | {r['recall']:.3f} | {_strict_text(r)} | "
            f"{n3} | {c['logical_comparisons']:,} | {c['draft_calls']:,} | {c['draft_seconds']:.2f} | "
            f"{c['physical_candidate_solves']:,} | {c['online_extra_solves']:,} | "
            f"{c['reference_lookups']:,} ({c['reference_cache_hits']:,}) | "
            f"{c['reference_cache_entries']:,} / {c['reference_cache_solves']:,} | {c['warm_calls']:,} | "
            f"{c['warm_compute_s']:.2f} | {c['cold_calls']:,} | {c['cold_compute_s']:.2f} | {frontier} |"
        )
    return lines


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Pre-registered statistical and cost–recall summary",
        "",
        f"{report['protocol']}. {report['inference_note']}",
        "",
        "## Confirmatory paired tests",
        "",
        "Working-model analyses: each test treats the paired model outcomes as exchangeable. Models of one "
        "specification share its specification, template and reference, so the conditional binomial law is a "
        "working assumption (see the specification-level sensitivity below).",
        "",
        "| Row | Comparison | Resolved / eligible | b | c | Effect (A−B) | Exact p | Holm p |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in report["confirmatory_tests"]:
        row_id = r["family"].replace("D005-", "")
        if "exact_p" not in r:
            lines.append(f"| {row_id} | {r['name']} | — | — | — | — | {r['status']} | {r['holm_adjusted_p']:.6g}* |")
        else:
            lines.append(
                f"| {row_id} | {r['name']} | {r['n_pairs']}/{r['eligible_n']} | {r['b']} | {r['c']} | "
                f"{r['effect_rate_difference_a_minus_b']:.3f} | {r['exact_p']:.6g} | {r['holm_adjusted_p']:.6g} |"
            )
    lines += [
        "",
        "### Specification-level sensitivity (exploratory)",
        "",
        "Net discordant difference b − c per specification and an exact two-sided sign-flip test over the "
        f"{len(SPECS)} specifications ({2 ** len(SPECS)} sign assignments), Holm-adjusted over the five rows. It "
        "assumes independent, sign-symmetric specification effects with eight deliberately chosen specifications, "
        "and illustrates the dependence on the unit of analysis; it does not replace the tests above and supports "
        "no population inference.",
        "",
        "| Row | " + " | ".join(SPECS) + " | Σ | Sign-flip p | Holm p |",
        "|---|" + "---:|" * len(SPECS) + "---:|---:|---:|",
    ]
    for s in report["spec_sensitivity"]:
        lines.append(
            f"| {s['family'].replace('D005-', '')} | " + " | ".join(str(v) for v in s["net"])
            + f" | {s['net_total']} | {s['sign_flip_k']}/{s['sign_flip_assignments']} = {s['sign_flip_p']:.6g} | "
            f"{s['sign_flip_holm_p']:.6g} |"
        )
    lines += [
        "",
        "## Additional comparisons outside the Holm family",
        "",
        "| Row | Comparison | n | b | c | Effect (A−B) | Exact p |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in report["exploratory_comparisons"]:
        effect = (
            f"{r['effect_rate_difference_a_minus_b']:.3f}"
            if r.get("effect_rate_difference_a_minus_b") is not None
            else "—"
        )
        p_value = f"{r['exact_p']:.6g}" if isinstance(r.get("exact_p"), (int, float)) else "—"
        lines.append(f"| {r['label']} | {r['name']} | {r['n_pairs']} | {r['b']} | {r['c']} | {effect} | {p_value} |")

    conventions = report["pareto_conventions"]
    mutant_rows = [r for r in report["pareto"] if r["cohort"] == "controlled mutants" and r.get("costs")]
    lines += [
        "",
        "## Cost–recall frontier",
        "",
        conventions["search_space"],
        "",
        f"Draft: {conventions['draft']} Warm: {conventions['warm']} Cold: {conventions['cold']} "
        f"{conventions['latency']}",
        "",
        conventions["region_only"],
        "",
        "Frontier comparisons stay within one cohort and denominator, require complete coverage (resolved = "
        "eligible) and resolved control outcomes, and minimise calls, seconds, API cost, 1 − recall and each "
        "control type's strict false-alarm rate. n.r. = not ranked.",
        "",
        "### Solver configurations, controlled mutants (106 faulty models × 4 replicates; 41 control models)",
        "",
        *_solver_table(mutant_rows),
        "",
        "### Critic and cascade (API cost)",
        "",
        "| Configuration | Cohort | Det. / res. / elig. | Strict FA | V5 solver calls | V6 requests | API (USD) | Note |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in report["pareto"]:
        if r.get("costs") is not None:
            continue
        usd = f"{r['cost_usd']:.7f}" if r.get("cost_usd") is not None else "—"
        coverage = f"{r['detected']}/{r['n']}/{r['eligible_n']}" if r.get("n") is not None else "—"
        lines.append(
            f"| {r['config']} | {r['cohort']} | {coverage} | {_strict_text(r)} | {r.get('v5_solver_calls', 0):,} | "
            f"{r.get('v6_api_requests', 0):,} | {usd} | {r.get('note', '')} |"
        )
    lines += ["", "### Frontier membership", "", "| Convention | Registered search space | Adding the extended rows |",
              "|---|---|---|"]
    for variant, entry in report["pareto_frontiers"].items():
        same = entry["registered"] == entry["registered_plus_extended"]
        lines.append(
            f"| {variant} | {', '.join(entry['registered'])} | "
            f"{'unchanged' if same else ', '.join(entry['registered_plus_extended'])} |"
        )
    lines += [
        "",
        "Extended rows (executed, outside the registered grid; V4 R-arm rows use the archived outcomes, see OR-10):",
        "",
        *_solver_table(report["pareto_extended"]),
    ]
    increment = report["h2c_mutant_increment"]
    lines += [
        "",
        f"H2c increment on the mutant cohort (V3+XSW T@10 − V3 T@10): {increment['draft_calls']:,} calls and "
        f"{increment['draft_seconds']:.2f} s under the draft convention; physically "
        f"{increment['online_probe_solves']:,} online probe solves and {increment['probe_compute_s']:.2f} s of "
        f"probe compute, plus {increment['probe_reference_cache_solves']:,} probe-reference cache solves under a "
        f"cold cache. {increment['scope']}",
    ]
    if (batch_latency := report["source_costs"]["v6"].get("batch_latency_s")) is not None:
        lines += [
            "",
            f"The full V6 batch took {batch_latency:.3f} s at the provider. The API supplies elapsed time for the "
            "batch as a whole; it is not solver compute.",
        ]
    if cascade := report.get("cascade_savings"):
        m, both, held = cascade["mutants"], cascade["mutants_and_controls"], cascade["held_out"]
        lines += [
            "",
            "## Cascade savings (V5@T@10 → V6)",
            "",
            cascade["basis"],
            "",
            "| Comparison | Coverage | V6 alone (USD) | Cascade (USD) | Saving |",
            "|---|---:|---:|---:|---:|",
            f"| Published (cross-denominator) | 101 vs 106 | {m['v6_all_usd']:.7f} | {m['cascade_passes_usd']:.7f} | "
            f"{100 * m['saving_cross_denominator']:.3f}% |",
            f"| Matched, 101 models V5 resolves | {m['coverage_matched_resolved']} | {m['v6_resolved_usd']:.7f} | "
            f"{m['cascade_passes_usd']:.7f} | {100 * m['saving_matched_resolved']:.3f}% |",
            f"| Matched, all 106 (V5-unresolved routed to V6) | {m['coverage_matched_all']} | {m['v6_all_usd']:.7f} | "
            f"{m['cascade_routing_unresolved_usd']:.7f} | {100 * m['saving_matched_all']:.3f}% |",
            f"| 106 mutants + {both['controls_routed']} routed controls | {both['models']} models | "
            f"{m['v6_all_usd'] + both['v6_controls_usd']:.7f} | "
            f"{m['cascade_routing_unresolved_usd'] + both['routed_controls_usd']:.7f} | "
            f"{100 * both['saving_all_routed']:.3f}% |",
            f"| Held-out, all {held['v0_passes']} V0 passes | {held['routed_to_v6']} routed | {held['v6_all_usd']:.7f} | "
            f"{held['cascade_usd']:.7f} | {100 * held['saving']:.3f}% |",
            "",
            f"On the mutants V5 flags {m['v5_flagged']}, passes {m['v5_passed']} and leaves {m['v5_unresolved']} "
            f"unresolved, with {m['v5_solver_calls']:,} V5 solver calls. On the held-out cohort V5 flags "
            f"{held['v5_flagged_faulty']} of the 12 faults and {held['v5_flagged_equivalent']} of the 101 provisional "
            f"negatives, so every V0 pass is routed to V6: the cascade adds {held['v5_calls_all']:,} V5 calls "
            f"({held['v5_calls_faulty']:,} on the faults, {held['v5_calls_equivalent']:,} on the negatives) and saves "
            f"no API cost. The 12-fault slice alone costs {held['v6_faulty_usd']:.6f} USD plus "
            f"{held['v5_calls_faulty']:,} V5 calls.",
        ]
    v5 = report["v5_yield"]
    lines += [
        "",
        "## V5 yield per scheduled pair (faulty mutants)",
        "",
        "Scheduled yield = alerts / scheduled pairs; auditable yield = alerts / (alerts + passes). A skip leaves no "
        "optimal decision to audit. Models: flag in any replicate = detected; no flag and a skipped or unresolved "
        "suite = unavailable to paired comparisons.",
        "",
        "| Arm@N | Scheduled | Flag | Pass | Skip | Unres. | Scheduled yield | Auditable yield | Models flag / pass / "
        "unavailable |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for key, v in v5["mutants"].items():
        mm = v["models"]
        lines.append(
            f"| {key} | {v['scheduled']} | {v['flag']} | {v['pass']} | {v['skip']} | {v['unresolved']} | "
            f"{_pct(v['flag'], v['scheduled'], 2)} | {_pct(v['flag'], v['auditable'], 2)} | "
            f"{mm['flag']} / {mm['pass']} / {mm['unavailable']} |"
        )
    skips = {c: v["skip"] for c, v in v5["by_class_T25"].items() if v["skip"]}
    sq3 = v5["sq3_T5"]
    lines += [
        "",
        "Skips at T@25 by class: " + ", ".join(f"{c} {k}" for c, k in skips.items()) + ". Per-class auditable "
        "yield at T@25: " + ", ".join(
            f"{c} {v['flag']}/{v['auditable']}" for c, v in v5["by_class_T25"].items()
        ) + ".",
        "",
        f"SQ3 classes ({', '.join(sq3['classes'])}) at T@5: {sq3['flag']}/{sq3['scheduled']} scheduled "
        f"({_pct(sq3['flag'], sq3['scheduled'])}), {sq3['flag']}/{sq3['auditable']} auditable "
        f"({_pct(sq3['flag'], sq3['auditable'])}), {sq3['skip']} skips.",
        "",
        "Held-out V5 (pairs): "
        + "; ".join(
            f"{key} {v['flag']} flags, {v['auditable']}/{v['scheduled']} auditable"
            for key, v in v5["held_out"].items()
            if v["skip"] or v["flag"]
        )
        + "; every other held-out V5 cell is fully auditable with zero alerts.",
    ]
    natural = report["natural_llm"]
    v0 = report["v0_failures"]
    unconditional = report["llm_unconditional"]
    workload = unconditional["w_review_workload"]
    outcomes = v0["outcomes"]
    lines += [
        "",
        "## Natural LLM cohort",
        "",
        f"Of {v0['candidates']} generated candidates, {outcomes.get('optimal', 0)} were solved to optimality on the "
        f"nominal instance. {v0['contract_fail_total']} failed during loading or execution (CONTRACT_FAIL): "
        f"{outcomes.get('contract_fail:runtime', 0)} runtime failures, "
        f"{outcomes.get('contract_fail:prohibited_import', 0)} prohibited imports and "
        f"{outcomes.get('contract_fail:missing_imported_name', 0)} missing imported names. The solver proved "
        f"{outcomes.get('proven_infeasible', 0)} further candidate infeasible. Among the V0 passes the oracle found "
        f"{natural['oracle_faulty_v0_passing']} faulty and {natural['equivalent_v0_passing']} provisionally "
        f"equivalent candidates; it left {natural['unresolved']} unresolved.",
        "",
        "Unconditional denominators: every pair-level row uses all 404 negative pairs (101 provisional negatives × "
        "4 replicates); strict and region-only alerts are separate columns on that denominator. The last column is "
        "the draft's conditional denominator (404 minus region-only pairs), kept for traceability.",
        "",
        "| Validator | Faulty pairs | Faulty models | Strict pairs | Region-only pairs | Strict models | "
        "Region-only models | Draft conditional n |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, v in unconditional["rows"].items():
        lines.append(
            f"| {key} | {v['faulty_pairs']['k']}/{v['faulty_pairs']['n']} | {v['faulty_models']['k']}/"
            f"{v['faulty_models']['n']} | {v['strict_pairs']['k']}/{v['strict_pairs']['n']} | "
            f"{v['region_only_pairs']['k']}/{v['region_only_pairs']['n']} | {v['strict_models']['k']}/"
            f"{v['strict_models']['n']} | {v['region_only_models']['k']}/{v['region_only_models']['n']} | "
            f"{v['draft_conditional_denominator']} |"
        )
    v6u = unconditional["v6"]
    lines += [
        f"| V6 (models) | — | {v6u['faulty_models']['k']}/{v6u['faulty_models']['n']} | — | — | "
        f"{v6u['strict_models']['k']}/{v6u['strict_models']['n']} | — | — |",
        "",
        f"Review workload of {workload['validator']} at model level: {workload['models_flagged']} models to review "
        f"({workload['faulty_models_flagged']} oracle-faulty, {workload['negative_models_flagged']} provisional "
        f"negatives); observed precision {workload['faulty_models_flagged']}/{workload['models_flagged']} = "
        f"{100 * workload['precision']:.1f}% {_ci(workload['precision_wilson95'])}; workload among provisional "
        f"negatives {workload['negative_models_flagged']}/101 = {100 * workload['negative_workload']:.1f}% "
        f"{_ci(workload['negative_workload_wilson95'])}.",
    ]
    if report["input_status"]["v6"]:
        lines += [
            "",
            "### V6 pooled LLM results",
            "",
            "| Label | k/n | Wilson 95% | Vote split disagreement |",
            "|---|---:|---:|---:|",
        ]
        for key in ("llm:oracle_faulty", "llm:oracle_equivalent"):
            value = report["v6_cohort_summary"].get(key, {})
            interval = value.get("wilson95")
            ci = f"[{interval[0]:.3f}, {interval[1]:.3f}]" if interval else "—"
            disagreement = f"{value.get('vote_disagreement_n', 0)}/{value.get('vote_disagreement_denominator', 0)}"
            lines.append(f"| {key.split(':')[1]} | {value.get('k', '—')}/{value.get('n', '—')} | {ci} | {disagreement} |")
    probe = report["probe_miss_attribution"]
    by_probe = probe["alerts_by_probe"]
    lines += [
        "",
        "## Probe alerts on baseline-passing instances (instance level)",
        "",
        f"Of {probe['probe_instances']:,} comparisons eligible by position, {probe['value_flagged_not_probed']:,} "
        f"failed the value comparison and received no probes. Of the {probe['value_pass']:,} passes, "
        f"{probe['direct_x_c2r']} ({_pct(probe['direct_x_c2r'], probe['value_pass'])}) returned a candidate optimum "
        f"that failed injection into the reference (direct X_c2r witness); {probe['other_alert_only']:,} "
        f"({_pct(probe['other_alert_only'], probe['value_pass'])}) raised another probe alert without that direct "
        f"witness; {probe['no_alert']} ({_pct(probe['no_alert'], probe['value_pass'])}) raised none; "
        f"{probe['unresolved']} probes were unresolved. Alerts by probe: X {by_probe['X']} (c2r "
        f"{by_probe['X_c2r_infeasible']}, r2c {by_probe['X_r2c_infeasible']}, both {by_probe['X_both_directions']}), "
        f"S {by_probe['S']}, W {by_probe['W']}. {probe['w_only_infeasible_only']} passes have only a W infeasibility "
        f"alert and {probe['w_only_with_cost']} only W alerts with a cost sub-check; neither proves a violation of "
        "the specification. Model-level scoring by oracle label is separate from this instance-level count.",
    ]
    class_model = report["class_model_wilson"]
    names = [name for name in CLASS_TABLE_VALIDATORS if name in class_model["all"]]
    lines += [
        "",
        "## Model-level detection per class with Wilson 95% intervals",
        "",
        "Working assumption: models are treated as independent within a class; models of one specification share "
        "its template and reference, so the intervals describe this benchmark only.",
        "",
        "| Class | m | " + " | ".join(names) + " |",
        "|---|---:|" + "---|" * len(names),
    ]
    for cls, entry in class_model.items():
        cells = []
        for name in names:
            v = entry[name]
            cells.append(f"{v['k']}/{v['n']} {_ci(v['wilson95'])}" + (f" ({v['unresolved']} unav.)" if v["unresolved"] else ""))
        lines.append(f"| {cls} | {entry['models']} | " + " | ".join(cells) + " |")
    h2c = report["h2c"]
    det = h2c["faulty_detection"]
    overhead = h2c["solver_overhead"]
    lines += [
        "",
        "## H2c incremental probe results",
        "",
        f"At N=10, X/S/W added {det['incremental_detection_candidates']} detected mutant model "
        f"and {det['incremental_detection']} detected candidate-replicate suites. "
        f"Across the paired suites (mutants, references and controls), the probes added "
        f"{overhead['added_solver_calls']:,} solver calls and {overhead['added_wall_seconds']:.2f} recorded seconds "
        "under the draft convention. The JSON lists each control's strict and region-only counts.",
        "",
    ]
    if or10 := report.get("or10_adjudication"):
        archived, adjudicated = or10["flags_by_relation_archived"], or10["flags_by_relation_adjudicated"]
        lines += [
            "## OR-10 adjudication of three V4 subchecks (post-freeze, reported separately)",
            "",
            f"{or10['policy']} Source: {or10['source']} ({or10['flags_rechecked']:,} archived V4 flags re-checked "
            f"with presolve off; complete scan: {or10['complete_scan']}). Certified solver artefacts: "
            + "; ".join(f"{a['spec_id']}/{a['candidate_id']} on {a['instance_id']} ({a['relation']})"
                        for a in or10["certified_artefacts"])
            + ".",
            "",
            "V4 flags per relation, archived → adjudicated: "
            + "; ".join(f"{rel} {archived[rel]:,} → {adjudicated[rel]:,}" for rel in archived)
            + ". Changed counts (arms "
            + ", ".join(or10["arms_changed"])
            + f"; control outcomes changed: {or10['controls_changed']}): "
            + "; ".join(f"pairs {k} {v['archived']} → {v['adjusted']}" for k, v in or10["mutant_pairs_flagged"].items())
            + "; "
            + "; ".join(
                f"models {k} {v['mutant_models_flagged_archived']} → {v['mutant_models_flagged_adjusted']}"
                for k, v in or10["mutant_models_flagged"].items()
            )
            + "; "
            + "; ".join(f"class {k} {v['archived']}/{v['pairs']} → {v['adjusted']}/{v['pairs']}"
                        for k, v in or10["class_pairs_flagged"].items())
            + ".",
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
