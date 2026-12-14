"""Probe execution on the candidate side (untrusted code; runs in-process or inside the sandbox worker).

The probes X, S and W of D-005 need solves on the *candidate's* model, not only on the reference. This module builds
the candidate once per request and answers two kinds of request with plain, picklable dicts:

``inject``      Are given decision points feasible in the candidate, and what does the candidate's own objective say
                they cost? Used by X (reference optimum into the candidate) and W (reference witnesses into the
                candidate). Per point: (1) integrality pre-check: every decision expression that is an integer or
                binary *variable of the candidate* must get a value within ``int_tol`` of an integer inside its
                bounds, otherwise infeasible without a solve; (2) minimum distance: minimize ``t`` subject to the
                candidate's constraints and ``|e_k - v_k| <= t * max(1, |v_k|)``; feasible iff ``t* <= tol``;
                (3) cost: with ``t <= t* + tol``, optimize the candidate's own objective (in its own sense) and
                return that value in the candidate's units. The trusted side divides by the declared unit factor.

``separation``  Probe S. For each requirement group (rows over the decision names, all in ``<=`` form), maximize the
                largest scaled violation ``(a.e - b) / scale`` over the candidate's feasible set intersected with a
                box ``|e_k| <= B_name``. Stage 1 picks the row with a selector (one MILP per group, big-M from the
                box); stage 2 maximizes that row's violation exactly and *polishes* the point (integer variables of
                the candidate fixed to their rounded values, LP re-solve), so the integrality tolerance cannot fake a
                violation. A stage-1 optimum that stage 2 does not confirm is excluded and the group is re-solved
                (at most ``max_retries`` times). Binary decisions get the group ``integrality``: maximize
                ``min(e_k, 1 - e_k)``; decisions that are integer variables of the candidate are skipped there (their
                distance from an integer is zero by construction; values outside [0, 1] are the bound group's job).
"""

from __future__ import annotations

import copy
import time
from typing import Any, Hashable, Mapping

import pyomo.environ as pyo
from pyomo.core.expr.visitor import identify_variables

from optval.solver import persistent_solver, solve_model
from optval.types import Outcome, SolverSettings

Key = tuple[str, Hashable]


def _is_integer_var(e: Any) -> bool:
    return bool(getattr(e, "is_variable_type", lambda: False)()) and bool(e.is_integer())


def integrality_violations(collected: Mapping[Key, Any], values: Mapping[Key, float], tol: float) -> list[str]:
    """Decision expressions that are integer/binary variables of the model and whose value is not within ``tol`` of
    an integer inside the variable's bounds. Expressions that are not a single variable are not checked here."""
    out: list[str] = []
    for key, e in collected.items():
        if key not in values or not _is_integer_var(e):
            continue
        v = float(values[key])
        r = round(v)
        lb, ub = e.lb, e.ub
        if abs(v - r) > tol or (lb is not None and r < lb - tol) or (ub is not None and r > ub + tol):
            rng = "{0, 1}" if e.is_binary() else f"an integer in [{lb}, {ub}]"
            out.append(f"{key[0]}[{key[1]}]={v:.6g} not within {tol:g} of {rng}")
    return out


def _collect(exprs: Mapping[str, Any]) -> dict[Key, Any]:
    out: dict[Key, Any] = {}
    for name, entry in exprs.items():
        for idx, e in entry.items():
            out[(str(name), idx)] = e
    return out


def _single_objective(model: pyo.ConcreteModel) -> Any:
    objs = list(model.component_data_objects(pyo.Objective, active=True))
    if len(objs) != 1:
        raise ValueError(f"model has {len(objs)} active objectives, expected 1")
    return objs[0]


def _int_vars(model: pyo.ConcreteModel) -> list[Any]:
    return [v for v in model.component_data_objects(pyo.Var, descend_into=True)
            if (v.is_integer() or v.is_binary()) and not v.fixed]


