#!/usr/bin/env python3
from __future__ import annotations

import argparse
import itertools
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from pst_decomp.case14_congestion_protocol import (
    CASE14_STEP_DEG,
    CASE14_TAP_COUNT,
    CASE14_TAP_VALUES,
    ROOT,
    build_case14_study,
    build_random_pressure_profiles,
    build_structured_pressure_profiles,
    case14_cycle_branches,
    load_case14_network,
    non_load_case_fingerprint,
    rescale_pressure_profile,
)
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_congestion_training_v1.json"
)
TARGET_BUS_SETS = (
    (5, 6),
    (5, 6, 9, 10, 11, 12, 13, 14),
    (9, 10, 11, 12, 13, 14),
    (5, 6, 11, 12, 13),
    (9, 10, 14),
    (12, 13, 14),
    (5, 6, 12, 13, 14),
)
LOAD_SCALES = (0.90, 0.98, 1.04, 1.10, 1.15, 1.18)
REDISTRIBUTION_AMPLITUDES = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0)
RANDOM_RESCALE_LEVELS = (1.00, 1.06, 1.10, 1.14, 1.16, 1.17, 1.18, 1.20)
PHYSICAL_TOLERANCE = 1e-6
SINGLE_BRANCH_PROBE_TAPS = (-4, -1, 1, 4)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run the PARTIAL case14 original-AC training screen for four "
            "13-position zero-cost PSTs."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--zero-time-limit-seconds", type=float, default=12.0)
    parser.add_argument("--candidate-time-limit-seconds", type=float, default=20.0)
    parser.add_argument("--screen-relative-gap", type=float, default=0.02)
    parser.add_argument("--random-seed", type=int, default=2026072101)
    parser.add_argument("--random-profile-count", type=int, default=96)
    parser.add_argument(
        "--profile-limit",
        type=int,
        default=0,
        help="Deterministic debug cap; zero keeps the full registered family.",
    )
    parser.add_argument(
        "--eligible-branch-limit",
        type=int,
        default=0,
        help="Deterministic debug cap; zero screens every cycle branch.",
    )
    parser.add_argument("--only-profile-name")
    parser.add_argument("--skip-coordinate-search", action="store_true")
    parser.add_argument("--retained-profile-count", type=int, default=8)
    parser.add_argument("--placement-profile-count", type=int, default=3)
    parser.add_argument("--placement-candidate-count", type=int, default=3)
    return parser.parse_args()


def _solve_ac_task(task):
    profile_name, factors, branches, taps, time_limit, relative_gap = task
    started = time.perf_counter()
    try:
        study = apply_bus_load_multipliers(
            build_case14_study(branches),
            factors,
        )
        result = solve_fixed_tap_acopf(
            study,
            taps,
            time_limit_seconds=time_limit,
            relative_gap_tolerance=relative_gap,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
        error = None
    except Exception as exc:  # pragma: no cover - solver boundary
        return {
            "profile_name": profile_name,
            "pst_branch_indices": list(branches),
            "tap_vector": list(taps),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": time.perf_counter() - started,
            "physical_status": "PARTIAL",
            "worker_error": f"{type(exc).__name__}: {exc}",
            "pg_mw": [],
            "qg_mvar": [],
            "branch_from_mva": [],
            "branch_to_mva": [],
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
        }
    finite = math.isfinite(result.objective)
    physical = (
        finite
        and result.max_power_balance_residual_mva <= PHYSICAL_TOLERANCE
        and result.max_limit_violation <= PHYSICAL_TOLERANCE
    )
    return {
        "profile_name": profile_name,
        "pst_branch_indices": list(branches),
        "tap_vector": list(taps),
        "solver_status": result.status,
        "objective": result.objective if finite else None,
        "lower_bound": (
            result.lower_bound if math.isfinite(result.lower_bound) else None
        ),
        "relative_gap": (
            result.relative_gap if math.isfinite(result.relative_gap) else None
        ),
        "runtime_seconds": result.runtime_seconds,
        "physical_status": "PASS" if physical else "PARTIAL",
        "worker_error": error,
        "pg_mw": list(result.pg_mw),
        "qg_mvar": list(result.qg_mvar),
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": (
            result.max_power_balance_residual_mva
            if math.isfinite(result.max_power_balance_residual_mva)
            else None
        ),
        "max_limit_violation": (
            result.max_limit_violation
            if math.isfinite(result.max_limit_violation)
            else None
        ),
    }


