#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)
from pst_decomp.matpower_uncertainty import (
    apply_bus_load_multipliers,
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    run_pglib_publication_benchmark,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT / "experiments/case30_13tap_alternative_placement_funnel_preregistration.json"
)
OUTPUT = (
    ROOT / "results/experiments/case30_13tap_alternative_placement_funnel_v1.json"
)
TAPS = tuple(range(-6, 7))
STEP_DEG = 2.5
PHYSICAL_TOLERANCE = 1e-6


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 placement funnel is not frozen")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"case30 placement input drifted: {item['path']}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 placement funnel runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _build_study(network, branches) -> MatpowerPSTCase:
    pair = tuple(int(value) for value in branches)
    if len(pair) != 2 or len(frozenset(pair)) != 2:
        raise ValueError("case30 placement funnel requires two distinct PSTs")
    cycle = frozenset(cycle_branch_indices(network))
    if any(branch not in cycle for branch in pair):
        raise ValueError("case30 placement funnel PST must lie on a cycle")
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(PSTDevice(branch, TAPS, STEP_DEG) for branch in pair),
    )
    if study.tap_vector_count != 169 or study.tap_cost((0, 0)) != 0.0:
        raise ValueError("case30 placement funnel domain drifted")
    return study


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
    positive = tuple(float(value) for value in singular if value > 1e-9)
    return int(np.linalg.matrix_rank(columns, tol=1e-9)), min(
        positive,
        default=0.0,
    )


def _finite_or_none(value):
    number = float(value)
    return number if math.isfinite(number) else None


def _warm_start_from_row(row):
    required = ("pg_mw", "qg_mvar", "vm", "va_deg")
    if row is None or any(not row.get(key) for key in required):
        return None
    return MatpowerACOPFWarmStart(
        pg_mw=tuple(row["pg_mw"]),
        qg_mvar=tuple(row["qg_mvar"]),
        vm=tuple(row["vm"]),
        va_deg=tuple(row["va_deg"]),
    )


def _solve_ac_task(task):
    (
        label,
        factors,
        branches,
        tap,
        time_limit,
        relative_gap,
        warm_row,
    ) = task
    started = time.perf_counter()
    try:
        physical = build_preregistered_physical_bundle()
        study = apply_bus_load_multipliers(
            _build_study(physical.study.network, branches),
            factors,
        )
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(relative_gap),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
            warm_start=_warm_start_from_row(warm_row),
        )
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "label": label,
            "pst_branch_indices": list(branches),
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "physical_status": "PARTIAL",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": time.perf_counter() - started,
            "worker_error": f"{type(exc).__name__}: {exc}",
            "pg_mw": [],
            "qg_mvar": [],
            "vm": [],
            "va_deg": [],
            "branch_from_mva": [],
            "branch_to_mva": [],
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
        }
    objective = _finite_or_none(result.objective)
    balance = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical_pass = (
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= PHYSICAL_TOLERANCE
        and violation <= PHYSICAL_TOLERANCE
    )
    return {
        "label": label,
        "pst_branch_indices": list(branches),
        "tap_vector": list(tap),
        "solver_status": result.status,
        "physical_status": "PASS" if physical_pass else "PARTIAL",
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "worker_error": None,
        "pg_mw": list(result.pg_mw),
        "qg_mvar": list(result.qg_mvar),
        "vm": list(result.vm),
        "va_deg": list(result.va_deg),
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
    }


def _parallel(tasks, workers):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_ac_task, ordered))


def _best_physical(rows):
    feasible = tuple(
        row
        for row in rows
        if row["physical_status"] == "PASS" and row["objective"] is not None
    )
    return min(feasible, key=lambda row: row["objective"], default=None)


def _branch_magnitudes(row):
    return tuple(
        max(float(left), float(right))
        for left, right in zip(row["branch_from_mva"], row["branch_to_mva"])
    )


def _mechanism(zero, candidate, network):
    zero_flow = _branch_magnitudes(zero)
    candidate_flow = _branch_magnitudes(candidate)
    ratios = tuple(
        flow / branch.rate_a_mva
        for flow, branch in zip(zero_flow, network.branches)
    )
    top = tuple(sorted(range(len(ratios)), key=lambda index: -ratios[index])[:10])
    changes = tuple(candidate_flow[index] - zero_flow[index] for index in top)
    return {
        "cheap_bus1_generation_change_mw": (
            candidate["pg_mw"][0] - zero["pg_mw"][0]
        ),
        "expensive_bus2_generation_change_mw": (
            candidate["pg_mw"][1] - zero["pg_mw"][1]
        ),
        "maximum_top_branch_flow_change_mva": max(
            (abs(value) for value in changes),
            default=0.0,
        ),
        "top_loaded_branch_indices": list(top),
        "top_loaded_branch_flow_changes_mva": list(changes),
    }


