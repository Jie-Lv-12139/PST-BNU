from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_root_compatibility_atlas_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_root_compatibility_atlas_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_registration_freezes_bounded_root_atlas() -> None:
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    assert registration["status"] == "FROZEN_BEFORE_ROOT_ATLAS"
    assert not registration["physical_scope"]["zero_tap_feasibility_required"]
    assert registration["pst"]["count"] == 4
    assert registration["pst"]["positions_per_pst"] == 13
    assert registration["pst"]["direct_tap_cost"] == 0.0
    assert not registration["pst"]["cartesian_domain_may_be_expanded"]
    weights = registration["atlas"]["weights"]
    assert weights == [round(0.4 + 0.05 * index, 2) for index in range(13)]
    assert registration["atlas"]["new_root_count"] == len(weights)
    assert (
        registration["atlas"]["maximum_new_clarabel_anchor_solves"]
        == len(weights)
        * registration["root_order_stage"]["expected_anchor_count"]
    )
    assert registration["root_order_stage"]["expected_anchor_count"] == 53
    assert not registration["information_firewall"]["master_may_run"]
    assert not registration["information_firewall"][
        "root_selection_reads_ranked_ac_truth"
    ]
    for source in registration["source_freeze"]:
        assert _sha256(ROOT / source["path"]) == source["sha256"]


def test_predecessor_certifies_every_atlas_weight_zero_infeasible() -> None:
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    predecessor = json.loads(
        (ROOT / registration["predecessor"]["path"]).read_text(
            encoding="utf-8"
        )
    )
    zero_infeasible = {
        float(row["interpolation_weight"])
        for row in predecessor["boundary_records"]
        if row["zero_exact_infeasible"]
    }
    assert set(registration["atlas"]["weights"]).issubset(zero_infeasible)
    assert registration["predecessor"]["boundary_weight"] in zero_infeasible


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
