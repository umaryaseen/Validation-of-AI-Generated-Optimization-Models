#!/usr/bin/env python3
"""Build dist/CONTEXT_PACK.md: one file that gives any chat UI the same context as the repo.

Contents, in order:
  1. AGENTS.md
  2. docs/STATE.md
  3. every decision file in docs/decisions/ (template excluded), newest ID last
  4. a compact literature table from docs/literature/matrix.csv
  5. docs/literature/positioning_map.md and open_problems.md, if they exist

Usage:
    python scripts/make_context_pack.py            # writes dist/CONTEXT_PACK.md
    python scripts/make_context_pack.py --max-chars 60000

Upload or attach the result to the Claude Project, the ChatGPT project and the Gemini Notebook,
replacing the previous version (weekly, or after every accepted decision).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRIX_COLUMNS = ("key", "year", "venue_or_status", "verification_family", "overlap_risk", "status")


def read(path: Path) -> str:
    """Return file text, or an empty string if the file is missing."""
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def literature_table(matrix: Path) -> str:
    """Render a compact markdown table of the literature matrix."""
    if not matrix.exists():
        return "_matrix.csv not found_"
    with matrix.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    header = "| " + " | ".join(MATRIX_COLUMNS) + " |"
    sep = "|" + "---|" * len(MATRIX_COLUMNS)
    lines = [header, sep]
    for row in rows:
        lines.append("| " + " | ".join(row.get(c, "").replace("|", "/") for c in MATRIX_COLUMNS) + " |")
    return "\n".join(lines)


def build(max_chars: int | None) -> str:
    """Assemble the context pack as one markdown string."""
    parts: list[str] = [
        f"# CONTEXT PACK (generated {dt.datetime.now():%Y-%m-%d %H:%M})",
        "Read everything below before answering. The repository is the source of truth; "
        "end substantive sessions with a REPO UPDATE block (see AGENTS.md section 6).",
        "## AGENTS.md\n\n" + read(ROOT / "AGENTS.md"),
        "## docs/STATE.md\n\n" + read(ROOT / "docs" / "STATE.md"),
    ]
    decisions = sorted(p for p in (ROOT / "docs" / "decisions").glob("D-*.md"))
    if decisions:
        parts.append("## Decisions")
        parts.extend(f"### {p.name}\n\n{read(p)}" for p in decisions)
    else:
        parts.append("## Decisions\n\n_No decision files yet._")
    parts.append("## Literature matrix (compact)\n\n" + literature_table(ROOT / "docs" / "literature" / "matrix.csv"))
    for name in ("positioning_map.md", "open_problems.md"):
        text = read(ROOT / "docs" / "literature" / name)
        if text:
            parts.append(f"## docs/literature/{name}\n\n{text}")
    pack = "\n\n---\n\n".join(parts) + "\n"
    if max_chars and len(pack) > max_chars:
        raise SystemExit(
            f"Context pack is {len(pack):,} chars (> {max_chars:,}). "
            "Shorten STATE.md or summarize superseded decisions."
        )
    return pack


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--max-chars", type=int, default=None, help="fail if the pack exceeds this size")
    parser.add_argument("--out", type=Path, default=ROOT / "dist" / "CONTEXT_PACK.md")
    args = parser.parse_args()
    pack = build(args.max_chars)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(pack, encoding="utf-8")
    print(f"Wrote {args.out.relative_to(ROOT)} ({len(pack):,} chars)")


if __name__ == "__main__":
    main()