def _ac_screen(physical, registration):
    network = physical.study.network
    scenario = physical.scenarios.scenarios[
        int(registration["training_scenario"]["source_index"])
    ]
    config = registration["ac_screen"]
    pairs = tuple(
        tuple(int(value) for value in row)
        for row in registration["candidate_placements"]
    )
    pair_metadata = []
    for pair in pairs:
        rank, sigma = _cycle_projection_rank(pair, network)
        if rank != 2:
            raise ValueError(f"candidate placement is cycle-rank deficient: {pair}")
        pair_metadata.append({
            "pst_branch_indices": list(pair),
            "cycle_projection_rank": rank,
            "cycle_projection_minimum_singular_value": sigma,
        })
    zero_pair = pairs[0]
    zero_row, = _parallel((
        (
            "short_zero",
            scenario.bus_load_multipliers,
            zero_pair,
            (0, 0),
            config["short_time_limit_seconds"],
            config["relative_gap_tolerance"],
            None,
        ),
    ), config["workers"])
    probe_taps = tuple(
        tuple(int(value) for value in row)
        for row in config["probe_tap_vectors"]
    )
    tasks = tuple(
        (
            "short_probe",
            scenario.bus_load_multipliers,
            pair,
            tap,
            config["short_time_limit_seconds"],
            config["relative_gap_tolerance"],
            zero_row,
        )
        for pair in pairs
        for tap in probe_taps
    )
    probe_rows = _parallel(tasks, config["workers"])
    ranked = []
    for pair in pairs:
        best = _best_physical(
            row
            for row in probe_rows
            if tuple(row["pst_branch_indices"]) == pair
            and max(abs(value) for value in row["tap_vector"]) >= 4
        )
        if best is None or zero_row["physical_status"] != "PASS":
            continue
        ranked.append({
            "pst_branch_indices": list(pair),
            "short_best_row": best,
            "short_relative_improvement": (
                zero_row["objective"] - best["objective"]
            ) / abs(zero_row["objective"]),
        })
    ranked.sort(key=lambda row: (
        -row["short_relative_improvement"],
        row["pst_branch_indices"],
    ))
    retained = tuple(ranked[: int(config["confirmation_pair_count"])])
    confirmation_tasks = []
    for candidate in retained:
        pair = tuple(candidate["pst_branch_indices"])
        far = candidate["short_best_row"]
        confirmation_tasks.extend((
            (
                "confirmed_zero_from_far",
                scenario.bus_load_multipliers,
                pair,
                (0, 0),
                config["confirmation_time_limit_seconds"],
                config["relative_gap_tolerance"],
                far,
            ),
            (
                "confirmed_far_from_zero",
                scenario.bus_load_multipliers,
                pair,
                tuple(far["tap_vector"]),
                config["confirmation_time_limit_seconds"],
                config["relative_gap_tolerance"],
                zero_row,
            ),
        ))
    confirmation_rows = _parallel(confirmation_tasks, config["workers"])
    confirmed = []
    gates = registration["training_acceptance"]
    for candidate in retained:
        pair = tuple(candidate["pst_branch_indices"])
        far_tap = tuple(candidate["short_best_row"]["tap_vector"])
        zero = _best_physical((
            zero_row,
            *(
                row
                for row in confirmation_rows
                if tuple(row["pst_branch_indices"]) == pair
                and tuple(row["tap_vector"]) == (0, 0)
            ),
        ))
        far = _best_physical((
            candidate["short_best_row"],
            *(
                row
                for row in confirmation_rows
                if tuple(row["pst_branch_indices"]) == pair
                and tuple(row["tap_vector"]) == far_tap
            ),
        ))
        if zero is None or far is None:
            continue
        relative = (zero["objective"] - far["objective"]) / abs(zero["objective"])
        mechanism = _mechanism(zero, far, network)
        gate = (
            max(abs(value) for value in far_tap)
            >= int(gates["far_tap_minimum_index"])
            and relative >= float(gates["minimum_relative_improvement"])
            and mechanism["cheap_bus1_generation_change_mw"]
            >= float(gates["minimum_cheap_generation_increase_mw"])
            and mechanism["expensive_bus2_generation_change_mw"]
            <= -float(gates["minimum_expensive_generation_decrease_mw"])
            and mechanism["maximum_top_branch_flow_change_mva"]
            >= float(gates["minimum_top_branch_flow_change_mva"])
        )
        confirmed.append({
            "pst_branch_indices": list(pair),
            "confirmed_zero_row": zero,
            "confirmed_far_row": far,
            "confirmed_relative_improvement": relative,
            "mechanism": mechanism,
            "ac_gate_pass": gate,
        })
    confirmed.sort(key=lambda row: (
        not row["ac_gate_pass"],
        -row["confirmed_relative_improvement"],
        row["pst_branch_indices"],
    ))
    return {
        "scenario_name": scenario.name,
        "scenario_factor_sha256": scenario.factor_sha256,
        "pair_metadata": pair_metadata,
        "short_zero_row": zero_row,
        "probe_rows": list(probe_rows),
        "confirmation_rows": list(confirmation_rows),
        "confirmed_candidates": confirmed,
        "worker_failure_count": sum(
            row["worker_error"] is not None
            for row in (zero_row, *probe_rows, *confirmation_rows)
        ),
    }


