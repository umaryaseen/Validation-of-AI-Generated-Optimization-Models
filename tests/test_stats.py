from experiments.run_stats import exact_binomial_two_sided, holm_adjust, mcnemar, wilson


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
