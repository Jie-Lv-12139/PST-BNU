from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/experiments"
EXPERIMENTS = ROOT / "experiments"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _assert_training_no_go(record: dict) -> None:
    assert record["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert record["screen_result"] == "NO_GO"
    assert record["selected_candidate"] is None
    assert record["worker_failure_count"] == 0
    firewall = record["information_firewall"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]
    assert not firewall["training_truth_may_enter_formal_master"]


def test_zero_optional_screening_series_preserves_the_information_firewall():
    paths = (
        RESULTS
        / "case14_13tap_zero_optional_fixed_total_corridor_training_v1.json",
        RESULTS
        / "case14_13tap_zero_optional_high_pf_transfer_training_v1.json",
        RESULTS
        / "case14_13tap_zero_optional_economic_boundary_training_v1.json",
        RESULTS
        / "case14_13tap_zero_infeasible_sentinel_atlas_training_v1.json",
    )
    for path in paths:
        _assert_training_no_go(_load(path))


def test_zero_optional_preregistration_source_hashes_are_current():
    registrations = (
        "case14_13tap_zero_optional_fixed_total_corridor_preregistration.json",
        "case14_13tap_zero_optional_high_pf_transfer_preregistration.json",
        "case14_13tap_zero_optional_economic_boundary_preregistration.json",
        "case14_13tap_zero_infeasible_sentinel_atlas_preregistration.json",
    )
    for name in registrations:
        registration = _load(EXPERIMENTS / name)
        for source in registration["source_freeze"]:
            assert _sha256(ROOT / source["path"]) == source["sha256"]


def test_low_total_and_economic_screens_stop_before_blind_master_runs():
    fixed = _load(
        RESULTS
        / "case14_13tap_zero_optional_fixed_total_corridor_training_v1.json"
    )
    assert fixed["profile_count"] == 110
    assert fixed["exact_zero_infeasible_profile_count"] == 76
    assert fixed["probe_call_count"] == 525
    assert not fixed["selected_probe_candidates"]
    assert not fixed["root_compatibility_records"]

    high_pf = _load(
        RESULTS
        / "case14_13tap_zero_optional_high_pf_transfer_training_v1.json"
    )
    assert high_pf["dc_profile_count"] == 135
    assert high_pf["dc_zero_infeasible_count"] == 0
    assert high_pf["ac_call_count"] == 0
    assert not high_pf["root_compatibility_records"]

    economic = _load(
        RESULTS
        / "case14_13tap_zero_optional_economic_boundary_training_v1.json"
    )
    assert economic["probe_call_count"] == 699
    assert not [
        row
        for row in economic["probe_records"]
        if row["training_probe_pass"]
    ]
    assert not economic["root_compatibility_records"]


def test_sentinel_atlas_finds_restoration_but_rejects_master_compatibility():
    atlas = _load(
        RESULTS
        / "case14_13tap_zero_infeasible_sentinel_atlas_training_v1.json"
    )
    assert atlas["exact_zero_infeasible_profile_count"] == 76
    assert atlas["sentinel_family_count"] == 3
    assert atlas["ac_call_count"] == 1140
    restorations = [
        row for row in atlas["atlas_records"] if row["atlas_pass"]
    ]
    assert len(restorations) == 5
    roots = atlas["root_compatibility_records"]
    assert len(roots) == 3
    assert not any(row["candidate_pass"] for row in roots)
    strict_widths = sorted(
        row["initial_root_relative_width"]
        for row in roots
        if row["root"]["status"] == "PASS"
    )
    assert len(strict_widths) == 2
    assert abs(strict_widths[0] - 0.3415773132638891) <= 1e-12
    assert abs(strict_widths[1] - 0.4248875080311878) <= 1e-12


def test_supplement_reports_restoration_as_a_negative_boundary():
    supplement = (
        ROOT / "manuscript/pst_kocuk_luo_tpwrs_supplement.tex"
    ).read_text(encoding="utf-8")
    normalized = " ".join(supplement.split())
    assert "76 such frozen load profiles" in normalized
    assert "1140 original-AC solves found five genuine" in normalized
    assert "34.16\\% and 42.49\\%" in normalized
    assert "none was supplied to M" in normalized