def execute_probe(cand: Any, data: dict, request: dict, settings: SolverSettings, build_timeout_s: float) -> dict:
    """Answer one probe request on one instance. Never raises; an ``error`` entry means a contract failure."""
    t0 = time.perf_counter()
    try:
        model = cand.build_model(copy.deepcopy(data))
        collected = _collect(cand.decision_expressions(model))
        obj = _single_objective(model)
    except Exception as exc:
        return {"error": f"build failed: {type(exc).__name__}: {exc}"[:1000], "solver_calls": 0, "wall_time_s": 0.0}
    if time.perf_counter() - t0 > build_timeout_s:
        return {"error": "build exceeded sandbox limit", "solver_calls": 0, "wall_time_s": 0.0}
    try:
        solver = persistent_solver(settings) if request.get("persistent", True) else None
        if request["kind"] == "inject":
            out = _inject(model, collected, obj, request, settings, solver)
        elif request["kind"] == "separation":
            out = _separation(model, collected, obj, request, settings, solver)
        else:
            return {"error": f"unknown probe kind {request['kind']!r}", "solver_calls": 0, "wall_time_s": 0.0}
    except _ProbeContractError as exc:
        return {"error": str(exc)[:1000], "solver_calls": 0, "wall_time_s": time.perf_counter() - t0}
    out["wall_time_s"] = time.perf_counter() - t0
    return out


class _ProbeContractError(Exception):
    pass


def _check_keys(collected: Mapping[Key, Any], keys: list[Key]) -> None:
    missing = [k for k in keys if k not in collected]
    if missing:
        raise _ProbeContractError(f"decision expressions missing {len(missing)} entries, e.g. {missing[:3]}")


# ---------------------------------------------------------------------------------------------------------------------
# inject
# ---------------------------------------------------------------------------------------------------------------------


