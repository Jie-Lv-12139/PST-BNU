#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import highspy

from run_case118_api_pst4_13tap_active_load_homotopy import _study
from run_case57_13tap_continuation_training_v2 import _row, _warm_start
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


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_api_pst4_13tap_active_load_root_reachability_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments"
    / "case118_api_pst4_13tap_active_load_root_reachability_execution_amendment_v2.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_api_pst4_13tap_active_load_root_reachability_training_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str, str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_DIAGNOSTIC":
        raise ValueError("case118 root-reachability protocol is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 reachability input drifted: {path}")
    registration_sha = hashlib.sha256(raw).hexdigest()
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_SECOND_NUMERIC_CORRECTED_EXECUTION":
        raise ValueError("case118 reachability amendment is not frozen")
    if amendment["preregistration_sha256"] != registration_sha:
        raise ValueError("case118 reachability preregistration drifted")
    incident = ROOT / amendment["incident_path"]
    if _sha256(incident) != amendment["incident_sha256"]:
        raise ValueError("case118 reachability incident record drifted")
    if _sha256(Path(__file__)) != amendment["corrected_runner_sha256"]:
        raise ValueError("case118 corrected reachability runner drifted")
    return (
        registration,
        registration_sha,
        hashlib.sha256(amendment_raw).hexdigest(),
    )


def _dual_acceptable(cut) -> bool:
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


def _master_cuts(floor, alpha: float) -> tuple[MatpowerMasterCut, ...]:
    scenario = f"case118_active_alpha_{alpha:.2f}_reachability"
    rows = []
    for cut in floor.cuts:
        coefficients, constant = _canonical_selector_affine(
            cut,
            floor.selector_block_sizes,
        )
        rows.append(MatpowerMasterCut(
            coefficients=coefficients,
            constant=constant,
            source="training_order1_perspective_root",
            selected_tap_vector=None,
            scenario_names=(scenario,),
            probabilities=(1.0,),
            cglp_certificate_count=0,
            max_cglp_certificate_residual=0.0,
            raw_dual_row_count=0,
            missing_dual_row_count=0,
        ))
    return tuple(rows)


def _rank_taps(study, floor, alpha: float, count: int):
    cuts = _master_cuts(floor, alpha)
    excluded = [ZERO]
    ranked = []
    workspace = FactorizedMasterWorkspace(study, float(floor.floor_value))
    option_status = workspace._model.setOptionValue(
        "small_matrix_value",
        1e-12,
    )
    if option_status != highspy.HighsStatus.kOk:
        raise ValueError("could not lower HiGHS small-matrix threshold")
    for _ in range(int(count)):
        solution = solve_factorized_master(
            study,
            cuts,
            float(floor.floor_value),
            excluded_tap_vectors=tuple(excluded),
            workspace=workspace,
        )
        if solution.status != "optimal":
            raise ValueError("case118 reachability master became infeasible")
        tap = tuple(int(value) for value in solution.selected_tap_vector)
        if tap in excluded:
            raise ValueError("case118 reachability master repeated a tap")
        ranked.append(tap)
        excluded.append(tap)
    return tuple(ranked)


def _root_and_rank(alpha, branches, algorithm):
    started = time.perf_counter()
    study = _study(float(alpha), branches)
    floor = build_matpower_perspective_root_floor(
        study,
        bounds=build_matpower_root_bounds(study),
        core_weight=float(algorithm["core_weight"]),
        anchor_interaction_order=int(algorithm["anchor_interaction_order"]),
    )
    accepted = tuple(_dual_acceptable(cut) for cut in floor.cuts)
    anchor_relative = tuple(
        float(cut.value(cut.anchor) - cut.primal_objective)
        / float(cut.dual_scale)
        for cut in floor.cuts
    )
    strict = bool(
        floor.anchor_count == int(algorithm["expected_anchor_count"])
        and floor.cut_count == int(algorithm["expected_cut_count"])
        and floor.selector_width == int(algorithm["expected_selector_width"])
        and list(floor.selector_block_sizes)
        == list(algorithm["expected_selector_block_sizes"])
        and all(accepted)
        and max(anchor_relative, default=float("inf"))
        <= float(algorithm["maximum_anchor_dual_dominance_relative"])
        and {str(cut.solver_status) for cut in floor.cuts}.issubset(
            SOLVED_STATUSES
        )
    )
    ranked = (
        _rank_taps(
            study,
            floor,
            float(alpha),
            int(algorithm["ranked_tap_count"]),
        )
        if strict
        else ()
    )
    return {
        "alpha": float(alpha),
        "status": str(floor.status),
        "strict_root_pass": strict,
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
            anchor_relative,
            default=float("inf"),
        ),
        "ranked_taps": [list(tap) for tap in ranked],
        "wall_seconds": time.perf_counter() - started,
    }


