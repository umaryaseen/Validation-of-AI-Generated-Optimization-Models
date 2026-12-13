"""Tables for the Sprint 2 run over F1 and F2 (D-005 reporting columns kept apart: raw alerts, confirmed decision
errors, region-only discrepancies, formulation quality, unresolved; false alarms per control N1-N5, never pooled).

Units: a *detection cell* is ``k/n`` over faulty mutant x replicate pairs (replicates share the mutant, so pairs are
not independent; no intervals are given at this stage, D-005 "Statistics"). Instance-level cells count
(candidate, eval instance) pairs.
"""

from __future__ import annotations

from collections import defaultdict
from statistics import fmean, median
from typing import Any, Iterable

from optval.types import CandidateSpec

CLASSES = ("A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3", "D1", "D2", "D3", "D4", "E1", "E2", "E3")
CONTROL_CLASSES = ("REF", "N1", "N2", "N3", "N4", "N5")
STRICT_CONTROLS = ("REF", "N1", "N2", "N4", "N5")
PROBES = ("X", "S", "W")


def md(header: list[str], rows: Iterable[list[Any]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def key(spec_id: str, cid: str) -> str:
    return f"{spec_id}/{cid}"


def pct(k: int, n: int) -> str:
    return f"{k}/{n} ({100 * k / n:.0f}%)" if n else "-"


class Run:
    """Results of one run, indexed for the tables."""

    def __init__(self, results: dict[str, dict[str, Any]], cands: dict[str, CandidateSpec], replicates: int,
                 budgets: tuple[int, ...], probe_budget: int, families: dict[str, list[str]]) -> None:
        self.results = results
        self.cands = cands
        self.reps = replicates
        self.budgets = budgets
        self.pbudgets = tuple(b for b in budgets if b <= probe_budget)
        self.families = families
        self.flags: dict[tuple[str, str, int], list[bool]] = defaultdict(list)
        self.by_rep: dict[tuple[str, str, int, int], bool] = {}
        self.unres: dict[tuple[str, str, int], int] = defaultdict(int)
        self.wall: dict[tuple[str, int], list[float]] = defaultdict(list)
        self.solves: dict[tuple[str, int], list[int]] = defaultdict(list)
        for k, res in results.items():
            for vr in res.get("validator_results", []):
                kk = (k, vr["validator"], vr["budget"])
                self.flags[kk].append(vr["flagged"])
                self.by_rep[(k, vr["validator"], vr["budget"], vr["replicate"])] = vr["flagged"]
                self.unres[kk] += vr["n_unresolved"]
                self.wall[(vr["validator"], vr["budget"])].append(vr["wall_time_s"])
                self.solves[(vr["validator"], vr["budget"])].append(vr["candidate_solves"])

    # -- selections -----------------------------------------------------------------------------------------------

    def label(self, k: str) -> str:
        return self.results[k]["verdict"]["label"]

    def spec_of(self, k: str) -> str:
        return self.results[k]["spec_id"]

    def family_of(self, k: str) -> str:
        sid = self.spec_of(k)
        return next(f for f, ss in self.families.items() if sid in ss)

    def mutants(self, family: str | None = None, faulty_only: bool = True) -> list[str]:
        out = [k for k, c in self.cands.items() if c.kind == "mutant" and (family is None or self.family_of(k) == family)]
        return [k for k in out if self.label(k) == "faulty"] if faulty_only else out

    def controls(self) -> list[str]:
        return [k for k, c in self.cands.items() if c.kind in ("reference", "control")]

    def control_class(self, k: str) -> str:
        c = self.cands[k]
        return "REF" if c.kind == "reference" else str(c.error_class)

    def count(self, keys: list[str], v: str, n: int) -> tuple[int, int]:
        f = [x for k in keys for x in self.flags.get((k, v, n), [])]
        return sum(f), len(f)

    # -- instance-level probe statistics ----------------------------------------------------------------------------

    def probe_instances(self, k: str) -> list[dict[str, Any]]:
        return [r for r in self.results[k].get("eval_records", []) if "probes" in r]

    @staticmethod
    def value_pass(r: dict[str, Any]) -> bool:
        types = {a["alert_type"] for a in r["alerts"]}
        return not types  # no decision error, not unresolved, not a contract failure


# ---------------------------------------------------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------------------------------------------------


def oracle_summary(run: Run, specs: list[str], benches: dict[str, Any]) -> str:
    header = ["spec", "oracle n", "mutants", "separated", "equivalent on pool", "median sep. share", "lowest sep. share",
              "controls oracle-clean", "guards as expected"]
    rows = []
    for sid in specs:
        b = benches[sid]
        ms = [key(sid, m.candidate_id) for m in b.mutants]
        sep = [k for k in ms if run.label(k) == "faulty"]
        eq = [run.cands[k].candidate_id for k in ms if run.label(k) != "faulty"]
        shares = {k: run.results[k]["verdict"]["n_separating"] / max(1, run.results[k]["verdict"]["n_instances"]) for k in sep}
        low = min(shares, key=shares.get) if shares else None
        ctl = [key(sid, c.candidate_id) for c in [b.reference, *b.controls]]
        clean = sum(1 for k in ctl if run.results[k]["verdict"]["n_separating"] == 0 and run.results[k]["verdict"]["n_contract_fail"] == 0)
        gd = [key(sid, g.candidate_id) for g in b.guards]
        gok = sum(1 for k in gd if (run.label(k) == "equivalent_on_pool") == (run.cands[k].candidate_id in b.expected_equivalent))
        n_or = run.results[key(sid, "REF")]["verdict"]["n_instances"]
        rows.append([sid, n_or, len(ms), f"{len(sep)}/{len(ms)}", ", ".join(eq) or "none",
                     f"{100 * median(shares.values()):.0f}%" if shares else "-",
                     f"{run.cands[low].candidate_id} {100 * shares[low]:.1f}%" if low else "-",
                     f"{clean}/{len(ctl)}", f"{gok}/{len(gd)}" if gd else "-"])
    return md(header, rows)


def oracle_full(run: Run, keys: list[str]) -> str:
    header = ["spec", "candidate", "kind", "class", "oracle label", "separating", "reasons", "unresolved"]
    rows = []
    for k in keys:
        v = run.results[k]["verdict"]
        c = run.cands[k]
        reasons = ", ".join(f"{r} {n}" for r, n in sorted(v["reasons"].items())) or "-"
        rows.append([run.spec_of(k), c.candidate_id, c.kind, c.error_class or "-", v["label"],
                     f"{v['n_separating']}/{v['n_instances']}", reasons, v["n_unresolved"]])
    return md(header, rows)


def _col(v: str, n: int) -> str:
    return "V1" if v == "V1" else f"{v}@{n}"


def detection_by_class(run: Run, family: str | None) -> str:
    cols = [("V1", 1)] + [("V2", n) for n in run.budgets] + [("V3", n) for n in run.budgets]
    header = ["class", "faulty mutants"] + [_col(v, n) for v, n in cols]
    rows = []
    allk = run.mutants(family)
    for cl in CLASSES:
        ks = [k for k in allk if run.cands[k].error_class == cl]
        if not ks:
            continue
        rows.append([cl, len(ks)] + [f"{a}/{b}" for a, b in (run.count(ks, v, n) for v, n in cols)])
    rows.append(["**all**", len(allk)] + [f"**{pct(*run.count(allk, v, n))}**" for v, n in cols])
    return md(header, rows)


def probe_increment_by_class(run: Run, family: str | None) -> str:
    cols = [(v, n) for n in run.pbudgets for v in ("V2", "V2+X", "V2+XSW", "V3", "V3+X", "V3+XSW")]
    header = ["class", "faulty"] + [_col(v, n) + (" (incr.)" if "+" in v else "") for v, n in cols]
    rows = []
    allk = run.mutants(family)
    for cl in CLASSES:
        ks = [k for k in allk if run.cands[k].error_class == cl]
        if ks:
            rows.append([cl, len(ks)] + [f"{a}/{b}" for a, b in (run.count(ks, v, n) for v, n in cols)])
    rows.append(["**all**", len(allk)] + [f"**{pct(*run.count(allk, v, n))}**" for v, n in cols])
    return md(header, rows)


def detection_by_spec(run: Run, specs: list[str]) -> str:
    cols = [("V1", 1), ("V2", 1), ("V2", 5), ("V2", 10), ("V3", 1), ("V3", 5), ("V3", 10), ("V2+XSW", 1),
            ("V3+XSW", 1), ("V3+XSW", 10)]
    header = ["spec", "faulty"] + [_col(v, n) for v, n in cols]
    rows = []
    for sid in specs:
        ks = [k for k in run.mutants() if run.spec_of(k) == sid]
        rows.append([sid, len(ks)] + [pct(*run.count(ks, v, n)) for v, n in cols])
    return md(header, rows)


def false_alarms(run: Run) -> tuple[str, dict[str, Any]]:
    """Reference and controls: replicates flagged for V0-V3 (budget 25), instance-level counts for the probes.
    Strict false alarms on REF/N1/N2/N4/N5; flags on N3 go to the region-only column."""
    vcols = [("V0", 25), ("V1", 1), ("V2", 25), ("V3", 25)]
    header = (["spec", "control", "oracle"] + [_col(v, n) for v, n in vcols] +
              ["X (value-pass inst.)", "S (value-pass inst.)", "W (value-pass inst.)", "strict false alarms",
               "region-only"])
    rows, summary = [], {}
    for k in run.controls():
        cc = run.control_class(k)
        v = run.results[k]["verdict"]
        vals = [run.count([k], vv, n) for vv, n in vcols]
        recs = run.probe_instances(k)
        pc = {p: (sum(1 for r in recs if r["probes"][p]["flagged"]),
                  sum(1 for r in recs if not r["probes"][p]["na"]),
                  sum(1 for r in recs if r["probes"][p]["unresolved"])) for p in PROBES}
        flags_v = sum(a for a, _ in vals) + v["n_separating"]
        flags_p = sum(pc[p][0] for p in PROBES)
        strict = flags_v + (flags_p if cc != "N3" else 0)
        region = flags_p if cc == "N3" else 0
        sub: dict[str, int] = defaultdict(int)
        for r in recs:
            for p in PROBES:
                for s in r["probes"][p]["sub"]:
                    sub[f"{p}.{s}"] += 1
        rows.append([run.spec_of(k), run.cands[k].candidate_id, f"{v['n_separating']}/{v['n_instances']}"] +
                    [f"{a}/{b}" for a, b in vals] +
                    [f"{pc[p][0]}/{pc[p][1]}" + (f" (u{pc[p][2]})" if pc[p][2] else "") for p in PROBES] +
                    [strict, f"{region} ({', '.join(f'{s} {n}' for s, n in sorted(sub.items()))})" if region else 0])
        summary[k] = {"class": cc, "oracle_separating": v["n_separating"], "strict_false_alarms": strict,
                      "region_only": region, "probe_flags": {p: list(pc[p]) for p in PROBES}, "probe_sub": dict(sub),
                      "validator_flags": {_col(vv, n): list(x) for (vv, n), x in zip(vcols, vals)}}
    return md(header, rows), summary


def miss_attribution(run: Run, family: str | None) -> tuple[str, dict[str, Any]]:
    """Faulty mutants on eval probe instances (first ``max_budget`` of the R and V3 suites, every replicate) where the
    value comparison passes: *exposed but value-blind* if X, S or W flags the same instance, else *masked by the
    instance* (an upper bound, since W is a sample)."""
    header = ["class", "probe instances", "value-flagged (not probed)", "value-pass", "exposed_value_blind",
              "by X (incr.)", "by S (incr.)", "by W (incr.)", "masked_by_instance", "unresolved"]
    rows, out = [], {}
    allk = run.mutants(family)
    tot = defaultdict(int)
    for cl in [*CLASSES, None]:
        ks = [k for k in allk if cl is None or run.cands[k].error_class == cl]
        if not ks:
            continue
        c = defaultdict(int)
        for k in ks:
            for r in run.probe_instances(k):
                c["inst"] += 1
                if not run.value_pass(r):
                    c["vflag"] += 1
                    continue
                c["pass"] += 1
                pr = r["probes"]
                fl = {p: pr[p]["flagged"] for p in PROBES}
                if any(fl.values()):
                    c["exposed"] += 1
                    for p in PROBES:
                        c[p] += int(fl[p])
                elif any(pr[p]["unresolved"] for p in PROBES):
                    c["unres"] += 1
                else:
                    c["masked"] += 1
        name = cl or "**all**"
        rows.append([name, c["inst"], c["vflag"], c["pass"], c["exposed"], c["X"], c["S"], c["W"], c["masked"], c["unres"]])
        out[name] = dict(c)
    return md(header, rows), out


def replicate_misses(run: Run, family: str | None) -> str:
    """Replicate level at the probe budgets: faulty mutant x replicate pairs that the value comparison misses, and
    how many of them the probes catch on the same instances."""
    header = ["suite", "N", "faulty pairs", "missed by value comparison", "caught by +X (incr.)",
              "caught by +XSW (incr.)"]
    rows = []
    allk = run.mutants(family)
    for base in ("V2", "V3"):
        for n in run.pbudgets:
            pairs = [(k, r) for k in allk for r in range(run.reps)]
            miss = [(k, r) for k, r in pairs if not run.by_rep.get((k, base, n, r), False)]
            cx = sum(run.by_rep.get((k, f"{base}+X", n, r), False) for k, r in miss)
            cxsw = sum(run.by_rep.get((k, f"{base}+XSW", n, r), False) for k, r in miss)
            rows.append([base, n, len(pairs), len(miss), cx, cxsw])
    return md(header, rows)


def runtime(run: Run) -> str:
    header = ["validator (probes: value-pass inst. only)", "N", "candidate-side solves / check",
              "mean wall s / check", "checks"]
    rows = []
    names = ["V0", "V1", "V2", "V3"] + [f"{p}@{s}" for s in ("R", "T") for p in PROBES]
    for v in names:
        for n in run.budgets:
            w = run.wall.get((v, n), [])
            if w:
                rows.append([v, n, f"{fmean(run.solves[(v, n)]):.1f}", f"{fmean(w):.3f}", len(w)])
    return md(header, rows)


def k2(run: Run, family: str | None) -> tuple[str, dict[str, Any]]:
    allk = run.mutants(family)
    pairs = [(k, r) for k in allk for r in range(run.reps)]
    if not pairs:
        return "no faulty mutants", {}
    passing = [(k, r) for k, r in pairs if not run.by_rep.get((k, "V1", 1, r), False)]
    v25 = sum(run.by_rep.get((k, "V2", 5, r), False) for k, r in pairs)
    blind, kill = len(passing) / len(pairs), v25 / len(pairs)
    fires = blind < 0.10 and kill >= 0.95
    by_class = defaultdict(int)
    for k, _ in passing:
        by_class[run.cands[k].error_class] += 1
    text = (f"faulty pairs {len(pairs)}; blind share (pass V1 on `nominal`) {len(passing)}/{len(pairs)} = {100 * blind:.1f}% "
            f"(by class: {', '.join(f'{c} {n}' for c, n in sorted(by_class.items())) or '-'}); "
            f"V2@5 {v25}/{len(pairs)} = {100 * kill:.1f}%; K2 early signal **{'FIRES' if fires else 'does not fire'}** "
            f"(blind share < 10% AND V2@5 >= 95%)")
    return text, {"pairs": len(pairs), "blind": len(passing), "blind_share": blind, "v2_at_5": kill, "fires": fires,
                  "blind_by_class": dict(by_class)}


def quality(qs: list[dict[str, Any]]) -> str:
    header = ["spec", "model", "n", "mean LP gap", "max LP gap", "mean B&B nodes", "mean CPU s", "max CPU s"]
    rows = [[q["spec_id"], q["candidate_id"], q["n"], f"{q['mean_lp_gap']:.4f}", f"{q['max_lp_gap']:.4f}",
             f"{q['mean_nodes']:.1f}", f"{q['mean_cpu_time_s']:.3f}", f"{q['max_cpu_time_s']:.3f}"] for q in qs]
    return md(header, rows)