def _inject(model: pyo.ConcreteModel, collected: dict[Key, Any], obj: Any, request: dict,
            settings: SolverSettings, solver: Any) -> dict:
    keys: list[Key] = [(name, _hashable(idx)) for name, idx in request["keys"]]
    _check_keys(collected, keys)
    tol = float(request["tol"])
    int_tol = float(request["int_tol"])
    want_cost = bool(request.get("cost", True))
    K = range(len(keys))
    b = pyo.Block()
    model.add_component("_probe_inject", b)
    b.t = pyo.Var(domain=pyo.NonNegativeReals)
    b.v = pyo.Param(K, mutable=True, initialize=0.0)
    b.s = pyo.Param(K, mutable=True, initialize=1.0)
    b.up = pyo.Constraint(K, rule=lambda b, k: collected[keys[k]] - b.v[k] <= b.s[k] * b.t)
    b.lo = pyo.Constraint(K, rule=lambda b, k: b.v[k] - collected[keys[k]] <= b.s[k] * b.t)
    objective_bound = request.get("objective_bound")
    if objective_bound is not None:
        # MR2 checks for a decision witness within the scaled model's optimal objective band.
        b.objective_band = pyo.Constraint(expr=pyo.inequality(
            None if obj.is_minimizing() else objective_bound, obj.expr,
            objective_bound if obj.is_minimizing() else None,
        ))
    b.obj = pyo.Objective(expr=b.t, sense=pyo.minimize)
    calls = 0
    results: list[dict[str, Any]] = []
    for point in request["points"]:
        values = {keys[k]: float(point[k]) for k in K}
        res: dict[str, Any] = {"feasible": None, "distance": None, "integrality_violations": [], "status": "",
                               "objective": None, "objective_status": ""}
        viol = integrality_violations(collected, values, int_tol)
        if viol:
            res.update(feasible=False, integrality_violations=viol[:5], status="integrality")
            results.append(res)
            continue
        for k in K:
            b.v[k] = values[keys[k]]
            b.s[k] = max(1.0, abs(values[keys[k]]))
        b.t.setub(None)
        obj.deactivate()
        b.obj.activate()
        rec, _ = solve_model(model, settings, solver)
        calls += rec.solver_calls
        res["status"] = rec.status.value
        if objective_bound is not None:
            res["record"] = rec.to_dict()
        if rec.status == Outcome.OPTIMAL and rec.primal_bound is not None and rec.primal_bound <= tol:
            res.update(feasible=True, distance=rec.primal_bound)
        elif rec.status == Outcome.OPTIMAL and rec.dual_bound is not None and rec.dual_bound > tol:
            res.update(feasible=False, distance=rec.primal_bound)
        elif rec.status == Outcome.PROVEN_INFEASIBLE:
            res.update(feasible=False)  # the candidate's own feasible set is empty
        if res["feasible"] and want_cost:
            # Cost stage: the candidate's own objective at the injected point. Every unfixed variable occurring in a
            # decision expression is fixed at its stage-1 value (candidate-feasible and within the distance t* of
            # the point; integer variables rounded) and the band rows are dropped, so the stage optimizes only the
            # candidate's remaining variables. Thin bands (t <= t* + tol) were numerically fragile in HiGHS: regions
            # containing the stage-1 point were declared infeasible (F1-base eval P7/001, F2-a eval P7/000,
            # F1-b N1 eval R/000).
            pinned: list[Any] = []
            seen_ids: set[int] = set()
            for k in K:
                for v in identify_variables(collected[keys[k]], include_fixed=False):
                    if id(v) not in seen_ids and v.value is not None:
                        seen_ids.add(id(v))
                        pinned.append(v)
            for v in pinned:
                val = float(round(v.value)) if v.is_integer() else float(v.value)
                lb, ub = v.bounds  # clamp round-off (|excess| ~ 1e-16) into the bounds
                val = max(val, lb) if lb is not None else val
                val = min(val, ub) if ub is not None else val
                v.fix(val)
            b.up.deactivate()
            b.lo.deactivate()
            b.t.setub(float(res["distance"]) + tol)
            b.obj.deactivate()
            obj.activate()
            rec2, _ = solve_model(model, settings, solver)
            calls += rec2.solver_calls
            res["objective_status"] = rec2.status.value
            if rec2.status == Outcome.OPTIMAL:
                res["objective"] = rec2.objective
            elif rec2.status in (Outcome.PROVEN_INFEASIBLE, Outcome.NUMERICAL_UNCERTAIN):
                # Contradiction: the stage-1 point lies in this region. Re-check once without presolve; if that also
                # fails, the cost stage is unresolved (never a flag, see Prober._cost_mismatch).
                res["objective_detail"] = f"{rec2.termination}: {rec2.detail}"[:200]
                rec3, _ = solve_model(model, settings, persistent_solver(settings, presolve=False))
                calls += rec3.solver_calls
                if rec3.status == Outcome.OPTIMAL:
                    res.update(objective=rec3.objective, objective_status="OPTIMAL_NO_PRESOLVE")
                else:
                    res["objective_status"] = "CONTRADICTION_" + rec3.status.value
            for v in pinned:
                v.unfix()
            b.up.activate()
            b.lo.activate()
        results.append(res)
    obj.activate()
    model.del_component(b)
    return {"results": results, "solver_calls": calls}


# ---------------------------------------------------------------------------------------------------------------------
# separation
# ---------------------------------------------------------------------------------------------------------------------


def _polished_max(model: pyo.ConcreteModel, settings: SolverSettings, solver: Any) -> tuple[Outcome, float | None, int]:
    """Solve the (maximization) model, then fix the candidate's integer variables to their rounded values and re-solve
    as an LP. Returns the status, the polished optimum (or the MILP optimum if polishing fails) and the solver calls."""
    rec, loaded = solve_model(model, settings, solver)
    calls = rec.solver_calls
    if rec.status != Outcome.OPTIMAL or not loaded:
        return rec.status, None, calls
    ints = _int_vars(model)
    if not ints:
        return rec.status, rec.objective, calls
    for v in ints:
        val = v.value
        v.fix(float(round(val)) if val is not None else 0.0)
    rec2, _ = solve_model(model, settings, solver)
    calls += rec2.solver_calls
    for v in ints:
        v.unfix()
    if rec2.status == Outcome.OPTIMAL and rec2.objective is not None:
        return Outcome.OPTIMAL, rec2.objective, calls
    return Outcome.OPTIMAL, rec.objective, calls  # polishing infeasible (should not happen): keep the MILP value