def _solve_task(task):
    (
        stage,
        alpha,
        branches,
        tap,
        warm,
        time_limit,
        relative_gap,
        solution_limit,
    ) = task
    label = f"alpha_{float(alpha):.2f}_{stage}_{'_'.join(map(str, tap))}"
    try:
        result = solve_fixed_tap_acopf(
            _study(float(alpha), branches),
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(relative_gap),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                solution_limit=solution_limit,
                threads=1,
            ),
            warm_start=warm,
        )
    except Exception as exc:  # pragma: no cover - process boundary
        return {
            "profile_name": label,
            "alpha": float(alpha),
            "stage": stage,
            "pst_branch_indices": list(branches),
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": 0.0,
            "physical_status": "PARTIAL",
            "pg_mw": [],
            "qg_mvar": [],
            "vm": [],
            "va_deg": [],
            "branch_from_mva": [],
            "branch_to_mva": [],
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }
    row = _row(label, branches, tap, result)
    row["alpha"] = float(alpha)
    row["stage"] = stage
    return row


def _parallel(tasks, workers):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_task, ordered))


def _physical(row) -> bool:
    return bool(row["physical_status"] == "PASS" and row["objective"] is not None)


def _zero_rows(ac_payload, alphas):
    rows = {}
    for alpha in alphas:
        profile = next(
            item
            for item in ac_payload["profiles"]
            if abs(float(item["alpha"]) - float(alpha)) <= 1e-12
        )
        zero = profile["zero"]
        if not _physical(zero):
            raise ValueError(f"case118 alpha {alpha} zero row is not physical")
        rows[float(alpha)] = zero
    return rows


def _polish_selection(ranked, rows_by_tap, maximum):
    physical = tuple(tap for tap in ranked if _physical(rows_by_tap[tap]))
    earliest = physical[:3]
    far = tuple(tap for tap in physical if max(abs(value) for value in tap) >= 4)[:3]
    return tuple(dict.fromkeys((*earliest, *far)))[: int(maximum)]


