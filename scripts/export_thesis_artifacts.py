#!/usr/bin/env python3
"""Export the Chapter 5 tables and figures from the saved result summaries.

The exporter reads only the versioned JSON summaries. It makes no solver or API call and does not read the
gitignored raw archives:

    results/mutants/summary.json           G2 run: V0-V3, probes X, S and W, controls, miss attribution
    results/ref_free_mutants/summary.json  Sprint 3A run: V4 and V5 (also the D-004 class of each mutant)
    results/llm_full/summary.json          held-out LLM cohort of protocol-v1
    results/v6_critic/summary.json         V6 critic batch
    results/final/stats_summary.json       pre-registered tests, Pareto rows, H2c

It writes booktabs ``tabular`` fragments to ``<thesis>/tables/`` (captions and labels stay in the chapter, which
loads them with ``\\input{tables/...}``) and vector PDFs to ``<thesis>/figures/``. The same inputs give
byte-identical outputs. Internal consistency checks raise ``ValueError`` instead of exporting a wrong number.

matplotlib is needed for the figures; it is not a runtime dependency of ``optval``.

Usage (from the repository root):
    .venv/bin/python scripts/export_thesis_artifacts.py [--results results] [--thesis thesis]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
CLASSES: tuple[str, ...] = ("A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3",
                            "D1", "D2", "D3", "D4", "E1", "E2", "E3")
CONTROLS: tuple[str, ...] = ("REF", "N1", "N2", "N3", "N4", "N5")
BUDGETS: tuple[int, ...] = (1, 5, 10, 25)
PROBE_BUDGETS: tuple[int, ...] = (1, 5, 10)
TIGHTENING: tuple[str, ...] = ("A2", "B3", "D2")
Z95 = 1.959963984540054
N_MUTANTS = 106

# Okabe-Ito palette (colour-blind safe).
OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "vermillion": "#D55E00", "purple": "#CC79A7", "grey": "#7F7F7F"}

Json = dict[str, Any]


# ---------------------------------------------------------------------------------------------------------------------
# Counts and formatting
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Count:
    """k flagged out of n resolved units (pairs, instances or models)."""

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
    if c.rate is None:
        return "--"
    return f"{100 * c.rate:.{digits}f}"


def kn(c: Count, digits: int = 0) -> str:
    """'k/n (pp)' with the percentage in parentheses; '--' for an empty denominator."""
    return "--" if not c.n else f"{c.k}/{c.n} ({pct(c, digits)})"


def thousands(x: float | int) -> str:
    return f"{int(round(x)):,}"


def fmt_p(p: float | None) -> str:
    if p is None:
        return "--"
    if p >= 0.001:
        return f"{p:.4g}"
    mantissa, exponent = f"{p:.3e}".split("e")
    return f"${float(mantissa):.3g}\\cdot10^{{{int(exponent)}}}$"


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
    """Faulty mutant x replicate pairs flagged by V4 or V5 (resolved pairs; Sprint 3A run)."""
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


# ---------------------------------------------------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------------------------------------------------

MatrixColumn = tuple[str, Callable[[str | None], Count]]


def matrix_columns(inp: Inputs, classes: Mapping[str, str], probe_arm: str = "V2") -> list[MatrixColumn]:
    return [
        ("V1", lambda c: g2_pairs(inp, classes, "V1@1", c)),
        ("V2@5", lambda c: g2_pairs(inp, classes, "V2@5", c)),
        ("V3@5", lambda c: g2_pairs(inp, classes, "V3@5", c)),
        (f"{probe_arm}+XSW@5", lambda c: g2_pairs(inp, classes, f"{probe_arm}+XSW@5", c)),
        ("V4@T@25", lambda c: rf_pairs(inp, "V4", "T@25", c)),
        ("V5@T@25", lambda c: rf_pairs(inp, "V5", "T@25", c)),
        ("V6", lambda c: v6_models(inp, c)),
    ]


def _k_pct(c: Count, n_expected: int, where: str) -> str:
    """'k (pp)' for a cell whose denominator is stated in the row; checks that it is."""
    require(c.n == n_expected, f"denominator of {where}: {c.n} != {n_expected}")
    return f"{c.k} ({pct(c)})"


def table_class_matrix(inp: Inputs, classes: Mapping[str, str]) -> str:
    """Cells show k (percent); n is the row's model count m for V6 and 4m pairs for every other column."""
    cols = matrix_columns(inp, classes)
    sizes = {c: sum(1 for v in classes.values() if v == c) for c in CLASSES}
    lines = [
        "\\begin{tabular}{@{}lrr*{7}{r}@{}}",
        "\\toprule",
        " & & & \\multicolumn{4}{c}{\\textbf{Reference-based}} & \\multicolumn{2}{c}{\\textbf{Reference-free}}"
        " & \\textbf{Critic} \\\\",
        "\\cmidrule(lr){4-7}\\cmidrule(lr){8-9}\\cmidrule(l){10-10}",
        "\\textbf{Class} & $m$ & $4m$ & " + " & ".join(f"\\textbf{{{name}}}" for name, _ in cols) + " \\\\",
        "\\midrule",
    ]
    for c in CLASSES:
        label = f"{c}$^{{*}}$" if c in TIGHTENING else c
        m = sizes[c]
        cells = [_k_pct(fn(c), m if name == "V6" else 4 * m, f"{name}/{c}") for name, fn in cols]
        lines.append(f"{label} & {m} & {4 * m} & " + " & ".join(cells) + " \\\\")
    lines.append("\\midrule")
    totals = [_k_pct(fn(None), N_MUTANTS if name == "V6" else 4 * N_MUTANTS, f"{name}/all") for name, fn in cols]
    lines.append(f"All & {N_MUTANTS} & {4 * N_MUTANTS} & " + " & ".join(totals) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    # Cross-checks against figures quoted in the summaries.
    require(cols[0][1](None) == Count(331, 424), "V1 pairs 331/424")
    require(cols[-1][1](None) == Count(106, 106), "V6 106/106")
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
    lines = [
        "\\begin{tabular}{@{}llrrrrrr@{}}",
        "\\toprule",
        "\\textbf{Validator} & \\textbf{Unit} & " + " & ".join(f"\\textbf{{{c}}}" for c in CONTROLS) + " \\\\",
        "\\midrule",
    ]
    for i, row in enumerate(order):
        if i in (4, 8, 12):
            lines.append("\\midrule")
        name = tt(row) if row.startswith("X_") else row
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


def llm_family_flags(inp: Inputs, validator: str, budget: int, label: str) -> dict[str, Count]:
    """Candidate x replicate pairs flagged by one probe suite, per family, for one oracle label."""
    out: dict[str, Count] = {"F1": ZERO, "F2": ZERO}
    for c in inp.llm["candidates"]:
        if c["oracle_label"] != label:
            continue
        for r in c["validator_results"]:
            if r["validator"] == validator and r["budget"] == budget:
                out[c["spec_id"][:2]] += Count(int(bool(r["flagged"])), 1)
    return out


def table_llm(inp: Inputs) -> str:
    gens = list(inp.llm["v0_by_generator"])
    v0 = inp.llm["v0_by_generator"]
    oracle = inp.llm["oracle_by_generator"]
    names = {"runtime_error": "runtime", "sandbox_import_fail": "import",
             "infeasible": "infeasible", "unbounded": "unbounded", "timeout": "timeout",
             "syntax_extraction_fail": "extraction", "contract_index_fail": "contract",
             "numerical_uncertain": "numerical"}
    lines = [
        "\\begin{tabular}{@{}lrlrrr@{}}",
        "\\toprule",
        "\\textbf{Generator} & \\textbf{V0 pass} & \\textbf{V0 failures} & \\textbf{Faulty}"
        " & \\textbf{Equiv.} & \\textbf{Unres.} \\\\",
        "\\midrule",
    ]
    tot_gen = tot_pass = tot_faulty = tot_equiv = tot_unres = 0
    for g in gens:
        counts = v0[g]["counts"]
        npass = counts.get("pass", 0)
        fails = ", ".join(f"{v} {names.get(k, k)}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1])
                          if k != "pass")
        oc = oracle[g]["counts"]
        faulty, equiv = oc.get("oracle_faulty", 0), oc.get("oracle_equivalent", 0)
        unres = oc.get("unresolved", 0) + oc.get("oracle_unresolved", 0)
        require(faulty + equiv + unres == npass, f"oracle labels of {g} cover the V0 passes")
        lines.append(f"\\texttt{{{g}}} & {kn(Count(npass, v0[g]['n_candidates']), 1)}"
                     f" & {fails} & {kn(Count(faulty, npass), 1)} & {equiv} & {unres} \\\\")
        tot_gen += v0[g]["n_candidates"]
        tot_pass += npass
        tot_faulty += faulty
        tot_equiv += equiv
        tot_unres += unres
    lo, hi = wilson(tot_faulty, tot_pass)
    lines += [
        "\\midrule",
        f"Total & {kn(Count(tot_pass, tot_gen), 1)} & {tot_gen - tot_pass} & "
        f"{kn(Count(tot_faulty, tot_pass), 1)} & {tot_equiv} & {tot_unres} \\\\",
        f" & & & \\multicolumn{{3}}{{l}}{{Wilson 95\\%: {100 * lo:.1f}--{100 * hi:.1f}\\%}} \\\\",
        "\\bottomrule",
        "\\end{tabular}",
        "",
        "\\medskip",
        "",
        "\\begin{tabular}{@{}llrrr@{}}",
        "\\toprule",
        "\\textbf{Validator} & \\textbf{Unit} & \\textbf{Faulty detected} & \\textbf{Strict false alarms}"
        " & \\textbf{Region-only} \\\\",
        "\\midrule",
    ]
    require(tot_faulty == inp.stats["natural_llm"]["oracle_faulty_v0_passing"], "faulty count vs stats")
    require(tot_equiv == inp.stats["natural_llm"]["equivalent_v0_passing"], "equivalent count vs stats")
    rows = [("V1", "V1"), ("V2@10 (R)", "V2@10:R"), ("V3@10 (T)", "V3@10:T"), ("V2+XSW@1 (R)", "V2+XSW@1:R"),
            ("V3+XSW@1 (T)", "V3+XSW@1:T"), ("W@10 (T)", "W@T@10:T"), ("V4@25 (T)", "V4@25:T"),
            ("V5@25 (T)", "V5@25:T")]
    for label, key in rows:
        v = inp.llm["validators"][key]
        lines.append(f"{label} & pairs & {kn(llm_rate(inp, key), 1)} & "
                     f"{v['equivalent_false_alarm']['numerator']}/{v['equivalent_false_alarm']['denominator']} & "
                     f"{v['region_only']} \\\\")
    det = inp.v6["llm_fault_detection"]
    fa = inp.v6["llm_equivalent_false_alarms"]
    lines += [f"V6 & models & {kn(Count(det['k'], det['n']), 1)} & {fa['k']}/{fa['n']} & -- \\\\",
              "\\bottomrule", "\\end{tabular}", ""]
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
    for t in inp.stats["exploratory_comparisons"]:
        label = EXPLORATORY_LABELS[t["name"]]
        tag = "D" if t["family"].startswith("descriptive") else "E"
        lines.append(f"{tag} & {label} & {t['n_pairs']} & {t['b']} & {t['c']} & "
                     f"{t['effect_rate_difference_a_minus_b']:.3f} & {fmt_p(t['exact_p'])} & -- \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    return "\n".join(lines)


def _strict_fa(row: Json) -> str:
    if "equivalent_false_alarms" in row:
        e = row["equivalent_false_alarms"]
        return f"{e['k']}/{e['n']} eq."
    rates = row["per_control_false_alarm_rates"]
    k = sum(rates[c]["k"] for c in CONTROLS)
    n = sum(rates[c]["n"] for c in CONTROLS)
    region = sum(rates[c].get("region_only", 0) or 0 for c in CONTROLS)
    return f"{k}/{n}" + (f" ({region}\\,r.o.)" if region else "")


def _pareto_name(row: Json) -> str:
    name = row["validator"].replace("V5 + V6 (OR gate)", "V5+V6 (OR)").replace("V3 + W (OR)", "V3+W (OR)")
    budget = row["budget"]
    if budget is None or name in ("V0", "V1"):
        return name
    if name.endswith(" (OR)"):
        return name.replace(" (OR)", f"@{budget} (OR)")
    return f"{name}@{budget}"


def table_pareto(inp: Inputs) -> str:
    lines = [
        "\\begin{tabular}{@{}llrrrrrll@{}}",
        "\\toprule",
        "\\textbf{Validator} & \\textbf{Cohort} & \\textbf{Det./res.} & \\textbf{Recall} & \\textbf{Calls}"
        " & \\textbf{Time (s)} & \\textbf{API (USD)} & \\textbf{Strict FA} & \\textbf{Frontier} \\\\",
        "\\midrule",
    ]
    previous = None
    for row in inp.stats["pareto"]:
        cohort = "mutants" if row["cohort"] == "controlled mutants" else "LLM faulty"
        if previous is not None and cohort != previous:
            lines.append("\\midrule")
        previous = cohort
        frontier = {True: "yes", False: "no", None: "not ranked"}[row["pareto_frontier"]]
        latency = "--" if row["latency_s"] is None else f"{row['latency_s']:,.0f}"
        cost = f"{row['cost_usd']:.3f}" if row["cost_usd"] else "0"
        lines.append(f"{_pareto_name(row)} & {cohort} & {row['detected']}/{row['n']} & {row['recall']:.3f} & "
                     f"{thousands(row['solver_calls'])} & {latency} & {cost} & {_strict_fa(row)} & {frontier} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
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


SeriesSpec = tuple[str, Sequence[int], Callable[[int], Count], dict[str, Any]]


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
        ("V5 (T)", BUDGETS, lambda n: llm_rate(inp, f"V5@{n}:T"), left[5][3]),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(6.1, 2.9), sharey=True)
    for ax, series, title in ((axes[0], left, f"Controlled mutants ({N_MUTANTS} models, 424 pairs)"),
                              (axes[1], right, "Faulty LLM candidates (12 models, 48 pairs)")):
        for label, budgets, fn, kw in series:
            ys = [100 * fn(n).rate for n in budgets]  # type: ignore[operator]
            ax.plot([pos[n] for n in budgets], ys, label=label, clip_on=False, zorder=3, **kw)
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
    axes[1].annotate(f"V1 {100 * v1.rate:.1f}%", xy=(2.5, 100 * v1.rate + 2), ha="center", va="bottom",  # type: ignore
                     fontsize=10)
    axes[1].annotate("V4 = V5 = 0%", xy=(1.5, 3), ha="center", va="bottom", fontsize=10)
    handles = [Line2D([0], [0], label=label, **kw) for label, _, _, kw in left]
    handles += [Line2D([0], [0], color=OI["black"], linestyle=":", linewidth=1.4, label="V1"),
                Line2D([0], [0], color=OI["orange"], linestyle="-.", linewidth=1.4, label="V6 (models)")]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.17),
               columnspacing=1.2, handlelength=2.4)
    fig.tight_layout(w_pad=1.0)
    save(fig, path)


