"""G2 generators: every F1/F2 specification and profile is valid by construction, deterministic, separated by
specification code, quick to solve, and has its documented profile property."""

from __future__ import annotations

import pyomo.environ as pyo
import pytest

from conftest import F1_SPECS, F2_SPECS
from optval.families import f1_cflp, f2_clsp
from optval.generators import f1_gen, f2_gen
from optval.pools import instance_hash
from optval.solver import solve_model
from optval.types import Outcome, SolverSettings

GEN = {**{s: (f1_gen, f1_cflp) for s in F1_SPECS}, **{s: (f2_gen, f2_clsp) for s in F2_SPECS}}
CASES = [(s, p) for s in F1_SPECS for p in f1_gen.PROFILES] + [(s, p) for s in F2_SPECS for p in f2_gen.PROFILES]


@pytest.mark.parametrize("spec_id,profile", CASES)
def test_valid_by_construction(spec_id, profile):
    gen, fam = GEN[spec_id]
    validate = fam.FAMILIES[spec_id].validate_data
    for seed in range(40):
        validate(gen.generate(profile, seed, spec_id=spec_id))  # schema + feasibility certificate


@pytest.mark.parametrize("spec_id,profile", CASES)
def test_deterministic_and_spec_separated(spec_id, profile):
    gen, _ = GEN[spec_id]
    h = instance_hash(gen.generate(profile, 7, spec_id=spec_id))
    assert h == instance_hash(gen.generate(profile, 7, spec_id=spec_id))
    assert h != instance_hash(gen.generate(profile, 8, spec_id=spec_id))
    others = [s for s in (F1_SPECS if spec_id in F1_SPECS else F2_SPECS) if s != spec_id]
    assert all(instance_hash(gen.generate(profile, 7, spec_id=o)) != h for o in others)


@pytest.mark.parametrize("spec_id", F1_SPECS + F2_SPECS)
def test_reference_optimal_under_one_second(spec_id):
    gen, fam = GEN[spec_id]
    family = fam.FAMILIES[spec_id]
    for profile in gen.PROFILES:
        for seed in range(3):
            m = family.build_model(gen.generate(profile, 500 + seed, spec_id=spec_id))
            rec, loaded = solve_model(m, SolverSettings())
            assert rec.status == Outcome.OPTIMAL and loaded, (profile, seed, rec.detail)
            assert rec.cpu_time_s < 1.0, (profile, seed, rec.cpu_time_s)


# -- documented profile properties --------------------------------------------------------------------------------


def _f2(profile, spec_id="F2-base", n=30):
    return [f2_gen.generate(profile, s, spec_id=spec_id) for s in range(n)]


def test_f2_P5_nonzero_initial_inventory_for_every_item():
    assert all(all(v > 0 for v in d["I0"].values()) for d in _f2("P5"))


def test_f2_P7_zero_demand_periods_for_every_item():
    for d in _f2("P7"):
        assert all(any(v == 0 for v in d["d"][p].values()) for p in d["P"])


def test_f2_nominal_integer_multiples_of_five():
    for d in _f2("nominal"):
        assert all(v % 5 == 0 for p in d["P"] for v in d["d"][p].values())


def test_f2c_P6_setup_limit_binding_or_not():
    ds = _f2("P6", "F2-c", 40)
    kinds = {"binding" if d["S"] == 1 else "loose" for d in ds}
    assert all(d["S"] in (1, len(d["P"])) for d in ds) and kinds == {"binding", "loose"}


def test_f1b_P6_cardinality_binding_or_not():
    ds = [f1_gen.generate("P6", s, spec_id="F1-b") for s in range(40)]
    loose = [d for d in ds if d["K"] == len(d["J"])]
    assert 0 < len(loose) < len(ds)


def test_f1_P7_small_fractional_demands():
    ds = [f1_gen.generate("P7", s) for s in range(30)]
    assert sum(any(0 < v < 0.5 and v != int(v) for v in d["d"].values()) for d in ds) >= 20


def test_f1_P5_not_applicable_and_P6_only_for_a_b():
    assert "P5" not in f1_gen.PROFILES
    assert "P6" in f1_gen.APPLICABLE_TARGETED["F1-a"] and "P6" in f1_gen.APPLICABLE_TARGETED["F1-b"]
    assert "P6" not in f1_gen.APPLICABLE_TARGETED["F1-base"] and "P6" not in f1_gen.APPLICABLE_TARGETED["F1-c"]
    assert "P6" not in f2_gen.APPLICABLE_TARGETED["F2-base"] and "P6" not in f2_gen.APPLICABLE_TARGETED["F2-a"]
