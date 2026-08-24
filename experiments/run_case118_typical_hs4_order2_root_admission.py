#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path

from run_case118_api_pst4_13tap_active_load_root_reachability import (
    _dual_acceptable,
    _rank_taps,
)
from run_case118_pst4_13tap_active_only_tightness_atlas import (
    _active_only_study,
    _json_safe,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    PERSPECTIVE_SOLVER_RECOVERY_PROFILES,
    SOLVED_STATUSES,
    MatpowerPerspectiveRootFloor,
    _solve_perspective_floor,
    solve_matpower_perspective_recourse_cut,
)
from pst_decomp.matpower_perspective_anchors import factorized_perspective_anchors
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_typical_hs4_order2_root_admission_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_typical_hs4_order2_root_admission_v1.json"
)
ZERO = (0, 0, 0, 0)
_WORKER_STUDY = None
_WORKER_BOUNDS = None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_HS4_ORDER2_ADMISSION":
        raise ValueError("case118 HS4 order-two admission is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 HS4 order-two source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 HS4 order-two runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _init_anchor_worker(study, bounds):
    global _WORKER_STUDY, _WORKER_BOUNDS
    _WORKER_STUDY = study
    _WORKER_BOUNDS = bounds


def _solve_anchor(task):
    anchor_index, anchor = task
    attempts = []
    last_error = None
    for profile in PERSPECTIVE_SOLVER_RECOVERY_PROFILES:
        attempts.append(profile)
        try:
            cut = solve_matpower_perspective_recourse_cut(
                _WORKER_STUDY,
                anchor,
                bounds=_WORKER_BOUNDS,
                numerical_profile=profile,
            )
        except PerspectiveSolverFailure as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            continue
        except Exception as exc:  # pragma: no cover - worker boundary
            last_error = f"{type(exc).__name__}: {exc}"
            continue
        return {
            "anchor_index": anchor_index,
            "cut": cut,
            "successful_profile": profile,
            "attempted_profiles": attempts,
            "error": None,
        }
    return {
        "anchor_index": anchor_index,
        "cut": None,
        "successful_profile": None,
        "attempted_profiles": attempts,
        "error": last_error,
    }


def _parallel_order2_root(study, config):
    started = time.perf_counter()
    bounds = build_matpower_root_bounds(study)
    anchors = factorized_perspective_anchors(
        study.selector_layout,
        float(config["core_weight"]),
        int(config["anchor_interaction_order"]),
    )
    expected = int(config["expected_anchor_count"])
    if len(anchors) != expected:
        raise ValueError(f"order-two anchor count drifted: {len(anchors)} != {expected}")
    rows = [None] * len(anchors)
    completed = 0
    with ProcessPoolExecutor(
        max_workers=int(config["workers"]),
        mp_context=multiprocessing.get_context("spawn"),
        initializer=_init_anchor_worker,
        initargs=(study, bounds),
    ) as executor:
        futures = {
            executor.submit(_solve_anchor, item): item[0]
            for item in enumerate(anchors)
        }
        for future in as_completed(futures):
            row = future.result()
            rows[int(row["anchor_index"])] = row
            completed += 1
            if completed % int(config["progress_interval"]) == 0 or completed == len(anchors):
                print(json.dumps({
                    "stage": "case118_hs4_order2_root",
                    "completed_anchors": completed,
                    "total_anchors": len(anchors),
                    "failed_anchors": sum(
                        item is not None and item["cut"] is None for item in rows
                    ),
                    "wall_seconds": time.perf_counter() - started,
                }), flush=True)
    failures = [
        {
            "anchor_index": row["anchor_index"],
            "attempted_profiles": row["attempted_profiles"],
            "error": row["error"],
        }
        for row in rows
        if row["cut"] is None
    ]
    profile_attempts = Counter(
        profile for row in rows for profile in row["attempted_profiles"]
    )
    profile_successes = Counter(
        row["successful_profile"]
        for row in rows
        if row["successful_profile"] is not None
    )
    if failures:
        return None, {
            "strict_root_pass": False,
            "floor_status": "NUMERICAL_RECOVERY_EXHAUSTED",
            "anchor_count": len(anchors),
            "cut_count": len(anchors) - len(failures),
            "profile_attempt_counts": dict(profile_attempts),
            "profile_success_counts": dict(profile_successes),
            "recovery_failures": failures,
            "wall_seconds": time.perf_counter() - started,
        }
    cuts = tuple(row["cut"] for row in rows)
    floor = MatpowerPerspectiveRootFloor(
        status="PASS",
        floor_value=_solve_perspective_floor(study.selector_layout, cuts),
        selector_block_sizes=study.selector_layout.block_sizes,
        selector_width=study.selector_layout.width,
        anchor_count=len(anchors),
        local_copy_count=len(study.pst_devices) * study.selector_layout.width,
        cuts=cuts,
        max_dual_objective_gap=max(
            (cut.dual_objective_gap for cut in cuts),
            default=float("inf"),
        ),
    )
    accepted = tuple(_dual_acceptable(cut) for cut in cuts)
    dominance = tuple(
        float(cut.value(cut.anchor) - cut.primal_objective)
        / float(cut.dual_scale)
        for cut in cuts
    )
    strict = bool(
        floor.anchor_count == expected
        and floor.cut_count == int(config["expected_cut_count"])
        and floor.selector_width == int(config["expected_selector_width"])
        and list(floor.selector_block_sizes)
        == list(config["expected_selector_block_sizes"])
        and all(accepted)
        and max(dominance, default=float("inf"))
        <= float(config["maximum_anchor_dual_dominance_relative"])
        and {str(cut.solver_status) for cut in cuts}.issubset(SOLVED_STATUSES)
    )
    record = {
        "strict_root_pass": strict,
        "floor_status": "PASS" if strict else "SOLVER_WARNING",
        "floor_value": float(floor.floor_value),
        "anchor_count": int(floor.anchor_count),
        "cut_count": int(floor.cut_count),
        "selector_width": int(floor.selector_width),
        "selector_block_sizes": list(floor.selector_block_sizes),
        "scale_rejected_cut_count": len(accepted) - sum(accepted),
        "max_dual_objective_gap": max(
            (float(cut.dual_objective_gap) for cut in cuts),
            default=float("inf"),
        ),
        "max_dual_relative_gap": max(
            (float(cut.dual_relative_gap) for cut in cuts),
            default=float("inf"),
        ),
        "max_anchor_dual_dominance_relative": max(
            dominance,
            default=float("inf"),
        ),
        "profile_attempt_counts": dict(profile_attempts),
        "profile_success_counts": dict(profile_successes),
        "recovered_anchor_count": sum(
            row["successful_profile"] != "default" for row in rows
        ),
        "recovery_failures": [],
        "wall_seconds": time.perf_counter() - started,
    }
    return floor, record


def _solve_ac_candidate(task):
    registration, label, tap, warm = task
    try:
        study, _factors = _active_only_study(
            registration,
            registration["scenario"],
        )
        solver = registration["original_ac"]
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(solver["candidate_wall_seconds"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["threads_per_candidate"]),
            ),
            warm_start=warm,
        )
        return {
            "label": label,
            "tap_vector": list(tap),
            "result": asdict(result),
            "worker_error": None,
        }
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "label": label,
            "tap_vector": list(tap),
            "result": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }


