import hashlib
import json

from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_dispatch_threshold_dc_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_dispatch_threshold_dc_training_v1.json"
)
RESULT_SHA256 = (
    "b4d27b2cd528753d2ab564cd0709b1b208703dbe1b50932a12199f416bad66b5"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _result():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_dispatch_threshold_artifact_is_frozen_partial_no_go():
    result = _result()
    assert _sha256(RESULT) == RESULT_SHA256
    assert result["status"] == "NO_GO_PARTIAL_NOT_CLOSURE"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert result["preregistration_sha256"] == _sha256(PREREGISTRATION)
    assert result["retained_dc_profiles"] == []
    assert result["strict_root_call_count"] == 0
    assert result["original_ac_call_count"] == 0
    assert result["master_call_count"] == 0
    assert result["b2_call_count"] == 0
    assert not result["cartesian_domain_materialized"]


def test_complete_above_threshold_grid_has_no_dc_admission():
    result = _result()
    rows = result["dc_profile_records"]
    threshold = result["physical_scope"]["cheap_generator_capacity_scale"]
    assert len(rows) == 50
    assert result["dc_solve_count"] == 700
    assert result["dc_passing_count"] == 0
    assert all(row["load_scale"] > threshold for row in rows)
    assert all(row["zero_dc_status"] == "OPTIMAL" for row in rows)
    assert all(not row["dc_admission_pass"] for row in rows)


def test_only_upper_return_fixed_points_are_feasible_but_have_zero_value():
    rows = _result()["dc_profile_records"]
    lower = [
        row for row in rows if row["family_id"] == "lower_import_threshold"
    ]
    upper = [
        row for row in rows if row["family_id"] == "upper_return_threshold"
    ]
    assert len(lower) == len(upper) == 25
    assert all(row["best_fixed_tap"] is None for row in lower)
    assert all(row["best_fixed_tap"] is not None for row in upper)
    assert max(
        row["best_fixed_dc_relative_improvement"] for row in upper
    ) <= 1e-12
    assert max(
        row["best_fixed_dc_maximum_loading_ratio"] for row in upper
    ) > 0.99
