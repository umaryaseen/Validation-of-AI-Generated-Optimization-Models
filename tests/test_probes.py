"""Probes X, S, W (D-005) on known cases, sandbox parity, and integer polishing of optima (D-005 amendment)."""

from __future__ import annotations

import pyomo.environ as pyo
import pytest

from conftest import G2_CONFIG
from optval.checks import candidate, harness
from optval.experiment import make_suites, probe_instances, spec_config, spec_pools
from optval.solver import polish_integer_solution, solve_model
from optval.types import Outcome, SolverSettings
from optval.validators.probes import Prober


def _probe_insts(sid, k=10):
    cfg = spec_config(G2_CONFIG, sid)
    return cfg, probe_instances(cfg, make_suites(cfg, spec_pools(G2_CONFIG, sid)["eval"])[0])[:k]


@pytest.fixture(scope="module")
def f2():
    h = harness(G2_CONFIG, "F2-base")
    yield h, Prober(h, spec_config(G2_CONFIG, "F2-base").probes)
    h.close()


def test_s_silent_on_reference(f2):
    h, pr = f2
    _, insts = _probe_insts("F2-base", 5)
    for inst in insts:
        o = pr.s(candidate(G2_CONFIG, "F2-base", "REF"), inst)
        assert not o.flagged and not o.unresolved, o.details


@pytest.mark.parametrize("cid,group", [("A1", "s_integrality"), ("B1_cap", "s_capacity")])
def test_s_finds_violated_requirement_row(f2, cid, group):
    """A1 relaxes setup to [0, 1]: S finds a point with fractional setup. B1_cap deletes the capacity row: S finds a
    candidate-feasible point that exceeds a period's capacity."""
    h, pr = f2
    _, insts = _probe_insts("F2-base", 10)
    hits = [pr.s(candidate(G2_CONFIG, "F2-base", cid), i) for i in insts]
    assert any(o.sub.get(group) for o in hits), [o.sub for o in hits]


def test_x_reference_to_candidate_integrality_on_a2():
    """F1-base A2 makes shipments integer: the reference optimum, with fractional shipments, cannot be injected."""
    h = harness(G2_CONFIG, "F1-base")
    try:
        cfg, insts = _probe_insts("F1-base", 10)
        pr = Prober(h, cfg.probes)
        outs = [pr.x(candidate(G2_CONFIG, "F1-base", "A2"), i) for i in insts]
        hit = [o for o in outs if o.sub.get("r2c_infeasible")]
        assert hit and any("not within" in d for o in hit for d in o.details), [o.details for o in outs]
    finally:
        h.close()


def test_sandbox_probe_equals_in_process():
    cfg, insts = _probe_insts("F2-base", 2)
    spec = candidate(G2_CONFIG, "F2-base", "C3_off")
    res = []
    for sandbox in (False, True):
        h = harness(G2_CONFIG, "F2-base", sandbox=sandbox)
        try:
            pr = Prober(h, cfg.probes)
            res.append([{p: (o.flagged, o.unresolved, tuple(sorted(k for k, v in o.sub.items() if v)))
                         for p, o in pr.run_all(spec, i).items()} for i in insts])
        finally:
            h.close()
    assert res[0] == res[1]


# -- integer polishing ---------------------------------------------------------------------------------------------


