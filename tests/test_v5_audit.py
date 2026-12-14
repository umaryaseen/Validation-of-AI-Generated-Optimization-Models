"""V5 audits concrete decisions and uses the G2 solve and objective-unit metadata."""

from __future__ import annotations

import pytest

from conftest import ALL_SPECS, G2_CONFIG, ROOT
from optval.checks import benchmark
from optval.config import load_multi_config
from optval.experiment import load_family, make_suites, spec_config, spec_pools
from optval.families import f1_cflp, f2_clsp
from optval.interface import InProcessExecutor, finalize
from optval.ref_free_experiment import suite_status
from optval.types import CheckStatus
from optval.validators.v5_audit import audit_solution, check_audit


@pytest.mark.parametrize("sid", ALL_SPECS)
def test_v5_zero_false_alarms_on_registered_controls(sid):
    cfg = spec_config(G2_CONFIG, sid)
    bench = benchmark(G2_CONFIG, sid)
    family = load_family(cfg)
    assert cfg.solver.polish_integers
    data = next(i.data for i in spec_pools(G2_CONFIG, sid)["dev"] if i.profile == "P7")
    for candidate in (bench.reference, *bench.controls):
        solved = finalize(InProcessExecutor(candidate.ref, cfg.solver).run(data), family, data, cfg.tolerances)
        result = check_audit(family, data, solved, cfg.tolerances, unit_factor=candidate.unit_factor)
        assert result.status == CheckStatus.PASS, (candidate, result)


@pytest.fixture
def facility_plan():
    data = {"I": ["i"], "J": ["a", "b"], "d": {"i": 3}, "u": {"a": 4, "b": 4},
            "f": {"a": 1, "b": 2}, "c": {"i": {"a": 1, "b": 2}}}
    decisions = {"open": {"a": 1.0, "b": 0.0}, "ship": {("i", "a"): 3.0, ("i", "b"): 0.0}}
    return data, decisions


def _components(family, data, decisions):
    audit = audit_solution(family, data, decisions, family.recompute_cost(data, decisions))
    return {issue.component for issue in audit.issues}


@pytest.mark.parametrize("component", ["domain", "integrality", "demand", "capacity", "open_link"])
def test_f1_base_checks_requirements(facility_plan, component):
    data, dec = facility_plan
    if component == "domain":
        dec["ship"]["i", "b"] = -0.5
    elif component == "integrality":
        dec["open"]["a"] = 0.4
    elif component == "demand":
        dec["ship"]["i", "a"] = 2.0
    elif component == "capacity":
        data["u"]["a"] = 2
    else:
        dec["open"]["a"] = 0.0
    assert component in _components(f1_cflp.FAMILY, data, dec)


def test_f1_side_constraints(facility_plan):
    data, dec = facility_plan
    data["P"] = [["a", "b"]]
    assert _components(f1_cflp.FAMILIES["F1-a"], data, dec) == {"implication"}

    data["K"], data["m"] = 1, {"a": 0, "b": 1}
    dec["open"]["b"] = 1
    assert _components(f1_cflp.FAMILIES["F1-b"], data, dec) == {"cardinality", "min_shipment"}

    dec = {"open": {"a": 1, "b": 0}, "assign": {("i", "a"): 1, ("i", "b"): 1}}
    assert _components(f1_cflp.FAMILIES["F1-c"], data, dec) == {"assignment", "service_link"}


@pytest.fixture
def production_plan():
    data = {"P": ["p", "r"], "T": ["t2", "t1"],
            "d": {"p": {"t2": 1, "t1": 2}, "r": {"t2": 1, "t1": 0}},
            "I0": {"p": 1, "r": 0}, "h": {"p": 3, "r": 4}, "s": {"p": 5, "r": 6},
            "a": {"p": 1, "r": 2}, "C": {"t2": 4, "t1": 4}}
    decisions = {
        "prod": {("p", "t2"): 0.0, ("p", "t1"): 2.0, ("r", "t2"): 1.0, ("r", "t1"): 0.0},
        "setup": {("p", "t2"): 0.0, ("p", "t1"): 1.0, ("r", "t2"): 1.0, ("r", "t1"): 0.0},
        "inv": {("p", "t2"): 0.0, ("p", "t1"): 0.0, ("r", "t2"): 0.0, ("r", "t1"): 0.0},
    }
    return data, decisions


