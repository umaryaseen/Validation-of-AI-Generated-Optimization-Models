"""Formatting and tie detection of scripts/export_thesis_artifacts.py (matplotlib is needed only to import it)."""

import importlib.util
import sys
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")

REPO = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("export_thesis_artifacts", REPO / "scripts" / "export_thesis_artifacts.py")
assert _SPEC is not None and _SPEC.loader is not None
exporter = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = exporter  # dataclasses resolve their module while the class body runs
_SPEC.loader.exec_module(exporter)
Count = exporter.Count


def test_pct_never_prints_an_incomplete_share_as_0_or_100():
    assert exporter.pct(Count(423, 424)) == "99.8"
    assert exporter.pct(Count(1, 424)) == "0.2"
    assert exporter.pct(Count(419, 424)) == "99"
    assert exporter.pct(Count(0, 424)) == "0"
    assert exporter.pct(Count(424, 424)) == "100"
    assert exporter.pct(Count(0, 0)) == "--"


def test_total_rows_carry_one_decimal_except_exact_ends():
    assert exporter.share(Count(419, 424)) == "98.8"
    assert exporter.share(Count(340, 424)) == "80.2"
    assert exporter.share(Count(106, 106)) == "100"
    assert exporter.share(Count(0, 48)) == "0"


def test_wilson_bounds_drop_the_decimal_only_at_0_and_100():
    assert exporter._bound(0.0) == "0"
    assert exporter._bound(1.0) == "100"
    assert exporter._bound(0.676) == "67.6"


def test_matrix_headers_split_validator_and_budget():
    assert exporter._split_name("V2+XSW@5") == ("V2+XSW", "@5")
    assert exporter._split_name("V4@T@25") == ("V4", "@T@25")
    assert exporter._split_name("V6") == ("V6", "")


def test_ties_merge_consecutive_budgets_and_split_at_gaps():
    values = {
        "A": {1: Count(1, 4), 5: Count(2, 4), 10: Count(3, 4), 25: Count(4, 4)},
        "B": {1: Count(1, 4), 5: Count(2, 4), 10: Count(2, 4), 25: Count(4, 4)},
        "C": {1: Count(0, 4), 5: Count(0, 4), 10: Count(0, 4), 25: Count(0, 4)},
    }
    series = [(name, exporter.BUDGETS, (lambda n, v=v: v[n]), {}) for name, v in values.items()]
    ties = exporter._ties(series)
    assert [(names, xs) for names, xs, _ in ties] == [(("A", "B"), [0, 1]), (("A", "B"), [3])]


def test_ties_compare_exact_fractions_not_rounded_rates():
    series = [("A", (1,), lambda n: Count(1, 3), {}), ("B", (1,), lambda n: Count(2, 6), {}),
              ("C", (1,), lambda n: Count(333, 1000), {})]
    assert [names for names, _, _ in exporter._ties(series)] == [("A", "B")]


def test_notes_are_set_below_the_tabular_at_text_width():
    lines = exporter.note("Long note.")
    assert lines[-1] == "\\begin{minipage}{\\linewidth}\\raggedright Long note.\\end{minipage}"


@pytest.mark.slow
def test_export_is_byte_identical_across_runs(tmp_path):
    first = exporter.export(REPO / "results", tmp_path / "a")
    second = exporter.export(REPO / "results", tmp_path / "b")
    assert [p.relative_to(tmp_path / "a") for p in first] == [p.relative_to(tmp_path / "b") for p in second]
    for a, b in zip(first, second, strict=True):
        assert a.read_bytes() == b.read_bytes(), a.name