def _reference_preflight(physical, registration, candidate):
    pair = tuple(candidate["pst_branch_indices"])
    scenario = physical.scenarios.scenarios[
        int(registration["training_scenario"]["source_index"])
    ]
    study = _build_study(physical.study.network, pair)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TRAIN",
        scenario_names=(scenario.name,),
        bus_load_multiplier_rows=(scenario.bus_load_multipliers,),
        nominal_probabilities=(1.0,),
        generator_name="case30_alternative_placement_reference_preflight_v1",
        generator_configuration={
            "source_scenario_set_fingerprint": physical.scenarios.fingerprint,
            "source_scenario_index": int(
                registration["training_scenario"]["source_index"]
            ),
            "selection_scope": "TRAIN_reference_reliability_only",
            "formal_master_may_read_training_tap_or_bound": "false",
        },
    )
    config = registration["reference_preflight"]
    try:
        result = run_pglib_publication_benchmark(
            study,
            methods=("M",),
            load_scenario_set=scenario_set,
            total_variation_radius=0.0,
            require_branching_certificate=False,
            max_spatial_nodes=int(config["max_spatial_nodes"]),
            comparison_core_budget=int(config["core_budget"]),
            luo_max_wall_seconds=float(config["wall_seconds"]),
            luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
            oracle_ac_time_limit_seconds=float(
                config["oracle_ac_time_limit_seconds"]
            ),
            obbt_solver_name="GUROBI_NATIVE",
            obbt_solver_threads=int(config["core_budget"]),
            perspective_obbt_wall_fraction=float(
                config["perspective_obbt_wall_fraction"]
            ),
            perspective_anchor_interaction_order=1,
            fractional_reanchor_interaction_order=1,
            spatial_continuation_wall_fraction=float(
                config["spatial_continuation_wall_fraction"]
            ),
            branching_certificate_wall_fraction=0.0,
            partition_reference_max_rounds=int(
                config["partition_reference_max_rounds"]
            ),
            partition_transfer_mode="full",
            use_leaf_parametric_cuts=True,
            leaf_parametric_wall_fraction=float(
                config["leaf_parametric_wall_fraction"]
            ),
            leaf_artificial_penalty=1e6,
            luo_initial_tap_policy="zero_tap_then_master",
            require_nonzero_truth=False,
            run_configuration={
                "claim_scope": "TRAIN_REFERENCE_RELIABILITY_PREFLIGHT_ONLY",
                "formal_master_reads_training_tap": "false",
                "formal_master_reads_training_bound": "false",
                "candidate_placement": json.dumps(list(pair)),
            },
        )
    except Exception as exc:  # pragma: no cover - solver boundary
        return {
            "pst_branch_indices": list(pair),
            "status": "PREFLIGHT_EXCEPTION",
            "preflight_gate_pass": False,
            "error": f"{type(exc).__name__}: {exc}",
            "benchmark": None,
            "diagnostics": {},
        }
    row, = result.rows
    families = row.cuts_by_family_dict
    diagnostics = {
        "benchmark_row_status": row.status,
        "termination_reason": row.termination_reason,
        "partition_reference_rounds": families.get(
            "partition_reference_round", 0
        ),
        "partition_reference_failures": families.get(
            "partition_reference_failure", 0
        ),
        "partition_reference_selection_failures": families.get(
            "partition_reference_selection_failure", 0
        ),
        "leaf_parametric_time_limits": families.get(
            "leaf_parametric_time_limit", 0
        ),
        "fractional_rows": families.get(
            "partition_fractional_reanchor_master", 0
        ),
        "baseline_rows": families.get("partition_baseline_master", 0),
        "pareto_rows": families.get("partition_pareto_master", 0),
        "combined_access_fraction": row.full_oracle_and_reference_tap_fraction,
        "scenario_worker_failures": row.scenario_parallel_worker_failure_count,
    }
    gate = (
        diagnostics["partition_reference_rounds"]
        == int(config["partition_reference_max_rounds"])
        and diagnostics["partition_reference_failures"] == 0
        and diagnostics["leaf_parametric_time_limits"] == 0
        and diagnostics["fractional_rows"] > 0
        and diagnostics["scenario_worker_failures"] == 0
        and diagnostics["combined_access_fraction"]
        <= float(config["maximum_combined_access_fraction"])
    )
    return {
        "pst_branch_indices": list(pair),
        "status": "PASS_REFERENCE_PREFLIGHT" if gate else "PARTIAL_REFERENCE_PREFLIGHT",
        "preflight_gate_pass": gate,
        "error": None,
        "benchmark": result.to_record(),
        "diagnostics": diagnostics,
    }


