from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from experiments.run_case14_13tap_bus3_corridor_alignment import (
    _profile_factors,
)
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_bus3_corridor_alignment_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_bus3_corridor_alignment_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_registration_freezes_bus3_alignment_funnel() -> None:
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    assert registration["status"] == "FROZEN_BEFORE_TRAINING_FUNNEL"
    assert not registration["physical_scope"]["zero_tap_feasibility_required"]
    assert registration["pst"]["count"] == 4
    assert registration["pst"]["positions_per_pst"] == 13
    assert registration["pst"]["root_aligned_far_tap"] == [0, 0, -6, 0]
    assert registration["pst"]["direct_tap_cost"] == 0.0
    assert not registration["pst"]["cartesian_domain_may_be_expanded"]
    grid = registration["training_grid"]
    assert grid["profile_count"] == (
        len(grid["total_scales"]) * len(grid["transfer_shares"])
    )
    assert registration["dc_stage"]["maximum_dc_solves"] == 2 * grid[
        "profile_count"
    ]
    assert registration["root_order_stage"]["maximum_root_anchor_solves"] == (
        registration["root_order_stage"]["maximum_root_count"]
        * registration["root_order_stage"]["expected_anchor_count"]
    )
    assert not registration["information_firewall"]["master_may_run"]
    assert not registration["information_firewall"]["root_ranking_reads_ac_truth"]
    for source in registration["source_freeze"]:
        assert _sha256(ROOT / source["path"]) == source["sha256"]


def test_bus3_transfer_preserves_active_load_before_scale() -> None:
    network = load_case14_network()
    base_total = sum(bus.pd_mw for bus in network.buses)
    for scale in (1.1, 1.3, 1.5):
        for share in (0.1, 0.3, 0.5):
            factors = _profile_factors(
                network,
                total_scale=scale,
                transfer_share=share,
            )
            total = sum(
                bus.pd_mw * factors[index]
                for index, bus in enumerate(network.buses)
            )
            assert math.isclose(total, scale * base_total, abs_tol=1e-9)
            assert all(value > 0.0 for value in factors)


def test_result_remains_partial_if_present() -> None:
    if not RESULT.exists():
        return
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    assert result["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert not result["information_firewall"]["master_may_run"]
    assert not result["noncartesian_check"]["cartesian_domain_materialized"]
    assert result["screen_result"] in {
        "GO_INDEPENDENT_FORMAL_SCENARIO_PREREGISTRATION",
        "NO_GO",
    }
