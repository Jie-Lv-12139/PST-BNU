#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from pst_decomp.case14_congestion_protocol import (
    build_structured_pressure_profiles,
    non_load_case_fingerprint,
)
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = ROOT / "data/pglib/v23.07/pglib_opf_case57_ieee.m"
REGISTRATION = ROOT / "experiments/case57_13tap_training_preregistration.json"
DEFAULT_OUTPUT = (
    ROOT
    / "results/experiments/case57_pst2_13tap_congestion_training_v1.json"
)
TAP_VALUES = tuple(range(-6, 7))
STEP_DEG = 2.5
PHYSICAL_TOLERANCE = 1e-6


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the preregistered case57 two-PST 13-position AC screen."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--profile-limit",
        type=int,
        default=0,
        help="Debug-only deterministic cap; zero executes the frozen family.",
    )
    return parser.parse_args()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case57 training registration is not frozen")
    expected = registration["network"]["source_sha256"]
    actual = hashlib.sha256(CASE_PATH.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError("case57 source hash differs from preregistration")
    expected_runner = registration["runner"]["sha256"]
    actual_runner = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if actual_runner != expected_runner:
        raise ValueError("case57 training runner hash differs from preregistration")
    return registration, hashlib.sha256(raw).hexdigest()


def _build_study(branches: tuple[int, int]) -> MatpowerPSTCase:
    if len(frozenset(branches)) != 2:
        raise ValueError("case57 training requires two distinct PST branches")
    network = load_pglib_case(CASE_PATH)
    cycle = frozenset(cycle_branch_indices(network))
    if any(branch not in cycle for branch in branches):
        raise ValueError("case57 training PST must lie on a network cycle")
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(branch, TAP_VALUES, STEP_DEG) for branch in branches
        ),
    )
    if study.tap_vector_count != 169 or study.tap_cost((0, 0)) != 0.0:
        raise ValueError("case57 training PST domain or zero-cost convention drifted")
    return study


def _finite_or_none(value: float) -> float | None:
    number = float(value)
    return number if math.isfinite(number) else None


def _solve_ac_task(task):
    profile_name, factors, branches, taps, time_limit, relative_gap = task
    started = time.perf_counter()
    try:
        study = apply_bus_load_multipliers(_build_study(branches), factors)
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
    except Exception as exc:  # pragma: no cover - process/solver boundary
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
            "branch_from_mva": [],
            "branch_to_mva": [],
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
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
        "profile_name": profile_name,
        "pst_branch_indices": list(branches),
        "tap_vector": list(taps),
        "solver_status": result.status,
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "physical_status": "PASS" if physical else "PARTIAL",
        "worker_error": None,
        "pg_mw": list(result.pg_mw),
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
    }


def _parallel(tasks, workers, *, pool=None):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    if pool is not None:
        return tuple(pool.map(_solve_ac_task, ordered))
    with ProcessPoolExecutor(
        max_workers=min(workers, len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_ac_task, ordered))


def _branch_magnitudes(row):
    return tuple(
        max(float(left), float(right))
        for left, right in zip(row["branch_from_mva"], row["branch_to_mva"])
    )


def _zero_metrics(row, network, cycle):
    if row["physical_status"] != "PASS":
        return {
            "maximum_branch_loading_ratio": None,
            "branch10_loading_ratio": None,
            "top_loaded_cycle_branch_indices": [],
            "expensive_bus12_generation_mw": None,
        }
    magnitudes = _branch_magnitudes(row)
    ratios = tuple(
        magnitude / branch.rate_a_mva
        for magnitude, branch in zip(magnitudes, network.branches)
    )
    cycle_order = tuple(sorted(cycle, key=lambda index: (-ratios[index], index)))
    return {
        "maximum_branch_loading_ratio": max(ratios),
        "branch10_loading_ratio": ratios[10],
        "top_loaded_cycle_branch_indices": list(cycle_order[:8]),
        "expensive_bus12_generation_mw": float(row["pg_mw"][6]),
    }