def _formal_factor_record(physical, registration, selected_pair):
    scenario = physical.scenarios.scenarios[
        int(registration["training_scenario"]["source_index"])
    ]
    weight = float(registration["formal_holdout_rule"]["anchor_weight"])
    factors = tuple(
        weight * float(value) + (1.0 - weight)
        for value in scenario.bus_load_multipliers
    )
    study = _build_study(physical.study.network, selected_pair)
    formal = build_load_scenario_set_from_bus_factors(
        study,
        role="TEST",
        scenario_names=("formal_profile_a_shrink",),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_alternative_placement_formal_holdout_v1",
        generator_configuration={
            "anchor_weight": weight,
            "source_factor_sha256": scenario.factor_sha256,
            "rule_frozen_before_training": "true",
            "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
            "non_load_network_data": "unchanged",
        },
    )
    row = formal.scenarios[0]
    if row.factor_sha256 != registration["formal_holdout_rule"][
        "expected_factor_sha256"
    ]:
        raise ValueError("case30 formal holdout factor drifted")
    return {
        "selected_pst_branch_indices": list(selected_pair),
        "scenario_name": row.name,
        "factor_sha256": row.factor_sha256,
        "scenario_set_fingerprint": formal.fingerprint,
        "bus_load_multipliers": list(row.bus_load_multipliers),
        "selection_firewall": (
            "formal M may read this placement and factor row only; it may not "
            "read any training tap, objective, bound, AC state, or preflight row"
        ),
    }


def _render(record):
    selected = record["selected_formal_input"]
    return "\n".join((
        "# Case30 13-Position Alternative-Placement Funnel",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Selected formal placement: `{None if selected is None else selected['selected_pst_branch_indices']}`",
        f"AC-confirmed candidates: `{record['ac_confirmed_pass_count']}`",
        f"Reference-preflight passes: `{record['reference_preflight_pass_count']}`",
        "",
        "This is TRAIN case-design evidence only, not a formal Kocuk-Luo",
        "closure result. Training taps, objectives, bounds, and states are",
        "forbidden inputs to the formal master.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 placement funnel")
    registration, registration_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    if physical.scenarios.fingerprint != registration["training_scenario"][
        "source_scenario_set_fingerprint"
    ]:
        raise ValueError("case30 placement funnel scenario set drifted")
    started = time.perf_counter()
    ac_screen = _ac_screen(physical, registration)
    ac_pass = tuple(
        row for row in ac_screen["confirmed_candidates"]
        if row["ac_gate_pass"]
    )
    preflight_limit = int(
        registration["reference_preflight"]["candidate_count"]
    )
    preflights = tuple(
        _reference_preflight(physical, registration, candidate)
        for candidate in ac_pass[:preflight_limit]
    )
    passing_preflights = tuple(
        row for row in preflights if row["preflight_gate_pass"]
    )
    selected_pair = (
        None
        if not passing_preflights
        else tuple(passing_preflights[0]["pst_branch_indices"])
    )
    selected_formal = (
        None
        if selected_pair is None
        else _formal_factor_record(physical, registration, selected_pair)
    )
    screen_pass = (
        selected_formal is not None
        and ac_screen["worker_failure_count"] == 0
    )
    record = {
        "schema_version": "case30_13tap_alternative_placement_funnel_v1",
        "status": "TRAINING_ONLY_NOT_FORMAL_CLOSURE",
        "screen_result": "GO_FORMAL_PREREGISTRATION" if screen_pass else "NO_GO",
        "claim_scope": "CASE_DESIGN_TRAINING_ONLY",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "information_firewall": registration["information_firewall"],
        "ac_screen": ac_screen,
        "reference_preflights": list(preflights),
        "ac_confirmed_pass_count": len(ac_pass),
        "reference_preflight_pass_count": len(passing_preflights),
        "selected_formal_input": selected_formal,
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "screen_result": record["screen_result"],
        "ac_confirmed_pass_count": len(ac_pass),
        "reference_preflight_pass_count": len(passing_preflights),
        "selected_formal_placement": (
            None if selected_pair is None else list(selected_pair)
        ),
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if screen_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
