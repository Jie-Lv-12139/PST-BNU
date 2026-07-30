from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_13tap_profile_a_physical_mechanism_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_13tap_profile_a_physical_mechanism_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_registration_freezes_exactly_two_post_m_taps() -> None:
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    assert registration["status"] == "FROZEN_BEFORE_EXECUTION"
    assert registration["case"]["name"] == "pglib_opf_case30_ieee"
    assert registration["scenario"]["name"] == "congestion_profile_a"
    assert registration["pst"]["branch_indices"] == [0, 17]
    assert registration["pst"]["branch_endpoints"] == [[1, 2], [12, 15]]
    assert registration["pst"]["baseline_tap"] == [0, 0]
    assert registration["pst"]["selected_tap"] == [4, 0]
    assert registration["pst"]["selected_phase_degrees"] == [10.0, 0.0]
    assert registration["pst"]["direct_tap_cost"] == 0.0
    assert registration["solver"]["fixed_tap_solve_count"] == 2
    assert registration["solver"]["execution_order"] == [
        "baseline_zero",
        "selected_4_0",
    ]
    assert not registration["solver"]["fallback_or_retry_allowed"]
    firewall = registration["information_firewall"]
    assert firewall["post_M_only"]
    assert not firewall["tap_search_allowed"]
    assert not firewall["master_or_recourse_solve_allowed"]
    assert not firewall["spatial_tree_or_CGLP_allowed"]
    assert not firewall["screened_result_may_enter_M_B2_or_any_cut"]
    assert not firewall["project_or_case_closure_claimed"]
    assert _sha256(ROOT / registration["runner"]["path"]) == registration[
        "runner"
    ]["sha256"]
    for source in registration["frozen_inputs"]:
        assert _sha256(ROOT / source["path"]) == source["sha256"]


def test_result_is_interpretation_only_if_present() -> None:
    if not RESULT.exists():
        return
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    assert (
        result["claim_scope"]
        == "POST_M_FIXED_TAP_ORIGINAL_AC_PHYSICAL_INTERPRETATION_ONLY"
    )
    assert result["pst"]["baseline_tap"] == [0, 0]
    assert result["pst"]["selected_tap"] == [4, 0]
    assert result["mechanism_summary"]["interpretation_only"]
    assert not result["project_complete"]
    assert result["status"] in {
        "PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM",
        "PARTIAL_CASE30_PROFILE_A_PHYSICAL_MECHANISM",
    }
