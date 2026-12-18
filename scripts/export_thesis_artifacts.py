#!/usr/bin/env python3
"""Export the Chapter 5 tables and figures from the saved result summaries.

The exporter reads only the versioned JSON summaries. It makes no solver or API call and does not read the
gitignored raw archives:

    results/mutants/summary.json           G2 run: V0-V3, probes X, S and W, controls, miss attribution
    results/ref_free_mutants/summary.json  Sprint 3A run: V4 and V5 (also the D-004 class of each mutant)
    results/llm_full/summary.json          held-out LLM cohort of protocol-v1
    results/v6_critic/summary.json         V6 critic batch
    results/final/stats_summary.json       pre-registered tests, cost-recall rows in every cost convention, H2c,
                                           V5 yield and skips, held-out denominators, specification-level
                                           sensitivity and model-level class intervals (experiments/run_stats.py
                                           derives these from the archives)

It writes booktabs ``tabular`` fragments to ``<thesis>/tables/`` (captions and labels stay in the chapter, which
loads them with ``\\input{tables/...}``) and vector PDFs to ``<thesis>/figures/``. The same inputs give
byte-identical outputs. Internal consistency checks raise ``ValueError`` instead of exporting a wrong number.

Percentages: a share strictly between 0 and 1 never prints as 0 or 100; the exporter adds decimals until it does not
(423/424 prints as 99.8).

matplotlib is needed for the figures; it is not a runtime dependency of ``optval`` and is declared as the
optional extra ``thesis`` (``pip install -e ".[thesis]"``).

Usage (from the repository root):
    .venv/bin/python scripts/export_thesis_artifacts.py [--results results] [--thesis thesis]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, to_rgba  # noqa: E402
from matplotlib.legend import Legend  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
CLASSES: tuple[str, ...] = ("A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3",
                            "D1", "D2", "D3", "D4", "E1", "E2", "E3")
CONTROLS: tuple[str, ...] = ("REF", "N1", "N2", "N3", "N4", "N5")
SPECS: tuple[str, ...] = ("F1-base", "F1-a", "F1-b", "F1-c", "F2-base", "F2-a", "F2-b", "F2-c")
BUDGETS: tuple[int, ...] = (1, 5, 10, 25)
PROBE_BUDGETS: tuple[int, ...] = (1, 5, 10)
TIGHTENING: tuple[str, ...] = ("A2", "B3", "D2")
Z95 = 1.959963984540054
N_MUTANTS = 106
N_CONTROLS = 41

# Okabe-Ito palette (colour-blind safe).
OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "vermillion": "#D55E00", "purple": "#CC79A7", "grey": "#7F7F7F"}

Json = dict[str, Any]


# ---------------------------------------------------------------------------------------------------------------------
# Counts and formatting
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Count:
    """k flagged out of n units (pairs, instances or models)."""

    k: int
    n: int

    def __add__(self, other: Count) -> Count:
        return Count(self.k + other.k, self.n + other.n)

    @property
    def rate(self) -> float | None:
        return self.k / self.n if self.n else None


ZERO = Count(0, 0)


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for k successes in n trials."""
    if n <= 0:
        raise ValueError("Wilson interval needs n > 0")
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z / denom * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, centre - half), min(1.0, centre + half)


def pct(c: Count, digits: int = 0) -> str:
    """Percentage with ``digits`` decimals. A share strictly between 0 and 1 gets more decimals until it no longer
    prints as 0 or 100, so an incomplete count never reads as complete."""
    if c.rate is None:
        return "--"
    value = 100 * c.rate
    text = f"{value:.{digits}f}"
    while 0 < c.k < c.n and float(text) in (0.0, 100.0):
        digits += 1
        text = f"{value:.{digits}f}"
    return text


def kn(c: Count, digits: int = 0) -> str:
    """'k/n (pp)' with the percentage in parentheses; '--' for an empty denominator."""
    return "--" if not c.n else f"{c.k}/{c.n} ({pct(c, digits)})"


def frac(d: Mapping[str, Any]) -> str:
    return f"{d['k']}/{d['n']}"


def thousands(x: float | int) -> str:
    return f"{int(round(x)):,}"


def fmt_p(p: float | None) -> str:
    if p is None:
        return "--"
    if p >= 0.001:
        return f"{p:.4g}"
    mantissa, exponent = f"{p:.3e}".split("e")
    return f"${float(mantissa):.3g}\\cdot10^{{{int(exponent)}}}$"


def fmt_p3(p: float) -> str:
    """p-value with three significant digits (the ledger's 0.0391)."""
    return f"{p:.3g}"


def note(text: str) -> list[str]:
    """A table note under the tabular, wrapped at the text width, so a long note never widens the table."""
    return ["", "\\smallskip", "", f"\\begin{{minipage}}{{\\linewidth}}\\raggedright {text}\\end{{minipage}}"]


def share(c: Count) -> str:
    """Percentage of a total row: one decimal unless the share is exactly 0 or 1."""
    return pct(c, 1) if 0 < c.k < c.n else pct(c)


def tt(name: str) -> str:
    return "\\texttt{" + name.replace("_", "\\_") + "}"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"consistency check failed: {message}")


# ---------------------------------------------------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Inputs:
    mutants: Json
    ref_free: Json
    llm: Json
    v6: Json
    stats: Json


def load_inputs(results: Path) -> Inputs:
    def load(rel: str) -> Json:
        with (results / rel).open(encoding="utf-8") as handle:
            return json.load(handle)

    return Inputs(mutants=load("mutants/summary.json"), ref_free=load("ref_free_mutants/summary.json"),
                  llm=load("llm_full/summary.json"), v6=load("v6_critic/summary.json"),
                  stats=load("final/stats_summary.json"))


def mutant_classes(inp: Inputs) -> dict[str, str]:
    """Map 'spec/candidate' of every oracle-faulty mutant to its D-004 class."""
    classes = {key: c["error_class"] for key, c in inp.ref_free["candidates"].items() if c["kind"] == "mutant"}
    faulty = {key for key, o in inp.mutants["oracle"].items() if o["label"] == "faulty"}
    require(faulty == set(classes), "faulty mutants of G2 and Sprint 3A differ")
    require(len(classes) == N_MUTANTS, f"expected {N_MUTANTS} faulty mutants, found {len(classes)}")
    for key, cls in classes.items():
        require(cls in CLASSES and key.split("/", 1)[1].startswith(cls), f"class of {key} is {cls}")
    return classes


def g2_pairs(inp: Inputs, classes: Mapping[str, str], key: str, cls: str | None = None) -> Count:
    """Faulty mutant x replicate pairs flagged by a reference-based validator (G2 run)."""
    total = ZERO
    for mkey, c in classes.items():
        if cls is None or c == cls:
            d = inp.mutants["detection"][mkey][key]
            total += Count(d["flagged"], d["n"] - d["unresolved"])
    return total


def rf_pairs(inp: Inputs, validator: str, arm_budget: str, cls: str | None = None) -> Count:
    """Faulty mutant x replicate pairs flagged by V4 or V5 per *scheduled* pair (Sprint 3A run): the denominator
    keeps V5 skips, so V5 cells are a yield per scheduled pair."""
    total = ZERO
    for c in CLASSES if cls is None else (cls,):
        r = inp.ref_free["metrics"]["classes"][validator][c][arm_budget]["replicates"]
        total += Count(r["flagged"], r["resolved"])
    return total


def v6_models(inp: Inputs, cls: str | None = None) -> Count:
    total = ZERO
    for c in CLASSES if cls is None else (cls,):
        d = inp.v6["mutant_detection"][c]
        total += Count(d["k"], d["n"])
    return total


def llm_rate(inp: Inputs, key: str, field: str = "faulty_detection") -> Count:
    d = inp.llm["validators"][key][field]
    return Count(d["numerator"], d["denominator"])


def llm_v5_scheduled(inp: Inputs, arm: str, budget: int) -> Count:
    """V5 alerts per scheduled pair of the 12 held-out faults (skips stay in the denominator)."""
    d = inp.stats["v5_yield"]["held_out"][f"oracle_faulty:{arm}@{budget}"]
    return Count(d["flag"], d["scheduled"])


# ---------------------------------------------------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------------------------------------------------

MatrixColumn = tuple[str, Callable[[str | None], Count]]


def matrix_columns(inp: Inputs, classes: Mapping[str, str]) -> list[MatrixColumn]:
    return [
        ("V1", lambda c: g2_pairs(inp, classes, "V1@1", c)),
        ("V2@5", lambda c: g2_pairs(inp, classes, "V2@5", c)),
        ("V3@5", lambda c: g2_pairs(inp, classes, "V3@5", c)),
        ("V2+XSW@5", lambda c: g2_pairs(inp, classes, "V2+XSW@5", c)),
        ("V3+XSW@5", lambda c: g2_pairs(inp, classes, "V3+XSW@5", c)),
        ("V4@T@25", lambda c: rf_pairs(inp, "V4", "T@25", c)),
        ("V5@T@25", lambda c: rf_pairs(inp, "V5", "T@25", c)),
        ("V6", lambda c: v6_models(inp, c)),
    ]


