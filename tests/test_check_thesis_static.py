"""Tests for the static LaTeX checks of the thesis (scripts/check_thesis_static.py)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "check_thesis_static", Path(__file__).resolve().parents[1] / "scripts" / "check_thesis_static.py"
)
assert _SPEC is not None and _SPEC.loader is not None
check = importlib.util.module_from_spec(_SPEC)
sys.modules["check_thesis_static"] = check
_SPEC.loader.exec_module(check)

PREAMBLE = r"""\usepackage{biblatex}
\addbibresource{refs.bib}
\graphicspath{{figures/}}
\newcommand{\TODO}[1]{#1}
"""
BIB = """@article{known2020,
  author = {A, B}, title = {T}, journal = {J}, year = {2020},
}
"""
ABBREV = r"""\begin{acronym}
\acro{MILP}{mixed-integer linear program}
\end{acronym}
"""


def make_thesis(root: Path, chapter: str, appendix: str = r"\chapter{App}\label{chap:app}") -> Path:
    (root / "content").mkdir(parents=True)
    (root / "figures").mkdir()
    (root / "figures" / "plot.pdf").write_bytes(b"%PDF-1.4\n")
    (root / "preamble.tex").write_text(PREAMBLE)
    (root / "refs.bib").write_text(BIB)
    (root / "abbrev.tex").write_text(ABBREV)
    (root / "content" / "ch.tex").write_text(chapter)
    (root / "content" / "app.tex").write_text(appendix)
    (root / "unused.tex").write_text(r"\label{never}")
    (root / "main.tex").write_text(
        "\\documentclass{report}\n\\input{preamble}\n\\begin{document}\n\\include{abbrev}\n"
        "\\include{content/ch}\n\\include{content/app}\n\\end{document}\n"
    )
    return root


CLEAN = r"""\chapter{Results}\label{chap:results}
A \ac{MILP} \parencite[\S\,2]{known2020} and \textcite{known2020}; see \Cref{chap:results,tab:x} and \eqref{eq:a}.
\begin{table}\centering\begin{tabular}{l}x\end{tabular}\caption{X}\label{tab:x}\end{table}
\begin{equation}a=b\label{eq:a}\end{equation}
\includegraphics[width=\linewidth]{plot}
\begin{lstlisting}[language=Python, caption={A listing, with a comma}, label=lst:code]
x = {1: 2}
\end{lstlisting}
See \Cref{lst:code} and \Crefrange{chap:results}{chap:app}. A 50\% share. % RT-3 in a comment is fine
\TODO{check this}
"""


def test_clean_thesis_passes(tmp_path: Path) -> None:
    root = make_thesis(tmp_path, CLEAN)
    report = check.run_checks(root, main_text=("content/ch",))
    assert report.errors == []
    assert [Path(f).name for f in report.files] == ["main.tex", "preamble.tex", "abbrev.tex", "ch.tex", "app.tex"]
    assert len(report.todos) == 1 and "check this" in report.todos[0]
    assert any("unused.tex" in note for note in report.notes)


@pytest.mark.parametrize(
    ("snippet", "expected"),
    [
        (r"\parencite{missing2021}", "citation key missing2021 not in bibliography"),
        (r"\ac{SMT}", "acronym SMT used but not defined"),
        (r"\Cref{sec:none}", "undefined label sec:none"),
        (r"\label{chap:results}", "label chap:results already defined"),
        (r"{unclosed", "unclosed brace"),
        (r"closed}", "unmatched closing brace"),
        (r"\begin{itemize}\item x", "\\begin{itemize} is never closed"),
        (r"\begin{itemize}\end{enumerate}", "\\end{enumerate} closes \\begin{itemize}"),
        (r"\includegraphics{nofile}", "graphics file nofile not found"),
        (r"\input{tables/none}", "missing include target"),
        ("the tag protocol-v1", "protocol tag"),
        ("gate G4 passed", "gate"),
        ("see D-005", "decision record"),
        ("RT-3 says", "red-team item"),
        ("kill criterion K3", "kill criterion"),
        ("review item OR-15", "review item"),
        ("five pre-registered tests", "pre-registration claim"),
        ("the OR gate", "cascade jargon"),
        ("an oracle-equivalent model", "label jargon"),
    ],
)
def test_each_check_reports_its_error(tmp_path: Path, snippet: str, expected: str) -> None:
    root = make_thesis(tmp_path, CLEAN + snippet + "\n")
    report = check.run_checks(root, main_text=("content/ch",))
    assert any(expected in error for error in report.errors), report.errors


def test_identifiers_allowed_outside_the_main_text(tmp_path: Path) -> None:
    root = make_thesis(tmp_path, CLEAN, appendix=r"\chapter{App}\label{chap:app} The tag protocol-v1, gate G4, D-005.")
    assert check.run_checks(root, main_text=("content/ch",)).errors == []


def test_strip_comments_keeps_escaped_percent_and_urls() -> None:
    text = "a 5\\% rate % comment\n\\url{https://x.org/a%20b} rest"
    assert check.strip_comments(text) == "a 5\\% rate \n\\url{} rest"


def test_main_returns_one_on_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_thesis(tmp_path, CLEAN + r"\cite{missing}" + "\n")
    assert check.main(["--thesis", str(root), "--main-text", "content/ch"]) == 1
    assert "citation key missing" in capsys.readouterr().out
