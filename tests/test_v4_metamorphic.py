"""V4 relation applicability and independence from reference solves."""

from __future__ import annotations

from copy import deepcopy

import pytest

from conftest import ALL_SPECS, G2_CONFIG
from optval.checks import benchmark
from optval.experiment import load_family, spec_config, spec_pools
from optval.families import f1_cflp, f2_clsp
from optval.interface import InProcessExecutor, ModelCandidate, finalize
from optval.types import CheckStatus, SolverSettings, Tolerances
from optval.validators.v4_metamorphic import add_dominated_option, check_metamorphic, relabel


def _checks(family, candidate, data, settings=SolverSettings(polish_integers=True), unit_factor=1.0):
    ex = InProcessExecutor(candidate, settings)
    base = finalize(ex.run(data), family, data, Tolerances())
    return base, {c.relation: c for c in check_metamorphic(ex, family.spec_id, data, base, unit_factor=unit_factor)}


@pytest.mark.parametrize("sid", ALL_SPECS)
def test_v4_zero_false_alarms_on_registered_controls(sid):
    cfg = spec_config(G2_CONFIG, sid)
    bench = benchmark(G2_CONFIG, sid)
    family = load_family(cfg)
    # P7 includes zero costs, fractional data and capacity boundaries.
    data = next(i.data for i in spec_pools(G2_CONFIG, sid)["dev"] if i.profile == "P7")
    for candidate in (bench.reference, *bench.controls):
        _, checks = _checks(family, candidate.ref, data, cfg.solver, candidate.unit_factor)
        assert all(c.status in (CheckStatus.PASS, CheckStatus.SKIP) for c in checks.values()), (candidate, checks)
        assert checks["MR2_cost_scale"].witness["results"][0]["feasible"] is True
        assert checks["MR5_lp_bound"].status == CheckStatus.PASS


def test_relabel_preserves_directed_pairs_and_period_order():
    f1 = {"I": ["i1", "i2"], "J": ["j1", "j2"], "d": {"i1": 1, "i2": 2}, "u": {"j1": 1, "j2": 3},
          "f": {"j1": 2, "j2": 4}, "c": {"i1": {"j1": 0, "j2": 1}, "i2": {"j1": 2, "j2": 3}},
          "P": [["j1", "j2"]]}
    permuted = relabel(f1, f1=True)
    assert permuted["P"] == [["j2", "j1"]]
    assert permuted["d"]["i2"] == f1["d"]["i1"]
    assert permuted["c"]["i2"]["j1"] == f1["c"]["i1"]["j2"]
    assert relabel(permuted, f1=True) == f1
    assert add_dominated_option(f1, f1=True)["P"] == [["j1", "j2"], ["j3", "j2"]]

    f2 = next(i.data for i in spec_pools(G2_CONFIG, "F2-b")["dev"] if i.profile == "P6")
    permuted = relabel(f2, f1=False)
    mapping = dict(zip(f2["P"], reversed(f2["P"])))
    assert permuted["Q"] == [[mapping[p], mapping[r]] for p, r in f2["Q"]]
    assert permuted["T"] == f2["T"]
    assert relabel(permuted, f1=False) == f2


def test_zero_demand_uses_f2_initial_stock_and_minimum_lot_preconditions():
    family = f2_clsp.FAMILIES["F2-a"]
    data = {"P": ["p"], "T": ["t"], "d": {"p": {"t": 2}}, "C": {"t": 10},
            "L": {"p": 2}, "I0": {"p": 0}, "a": {"p": 1}, "h": {"p": 1}, "s": {"p": 6}}
    _, checks = _checks(family, f2_clsp.REF_A, data)
    assert checks["MR6_zero_demand"].status == CheckStatus.PASS
    assert checks["MR6_zero_demand"].transformed.objective == pytest.approx(0)

    data["I0"]["p"] = 1
    _, checks = _checks(family, f2_clsp.REF_A, data)
    assert checks["MR6_zero_demand"].status == CheckStatus.SKIP
    assert "initial stock" in checks["MR6_zero_demand"].detail
    data["h"]["p"] = 0
    _, checks = _checks(family, f2_clsp.REF_A, data)
    assert checks["MR6_zero_demand"].status == CheckStatus.PASS


def test_added_facility_can_improve_cost_and_f1_zero_demand_is_outside_schema():
    data = {"I": ["i"], "J": ["j1", "j2"], "d": {"i": 2}, "u": {"j1": 1, "j2": 2},
            "f": {"j1": 1, "j2": 100}, "c": {"i": {"j1": 0, "j2": 10}}}
    pristine = deepcopy(data)
    base, checks = _checks(f1_cflp.FAMILY, f1_cflp.REF_BASE, data)
    added = checks["MR7_dominated_option"]
    assert added.status == CheckStatus.PASS
    assert added.transformed.objective < base.record.objective
    assert checks["MR6_zero_demand"].status == CheckStatus.SKIP
    assert "strictly positive" in checks["MR6_zero_demand"].detail
    lp = checks["MR5_lp_bound"]
    assert lp.status == CheckStatus.PASS and lp.transformed.objective < base.record.objective
    assert data == pristine


def test_scaling_checks_a_decision_witness_even_when_optimal_values_scale():
    def builder(data):
        model = f1_cflp.build_model(data)
        first = data["f"]["j1"] < 2
        model.y["j1"].fix(int(first))
        model.y["j2"].fix(int(not first))
        return model

    # Equal fixed and shipment costs allow different tied optima in the correct model.
    data = {"I": ["i"], "J": ["j1", "j2"], "d": {"i": 2}, "u": {"j1": 2, "j2": 2},
            "f": {"j1": 1, "j2": 1}, "c": {"i": {"j1": 0, "j2": 0}}}
    _, correct = _checks(f1_cflp.FAMILY, f1_cflp.REF_BASE, data)
    assert correct["MR2_cost_scale"].status == CheckStatus.PASS
    base, checks = _checks(f1_cflp.FAMILY, ModelCandidate(builder, f1_cflp.decision_expressions), data)
    scale = checks["MR2_cost_scale"]
    assert scale.transformed.objective == pytest.approx(2.5 * base.record.objective)
    assert scale.status == CheckStatus.FLAG
    assert scale.witness["results"][0]["feasible"] is False