def _split_name(name: str) -> tuple[str, str]:
    """Two header lines, validator and budget: 'V2+XSW@5' -> ('V2+XSW', '@5'), 'V4@T@25' -> ('V4', '@T@25')."""
    head, _, tail = name.partition("@")
    return head, f"@{tail}" if tail else ""


MATRIX_NAMES = ("V1", "V2@5", "V3@5", "V2+XSW@5", "V3+XSW@5", "V4@T@25", "V5@T@25", "V6")


def table_class_matrix(inp: Inputs, classes: Mapping[str, str]) -> str:
    """Cells count flagged units of the row's denominator: 4m pairs, or the m models for V6. V5 counts alerts per
    scheduled pair; its skips have their own column. The last row gives the overall percentages (Fig. 2 gives the
    per-class rates)."""
    cols = matrix_columns(inp, classes)
    require(tuple(name for name, _ in cols) == MATRIX_NAMES, "columns of the class matrix")
    sizes = {c: sum(1 for v in classes.values() if v == c) for c in CLASSES}
    by_class = inp.stats["v5_yield"]["by_class_T25"]
    total = inp.stats["v5_yield"]["mutants"]["T@25"]
    heads = [_split_name(name) for name, _ in cols[:-1]]
    lines = [
        "\\begin{tabular}{@{}lrr*{9}{r}@{}}",
        "\\toprule",
        " & & & \\multicolumn{5}{c}{\\textbf{Reference-based}} & \\multicolumn{3}{c}{\\textbf{Reference-free}}"
        " & \\textbf{Critic} \\\\",
        "\\cmidrule(lr){4-8}\\cmidrule(lr){9-11}\\cmidrule(l){12-12}",
        " & & & " + " & ".join(f"\\textbf{{{head}}}" for head, _ in heads) + " & \\textbf{V5} & \\textbf{V6} \\\\",
        "\\textbf{Class} & $m$ & $4m$ & " + " & ".join(tail for _, tail in heads) + " & skip & \\\\",
        "\\midrule",
    ]

    def counts(c: str | None, m: int) -> list[Count]:
        out = []
        for name, fn in cols:
            v = fn(c)
            require(v.n == (m if name == "V6" else 4 * m), f"denominator of {name}/{c or 'all'}: {v.n}")
            out.append(v)
        return out

    def cells(values: Sequence[str], skip: str) -> str:
        return " & ".join([*values[:-1], skip, values[-1]])

    for c in CLASSES:
        label = f"{c}$^{{*}}$" if c in TIGHTENING else c
        m = sizes[c]
        v5 = rf_pairs(inp, "V5", "T@25", c)
        require(v5 == Count(by_class[c]["flag"], by_class[c]["scheduled"]), f"V5 yield of {c} vs stats")
        row = counts(c, m)
        lines.append(f"{label} & {m} & {4 * m} & " + cells([str(v.k) for v in row], str(by_class[c]["skip"]))
                     + " \\\\")
    flag, scheduled, auditable = total["flag"], total["scheduled"], total["auditable"]
    row = counts(None, N_MUTANTS)
    lines += [
        "\\midrule",
        f"All & {N_MUTANTS} & {4 * N_MUTANTS} & " + cells([str(v.k) for v in row], str(total["skip"])) + " \\\\",
        "\\% & & & " + cells([share(v) for v in row], share(Count(total["skip"], scheduled))) + " \\\\",
        "\\bottomrule", "\\end{tabular}",
    ]
    skips = ", ".join(f"{c} {by_class[c]['skip']}" for c in CLASSES if by_class[c]["skip"])
    lines += note(f"V5@T@25: {flag} alerts, {total['pass']} passes and {total['skip']} skips of {scheduled} scheduled "
                  f"pairs, so {pct(Count(flag, scheduled), 1)}\\,\\% per scheduled pair and {flag}/{auditable} = "
                  f"{pct(Count(flag, auditable), 1)}\\,\\% per auditable pair. Skips by class: {skips}.")
    lines.append("")
    # Cross-checks against figures quoted in the summaries and the referee ledger.
    require(cols[0][1](None) == Count(331, 424), "V1 pairs 331/424")
    require(cols[3][1](None) == Count(423, 424), "V2+XSW@5 pairs 423/424")
    require(cols[4][1](None) == Count(419, 424), "V3+XSW@5 pairs 419/424")
    require(cols[-1][1](None) == Count(106, 106), "V6 106/106")
    require(rf_pairs(inp, "V5", "T@25") == Count(flag, scheduled), "V5 total yield vs stats")
    require(skips == "C1 4, C3 3, D2 2", f"V5 skips at T@25 by class: {skips}")
    return "\n".join(lines)


def _probe_split(fa: Json, control: str) -> dict[str, tuple[int, int, int]]:
    """Per probe and direction: (strict flags, region-only flags, probed instances) for one control model."""
    sub: Mapping[str, int] = fa.get("probe_sub", {})
    flags = fa["probe_flags"]

    def subsum(prefix: str) -> int:
        return sum(v for k, v in sub.items() if k.startswith(prefix))

    region_kinds = {"X.r2c_infeasible", "W.infeasible"} if control == "N3" else set()
    out: dict[str, tuple[int, int, int]] = {}
    for name, prefix, probe in (("X_c2r", "X.c2r", "X"), ("X_r2c", "X.r2c", "X"), ("S", "S.", "S"), ("W", "W.", "W")):
        total = subsum(prefix)
        region = sum(v for k, v in sub.items() if k.startswith(prefix) and k in region_kinds)
        require(0 <= region <= total, f"region-only flags of {name}")
        out[name] = (total - region, region, flags[probe][1])
    return out


