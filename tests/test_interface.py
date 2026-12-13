"""Candidate contract and sandboxed execution (D-003 item 1, D-005 CONTRACT_FAIL)."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from optval.config import SandboxConfig
from optval.families.f1_cflp import FAMILY
from optval.interface import InProcessExecutor, SandboxExecutor, finalize
from optval.types import Outcome

CANDS = Path(__file__).parent / "fixtures" / "candidates"


def _run_inprocess(cfg, ref, data):
    return finalize(InProcessExecutor(ref, cfg.solver).run(data), FAMILY, data, cfg.tolerances)


def test_sandbox_matches_inprocess(cfg, pools):
    inst = pools["dev"][2]
    a = _run_inprocess(cfg, "optval.mutants.f1_mutants:N1", inst.data)
    with SandboxExecutor("optval.mutants.f1_mutants:N1", cfg.solver, cfg.sandbox) as ex:
        b = finalize(ex.run(inst.data), FAMILY, inst.data, cfg.tolerances)
    assert a.record.status == b.record.status == Outcome.OPTIMAL
    assert a.record.recomputed_objective == pytest.approx(b.record.recomputed_objective, rel=1e-9)


@pytest.mark.parametrize("fixture,needle", [
    ("wrong_index.py", "open: index set mismatch"),
    ("missing_name.py", "decision names"),
    ("nonfinite.py", "not finite"),
])
def test_contract_violations_are_contract_fail(cfg, pools, fixture, needle):
    r = _run_inprocess(cfg, str(CANDS / fixture), pools["dev"][0].data)
    assert r.record.status == Outcome.CONTRACT_FAIL
    assert needle in r.record.detail
    assert r.decisions is None


def test_load_failure_is_contract_fail(cfg, pools):
    with SandboxExecutor(str(CANDS / "broken_syntax.py"), cfg.solver, cfg.sandbox) as ex:
        r = finalize(ex.run(pools["dev"][0].data), FAMILY, pools["dev"][0].data, cfg.tolerances)
    assert r.record.status == Outcome.CONTRACT_FAIL and "load failed" in r.record.detail


def test_sandbox_timeout_kills_and_recovers(cfg, pools):
    fast = dataclasses.replace(cfg.solver, time_limit_s=0.5)
    sb = SandboxConfig(build_timeout_s=0.5, grace_s=0.5, startup_timeout_s=60.0)
    data = pools["dev"][0].data
    with SandboxExecutor(str(CANDS / "sleepy.py"), fast, sb) as ex:
        r = finalize(ex.run(data), FAMILY, data, cfg.tolerances)
        assert r.record.status == Outcome.CONTRACT_FAIL and "sandbox limit" in r.record.detail
        assert ex.restarts == 1
        assert r.record.wall_time_s < 10  # killed, not waited for the 60 s sleep


def test_candidate_does_not_mutate_shared_data(cfg, pools):
    inst = pools["dev"][3]
    before = dict(inst.data["d"])
    _run_inprocess(cfg, "optval.mutants.f1_mutants:D2", inst.data)
    assert inst.data["d"] == before