@pytest.mark.parametrize("component", ["balance", "capacity", "setup_link"])
def test_f2_balance_capacity_and_setup_link(production_plan, component):
    data, dec = production_plan
    family = f2_clsp.FAMILY
    assert _components(family, data, dec) == set()
    if component == "balance":
        data["I0"]["p"] += 1
    elif component == "capacity":
        data["C"]["t2"] = 1
    else:
        dec["setup"]["r", "t2"] = 0.0
    assert _components(family, data, dec) == {component}


def test_f2_side_constraints(production_plan):
    data, dec = production_plan
    data["L"] = {"p": 3, "r": 0}
    assert _components(f2_clsp.FAMILIES["F2-a"], data, dec) == {"min_lot"}
    data["Q"], data["S"] = [["p", "r"]], 1
    dec["setup"]["p", "t2"] = 1.0
    assert _components(f2_clsp.FAMILIES["F2-b"], data, dec) == {"incompatibility"}
    assert _components(f2_clsp.FAMILIES["F2-c"], data, dec) == {"max_setups"}


def test_v5_accepts_binary_and_nonnegative_values_within_tolerance(facility_plan):
    data, decisions = facility_plan
    decisions["open"].update(a=1 - 5e-7, b=5e-7)
    decisions["ship"]["i", "b"] = -5e-7
    assert _components(f1_cflp.FAMILY, data, decisions) == set()
    decisions["open"]["a"] = 1 + 2e-6
    assert _components(f1_cflp.FAMILY, data, decisions) == {"integrality"}


@pytest.mark.parametrize(("candidate_id", "component"), [
    ("E1", "objective"), ("E2", "objective"), ("E3", "objective_sense"),
])
def test_g2_objective_mutants_are_detected(candidate_id, component):
    sid = "F1-base"
    cfg = spec_config(G2_CONFIG, sid)
    candidate = next(c for c in benchmark(G2_CONFIG, sid).mutants if c.candidate_id == candidate_id)
    data = spec_pools(G2_CONFIG, sid)["dev"][0].data
    family = load_family(cfg)
    solved = finalize(InProcessExecutor(candidate.ref, cfg.solver).run(data), family, data, cfg.tolerances)
    audited = check_audit(family, data, solved)
    assert component in {issue.component for issue in audited.issues}
    if candidate_id == "E3":
        assert solved.record.objective == pytest.approx(audited.recomputed_cost)
        assert {issue.component for issue in audited.issues} == {"objective_sense"}


def test_ref_free_config_reuses_rotating_g2_eval_suites():
    config = load_multi_config(ROOT / "configs" / "f1_f2_ref_free.yaml")
    assert tuple(config.specs) == ALL_SPECS
    for sid, spec in config.specs.items():
        assert spec.eval == spec_config(G2_CONFIG, sid).eval
        assert spec.eval.budgets == (1, 5, 10, 25)
        assert spec.solver.polish_integers and config.sandbox
    spec = config.specs["F2-b"]
    suites = make_suites(spec, spec_pools(G2_CONFIG, "F2-b")["eval"])
    assert [s.targeted[0].profile for s in suites] == list(spec.eval.targeted_profiles[:spec.eval.replicates])
    assert all([i.profile for i in s.random] == ["R"] * 25 for s in suites)


def test_unresolved_suites_do_not_count_as_passes():
    assert suite_status(["pass", "unresolved", "skip"]) == "unresolved"
    assert suite_status(["pass", "unresolved", "flag"]) == "flag"
