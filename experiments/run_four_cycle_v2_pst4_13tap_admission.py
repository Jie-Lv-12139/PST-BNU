#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np

from four_cycle_pst13_support_v2 import (
    PST_BRANCH_INDICES,
    build_four_cycle_v2_study,
)
from pst_decomp.case14_congestion_protocol import ROOT
from run_four_cycle_pst4_13tap_admission import (
    ZERO,
    _ac_row,
    _physical,
    _sha256,
)
from run_four_cycle_pst4_13tap_order2_admission_v2 import _recovering_root_rank
from run_pst_cycle_identifiability_audit import _cycle_projection


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "four_cycle_v2_pst4_13tap_admission_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "four_cycle_v2_pst4_13tap_admission_training_v1.json"
)
TARGET = (5, 5, 5, 5)


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_V2_ADMISSION":
        raise ValueError("four-cycle V2 admission protocol is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"four-cycle V2 admission input drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("four-cycle V2 admission runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _empty_root(study):
    return {
        "strict_root_pass": False,
        "floor_status": "SKIPPED_AFTER_PHYSICAL_NO_GO",
        "floor_value": None,
        "anchor_count": 0,
        "cut_count": 0,
        "selector_width": study.selector_layout.width,
        "selector_block_sizes": list(study.selector_layout.block_sizes),
        "scale_rejected_cut_count": None,
        "max_dual_objective_gap": None,
        "max_dual_relative_gap": None,
        "max_anchor_dual_dominance_relative": None,
        "ranked_taps": [],
        "profile_attempt_counts": {},
        "profile_success_counts": {},
        "recovered_anchor_count": 0,
        "recovery_failures": [],
        "wall_seconds": 0.0,
    }


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite four-cycle V2 admission: {OUTPUT}")
    started = time.perf_counter()
    study = build_four_cycle_v2_study(
        loop_loads_mw=registration["network_design"]["loop_loads_mw"]
    )
    if tuple(PST_BRANCH_INDICES) != tuple(registration["pst_branch_indices"]):
        raise ValueError("four-cycle V2 PST placement drifted")

    projection = _cycle_projection(study.network, tuple(PST_BRANCH_INDICES))
    singular = np.linalg.svd(projection, compute_uv=False)
    projection_rank = int(np.linalg.matrix_rank(projection, tol=1e-9))
    projection_sigma = float(min(value for value in singular if value > 1e-9))

    ac_config = registration["original_ac_stage"]
    registered_taps = tuple(
        tuple(int(value) for value in tap)
        for tap in ac_config["registered_tap_vectors"]
    )
    ac_rows = tuple(_ac_row(study, tap, ac_config) for tap in registered_taps)
    ac_by_tap = {
        tuple(int(value) for value in row["tap_vector"]): row for row in ac_rows
    }
    zero = ac_by_tap[ZERO]
    target = ac_by_tap[TARGET]
    physical_far = tuple(
        row
        for row in ac_rows
        if _physical(row)
        and max(abs(int(value)) for value in row["tap_vector"])
        >= int(ac_config["minimum_far_tap_index"])
        and all(int(value) != 0 for value in row["tap_vector"])
    )
    selected = min(
        physical_far,
        key=lambda row: (float(row["objective"]), row["tap_vector"]),
        default=None,
    )
    improvement = (
        None
        if selected is None or not _physical(zero)
        else (float(zero["objective"]) - float(selected["objective"]))
        / abs(float(zero["objective"]))
    )
    inward = ac_by_tap.get((4, 4, 4, 4))
    outward = ac_by_tap.get((6, 6, 6, 6))
    neighbor_advantage = (
        None
        if selected is None or not _physical(inward) or not _physical(outward)
        else (
            min(float(inward["objective"]), float(outward["objective"]))
            - float(selected["objective"])
        )
        / min(float(inward["objective"]), float(outward["objective"]))
    )
    source_dispatch_lift = (
        None
        if selected is None or not _physical(zero)
        else float(selected["pg_mw"][0]) - float(zero["pg_mw"][0])
    )

    gate = registration["decision_gate"]
    physical_checks = {
        "four_independent_cycles": bool(
            study.network.cycle_rank == 4
            and projection_rank == 4
            and projection_sigma >= float(gate["minimum_projection_sigma"])
        ),
        "all_registered_ac_taps_physical": all(_physical(row) for row in ac_rows),
        "selected_registered_target": bool(
            selected is not None
            and tuple(int(value) for value in selected["tap_vector"]) == TARGET
        ),
        "material_original_ac_value": bool(
            improvement is not None
            and improvement >= float(gate["minimum_relative_improvement"])
        ),
        "target_beats_registered_neighbors": bool(
            neighbor_advantage is not None
            and neighbor_advantage >= float(gate["minimum_neighbor_advantage"])
        ),
        "material_dispatch_transfer": bool(
            source_dispatch_lift is not None
            and source_dispatch_lift >= float(gate["minimum_source_dispatch_lift_mw"])
        ),
    }
    root = (
        _recovering_root_rank(study, registration["root_order_stage"])
        if all(physical_checks.values())
        else _empty_root(study)
    )
    ranked = tuple(
        tuple(int(value) for value in tap) for tap in root["ranked_taps"]
    )
    root_rows = tuple(_ac_row(study, tap, ac_config) for tap in ranked)
    physical_ranked = tuple(
        (index + 1, tap, row)
        for index, (tap, row) in enumerate(zip(ranked, root_rows))
        if _physical(row)
    )
    far_ranked = tuple(
        item
        for item in physical_ranked
        if max(abs(value) for value in item[1])
        >= int(gate["minimum_far_tap_index"])
        and all(value != 0 for value in item[1])
    )
    best_root = min(
        physical_ranked,
        key=lambda item: (float(item[2]["objective"]), item[0]),
        default=None,
    )
    root_improvement = (
        None
        if best_root is None or not _physical(zero)
        else (float(zero["objective"]) - float(best_root[2]["objective"]))
        / abs(float(zero["objective"]))
    )
    root_gap = (
        None
        if best_root is None or root["floor_value"] is None
        else (float(best_root[2]["objective"]) - float(root["floor_value"]))
        / abs(float(best_root[2]["objective"]))
    )
    target_rank = next(
        (index + 1 for index, tap in enumerate(ranked) if tap == TARGET),
        None,
    )
    root_checks = {
        "strict_order2_root": bool(root["strict_root_pass"]),
        "clarabel_recovery_complete": not root["recovery_failures"],
        "root_first_candidate_physical": bool(
            physical_ranked and physical_ranked[0][0] == 1
        ),
        "root_physical_breadth": len(physical_ranked)
        >= int(gate["minimum_physical_root_candidate_count"]),
        "root_far_breadth": len(far_ranked)
        >= int(gate["minimum_physical_far_root_candidate_count"]),
        "registered_target_discovered": bool(
            target_rank is not None
            and target_rank <= int(gate["maximum_registered_target_rank"])
        ),
        "best_root_candidate_matches_target": bool(
            best_root is not None and best_root[1] == TARGET
        ),
        "material_far_value_discovered": bool(
            best_root is not None
            and root_improvement is not None
            and root_improvement >= float(gate["minimum_relative_improvement"])
        ),
        "order2_root_width": bool(
            root_gap is not None
            and root_gap <= float(gate["maximum_initial_root_gap"])
        ),
    }
    checks = {
        **physical_checks,
        **root_checks,
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "four_cycle_v2_pst4_13tap_admission_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_SEPARATE_PURE_V4_M_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "network_design": registration["network_design"],
        "network_metrics": {
            "bus_count": len(study.network.buses),
            "branch_count": len(study.network.branches),
            "generator_count": len(study.network.generators),
            "cycle_rank": study.network.cycle_rank,
            "cycle_projection_rank": projection_rank,
            "cycle_projection_minimum_singular_value": projection_sigma,
        },
        "pst_branch_indices": list(PST_BRANCH_INDICES),
        "tap_domain": registration["tap_domain"],
        "registered_ac_rows": list(ac_rows),
        "selected_registered_far_row": selected,
        "selected_registered_improvement_over_zero": improvement,
        "selected_neighbor_advantage": neighbor_advantage,
        "selected_source_dispatch_lift_mw": source_dispatch_lift,
        "order2_root": root,
        "root_ranked_ac_rows": list(root_rows),
        "physical_root_candidate_count": len(physical_ranked),
        "physical_far_root_candidate_count": len(far_ranked),
        "best_root_rank": None if best_root is None else best_root[0],
        "best_root_tap": None if best_root is None else list(best_root[1]),
        "best_root_objective": None if best_root is None else best_root[2]["objective"],
        "best_root_improvement_over_zero": root_improvement,
        "initial_root_gap_against_best_root_ac": root_gap,
        "registered_target_rank": target_rank,
        "checks": checks,
        "fixed_tap_ac_call_count": len(ac_rows) + len(root_rows),
        "root_call_count": int(all(physical_checks.values())),
        "cartesian_tap_vectors_materialized": 0,
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "screen_result": payload["screen_result"],
        "selected_registered_tap": None if selected is None else selected["tap_vector"],
        "selected_improvement": improvement,
        "selected_neighbor_advantage": neighbor_advantage,
        "best_root_tap": payload["best_root_tap"],
        "best_root_improvement": root_improvement,
        "initial_root_gap": root_gap,
        "registered_target_rank": target_rank,
        "physical_root_candidates": len(physical_ranked),
        "physical_far_root_candidates": len(far_ranked),
        "recovered_anchor_count": root["recovered_anchor_count"],
        "checks": checks,
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
