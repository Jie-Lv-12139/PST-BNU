#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

from case14_dc_congestion_support import solve_dc_opf
from run_case118_api_pst4_13tap_active_load_homotopy import _study
from run_case57_13tap_congestion_training import _cycle_projection_rank
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_solver_economic_placement_screen_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_solver_economic_placement_screen_v1.json"
)
TAPS = tuple(range(-6, 7))
STEP_DEGREES = 2.5


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_PLACEMENT_SCREEN":
        raise ValueError("case118 placement screen is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 placement screen source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 placement screen runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _nearest_tap(phase_degrees: float) -> int:
    return min(TAPS, key=lambda tap: (abs(STEP_DEGREES * tap - phase_degrees), abs(tap), tap))


def _dc_row(network, candidate):
    branches = tuple(int(value) for value in candidate["pst_branch_indices"])
    factors = (1.0,) * len(network.buses)
    continuous = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={branch: (-15.0, 15.0) for branch in branches},
    )
    phase_by_branch = dict(continuous.pst_shift_deg)
    tap = tuple(_nearest_tap(float(phase_by_branch[branch])) for branch in branches)
    discrete = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={
            branch: (STEP_DEGREES * value, STEP_DEGREES * value)
            for branch, value in zip(branches, tap)
        },
    )
    rank, sigma = _cycle_projection_rank(branches, network)
    return {
        "name": candidate["name"],
        "pst_branch_indices": list(branches),
        "solver_prior_branch_count": int(candidate["solver_prior_branch_count"]),
        "cycle_projection_rank": int(rank),
        "cycle_projection_minimum_singular_value": float(sigma),
        "continuous_status": continuous.status,
        "continuous_objective": float(continuous.objective),
        "continuous_phase_shifts_deg": [
            float(phase_by_branch[branch]) for branch in branches
        ],
        "rounded_tap_vector": list(tap),
        "rounded_phase_shifts_deg": [STEP_DEGREES * value for value in tap],
        "discrete_status": discrete.status,
        "discrete_objective": float(discrete.objective),
    }


def _solve_candidate(task):
    alpha, branches, tap, warm_start, wall_seconds, gap, threads = task
    try:
        result = solve_fixed_tap_acopf(
            _study(alpha, branches),
            tap,
            time_limit_seconds=wall_seconds,
            relative_gap_tolerance=gap,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=threads,
            ),
            warm_start=warm_start,
        )
        return {"result": asdict(result), "worker_error": None}
    except Exception as exc:  # pragma: no cover - process boundary
        return {
            "result": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }


def _physical(record, tolerance: float) -> bool:
    return bool(
        record is not None
        and record["status"] in {
            "OPTIMAL",
            "TIME_LIMIT_WITH_SOLUTION",
            "SUBOPTIMAL_WITH_SOLUTION",
        }
        and math.isfinite(float(record["objective"]))
        and float(record["max_power_balance_residual_mva"]) <= tolerance
        and float(record["max_limit_violation"]) <= tolerance
    )


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 placement screen")
    registration, registration_sha = _load_registration()
    alpha = float(registration["case"]["alpha"])
    candidates = tuple(registration["candidate_placements"])
    expected_names = tuple(registration["selection_rule"]["candidate_order"])
    if tuple(item["name"] for item in candidates) != expected_names:
        raise ValueError("case118 placement candidate order drifted")
    network = _study(
        alpha,
        tuple(candidates[0]["pst_branch_indices"]),
    ).network
    factors = (1.0,) * len(network.buses)
    zero_dc = solve_dc_opf(network, factors)
    if zero_dc.status != "OPTIMAL":
        raise ValueError("case118 zero DC reference is not optimal")
    dc_rows = [_dc_row(network, candidate) for candidate in candidates]
    for row in dc_rows:
        row["dc_improvement_fraction"] = (
            float(zero_dc.objective) - row["discrete_objective"]
        ) / abs(float(zero_dc.objective))

    selectable = [
        row for row in dc_rows
        if row["cycle_projection_rank"] == 4
        and row["continuous_status"] == "OPTIMAL"
        and row["discrete_status"] == "OPTIMAL"
        and max(abs(value) for value in row["rounded_tap_vector"]) >= 4
        and sum(value != 0 for value in row["rounded_tap_vector"]) >= 2
    ]
    solver_control_name = registration["selection_rule"]["mandatory_solver_control"]
    solver_control = next(row for row in selectable if row["name"] == solver_control_name)
    hybrid_count = int(registration["selection_rule"]["dc_hybrid_shortlist_count"])
    hybrids = sorted(
        (row for row in selectable if row["name"] != solver_control_name),
        key=lambda row: (
            -row["dc_improvement_fraction"],
            -row["solver_prior_branch_count"],
            -row["cycle_projection_minimum_singular_value"],
            expected_names.index(row["name"]),
        ),
    )
    shortlist = [solver_control, *hybrids[:hybrid_count]]

    solver = registration["original_ac_screen"]
    zero_study = _study(alpha, tuple(solver_control["pst_branch_indices"]))
    zero = solve_fixed_tap_acopf(
        zero_study,
        (0, 0, 0, 0),
        time_limit_seconds=float(solver["zero_wall_seconds"]),
        relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(solver["zero_threads"]),
        ),
    )
    warm = MatpowerACOPFWarmStart(
        pg_mw=zero.pg_mw,
        qg_mvar=zero.qg_mvar,
        vm=zero.vm,
        va_deg=zero.va_deg,
    )
    tasks = tuple(
        (
            alpha,
            tuple(row["pst_branch_indices"]),
            tuple(row["rounded_tap_vector"]),
            warm,
            float(solver["candidate_wall_seconds"]),
            float(solver["relative_gap_tolerance"]),
            int(solver["threads_per_candidate"]),
        )
        for row in shortlist
    )
    started = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=len(tasks),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        solved = tuple(executor.map(_solve_candidate, tasks))
    ac_wall_seconds = time.perf_counter() - started

    tolerance = float(registration["acceptance_gate"]["physical_tolerance"])
    zero_record = asdict(zero)
    zero_physical = _physical(zero_record, tolerance)
    ac_rows = []
    for dc, solved_row in zip(shortlist, solved):
        result = solved_row["result"]
        physical = _physical(result, tolerance)
        improvement = (
            (float(zero.objective) - float(result["objective"]))
            / abs(float(zero.objective))
            if physical else None
        )
        ac_rows.append({
            "name": dc["name"],
            "pst_branch_indices": dc["pst_branch_indices"],
            "solver_prior_branch_count": dc["solver_prior_branch_count"],
            "rounded_tap_vector": dc["rounded_tap_vector"],
            "dc_improvement_fraction": dc["dc_improvement_fraction"],
            "original_ac_physical": physical,
            "original_ac_improvement_fraction": improvement,
            "original_ac_result": result,
            "worker_error": solved_row["worker_error"],
        })

    gate = registration["acceptance_gate"]
    passing = [
        row for row in ac_rows
        if row["original_ac_physical"]
        and row["original_ac_improvement_fraction"]
        >= float(gate["minimum_economic_improvement_fraction"])
        and max(abs(value) for value in row["rounded_tap_vector"])
        >= int(gate["minimum_far_tap_index"])
        and sum(value != 0 for value in row["rounded_tap_vector"])
        >= int(gate["minimum_nonzero_pst_count"])
    ]
    passing.sort(key=lambda row: (
        -row["solver_prior_branch_count"],
        -row["original_ac_improvement_fraction"],
        expected_names.index(row["name"]),
    ))
    selected = passing[0] if passing else None
    checks = {
        "zero_original_ac_physical": zero_physical,
        "worker_failures_zero": all(row["worker_error"] is None for row in ac_rows),
        "at_least_one_material_solver_economic_placement": selected is not None,
        "selected_full_cycle_rank": bool(
            selected is not None
            and next(
                row["cycle_projection_rank"]
                for row in dc_rows if row["name"] == selected["name"]
            ) == 4
        ),
        "cartesian_domain_not_materialized": True,
        "zero_direct_tap_cost": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_solver_economic_placement_screen_v1",
        "status": "GO_FACTOR_ONLY_ROOT" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_SCREEN_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "zero_dc_objective": float(zero_dc.objective),
        "zero_original_ac_result": zero_record,
        "dc_rows": dc_rows,
        "dc_shortlist": [row["name"] for row in shortlist],
        "ac_rows": ac_rows,
        "selected_factor_only_profile": (
            None if selected is None else {
                "name": selected["name"],
                "alpha": alpha,
                "pst_branch_indices": selected["pst_branch_indices"],
                "tap_domain": list(TAPS),
                "tap_step_degrees": STEP_DEGREES,
                "direct_tap_cost": 0.0,
                "analytical_cartesian_count": 28_561,
                "cartesian_domain_may_be_materialized": False,
            }
        ),
        "checks": checks,
        "original_ac_batch_wall_seconds": ac_wall_seconds,
        "information_firewall": registration["information_firewall"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": payload["status"],
        "dc_shortlist": payload["dc_shortlist"],
        "selected_factor_only_profile": payload["selected_factor_only_profile"],
        "ac_summary": [
            {
                "name": row["name"],
                "pst_branch_indices": row["pst_branch_indices"],
                "tap_vector": row["rounded_tap_vector"],
                "physical": row["original_ac_physical"],
                "improvement_fraction": row["original_ac_improvement_fraction"],
            }
            for row in ac_rows
        ],
        "failed_checks": [name for name, value in checks.items() if not value],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