def _retain_zero_rows(rows, count):
    feasible = tuple(row for row in rows if row["physical_status"] == "PASS")
    selected = {}
    rankings = (
        lambda row: (-row["expensive_bus12_generation_mw"], row["profile_name"]),
        lambda row: (-row["branch10_loading_ratio"], row["profile_name"]),
        lambda row: (-row["maximum_branch_loading_ratio"], row["profile_name"]),
        lambda row: (-row["objective"], row["profile_name"]),
    )
    for key in rankings:
        if feasible:
            row = min(feasible, key=key)
            selected[row["profile_name"]] = row
    for row in sorted(
        feasible,
        key=lambda value: (
            -value["expensive_bus12_generation_mw"],
            -value["branch10_loading_ratio"],
            value["profile_name"],
        ),
    ):
        selected[row["profile_name"]] = row
        if len(selected) >= count:
            break
    return tuple(selected.values())[:count]


def _candidate_branch_pool(zero, cycle, fixed_corridor, limit):
    candidates = []
    for branch in (*fixed_corridor, *zero["top_loaded_cycle_branch_indices"]):
        if branch in cycle and branch not in candidates:
            candidates.append(branch)
    return tuple(candidates[:limit])


def _cycle_projection_rank(branches, network):
    bus_ids = tuple(bus.bus_id for bus in network.buses)
    position = {bus_id: index for index, bus_id in enumerate(bus_ids)}
    incidence = np.zeros((len(bus_ids) - 1, len(network.branches)), dtype=float)
    for index, branch in enumerate(network.branches):
        left = position[branch.from_bus]
        right = position[branch.to_bus]
        if left:
            incidence[left - 1, index] = 1.0
        if right:
            incidence[right - 1, index] = -1.0
    projection = (
        np.eye(len(network.branches))
        - incidence.T
        @ np.linalg.pinv(incidence @ incidence.T)
        @ incidence
    )
    columns = projection[:, tuple(branches)]
    singular = np.linalg.svd(columns, compute_uv=False)
    positive = tuple(value for value in singular if value > 1e-9)
    return int(np.linalg.matrix_rank(columns, tol=1e-9)), min(positive, default=0.0)


def _rank_pair_candidates(probe_rows, zero_by_profile, network, maximum):
    best = {}
    for row in probe_rows:
        if row["physical_status"] != "PASS":
            continue
        key = (row["profile_name"], int(row["pst_branch_indices"][0]))
        incumbent = best.get(key)
        if incumbent is None or row["objective"] < incumbent["objective"]:
            best[key] = row
    candidates = []
    for profile_name, zero in zero_by_profile.items():
        branches = tuple(
            branch
            for name, branch in best
            if name == profile_name
            and best[(name, branch)]["objective"] < zero["objective"]
        )
        ranked = tuple(sorted(
            branches,
            key=lambda branch: (
                best[(profile_name, branch)]["objective"],
                branch,
            ),
        ))[:8]
        for pair in itertools.combinations(ranked, 2):
            rank, sigma = _cycle_projection_rank(pair, network)
            if rank != 2:
                continue
            improvement = sum(
                zero["objective"] - best[(profile_name, branch)]["objective"]
                for branch in pair
            )
            candidates.append({
                "profile_name": profile_name,
                "pst_branch_indices": list(pair),
                "single_branch_improvement_sum": improvement,
                "cycle_projection_rank": rank,
                "cycle_projection_minimum_singular_value": sigma,
            })
    return tuple(sorted(
        candidates,
        key=lambda row: (
            -row["single_branch_improvement_sum"],
            -row["cycle_projection_minimum_singular_value"],
            row["profile_name"],
            row["pst_branch_indices"],
        ),
    )[:maximum])


def _coordinate_search(profile, branches, config, pool):
    trace = []

    def solve(taps):
        tasks = tuple(
            (
                profile.name,
                profile.bus_load_multipliers,
                tuple(branches),
                tuple(tap),
                float(config["candidate_time_limit_seconds"]),
                float(config["relative_gap_tolerance"]),
            )
            for tap in dict.fromkeys(taps)
        )
        rows = _parallel(tasks, int(config["workers"]), pool=pool)
        trace.extend(rows)
        return tuple(row for row in rows if row["physical_status"] == "PASS")

    current = (0, 0)
    for device in range(2):
        rows = solve(tuple(
            tuple(tap if index == device else current[index] for index in range(2))
            for tap in TAP_VALUES
        ))
        if rows:
            current = tuple(min(rows, key=lambda row: row["objective"])["tap_vector"])

    far_seed_values = tuple(config["far_probe_taps"])
    far_rows = solve(tuple(itertools.product(far_seed_values, repeat=2)))
    far_rows = tuple(
        row for row in far_rows
        if max(abs(value) for value in row["tap_vector"]) >= 4
    )
    far_current = (
        None
        if not far_rows
        else tuple(min(far_rows, key=lambda row: row["objective"])["tap_vector"])
    )
    if far_current is not None:
        anchor = max(range(2), key=lambda index: abs(far_current[index]))
        other = 1 - anchor
        rows = solve(tuple(
            tuple(tap if index == other else far_current[index] for index in range(2))
            for tap in TAP_VALUES
        ))
        rows = tuple(
            row for row in rows
            if abs(row["tap_vector"][anchor]) >= 4
        )
        if rows:
            far_current = tuple(min(rows, key=lambda row: row["objective"])["tap_vector"])
    return {
        "profile_name": profile.name,
        "pst_branch_indices": list(branches),
        "local_coordinate_tap": list(current),
        "far_coordinate_tap": None if far_current is None else list(far_current),
        "ac_rows": trace,
    }


