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
    CongestionStressDistributionConfig,
    CongestionStressGeneratorConfig,
    build_congestion_stress_distribution_scenario_set,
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
TRAINING_SCALE_TARGET_RADII = (0.0, 0.2)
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
    parser.add_argument("--distribution-scenario-count", type=int)
    parser.add_argument("--distribution-seed", type=int, default=2026080111)
    parser.add_argument("--refine-top-candidate-count", type=int, default=0)
    parser.add_argument("--reassess-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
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


def _prefer_lower_physical(current, candidate):
    if candidate is None:
        return current
    if current is None or current.get("physical_status") != "PASS":
        return candidate
    if candidate.get("physical_status") != "PASS":
        return current
    return (
        candidate
        if float(candidate["objective"]) < float(current["objective"])
        else current
    )


def _radius_rows(ac_rows, tap_vectors, scenario_count, nominal_probabilities):
    matrix = {
        tap: {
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
    if (
        isinstance(args.refine_top_candidate_count, bool)
        or args.refine_top_candidate_count < 0
    ):
        raise ValueError("candidate refinement count must be nonnegative")
    if args.refine_top_candidate_count and not args.resume:
        raise ValueError("candidate refinement requires --resume")
    if args.reassess_only and not args.resume:
        raise ValueError("gate reassessment requires --resume")
    if args.reassess_only and args.refine_top_candidate_count:
        raise ValueError("gate reassessment cannot request new refinement")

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
    if args.distribution_scenario_count is None:
        generator_config = CongestionStressGeneratorConfig()
        scenario_set = build_congestion_stress_scenario_set(
            study,
            role="CALIBRATION",
            config=generator_config,
        )
        output = args.output
        distribution_preflight = False
    else:
        generator_config = CongestionStressDistributionConfig(
            scenario_count=args.distribution_scenario_count,
            seed=args.distribution_seed,
        )
        scenario_set = build_congestion_stress_distribution_scenario_set(
            study,
            role="TRAIN",
            config=generator_config,
        )
        output = args.output
        if output == DEFAULT_OUTPUT:
            output = Path(
                "results/experiments/"
                "pglib_case30_pst2_congestion_stress_distribution_ac_screen-"
                f"n{args.distribution_scenario_count}-"
                f"s{args.distribution_seed}.json"
            )
        distribution_preflight = True
    tap_vectors = study.tap_vectors()
    all_tasks = tuple(
        (scenario_index, scenario, tap, args.time_limit_seconds)
        for scenario_index, scenario in enumerate(scenario_set.scenarios)
        for tap in tap_vectors
    )
    prior = _load_resume_record(
        output,
        resume=args.resume,
        scenario_set_fingerprint=scenario_set.fingerprint,
        pst_branch_indices=tuple(
            device.branch_index for device in study.pst_devices
        ),
        pst_step_degrees=tuple(
            device.step_deg for device in study.pst_devices
        ),
        tap_domains=tuple(
            tuple(device.tap_values) for device in study.pst_devices
        ),
    )
    prior_by_key = {
        (int(row["scenario_index"]), tuple(row["tap_vector"])): row
        for row in (() if prior is None else prior["ac_rows"])
    }
    unresolved_tasks = tuple(
        task
        for task in all_tasks
        if prior_by_key.get((task[0], task[2]), {}).get("physical_status")
        != "PASS"
    )
    refinement_taps = ()
    if args.refine_top_candidate_count:
        prior_radius_rows = _radius_rows(
            prior["ac_rows"],
            tap_vectors,
            len(scenario_set.scenarios),
            scenario_set.nominal_probabilities,
        )
        refinement_taps = tuple(sorted({
            tuple(row["tap_vector"])
            for radius_row in prior_radius_rows
            if radius_row["radius"] in TRAINING_SCALE_TARGET_RADII
            for row in radius_row["tap_rows"][
                :args.refine_top_candidate_count
            ]
        }))
    refinement_tasks = tuple(
        (scenario_index, scenario, tap, args.time_limit_seconds)
        for scenario_index, scenario in enumerate(scenario_set.scenarios)
        for tap in refinement_taps
    )
    tasks_by_key = {
        (task[0], task[2]): task
        for task in (*unresolved_tasks, *refinement_tasks)
    }
    tasks = tuple(
        tasks_by_key[key]
        for key in sorted(tasks_by_key)
    )
    if not tasks and not args.reassess_only:
        raise ValueError("resume artifact has no unresolved AC rows")
    start = time.perf_counter()
    if tasks:
        with ProcessPoolExecutor(
            max_workers=min(args.workers, len(tasks)),
            mp_context=multiprocessing.get_context("spawn"),
        ) as pool:
            new_rows = tuple(pool.map(_solve_task, tasks))
    else:
        new_rows = ()
    attempt_wall_seconds = time.perf_counter() - start
    new_by_key = {
        (int(row["scenario_index"]), tuple(row["tap_vector"])): row
        for row in new_rows
    }
    ac_rows = tuple(
        _prefer_lower_physical(
            prior_by_key.get((task[0], task[2])),
            new_by_key.get((task[0], task[2])),
        )
        for task in all_tasks
    )
    if any(row is None for row in ac_rows):
        raise RuntimeError("AC screen resume did not cover the full request matrix")
    prior_wall_seconds = 0.0 if prior is None else float(prior["wall_seconds"])
    prior_work_seconds = (
        0.0 if prior is None else float(prior["solver_work_seconds"])
    )
    prior_calls = 0 if prior is None else int(prior["ac_oracle_calls"])
    prior_failures = (
        0 if prior is None else int(prior["worker_failure_count"])
    )
    new_attempts = ({
        "attempt_index": len(_resume_attempts(prior)) + 1,
        "resume": prior is not None,
        "ac_time_limit_seconds_per_solve": args.time_limit_seconds,
        "parallel_workers": args.workers,
        "ac_oracle_calls": len(tasks),
        "wall_seconds": attempt_wall_seconds,
        "solver_work_seconds": sum(
            row["runtime_seconds"] or 0.0 for row in new_rows
        ),
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in new_rows
        ),
        "request_keys": [
            [int(row["scenario_index"]), row["tap_vector"]]
            for row in new_rows
        ],
        "candidate_quality_refinement": bool(refinement_taps),
        "refinement_candidate_tap_vectors": [
            list(tap) for tap in refinement_taps
        ],
    },) if new_rows else ()
    attempts = _resume_attempts(prior) + new_attempts
    wall_seconds = prior_wall_seconds + attempt_wall_seconds
    solver_work_seconds = prior_work_seconds + sum(
        row["runtime_seconds"] or 0.0 for row in new_rows
    )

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
    target_radius_rows = tuple(
        row for row in radius_rows
        if row["radius"] in TRAINING_SCALE_TARGET_RADII
    )
    target_margin_pass = bool(target_radius_rows) and min(
        row["runner_up_margin"] for row in target_radius_rows
    ) >= MINIMUM_SCREEN_MARGIN
    target_separation = (
        len(target_radius_rows) == len(TRAINING_SCALE_TARGET_RADII)
        and target_radius_rows[0]["best_tap_vector"]
        != target_radius_rows[1]["best_tap_vector"]
        and any(target_radius_rows[0]["best_tap_vector"])
        and any(target_radius_rows[1]["best_tap_vector"])
    )
    prior_refinement_taps = tuple(
        tuple(tap)
        for tap in (() if prior is None else prior.get(
            "refinement_candidate_tap_vectors",
            (),
        ))
    )
    effective_refinement_taps = refinement_taps or prior_refinement_taps
    final_target_candidates = {
        tuple(row["tap_vector"])
        for radius_row in target_radius_rows
        for row in radius_row["tap_rows"][:args.refine_top_candidate_count]
    }
    candidate_quality_refinement_complete = bool(
        effective_refinement_taps
        and final_target_candidates.issubset(effective_refinement_taps)
        and (
            bool(prior and prior.get(
                "candidate_quality_refinement_complete"
            ))
            or bool(
                refinement_taps
                and all(
                    row["physical_status"] == "PASS" for row in new_rows
                )
            )
        )
    )
    distribution_go = bool(
        distribution_preflight
        and physical_complete
        and winner_diversity
        and target_separation
        and target_margin_pass
        and candidate_quality_refinement_complete
    )
    legacy_go = (
        physical_complete
        and winner_diversity
        and radius_switch
        and margins_pass
    )
    go = distribution_go if distribution_preflight else legacy_go

    record = {
        "status": "PARTIAL",
        "screen_result": "POSITIVE_CANDIDATE" if go else "NO_GO",
        "evidence_scope": (
            "DISTRIBUTION_TRAINING_SCALE_TIME_LIMITED_AC_INCUMBENT_SCREEN_"
            "NOT_GLOBAL_AC_OR_KOCUK_LUO_EVIDENCE"
            if distribution_preflight else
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
        "distribution_training_scale_preflight": distribution_preflight,
        "scenario_set": scenario_set.to_record(),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "radii": list(RADII),
        "full_l1_total_variation_convention": True,
        "latest_ac_time_limit_seconds_per_solve": args.time_limit_seconds,
        "ac_relative_gap_tolerance": 1e-6,
        "physical_tolerance": PHYSICAL_TOLERANCE,
        "parallel_workers": args.workers,
        "ac_solver_threads_per_worker": 1,
        "ac_oracle_calls": prior_calls + len(tasks),
        "wall_seconds": wall_seconds,
        "solver_work_seconds": solver_work_seconds,
        "worker_failure_count": prior_failures + sum(
            row["worker_error"] is not None for row in new_rows
        ),
        "attempts": list(attempts),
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
        "training_scale_target_radii": list(TRAINING_SCALE_TARGET_RADII),
        "training_scale_target_radius_rows": list(target_radius_rows),
        "training_scale_target_radius_separation": target_separation,
        "training_scale_target_radius_margins_pass": target_margin_pass,
        "candidate_quality_refinement_complete": (
            candidate_quality_refinement_complete
        ),
        "refinement_candidate_tap_vectors": [
            list(tap) for tap in effective_refinement_taps
        ],
        "go_gate": (
            "PASS_FOR_SOLVER_HEAVY_TRAINING_SCALE"
            if distribution_go else
            "PENDING_CANDIDATE_QUALITY_REFINEMENT"
            if distribution_preflight and not effective_refinement_taps else
            "PASS_FOR_SOLVER_HEAVY_PILOT"
            if legacy_go else
            "NO_GO"
        ),
        "formal_g4_authorized": False,
        "radius_rows": list(radius_rows),
        "ac_rows": list(ac_rows),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_output = output.with_suffix(output.suffix + ".tmp")
    temporary_output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    temporary_output.replace(output)
    print(json.dumps({
        "output": str(output),
        "status": record["status"],
        "go_gate": record["go_gate"],
        "physical_complete": physical_complete,
        "scenario_winner_diversity": winner_diversity,
        "positive_radius_nonzero_tap_separation": radius_switch,
        "training_scale_target_radius_separation": target_separation,
        "candidate_quality_refinement_complete": (
            candidate_quality_refinement_complete
        ),
        "radius_best_taps": [
            [row["radius"], row["best_tap_vector"], row["runner_up_margin"]]
            for row in radius_rows
        ],
        "wall_seconds": wall_seconds,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0


def _load_resume_record(
    path,
    *,
    resume,
    scenario_set_fingerprint,
    pst_branch_indices,
    pst_step_degrees,
    tap_domains,
):
    if not path.exists():
        if resume:
            raise ValueError("resume requires an existing AC screen artifact")
        return None
    if not resume:
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    prior = json.loads(path.read_text(encoding="utf-8"))
    expected = {
        "scenario_set_fingerprint": scenario_set_fingerprint,
        "pst_branch_indices": list(pst_branch_indices),
        "pst_step_degrees": list(pst_step_degrees),
        "tap_domains": [list(domain) for domain in tap_domains],
    }
    for key, value in expected.items():
        if prior.get(key) != value:
            raise ValueError(f"resume artifact {key} mismatch")
    if prior.get("formal_g4_authorized") is not False:
        raise ValueError("resume artifact has incompatible evidence scope")
    if not isinstance(prior.get("ac_rows"), list):
        raise ValueError("resume artifact is missing AC rows")
    return prior


def _resume_attempts(prior):
    if prior is None:
        return ()
    recorded = prior.get("attempts")
    if isinstance(recorded, list):
        return tuple(recorded)
    return ({
        "attempt_index": 1,
        "resume": False,
        "ac_time_limit_seconds_per_solve": prior.get(
            "ac_time_limit_seconds_per_solve"
        ),
        "parallel_workers": prior.get("parallel_workers"),
        "ac_oracle_calls": prior.get("ac_oracle_calls"),
        "wall_seconds": prior.get("wall_seconds"),
        "solver_work_seconds": prior.get("solver_work_seconds"),
        "worker_failure_count": prior.get("worker_failure_count"),
        "request_keys": [
            [int(row["scenario_index"]), row["tap_vector"]]
            for row in prior.get("ac_rows", [])
        ],
    },)


if __name__ == "__main__":
    raise SystemExit(main())
