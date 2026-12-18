"""Static checks of the thesis LaTeX sources, for use without a TeX engine.

Starting from ``main.tex``, the script follows ``\\input`` and ``\\include`` and checks the files that the document
actually reads:

* every citation key exists in the bibliography named by ``\\addbibresource``;
* every acronym used with ``\\ac`` and its variants is defined with ``\\acro``;
* every reference (``\\ref``, ``\\Cref``, ``\\cref``, ``\\eqref``, ranges, multiple keys) has a label, and no label is
  defined twice;
* braces and ``\\begin``/``\\end`` environments balance in each file;
* ``\\input``, ``\\include`` and ``\\includegraphics`` targets exist;
* the main text of the selected chapters, with comments removed, names no repository identifier (protocol tag, gate,
  decision record, red-team item, kill criterion, review item) and no development jargon.

It also prints an inventory of ``\\TODO`` markers, which does not fail the check. Exit status 1 means at least one
error. Usage: ``python scripts/check_thesis_static.py [--thesis thesis]``.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

CITE_RE = re.compile(
    r"\\(?:[Pp]arencite|[Tt]extcite|[Cc]ite|[Aa]utocite|[Ff]ootcite|citeauthor|citeyear|citetitle|[Ss]martcite"
    r"|nocite)\*?(?:\[[^\]]*\]){0,2}\{([^}]*)\}"
)
AC_RE = re.compile(r"\\(?:[Aa]c[slf]?p?|acused)\*?\{([^}]*)\}")
ACRO_RE = re.compile(r"\\acro(?:def)?\{([^}]*)\}")
LABEL_RE = re.compile(r"\\label\{([^}]*)\}")
REF_RE = re.compile(r"\\(?:[Cc]ref|[Cc]pageref|ref|eqref|pageref|autoref|nameref|vref)\*?\{([^}]*)\}")
RANGE_RE = re.compile(r"\\(?:[Cc]refrange|[Cc]pagerefrange)\*?\{([^}]*)\}\{([^}]*)\}")
INCLUDE_RE = re.compile(r"\\(?:input|include)\{([^}]*)\}")
GRAPHICS_RE = re.compile(r"\\includegraphics\*?(?:\[[^\]]*\])?\{([^}]*)\}")
BIBRES_RE = re.compile(r"\\addbibresource(?:\[[^\]]*\])?\{([^}]*)\}")
GRAPHICSPATH_RE = re.compile(r"\\graphicspath\{((?:\{[^}]*\})+)\}")
BIBKEY_RE = re.compile(r"^\s*@(\w+)\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
BEGIN_END_RE = re.compile(r"\\(begin|end)\{([^}]*)\}")
TODO_RE = re.compile(r"\\TODO\{")
LISTING_RE = re.compile(r"\\(?:begin\{lstlisting\}|lstinputlisting)\[")
OPTION_LABEL_RE = re.compile(r"(?:^|,)\s*label\s*=\s*([^,]+?)\s*(?=,|$)")
URL_RE = re.compile(r"\\(?:url|nolinkurl)\{[^}]*\}")
HREF_RE = re.compile(r"\\href\{[^}]*\}")
GRAPHIC_EXTENSIONS = ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps")

# Repository identifiers and project jargon that belong in the provenance appendix, not in the main text.
FORBIDDEN: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("protocol tag", re.compile(r"protocol-v\d")),
    ("gate", re.compile(r"\bgate\s+G\d\b|\bG[1-4]\b")),
    ("decision record", re.compile(r"\bD-\d{3}\b")),
    ("red-team item", re.compile(r"\bRT-\d\b")),
    ("kill criterion", re.compile(r"\bK[1-4]\b|kill criteri")),
    ("review item", re.compile(r"\b(?:OR|ED)-\d{2}\b")),
    ("pre-registration claim", re.compile(r"pre-?registered", re.IGNORECASE)),
    ("cascade jargon", re.compile(r"\bOR[ -](?:gate|cascade)\b")),
    ("label jargon", re.compile(r"oracle-equivalent")),
    ("development jargon", re.compile(r"\bSprint\b")),
)


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    todos: list[str] = field(default_factory=list)
    files: list[Path] = field(default_factory=list)


def strip_comments(text: str) -> str:
    """Remove URL arguments, then everything after an unescaped ``%`` on each line; line numbers are kept."""
    text = URL_RE.sub(r"\\url{}", text)
    text = HREF_RE.sub(r"\\href{}", text)
    lines = []
    for line in text.split("\n"):
        out, i = [], 0
        while i < len(line):
            ch = line[i]
            if ch == "\\" and i + 1 < len(line):
                out.append(line[i:i + 2])
                i += 2
                continue
            if ch == "%":
                break
            out.append(ch)
            i += 1
        lines.append("".join(out))
    return "\n".join(lines)


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def resolve_tex(root: Path, name: str) -> Path:
    path = root / name
    return path if path.suffix == ".tex" else path.with_name(path.name + ".tex")


def collect_files(root: Path, main: str, report: Report) -> list[Path]:
    """Follow \\input and \\include from the main file, depth first, in document order."""
    order: list[Path] = []
    seen: set[Path] = set()

    def visit(path: Path) -> None:
        if path in seen:
            return
        seen.add(path)
        if not path.is_file():
            report.errors.append(f"missing include target: {path.relative_to(root)}")
            return
        order.append(path)
        text = strip_comments(path.read_text(encoding="utf-8"))
        for match in INCLUDE_RE.finditer(text):
            visit(resolve_tex(root, match.group(1).strip()))

    visit(root / main)
    return order


def bracket_group(text: str, start: int) -> str:
    """Return the optional argument that opens at ``text[start - 1] == '['``, skipping brace groups."""
    depth, i = 0, start
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        elif ch == "]" and depth == 0:
            return text[start:i]
        i += 1
    return text[start:]


def option_labels(text: str) -> list[tuple[str, int]]:
    """Labels given as ``label=`` options of listings, with the position of the listing."""
    found = []
    for match in LISTING_RE.finditer(text):
        options = bracket_group(text, match.end())
        flat, depth = [], 0
        for ch in options:  # drop brace groups such as the caption before splitting on commas
            depth += ch == "{"
            if depth == 0:
                flat.append(ch)
            depth -= ch == "}"
        for label in OPTION_LABEL_RE.findall("".join(flat)):
            found.append((label.strip(), match.start()))
    return found


def split_keys(raw: str) -> list[str]:
    return [key.strip() for key in raw.split(",") if key.strip()]


def check_balance(rel: str, text: str, report: Report) -> None:
    depth, i = 0, 0
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                report.errors.append(f"{rel}:{line_of(text, i)}: unmatched closing brace")
                depth = 0
        i += 1
    if depth:
        report.errors.append(f"{rel}: {depth} unclosed brace(s)")
    stack: list[tuple[str, int]] = []
    for match in BEGIN_END_RE.finditer(text):
        kind, env = match.group(1), match.group(2)
        line = line_of(text, match.start())
        if kind == "begin":
            stack.append((env, line))
        elif not stack:
            report.errors.append(f"{rel}:{line}: \\end{{{env}}} without \\begin")
        elif stack[-1][0] != env:
            report.errors.append(f"{rel}:{line}: \\end{{{env}}} closes \\begin{{{stack[-1][0]}}} of line {stack[-1][1]}")
            stack.pop()
        else:
            stack.pop()
    for env, line in stack:
        report.errors.append(f"{rel}:{line}: \\begin{{{env}}} is never closed")


def run_checks(root: Path, main: str = "main.tex", main_text: tuple[str, ...] = ()) -> Report:
    report = Report()
    files = collect_files(root, main, report)
    report.files = files
    texts = {path: strip_comments(path.read_text(encoding="utf-8")) for path in files}
    raw = {path: path.read_text(encoding="utf-8") for path in files}

    bib_keys: set[str] = set()
    graphic_dirs: list[Path] = [root]
    for text in texts.values():
        for match in BIBRES_RE.finditer(text):
            bib = root / match.group(1)
            if not bib.is_file():
                report.errors.append(f"missing bibliography: {match.group(1)}")
                continue
            entries = [(kind.lower(), key) for kind, key in BIBKEY_RE.findall(bib.read_text(encoding="utf-8"))]
            keys = [key for kind, key in entries if kind not in ("comment", "string", "preamble")]
            for key, count in Counter(keys).items():
                if count > 1:
                    report.errors.append(f"duplicate bibliography key: {key}")
            bib_keys.update(keys)
        for match in GRAPHICSPATH_RE.finditer(text):
            graphic_dirs += [root / d for d in re.findall(r"\{([^}]*)\}", match.group(1))]

    acro_keys: Counter[str] = Counter()
    labels: dict[str, str] = {}
    cited: Counter[str] = Counter()
    used_acros: Counter[str] = Counter()
    refs: list[tuple[str, str]] = []
    for path, text in texts.items():
        rel = str(path.relative_to(root))
        check_balance(rel, text, report)
        acro_keys.update(ACRO_RE.findall(text))
        found = [(m.group(1).strip(), m.start()) for m in LABEL_RE.finditer(text)] + option_labels(text)
        for key, pos in found:
            where = f"{rel}:{line_of(text, pos)}"
            if key in labels:
                report.errors.append(f"{where}: label {key} already defined at {labels[key]}")
            else:
                labels[key] = where
        for match in CITE_RE.finditer(text):
            for key in split_keys(match.group(1)):
                cited[key] += 1
                if key not in bib_keys:
                    report.errors.append(f"{rel}:{line_of(text, match.start())}: citation key {key} not in bibliography")
        for match in AC_RE.finditer(text):
            for key in split_keys(match.group(1)):
                used_acros[key] += 1
        for match in REF_RE.finditer(text):
            refs += [(key, f"{rel}:{line_of(text, match.start())}") for key in split_keys(match.group(1))]
        for match in RANGE_RE.finditer(text):
            refs += [(match.group(g).strip(), f"{rel}:{line_of(text, match.start())}") for g in (1, 2)]
        for match in GRAPHICS_RE.finditer(text):
            name = match.group(1).strip()
            if not any((d / (name + ext)).is_file() for d in graphic_dirs for ext in GRAPHIC_EXTENSIONS):
                report.errors.append(f"{rel}:{line_of(text, match.start())}: graphics file {name} not found")
        for match in TODO_RE.finditer(text):
            line = line_of(text, match.start())
            snippet = text[match.end():match.end() + 110].split("\n")[0]
            report.todos.append(f"{rel}:{line}: {snippet}")

    for key, count in acro_keys.items():
        if count > 1:
            report.errors.append(f"acronym {key} defined {count} times")
    for key in sorted(set(used_acros) - set(acro_keys)):
        report.errors.append(f"acronym {key} used but not defined")
    for key, where in refs:
        if key not in labels:
            report.errors.append(f"{where}: reference to undefined label {key}")

    for name in main_text:
        path = resolve_tex(root, name)
        if path not in texts:
            report.errors.append(f"main-text file {name} is not part of the document")
            continue
        rel = str(path.relative_to(root))
        for what, pattern in FORBIDDEN:
            for match in pattern.finditer(texts[path]):
                report.errors.append(f"{rel}:{line_of(texts[path], match.start())}: {what} '{match.group(0)}'"
                                     " in the main text")

    on_disk = {p for p in root.rglob("*.tex")}
    unused_files = sorted(str(p.relative_to(root)) for p in on_disk - set(files))
    if unused_files:
        report.notes.append("files not read by the document: " + ", ".join(unused_files))
    referenced = {key for key, _ in refs}
    unreferenced = sorted(key for key in labels if key not in referenced)
    report.notes.append(f"{len(labels)} labels, {len(referenced)} referenced keys, {len(unreferenced)} labels never "
                        "referenced")
    report.notes.append(f"{len(cited)} cited keys of {len(bib_keys)} bibliography entries; uncited: "
                        + (", ".join(sorted(bib_keys - set(cited))) or "none"))
    report.notes.append(f"{len(used_acros)} acronyms used of {len(acro_keys)} defined")
    comment_todos = sum(len(re.findall(r"%.*\bTODO\b", text)) for text in raw.values())
    report.notes.append(f"{len(report.todos)} \\TODO markers in the text, {comment_todos} TODO mentions in comments")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--thesis", type=Path, default=Path("thesis"), help="thesis root that holds main.tex")
    parser.add_argument("--main", default="main.tex")
    parser.add_argument("--main-text", nargs="*",
                        default=["content/0_abstract", "content/1_introduction", "content/2_background",
                                 "content/3_benchmark", "content/4_method", "content/5_result", "content/6_discussion",
                                 "content/7_conclusion"],
                        help="files whose main text must not name repository identifiers (default: abstract and "
                             "all chapters; the appendices may name them)")
    args = parser.parse_args(argv)
    report = run_checks(args.thesis.resolve(), args.main, tuple(args.main_text))
    print(f"Checked {len(report.files)} files read by {args.main}.")
    for note in report.notes:
        print(f"note: {note}")
    print(f"TODO inventory ({len(report.todos)}):")
    for todo in report.todos:
        print(f"  {todo}")
    if report.errors:
        print(f"{len(report.errors)} error(s):")
        for error in report.errors:
            print(f"  {error}")
        return 1
    print("All static checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
