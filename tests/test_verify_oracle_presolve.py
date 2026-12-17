"""Unit tests for the verdict logic of ``scripts/verify_oracle_presolve.py`` (no solver, no archive)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(_SCRIPTS))
_SPEC = importlib.util.spec_from_file_location("verify_oracle_presolve", _SCRIPTS / "verify_oracle_presolve.py")
assert _SPEC is not None and _SPEC.loader is not None
check = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = check
_SPEC.loader.exec_module(check)


def _verdict(**overrides: object) -> str:
    args: dict[str, object] = dict(separated=True, unresolved=False, reasons=["value"], reference_verified=True,
                                   cheaper_verified_point=False, certificates=["requirement_violation"],
                                   hashes_ok=True)
    args.update(overrides)
    return check.classify(**args)


def test_certified_separation() -> None:
    assert _verdict() == "python_certified"


def test_status_separation_without_certificate() -> None:
    assert _verdict(reasons=["status"], certificates=[]) == "solver_status"


def test_value_separation_without_certificate_needs_review() -> None:
    assert _verdict(certificates=[]) == "needs_review"


@pytest.mark.parametrize("override", [{"reference_verified": False}, {"cheaper_verified_point": True},
                                      {"hashes_ok": False}])
def test_contradictions_need_review(override: dict[str, object]) -> None:
    assert _verdict(**override) == "needs_review"


def test_lost_separation() -> None:
    assert _verdict(separated=False, reasons=[], certificates=[]) == "not_reproduced"
    assert _verdict(separated=False, unresolved=True, reasons=[], certificates=[]) == "unresolved"
    assert _verdict(separated=False, reasons=[]) == "needs_review"  # a certificate without a separation


def test_violation_text_prefers_rows_then_integrality() -> None:
    row = {"max_row_violation": 2.5, "worst_row": "cap[j1]", "max_integrality_gap": 0.5, "max_bound_violation": 0.0}
    assert "row `cap[j1]`" in check.violation_text(row)
    noise = {"max_row_violation": 3.6e-15, "worst_row": "cap[j2]", "max_integrality_gap": 0.47,
             "max_bound_violation": 0.0}
    assert "integrality" in check.violation_text(noise)


def test_comparison_summary_reasons() -> None:
    record = {
        "alerts": [{"alert_type": "decision_error", "detail": "value: recomputed cost 2 vs reference 1"},
                   {"alert_type": "decision_error", "detail": "objective: candidate objective 2 vs reference 1"},
                   {"alert_type": "unresolved", "detail": "unresolved: injection TIMEOUT"}],
        "candidate": {"status": "OPTIMAL", "objective": 2.0, "recomputed_objective": 2.0},
        "reference": {"status": "OPTIMAL", "objective": 1.0},
    }
    summary = check.comparison_summary(record)
    assert summary["reasons"] == ["objective", "value"]
    assert summary["candidate_status"] == "OPTIMAL" and summary["reference_objective"] == 1.0
