import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STEM = (
    ROOT
    / "results/experiments/pglib_case14_pst4_physical_interpretation_v1"
)
RAW = STEM.with_suffix(".json")
REPORT = STEM.with_suffix(".md")
EXPECTED_SHA256 = {
    RAW: "6e9538cfb20f4126d9af6a2adb5723dccb0673299f88f1194a391f28e922f95b",
    REPORT: "75483970164b58ed8a4b675c500b3e8d304d7a57651981dcf19063b5cfb00ba7",
}


def test_case14_physical_interpretation_is_hash_sealed_and_clean():
    for path, expected in EXPECTED_SHA256.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    record = json.loads(RAW.read_text(encoding="utf-8"))
    assert record["status"] == "PASS_PHYSICAL_INTERPRETATION"
    assert record["tracked_worktree_clean"]
    assert record["git_commit_used_for_run"] == (
        "c12486b09de1fe12216d9aa892bc751eb506cdbd"
    )
    assert record["network"]["source_path"] == (
        "data/pglib/v23.07/pglib_opf_case14_ieee.m"
    )
    assert all(record["checks"].values())


def test_case14_selected_tap_reduces_loss_by_rerouting_loop_flow():
    record = json.loads(RAW.read_text(encoding="utf-8"))
    baseline = record["baseline"]
    selected = record["selected"]
    comparison = record["comparison"]

    assert baseline["tap_vector"] == [0, 0, 0, 0]
    assert selected["tap_vector"] == [-1, -1, 1, 1]
    assert record["configuration"]["tap_cost"] == 0.0
    assert comparison["objective_change"] < 0.0
    assert abs(comparison["branch_active_loss_change_mw"] + 0.245046116539136) < 1e-9
    assert comparison["branch_active_loss_change_fraction"] < -0.015
    assert comparison["pst_from_active_power_changes_mw"][0] > 10.0
    assert comparison["pst_from_active_power_changes_mw"][1] > 3.0
    assert comparison["pst_from_active_power_changes_mw"][2] < -10.0
    assert comparison["pst_from_active_power_changes_mw"][3] < -10.0
    assert selected["maximum_loading_ratio"] < 1.0


def test_case14_physical_objectives_match_frozen_primary_evidence():
    record = json.loads(RAW.read_text(encoding="utf-8"))
    primary = json.loads((
        ROOT
        / "results/experiments/"
        "pglib_case14_pst4_matched_cut_transfer_matrix_"
        "order2-face3-i19-r6-certificate-core4-native-current-3600s.json"
    ).read_text(encoding="utf-8"))

    assert abs(record["selected"]["objective"] - primary["upper_bound"]) < 1e-6
    assert abs(
        record["selected"]["objective"] - primary["truth_best_objective"]
    ) < 1e-9
    assert record["selected"]["tap_vector"] == primary["best_tap_vector"]
