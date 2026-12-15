from optval.llm.reporting import _has_semantic_flag, _region_only


def _row(name: str, flagged: bool, alerts: list[dict] | None = None) -> dict:
    return {"validator": name, "flagged": flagged, "alerts": alerts or [], "replicate": 0,
            "budget": 5, "profile": "R"}


def test_equivalent_x_directions_are_region_only_but_faulty_detection_remains() -> None:
    x_r2c = _row("X_r2c@R", True, [{"detail": "X_r2c: r2c_infeasible [i1]"}])
    eq = {"oracle_label": "oracle_equivalent", "directional_x": True, "validator_results": [x_r2c]}
    assert _region_only(eq, x_r2c)
    assert not _has_semantic_flag(eq, x_r2c)

    faulty = {**eq, "oracle_label": "oracle_faulty"}
    assert not _region_only(faulty, x_r2c)
    assert _has_semantic_flag(faulty, x_r2c)


def test_w_cost_is_strict_and_feasibility_is_region_only() -> None:
    cost = _row("W@R", True, [{"detail": "W: cost [i1]"}])
    infeasible = _row("W@R", True, [{"detail": "W: infeasible [i1]"}])
    eq = {"oracle_label": "oracle_equivalent", "directional_x": True}
    assert not _region_only(eq, cost)
    assert _has_semantic_flag(eq, cost)
    assert _region_only(eq, infeasible)
    assert not _has_semantic_flag(eq, infeasible)


def test_mixed_combined_row_reports_strict_and_region_components() -> None:
    rows = [
        _row("V2", False),
        _row("X_c2r@R", False),
        _row("X_r2c@R", True, [{"detail": "X_r2c: r2c_infeasible [i1]"}]),
        _row("S@R", True, [{"detail": "S: s_demand [i1]"}]),
        _row("W@R", True, [{"detail": "W: infeasible,cost [i1]"}]),
    ]
    combined = _row("V2+XSW", True)
    eq = {"oracle_label": "oracle_equivalent", "directional_x": True, "validator_results": rows}
    assert _region_only(eq, combined)
    assert _has_semantic_flag(eq, combined)


def test_faulty_x_only_r2c_still_detects_and_plus_x_ignores_w() -> None:
    base = _row("V2", False)
    c2r = _row("X_c2r@R", False)
    r2c = _row("X_r2c@R", True, [{"detail": "X_r2c: r2c_infeasible [i1]"}])
    w = _row("W@R", True, [{"detail": "W: infeasible [i1]"}])
    combined = _row("V2+X", True)
    faulty = {"oracle_label": "oracle_faulty", "directional_x": True,
              "validator_results": [base, c2r, r2c, w]}
    assert _has_semantic_flag(faulty, combined)

    r2c["flagged"] = False
    faulty["validator_results"] = [base, c2r, r2c, w]
    assert not _has_semantic_flag(faulty, combined)


def test_archived_v1_combined_classification_is_preserved() -> None:
    w = _row("W@R", True, [{"detail": "W: infeasible [i1]"}])
    combined = _row("V2+XSW", True)
    eq = {"oracle_label": "oracle_equivalent", "validator_results": [w]}
    assert _region_only(eq, w)
    assert _region_only(eq, combined)
    assert not _has_semantic_flag(eq, combined)


def test_combined_contract_failure_alone_is_neither_a_detection_nor_a_false_alarm() -> None:
    value = _row("V2", True, [{"alert_type": "decision_error", "detail": "contract_fail: missing key"}])
    value["n_contract_fail"] = 1
    rows = [value, _row("X_c2r@R", False), _row("X_r2c@R", False)]
    for label in ("oracle_faulty", "oracle_equivalent"):
        candidate = {"oracle_label": label, "directional_x": True, "validator_results": rows}
        assert not _has_semantic_flag(candidate, _row("V2+X", True))
