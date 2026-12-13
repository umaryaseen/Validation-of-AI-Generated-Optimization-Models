"""Pool separation (D-003) and suite construction (D-005 rotated starting profile)."""

from __future__ import annotations

import dataclasses

import pytest

from optval.pools import check_disjoint, nominal_instance, r_suite, rotation, targeted_suite


def test_pool_sizes(cfg, pools):
    assert len(pools["oracle"]) >= 200
    need_r = cfg.eval.replicates * cfg.eval.max_budget
    assert sum(1 for i in pools["eval"] if i.profile == "R") == need_r
    assert sum(1 for i in pools["eval"] if i.profile == "nominal") == cfg.eval.replicates
    assert {"R", "P1", "P2", "P3", "P4", "nominal"} <= {i.profile for i in pools["oracle"]}


def test_nominal_instances_are_disjoint_from_r_and_targeted_suites(cfg, pools):
    """V1's nominal instances never coincide with V2/V3 instances, and differ per replicate."""
    noms = [nominal_instance(pools["eval"], r) for r in range(cfg.eval.replicates)]
    assert len({i.hash for i in noms}) == cfg.eval.replicates
    others = {i.hash for i in pools["eval"] if i.profile != "nominal"}
    assert not ({i.hash for i in noms} & others)
    assert all(i.profile == "nominal" and i.pool == "eval" for i in noms)


def test_pools_disjoint_by_hash_and_seed(pools):
    check_disjoint(pools)  # raises on any shared hash or seed
    hashes = [i.hash for insts in pools.values() for i in insts]
    assert len(hashes) == len(set(hashes))
    names = list(pools)
    for a in names:
        for b in names:
            if a < b:
                assert not ({i.hash for i in pools[a]} & {i.hash for i in pools[b]}), (a, b)


def test_disjointness_check_detects_collision(pools):
    leaked = dataclasses.replace(pools["oracle"][0], pool="eval", instance_id="leak", seed=-1)
    with pytest.raises(AssertionError):
        check_disjoint({"oracle": pools["oracle"], "eval": [leaked]})


def test_targeted_suite_rotates_start_profile(cfg, pools):
    profiles = cfg.eval.targeted_profiles
    starts = [targeted_suite(pools["eval"], r, cfg.eval.max_budget, profiles)[0].profile for r in range(cfg.eval.replicates)]
    assert starts == [rotation(profiles, r)[0] for r in range(cfg.eval.replicates)]
    assert len(set(starts)) == min(len(profiles), cfg.eval.replicates)  # N=1 is not always P1


def test_suites_are_round_robin_and_disjoint_across_replicates(cfg, pools):
    n, reps, profiles = cfg.eval.max_budget, cfg.eval.replicates, cfg.eval.targeted_profiles
    seen_t, seen_r = set(), set()
    for r in range(reps):
        ts = targeted_suite(pools["eval"], r, n, profiles)
        rs = r_suite(pools["eval"], r, n)
        assert len(ts) == len(rs) == n
        order = rotation(profiles, r)
        assert [i.profile for i in ts] == [order[t % len(profiles)] for t in range(n)]
        assert all(i.pool == "eval" for i in ts + rs) and all(i.profile == "R" for i in rs)
        assert not (seen_t & {i.hash for i in ts}) and not (seen_r & {i.hash for i in rs})
        seen_t |= {i.hash for i in ts}
        seen_r |= {i.hash for i in rs}
