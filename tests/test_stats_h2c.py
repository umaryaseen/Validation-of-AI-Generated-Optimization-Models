import pytest

from optval.stats_h2c import summarize_h2c


def _row(record_type, spec, candidate, **kwargs):
    return {"record_type": record_type, "spec_id": spec, "candidate_id": candidate, **kwargs}


def test_h2c_pairs_incremental_detection_false_alarms_and_cost():
    rows = [
        _row("oracle_verdict", "F1-base", "M1", label="faulty"),
        _row("validator", "F1-base", "M1", validator="V3", budget=10, replicate=0,
             kind="mutant", error_class="A1", flagged=False, candidate_solves=10,
             reference_solves=10, wall_time_s=2.0),
        _row("validator", "F1-base", "M1", validator="V3+XSW", budget=10, replicate=0,
             kind="mutant", error_class="A1", flagged=True, candidate_solves=20,
             reference_solves=10, wall_time_s=3.0),
        _row("oracle_verdict", "F1-base", "N3", label="equivalent_on_pool"),
        _row("validator", "F1-base", "N3", validator="V3", budget=10, replicate=0,
             kind="control", error_class="N3", flagged=False, candidate_solves=10,
             reference_solves=10, wall_time_s=2.0),
        _row("validator", "F1-base", "N3", validator="V3+XSW", budget=10, replicate=0,
             kind="control", error_class="N3", flagged=True, candidate_solves=20,
             reference_solves=10, wall_time_s=3.0),
        _row("validator", "F1-base", "N3", validator="W@T", budget=10, replicate=0,
             kind="control", error_class="N3", flagged=True,
             alerts=[{"detail": "W: infeasible [eval/P1/000] witness infeasible"}]),
    ]
    result = summarize_h2c(rows)
    assert result["faulty_detection"]["incremental_detection"] == 1
    assert result["faulty_detection"]["incremental_detection_candidates"] == 1
    assert result["control_flags"]["N3"]["region_only_flags"] == 1
    assert result["control_flags"]["N3"]["strict_false_alarms"] == 0
    assert result["control_candidate_flags"]["N3"]["region_only_flagged_candidates"] == 1
    assert result["control_candidate_flags"]["N1"]["strict_false_alarm_candidates"] == 0
    assert result["solver_overhead"]["added_solver_calls"] == 20
    assert result["solver_overhead"]["added_wall_seconds"] == pytest.approx(2.0)


def test_n3_strict_probe_evidence_is_not_collapsed_into_region_only():
    rows = [
        _row("oracle_verdict", "F1-base", "N3", label="equivalent_on_pool"),
        _row("validator", "F1-base", "N3", validator="V3", budget=10, replicate=0,
             kind="control", error_class="N3", flagged=False, candidate_solves=10,
             reference_solves=10, wall_time_s=2.0),
        _row("validator", "F1-base", "N3", validator="V3+XSW", budget=10, replicate=0,
             kind="control", error_class="N3", flagged=True, candidate_solves=20,
             reference_solves=10, wall_time_s=3.0),
        _row("validator", "F1-base", "N3", validator="X@T", budget=10, replicate=0,
             kind="control", error_class="N3", flagged=True,
             alerts=[{"detail": "X: c2r_infeasible [eval/P1/000]"}]),
    ]
    flags = summarize_h2c(rows)["control_candidate_flags"]["N3"]
    assert flags["strict_false_alarm_candidates"] == 1
    assert flags["region_only_flagged_candidates"] == 0


def test_h2c_rejects_unpaired_comparisons():
    rows = [_row("validator", "F1-base", "M1", validator="V3", budget=10,
                 replicate=0, kind="mutant", error_class="A1", flagged=False)]
    with pytest.raises(ValueError, match="No paired"):
        summarize_h2c(rows)