def _mechanism(zero, candidate, network):
    zero_flow = _branch_magnitudes(zero)
    candidate_flow = _branch_magnitudes(candidate)
    ratios = tuple(
        value / branch.rate_a_mva
        for value, branch in zip(zero_flow, network.branches)
    )
    top = tuple(sorted(range(len(ratios)), key=lambda index: -ratios[index])[:10])
    changes = tuple(candidate_flow[index] - zero_flow[index] for index in top)
    cheap_change = (
        candidate["pg_mw"][0]
        + candidate["pg_mw"][4]
        - zero["pg_mw"][0]
        - zero["pg_mw"][4]
    )
    expensive_change = candidate["pg_mw"][6] - zero["pg_mw"][6]
    return {
        "zero_maximum_branch_loading_ratio": max(ratios),
        "zero_top_loaded_branch_indices": list(top),
        "top_loaded_branch_flow_changes_mva": list(changes),
        "maximum_top_branch_flow_change_mva": max(abs(value) for value in changes),
        "cheap_bus1_bus8_generation_change_mw": cheap_change,
        "expensive_bus12_generation_change_mw": expensive_change,
    }


def _render(record):
    winner = record["best_training_candidate"]
    return "\n".join((
        "# Case57 Two-PST 13-Position Congestion Training",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Winner profile: `{winner['profile_name'] if winner else None}`",
        f"PST branches: `{winner['pst_branch_indices'] if winner else None}`",
        f"Tap: `{winner['tap_vector'] if winner else None}`",
        f"Relative improvement: `{winner['relative_improvement'] if winner else None}`",
        "",
        "This is original-AC training evidence only. The selected tap, objective,",
        "bounds, and AC state are forbidden inputs to the formal M master.",
        "",
    ))


