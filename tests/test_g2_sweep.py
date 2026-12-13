"""G2 ground truth, run once per session in a process pool (spawn):

- REF and every control (N1-N5) is decision-equivalent on the full oracle pool of every specification;
- every MUST mutant is separated by its oracle pool (equivalents would be listed by name);
- construction guards are equivalent; F2-a D2_tight (demand-tightened M as a real fault) is faulty;
- V0-V3 and the probes X, S, W raise 0 strict false alarms on REF, N1, N2, N4, N5 (replicate 0, all probe
  instances); N3 on F2-base raises only W flags (region_only) and no V0-V3/X/S flag.
"""

from __future__ import annotations

import multiprocessing as mp
import os
from concurrent.futures import ProcessPoolExecutor

import pytest

from conftest import ALL_SPECS, G2_CONFIG
from optval.checks import benchmark, oracle_task, validators_task

STRICT = ("REF", "N1", "N2", "N4", "N5")
pytestmark = pytest.mark.slow


def _ids(kind: str) -> list[tuple[str, str]]:
    out = []
    for sid in ALL_SPECS:
        b = benchmark(G2_CONFIG, sid)
        group = {"mutants": b.mutants, "controls": [b.reference, *b.controls], "guards": b.guards}[kind]
        out += [(sid, c.candidate_id) for c in group]
    return out


MUTANTS, CONTROLS, GUARDS = _ids("mutants"), _ids("controls"), _ids("guards")


@pytest.fixture(scope="session")
def sweep():
    jobs = []
    jobs += [("oracle", sid, cid, oracle_task, (G2_CONFIG, sid, cid, False)) for sid, cid in CONTROLS + GUARDS]
    jobs += [("oracle", "F2-a", "D2_tight", oracle_task, (G2_CONFIG, "F2-a", "D2_tight", False))]
    jobs += [("oracle", sid, cid, oracle_task, (G2_CONFIG, sid, cid, True)) for sid, cid in MUTANTS
             if (sid, cid) != ("F2-a", "D2_tight")]
    jobs += [("validators", sid, cid, validators_task, (G2_CONFIG, sid, cid, 0, None)) for sid, cid in CONTROLS]
    with ProcessPoolExecutor(max_workers=os.cpu_count() or 2, mp_context=mp.get_context("spawn")) as pool:
        futs = {(kind, sid, cid): pool.submit(fn, *args) for kind, sid, cid, fn, args in jobs}
        return {k: f.result() for k, f in futs.items()}


@pytest.mark.parametrize("sid,cid", CONTROLS, ids=lambda x: x)
def test_controls_zero_oracle_false_alarms(sweep, sid, cid):
    v = sweep[("oracle", sid, cid)]
    assert v["n_instances"] >= 200
    assert v["n_separating"] == 0, (v["first_separating"], v["first_alerts"])
    assert v["n_unresolved"] == 0 and v["n_contract_fail"] == 0
    assert v["label"] == "equivalent_on_pool"


@pytest.mark.parametrize("sid,cid", MUTANTS, ids=lambda x: x)
def test_every_mutant_separated(sweep, sid, cid):
    v = sweep[("oracle", sid, cid)]
    assert v["label"] == "faulty", f"{sid}/{cid} is EQUIVALENT on the oracle pool ({v['n_instances']} instances)"


def test_no_equivalent_mutants_reported(sweep):
    equivalents = [f"{sid}/{cid}" for sid, cid in MUTANTS if sweep[("oracle", sid, cid)]["label"] != "faulty"]
    assert equivalents == [], f"equivalent mutants: {equivalents}"
    assert len(MUTANTS) == 106


@pytest.mark.parametrize("sid,cid", GUARDS, ids=lambda x: x)
def test_guards_equivalent(sweep, sid, cid):
    v = sweep[("oracle", sid, cid)]
    assert v["label"] == "equivalent_on_pool" and v["n_unresolved"] == 0


def test_n3_region_only_on_f2_base_vs_d2_error_on_f2_a(sweep):
    """The demand-tightened big-M is valid for F2-base (no minimum lot) but cuts optimal plans of F2-a."""
    n3 = sweep[("oracle", "F2-base", "N3")]
    assert n3["label"] == "equivalent_on_pool" and n3["n_separating"] == 0
    d2 = sweep[("oracle", "F2-a", "D2_tight")]
    assert d2["label"] == "faulty" and d2["n_separating"] > 0
    r = sweep[("validators", "F2-base", "N3")]
    assert r["flags"]["W"] > 0, "W should see the cut region (region_only)"
    assert all(r["flags"][k] == 0 for k in ("V0", "V1", "V2", "V3", "X", "S")), r["details"]


@pytest.mark.parametrize("sid,cid", [c for c in CONTROLS if c[1] in STRICT], ids=lambda x: x)
def test_controls_zero_strict_false_alarms(sweep, sid, cid):
    r = sweep[("validators", sid, cid)]
    assert r["n_probe_instances"] == 20
    assert r["flags"] == {k: 0 for k in ("V0", "V1", "V2", "V3", "X", "S", "W")}, r["details"]
    # Unresolved outcomes are not false alarms (D-005, own column). Wall-clock solver limits make them depend on
    # machine load in the pool; allow at most one per validator (of 20 probe instances) and show them.
    assert all(v <= 1 for v in r["unresolved"].values()), r["unresolved"]
