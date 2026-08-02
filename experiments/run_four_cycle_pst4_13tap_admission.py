#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

import highspy
import numpy as np

from four_cycle_pst13_support import (
    PST_BRANCH_INDICES,
    build_four_cycle_study,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_kocuk import (
    KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE,
    KOCUK_DUAL_RELATIVE_GAP_TOLERANCE,
    build_matpower_root_bounds,
)
from pst_decomp.matpower_luo_master import (
    FactorizedMasterWorkspace,
    MatpowerMasterCut,
    solve_factorized_master,
)
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)
from run_pst_cycle_identifiability_audit import _cycle_projection


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "four_cycle_pst4_13tap_admission_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "four_cycle_pst4_13tap_admission_training_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ADMISSION":
        raise ValueError("four-cycle admission protocol is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"four-cycle admission input drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("four-cycle admission runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _finite_or_none(value):
    number = float(value)
    return number if math.isfinite(number) else None


def _ac_row(study, tap, config):
    started = time.perf_counter()
    try:
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(config["time_limit_seconds"]),
            relative_gap_tolerance=float(config["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(config["threads"]),
            ),
        )
    except Exception as exc:  # pragma: no cover - solver boundary
        return {
            "tap_vector": list(tap),
            "solver_status": "SOLVER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "physical_status": "PARTIAL",
            "worker_error": f"{type(exc).__name__}: {exc}",
            "wall_seconds": time.perf_counter() - started,
        }
    objective = _finite_or_none(result.objective)
    balance = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical = bool(
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= float(config["physical_tolerance"])
        and violation <= float(config["physical_tolerance"])
    )
    return {
        "tap_vector": list(tap),
        "solver_status": result.status,
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "physical_status": "PASS" if physical else "PARTIAL",
        "worker_error": None,
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "wall_seconds": time.perf_counter() - started,
        "pg_mw": list(result.pg_mw),
        "qg_mvar": list(result.qg_mvar),
        "vm": list(result.vm),
        "va_deg": list(result.va_deg),
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
    }


def _physical(row):
    return bool(row["physical_status"] == "PASS" and row["objective"] is not None)


def _dual_acceptable(cut):
    return bool(
        float(cut.dual_objective_gap)
        <= KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE
        or float(cut.dual_relative_gap)
        <= KOCUK_DUAL_RELATIVE_GAP_TOLERANCE
    )


def _canonical_selector_affine(cut, block_sizes):
    coefficients = list(float(value) for value in cut.coefficients)
    constant = float(cut.constant)
    start = 0
    for size in block_sizes:
        stop = start + int(size)
        shift = min(coefficients[start:stop])
        constant += shift
        for index in range(start, stop):
            coefficients[index] -= shift
        start = stop
    return tuple(coefficients), constant


def _master_cuts(floor):
    rows = []
    for cut in floor.cuts:
        coefficients, constant = _canonical_selector_affine(
            cut,
            floor.selector_block_sizes,
        )
        rows.append(MatpowerMasterCut(
            coefficients=coefficients,
            constant=constant,
            source="four_cycle_training_order1_perspective_root",
            selected_tap_vector=None,
            scenario_names=("four_cycle_training",),
            probabilities=(1.0,),
            cglp_certificate_count=0,
            max_cglp_certificate_residual=0.0,
            raw_dual_row_count=0,
            missing_dual_row_count=0,
        ))
    return tuple(rows)


def _root_rank(study, config):
    started = time.perf_counter()
    floor = build_matpower_perspective_root_floor(
        study,
        bounds=build_matpower_root_bounds(study),
        core_weight=float(config["core_weight"]),
        anchor_interaction_order=int(config["anchor_interaction_order"]),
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
        cuts = _master_cuts(floor)
        excluded = [ZERO]
        workspace = FactorizedMasterWorkspace(study, float(floor.floor_value))
        status = workspace._model.setOptionValue("small_matrix_value", 1e-12)
        if status != highspy.HighsStatus.kOk:
            raise ValueError("could not lower HiGHS small-matrix threshold")
        for _ in range(int(config["ranked_tap_count"])):
            solution = solve_factorized_master(
                study,
                cuts,
                float(floor.floor_value),
                excluded_tap_vectors=tuple(excluded),
                workspace=workspace,
            )
            if solution.status != "optimal":
                raise ValueError("four-cycle root master became infeasible")
            tap = tuple(int(value) for value in solution.selected_tap_vector)
            ranked.append(tap)
            excluded.append(tap)
    return {
        "strict_root_pass": strict,
        "floor_status": str(floor.status),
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
        "wall_seconds": time.perf_counter() - started,
    }


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite four-cycle admission: {OUTPUT}")
    load = float(registration["network_design"]["load_mw_per_loop"])
    study = build_four_cycle_study(load_mw_per_loop=load)
    if tuple(PST_BRANCH_INDICES) != tuple(registration["pst_branch_indices"]):
        raise ValueError("four-cycle PST placement drifted")
    started = time.perf_counter()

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
    physical_far = tuple(
        row for row in ac_rows
        if _physical(row)
        and max(abs(int(value)) for value in row["tap_vector"])
        >= int(ac_config["minimum_far_tap_index"])
        and all(int(value) != 0 for value in row["tap_vector"])
    )
    selected = min(
        physical_far,
        key=lambda row: (
            float(row["objective"]),
            max(abs(int(value)) for value in row["tap_vector"]),
            row["tap_vector"],
        ),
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

    root_config = registration["root_order_stage"]
    root = _root_rank(study, root_config)
    ranked = tuple(tuple(int(value) for value in tap) for tap in root["ranked_taps"])
    root_ac_rows = tuple(_ac_row(study, tap, ac_config) for tap in ranked)
    physical_ranked = tuple(
        (index + 1, tap, row)
        for index, (tap, row) in enumerate(zip(ranked, root_ac_rows))
        if _physical(row)
    )
    far_ranked = tuple(
        item for item in physical_ranked
        if max(abs(value) for value in item[1])
        >= int(root_config["minimum_far_tap_index"])
        and all(value != 0 for value in item[1])
    )
    best_root = min(
        physical_ranked,
        key=lambda item: float(item[2]["objective"]),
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
        if best_root is None
        else (float(best_root[2]["objective"]) - float(root["floor_value"]))
        / abs(float(best_root[2]["objective"]))
    )

    gate = registration["decision_gate"]
    checks = {
        "four_independent_cycles": bool(
            study.network.cycle_rank == 4
            and projection_rank == 4
            and projection_sigma >= float(gate["minimum_projection_sigma"])
        ),
        "all_registered_ac_taps_physical": all(_physical(row) for row in ac_rows),
        "selected_far_all_four_active": bool(
            selected is not None
            and max(abs(int(value)) for value in selected["tap_vector"])
            >= int(gate["minimum_far_tap_index"])
            and all(int(value) != 0 for value in selected["tap_vector"])
        ),
        "material_original_ac_value": bool(
            improvement is not None
            and improvement >= float(gate["minimum_relative_improvement"])
        ),
        "far_beats_registered_neighbors": bool(
            neighbor_advantage is not None
            and neighbor_advantage >= float(gate["minimum_neighbor_advantage"])
        ),
        "material_dispatch_transfer": bool(
            source_dispatch_lift is not None
            and source_dispatch_lift >= float(gate["minimum_source_dispatch_lift_mw"])
        ),
        "strict_order1_root": bool(root["strict_root_pass"]),
        "root_first_candidate_physical": bool(
            physical_ranked and physical_ranked[0][0] == 1
        ),
        "root_physical_breadth": len(physical_ranked)
        >= int(gate["minimum_physical_root_candidate_count"]),
        "root_far_breadth": len(far_ranked)
        >= int(gate["minimum_physical_far_root_candidate_count"]),
        "root_discovers_material_nonzero_value": bool(
            best_root is not None
            and root_improvement is not None
            and root_improvement >= float(gate["minimum_relative_improvement"])
            and max(abs(value) for value in best_root[1])
            >= int(gate["minimum_far_tap_index"])
            and all(value != 0 for value in best_root[1])
        ),
        "initial_root_width": bool(
            root_gap is not None
            and root_gap <= float(gate["maximum_initial_root_gap"])
        ),
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "four_cycle_pst4_13tap_admission_training_v1",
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
        "order1_root": root,
        "root_ranked_ac_rows": list(root_ac_rows),
        "physical_root_candidate_count": len(physical_ranked),
        "physical_far_root_candidate_count": len(far_ranked),
        "best_root_rank": None if best_root is None else best_root[0],
        "best_root_tap": None if best_root is None else list(best_root[1]),
        "best_root_objective": None if best_root is None else best_root[2]["objective"],
        "best_root_improvement_over_zero": root_improvement,
        "initial_root_gap_against_best_root_ac": root_gap,
        "checks": checks,
        "fixed_tap_ac_call_count": len(ac_rows) + len(root_ac_rows),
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
        "selected_registered_tap": None if selected is None else selected["tap_vector"],
        "selected_improvement": improvement,
        "best_root_tap": payload["best_root_tap"],
        "best_root_improvement": root_improvement,
        "initial_root_gap": root_gap,
        "physical_root_candidates": len(physical_ranked),
        "physical_far_root_candidates": len(far_ranked),
        "checks": checks,
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