def main() -> int:
    args = _parse_args()
    registration, registration_sha = _load_registration()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite training artifact: {output}")
    config = registration["training_screen"]
    network = load_pglib_case(CASE_PATH)
    cycle = frozenset(cycle_branch_indices(network))
    profiles = build_structured_pressure_profiles(
        network,
        load_scales=tuple(config["load_scales"]),
        redistribution_amplitudes=tuple(config["redistribution_amplitudes"]),
        target_bus_sets=tuple(tuple(row) for row in config["target_bus_sets"]),
    )
    if args.profile_limit:
        if args.profile_limit < 1:
            raise ValueError("profile limit must be positive when supplied")
        profiles = profiles[:args.profile_limit]
    placeholder = tuple(config["fixed_corridor_branches"][:2])
    zero_tasks = tuple(
        (
            profile.name,
            profile.bus_load_multipliers,
            placeholder,
            (0, 0),
            float(config["zero_time_limit_seconds"]),
            float(config["relative_gap_tolerance"]),
        )
        for profile in profiles
    )
    started = time.perf_counter()
    zero_rows_raw = _parallel(zero_tasks, int(config["workers"]))
    zero_rows = tuple({
        **row,
        **_zero_metrics(row, network, cycle),
    } for row in zero_rows_raw)
    retained = _retain_zero_rows(zero_rows, int(config["retained_profile_count"]))
    profile_by_name = {profile.name: profile for profile in profiles}
    probe_tasks = []
    branch_pools = {}
    for zero in retained:
        pool = _candidate_branch_pool(
            zero,
            cycle,
            tuple(config["fixed_corridor_branches"]),
            int(config["candidate_branch_limit"]),
        )
        branch_pools[zero["profile_name"]] = pool
        for branch in pool:
            filler = next(value for value in pool if value != branch)
            for tap in config["single_branch_probe_taps"]:
                probe_tasks.append((
                    zero["profile_name"],
                    profile_by_name[zero["profile_name"]].bus_load_multipliers,
                    (branch, filler),
                    (int(tap), 0),
                    float(config["candidate_time_limit_seconds"]),
                    float(config["relative_gap_tolerance"]),
                ))
    probe_rows = _parallel(tuple(probe_tasks), int(config["workers"]))
    zero_by_profile = {row["profile_name"]: row for row in retained}
    pair_candidates = _rank_pair_candidates(
        probe_rows,
        zero_by_profile,
        network,
        int(config["pair_candidate_count"]),
    )
    coordinate = []
    if pair_candidates:
        with ProcessPoolExecutor(
            max_workers=int(config["workers"]),
            mp_context=multiprocessing.get_context("spawn"),
        ) as pool:
            for pair in pair_candidates:
                coordinate.append(_coordinate_search(
                    profile_by_name[pair["profile_name"]],
                    tuple(pair["pst_branch_indices"]),
                    config,
                    pool,
                ))
    gates = registration["go_gate"]
    evaluated = []
    for search in coordinate:
        zero = zero_by_profile[search["profile_name"]]
        for row in search["ac_rows"]:
            if row["physical_status"] != "PASS":
                continue
            improvement = zero["objective"] - row["objective"]
            relative = improvement / abs(zero["objective"])
            mechanism = _mechanism(zero, row, network)
            far = max(abs(value) for value in row["tap_vector"]) >= int(
                gates["far_tap_minimum_index"]
            )
            gate = (
                far
                and relative >= float(gates["minimum_relative_improvement"])
                and mechanism["cheap_bus1_bus8_generation_change_mw"]
                >= float(gates["minimum_cheap_generation_increase_mw"])
                and mechanism["expensive_bus12_generation_change_mw"]
                <= -float(gates["minimum_expensive_generation_decrease_mw"])
                and mechanism["maximum_top_branch_flow_change_mva"]
                >= float(gates["minimum_top_branch_flow_change_mva"])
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
    all_rows = (*zero_rows_raw, *probe_rows, *(row for search in coordinate for row in search["ac_rows"]))
    record = {
        "schema_version": "case57_pst2_13tap_congestion_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if winner else "NO_GO",
        "claim_scope": "ORIGINAL_AC_TRAINING_NOT_FORMAL_TRUTH_NOT_KOCUK_LUO_CLOSURE",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "information_firewall": registration["information_firewall"],
        "network": {
            "name": network.name,
            "dataset_version": network.dataset_version,
            "source_sha256": network.source_sha256,
            "non_load_case_fingerprint": non_load_case_fingerprint(network),
        },
        "pst": {
            "count": 2,
            "tap_values": list(TAP_VALUES),
            "step_degrees": STEP_DEG,
            "cartesian_count": 169,
            "direct_tap_cost": 0.0,
            "cycle_branch_count": len(cycle),
        },
        "profile_records": [profile.to_record() for profile in profiles],
        "zero_ac_rows": list(zero_rows),
        "retained_zero_profile_names": [row["profile_name"] for row in retained],
        "candidate_branch_pools": {
            key: list(value) for key, value in branch_pools.items()
        },
        "single_branch_probe_rows": list(probe_rows),
        "pair_candidates": list(pair_candidates),
        "coordinate_searches": [
            {key: value for key, value in row.items() if key != "ac_rows"}
            for row in coordinate
        ],
        "evaluated_candidate_rows": evaluated,
        "best_training_candidate": winner,
        "worker_failure_count": sum(row["worker_error"] is not None for row in all_rows),
        "ac_oracle_calls": len(all_rows),
        "wall_seconds": time.perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    output.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": record["screen_result"],
        "profile_count": len(profiles),
        "zero_feasible_count": sum(row["physical_status"] == "PASS" for row in zero_rows),
        "pair_candidate_count": len(pair_candidates),
        "candidate_count": len(evaluated),
        "winner": None if winner is None else {
            "profile_name": winner["profile_name"],
            "pst_branch_indices": winner["pst_branch_indices"],
            "tap_vector": winner["tap_vector"],
            "relative_improvement": winner["relative_improvement"],
        },
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if winner else 2


if __name__ == "__main__":
    raise SystemExit(main())