def _physical(record, tolerance: float) -> bool:
    return bool(
        record is not None
        and record["status"]
        in {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"}
        and math.isfinite(float(record["objective"]))
        and float(record["max_power_balance_residual_mva"]) <= tolerance
        and float(record["max_limit_violation"]) <= tolerance
    )


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 HS4 order-two admission")
    registration, registration_sha = _load_registration()
    started = time.perf_counter()
    study, active_factors = _active_only_study(
        registration,
        registration["scenario"],
    )
    floor, root_record = _parallel_order2_root(study, registration["root"])
    ranked = ()
    zero_record = None
    evaluated = []
    if floor is not None and root_record["strict_root_pass"]:
        ranked = _rank_taps(
            study,
            floor,
            1.0,
            int(registration["root"]["ranked_tap_count"]),
        )
        root_record["ranked_taps"] = [list(tap) for tap in ranked]
        solver = registration["original_ac"]
        zero = solve_fixed_tap_acopf(
            study,
            ZERO,
            time_limit_seconds=float(solver["zero_wall_seconds"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["zero_threads"]),
            ),
        )
        zero_record = asdict(zero)
        tolerance = float(registration["gate"]["physical_tolerance"])
        if _physical(zero_record, tolerance):
            warm = MatpowerACOPFWarmStart(
                pg_mw=zero.pg_mw,
                qg_mvar=zero.qg_mvar,
                vm=zero.vm,
                va_deg=zero.va_deg,
            )
            tasks = tuple(
                (registration, f"root_rank_{index + 1}", tap, warm)
                for index, tap in enumerate(ranked)
            )
            with ProcessPoolExecutor(
                max_workers=min(
                    int(solver["candidate_workers"]),
                    len(tasks),
                ),
                mp_context=multiprocessing.get_context("spawn"),
            ) as executor:
                rows = tuple(executor.map(_solve_ac_candidate, tasks))
            for row in rows:
                physical = _physical(row["result"], tolerance)
                improvement = (
                    (float(zero.objective) - float(row["result"]["objective"]))
                    / abs(float(zero.objective))
                    if physical
                    else None
                )
                evaluated.append({
                    **row,
                    "original_ac_physical": physical,
                    "improvement_over_zero_fraction": improvement,
                })

    gate = registration["gate"]
    tolerance = float(gate["physical_tolerance"])
    zero_ok = _physical(zero_record, tolerance)
    root_gap = (
        (float(zero_record["objective"]) - float(root_record["floor_value"]))
        / abs(float(zero_record["objective"]))
        if zero_ok and root_record.get("floor_value") is not None
        else None
    )
    physical_rows = [row for row in evaluated if row["original_ac_physical"]]
    best = min(
        physical_rows,
        key=lambda row: float(row["result"]["objective"]),
        default=None,
    )
    checks = {
        "strict_order2_root": bool(root_record["strict_root_pass"]),
        "all_1067_order2_cuts_present": bool(
            root_record["anchor_count"] == int(registration["root"]["expected_anchor_count"])
            and root_record["cut_count"] == int(registration["root"]["expected_cut_count"])
        ),
        "numerical_recovery_complete": not root_record["recovery_failures"],
        "zero_original_ac_physical": zero_ok,
        "root_gap_within_gate": bool(
            root_gap is not None
            and root_gap <= float(gate["maximum_root_to_zero_gap_fraction"])
        ),
        "at_least_one_root_rank_original_ac_physical": best is not None,
        "root_rank_economic_alignment": bool(
            best is not None
            and best["improvement_over_zero_fraction"]
            >= float(gate["minimum_root_rank_improvement_fraction"])
        ),
        "root_rank_far": bool(
            best is not None
            and max(abs(value) for value in best["tap_vector"])
            >= int(gate["minimum_far_tap_index"])
        ),
        "candidate_worker_failures_zero": all(
            row["worker_error"] is None for row in evaluated
        ),
        "cartesian_domain_not_materialized": True,
        "zero_direct_tap_cost": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_typical_hs4_order2_root_admission_v1",
        "status": "GO_FREEZE_ORDER2_PURE_V4_M" if passed else "PARTIAL_NO_GO",
        "claim_status": "ORDER2_ROOT_ADMISSION_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "pressure_ray": registration["pressure_ray"],
        "scenario": registration["scenario"],
        "minimum_active_load_multiplier": min(active_factors),
        "maximum_active_load_multiplier": max(active_factors),
        "root": root_record,
        "zero_result": zero_record,
        "root_to_zero_gap_fraction": root_gap,
        "candidate_rows": evaluated,
        "best_root_rank_physical": best,
        "checks": checks,
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(_json_safe(payload), indent=2, sort_keys=True, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": payload["status"],
        "root": {
            "strict": root_record["strict_root_pass"],
            "floor": root_record.get("floor_value"),
            "gap": root_gap,
            "anchors": root_record["anchor_count"],
            "cuts": root_record["cut_count"],
            "failures": len(root_record["recovery_failures"]),
            "ranked_taps": root_record.get("ranked_taps", []),
        },
        "candidates": [
            {
                "tap": row["tap_vector"],
                "physical": row["original_ac_physical"],
                "improvement": row["improvement_over_zero_fraction"],
                "status": None if row["result"] is None else row["result"]["status"],
                "error": row["worker_error"],
            }
            for row in evaluated
        ],
        "checks": checks,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