def _separation(model: pyo.ConcreteModel, collected: dict[Key, Any], obj: Any, request: dict,
                settings: SolverSettings, solver: Any) -> dict:
    tol = float(request["tol"])
    max_retries = int(request.get("max_retries", 2))
    box: dict[str, float] = {str(k): float(v) for k, v in request["box"].items()}
    rows = request["rows"]
    keys = sorted({(t[0], _hashable(t[1])) for r in rows for t in r["terms"]}, key=repr)
    bin_keys = [(n, _hashable(i)) for n, i in request.get("binary", [])]
    _check_keys(collected, keys + bin_keys)
    obj.deactivate()
    bx = pyo.Block()
    model.add_component("_probe_box", bx)
    box_keys = [k for k in collected if k[0] in box]
    bx.c = pyo.ConstraintList()
    for k in box_keys:
        e = collected[k]
        if getattr(e, "is_variable_type", lambda: False)() or not isinstance(e, (int, float)):
            bx.c.add(pyo.inequality(-box[k[0]], e, box[k[0]]))

    groups: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        groups.setdefault(r["group"], []).append(r)

    calls = 0
    out_groups: list[dict[str, Any]] = []

    def lin(r: dict[str, Any]) -> Any:
        return (sum(c * collected[(n, _hashable(i))] for n, i, c in r["terms"]) - r["rhs"]) / r["scale"]

    def big_m(r: dict[str, Any]) -> float:
        return (sum(abs(c) * box.get(n, 0.0) for n, _, c in r["terms"]) + abs(r["rhs"])) / r["scale"] + 1.0

    def implied_by_bounds(r: dict[str, Any]) -> bool:
        """Sound static check: a single-term row ``c * e <= rhs`` whose decision ``e`` is a variable of the candidate
        with a bound that implies the row cannot be violated (violation <= 0), so it needs no selector binary."""
        if len(r["terms"]) != 1:
            return False
        n, i, c = r["terms"][0]
        e = collected[(n, _hashable(i))]
        if not getattr(e, "is_variable_type", lambda: False)():
            return False
        lb, ub = e.bounds
        if e.is_binary():
            lb, ub = 0.0, 1.0
        if c > 0:
            return ub is not None and c * ub <= r["rhs"]
        return lb is not None and c * lb <= r["rhs"]

    for gname, grows in groups.items():
        live_rows = [r for r in grows if not implied_by_bounds(r)]
        if not live_rows:
            out_groups.append({"group": gname, "flag": False, "violation": 0.0, "row": None,
                               "status": "implied_by_bounds"})
            continue
        res, n = _max_violation(model, [lin(r) for r in live_rows], [big_m(r) for r in live_rows],
                                [r["name"] for r in live_rows], tol, max_retries, settings, solver, pair=False)
        calls += n
        res["n_rows_implied_by_bounds"] = len(grows) - len(live_rows)
        out_groups.append({"group": gname, **res})

    # integrality of the binary decisions, skipping those that are integer variables of the candidate
    ikeys = [k for k in bin_keys if not _is_integer_var(collected[k])]
    if ikeys:
        exprs = [collected[k] for k in ikeys]
        res, n = _max_violation(model, exprs, [1.0 + 2.0 * box.get(k[0], 1.0) for k in ikeys],
                                [f"{k[0]}[{k[1]}]" for k in ikeys], tol, max_retries, settings, solver, pair=True)
        calls += n
        out_groups.append({"group": "integrality", **res})
    else:
        out_groups.append({"group": "integrality", "flag": False, "violation": None, "row": None,
                           "status": "skipped_integer_vars"})
    model.del_component(bx)
    obj.activate()
    return {"groups": out_groups, "solver_calls": calls}


