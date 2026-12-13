"""Ground truth on the oracle pool: 0 false alarms on correct models, every mutant separated (D-003, D-004)."""

from __future__ import annotations

import pytest
import yaml

from optval.mutants import f1_mutants
from optval.types import CandidateSpec
from optval.validators.core import oracle_check, v0, v1, v2


def _spec(bench, cid):
    for s in [bench.reference, *bench.mutants, *bench.controls, *bench.guards]:
        if s.candidate_id == cid:
            return s
    raise KeyError(cid)


def test_benchmark_registry_matches_yaml(cfg, bench):
    """G1 slice view of the multi-spec catalogue: ``load_benchmark`` defaults to F1-base."""
    raw = next(e for e in yaml.safe_load(cfg.mutants_file.read_text())["specs"] if e["spec_id"] == "F1-base")
    assert [m["id"] for m in raw["mutants"]] == list(f1_mutants.MUTANTS["F1-base"])
    assert [c["id"] for c in raw["controls"]] == list(f1_mutants.CONTROLS["F1-base"])
    assert bench.spec_id == "F1-base" and len(bench.mutants) == 16
    assert {m.error_class for m in bench.mutants} == {"A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3", "D2",
                                                      "D3", "E1", "E2", "E3"}
    assert {c.error_class for c in bench.controls} == {"N1", "N2", "N4", "N5"}


@pytest.mark.parametrize("cid", ["REF", "N1", "N2", "N4", "N5"])
def test_zero_false_alarms_on_oracle_pool(harness, pools, bench, cid):
    verdict, comps = oracle_check(harness, _spec(bench, cid), pools["oracle"])
    assert verdict.n_instances == len(pools["oracle"]) >= 200
    assert verdict.n_separating == 0, [c.alerts for c in comps if c.decision_error][:3]
    assert verdict.n_contract_fail == 0 and verdict.n_unresolved == 0
    assert verdict.label == "equivalent_on_pool"


@pytest.mark.parametrize("cid", list(f1_mutants.MUTANTS["F1-base"]))
def test_every_mutant_separated_by_oracle_pool(harness, pools, bench, cid):
    verdict, _ = oracle_check(harness, _spec(bench, cid), pools["oracle"], stop_at_first=True)
    assert verdict.separated, f"{cid} is equivalent on the oracle pool"


def test_b2_link_is_not_equivalent_but_cap_only_variant_is(harness, pools, bench):
    """D-004 rule 5: removing y_j from (cap) alone is equivalent because (lnk) still links x to y; the B2 mutant must
    remove the whole coupling ((cap) y-term AND (lnk))."""
    b2, _ = oracle_check(harness, _spec(bench, "B2_link"), pools["oracle"])
    assert b2.label == "faulty"
    assert b2.n_separating > len(pools["oracle"]) // 2
    guard, _ = oracle_check(harness, _spec(bench, "B2_cap_only"), pools["oracle"])
    assert guard.label == "equivalent_on_pool" and guard.n_separating == 0


def test_validators_on_a_known_mutant(harness, cfg, pools, bench):
    """Smoke test of V0-V2 plumbing on eval instances: E1 (fixed cost dropped) passes V0, and is flagged by V2."""
    from optval.experiment import make_suites

    suite = make_suites(cfg, pools["eval"])[0]
    rs = suite.random
    spec = _spec(bench, "E1")
    assert not v0(harness, spec, rs[:5]).flagged  # E1 solves to optimality: V0 cannot see it
    r2 = v2(harness, spec, rs, 25)
    assert r2.flagged and r2.candidate_solves == 25 and r2.reference_solves == 25
    ref = v1(harness, _spec(bench, "REF"), suite.nominal)
    assert not ref.flagged and ref.instance_ids == [suite.nominal.instance_id]


def test_objective_error_caught_even_when_decisions_coincide(harness, cfg, pools, bench):
    """E1 drops the fixed cost from the objective. Its own objective differs from the reference whenever an open
    facility has f_j > 0, even on instances where its optimal decisions (and so the recomputed cost) are the same."""
    from optval.experiment import make_suites

    spec = _spec(bench, "E1")
    for suite in make_suites(cfg, pools["eval"]):
        assert v1(harness, spec, suite.nominal).flagged
    verdict, comps = oracle_check(harness, spec, pools["oracle"])
    same_cost = [c for c in comps if c.value_match]
    assert same_cost, "expected some instances where E1's decisions are optimal for the reference too"
    assert all(c.objective_match is False and c.decision_error for c in same_cost)
    assert verdict.reasons["objective"] == verdict.n_instances == verdict.n_separating


def test_injection_rejects_fractional_binaries(harness, pools):
    """Injection: binary reference decisions must be within 1e-6 of {0, 1}, independent of HiGHS's tolerance."""
    inst = pools["oracle"][0]
    ref = harness.reference(inst)
    dec = {k: dict(v) for k, v in ref.decisions.items()}
    assert harness.inject(inst, dec).feasible is True
    j_open = next(j for j, v in dec["open"].items() if v > 0.5)
    for bad, expect in ((1 - 1e-4, False), (0.5, False), (1 - 1e-8, True), (1 + 1e-8, True), (2.0, False)):
        dec["open"][j_open] = bad
        inj = harness.inject(inst, dec)
        if expect:
            assert not inj.integrality_violations
        else:
            assert inj.feasible is False and inj.integrality_violations and inj.record is None, bad


def test_contract_fail_counts_separately(harness, pools):
    from pathlib import Path

    bad = CandidateSpec("bad", "llm", str(Path(__file__).parent / "fixtures" / "candidates" / "missing_name.py"))
    verdict, _ = oracle_check(harness, bad, pools["oracle"][:3])
    assert verdict.label == "contract_fail" and verdict.n_contract_fail == 3 and verdict.n_separating == 0