def table_controls(inp: Inputs) -> str:
    rows: dict[str, dict[str, tuple[Count, int]]] = {}
    unit: dict[str, str] = {}

    def add(row: str, control: str, strict: Count, region: int, kind: str) -> None:
        current = rows.setdefault(row, {}).get(control, (ZERO, 0))
        rows[row][control] = (current[0] + strict, current[1] + region)
        unit[row] = kind

    strict_total = region_total = 0
    for key, fa in inp.mutants["false_alarms"].items():
        control = fa["class"]
        require(control in CONTROLS, f"control kind of {key}")
        strict_total += fa["strict_false_alarms"]
        region_total += fa["region_only"]
        for vkey, label in (("V0@25", "V0@25"), ("V1", "V1"), ("V2@25", "V2@25"), ("V3@25", "V3@25")):
            flagged, n = fa["validator_flags"][vkey]
            add(label, control, Count(flagged, n), 0, "pairs")
        for name, (strict, region, n) in _probe_split(fa, control).items():
            add(name, control, Count(strict, n), region, "instances")
    for validator in ("V4", "V5"):
        for arm in ("R", "T"):
            for control in CONTROLS:
                r = inp.ref_free["metrics"]["controls"][validator][control][f"{arm}@25"]["replicates"]
                add(f"{validator}@{arm}@25", control, Count(r["flagged"], r["resolved"]), 0, "pairs")
    for control in CONTROLS:
        d = inp.v6["control_false_alarms"][control]
        add("V6", control, Count(d["k"], d["n"]), 0, "models")

    computed_strict = sum(cell[0].k for r in rows.values() for cell in r.values())
    computed_region = sum(cell[1] for r in rows.values() for cell in r.values())
    require(strict_total == 0 and computed_strict == 0, "strict false alarms on REF and N1-N5 are zero")
    require(region_total == computed_region, "region-only flags agree with the G2 summary")

    order = ["V0@25", "V1", "V2@25", "V3@25", "X_c2r", "X_r2c", "S", "W",
             "V4@R@25", "V4@T@25", "V5@R@25", "V5@T@25", "V6"]
    # Display labels name arm and budget (V0 runs on the R suite; V1 on one nominal instance per replicate).
    CONTROL_ROW_LABELS = {"V0@25": "V0 R@25", "V1": "V1 nominal", "V2@25": "V2 R@25", "V3@25": "V3 T@25",
                          "V4@R@25": "V4 R@25", "V4@T@25": "V4 T@25", "V5@R@25": "V5 R@25", "V5@T@25": "V5 T@25"}
    lines = [
        "\\begin{tabular}{@{}llrrrrrr@{}}",
        "\\toprule",
        "\\textbf{Validator} & \\textbf{Unit} & " + " & ".join(f"\\textbf{{{c}}}" for c in CONTROLS) + " \\\\",
        "\\midrule",
    ]
    for i, row in enumerate(order):
        if i in (4, 8, 12):
            lines.append("\\midrule")
        name = tt(row) if row.startswith("X_") else CONTROL_ROW_LABELS.get(row, row)
        cells = []
        for control in CONTROLS:
            count, region = rows[row][control]
            cell = f"{count.k}/{count.n}"
            if region:
                cell += f" ({region}\\,r.o.)"
            cells.append(cell)
        lines.append(f"{name} & {unit[row]} & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    return "\n".join(lines)


V0_NAMES = {"contract_fail:runtime": "runtime errors", "contract_fail:prohibited_import": "imports the sandbox policy prohibits",
            "contract_fail:missing_imported_name": "missing imported names", "contract_fail:import_other": "other import errors"}


def _v0_split(outcomes: Mapping[str, int]) -> tuple[int, int]:
    """OR-14 hierarchy: contract failures (any cause), then candidates the solver proved infeasible."""
    other = {k: v for k, v in outcomes.items()
             if k not in ("optimal", "proven_infeasible") and not k.startswith("contract_fail:")}
    require(not other, f"unclassified V0 outcomes {other}")
    contract = sum(v for k, v in outcomes.items() if k.startswith("contract_fail:"))
    return contract, outcomes.get("proven_infeasible", 0)


def _contract_causes(outcomes: Mapping[str, int]) -> str:
    causes = sorted(((k, v) for k, v in outcomes.items() if k.startswith("contract_fail:")), key=lambda kv: (-kv[1], kv[0]))
    return ", ".join(f"{v} {V0_NAMES[k]}" for k, v in causes)


LLM_ROWS = (("V1", "V1"), ("V2@10 (R)", "V2@10:R"), ("V3@10 (T)", "V3@10:T"), ("V2+XSW@1 (R)", "V2+XSW@1:R"),
            ("V3+XSW@1 (T)", "V3+XSW@1:T"), ("W@10 (T)", "W@T@10:T"), ("V4@25 (T)", "V4@25:T"),
            ("V5@25 (T)", "V5@25:T"))


def table_llm(inp: Inputs) -> str:
    gens = list(inp.llm["v0_by_generator"])
    v0 = inp.llm["v0_by_generator"]
    oracle = inp.llm["oracle_by_generator"]
    failures = inp.stats["v0_failures"]
    lines = [
        "\\begin{tabular}{@{}lrrrrrr@{}}",
        "\\toprule",
        " & & \\multicolumn{2}{c}{\\textbf{V0 failures}} & \\multicolumn{3}{c}{\\textbf{Oracle on V0 passes}} \\\\",
        "\\cmidrule(lr){3-4}\\cmidrule(l){5-7}",
        "\\textbf{Generator} & \\textbf{V0 pass} & \\textbf{contract} & \\textbf{infeasible} & \\textbf{faulty}"
        " & \\textbf{no sep.} & \\textbf{unres.} \\\\",
        "\\midrule",
    ]
    tot_gen = tot_pass = tot_faulty = tot_equiv = tot_unres = 0
    for g in gens:
        counts = v0[g]["counts"]
        npass = counts.get("pass", 0)
        outcomes = failures["per_generator"][g]
        require(outcomes.get("optimal", 0) == npass, f"V0 passes of {g} vs stats")
        require(sum(outcomes.values()) == v0[g]["n_candidates"], f"V0 outcomes of {g} cover the cohort")
        contract, infeasible = _v0_split(outcomes)
        oc = oracle[g]["counts"]
        faulty, equiv = oc.get("oracle_faulty", 0), oc.get("oracle_equivalent", 0)
        unres = oc.get("unresolved", 0) + oc.get("oracle_unresolved", 0)
        require(faulty + equiv + unres == npass, f"oracle labels of {g} cover the V0 passes")
        lines.append(f"\\texttt{{{g}}} & {kn(Count(npass, v0[g]['n_candidates']), 1)} & {contract} & {infeasible}"
                     f" & {kn(Count(faulty, npass), 1)} & {equiv} & {unres} \\\\")
        tot_gen += v0[g]["n_candidates"]
        tot_pass += npass
        tot_faulty += faulty
        tot_equiv += equiv
        tot_unres += unres
    lo, hi = wilson(tot_faulty, tot_pass)
    require(failures["record_status"].get("CONTRACT_FAIL") == failures["contract_fail_total"],
            "contract failures agree with the saved V0 statuses")
    contract, infeasible = _v0_split(failures["outcomes"])
    require((contract, infeasible) == (14, 1), f"V0 failures {contract} contract, {infeasible} infeasible (OR-14)")
    lines += [
        "\\midrule",
        f"Total & {kn(Count(tot_pass, tot_gen), 1)} & {contract} & {infeasible} & "
        f"{kn(Count(tot_faulty, tot_pass), 1)} & {tot_equiv} & {tot_unres} \\\\",
        f" & & & & \\multicolumn{{3}}{{l}}{{Wilson 95\\%: {100 * lo:.1f}--{100 * hi:.1f}\\%}} \\\\",
        "\\bottomrule",
        "\\end{tabular}",
    ]
    lines += note(f"V0 contract failures: {_contract_causes(failures['outcomes'])}; no other V0 outcome occurred.")
    lines += [
        "",
        "\\medskip",
        "",
        "\\begin{tabular}{@{}lrrrrrr@{}}",
        "\\toprule",
        f" & \\multicolumn{{2}}{{c}}{{\\textbf{{{tot_faulty} oracle-faulty}}}}"
        f" & \\multicolumn{{4}}{{c}}{{\\textbf{{{tot_equiv} provisional negatives}}}} \\\\",
        "\\cmidrule(lr){2-3}\\cmidrule(l){4-7}",
        " & & & \\multicolumn{2}{c}{\\textbf{strict alarms}} & \\multicolumn{2}{c}{\\textbf{region-only}} \\\\",
        "\\cmidrule(lr){4-5}\\cmidrule(l){6-7}",
        "\\textbf{Validator} & \\textbf{pairs} & \\textbf{models} & \\textbf{pairs} & \\textbf{models}"
        " & \\textbf{pairs} & \\textbf{models} \\\\",
        "\\midrule",
    ]
    require(tot_faulty == inp.stats["natural_llm"]["oracle_faulty_v0_passing"], "faulty count vs stats")
    require(tot_equiv == inp.stats["natural_llm"]["equivalent_v0_passing"], "equivalent count vs stats")
    unconditional = inp.stats["llm_unconditional"]
    for label, key in LLM_ROWS:
        v = unconditional["rows"][key]
        require(Count(v["faulty_pairs"]["k"], v["faulty_pairs"]["n"]) == llm_rate(inp, key),
                f"faulty pairs of {key} vs LLM summary")
        require(v["strict_pairs"]["n"] == 4 * tot_equiv and v["strict_pairs"]["k"] == 0,
                f"unconditional strict denominator of {key}")
        require(v["region_only_pairs"]["n"] == 4 * tot_equiv, f"unconditional region-only denominator of {key}")
        lines.append(
            f"{label} & {kn(Count(v['faulty_pairs']['k'], v['faulty_pairs']['n']), 1)} & {frac(v['faulty_models'])} & "
            f"{frac(v['strict_pairs'])} & {frac(v['strict_models'])} & "
            f"{kn(Count(v['region_only_pairs']['k'], v['region_only_pairs']['n']), 1)} & "
            f"{frac(v['region_only_models'])} \\\\")
    v6 = unconditional["v6"]
    det, fa = inp.v6["llm_fault_detection"], inp.v6["llm_equivalent_false_alarms"]
    require(Count(v6["faulty_models"]["k"], v6["faulty_models"]["n"]) == Count(det["k"], det["n"]), "V6 faults")
    require(Count(v6["strict_models"]["k"], v6["strict_models"]["n"]) == Count(fa["k"], fa["n"]), "V6 negatives")
    w = unconditional["w_review_workload"]
    lines += [
        f"V6 & -- & {frac(v6['faulty_models'])} & -- & {frac(v6['strict_models'])} & -- & -- \\\\",
        "\\bottomrule", "\\end{tabular}",
    ]
    lines += note(
        f"Review workload of W@10 (T): {w['models_flagged']} models ({w['faulty_models_flagged']} oracle-faulty, "
        f"{w['negative_models_flagged']} provisional negatives), a precision of {w['faulty_models_flagged']}/"
        f"{w['models_flagged']} = {pct(Count(w['faulty_models_flagged'], w['models_flagged']), 1)}\\,\\%; it sends "
        f"{w['negative_models_flagged']}/{tot_equiv} = {pct(Count(w['negative_models_flagged'], tot_equiv), 1)}\\,\\%"
        " of the negatives to review.")
    lines.append("")
    return "\n".join(lines)


CONFIRMATORY_LABELS = {
    "D005-1": ("V3@10 vs.\\ V2@10, faulty mutants that V1 misses", "H2b"),
    "D005-2": ("V5@T@5 vs.\\ V4@T@5, mutants of B2 and D1--D4", "SQ3"),
    "D005-3": ("V6 vs.\\ V5@T@10, detection on all mutants", "SQ4"),
    "D005-4": ("V6 vs.\\ V5@T@10, false alarms on N1--N5", "SQ4"),
    "D005-5": ("V3+XSW@10 vs.\\ V3@10, faulty mutants that V1 misses", "H2c"),
}
CONFIRMATORY_NAMES = {
    "D005-1": "V3@10 vs V2@10, V1-pass faulty mutants",
    "D005-2": "V5@T@5 vs V4@T@5, B2 and D1-D4",
    "D005-3": "V6 vs V5@T@10 detection",
    "D005-4": "V6 vs V5@T@10 false alarms, pooled N1-N5 controls",
    "D005-5": "V3+XSW@10 vs V3@10, V1-pass faulty mutants",
}
EXPLORATORY_LABELS = {
    "V2@5 vs V1": "V2@5 vs.\\ V1, all mutants",
    "V3@5 vs V2@5": "V3@5 vs.\\ V2@5, all mutants",
    "V3@5 vs V2@5, V0-passing faulty LLM candidates": "V3@5 vs.\\ V2@5, faulty LLM candidates",
    "V5@T@10 vs V4@T@10, B2 and D1-D4": "V5@T@10 vs.\\ V4@T@10, B2 and D1--D4",
}


def table_stats(inp: Inputs) -> str:
    lines = [
        "\\begin{tabular}{@{}lL{5.2cm}rrrrrr@{}}",
        "\\toprule",
        "\\textbf{ID} & \\textbf{Comparison A vs.\\ B} & \\textbf{Res./elig.} & $b$ & $c$ & \\textbf{A$-$B}"
        " & $p$ & $p_{\\mathrm{Holm}}$ \\\\",
        "\\midrule",
    ]
    tests = inp.stats["confirmatory_tests"]
    require([t["family"] for t in tests] == list(CONFIRMATORY_LABELS), "order of the confirmatory family")
    for t in tests:
        require(t["name"] == CONFIRMATORY_NAMES[t["family"]], f"name of {t['family']}")
        label, question = CONFIRMATORY_LABELS[t["family"]]
        lines.append(f"{t['family'].replace('D005-', '')} ({question}) & {label} & {t['n_pairs']}/{t['eligible_n']} & "
                     f"{t['b']} & {t['c']} & {t['effect_rate_difference_a_minus_b']:.3f} & {fmt_p(t['exact_p'])} & "
                     f"{fmt_p(t['holm_adjusted_p'])} \\\\")
    lines.append("\\midrule")
    lines.append("\\multicolumn{8}{@{}l}{\\textit{Outside the Holm family (not adjusted)}} \\\\")
    labels = [t["label"] for t in inp.stats["exploratory_comparisons"]]
    require(labels == ["E1", "E2", "D", "E3"], f"labels of the supplementary rows {labels}")
    for t in inp.stats["exploratory_comparisons"]:
        label = EXPLORATORY_LABELS[t["name"]]
        lines.append(f"{t['label']} & {label} & {t['n_pairs']} & {t['b']} & {t['c']} & "
                     f"{t['effect_rate_difference_a_minus_b']:.3f} & {fmt_p(t['exact_p'])} & -- \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    return "\n".join(lines)


def table_spec_sensitivity(inp: Inputs) -> str:
    """Per-specification net discordant differences of the Holm family with the exact sign-flip sensitivity."""
    rows = inp.stats["spec_sensitivity"]
    tests = {t["family"]: t for t in inp.stats["confirmatory_tests"]}
    lines = [
        "\\begin{tabular}{@{}l*{8}{r}rrr@{}}",
        "\\toprule",
        " & \\multicolumn{8}{c}{\\textbf{Net discordant difference $b-c$ per specification}} & & & \\\\",
        "\\cmidrule(lr){2-9}",
        "\\textbf{Row} & " + " & ".join(SPECS)
        + " & $\\Sigma$ & \\textbf{Sign-flip $p$} & $p_{\\mathrm{Holm}}$ \\\\",
        "\\midrule",
    ]
    for row in rows:
        require(row["specs"] == list(SPECS), "specification order")
        test = tests[row["family"]]
        require(row["net_total"] == test["b"] - test["c"], f"net total of {row['family']}")
        _, question = CONFIRMATORY_LABELS[row["family"]]
        lines.append(f"{row['family'].replace('D005-', '')} ({question}) & " + " & ".join(str(v) for v in row["net"])
                     + f" & {row['net_total']} & {row['sign_flip_k']}/{row['sign_flip_assignments']}"
                     f" = {fmt_p3(row['sign_flip_p'])} & {fmt_p3(row['sign_flip_holm_p'])} \\\\")
    holm = {row["family"]: fmt_p3(row["sign_flip_holm_p"]) for row in rows}
    require(holm["D005-2"] == "0.0625" and holm["D005-3"] == "0.0391", f"sign-flip Holm p-values {holm}")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    return "\n".join(lines)


CLASS_BLOCKS: tuple[tuple[str, ...], ...] = (("V1", "V2@5", "V3@5", "V2+XSW@5"),
                                             ("V3+XSW@5", "V4@T@25", "V5@T@25", "V6"))


def _bound(x: float) -> str:
    """A Wilson bound in percent with one decimal; the exact ends 0 and 100 print without one."""
    text = f"{100 * x:.1f}"
    return text[:-2] if text in ("0.0", "100.0") else text


def table_class_model_wilson(inp: Inputs, classes: Mapping[str, str]) -> str:
    """Appendix: model-level detection per class, k/n with the Wilson 95% interval in percent."""
    data = inp.stats["class_model_wilson"]
    sizes = {c: sum(1 for v in classes.values() if v == c) for c in CLASSES}
    # Tight row stretch (the float in Appendix B sets the same value) and a small panel gap keep the float page with
    # both panels and the caption clear of the page number (Overleaf compile of 18 Dec 2026, page B-2).
    lines: list[str] = ["\\renewcommand\\arraystretch{1.02}%"]
    for index, block in enumerate(CLASS_BLOCKS):
        if index:
            lines += ["", "\\smallskip", ""]
        lines += [
            "\\begin{tabular}{@{}lr*{4}{l}@{}}",
            "\\toprule",
            "\\textbf{Class} & $m$ & " + " & ".join(f"\\textbf{{{name}}}" for name in block) + " \\\\",
            "\\midrule",
        ]
        for c in (*CLASSES, "all"):
            entry = data[c]
            m = N_MUTANTS if c == "all" else sizes[c]
            require(entry["models"] == m, f"model count of class {c}")
            cells = []
            for name in block:
                v = entry[name]
                require(v["n"] + v["unresolved"] == m, f"{name}/{c} covers the class")
                lo, hi = wilson(v["k"], v["n"])
                require(abs(lo - v["wilson95"][0]) < 1e-12 and abs(hi - v["wilson95"][1]) < 1e-12,
                        f"Wilson interval of {name}/{c}")
                cells.append(f"{v['k']}/{v['n']} [{_bound(lo)}, {_bound(hi)}]")
            if c == "all":
                lines.append("\\midrule")
            label = "All" if c == "all" else (f"{c}$^{{*}}$" if c in TIGHTENING else c)
            lines.append(f"{label} & {m} & " + " & ".join(cells) + " \\\\")
        lines += ["\\bottomrule", "\\end{tabular}"]
    totals = data["all"]
    require(frac(totals["V1"]) == "93/106" and frac(totals["V5@T@25"]) == "86/103", "class totals vs ledger")
    return "\n".join(lines) + "\n"


def _member(value: bool | None) -> str:
    return {True: "$\\bullet$", False: "--", None: "n.r."}[value]


PARETO_GROUPS: tuple[tuple[str, ...], ...] = (("V0", "V1"), ("V2", "V3"), ("V2+X", "V2+XSW", "V3+X", "V3+XSW"),
                                              ("V3 + W (OR)",), ("V4", "V5"))


def _solver_rows(inp: Inputs) -> list[Json]:
    return [r for r in inp.stats["pareto"] if r["cohort"] == "controlled mutants" and r.get("costs")]


def _display(config: str) -> str:
    """Table and figure name of a configuration; 'V3+W (OR) T@10' is shortened, the note explains the OR."""
    return config.replace(" (OR)", "")


def table_pareto_solver(inp: Inputs) -> str:
    """Model-level cost and recall of every solver configuration on the controlled mutants."""
    rows = _solver_rows(inp)
    group = {name: i for i, names in enumerate(PARETO_GROUPS) for name in names}
    lines = [
        "\\begin{tabular}{@{}lrrrrrrccc@{}}",
        "\\toprule",
        # two header rows, not three: the table must fit one page with its caption (Table 17 was clipped)
        " & & & \\multicolumn{2}{c}{\\textbf{Calls}} & \\textbf{s} & \\textbf{N3} & \\multicolumn{3}{c}{\\textbf{Frontier}}"
        " \\\\",
        "\\cmidrule(lr){4-5}\\cmidrule(l){8-10}",
        "\\textbf{Configuration} & \\textbf{Det./res./elig.} & \\textbf{Recall} & \\textbf{warm} & \\textbf{cold}"
        " & \\textbf{warm} & \\textbf{r.o.} & \\textbf{warm} & \\textbf{cold} & \\textbf{+r.o.} \\\\",
        "\\midrule",
    ]
    previous = None
    for r in rows:
        g = group[r["validator"]]
        if previous is not None and g != previous:
            lines.append("\\midrule")
        previous = g
        controls = r["per_control_false_alarm_rates"]
        require(sum(controls[c]["k"] for c in CONTROLS) == 0 and sum(controls[c]["n"] for c in CONTROLS) == N_CONTROLS,
                f"strict false alarms of {r['config']}")
        c = r["costs"]
        frontier = r["frontier"]
        lines.append(
            f"{_display(r['config'])} & {r['detected']}/{r['n']}/{r['eligible_n']} & {r['recall']:.3f} & "
            f"{thousands(c['warm_calls'])} & {thousands(c['cold_calls'])} & {c['warm_compute_s']:,.0f} & "
            f"{controls['N3'].get('region_only', 0)} & {_member(frontier['warm'])} & {_member(frontier['cold'])} & "
            f"{_member(frontier['warm+r.o.'])} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    lines += note(f"Every row: 0/{N_CONTROLS} strict false alarms on the reference and control models. V3+W: V3 or W "
                  "flags. n.r.: not ranked, because V5 leaves models unresolved.")
    lines.append("")
    return "\n".join(lines)


def table_pareto_critic(inp: Inputs) -> str:
    """Model-level cost and recall of the critic and the cascade, on the mutants and on the held-out candidates."""
    cascade = inp.stats["cascade_savings"]
    m, held = cascade["mutants"], cascade["held_out"]
    v6_row = next(r for r in inp.stats["pareto"] if r["cohort"] == "controlled mutants" and r["validator"] == "V6")
    gate = next(r for r in inp.stats["pareto"]
                if r["cohort"] == "controlled mutants" and r["validator"] == "V5 + V6 (OR gate)")
    require(abs(v6_row["cost_usd"] - m["v6_all_usd"]) < 1e-9 and abs(gate["cost_usd"] - m["cascade_passes_usd"]) < 1e-9,
            "cascade costs vs Pareto rows")
    # V6 on the models V5 resolves: V6 flags every mutant, so it detects each of them, out of the same eligible
    # population as the cascade row below (matched denominator of the 83.7 % saving).
    resolved = m["models"] - m["v5_unresolved"]
    v6_mutants = [r for r in inp.v6["models"] if r["cohort"] == "mutant"]
    require(len(v6_mutants) == m["models"] == N_MUTANTS and all(r["flagged"] for r in v6_mutants),
            "V6 flags every controlled mutant")
    require(v6_row["detected"] == v6_row["n"] == v6_row["eligible_n"] == m["models"], "V6 row covers every mutant")
    require(gate["n"] == resolved and gate["eligible_n"] == m["models"]
            and m["coverage_matched_resolved"] == f"{resolved}/{m['models']}", "resolved denominator of the cascade")
    lines = [
        "\\begin{tabular}{@{}lrrrr@{}}",
        "\\toprule",
        "\\textbf{Critic and cascade, mutants} & \\textbf{Det./res./elig.} & \\textbf{V5 calls} & \\textbf{API (USD)}"
        " & \\textbf{Saving} \\\\",
        "\\midrule",
        f"V6 & {v6_row['detected']}/{v6_row['n']}/{v6_row['eligible_n']} & 0 & {m['v6_all_usd']:.3f} & -- \\\\",
        f"V6, the {resolved} models V5 resolves & {resolved}/{resolved}/{m['models']} & 0 & "
        f"{m['v6_resolved_usd']:.3f} & -- \\\\",
        f"V5~$\\lor$~V6, V6 on V5 passes & {gate['detected']}/{gate['n']}/{gate['eligible_n']} & "
        f"{thousands(m['v5_solver_calls'])} & "
        f"{m['cascade_passes_usd']:.3f} & {pct(Count(round(1e6 * m['saving_matched_resolved']), 10**6), 1)}\\,\\% \\\\",
        f"V5~$\\lor$~V6, unresolved also to V6 & {m['models']}/{m['models']}/{m['models']} & "
        f"{thousands(m['v5_solver_calls'])} & {m['cascade_routing_unresolved_usd']:.3f} & "
        f"{pct(Count(round(1e6 * m['saving_matched_all']), 10**6), 1)}\\,\\% \\\\",
        "\\bottomrule", "\\end{tabular}",
        *note("V5~$\\lor$~V6: a model is flagged if V5 or V6 flags it; V5 runs first and V6 only on the models V5"
              " passes (last row: also on those V5 leaves unresolved). Savings against V6 on the same models;"
              " retrospective projections from the observed per-model V6 usage at unchanged cache pricing."),
        "", "\\medskip", "",
        "\\begin{tabular}{@{}lrrrrr@{}}",
        "\\toprule",
        " & & \\textbf{Faults} & \\textbf{Strict false} & & \\\\",
        "\\textbf{Held-out LLM candidates} & \\textbf{Models} & \\textbf{detected} & \\textbf{alarms}"
        " & \\textbf{V5 calls} & \\textbf{API (USD)} \\\\",
        "\\midrule",
    ]
    llm_rows = {r["validator"]: r for r in inp.stats["pareto"] if r["cohort"] == "faulty LLM candidates"}
    require(abs(llm_rows["V6"]["cost_usd"] - held["v6_faulty_usd"]) < 1e-9, "held-out V6 cost of the faults")
    require(held["v5_flagged_faulty"] == 0 and held["v5_flagged_equivalent"] == 0 and held["saving"] == 0,
            "V5 routes every held-out V0 pass to V6")
    faults = llm_rows["V6"]
    eq = llm_rows["V6"]["equivalent_false_alarms"]
    lines += [
        f"V6, 12 faults & 12 & {faults['detected']}/{faults['n']} & -- & 0 & {held['v6_faulty_usd']:.3f} \\\\",
        f"V5~$\\lor$~V6, 12 faults & 12 & {faults['detected']}/{faults['n']} & -- & "
        f"{thousands(held['v5_calls_faulty'])} & {held['v6_faulty_usd']:.3f} \\\\",
        f"V6, all V0 passes & {held['v0_passes']} & {faults['detected']}/{faults['n']} & {eq['k']}/{eq['n']} & 0 & "
        f"{held['v6_all_usd']:.3f} \\\\",
        f"V5~$\\lor$~V6, all V0 passes & {held['v0_passes']} & {faults['detected']}/{faults['n']} & {eq['k']}/{eq['n']} & "
        f"{thousands(held['v5_calls_all'])} & {held['cascade_usd']:.3f} \\\\",
        "\\bottomrule", "\\end{tabular}",
        *note(f"V5 flags none of the {held['v0_passes']} V0 passes, so the cascade routes all of them to V6 and saves no"
              " API cost."),
        "",
    ]
    return "\n".join(lines)


def _cost_rows(inp: Inputs) -> list[Json]:
    """Solver configurations of the mutant cohort, with their cost decomposition checked for consistency."""
    rows = _solver_rows(inp)
    for r in rows:
        c = r["costs"]
        where = f"cost decomposition of {r['config']}"
        require(c["warm_calls"] == c["physical_candidate_solves"] + c["online_extra_solves"], where)
        require(c["cold_calls"] == c["warm_calls"] + c["reference_cache_solves"], where)
        require(c["reference_lookups"] == c["reference_cache_hits"] + c["reference_cache_entries"], where)
        require(abs(c["warm_compute_s"] - c["candidate_seconds"] - c["online_extra_seconds"]) < 1e-6, where)
        require(abs(c["cold_compute_s"] - c["warm_compute_s"] - c["reference_cache_seconds"]) < 1e-6, where)
    return rows


def table_pareto_calls(inp: Inputs) -> str:
    """Appendix: the solver calls of every solver configuration on the mutant cohort."""
    calls = [
        "\\begin{tabular}{@{}l*{9}{r}@{}}",
        "\\toprule",
        " & & & \\multicolumn{2}{c}{\\textbf{Solves}} & \\multicolumn{3}{c}{\\textbf{Reference cache}}"
        " & \\multicolumn{2}{c}{\\textbf{Calls}} \\\\",
        "\\cmidrule(lr){4-5}\\cmidrule(lr){6-8}\\cmidrule(l){9-10}",
        "\\textbf{Configuration} & \\textbf{Logical} & \\textbf{Logged} & \\textbf{cand.} & \\textbf{online}"
        " & \\textbf{lookups} & \\textbf{hits} & \\textbf{builds} & \\textbf{warm} & \\textbf{cold} \\\\",
        "\\midrule",
    ]
    for r in _cost_rows(inp):
        c = r["costs"]
        calls.append(
            f"{_display(r['config'])} & {thousands(c['logical_comparisons'])} & {thousands(c['draft_calls'])} & "
            f"{thousands(c['physical_candidate_solves'])} & {thousands(c['online_extra_solves'])} & "
            f"{thousands(c['reference_lookups'])} & {thousands(c['reference_cache_hits'])} & "
            f"{thousands(c['reference_cache_solves'])} & {thousands(c['warm_calls'])} & {thousands(c['cold_calls'])} \\\\")
    lines = [*calls, "\\bottomrule", "\\end{tabular}"]
    lines += note("Logical: comparisons of candidate and specification. Logged: the solves the run records, one candidate"
                  " and one reference solve per comparison, even when the reference came from the cache, plus the"
                  " online solves; for V4 and V5 the recorded suite calls. Cand.: physical candidate solves,"
                  " integer polishing included. Online: probe solves, or V4 transformations and witnesses. Builds:"
                  " solves that construct the distinct reference-cache entries the configuration reads. Warm: cand.\\ +"
                  " online; cold: warm + builds.")
    lines.append("")
    return "\n".join(lines)


def table_pareto_seconds(inp: Inputs) -> str:
    """Appendix: the summed solver compute time of every solver configuration on the mutant cohort."""
    seconds = [
        "\\begin{tabular}{@{}l*{7}{r}@{}}",
        "\\toprule",
        " & & \\multicolumn{2}{c}{\\textbf{Solves}} & \\multicolumn{2}{c}{\\textbf{Reference cache}}"
        " & \\multicolumn{2}{c}{\\textbf{Compute}} \\\\",
        "\\cmidrule(lr){3-4}\\cmidrule(lr){5-6}\\cmidrule(l){7-8}",
        "\\textbf{Configuration} & \\textbf{Logged} & \\textbf{cand.} & \\textbf{online} & \\textbf{reused}"
        " & \\textbf{builds} & \\textbf{warm} & \\textbf{cold} \\\\",
        "\\midrule",
    ]
    for r in _cost_rows(inp):
        c = r["costs"]
        seconds.append(
            f"{_display(r['config'])} & {c['draft_seconds']:,.0f} & {c['candidate_seconds']:,.0f} & "
            f"{c['online_extra_seconds']:,.0f} & {c['reused_reference_seconds']:,.0f} & "
            f"{c['reference_cache_seconds']:,.0f} & {c['warm_compute_s']:,.0f} & {c['cold_compute_s']:,.0f} \\\\")
    lines = [*seconds, "\\bottomrule", "\\end{tabular}"]
    lines += note("Seconds of summed solver compute (solve wall time plus model build time), not elapsed time; the"
                  " archives timestamp only the run, so elapsed time per configuration cannot be recovered. Logged:"
                  " the summed recorded times, which include the reused reference time; for V4 and V5 the recorded"
                  " suite wall times. For V5, online is the audit's own time without solves.")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------------------------------------------------


def style() -> None:
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["CMU Serif", "Latin Modern Roman", "Computer Modern Roman", "STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "font.size": 10,
        "axes.labelsize": 10.5,
        "axes.titlesize": 10.5,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
        "lines.linewidth": 1.6,
        "lines.markersize": 6,
        "pdf.fonttype": 42,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.03,
    })


def save(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, format="pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def _artist_name(artist: Any) -> str:
    if isinstance(artist, Legend):
        texts = artist.get_texts()
        return f"legend '{texts[0].get_text()}…'" if texts else "legend"
    return str(artist.get_text())


def _require_no_overlap(fig: plt.Figure, artists: Sequence[Any], where: str) -> None:
    """Fail if two labels, legends or axis labels overlap on the rendered canvas."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = [(_artist_name(t), t.get_window_extent(renderer)) for t in artists]
    for i, (a, box_a) in enumerate(boxes):
        for b, box_b in boxes[i + 1:]:
            require(not box_a.overlaps(box_b), f"'{a}' and '{b}' overlap in {where}")


def _stack_legends_below(fig: plt.Figure, axes: Sequence[plt.Axes], specs: Sequence[Mapping[str, Any]],
                         x: float = 0.5, gap: float = 0.012) -> list[Legend]:
    """Place figure legends one below the other, under the lowest tick or axis label of `axes`."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    to_figure = fig.transFigure.inverted()
    top = min(ax.get_tightbbox(renderer).transformed(to_figure).y0 for ax in axes)
    legends = []
    for spec in specs:
        legend = fig.legend(loc="upper center", bbox_to_anchor=(x, top - gap), frameon=False, **spec)
        fig.canvas.draw()
        top = legend.get_window_extent(renderer).transformed(to_figure).y0
        legends.append(legend)
    return legends


SeriesSpec = tuple[str, Sequence[int], Callable[[int], Count], dict[str, Any]]


def _ties(series: Sequence[SeriesSpec]) -> list[tuple[tuple[str, ...], list[int], list[float]]]:
    """Groups of series with exactly the same value at the same budget, merged over consecutive budgets:
    (series labels, budget indices, values in percent)."""
    runs: list[tuple[tuple[str, ...], list[int], list[float]]] = []
    open_runs: dict[tuple[str, ...], tuple[tuple[str, ...], list[int], list[float]]] = {}
    for index, budget in enumerate(BUDGETS):
        groups: dict[Fraction, list[str]] = {}
        for label, budgets, fn, _ in series:
            if budget in budgets:
                c = fn(budget)
                groups.setdefault(Fraction(c.k, c.n), []).append(label)
        still_open = {}
        for value, labels in groups.items():
            if len(labels) < 2:
                continue
            key = tuple(labels)
            run = open_runs.get(key)
            if run is None:
                run = (key, [], [])
                runs.append(run)
            run[1].append(index)
            run[2].append(100 * float(value))
            still_open[key] = run
        open_runs = still_open
    return runs


# Placement of the shared tie labels: (panel, series, first budget index of the run) -> (anchor within the run,
# offset in points, alignment).
TIE_LABELS: dict[tuple[int, tuple[str, ...], int], tuple[int, tuple[float, float], str]] = {
    (0, ("V2", "V3"), 0): (0, (10, -8), "left"),
    (0, ("V2", "V3"), 3): (0, (6, -15), "right"),
    (1, ("V2", "V3"), 0): (1, (-8, 9), "right"),
    (1, ("V2", "V3"), 3): (0, (-6, 10), "right"),
    (1, ("V2+XSW", "V3+XSW"), 1): (1, (0, -16), "center"),
    (1, ("V4 (T)", "V5 (T)"), 0): (1, (27, 9), "center"),
}


def figure_budget_curves(inp: Inputs, classes: Mapping[str, str], path: Path) -> None:
    pos = {b: i for i, b in enumerate(BUDGETS)}
    solid = {"linestyle": "-"}
    dashed = {"linestyle": "--", "markerfacecolor": "white"}
    left: list[SeriesSpec] = [
        ("V2", BUDGETS, lambda n: g2_pairs(inp, classes, f"V2@{n}"), {"color": OI["blue"], "marker": "o", **solid}),
        ("V3", BUDGETS, lambda n: g2_pairs(inp, classes, f"V3@{n}"),
         {"color": OI["vermillion"], "marker": "s", **solid}),
        ("V2+XSW", PROBE_BUDGETS, lambda n: g2_pairs(inp, classes, f"V2+XSW@{n}"),
         {"color": OI["blue"], "marker": "o", **dashed}),
        ("V3+XSW", PROBE_BUDGETS, lambda n: g2_pairs(inp, classes, f"V3+XSW@{n}"),
         {"color": OI["vermillion"], "marker": "s", **dashed}),
        ("V4 (T)", BUDGETS, lambda n: rf_pairs(inp, "V4", f"T@{n}"), {"color": OI["green"], "marker": "^", **solid}),
        ("V5 (T)", BUDGETS, lambda n: rf_pairs(inp, "V5", f"T@{n}"), {"color": OI["purple"], "marker": "D", **solid}),
    ]
    right: list[SeriesSpec] = [
        ("V2", BUDGETS, lambda n: llm_rate(inp, f"V2@{n}:R"), left[0][3]),
        ("V3", BUDGETS, lambda n: llm_rate(inp, f"V3@{n}:T"), left[1][3]),
        ("V2+XSW", PROBE_BUDGETS, lambda n: llm_rate(inp, f"V2+XSW@{n}:R"), left[2][3]),
        ("V3+XSW", PROBE_BUDGETS, lambda n: llm_rate(inp, f"V3+XSW@{n}:T"), left[3][3]),
        ("V4 (T)", BUDGETS, lambda n: llm_rate(inp, f"V4@{n}:T"), left[4][3]),
        ("V5 (T)", BUDGETS, lambda n: llm_v5_scheduled(inp, "T", n), left[5][3]),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(6.1, 3.0), sharey=True)
    labels: list[Any] = []
    for panel, (ax, series, title) in enumerate(
            ((axes[0], left, f"Controlled mutants ({N_MUTANTS} models, 424 pairs)"),
             (axes[1], right, "Faulty LLM candidates (12 models, 48 pairs)"))):
        for label, budgets, fn, kw in series:
            ys = [100 * fn(n).rate for n in budgets]  # type: ignore[operator]
            ax.plot([pos[n] for n in budgets], ys, label=label, clip_on=False, zorder=3, **kw)
        for tie, xs, ys in _ties(series):
            ax.plot(xs, ys, linestyle="none", marker="o", markersize=12.5, markerfacecolor="none",
                    markeredgecolor="#333333", markeredgewidth=0.9, zorder=4, clip_on=False)
            key = (panel, tie, xs[0])
            require(key in TIE_LABELS, f"no label placement for the tie {key} in the budget curves")
            anchor, offset, ha = TIE_LABELS[key]
            anchor = min(max(anchor, 0), len(xs) - 1)
            text = " = ".join(name.replace(" (T)", "") for name in tie)
            labels.append(ax.annotate(text, (xs[anchor], ys[anchor]), xytext=offset, textcoords="offset points",
                                      ha=ha, va="center", fontsize=8.5, color="#333333"))
        ax.set_xticks(range(len(BUDGETS)), [str(b) for b in BUDGETS])
        ax.set_xlim(-0.2, len(BUDGETS) - 0.8)
        ax.set_ylim(0, 100)
        ax.set_yticks(range(0, 101, 20))
        ax.set_xlabel("Instance budget $N$")
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", color="#DDDDDD", linewidth=0.6, zorder=0)
    axes[0].set_ylabel("Detection rate (%)")
    v1 = llm_rate(inp, "V1")
    v6 = inp.v6["llm_fault_detection"]
    v6_rate = 100 * v6["k"] / v6["n"]
    axes[1].axhline(100 * v1.rate, color=OI["black"], linestyle=":", linewidth=1.4, zorder=2)  # type: ignore[operator]
    axes[1].axhline(v6_rate, color=OI["orange"], linestyle="-.", linewidth=1.4, zorder=2)
    labels.append(axes[1].annotate(f"V1 {pct(v1, 1)}%", xy=(2.55, 100 * v1.rate + 2.5), ha="center",  # type: ignore
                                   va="bottom", fontsize=9))
    series_handles = [Line2D([0], [0], label=label, **kw) for label, _, _, kw in left]
    series_handles.append(Line2D([0], [0], linestyle="none", marker="o", markersize=10, markerfacecolor="none",
                                 markeredgecolor="#333333", markeredgewidth=0.9, label="coincident points"))
    reference_handles = [Line2D([0], [0], color=OI["black"], linestyle=":", linewidth=1.4, label="V1, pairs"),
                         Line2D([0], [0], color=OI["orange"], linestyle="-.", linewidth=1.4,
                                label="V6, models (12/12)")]
    fig.tight_layout(w_pad=1.0)
    legends = _stack_legends_below(fig, axes, [
        {"handles": series_handles, "ncol": 4, "columnspacing": 1.2, "handlelength": 2.4},
        {"handles": reference_handles, "ncol": 2, "columnspacing": 1.6, "handlelength": 2.4,
         "title": "Reference lines without a budget (right panel):", "title_fontsize": 9.5, "alignment": "center"},
    ])
    _require_no_overlap(fig, [*labels, *legends, *(ax.xaxis.label for ax in axes)], "the budget curves")
    save(fig, path)


def figure_class_heatmap(inp: Inputs, classes: Mapping[str, str], path: Path) -> None:
    cols = matrix_columns(inp, classes)
    rows = [*CLASSES, None]
    counts = [[fn(c) for _, fn in cols] for c in rows]
    cmap = LinearSegmentedColormap.from_list("oi_blue", ["#FFFFFF", OI["sky"], OI["blue"]])
    fig, ax = plt.subplots(figsize=(6.1, 5.9))
    data = [[float("nan") if v.rate is None else v.rate for v in row] for row in counts]
    image = ax.imshow(data, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    for i, row in enumerate(counts):
        for j, c in enumerate(row):
            total = i == len(CLASSES)  # the All row carries one decimal, as in the text (419/424 = 98.8)
            ax.text(j, i, pct(c, 1) if total and 0 < c.k < c.n else pct(c), ha="center", va="center",
                    fontsize=9.5, color="white" if (c.rate or 0) >= 0.6 else "black",
                    fontweight="bold" if total else "normal")
    ax.set_xticks(range(len(cols)), [name.replace("@", "\n@", 1) for name, _ in cols], rotation=0, fontsize=9)
    ax.set_yticks(range(len(rows)), [*CLASSES, "All"])
    for label in ax.get_yticklabels():
        if label.get_text() in TIGHTENING:
            label.set_fontweight("bold")
            label.set_color(OI["vermillion"])
        if label.get_text() == "All":
            label.set_fontweight("bold")
    ax.tick_params(axis="x", top=True, labeltop=True, bottom=False, labelbottom=False, length=0)
    ax.tick_params(axis="y", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.axvline(4.5, color="black", linewidth=1.2)
    ax.axvline(6.5, color="black", linewidth=1.2)
    for c in TIGHTENING:
        i = CLASSES.index(c)
        ax.add_patch(Rectangle((4.5, i - 0.5), 2, 1, fill=False, edgecolor=OI["vermillion"], linewidth=2.0,
                               zorder=4))
    for i in (2.5, 5.5, 8.5, 12.5):
        ax.axhline(i, color="white", linewidth=2.0)
    ax.axhline(len(CLASSES) - 0.5, color="black", linewidth=1.2)
    cbar = fig.colorbar(image, ax=ax, fraction=0.035, pad=0.02)
    cbar.set_label("Detection rate (V5: per scheduled pair)")
    cbar.set_ticks([0, 0.5, 1], labels=["0%", "50%", "100%"])
    fig.tight_layout()
    save(fig, path)


PARETO_STYLE: dict[str, dict[str, Any]] = {
    "V0": {"color": OI["black"], "marker": "o"},
    "V1": {"color": OI["grey"], "marker": "o"},
    "V2": {"color": OI["blue"], "marker": "o"},
    "V3": {"color": OI["vermillion"], "marker": "s"},
    "V2+X": {"color": OI["blue"], "marker": "P"},
    "V2+XSW": {"color": OI["blue"], "marker": "X"},
    "V3+X": {"color": OI["vermillion"], "marker": "P"},
    "V3+XSW": {"color": OI["vermillion"], "marker": "X"},
    "V3 + W (OR)": {"color": OI["vermillion"], "marker": "v"},
    "V4": {"color": OI["green"], "marker": "^"},
    "V5": {"color": OI["purple"], "marker": "D"},
}

# Labelled rows of the scatter (warm-cache convention): offset in points and alignment. Frontier members and the
# cold-only member are always labelled; the others are reference points of the text. Unlabelled rows are identified by
# the marker key and listed in Table 13.
PARETO_LABELS: dict[str, tuple[tuple[float, float], str]] = {
    "V0 R@1": ((10, 0), "left"),
    "V1 nominal": ((7, 0), "left"),
    "V2 R@1": ((-7, 0), "right"),
    "V3 T@1": ((-7, 0), "right"),
    "V2+XSW R@1": ((-7, 3), "right"),
    "V3+XSW T@1": ((-7, -2), "right"),
    "V4 T@5": ((-7, 0), "right"),
    "V4 T@10": ((0, -10), "center"),
    "V5 T@5": ((-7, 0), "right"),
    "V5 T@10": ((7, 0), "left"),
}

# Marker key of the scatter: colour is the arm or validator, shape the probe combination.
PARETO_KEY: tuple[tuple[str, str], ...] = (
    ("V0", "V0"), ("V1", "V1"), ("V2", "V2 (R arm)"), ("V3", "V3 (T arm)"), ("V2+X", "+X"), ("V2+XSW", "+XSW"),
    ("V3 + W (OR)", "+W"), ("V4", "V4"), ("V5", "V5"),
)


def _break_marks(top: plt.Axes, bottom: plt.Axes) -> None:
    """Diagonal marks on both vertical edges where the recall axis is broken."""
    d = 0.012
    kw = {"color": "black", "clip_on": False, "linewidth": 0.8}
    for x in (0.0, 1.0):
        top.plot((x - d, x + d), (-d * 3, +d * 3), transform=top.transAxes, **kw)
        bottom.plot((x - d, x + d), (1 - d * 9, 1 + d * 9), transform=bottom.transAxes, **kw)


def figure_pareto(inp: Inputs, path: Path) -> None:
    rows = _solver_rows(inp)
    for r in rows:
        require(r["validator"] in PARETO_STYLE, f"no marker style for {r['validator']}")
    fig = plt.figure(figsize=(6.1, 3.9))
    grid = fig.add_gridspec(2, 2, width_ratios=[2.3, 1.0], height_ratios=[3.2, 1.0], hspace=0.08, wspace=0.5)
    top, bottom = fig.add_subplot(grid[0, 0]), fig.add_subplot(grid[1, 0])
    bars = fig.add_subplot(grid[:, 1])
    ranges = {top: (83.0, 101.8), bottom: (10.0, 36.0)}
    labels: list[Any] = []
    labelled: set[str] = set()
    for ax, (lo, hi) in ranges.items():
        for r in rows:
            x, y = r["costs"]["warm_calls"], 100 * r["recall"]
            if not lo <= y <= hi:
                continue
            kw = PARETO_STYLE[r["validator"]]
            member = r["frontier"]["warm"]
            if member is None:  # incomplete coverage: hollow, not ranked
                face, edge = "white", kw["color"]
            elif member:
                face, edge = kw["color"], kw["color"]
            else:  # dominated: faded
                face, edge = to_rgba(kw["color"], 0.25), to_rgba(kw["color"], 0.6)
            ax.plot(x, y, linestyle="none", marker=kw["marker"], markersize=6.5, markerfacecolor=face,
                    markeredgecolor=edge, markeredgewidth=1.1, zorder=4 if member else 3)
            cold_only = r["frontier"]["cold"] is True and not member
            if cold_only:
                ax.plot(x, y, linestyle="none", marker="o", markersize=12, markerfacecolor="none",
                        markeredgecolor="#333333", markeredgewidth=0.9, zorder=5)
            if r["config"] in PARETO_LABELS:
                offset, ha = PARETO_LABELS[r["config"]]
                labels.append(ax.annotate(r["config"], (x, y), xytext=offset, textcoords="offset points", ha=ha,
                                          va="center", fontsize=8.5, fontweight="bold" if member else "normal"))
                labelled.add(r["config"])
            else:
                require(not member and not cold_only, f"frontier row {r['config']} must be labelled")
        ax.set_xscale("log")
        ax.set_xlim(250, 60000)
        ax.set_ylim(lo, hi)
        ax.grid(color="#EEEEEE", linewidth=0.6, zorder=0)
        ax.spines["right"].set_visible(True)
    require(labelled == set(PARETO_LABELS), f"labelled rows missing from the figure: {set(PARETO_LABELS) - labelled}")
    top.spines["bottom"].set_visible(False)
    bottom.spines["top"].set_visible(False)
    top.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
    top.set_yticks([85, 90, 95, 100])
    bottom.set_yticks([15, 30])
    _break_marks(top, bottom)
    bottom.set_xlabel("Solver calls, warm reference cache (log)")
    ylabel = fig.text(0.0, 0.55, "Recall over 106 mutant models (%)", rotation=90, va="center", ha="left",
                      fontsize=10)

    m = inp.stats["cascade_savings"]["mutants"]
    entries = [
        (f"V6, {m['models']}", m["v6_all_usd"], OI["orange"], None),
        (rf"V5 $\vee$ V6, {m['models']}", m["cascade_routing_unresolved_usd"], "white", m["saving_matched_all"]),
        (f"V6, {m['models'] - m['v5_unresolved']}", m["v6_resolved_usd"], OI["orange"], None),
        (rf"V5 $\vee$ V6, {m['models'] - m['v5_unresolved']}", m["cascade_passes_usd"], "white",
         m["saving_matched_resolved"]),
    ]
    ys = [3.0, 2.3, 1.0, 0.3]
    for y, (name, usd, face, saving) in zip(ys, entries):
        bars.barh(y, usd, color=face, edgecolor=OI["orange"], hatch="////" if face == "white" else None,
                  linewidth=1.0, height=0.55, zorder=3)
        text = f"${usd:.2f}" + (f"\n−{100 * saving:.1f}%" if saving is not None else "")
        labels.append(bars.annotate(text, (usd, y), xytext=(4, 0), textcoords="offset points", ha="left",
                                    va="center", fontsize=8.5))
    bars.set_yticks(ys, [name for name, *_ in entries], fontsize=9)
    bars.set_ylim(-0.4, 3.5)
    bars.set_xlim(0, 2.3)
    bars.set_xticks([0, 1, 2])
    bars.set_xlabel("API cost (USD)")
    bars.grid(axis="x", color="#EEEEEE", linewidth=0.6, zorder=0)
    bars.axhline(1.65, color="#BBBBBB", linewidth=0.8)
    labels.append(bars.text(2.28, 3.42, "all models", fontsize=8.5, ha="right", va="top", color="#555555"))
    labels.append(bars.text(2.28, 1.57, "models V5 resolves", fontsize=8.5, ha="right", va="top", color="#555555"))

    status = [
        Line2D([0], [0], marker="o", linestyle="none", color=OI["grey"], label="warm-cache frontier"),
        Line2D([0], [0], marker="o", linestyle="none", markerfacecolor=to_rgba(OI["grey"], 0.25),
               markeredgecolor=to_rgba(OI["grey"], 0.6), label="dominated"),
        Line2D([0], [0], marker="o", linestyle="none", color=OI["grey"], markerfacecolor="white",
               label="incomplete coverage, not ranked"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=10, markerfacecolor="none",
               markeredgecolor="#333333", label="cold-cache frontier only"),
    ]
    key = []
    for validator, name in PARETO_KEY:
        kw = PARETO_STYLE[validator]
        colour = OI["grey"] if validator.startswith(("V2+", "V3 +")) else kw["color"]
        key.append(Line2D([0], [0], marker=kw["marker"], linestyle="none", color=colour, label=name))
    legends = _stack_legends_below(fig, [top, bottom, bars], [
        {"handles": status, "ncol": 2, "fontsize": 9, "handletextpad": 0.3, "columnspacing": 1.2},
        {"handles": key, "ncol": 5, "fontsize": 9, "handletextpad": 0.2, "columnspacing": 0.9,
         "title": "Marker: validator or probe set (probe colour follows the arm)", "title_fontsize": 9,
         "alignment": "center"},
    ])
    _require_no_overlap(fig, [*labels, *legends, bottom.xaxis.label, bars.xaxis.label, ylabel],
                        "the cost-recall figure")
    save(fig, path)


# ---------------------------------------------------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------------------------------------------------


def export(results: Path, thesis: Path) -> list[Path]:
    inp = load_inputs(results)
    classes = mutant_classes(inp)
    tables = thesis / "tables"
    figures = thesis / "figures"
    header = "% Generated by scripts/export_thesis_artifacts.py from results/*/summary.json; do not edit.\n"
    outputs: list[Path] = []
    for name, builder in (("tab_mutant_class_matrix.tex", lambda: table_class_matrix(inp, classes)),
                          ("tab_controls_fp.tex", lambda: table_controls(inp)),
                          ("tab_llm_cohort.tex", lambda: table_llm(inp)),
                          ("tab_stats_holm.tex", lambda: table_stats(inp)),
                          ("tab_stats_spec_sensitivity.tex", lambda: table_spec_sensitivity(inp)),
                          ("tab_class_model_wilson.tex", lambda: table_class_model_wilson(inp, classes)),
                          ("tab_pareto_solver.tex", lambda: table_pareto_solver(inp)),
                          ("tab_pareto_critic.tex", lambda: table_pareto_critic(inp)),
                          ("tab_pareto_calls.tex", lambda: table_pareto_calls(inp)),
                          ("tab_pareto_seconds.tex", lambda: table_pareto_seconds(inp))):
        write_text(tables / name, header + builder())
        outputs.append(tables / name)
    style()
    figure_budget_curves(inp, classes, figures / "fig_budget_curves.pdf")
    figure_class_heatmap(inp, classes, figures / "fig_class_heatmap.pdf")
    figure_pareto(inp, figures / "fig_pareto_cost_recall.pdf")
    outputs += [figures / "fig_budget_curves.pdf", figures / "fig_class_heatmap.pdf",
                figures / "fig_pareto_cost_recall.pdf"]
    return outputs


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", type=Path, default=REPO / "results", help="results directory")
    parser.add_argument("--thesis", type=Path, default=REPO / "thesis", help="thesis directory")
    args = parser.parse_args(argv)
    for path in export(args.results, args.thesis):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        print(f"{path.relative_to(REPO) if path.is_relative_to(REPO) else path}  {path.stat().st_size:>7} B  {digest}")


if __name__ == "__main__":
    main()
