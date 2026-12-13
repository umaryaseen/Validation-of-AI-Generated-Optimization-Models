"""Generators: feasibility by construction, determinism and profile properties (property-based)."""

from __future__ import annotations

from statistics import fmean

import pytest
from hypothesis import HealthCheck, given, settings

from optval.families.f1_cflp import validate_data
from optval.generators.f1_gen import NOMINAL_RATIO, P2_RATIO, PROFILES, Sizes, generate, instance_strategy
from optval.pools import instance_hash

SIZES = Sizes()
HSET = settings(max_examples=60, deadline=None, suppress_health_check=[HealthCheck.too_slow])


def _ratio(d):
    return sum(d["u"].values()) / sum(d["d"].values())


def _feasible_and_sized(d):
    validate_data(d)  # schema, signs, sum(u) >= sum(d)
    assert SIZES.facilities[0] <= len(d["J"]) <= SIZES.facilities[1]
    assert SIZES.customers[0] <= len(d["I"]) <= SIZES.customers[1]
    assert _ratio(d) >= 1.0


@HSET
@given(instance_strategy("R"))
def test_R_feasible(d):
    _feasible_and_sized(d)


@HSET
@given(instance_strategy("P1"))
def test_P1_feasible_and_asymmetric(d):
    _feasible_and_sized(d)
    assert len(d["I"]) != len(d["J"])


@HSET
@given(instance_strategy("P2"))
def test_P2_feasible_and_tight(d):
    _feasible_and_sized(d)
    lo, hi = P2_RATIO
    assert lo <= _ratio(d) <= hi


@HSET
@given(instance_strategy("P3"))
def test_P3_feasible_high_fixed_slack(d):
    _feasible_and_sized(d)
    assert _ratio(d) >= 2.0 - 1e-9
    mean_c = fmean(v for row in d["c"].values() for v in row.values())
    share_cost = mean_c * sum(d["d"].values()) / len(d["J"])
    assert fmean(d["f"].values()) >= 3 * share_cost  # fixed cost dominates shipping a facility's share


@HSET
@given(instance_strategy("P4"))
def test_P4_feasible_concentrated(d):
    _feasible_and_sized(d)
    dem = sorted(d["d"].values())
    # One dominant customer: share >= 40% before rounding. Rounding moves each demand by at most 0.5, so with tiny
    # integer demands the rounded share can drop below 40% (min 37.8% over 50,001 seeds, e.g. seed 175703:
    # 1, 2, 2, 3, 5). The rounding-aware bound below holds on all of them.
    assert dem[-1] + 0.5 >= 0.4 * (sum(dem) - 0.5 * len(dem))
    assert dem[-1] > fmean(dem)


@HSET
@given(instance_strategy("nominal"))
def test_nominal_is_round_and_moderately_slack(d):
    """V1's benchmark-like profile: integer data, demands in multiples of 5, capacities in multiples of 10,
    total slack 1.3-1.6x, fixed costs in multiples of 10."""
    _feasible_and_sized(d)
    lo, hi = NOMINAL_RATIO
    assert lo <= _ratio(d) <= hi
    assert all(v == int(v) and v % 5 == 0 and 10 <= v <= 100 for v in d["d"].values())
    assert all(v == int(v) and v % 10 == 0 for v in d["u"].values())
    assert all(v == int(v) and v % 10 == 0 and v >= 10 for v in d["f"].values())
    assert all(v == int(v) and v >= 1 for row in d["c"].values() for v in row.values())


def test_nominal_differs_from_R():
    """R stays strengthened (fractional values, wide ratio range); nominal does not."""
    nom = [generate("nominal", s) for s in range(100)]
    assert all(v == int(v) for d in nom for v in d["d"].values())
    assert max(_ratio(d) for d in nom) <= NOMINAL_RATIO[1] and min(_ratio(d) for d in nom) >= NOMINAL_RATIO[0]


def test_R_is_broad_not_round_numbers():
    """RT-1: R mixes integer and fractional data and spans tight to slack capacity."""
    insts = [generate("R", s) for s in range(300)]
    ratios = [_ratio(d) for d in insts]
    assert min(ratios) < 1.2 and max(ratios) > 3.0
    vals = [v for d in insts for v in d["d"].values()]
    frac = sum(1 for v in vals if v != int(v)) / len(vals)
    assert 0.2 < frac < 0.95
    totals = [sum(d["d"].values()) for d in insts]
    assert max(totals) / min(totals) > 50  # magnitudes over more than one decade


@pytest.mark.parametrize("profile", PROFILES)
def test_deterministic(profile):
    assert instance_hash(generate(profile, 123)) == instance_hash(generate(profile, 123))
    assert instance_hash(generate(profile, 123)) != instance_hash(generate(profile, 124))