def figure_class_heatmap(inp: Inputs, classes: Mapping[str, str], path: Path) -> None:
    cols = matrix_columns(inp, classes, probe_arm="V3")
    values = [[fn(c).rate for _, fn in cols] for c in CLASSES]
    cmap = LinearSegmentedColormap.from_list("oi_blue", ["#FFFFFF", OI["sky"], OI["blue"]])
    fig, ax = plt.subplots(figsize=(6.1, 5.4))
    data = [[float("nan") if v is None else v for v in row] for row in values]
    image = ax.imshow(data, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    for i, row in enumerate(data):
        for j, v in enumerate(row):
            ax.text(j, i, f"{100 * v:.0f}", ha="center", va="center", fontsize=10,
                    color="white" if v >= 0.6 else "black")
    ax.set_xticks(range(len(cols)), [name.replace("@", "\n@", 1) for name, _ in cols], rotation=0)
    ax.set_yticks(range(len(CLASSES)), list(CLASSES))
    for label in ax.get_yticklabels():
        if label.get_text() in TIGHTENING:
            label.set_fontweight("bold")
            label.set_color(OI["vermillion"])
    ax.tick_params(axis="x", top=True, labeltop=True, bottom=False, labelbottom=False, length=0)
    ax.tick_params(axis="y", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.axvline(3.5, color="black", linewidth=1.2)
    ax.axvline(5.5, color="black", linewidth=1.2)
    for c in TIGHTENING:
        i = CLASSES.index(c)
        ax.add_patch(Rectangle((3.5, i - 0.5), 2, 1, fill=False, edgecolor=OI["vermillion"], linewidth=2.0,
                               zorder=4))
    for i in (2.5, 5.5, 8.5, 12.5):
        ax.axhline(i, color="white", linewidth=2.0)
    cbar = fig.colorbar(image, ax=ax, fraction=0.035, pad=0.02)
    cbar.set_label("Detection rate")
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
    "V5 + V6 (OR gate)": {"color": OI["orange"], "marker": "*", "markersize": 12},
    "V6": {"color": OI["orange"], "marker": "*", "markersize": 12},
}

# Rows of the mutant cohort drawn in the figure, with label text, offset in points and alignment. The other rows
# (further budgets and probe variants) are in the Pareto table; drawing all of them would overlap.
PARETO_SHOWN: dict[tuple[str, int | None], tuple[str, tuple[float, float], str]] = {
    ("V0", 1): ("V0", (7, 0), "left"),
    ("V1", 1): ("V1", (7, 0), "left"),
    ("V3", 1): ("V3@1", (7, 0), "left"),
    ("V2", 1): ("V2@1", (7, 0), "left"),
    ("V3", 5): ("V3@5", (0, -10), "center"),
    ("V3", 10): ("V3@10", (7, -6), "left"),
    ("V3+X", 10): ("V3+X@10", (0, 10), "center"),
    ("V3+XSW", 10): ("V3+XSW@10", (6, 7), "left"),
    ("V4", 10): ("V4@10", (-7, 0), "right"),
    ("V5", 10): ("V5@10", (7, 0), "left"),
    ("V5 + V6 (OR gate)", None): ("V5+V6", (-8, 0), "right"),
}


def _break_marks(top: plt.Axes, bottom: plt.Axes) -> None:
    """Diagonal marks on the left spine where the recall axis is broken."""
    d = 0.012
    kw = {"color": "black", "clip_on": False, "linewidth": 0.8}
    top.plot((-d, +d), (-d * 3, +d * 3), transform=top.transAxes, **kw)
    bottom.plot((-d, +d), (1 - d * 9, 1 + d * 9), transform=bottom.transAxes, **kw)


def figure_pareto(inp: Inputs, path: Path) -> None:
    rows = [r for r in inp.stats["pareto"] if r["cohort"] == "controlled mutants"]
    fig = plt.figure(figsize=(6.1, 3.5))
    grid = fig.add_gridspec(2, 2, width_ratios=[2.35, 1.0], height_ratios=[3.0, 1.0], hspace=0.08, wspace=0.42)
    top, bottom = fig.add_subplot(grid[0, 0]), fig.add_subplot(grid[1, 0])
    bars = fig.add_subplot(grid[:, 1])
    ranges = {top: (84.0, 102.5), bottom: (10.0, 36.0)}
    front = sorted((r for r in rows if r["pareto_frontier"] is True), key=lambda r: (r["solver_calls"], r["recall"]))
    for ax, (lo, hi) in ranges.items():
        ax.step([r["solver_calls"] for r in front], [100 * r["recall"] for r in front], where="post",
                color="#999999", linewidth=1.0, zorder=2)
        for r in rows:
            key = (r["validator"], r["budget"])
            if key not in PARETO_SHOWN or r["solver_calls"] <= 0:
                continue
            y = 100 * r["recall"]
            if not lo <= y <= hi:
                continue
            kw = dict(PARETO_STYLE[r["validator"]])
            size = kw.pop("markersize", 6.5)
            filled = r["pareto_frontier"] is True
            ax.plot(r["solver_calls"], y, linestyle="none", markersize=size, zorder=4, marker=kw["marker"],
                    markerfacecolor=kw["color"] if filled else "white", markeredgecolor=kw["color"],
                    markeredgewidth=1.3)
            text, offset, ha = PARETO_SHOWN[key]
            ax.annotate(text, (r["solver_calls"], y), xytext=offset, textcoords="offset points", ha=ha,
                        va="center", fontsize=9.5)
        ax.set_xscale("log")
        ax.set_xlim(300, 90000)
        ax.set_ylim(lo, hi)
        ax.grid(color="#EEEEEE", linewidth=0.6, zorder=0)
    top.spines["bottom"].set_visible(False)
    top.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
    top.set_yticks([85, 90, 95, 100])
    bottom.set_yticks([15, 30])
    _break_marks(top, bottom)
    bottom.set_xlabel("Solver calls over the 106 mutants (log)")
    fig.text(0.0, 0.55, "Recall (%)", rotation=90, va="center", ha="left", fontsize=10.5)
    handles = [Line2D([0], [0], marker="o", linestyle="none", color=OI["grey"], label="frontier"),
               Line2D([0], [0], marker="o", linestyle="none", color=OI["grey"], markerfacecolor="white",
                      label="dominated or not ranked")]
    top.legend(handles=handles, loc="center right", frameon=False, fontsize=9.5, handletextpad=0.3)

    api = sorted((r for r in rows if r["cost_usd"]), key=lambda r: r["cost_usd"])
    names = ["V5+V6" if r["validator"].startswith("V5 + V6") else r["validator"] for r in api]
    ys = list(range(len(api)))
    bars.barh(ys, [r["cost_usd"] for r in api], color=OI["orange"], height=0.5, zorder=3)
    for y, r in zip(ys, api):
        bars.annotate(f"${r['cost_usd']:.2f}\n{r['detected']}/{r['n']} found", (r["cost_usd"], y), xytext=(4, 0),
                      textcoords="offset points", ha="left", va="center", fontsize=9.5)
    bars.set_yticks(ys, names)
    bars.set_ylim(-0.7, len(api) - 0.3)
    bars.set_xlim(0, 2.6)
    bars.set_xticks([0, 1, 2])
    bars.set_xlabel("API cost (USD)")
    bars.grid(axis="x", color="#EEEEEE", linewidth=0.6, zorder=0)
    bars.text(0.06, -0.62, "V0–V5: no API cost", fontsize=9.5, ha="left", va="bottom")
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
                          ("tab_pareto.tex", lambda: table_pareto(inp))):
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
