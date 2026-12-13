"""Markdown tables for one run (D-005 reporting columns: raw alerts, confirmed decision errors, region-only,
formulation quality, unresolved are kept apart; false alarms per control, never pooled)."""

from __future__ import annotations

from collections import defaultdict
from statistics import fmean
from typing import Any, Iterable

from optval.types import CandidateSpec


def _md(header: list[str], rows: Iterable[list[Any]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def validator_columns(budgets: tuple[int, ...]) -> list[tuple[str, int]]:
    cols = [("V0", n) for n in budgets] + [("V1", 1)]
    cols += [("V2", n) for n in budgets] + [("V3p", n) for n in budgets]
    return cols


def _col_name(v: str, n: int) -> str:
    return "V1" if v == "V1" else f"{v}@{n}"


class Index:
    """Validator results keyed by (candidate, validator, budget) -> list over replicates."""

    def __init__(self, results: dict[str, dict[str, Any]]) -> None:
        self.flags: dict[tuple[str, str, int], list[bool]] = defaultdict(list)
        self.unres: dict[tuple[str, str, int], int] = defaultdict(int)
        self.cf: dict[tuple[str, str, int], int] = defaultdict(int)
        self.wall: dict[tuple[str, int], list[float]] = defaultdict(list)
        self.ref_solves: dict[tuple[str, int], list[int]] = defaultdict(list)
        self.cand_solves: dict[tuple[str, int], list[int]] = defaultdict(list)
        self.by_rep: dict[tuple[str, str, int, int], bool] = {}
        for cid, res in results.items():
            for vr in res.get("validator_results", []):
                key = (cid, vr["validator"], vr["budget"])
                self.flags[key].append(vr["flagged"])
                self.unres[key] += vr["n_unresolved"]
                self.cf[key] += vr["n_contract_fail"]
                self.wall[(vr["validator"], vr["budget"])].append(vr["wall_time_s"])
                self.ref_solves[(vr["validator"], vr["budget"])].append(vr["reference_solves"])
                self.cand_solves[(vr["validator"], vr["budget"])].append(vr["candidate_solves"])
                self.by_rep[(cid, vr["validator"], vr["budget"], vr["replicate"])] = vr["flagged"]

    def cell(self, cid: str, v: str, n: int) -> str:
        f = self.flags.get((cid, v, n), [])
        s = f"{sum(f)}/{len(f)}"
        if self.unres.get((cid, v, n)):
            s += f" (u{self.unres[(cid, v, n)]})"
        return s


def oracle_table(specs: list[CandidateSpec], results: dict[str, dict[str, Any]], profiles: list[str]) -> str:
    header = ["candidate", "kind", "class", "oracle label", "separating"] + profiles + ["reasons", "own-obj inconsistent", "unresolved"]
    rows = []
    for s in specs:
        v = results[s.candidate_id]["verdict"]
        per = [f"{v['separating_by_profile'].get(p, 0)}/{v['n_by_profile'].get(p, 0)}" for p in profiles]
        reasons = ", ".join(f"{k} {n}" for k, n in sorted(v["reasons"].items())) or "-"
        rows.append([s.candidate_id, s.kind, s.error_class or "-", v["label"], f"{v['n_separating']}/{v['n_instances']}",
                     *per, reasons, v["n_reported_inconsistent"], v["n_unresolved"]])
    return _md(header, rows)


def detection_table(mutants: list[CandidateSpec], results: dict[str, dict[str, Any]], idx: Index,
                    budgets: tuple[int, ...], replicates: int) -> str:
    cols = validator_columns(budgets)
    header = ["mutant", "class", "oracle"] + [_col_name(v, n) for v, n in cols]
    rows = []
    faulty = [m for m in mutants if results[m.candidate_id]["verdict"]["label"] == "faulty"]
    for m in mutants:
        label = results[m.candidate_id]["verdict"]["label"]
        rows.append([m.candidate_id, m.error_class, label] + [idx.cell(m.candidate_id, v, n) for v, n in cols])
    agg = ["**DR (faulty)**", f"n={len(faulty)}", f"x{replicates} reps"]
    for v, n in cols:
        k = sum(sum(idx.flags.get((m.candidate_id, v, n), [])) for m in faulty)
        tot = sum(len(idx.flags.get((m.candidate_id, v, n), [])) for m in faulty)
        agg.append(f"**{k}/{tot} ({100 * k / tot:.0f}%)**" if tot else "-")
    rows.append(agg)
    return _md(header, rows)


def false_alarm_table(controls: list[CandidateSpec], idx: Index, budgets: tuple[int, ...]) -> str:
    cols = validator_columns(budgets)
    header = ["control", "class"] + [_col_name(v, n) for v, n in cols]
    rows = [[c.candidate_id, c.error_class or "-"] + [idx.cell(c.candidate_id, v, n) for v, n in cols] for c in controls]
    return _md(header, rows)


def runtime_table(idx: Index, budgets: tuple[int, ...]) -> str:
    header = ["validator", "N", "candidate solves / check", "reference solves / check (cached)", "mean wall s / check", "checks"]
    rows = []
    for v, n in validator_columns(budgets):
        w = idx.wall.get((v, n), [])
        if not w:
            continue
        rows.append([v, n, f"{fmean(idx.cand_solves[(v, n)]):.0f}", f"{fmean(idx.ref_solves[(v, n)]):.0f}",
                     f"{fmean(w):.3f}", len(w)])
    return _md(header, rows)


def quality_table(quality: list[dict[str, Any]]) -> str:
    header = ["model", "n", "mean LP gap", "max LP gap", "mean B&B nodes", "mean solve s (wall)", "max solve s (wall)",
              "mean solve s (CPU)", "max solve s (CPU)"]
    rows = [[q["candidate_id"], q["n"], f"{q['mean_lp_gap']:.4f}", f"{q['max_lp_gap']:.4f}", f"{q['mean_nodes']:.1f}",
             f"{q['mean_solve_time_s']:.3f}", f"{q['max_solve_time_s']:.3f}", f"{q['mean_cpu_time_s']:.3f}",
             f"{q['max_cpu_time_s']:.3f}"] for q in quality]
    return _md(header, rows)


def k2_check(mutants: list[CandidateSpec], results: dict[str, dict[str, Any]], idx: Index, replicates: int) -> tuple[str, dict[str, Any]]:
    """Early K2 signal (D-001): fires if < 10% of faulty mutants pass the nominal check AND V2 kills >= 95% at N=5.

    "Pass the nominal check" = not flagged by V1 on the replicate's nominal instance. V1 compares status, so it
    already flags everything V0 would flag on that instance (contract failure, non-optimal status); V0@1 runs on an
    R instance and is therefore not part of this definition."""
    faulty = [m.candidate_id for m in mutants if results[m.candidate_id]["verdict"]["label"] == "faulty"]
    pairs = [(c, r) for c in faulty for r in range(replicates)]
    if not pairs:
        return "No faulty mutants; K2 not evaluable.", {}

    def flagged(c: str, v: str, n: int, r: int) -> bool:
        return idx.by_rep.get((c, v, n, r), False)

    passing_v1 = [(c, r) for c, r in pairs if not flagged(c, "V1", 1, r)]
    v2_5 = sum(flagged(c, "V2", 5, r) for c, r in pairs)
    blind = len(passing_v1) / len(pairs)
    kill5 = v2_5 / len(pairs)
    fires = blind < 0.10 and kill5 >= 0.95
    lines = [
        f"- Faulty mutant x replicate pairs: {len(pairs)} ({len(faulty)} mutants x {replicates} replicates)",
        f"- **Blind share** (pass V1, which subsumes V0, on the nominal instance): {len(passing_v1)}/{len(pairs)} = {100 * blind:.1f}%",
        f"- **V2 detection at N=5** (all faulty pairs): {v2_5}/{len(pairs)} = {100 * kill5:.1f}%",
    ]
    if passing_v1:
        for v, n in (("V2", 5), ("V2", 10), ("V3p", 5), ("V3p", 10)):
            k = sum(flagged(c, v, n, r) for c, r in passing_v1)
            lines.append(f"- Of the V1-passing pairs, caught by {v}@{n}: {k}/{len(passing_v1)}")
        lines.append("- V1-passing pairs: " + ", ".join(f"{c}(r{r})" for c, r in passing_v1))
    lines.append(
        f"- **K2 early signal: {'FIRES' if fires else 'does not fire'}** "
        f"(condition: blind share < 10% AND V2@5 >= 95%)"
    )
    return "\n".join(lines), {"blind_share": blind, "v2_at_5": kill5, "fires": fires, "pairs": len(pairs),
                              "passing_v1": len(passing_v1),
                              "passing_v1_pairs": [f"{c}(r{r})" for c, r in passing_v1]}


def detection_summary(cids: list[str], idx: Index, budgets: tuple[int, ...]) -> dict[str, dict[str, Any]]:
    """Compact per-candidate counts for summary.json: {candidate: {column: {flagged, n, unresolved, contract_fail}}}."""
    out: dict[str, dict[str, Any]] = {}
    for cid in cids:
        row: dict[str, Any] = {}
        for v, n in validator_columns(budgets):
            f = idx.flags.get((cid, v, n), [])
            row[_col_name(v, n)] = {"flagged": sum(f), "n": len(f), "unresolved": idx.unres.get((cid, v, n), 0),
                                    "contract_fail": idx.cf.get((cid, v, n), 0)}
        out[cid] = row
    return out
