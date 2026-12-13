"""G2 catalogue and pools: registry <-> YAML for all eight specifications, D-004 class coverage, controls, and
strictly disjoint dev/oracle/eval pools per specification."""

from __future__ import annotations

import pytest
import yaml

from conftest import ALL_SPECS, G2_CONFIG, ROOT
from optval.config import load_multi_config
from optval.experiment import make_suites, spec_config, spec_pools
from optval.interface import load_candidate
from optval.mutants import f1_mutants, f2_mutants
from optval.pools import check_disjoint

D004 = {"A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3", "D1", "D2", "D3", "D4", "E1", "E2", "E3"}
MODS = {"f1": f1_mutants, "f2": f2_mutants}


def _entries():
    for fam in ("f1", "f2"):
        for e in yaml.safe_load((ROOT / "experiments" / "benchmark" / fam / "mutants.yaml").read_text())["specs"]:
            yield fam, e


def test_config_lists_the_eight_must_specs():
    assert tuple(load_multi_config(G2_CONFIG).specs) == ALL_SPECS


@pytest.mark.parametrize("fam,entry", list(_entries()), ids=lambda x: x if isinstance(x, str) else x["spec_id"])
def test_registry_matches_yaml(fam, entry):
    mod, sid = MODS[fam], entry["spec_id"]
    for key, reg in (("mutants", mod.MUTANTS), ("controls", mod.CONTROLS), ("guards", mod.GUARDS)):
        ids = [e["id"] for e in entry.get(key, [])]
        assert ids == list(reg.get(sid, {})), (sid, key)
        for e in entry.get(key, []):
            assert load_candidate(e["ref"]) is reg[sid][e["id"]], (sid, e["id"])
    assert len(entry["mutants"]) >= 12


def test_all_sixteen_d004_classes_covered_and_controls():
    classes, controls = set(), {}
    for _, e in _entries():
        classes |= {m["class"] for m in e["mutants"]}
        controls[e["spec_id"]] = {c["id"]: c for c in e["controls"]}
    assert classes == D004
    for sid, cs in controls.items():
        assert set(cs) == ({"N1", "N2", "N3", "N4", "N5"} if sid == "F2-base" else {"N1", "N2", "N4", "N5"}), sid
        assert cs["N4"]["unit_factor"] == 100.0
    assert controls["F2-base"]["N3"].get("expected_region_only") is True
    f2a = next(e for _, e in _entries() if e["spec_id"] == "F2-a")
    assert any(m["id"] == "D2_tight" and m["class"] == "D2" for m in f2a["mutants"])


@pytest.mark.parametrize("spec_id", ALL_SPECS)
def test_pools_disjoint_valid_and_sized(spec_id):
    cfg = spec_config(G2_CONFIG, spec_id)
    pools = spec_pools(G2_CONFIG, spec_id)
    check_disjoint(pools)  # no shared SHA-256 hash or seed within or across dev/oracle/eval
    assert len(pools["oracle"]) >= 200
    expected = {"R", "nominal", *cfg.eval.targeted_profiles}
    assert {i.profile for i in pools["oracle"]} == expected
    from optval.experiment import load_family

    validate = load_family(cfg).validate_data
    for name in ("oracle", "eval"):
        for inst in pools[name]:
            validate(inst.data)
    suites = make_suites(cfg, pools["eval"])
    assert len(suites) == cfg.eval.replicates == 4
    assert len({s.targeted[0].profile for s in suites}) == 4  # V3 start profile rotated over replicates
    for s in suites:
        assert {i.profile for i in s.targeted} <= set(cfg.eval.targeted_profiles)
        assert len(s.random) == len(s.targeted) == cfg.eval.max_budget