def _parallel_ac(tasks, workers, *, pool=None):
    if not tasks:
        return ()
    if pool is not None:
        return tuple(pool.map(_solve_ac_task, tasks))
    with ProcessPoolExecutor(
        max_workers=min(workers, len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        return tuple(pool.map(_solve_ac_task, tasks))


def _zero_loading_metrics(row, network):
    if row["physical_status"] != "PASS":
        return {
            "maximum_branch_loading_ratio": None,
            "maximum_branch_loading_index": None,
            "top_loaded_branch_indices": [],
        }
    magnitudes = tuple(
        max(float(left), float(right))
        for left, right in zip(row["branch_from_mva"], row["branch_to_mva"])
    )
    ratios = tuple(
        magnitude / branch.rate_a_mva
        for magnitude, branch in zip(magnitudes, network.branches)
    )
    order = tuple(sorted(range(len(ratios)), key=lambda index: -ratios[index]))
    return {
        "maximum_branch_loading_ratio": ratios[order[0]],
        "maximum_branch_loading_index": order[0],
        "top_loaded_branch_indices": list(order[:5]),
    }


def _select_retained_zero(rows, count):
    economic_count = max(1, count // 2)
    loading_count = max(1, count // 4)
    selected = {}
    for row in sorted(
        rows,
        key=lambda value: (
            -float(value["pg_mw"][1]),
            -float(value["objective"]),
            value["profile_name"],
        ),
    )[:economic_count]:
        selected[row["profile_name"]] = row
    for row in sorted(
        rows,
        key=lambda value: (
            -float(value["maximum_branch_loading_ratio"]),
            -float(value["pg_mw"][1]),
            value["profile_name"],
        ),
    )[:loading_count]:
        selected[row["profile_name"]] = row
    ordered = tuple(sorted(rows, key=lambda value: value["profile_name"]))
    if ordered:
        stride = max(1, len(ordered) // max(1, count - len(selected)))
        for row in ordered[::stride]:
            selected[row["profile_name"]] = row
            if len(selected) >= count:
                break
    return tuple(selected.values())[:count]


def _single_branch_probe_tasks(
    profile,
    *,
    eligible,
    time_limit,
    relative_gap,
):
    tasks = []
    for branch in eligible:
        fillers = tuple(value for value in eligible if value != branch)[:3]
        branches = (branch, *fillers)
        for tap in SINGLE_BRANCH_PROBE_TAPS:
            tasks.append((
                profile.name,
                profile.bus_load_multipliers,
                branches,
                (tap, 0, 0, 0),
                time_limit,
                relative_gap,
            ))
    return tuple(tasks)


def _cycle_projection_metrics(branches, network):
    bus_ids = tuple(bus.bus_id for bus in network.buses)
    positions = {bus_id: index for index, bus_id in enumerate(bus_ids)}
    incidence = np.zeros((len(bus_ids) - 1, len(network.branches)), dtype=float)
    for index, branch in enumerate(network.branches):
        left = positions[branch.from_bus]
        right = positions[branch.to_bus]
        if left > 0:
            incidence[left - 1, index] = 1.0
        if right > 0:
            incidence[right - 1, index] = -1.0
    projection = (
        np.eye(len(network.branches))
        - incidence.T
        @ np.linalg.pinv(incidence @ incidence.T)
        @ incidence
    )
    columns = projection[:, tuple(branches)]
    singular_values = np.linalg.svd(columns, compute_uv=False)
    rank = int(np.linalg.matrix_rank(columns, tol=1e-9))
    positive = tuple(value for value in singular_values if value > 1e-9)
    return rank, min(positive, default=0.0)


def _placement_candidates_from_branch_rows(
    rows,
    network,
    *,
    count,
):
    best_by_branch = {}
    for row in rows:
        branch = int(row["pst_branch_indices"][0])
        if row["physical_status"] != "PASS":
            continue
        incumbent = best_by_branch.get(branch)
        if incumbent is None or float(row["objective"]) < float(incumbent["objective"]):
            best_by_branch[branch] = row
    ranked = tuple(sorted(
        best_by_branch,
        key=lambda branch: (
            float(best_by_branch[branch]["objective"]),
            branch,
        ),
    ))
    combinations = []
    for branches in itertools.combinations(ranked[:14], 4):
        rank, minimum_singular_value = _cycle_projection_metrics(branches, network)
        if rank < 3:
            continue
        taps = tuple(
            int(best_by_branch[branch]["tap_vector"][0])
            for branch in branches
        )
        combinations.append({
            "pst_branch_indices": list(branches),
            "single_branch_seed_tap_vector": list(taps),
            "cycle_projection_rank": rank,
            "cycle_projection_minimum_positive_singular_value": (
                minimum_singular_value
            ),
            "single_branch_objective_sum": sum(
                float(best_by_branch[branch]["objective"])
                for branch in branches
            ),
            "scope": "ORIGINAL_AC_SINGLE_BRANCH_PREFILTER_ONLY",
        })
    rank_four = tuple(row for row in combinations if row["cycle_projection_rank"] == 4)
    rank_three = tuple(row for row in combinations if row["cycle_projection_rank"] == 3)
    ordered = []
    if rank_four:
        ordered.append(min(
            rank_four,
            key=lambda row: (
                row["single_branch_objective_sum"],
                row["pst_branch_indices"],
            ),
        ))
        ordered.append(max(
            rank_four,
            key=lambda row: (
                row["cycle_projection_minimum_positive_singular_value"],
                -row["single_branch_objective_sum"],
            ),
        ))
    if rank_three:
        ordered.append(min(
            rank_three,
            key=lambda row: (
                row["single_branch_objective_sum"],
                row["pst_branch_indices"],
            ),
        ))
    ordered.extend(sorted(
        combinations,
        key=lambda row: (
            row["single_branch_objective_sum"],
            -row["cycle_projection_minimum_positive_singular_value"],
            row["pst_branch_indices"],
        ),
    ))
    unique = []
    seen = set()
    for row in ordered:
        key = tuple(row["pst_branch_indices"])
        if key in seen:
            continue
        seen.add(key)
        unique.append({"rank": len(unique) + 1, **row})
        if len(unique) >= count:
            break
    return tuple(unique)


def _coordinate_original_ac_search(
    profile,
    branches,
    *,
    workers,
    pool,
    time_limit,
    relative_gap,
):
    current = (0, 0, 0, 0)
    trace = []

    def solve_taps(tap_vectors):
        tasks = tuple(
            (
                profile.name,
                profile.bus_load_multipliers,
                tuple(branches),
                tuple(taps),
                time_limit,
                relative_gap,
            )
            for taps in dict.fromkeys(tap_vectors)
        )
        rows = _parallel_ac(tasks, workers, pool=pool)
        trace.extend(rows)
        return tuple(row for row in rows if row["physical_status"] == "PASS")

    for device_index in range(4):
        rows = solve_taps(tuple(
            tuple(
                tap if index == device_index else current[index]
                for index in range(4)
            )
            for tap in CASE14_TAP_VALUES
        ))
        if rows:
            current = tuple(min(rows, key=lambda row: float(row["objective"]))["tap_vector"])

    far_starts = []
    for device_index in range(4):
        for tap in (-4, 4):
            row = list(current)
            row[device_index] = tap
            far_starts.append(tuple(row))
    for left, right in itertools.combinations(range(4), 2):
        for left_tap in (-4, 4):
            for right_tap in (-4, 4):
                row = list(current)
                row[left] = left_tap
                row[right] = right_tap
                far_starts.append(tuple(row))
    far_rows = solve_taps(tuple(far_starts))
    far_rows = tuple(
        row for row in far_rows
        if max(abs(value) for value in row["tap_vector"]) >= 4
    )
    far_current = (
        None
        if not far_rows
        else tuple(min(far_rows, key=lambda row: float(row["objective"]))["tap_vector"])
    )
    if far_current is not None:
        anchor_index = next(
            index for index, value in enumerate(far_current) if abs(value) >= 4
        )
        for device_index in range(4):
            if device_index == anchor_index:
                continue
            rows = solve_taps(tuple(
                tuple(
                    tap if index == device_index else far_current[index]
                    for index in range(4)
                )
                for tap in CASE14_TAP_VALUES
            ))
            rows = tuple(
                row for row in rows
                if abs(row["tap_vector"][anchor_index]) >= 4
            )
            if rows:
                far_current = tuple(
                    min(rows, key=lambda row: float(row["objective"]))["tap_vector"]
                )
    return {
        "pst_branch_indices": list(branches),
        "local_coordinate_tap": list(current),
        "far_coordinate_tap": (
            None if far_current is None else list(far_current)
        ),
        "ac_rows": trace,
    }


def _candidate_mechanism(zero, candidate, network):
    zero_flow = tuple(
        max(float(left), float(right))
        for left, right in zip(zero["branch_from_mva"], zero["branch_to_mva"])
    )
    candidate_flow = tuple(
        max(float(left), float(right))
        for left, right in zip(
            candidate["branch_from_mva"],
            candidate["branch_to_mva"],
        )
    )
    ratios = tuple(
        value / branch.rate_a_mva
        for value, branch in zip(zero_flow, network.branches)
    )
    top = tuple(sorted(range(len(ratios)), key=lambda index: -ratios[index])[:5])
    changes = tuple(candidate_flow[index] - zero_flow[index] for index in top)
    cheap_shift = candidate["pg_mw"][0] - zero["pg_mw"][0]
    expensive_shift = candidate["pg_mw"][1] - zero["pg_mw"][1]
    return {
        "zero_maximum_branch_loading_ratio": max(ratios),
        "zero_top_loaded_branch_indices": list(top),
        "top_loaded_branch_flow_changes_mva": list(changes),
        "maximum_top_branch_flow_change_mva": max(abs(value) for value in changes),
        "cheap_generator_shift_mw": cheap_shift,
        "expensive_generator_shift_mw": expensive_shift,
        "economic_redispatch": cheap_shift > 1e-3 and expensive_shift < -1e-3,
        "material_loop_flow_transfer": max(abs(value) for value in changes) >= 5.0,
    }


def _render(record):
    winner = record["best_training_candidate"]
    return "\n".join((
        "# Case14 4 PST x 13-Position Congestion Training",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Winner profile: `{winner['profile_name'] if winner else None}`",
        f"PST branches: `{winner['pst_branch_indices'] if winner else None}`",
        f"Tap: `{winner['tap_vector'] if winner else None}`",
        f"Relative improvement: `{winner['relative_improvement'] if winner else None}`",
        "",
        "This artifact is PARTIAL training evidence only. Its tap and objective",
        "fields are forbidden inputs to the formal M master.",
        "",
    ))


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def main() -> int:
    args = _parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite training artifact: {output}")
    if args.workers <= 0 or args.retained_profile_count <= 0:
        raise ValueError("case14 training counts must be positive")
    network = load_case14_network()
    structured = build_structured_pressure_profiles(
        network,
        load_scales=LOAD_SCALES,
        redistribution_amplitudes=REDISTRIBUTION_AMPLITUDES,
        target_bus_sets=TARGET_BUS_SETS,
    )
    random_profiles = build_random_pressure_profiles(
        network,
        seed=args.random_seed,
        profile_count=args.random_profile_count,
        minimum_scale=0.96,
        maximum_scale=1.20,
        spatial_log_sigma=0.8,
        minimum_spatial_factor=0.2,
        maximum_spatial_factor=4.0,
    )
    rescaled_random_profiles = tuple(
        rescale_pressure_profile(profile, scale)
        for profile in random_profiles
        for scale in RANDOM_RESCALE_LEVELS
    )
    profiles_by_hash = {
        profile.factor_sha256: profile
        for profile in (*structured, *random_profiles, *rescaled_random_profiles)
    }
    profiles = tuple(profiles_by_hash[key] for key in sorted(profiles_by_hash))
    if args.only_profile_name is not None:
        profiles = tuple(
            profile for profile in profiles
            if profile.name == args.only_profile_name
        )
        if len(profiles) != 1:
            raise ValueError("case14 requested debug profile was not generated")
    if args.profile_limit:
        if args.profile_limit < 0:
            raise ValueError("case14 profile limit must be nonnegative")
        profiles = profiles[:args.profile_limit]
    placeholder_branches = tuple(case14_cycle_branches()[:4])
    zero_tap = (0, 0, 0, 0)
    zero_tasks = tuple(
        (
            profile.name,
            profile.bus_load_multipliers,
            placeholder_branches,
            zero_tap,
            args.zero_time_limit_seconds,
            args.screen_relative_gap,
        )
        for profile in profiles
    )
    started = time.perf_counter()
    zero_rows = _parallel_ac(zero_tasks, args.workers)
    profile_by_name = {profile.name: profile for profile in profiles}
    enriched_zero_rows = []
    for row in zero_rows:
        metrics = _zero_loading_metrics(row, network)
        enriched_zero_rows.append({
            **row,
            **metrics,
            "factor_sha256": profile_by_name[row["profile_name"]].factor_sha256,
        })
    feasible_zero = tuple(
        row for row in enriched_zero_rows if row["physical_status"] == "PASS"
    )
    retained_zero = _select_retained_zero(
        feasible_zero,
        args.retained_profile_count,
    )
    branch_probe_tasks = []
    eligible_for_screen = case14_cycle_branches()
    if args.eligible_branch_limit:
        if args.eligible_branch_limit < 4:
            raise ValueError("case14 eligible branch debug cap must be at least four")
        eligible_for_screen = eligible_for_screen[:args.eligible_branch_limit]
    for zero in retained_zero:
        profile = profile_by_name[zero["profile_name"]]
        branch_probe_tasks.extend(_single_branch_probe_tasks(
            profile,
            eligible=eligible_for_screen,
            time_limit=args.candidate_time_limit_seconds,
            relative_gap=args.screen_relative_gap,
        ))
    branch_probe_rows = _parallel_ac(tuple(branch_probe_tasks), args.workers)
    branch_rows_by_profile = {
        zero["profile_name"]: tuple(
            row for row in branch_probe_rows
            if row["profile_name"] == zero["profile_name"]
        )
        for zero in retained_zero
    }
    zero_by_profile = {row["profile_name"]: row for row in retained_zero}
    branch_profile_signals = []
    for profile_name, rows in branch_rows_by_profile.items():
        physical_rows = tuple(
            row for row in rows if row["physical_status"] == "PASS"
        )
        if not physical_rows:
            continue
        best = min(physical_rows, key=lambda row: float(row["objective"]))
        zero = zero_by_profile[profile_name]
        branch_profile_signals.append({
            "profile_name": profile_name,
            "best_single_branch_index": int(best["pst_branch_indices"][0]),
            "best_single_branch_tap": int(best["tap_vector"][0]),
            "best_single_branch_objective": float(best["objective"]),
            "zero_objective": float(zero["objective"]),
            "single_branch_improvement": (
                float(zero["objective"]) - float(best["objective"])
            ),
        })
    selected_placement_profiles = tuple(
        row["profile_name"]
        for row in sorted(
            branch_profile_signals,
            key=lambda row: (-row["single_branch_improvement"], row["profile_name"]),
        )
        if row["single_branch_improvement"] > 0.0
    )[:args.placement_profile_count]
    if args.skip_coordinate_search:
        selected_placement_profiles = ()
    placement_rows = []
    for zero in retained_zero:
        profile_name = zero["profile_name"]
        if profile_name not in selected_placement_profiles:
            continue
        for candidate in _placement_candidates_from_branch_rows(
            branch_rows_by_profile[profile_name],
            network,
            count=args.placement_candidate_count,
        ):
            placement_rows.append({"profile_name": profile_name, **candidate})
    coordinate_rows = []
    if placement_rows:
        with ProcessPoolExecutor(
            max_workers=args.workers,
            mp_context=multiprocessing.get_context("spawn"),
        ) as pool:
            for placement_row in placement_rows:
                profile = profile_by_name[placement_row["profile_name"]]
                coordinate_rows.append(_coordinate_original_ac_search(
                    profile,
                    tuple(placement_row["pst_branch_indices"]),
                    workers=args.workers,
                    pool=pool,
                    time_limit=args.candidate_time_limit_seconds,
                    relative_gap=args.screen_relative_gap,
                ))
    candidate_rows = tuple(
        row
        for coordinate in coordinate_rows
        for row in coordinate["ac_rows"]
    )
    evaluated = []
    for row in candidate_rows:
        zero = zero_by_profile[row["profile_name"]]
        if row["physical_status"] != "PASS":
            evaluated.append({
                **row,
                "absolute_improvement": None,
                "relative_improvement": None,
                "far_tap": max(abs(value) for value in row["tap_vector"]) >= 4,
                "mechanism": None,
                "training_gate_pass": False,
            })
            continue
        improvement = float(zero["objective"]) - float(row["objective"])
        relative = improvement / float(zero["objective"])
        mechanism = _candidate_mechanism(zero, row, network)
        far = max(abs(value) for value in row["tap_vector"]) >= 4
        gate = (
            far
            and relative >= 0.05
            and mechanism["economic_redispatch"]
            and mechanism["material_loop_flow_transfer"]
        )
        evaluated.append({
            **row,
            "absolute_improvement": improvement,
            "relative_improvement": relative,
            "far_tap": far,
            "mechanism": mechanism,
            "training_gate_pass": gate,
        })
    passing = tuple(row for row in evaluated if row["training_gate_pass"])
    winner = min(
        passing,
        key=lambda row: (row["objective"], row["profile_name"], row["tap_vector"]),
        default=None,
    )
    wall_seconds = time.perf_counter() - started
    record = {
        "schema_version": "case14_13tap_congestion_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if winner else "NO_GO",
        "claim_scope": (
            "ORIGINAL_AC_TRAINING_SCREEN_NOT_FORMAL_TRUTH_"
            "NOT_KOCUK_LUO_CLOSURE"
        ),
        "information_firewall": {
            "formal_m_may_read_training_artifact": False,
            "formal_m_may_read_training_taps_or_objectives": False,
            "formal_scenarios_use_independent_seed": True,
        },
        "network": {
            "name": network.name,
            "dataset_version": network.dataset_version,
            "source_path": network.source_path,
            "source_sha256": network.source_sha256,
            "non_load_case_fingerprint": non_load_case_fingerprint(network),
        },
        "pst": {
            "count": 4,
            "tap_values": list(CASE14_TAP_VALUES),
            "step_degrees": CASE14_STEP_DEG,
            "cartesian_count": CASE14_TAP_COUNT,
            "direct_tap_cost": 0.0,
            "eligible_cycle_branch_indices": list(case14_cycle_branches()),
        },
        "load_pressure_family": {
            "structured_target_bus_sets": [list(row) for row in TARGET_BUS_SETS],
            "structured_load_scales": list(LOAD_SCALES),
            "structured_redistribution_amplitudes": list(
                REDISTRIBUTION_AMPLITUDES
            ),
            "random_seed": args.random_seed,
            "random_profile_count_requested": args.random_profile_count,
            "random_rescale_levels": list(RANDOM_RESCALE_LEVELS),
            "profile_count_evaluated": len(profiles),
            "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
            "allowed_changes": "load_level_and_spatial_distribution_only",
        },
        "solver_controls": {
            "workers": args.workers,
            "zero_time_limit_seconds": args.zero_time_limit_seconds,
            "candidate_time_limit_seconds": args.candidate_time_limit_seconds,
            "screen_relative_gap": args.screen_relative_gap,
            "placement_candidate_count": args.placement_candidate_count,
            "placement_profile_count": args.placement_profile_count,
            "single_branch_probe_taps": list(SINGLE_BRANCH_PROBE_TAPS),
            "eligible_branch_count_screened": len(eligible_for_screen),
        },
        "training_gates": {
            "zero_tap_physical_feasible": True,
            "far_tap_minimum_index": 4,
            "far_tap_minimum_degrees": 10.0,
            "minimum_relative_improvement": 0.05,
            "economic_redispatch": True,
            "minimum_top_loaded_branch_flow_change_mva": 5.0,
        },
        "profile_records": [profile.to_record() for profile in profiles],
        "zero_ac_rows": enriched_zero_rows,
        "retained_zero_profile_names": [
            row["profile_name"] for row in retained_zero
        ],
        "single_branch_original_ac_prefilter_rows": list(branch_probe_rows),
        "single_branch_profile_signals": branch_profile_signals,
        "selected_placement_profile_names": list(selected_placement_profiles),
        "placement_candidate_rows": placement_rows,
        "coordinate_search_rows": [
            {key: value for key, value in row.items() if key != "ac_rows"}
            for row in coordinate_rows
        ],
        "candidate_ac_rows": evaluated,
        "best_training_candidate": winner,
        "worker_failure_count": sum(
            row["worker_error"] is not None
            for row in (*zero_rows, *branch_probe_rows, *candidate_rows)
        ),
        "wall_seconds": wall_seconds,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    output.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "output": _display_path(output),
        "status": record["status"],
        "screen_result": record["screen_result"],
        "profile_count": len(profiles),
        "zero_feasible_count": len(feasible_zero),
        "candidate_ac_count": len(evaluated),
        "winner": (
            None if winner is None else {
                "profile_name": winner["profile_name"],
                "pst_branch_indices": winner["pst_branch_indices"],
                "tap_vector": winner["tap_vector"],
                "relative_improvement": winner["relative_improvement"],
            }
        ),
        "wall_seconds": wall_seconds,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if winner else 2


if __name__ == "__main__":
    raise SystemExit(main())