def test_polishing_removes_big_m_trickle_flow():
    """Unit test: a loaded MIP point with z = 5e-7 (inside the 1e-6 integrality tolerance) and q = 5e-7 * M is
    polished to z = 0, q = 0 at an equal objective."""
    m = pyo.ConcreteModel()
    m.z = pyo.Var(domain=pyo.Binary)
    m.q = pyo.Var(bounds=(0, None))
    m.need = pyo.Constraint(expr=m.q >= 0)
    m.link = pyo.Constraint(expr=m.q <= 1e4 * m.z)
    m.obj = pyo.Objective(expr=m.z + 1e-5 * m.q)
    s = SolverSettings(polish_integers=True)
    rec, loaded = solve_model(m, s)
    assert rec.status == Outcome.OPTIMAL and loaded
    m.z.set_value(5e-7, skip_validation=True)
    m.q.set_value(5e-3)
    rec.objective = 5e-7 + 1e-5 * 5e-3  # within the MIP gap tolerance of the true optimum 0
    assert polish_integer_solution(m, s, rec)
    assert m.z.value == 0.0 and abs(m.q.value) <= 1e-9 and not m.z.fixed and rec.objective == pytest.approx(0.0)


def test_polishing_rejected_when_objective_moves():
    """If the rounded point is worse than the MIP objective beyond the gap tolerance, the MIP values are kept."""
    m = pyo.ConcreteModel()
    m.z = pyo.Var(domain=pyo.Binary)
    m.q = pyo.Var(bounds=(0, 1))
    m.link = pyo.Constraint(expr=m.q <= m.z)
    m.obj = pyo.Objective(expr=-m.q + 0.5 * m.z)
    s = SolverSettings(polish_integers=True)
    rec, _ = solve_model(m, s)
    m.z.set_value(0.4, skip_validation=True)  # artificial fractional point, objective -0.2
    m.q.set_value(0.4)
    rec.objective = -0.2
    assert not polish_integer_solution(m, s, rec)
    assert m.z.value == 0.4 and rec.objective == -0.2 and "polish rejected" in rec.detail


def test_polishing_settings_do_not_change_g1_fingerprint():
    assert "polish_integers" not in SolverSettings().to_dict()
    assert SolverSettings(polish_integers=True).to_dict()["polish_integers"] is True
    assert spec_config(G2_CONFIG, "F2-base").solver.polish_integers is True


def test_polishing_fixes_f2_base_n1_false_alarm():
    """Regression: without polishing, F2-base N1 (cumulative form) returned setup = 5.4e-7 with prod = 0.0027 on
    oracle P1/029 (big-M ~ 5000 x integrality tolerance), which the oracle injection rejects."""
    h = harness(G2_CONFIG, "F2-base")
    try:
        inst = next(i for i in spec_pools(G2_CONFIG, "F2-base")["oracle"] if i.instance_id.endswith("P1/029"))
        c = h.compare(candidate(G2_CONFIG, "F2-base", "N1"), inst, with_injection=True)
        assert not c.decision_error and not c.unresolved, [a.detail for a in c.alerts]
        assert all(v in (0.0, 1.0) for v in h.candidate(candidate(G2_CONFIG, "F2-base", "N1"), inst)
                   .decisions["setup"].values())
    finally:
        h.close()


def test_cost_stage_presolve_contradiction_is_rechecked():
    """Regression: on F1-base eval P7/001 HiGHS presolve declared the thin cost-stage band (t <= 1e-6) infeasible
    although the injected reference optimum lies in it (distance 0). The no-presolve re-check returns the cost, and
    the reference raises no X/W flag."""
    h = harness(G2_CONFIG, "F1-base")
    try:
        cfg = spec_config(G2_CONFIG, "F1-base")
        inst = next(i for i in spec_pools(G2_CONFIG, "F1-base")["eval"] if i.instance_id.endswith("P7/001"))
        pr = Prober(h, cfg.probes)
        ref = candidate(G2_CONFIG, "F1-base", "REF")
        r = h.probe(ref, inst, pr._inject_request(inst, [pr.reference_point(inst).decisions]))["results"][0]
        assert r["feasible"] is True and r["objective"] is not None
        assert r["objective_status"] in ("OPTIMAL", "OPTIMAL_NO_PRESOLVE")
        outs = pr.run_all(ref, inst)
        assert not any(o.flagged or o.unresolved for o in outs.values()), {p: o.details for p, o in outs.items()}
    finally:
        h.close()
