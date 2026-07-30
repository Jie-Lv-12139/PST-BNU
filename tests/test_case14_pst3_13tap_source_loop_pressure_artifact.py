import hashlib
import json

from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_source_loop_pressure_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_source_loop_pressure_training_v1.json"
)
RESULT_SHA256 = (
    "d8ddcf3237c68d652ff0a7ee047cbedbf18495156988d9ee5e41123797874715"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _result():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_source_loop_pressure_artifact_is_frozen_partial_no_go():
    result = _result()
    assert _sha256(RESULT) == RESULT_SHA256
    assert result["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert result["screen_result"] == "NO_GO"
    assert result["selected_profile"] is None
    assert result["preregistration_sha256"] == _sha256(PREREGISTRATION)
    assert not result["master_called"]
    assert not result["b2_called"]
    assert not result["cartesian_domain_materialized"]


def test_dc_prefilter_exhausts_registered_grid_without_admission():
    result = _result()
    rows = result["dc_profile_records"]
    assert len(rows) == 55
    assert result["dc_solve_count"] == 770
    assert sum(row["zero_dc_status"] == "OPTIMAL" for row in rows) == 50
    assert sum(row["zero_dc_status"] == "INFEASIBLE" for row in rows) == 5
    assert all(not row["dc_admission_pass"] for row in rows)
    assert all(row["dc_admission_mode"] == "NO_DC_ADMISSION" for row in rows)
    assert result["retained_dc_profiles"] == []


def test_no_root_or_ac_is_opened_after_dc_no_go():
    result = _result()
    assert result["profile_records"] == []
    assert result["strict_root_count"] == 0
    assert result["original_ac_call_count"] == 0
    assert result["worker_failure_count"] == 0


def test_zero_feasible_rows_have_no_material_dc_value():
    feasible_zero = [
        row
        for row in _result()["dc_profile_records"]
        if row["zero_dc_status"] == "OPTIMAL"
    ]
    fixed_feasible = [
        row
        for row in feasible_zero
        if row["best_fixed_dc_relative_improvement"] is not None
    ]
    assert len(feasible_zero) == 50
    assert len(fixed_feasible) == 26
    assert max(
        row["best_fixed_dc_relative_improvement"] for row in fixed_feasible
    ) <= 1e-12


def test_zero_infeasible_rows_have_no_fixed_tap_restoration():
    rows = [
        row
        for row in _result()["dc_profile_records"]
        if row["zero_dc_status"] == "INFEASIBLE"
    ]
    assert len(rows) == 5
    assert all(row["best_fixed_tap"] is None for row in rows)
