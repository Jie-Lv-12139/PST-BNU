#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from pathlib import Path

import highspy

from four_cycle_pst13_support import build_four_cycle_study
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_luo_master import (
    FactorizedMasterWorkspace,
    solve_factorized_master,
)
from pst_decomp.matpower_perspective import (
    PERSPECTIVE_SOLVER_RECOVERY_PROFILES,
    SOLVED_STATUSES,
    MatpowerPerspectiveRootFloor,
    _solve_perspective_floor,
    solve_matpower_perspective_recourse_cut,
)
from pst_decomp.matpower_perspective_anchors import factorized_perspective_anchors
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure
from run_four_cycle_pst4_13tap_admission import (
    ZERO,
    _ac_row,
    _dual_acceptable,
    _master_cuts,
    _physical,
    _sha256,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "four_cycle_pst4_13tap_order2_admission_v2_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "four_cycle_pst4_13tap_order2_admission_training_v2.json"
)


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_NUMERICAL_RECOVERY_RETRY":
        raise ValueError("four-cycle order-two recovery protocol is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"four-cycle order-two recovery input drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("four-cycle order-two recovery runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _training_rows(path: Path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = {
        tuple(int(value) for value in row["tap_vector"]): row
        for row in payload["registered_ac_rows"]
    }
    return payload, rows


def _recovering_root_rank(study, config):
    started = time.perf_counter()
    bounds = build_matpower_root_bounds(study)
    anchors = factorized_perspective_anchors(
        study.selector_layout,
        float(config["core_weight"]),
        int(config["anchor_interaction_order"]),
    )
    cuts = []
    profile_by_anchor = []
    failures = []
    profile_attempts = Counter()
    for anchor_index, anchor in enumerate(anchors):
        last_error = None
        for profile in PERSPECTIVE_SOLVER_RECOVERY_PROFILES:
            profile_attempts[profile] += 1
            try:
                cut = solve_matpower_perspective_recourse_cut(
                    study,
                    anchor,
                    bounds=bounds,
                    numerical_profile=profile,
                )
            except PerspectiveSolverFailure as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                continue
            cuts.append(cut)
            profile_by_anchor.append(profile)
            break
        else:
            failures.append({
                "anchor_index": anchor_index,
                "last_error": last_error,
            })
            break
        if (anchor_index + 1) % 50 == 0 or anchor_index + 1 == len(anchors):
            print(json.dumps({
                "stage": "order2_root",
                "completed_anchors": anchor_index + 1,
                "total_anchors": len(anchors),
                "recovered_anchor_count": sum(
                    profile != "default" for profile in profile_by_anchor
                ),
                "wall_seconds": time.perf_counter() - started,
            }), flush=True)

    if failures:
        return {
            "strict_root_pass": False,
            "floor_status": "NUMERICAL_RECOVERY_EXHAUSTED",
            "floor_value": None,
            "anchor_count": len(anchors),
            "cut_count": len(cuts),
            "selector_width": study.selector_layout.width,
            "selector_block_sizes": list(study.selector_layout.block_sizes),
            "scale_rejected_cut_count": None,
            "max_dual_objective_gap": None,
            "max_dual_relative_gap": None,
            "max_anchor_dual_dominance_relative": None,
            "ranked_taps": [],
            "profile_attempt_counts": dict(profile_attempts),
            "profile_success_counts": dict(Counter(profile_by_anchor)),
            "recovered_anchor_count": sum(
                profile != "default" for profile in profile_by_anchor
            ),
            "recovery_failures": failures,
            "wall_seconds": time.perf_counter() - started,
        }

    floor = MatpowerPerspectiveRootFloor(
        status="PASS",
        floor_value=_solve_perspective_floor(study.selector_layout, tuple(cuts)),
        selector_block_sizes=study.selector_layout.block_sizes,
        selector_width=study.selector_layout.width,
        anchor_count=len(anchors),
        local_copy_count=4 * study.selector_layout.width,
        cuts=tuple(cuts),
        max_dual_objective_gap=max(
            (cut.dual_objective_gap for cut in cuts),
            default=float("inf"),
        ),
    )
    accepted = tuple(_dual_acceptable(cut) for cut in floor.cuts)
    dominance = tuple(
        float(cut.value(cut.anchor) - cut.primal_objective)
        / float(cut.dual_scale)
        for cut in floor.cuts
    )
    strict = bool(
        floor.anchor_count == int(config["expected_anchor_count"])
        and floor.cut_count == int(config["expected_cut_count"])
        and floor.selector_width == int(config["expected_selector_width"])
        and list(floor.selector_block_sizes)
        == list(config["expected_selector_block_sizes"])
        and all(accepted)
        and max(dominance, default=float("inf"))
        <= float(config["maximum_anchor_dual_dominance_relative"])
        and {str(cut.solver_status) for cut in floor.cuts}.issubset(
            SOLVED_STATUSES
        )
    )
    ranked = []
    if strict:
        master_cuts = _master_cuts(floor)
        excluded = [ZERO]
        workspace = FactorizedMasterWorkspace(study, float(floor.floor_value))
        status = workspace._model.setOptionValue("small_matrix_value", 1e-12)
        if status != highspy.HighsStatus.kOk:
            raise ValueError("could not lower HiGHS small-matrix threshold")
        for _ in range(int(config["ranked_tap_count"])):
            solution = solve_factorized_master(
                study,
                master_cuts,
                float(floor.floor_value),
                excluded_tap_vectors=tuple(excluded),
                workspace=workspace,
            )
            if solution.status != "optimal":
                raise ValueError("four-cycle order-two root master became infeasible")
            tap = tuple(int(value) for value in solution.selected_tap_vector)
            ranked.append(tap)
            excluded.append(tap)
    return {
        "strict_root_pass": strict,
        "floor_status": "PASS" if strict else "SOLVER_WARNING",
        "floor_value": float(floor.floor_value),
        "anchor_count": int(floor.anchor_count),
        "cut_count": int(floor.cut_count),
        "selector_width": int(floor.selector_width),
        "selector_block_sizes": list(floor.selector_block_sizes),
        "scale_rejected_cut_count": len(accepted) - sum(accepted),
        "max_dual_objective_gap": max(
            (float(cut.dual_objective_gap) for cut in floor.cuts),
            default=float("inf"),
        ),
        "max_dual_relative_gap": max(
            (float(cut.dual_relative_gap) for cut in floor.cuts),
            default=float("inf"),
        ),
        "max_anchor_dual_dominance_relative": max(
            dominance,
            default=float("inf"),
        ),
        "ranked_taps": [list(tap) for tap in ranked],
        "profile_attempt_counts": dict(profile_attempts),
        "profile_success_counts": dict(Counter(profile_by_anchor)),
        "recovered_anchor_count": sum(
            profile != "default" for profile in profile_by_anchor
        ),
        "recovery_failures": failures,
        "wall_seconds": time.perf_counter() - started,
    }


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(
            f"refusing to overwrite four-cycle order-two recovery: {OUTPUT}"
        )
    started = time.perf_counter()
    study = build_four_cycle_study(
        load_mw_per_loop=float(registration["network_design"]["load_mw_per_loop"])
    )
    prior_path = ROOT / registration["prior_training"]["path"]
    prior, prior_rows = _training_rows(prior_path)
    zero = prior_rows[ZERO]
    registered_target = tuple(
        int(value) for value in registration["decision_gate"]["registered_target"]
    )
    target = prior_rows[registered_target]
    if prior["screen_result"] != "NO_GO":
        raise ValueError("order-one training boundary drifted")
    if not _physical(zero) or not _physical(target):
        raise ValueError("registered training comparator is not physical")

    root = _recovering_root_rank(study, registration["root_order_stage"])
    ranked = tuple(
        tuple(int(value) for value in tap) for tap in root["ranked_taps"]
    )
    ac_config = registration["original_ac_stage"]
    rows = tuple(_ac_row(study, tap, ac_config) for tap in ranked)
    physical = tuple(
        (index + 1, tap, row)
        for index, (tap, row) in enumerate(zip(ranked, rows))
        if _physical(row)
    )
    gate = registration["decision_gate"]
    far = tuple(
        item
        for item in physical
        if max(abs(value) for value in item[1])
        >= int(gate["minimum_far_tap_index"])
        and all(value != 0 for value in item[1])
    )
    best = min(
        physical,
        key=lambda item: (float(item[2]["objective"]), item[0]),
        default=None,
    )
    improvement = (
        None
        if best is None
        else (float(zero["objective"]) - float(best[2]["objective"]))
        / abs(float(zero["objective"]))
    )
    root_gap = (
        None
        if best is None or root["floor_value"] is None
        else (float(best[2]["objective"]) - float(root["floor_value"]))
        / abs(float(best[2]["objective"]))
    )
    target_rank = next(
        (index + 1 for index, tap in enumerate(ranked) if tap == registered_target),
        None,
    )
    target_root_objective = next(
        (
            float(row["objective"])
            for tap, row in zip(ranked, rows)
            if tap == registered_target and _physical(row)
        ),
        None,
    )
    target_objective_deviation = (
        None
        if target_root_objective is None
        else abs(target_root_objective - float(target["objective"]))
        / abs(float(target["objective"]))
    )
    checks = {
        "strict_order2_root": bool(root["strict_root_pass"]),
        "clarabel_recovery_complete": not root["recovery_failures"],
        "root_first_candidate_physical": bool(physical and physical[0][0] == 1),
        "root_physical_breadth": len(physical)
        >= int(gate["minimum_physical_root_candidate_count"]),
        "root_far_breadth": len(far)
        >= int(gate["minimum_physical_far_root_candidate_count"]),
        "registered_target_discovered": bool(
            target_rank is not None
            and target_rank <= int(gate["maximum_registered_target_rank"])
        ),
        "registered_target_reproduced": bool(
            target_objective_deviation is not None
            and target_objective_deviation
            <= float(gate["maximum_target_objective_relative_deviation"])
        ),
        "best_root_candidate_matches_target": bool(
            best is not None and best[1] == registered_target
        ),
        "material_far_value_discovered": bool(
            best is not None
            and improvement is not None
            and improvement >= float(gate["minimum_relative_improvement"])
            and max(abs(value) for value in best[1])
            >= int(gate["minimum_far_tap_index"])
            and all(value != 0 for value in best[1])
        ),
        "order2_root_width": bool(
            root_gap is not None
            and root_gap <= float(gate["maximum_initial_root_gap"])
        ),
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "four_cycle_pst4_13tap_order2_admission_training_v2",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_SEPARATE_PURE_V4_M_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "numerical_incident": registration["numerical_incident"],
        "prior_training": registration["prior_training"],
        "network_design": registration["network_design"],
        "tap_domain": registration["tap_domain"],
        "registered_zero_objective": float(zero["objective"]),
        "registered_target": list(registered_target),
        "registered_target_objective": float(target["objective"]),
        "order2_root": root,
        "root_ranked_ac_rows": list(rows),
        "physical_root_candidate_count": len(physical),
        "physical_far_root_candidate_count": len(far),
        "best_root_rank": None if best is None else best[0],
        "best_root_tap": None if best is None else list(best[1]),
        "best_root_objective": None if best is None else best[2]["objective"],
        "best_root_improvement_over_zero": improvement,
        "initial_root_gap_against_best_root_ac": root_gap,
        "registered_target_rank": target_rank,
        "registered_target_root_objective": target_root_objective,
        "registered_target_objective_relative_deviation": target_objective_deviation,
        "checks": checks,
        "fixed_tap_ac_call_count": len(rows),
        "root_call_count": 1,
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
        "best_root_tap": payload["best_root_tap"],
        "best_root_improvement": improvement,
        "initial_root_gap": root_gap,
        "registered_target_rank": target_rank,
        "physical_root_candidates": len(physical),
        "physical_far_root_candidates": len(far),
        "recovered_anchor_count": root["recovered_anchor_count"],
        "checks": checks,
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
