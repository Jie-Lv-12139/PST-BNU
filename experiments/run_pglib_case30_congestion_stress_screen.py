#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from pst_decomp.luo_mehrotra_decomposition import solve_worst_case_distribution
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_congestion_stress import (
    CongestionStressGeneratorConfig,
    build_congestion_stress_scenario_set,
)
from pst_decomp.matpower_network import PSTDevice
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


DEFAULT_REFERENCE = Path(
    "results/experiments/pglib_case30_pst2_comparators_pilot.json"
)
DEFAULT_OUTPUT = Path(
    "results/experiments/"
    "pglib_case30_pst2_congestion_stress_ac_screen-s1710.json"
)
RADII = (0.0, 0.05, 0.1, 0.2)
PHYSICAL_TOLERANCE = 1e-6
MINIMUM_SCREEN_MARGIN = 5e-3


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the bounded case30 congestion-stress AC tap screen."
    )
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--step-deg", type=float, default=1.75)
    parser.add_argument("--time-limit-seconds", type=float, default=10.0)
    parser.add_argument("--workers", type=int, default=4)
    return parser.parse_args()


def _solve_task(task):
    scenario_index, scenario, tap_vector, time_limit_seconds = task
    start = time.perf_counter()
    try:
        result = solve_fixed_tap_acopf(
            scenario.study,
            tap_vector,
            time_limit_seconds=time_limit_seconds,
            relative_gap_tolerance=1e-6,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
        error = None
    except Exception as exc:  # pragma: no cover - solver boundary
        return {
            "scenario_index": scenario_index,
            "scenario_name": scenario.name,
            "scenario_factor_sha256": scenario.factor_sha256,
            "tap_vector": list(tap_vector),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
            "runtime_seconds": time.perf_counter() - start,
            "physical_status": "PARTIAL",
            "worker_error": f"{type(exc).__name__}: {exc}",
        }
    objective = _finite_or_none(result.objective)
    balance = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical = (
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= PHYSICAL_TOLERANCE
        and violation <= PHYSICAL_TOLERANCE
    )
    return {
        "scenario_index": scenario_index,
        "scenario_name": scenario.name,
        "scenario_factor_sha256": scenario.factor_sha256,
        "tap_vector": list(tap_vector),
        "solver_status": result.status,
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "physical_status": "PASS" if physical else "PARTIAL",
        "worker_error": error,
    }


def _finite_or_none(value):
    number = float(value)
    return number if math.isfinite(number) else None


def _radius_rows(ac_rows, tap_vectors, scenario_count, nominal_probabilities):
    matrix = {
        tuple(row["tap_vector"]): {
            int(row["scenario_index"]): row["objective"]
            for row in ac_rows
            if tuple(row["tap_vector"]) == tap
        }
        for tap in tap_vectors
    }
    rows = []
    for radius in RADII:
        tap_rows = []
        for tap in tap_vectors:
            values = tuple(matrix[tap].get(index) for index in range(scenario_count))
            if any(value is None for value in values):
                return ()
            probabilities = solve_worst_case_distribution(
                values,
                nominal=nominal_probabilities,
                total_variation_radius=radius,
            )
            tap_rows.append({
                "tap_vector": list(tap),
                "objective": float(sum(p * v for p, v in zip(probabilities, values))),
                "worst_case_probabilities": list(probabilities),
                "scenario_objectives": list(values),
            })
        tap_rows.sort(key=lambda row: (row["objective"], row["tap_vector"]))
        rows.append({
            "radius": radius,
            "best_tap_vector": tap_rows[0]["tap_vector"],
            "best_objective": tap_rows[0]["objective"],
            "runner_up_tap_vector": tap_rows[1]["tap_vector"],
            "runner_up_margin": tap_rows[1]["objective"] - tap_rows[0]["objective"],
            "tap_rows": tap_rows,
        })
    return tuple(rows)


def main() -> int:
    args = _parse_args()
    if not math.isfinite(args.step_deg) or args.step_deg <= 0.0:
        raise ValueError("PST step must be finite and positive")
    if not math.isfinite(args.time_limit_seconds) or args.time_limit_seconds <= 0.0:
        raise ValueError("AC time limit must be finite and positive")
    if isinstance(args.workers, bool) or args.workers <= 0:
        raise ValueError("worker count must be positive")

    named = build_named_publication_study(
        "case30",
        pst_count=2,
        tap_values=(-1, 0, 1),
        placement_reference_artifact=args.reference,
    )
    study = replace(
        named.study,
        pst_devices=tuple(
            PSTDevice(device.branch_index, device.tap_values, args.step_deg)
            for device in named.study.pst_devices
        ),
    )
    generator_config = CongestionStressGeneratorConfig()
    scenario_set = build_congestion_stress_scenario_set(
        study,
        role="CALIBRATION",
        config=generator_config,
    )
    tap_vectors = study.tap_vectors()
    tasks = tuple(
        (scenario_index, scenario, tap, args.time_limit_seconds)
        for scenario_index, scenario in enumerate(scenario_set.scenarios)
        for tap in tap_vectors
    )
    start = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=min(args.workers, len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        ac_rows = tuple(pool.map(_solve_task, tasks))
    wall_seconds = time.perf_counter() - start

    physical_complete = all(
        row["physical_status"] == "PASS" for row in ac_rows
    )
    radius_rows = _radius_rows(
        ac_rows,
        tap_vectors,
        len(scenario_set.scenarios),
        scenario_set.nominal_probabilities,
    )
    scenario_winners = []
    if physical_complete:
        for scenario_index, scenario in enumerate(scenario_set.scenarios):
            candidates = sorted(
                (
                    row["objective"],
                    row["tap_vector"],
                )
                for row in ac_rows
                if row["scenario_index"] == scenario_index
            )
            scenario_winners.append({
                "scenario_name": scenario.name,
                "tap_vector": candidates[0][1],
                "objective": candidates[0][0],
                "runner_up_margin": candidates[1][0] - candidates[0][0],
            })
    winner_diversity = len({
        tuple(row["tap_vector"]) for row in scenario_winners
    }) > 1
    radius_switch = bool(radius_rows) and any(
        row["best_tap_vector"] != radius_rows[0]["best_tap_vector"]
        and any(row["best_tap_vector"])
        and any(radius_rows[0]["best_tap_vector"])
        for row in radius_rows[1:]
    )
    margins_pass = bool(radius_rows) and min(
        row["runner_up_margin"] for row in radius_rows
    ) >= MINIMUM_SCREEN_MARGIN
    go = physical_complete and winner_diversity and radius_switch and margins_pass

    record = {
        "status": "PARTIAL",
        "screen_result": "POSITIVE_CANDIDATE" if go else "NO_GO",
        "evidence_scope": (
            "PILOT_TIME_LIMITED_AC_INCUMBENT_CONGESTION_STRESS_SCREEN_"
            "NOT_GLOBAL_AC_OR_KOCUK_LUO_EVIDENCE"
        ),
        "case_name": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
        "pst_branch_indices": [device.branch_index for device in study.pst_devices],
        "pst_step_degrees": [device.step_deg for device in study.pst_devices],
        "tap_domains": [list(device.tap_values) for device in study.pst_devices],
        "tap_cost": 0.0,
        "pst_on_cycle": True,
        "generator_configuration": generator_config.to_record(),
        "scenario_set": scenario_set.to_record(),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "radii": list(RADII),
        "full_l1_total_variation_convention": True,
        "ac_time_limit_seconds_per_solve": args.time_limit_seconds,
        "ac_relative_gap_tolerance": 1e-6,
        "physical_tolerance": PHYSICAL_TOLERANCE,
        "parallel_workers": args.workers,
        "ac_solver_threads_per_worker": 1,
        "ac_oracle_calls": len(tasks),
        "wall_seconds": wall_seconds,
        "solver_work_seconds": sum(
            row["runtime_seconds"] or 0.0 for row in ac_rows
        ),
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in ac_rows
        ),
        "physical_complete": physical_complete,
        "cost_certification_complete": all(
            row["relative_gap"] is not None and row["relative_gap"] <= 1e-6
            for row in ac_rows
        ),
        "tap_identity_certified": False,
        "scenario_winner_diversity": winner_diversity,
        "scenario_winners": scenario_winners,
        "positive_radius_nonzero_tap_separation": radius_switch,
        "minimum_radius_winner_margin_required": MINIMUM_SCREEN_MARGIN,
        "radius_winner_margins_pass": margins_pass,
        "go_gate": "PASS_FOR_SOLVER_HEAVY_PILOT" if go else "NO_GO",
        "formal_g4_authorized": False,
        "radius_rows": list(radius_rows),
        "ac_rows": list(ac_rows),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(args.output),
        "status": record["status"],
        "go_gate": record["go_gate"],
        "physical_complete": physical_complete,
        "scenario_winner_diversity": winner_diversity,
        "positive_radius_nonzero_tap_separation": radius_switch,
        "radius_best_taps": [
            [row["radius"], row["best_tap_vector"], row["runner_up_margin"]]
            for row in radius_rows
        ],
        "wall_seconds": wall_seconds,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
