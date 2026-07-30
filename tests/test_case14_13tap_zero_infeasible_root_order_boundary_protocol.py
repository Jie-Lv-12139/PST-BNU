from __future__ import annotations

import hashlib
import json
from pathlib import Path

from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _interpolate,
)
from pst_decomp.case14_congestion_protocol import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_root_order_boundary_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_root_order_boundary_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_registration_freezes_zero_infeasible_root_order_screen() -> None:
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    assert registration["status"] == "FROZEN_BEFORE_TRAINING_SCREEN"
    assert not registration["physical_scope"]["zero_tap_feasibility_required"]
    assert registration["physical_scope"]["exact_zero_infeasibility_allowed"]
    assert registration["pst"]["count"] == 4
    assert registration["pst"]["positions_per_pst"] == 13
    assert registration["pst"]["step_degrees"] == 2.5
    assert registration["pst"]["direct_tap_cost"] == 0.0
    assert registration["pst"]["cartesian_size_metadata_only"] == 28561
    assert not registration["pst"]["cartesian_domain_may_be_expanded"]
    assert registration["root_order_stage"]["expected_anchor_count"] == 53
    assert registration["root_order_stage"]["ranked_tap_count"] == 32
    assert not registration["information_firewall"]["root_ranking_reads_ac_truth"]
    assert not registration["information_firewall"]["master_may_run"]
    assert (
        registration["solver"]["maximum_total_original_ac_calls"]
        == registration["boundary_stage"]["maximum_original_ac_calls"]
        + registration["root_order_stage"]["maximum_original_ac_calls"]
    )
    for source in registration["source_freeze"]:
        assert _sha256(ROOT / source["path"]) == source["sha256"]


def test_interpolation_preserves_registered_endpoints() -> None:
    fresh = (0.5, 1.5, 2.0)
    anchor = (1.0, 1.0, 3.0)
    assert _interpolate(fresh, anchor, 0.0) == fresh
    assert _interpolate(fresh, anchor, 1.0) == anchor
    assert _interpolate(fresh, anchor, 0.5) == (0.75, 1.25, 2.5)


def test_result_remains_partial_if_present() -> None:
    if not RESULT.exists():
        return
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    assert result["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert not result["information_firewall"]["master_may_run"]
    assert result["screen_result"] in {
        "GO_INDEPENDENT_FORMAL_SCENARIO_PREREGISTRATION",
        "NO_GO",
    }
