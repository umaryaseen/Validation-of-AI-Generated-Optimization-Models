import pytest

from experiments.run_stats import (
    classify_v0,
    exact_binomial_two_sided,
    frontier_membership,
    holm_adjust,
    mcnemar,
    sign_flip_p,
    spec_effects,
    wilson,
)
from optval.report_mutants import CONTROL_CLASSES


def test_exact_mcnemar_known_reference_values():
    result = mcnemar([True, True, False, False], [False, False, True, False])
    assert result["b"] == 2
    assert result["c"] == 1
    assert result["discordant_pairs"] == 3
    assert result["exact_p"] == 1.0


def test_exact_binomial_probability():
    assert exact_binomial_two_sided(0, 4) == 0.125
    assert exact_binomial_two_sided(2, 4) == 1.0


def test_holm_step_down_adjustment():
    assert holm_adjust([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]


def test_wilson_interval_for_zero_of_four():
    low, high = wilson(0, 4)
    assert low == 0
    assert abs(high - 0.489890836) < 1e-8


# --- specification-level sensitivity (OR-16) -------------------------------------------------------------------------


def test_sign_flip_counts_only_the_extreme_assignments():
    # Rows 2 and 3 of the Holm family: all non-zero specifications point the same way; a zero unit doubles the count.
    assert sign_flip_p([2, 1, 1, 2, 2, 1, 2, 0]) == (4, 256)
    assert sign_flip_p([3, 2, 2, 1, 3, 1, 1, 2]) == (2, 256)
    assert holm_adjust([1.0, 4 / 256, 2 / 256, 1.0, 1.0])[1:3] == [0.0625, 0.0390625]


def test_sign_flip_is_two_sided_and_saturates_without_signal():
    assert sign_flip_p([3, 1]) == (2, 4)  # |4| is reached by ++ and --
    assert sign_flip_p([2, -1]) == (4, 4)  # every assignment reaches |1|
    assert sign_flip_p([0] * 8) == (256, 256)
    assert sign_flip_p([0, 0, 1, 0, 0, 0, 0, 0]) == (256, 256)


def test_spec_effects_counts_discordant_pairs_per_specification():
    pairs = [
        (("F1-base", "M1"), True, False),
        (("F1-base", "M2"), False, True),
        (("F1-base", "M3"), True, True),
        (("F2-c", "M4"), True, False),
    ]
    effects = spec_effects(pairs)
    assert effects["F1-base"] == {"b": 1, "c": 1, "pairs": 3, "net": 0}
    assert effects["F2-c"] == {"b": 1, "c": 0, "pairs": 1, "net": 1}
    assert effects["F1-a"] == {"b": 0, "c": 0, "pairs": 0, "net": 0}


# --- cost-recall frontier (OR-18, OR-19) -----------------------------------------------------------------------------


def _row(config, calls, seconds, recall, *, n=10, cohort="mutants", n3_region_only=0):
    controls = {key: {"k": 0, "n": 1, "rate": 0.0, "unresolved": 0} for key in CONTROL_CLASSES}
    controls["N3"]["region_only"] = n3_region_only
    costs = {"draft_calls": calls, "draft_seconds": seconds, "warm_calls": calls, "warm_compute_s": seconds,
             "cold_calls": calls + 10, "cold_compute_s": seconds + 1.0}
    return {"config": config, "cohort": cohort, "n": n, "eligible_n": 10, "recall": recall, "cost_usd": 0.0,
            "costs": costs, "per_control_false_alarm_rates": controls}


def test_frontier_membership_handles_dominance_ties_and_unranked_rows():
    rows = [
        _row("cheap", 100, 10.0, 0.90),
        _row("better", 200, 20.0, 1.00),
        _row("dominated", 300, 30.0, 0.90),
        _row("tie", 100, 10.0, 0.90),  # identical objectives do not dominate each other
        _row("faster", 400, 5.0, 0.90),  # more calls but less compute: kept on the time axis
        _row("partial", 50, 1.0, 0.95, n=9),  # incomplete coverage: not ranked
        _row("other cohort", 1, 0.1, 1.0, cohort="LLM"),  # never compared with the mutant rows
    ]
    assert frontier_membership(rows, "warm") == [True, True, False, True, True, None, True]


def test_cold_cache_convention_can_add_a_reference_free_row():
    no_reference = _row("V0", 100, 10.0, 0.2)
    no_reference["costs"].update(cold_calls=100, cold_compute_s=10.0)
    with_reference = _row("V2", 100, 10.0, 0.9)  # the cold convention charges its reference-cache builds
    assert frontier_membership([no_reference, with_reference], "warm") == [False, True]
    assert frontier_membership([no_reference, with_reference], "cold") == [True, True]


def test_region_only_alerts_are_an_objective_only_in_their_variant():
    rows = [_row("probe", 100, 10.0, 1.0, n3_region_only=1), _row("plain", 100, 10.0, 1.0)]
    assert frontier_membership(rows, "warm") == [True, True]
    assert frontier_membership(rows, "warm+r.o.") == [False, True]


# --- V0 failure hierarchy (OR-14) ------------------------------------------------------------------------------------


def _import_fail(detail):
    return {"v0_status": "sandbox_import_fail", "v0": {"record": {"detail": detail}}}


@pytest.mark.parametrize(
    ("candidate", "expected"),
    [
        ({"v0_status": "pass"}, "optimal"),
        ({"v0_status": "infeasible"}, "proven_infeasible"),
        ({"v0_status": "runtime_error"}, "contract_fail:runtime"),
        (_import_fail("source check rejected import of 'os'"), "contract_fail:prohibited_import"),
        (_import_fail("ImportError: cannot import name 'value' from 'pyomo.environ'"),
         "contract_fail:missing_imported_name"),
        (_import_fail("module not found"), "contract_fail:import_other"),
        ({"v0_status": "timeout"}, "other:timeout"),
    ],
)
def test_classify_v0_follows_the_contract_hierarchy(candidate, expected):
    assert classify_v0(candidate) == expected
