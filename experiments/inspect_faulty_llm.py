"""Prepare manual inspection materials for oracle-faulty full-run candidates."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from optval.families import f1_cflp, f2_clsp
from optval.report_mutants import CLASSES
from optval.validators.v6_critic import build_data_schema

ROOT = Path(__file__).resolve().parents[1]
SUMMARY_PATH = ROOT / "results/llm_full/summary.json"
REPORT_PATH = ROOT / "results/llm_full/faulty_inspection.md"
LABELS_PATH = ROOT / "results/llm_full/manual_labels.json"
SUBSET_PATH = ROOT / "results/llm_full/repeat_label_subset.json"
VALIDATORS = ("V1", "V2", "V3", "W", "V4", "V5")


def load_candidates(summary_path: Path = SUMMARY_PATH) -> list[dict[str, Any]]:
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    return sorted(
        (candidate for candidate in data["candidates"]
         if candidate.get("oracle_label") == "oracle_faulty"),
        key=lambda item: item["candidate_id"],
    )


def _specification(spec_id: str) -> str:
    module = f1_cflp if spec_id.startswith("F1-") else f2_clsp
    return module.SPEC_TEXTS[spec_id].strip()


def _validator_flags(candidate: dict[str, Any]) -> dict[str, str]:
    flags: dict[str, list[str]] = {name: [] for name in VALIDATORS}
    for result in candidate.get("validator_results", []):
        validator = result["validator"].split("@", 1)[0]
        if validator in flags and result.get("flagged"):
            profile = result.get("profile") or "?"
            budget = result.get("budget")
            flags[validator].append(f"{profile}@{budget}" if budget else profile)
    return {name: (", ".join(dict.fromkeys(values)) if values else "none")
            for name, values in flags.items()}


def render_report(candidates: list[dict[str, Any]], root: Path = ROOT) -> str:
    sections = [
        "# Manual inspection of oracle-faulty full-run candidates",
        "",
        f"The oracle found a separating instance for each of these {len(candidates)} candidates.",
        "",
        "For each candidate, compare the code with the quoted registered specification and schema in D-003. "
        "Record a primary D-004 class and any secondary classes in the label file after review.",
        "",
    ]
    for candidate in candidates:
        candidate_id = candidate["candidate_id"]
        code_path = root / candidate["candidate_path"]
        code = code_path.read_text(encoding="utf-8")
        separating = candidate.get("verdict", {}).get("separating_by_profile", {})
        profile_text = ", ".join(f"{key} {value}" for key, value in sorted(separating.items())) or "none recorded"
        flags = _validator_flags(candidate)
        counterexample = candidate.get("first_counterexample") or "none recorded"
        code_fence = "````python\n" + code.rstrip() + "\n````"
        sections.extend([
            f"## {candidate_id}", "",
            f"- Specification `{candidate['spec_id']}`",
            f"- Generator `{candidate['generator']}`",
            f"- Oracle separated {candidate['verdict']['n_separating']} of "
            f"{candidate['verdict']['n_instances']} instances.",
            f"- Separating instances by profile · {profile_text}",
            f"- First counterexample `{counterexample}`",
            "",
            "Validator flags across the saved evaluation runs",
            "",
            "| " + " | ".join(VALIDATORS) + " |",
            "|" + "|".join("---" for _ in VALIDATORS) + "|",
            "| " + " | ".join(flags[name] for name in VALIDATORS) + " |",
            "",
            "### Registered problem specification", "",
            "```text", _specification(candidate["spec_id"]), "```", "",
            "### Applicable data schema", "", "```text", build_data_schema(candidate["spec_id"]), "```", "",
            "### Candidate Pyomo module", "", code_fence, "",
        ])
    return "\n".join(sections).rstrip() + "\n"


def make_label_template(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "instructions": "Fill labels after manual review. Classes must follow D-004. Do not copy oracle labels into this file.",
        "labels": [
            {"candidate_id": c["candidate_id"], "primary_class": None,
             "secondary_classes": [], "review_notes": None}
            for c in candidates
        ],
    }


def make_repeat_subset(candidates: list[dict[str, Any]], seed: int = 15012027, size: int = 4) -> dict[str, Any]:
    if size < 1 or size > len(candidates):
        raise ValueError(f"subset size must be in [1, {len(candidates)}]")
    ids = sorted(candidate["candidate_id"] for candidate in candidates)
    selected = sorted(random.Random(seed).sample(ids, size))
    return {
        "schema_version": 1,
        "seed": seed,
        "selection_rule": f"Uniform sample without replacement from {len(ids)} candidates",
        "subset_size": size,
        "candidate_ids": selected,
        "repeat_labels": [{"candidate_id": item, "primary_class": None,
                           "secondary_classes": [], "review_notes": None} for item in selected],
    }


def _write_labels(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(payload, handle, indent=2)
            handle.write("\n")
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, default=SUMMARY_PATH)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    parser.add_argument("--labels", type=Path, default=LABELS_PATH)
    parser.add_argument("--subset", type=Path, default=SUBSET_PATH)
    parser.add_argument("--seed", type=int, default=15012027)
    parser.add_argument("--blind-repeat", action="store_true", help="Print the four repeat cases without first labels")
    parser.add_argument("--label", metavar="CANDIDATE_ID", help="Save a manual label for this candidate")
    parser.add_argument("--primary", choices=CLASSES)
    parser.add_argument("--secondary", choices=CLASSES, action="append", default=[])
    parser.add_argument("--note", help="Optional review notes")
    parser.add_argument("--repeat", action="store_true", help="Record a repeat label in the subset file")
    args = parser.parse_args()
    if bool(args.label) != bool(args.primary) or (not args.label and (args.secondary or args.note or args.repeat)):
        parser.error("Use --label CANDIDATE_ID and --primary CLASS when recording a label")
    if args.primary in args.secondary or len(args.secondary) != len(set(args.secondary)):
        parser.error("Primary and secondary classes must be distinct")
    if args.blind_repeat and args.label:
        parser.error("Run --blind-repeat separately to review cases")

    candidates = load_candidates(args.summary)
    if len(candidates) != 12:
        raise RuntimeError(f"Expected 12 oracle_faulty candidates from the frozen cohort, found {len(candidates)}")
    if not args.labels.exists():
        _write_labels(args.labels, make_label_template(candidates))
    if not args.subset.exists():
        _write_labels(args.subset, make_repeat_subset(candidates, args.seed))
    subset = json.loads(args.subset.read_text(encoding="utf-8"))
    if args.blind_repeat:
        print(render_report([item for item in candidates if item["candidate_id"] in subset["candidate_ids"]]), end="")
        return
    if args.label:
        path, key = (args.subset, "repeat_labels") if args.repeat else (args.labels, "labels")
        data = subset if args.repeat else json.loads(path.read_text(encoding="utf-8"))
        row = next((entry for entry in data[key] if entry["candidate_id"] == args.label), None)
        if row is None:
            parser.error("The candidate is outside the selected label sheet")
        row.update(primary_class=args.primary, secondary_classes=args.secondary, review_notes=args.note)
        _write_labels(path, data)
        print(f"Recorded {'repeat ' if args.repeat else ''}label for {args.label} in {path}")
        return
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(render_report(candidates), encoding="utf-8")
    print(f"Oracle-faulty candidates: {len(candidates)}")
    print(f"Manual inspection report: {args.report}")
    print(f"Manual label template: {args.labels}")
    print(f"Blind repeat subset: {len(subset['candidate_ids'])}/{len(candidates)} (seed {subset['seed']})")
    print(f"Subset IDs: {', '.join(subset['candidate_ids'])}")


if __name__ == "__main__":
    main()