def main() -> int:
    registration, registration_sha, amendment_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite reachability result: {OUTPUT}")
    alphas = tuple(float(value) for value in registration["alphas"])
    branches = tuple(int(value) for value in registration["pst_branch_indices"])
    algorithm = registration["root_order_stage"]
    solver = registration["original_ac_stage"]
    started = time.perf_counter()

    root_rows = tuple(
        _root_and_rank(alpha, branches, algorithm) for alpha in alphas
    )
    ac_source = registration["source_artifacts"]["ac_admission"]
    ac_payload = json.loads((ROOT / ac_source["path"]).read_text(encoding="utf-8"))
    zero_by_alpha = _zero_rows(ac_payload, alphas)

    screening_tasks = []
    for root in root_rows:
        if not root["strict_root_pass"]:
            continue
        alpha = float(root["alpha"])
        warm = _warm_start(zero_by_alpha[alpha])
        screening_tasks.extend(
            (
                "feasibility",
                alpha,
                branches,
                tuple(int(value) for value in tap),
                warm,
                float(solver["feasibility_time_limit_seconds"]),
                float(solver["feasibility_relative_gap_tolerance"]),
                1,
            )
            for tap in root["ranked_taps"]
        )
    screening_rows = _parallel(screening_tasks, solver["workers"])
    screening_by_key = {
        (float(row["alpha"]), tuple(int(value) for value in row["tap_vector"])): row
        for row in screening_rows
    }

    polish_tasks = []
    selected_for_polish = {}
    for root in root_rows:
        alpha = float(root["alpha"])
        ranked = tuple(tuple(int(value) for value in tap) for tap in root["ranked_taps"])
        rows_by_tap = {
            tap: screening_by_key[(alpha, tap)] for tap in ranked
        }
        selected = _polish_selection(
            ranked,
            rows_by_tap,
            int(solver["maximum_polish_taps_per_alpha"]),
        )
        selected_for_polish[alpha] = selected
        for tap in selected:
            polish_tasks.append((
                "polish",
                alpha,
                branches,
                tap,
                _warm_start(rows_by_tap[tap]),
                float(solver["polish_time_limit_seconds"]),
                float(solver["polish_relative_gap_tolerance"]),
                None,
            ))
    polish_rows = _parallel(polish_tasks, solver["workers"])
    polish_by_key = {
        (float(row["alpha"]), tuple(int(value) for value in row["tap_vector"])): row
        for row in polish_rows
    }

    profile_records = []
    for root in root_rows:
        alpha = float(root["alpha"])
        ranked = tuple(tuple(int(value) for value in tap) for tap in root["ranked_taps"])
        rows = tuple(screening_by_key[(alpha, tap)] for tap in ranked)
        physical = tuple(tap for tap, row in zip(ranked, rows) if _physical(row))
        far = tuple(tap for tap in physical if max(abs(value) for value in tap) >= 4)
        first_rank = next(
            (index + 1 for index, tap in enumerate(ranked) if tap in physical),
            None,
        )
        polished = tuple(
            polish_by_key[(alpha, tap)] for tap in selected_for_polish[alpha]
        )
        physical_polished = tuple(row for row in polished if _physical(row))
        best_polished = min(
            physical_polished,
            key=lambda row: float(row["objective"]),
            default=None,
        )
        zero_objective = float(zero_by_alpha[alpha]["objective"])
        improvement = (
            None
            if best_polished is None
            else (zero_objective - float(best_polished["objective"]))
            / abs(zero_objective)
        )
        profile_records.append({
            "alpha": alpha,
            "root": root,
            "zero_original_ac_objective": zero_objective,
            "ranked_candidate_count": len(ranked),
            "physical_candidate_count": len(physical),
            "physical_candidate_fraction": len(physical) / max(1, len(ranked)),
            "physical_far_candidate_count": len(far),
            "first_physical_rank": first_rank,
            "physical_ranked_taps": [list(tap) for tap in physical],
            "physical_far_ranked_taps": [list(tap) for tap in far],
            "screening_rows": list(rows),
            "polish_selection": [list(tap) for tap in selected_for_polish[alpha]],
            "polish_rows": list(polished),
            "best_polished_tap": (
                None if best_polished is None else best_polished["tap_vector"]
            ),
            "best_polished_objective": (
                None if best_polished is None else best_polished["objective"]
            ),
            "best_polished_improvement_over_zero": improvement,
        })

    by_alpha = {float(row["alpha"]): row for row in profile_records}
    candidate = by_alpha[float(registration["candidate_alpha"])]
    control = by_alpha[float(registration["control_alpha"])]
    gate = registration["decision_gate"]
    worker_failures = sum(
        row["worker_error"] is not None for row in (*screening_rows, *polish_rows)
    )
    checks = {
        "both_order1_roots_strict": all(
            bool(row["root"]["strict_root_pass"]) for row in profile_records
        ),
        "candidate_first_physical_early": (
            candidate["first_physical_rank"] is not None
            and candidate["first_physical_rank"]
            <= int(gate["maximum_first_physical_rank"])
        ),
        "candidate_physical_breadth": (
            candidate["physical_candidate_count"]
            >= int(gate["minimum_physical_candidate_count"])
        ),
        "candidate_far_breadth": (
            candidate["physical_far_candidate_count"]
            >= int(gate["minimum_physical_far_candidate_count"])
        ),
        "candidate_material_polished_value": (
            candidate["best_polished_improvement_over_zero"] is not None
            and candidate["best_polished_improvement_over_zero"]
            >= float(gate["minimum_polished_improvement_over_zero"])
        ),
        "candidate_breadth_exceeds_failed_control": (
            candidate["physical_candidate_count"]
            >= control["physical_candidate_count"]
            + int(gate["minimum_physical_count_advantage_over_control"])
        ),
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": _study(alphas[0], branches).tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": (
            "case118_api_pst4_13tap_active_load_root_reachability_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_ALPHA0P60_SEPARATE_M_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "research_question": registration["research_question"],
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
        "pst_branch_indices": list(branches),
        "tap_domain": registration["tap_domain"],
        "profile_records": profile_records,
        "checks": checks,
        "worker_failure_count": worker_failures,
        "original_ac_call_count": len(screening_rows) + len(polish_rows),
        "root_call_count": len(root_rows),
        "master_logical_solve_count": sum(
            int(row["ranked_candidate_count"]) for row in profile_records
        ),
        "cartesian_tap_vectors_materialized": 0,
        "failed_m_reference": registration["source_artifacts"]["failed_m"],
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
        "checks": checks,
        "profiles": [
            {
                "alpha": row["alpha"],
                "physical_candidate_count": row["physical_candidate_count"],
                "physical_far_candidate_count": row["physical_far_candidate_count"],
                "first_physical_rank": row["first_physical_rank"],
                "best_polished_tap": row["best_polished_tap"],
                "best_polished_improvement_over_zero": (
                    row["best_polished_improvement_over_zero"]
                ),
            }
            for row in profile_records
        ],
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