def _hashable(idx: Any) -> Hashable:
    return tuple(idx) if isinstance(idx, list) else idx


def _max_violation(model: pyo.ConcreteModel, exprs: list[Any], ms: list[float], names: list[str], tol: float,
                   max_retries: int, settings: SolverSettings, solver: Any, *, pair: bool) -> tuple[dict[str, Any], int]:
    """Largest violation over ``exprs`` (``pair``: distance ``min(e, 1 - e)`` from {0, 1}).

    Returns ``{"flag", "violation", "row", "status"}`` and the number of solver calls."""
    calls = 0
    excluded: set[int] = set()
    R = list(range(len(exprs)))
    best_unconfirmed: float | None = None
    for _attempt in range(max_retries + 1):
        live = [r for r in R if r not in excluded]
        if not live:
            break
        if len(live) == 1:
            r_star = live[0]
        else:
            s1 = pyo.Block()
            model.add_component("_probe_s1", s1)
            s1.sig = pyo.Var(live, domain=pyo.Binary)
            s1.w = pyo.Var(bounds=(-max(ms), max(ms)))
            s1.one = pyo.Constraint(expr=sum(s1.sig[r] for r in live) == 1)
            s1.c = pyo.ConstraintList()
            for r in live:
                if pair:
                    s1.c.add(s1.w <= exprs[r] + ms[r] * (1 - s1.sig[r]))
                    s1.c.add(s1.w <= 1 - exprs[r] + ms[r] * (1 - s1.sig[r]))
                else:
                    s1.c.add(s1.w <= exprs[r] + ms[r] * (1 - s1.sig[r]))
            s1.obj = pyo.Objective(expr=s1.w, sense=pyo.maximize)
            rec, loaded = solve_model(model, settings, solver)
            calls += rec.solver_calls
            if rec.status == Outcome.PROVEN_INFEASIBLE:
                model.del_component(s1)
                return {"flag": False, "violation": None, "row": None, "status": "no_points"}, calls
            if rec.status != Outcome.OPTIMAL or not loaded:
                model.del_component(s1)
                return {"flag": False, "violation": None, "row": None, "status": f"unresolved:{rec.status.value}"}, calls
            w1 = float(rec.objective) if rec.objective is not None else float("-inf")
            r_star = max(live, key=lambda r: s1.sig[r].value or 0.0)
            model.del_component(s1)
            if w1 <= tol:
                return {"flag": False, "violation": w1, "row": None,
                        "status": "ok" if best_unconfirmed is None else "ok_after_retry"}, calls
        s2 = pyo.Block()
        model.add_component("_probe_s2", s2)
        if pair:
            s2.w = pyo.Var(bounds=(-1.0, 1.0))
            s2.c1 = pyo.Constraint(expr=s2.w <= exprs[r_star])
            s2.c2 = pyo.Constraint(expr=s2.w <= 1 - exprs[r_star])
            s2.obj = pyo.Objective(expr=s2.w, sense=pyo.maximize)
        else:
            s2.obj = pyo.Objective(expr=exprs[r_star], sense=pyo.maximize)
        status, v, n = _polished_max(model, settings, solver)
        calls += n
        model.del_component(s2)
        if status == Outcome.PROVEN_INFEASIBLE:
            return {"flag": False, "violation": None, "row": None, "status": "no_points"}, calls
        if status != Outcome.OPTIMAL or v is None:
            return {"flag": False, "violation": None, "row": names[r_star], "status": f"unresolved:{status.value}"}, calls
        if v > tol:
            return {"flag": True, "violation": v, "row": names[r_star], "status": "ok"}, calls
        best_unconfirmed = v
        excluded.add(r_star)
    return {"flag": False, "violation": best_unconfirmed, "row": None, "status": "ok_after_retry"}, calls
