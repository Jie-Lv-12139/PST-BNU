#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from case14_dc_congestion_support import solve_dc_opf
from run_case57_13tap_continuation_training_v2 import (
    _best_physical,
    _branch_magnitudes,
    _row,
    _warm_start,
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


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case57_api_pst4_13tap_original_ac_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case57_api_pst4_13tap_original_ac_screen_v1.json"
)
CASE_PATH = (
    ROOT / "data/pglib/v23.07/pglib_opf_case57_ieee__api.m"
)
TAPS = tuple(range(-6, 7))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORIGINAL_AC_SCREEN":
        raise ValueError("case57 API original-AC screen is not frozen")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case57 API frozen source drifted: {path}")
    return registration, hashlib.sha256(raw).hexdigest()


def _study(branches) -> MatpowerPSTCase:
    network = load_pglib_case(CASE_PATH)
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(int(branch), TAPS, 2.5) for branch in branches
        ),
    )
    if study.tap_vector_count != 28561:
        raise ValueError("case57 API screen requires four PSTs by 13 positions")
    if study.tap_cost((0, 0, 0, 0)) != 0.0:
        raise ValueError("case57 API screen requires zero direct tap cost")
    return study


def _phase_bounds(branches, taps):
    return {
        int(branch): (2.5 * int(tap), 2.5 * int(tap))
        for branch, tap in zip(branches, taps)
    }


def _verify_dc_design(registration, network) -> dict[str, object]:
    factors = tuple(1.0 for _ in network.buses)
    zero = solve_dc_opf(network, factors)
    if zero.status != "OPTIMAL":
        raise ValueError("case57 API zero DC design point drifted")
    all_cycle = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={
            branch: (-15.0, 15.0)
            for branch in cycle_branch_indices(network)
        },
    )
    if all_cycle.status != "OPTIMAL":
        raise ValueError("case57 API all-cycle DC point drifted")
    all_cycle_improvement = (
        float(zero.objective) - float(all_cycle.objective)
    ) / abs(float(zero.objective))
    expected_all = float(
        registration["dc_design_evidence"][
            "all_cycle_relative_improvement"
        ]
    )
    if abs(all_cycle_improvement - expected_all) > 1e-10:
        raise ValueError("case57 API all-cycle DC evidence drifted")

    route_rows = []
    for route in registration["routes"]:
        fixed = solve_dc_opf(
            network,
            factors,
            phase_bounds_deg=_phase_bounds(
                route["pst_branch_indices"],
                route["far_tap_vector"],
            ),
        )
        if fixed.status != "OPTIMAL":
            raise ValueError(f"case57 API route DC point drifted: {route['id']}")
        improvement = (
            float(zero.objective) - float(fixed.objective)
        ) / abs(float(zero.objective))
        if abs(improvement - float(route["dc_relative_improvement"])) > 1e-10:
            raise ValueError(
                f"case57 API route DC objective drifted: {route['id']}"
            )
        route_rows.append({
            "route_id": route["id"],
            "zero_dc_objective": zero.objective,
            "fixed_dc_objective": fixed.objective,
            "fixed_dc_relative_improvement": improvement,
            "fixed_dc_maximum_loading_ratio": fixed.maximum_loading_ratio,
        })
    return {
        "zero_dc_objective": zero.objective,
        "zero_dc_maximum_loading_ratio": zero.maximum_loading_ratio,
        "all_cycle_dc_objective": all_cycle.objective,
        "all_cycle_relative_improvement": all_cycle_improvement,
        "routes": route_rows,
    }


def _solve(
    route_id,
    branches,
    tap,
    warm,
    time_limit,
    gap_tolerance,
    threads,
):
    try:
        result = solve_fixed_tap_acopf(
            _study(branches),
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(gap_tolerance),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(threads),
            ),
            warm_start=warm,
        )
    except Exception as exc:  # pragma: no cover - solver/process boundary
        return {
            "profile_name": route_id,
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
    return _row(route_id, branches, tap, result)


def _solve_task(task):
    return _solve(*task)


def _parallel(tasks, *, workers):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_task, ordered))


def _finite(value) -> bool:
    return value is not None and math.isfinite(float(value))


def _strongest_lower_bound(rows) -> float | None:
    finite = tuple(
        float(row["lower_bound"])
        for row in rows
        if row is not None and _finite(row["lower_bound"])
    )
    return max(finite, default=None)


def _loading_ratio(row, network) -> float | None:
    if row is None or not row["branch_from_mva"]:
        return None
    return max(
        magnitude / branch.rate_a_mva
        for magnitude, branch in zip(_branch_magnitudes(row), network.branches)
        if branch.rate_a_mva > 0.0
    )


def _generation_transfer(zero, far, network):
    costs = tuple(
        float(cost.coefficients[1])
        for cost in network.generator_costs[: len(network.generators)]
    )
    median = sorted(costs)[len(costs) // 2]
    generation_changes = tuple(
        float(candidate) - float(baseline)
        for baseline, candidate in zip(zero["pg_mw"], far["pg_mw"])
    )
    cheap_increase = sum(
        max(0.0, change)
        for change, cost in zip(generation_changes, costs)
        if cost < median
    )
    expensive_decrease = sum(
        max(0.0, -change)
        for change, cost in zip(generation_changes, costs)
        if cost >= median
    )
    zero_flow = _branch_magnitudes(zero)
    far_flow = _branch_magnitudes(far)
    ratios = tuple(
        flow / branch.rate_a_mva
        for flow, branch in zip(zero_flow, network.branches)
    )
    top = tuple(
        sorted(range(len(ratios)), key=lambda index: -ratios[index])[:10]
    )
    flow_changes = tuple(far_flow[index] - zero_flow[index] for index in top)
    return {
        "median_linear_generation_cost": median,
        "generation_changes_mw": list(generation_changes),
        "cheap_generation_increase_mw": cheap_increase,
        "expensive_generation_decrease_mw": expensive_decrease,
        "top_loaded_branch_indices": list(top),
        "top_loaded_branch_flow_changes_mva": list(flow_changes),
        "maximum_top_branch_flow_change_mva": max(
            (abs(value) for value in flow_changes),
            default=0.0,
        ),
    }


def _comparison(
    *,
    route,
    zero_rows,
    far_rows,
    inward_row,
    network,
    gates,
):
    zero = _best_physical(zero_rows)
    far = _best_physical(far_rows)
    if zero is None or far is None or inward_row["physical_status"] != "PASS":
        return {
            "route_id": route["id"],
            "selection_priority": route["selection_priority"],
            "pst_branch_indices": route["pst_branch_indices"],
            "far_tap_vector": route["far_tap_vector"],
            "zero": zero,
            "far": far,
            "inward": inward_row,
            "gate_pass": False,
            "failure_reason": "missing_physical_zero_far_or_inward",
        }
    zero_lower = _strongest_lower_bound(zero_rows)
    apparent = (
        float(zero["objective"]) - float(far["objective"])
    ) / abs(float(zero["objective"]))
    certified = (
        None
        if zero_lower is None
        else (
            zero_lower - float(far["objective"])
        ) / abs(float(zero["objective"]))
    )
    transfer = _generation_transfer(zero, far, network)
    zero_loading = _loading_ratio(zero, network)
    far_loading = _loading_ratio(far, network)
    gate_pass = (
        apparent >= float(gates["minimum_relative_improvement"])
        and certified is not None
        and certified
        >= float(gates["minimum_certified_relative_advantage"])
        and _finite(zero["relative_gap"])
        and float(zero["relative_gap"])
        <= float(gates["maximum_zero_relative_gap"])
        and _finite(far["relative_gap"])
        and float(far["relative_gap"])
        <= float(gates["maximum_far_relative_gap"])
        and far_loading is not None
        and far_loading >= float(gates["minimum_far_loading_ratio"])
        and max(abs(int(value)) for value in far["tap_vector"])
        >= int(gates["far_tap_minimum_index"])
        and sum(int(value != 0) for value in far["tap_vector"])
        >= int(gates["minimum_nonzero_tap_count"])
        and transfer["cheap_generation_increase_mw"]
        >= float(gates["minimum_cheap_generation_increase_mw"])
        and transfer["expensive_generation_decrease_mw"]
        >= float(gates["minimum_expensive_generation_decrease_mw"])
        and transfer["maximum_top_branch_flow_change_mva"]
        >= float(gates["minimum_top_branch_flow_change_mva"])
    )
    return {
        "route_id": route["id"],
        "selection_priority": route["selection_priority"],
        "pst_branch_indices": route["pst_branch_indices"],
        "far_tap_vector": route["far_tap_vector"],
        "zero": zero,
        "far": far,
        "inward": inward_row,
        "zero_strongest_lower_bound": zero_lower,
        "apparent_relative_improvement": apparent,
        "certified_relative_advantage": certified,
        "zero_maximum_loading_ratio": zero_loading,
        "far_maximum_loading_ratio": far_loading,
        "generation_transfer": transfer,
        "gate_pass": gate_pass,
        "failure_reason": None if gate_pass else "one_or_more_go_gates_failed",
    }


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(
            f"refusing to overwrite case57 API AC result: {OUTPUT}"
        )
    network = load_pglib_case(CASE_PATH)
    if network.source_sha256 != registration["network"]["source_sha256"]:
        raise ValueError("case57 API network identity drifted")
    dc_evidence = _verify_dc_design(registration, network)
    routes = tuple(registration["routes"])
    solver = registration["solver"]
    gates = registration["go_gate"]
    started = time.perf_counter()

    zero_route = routes[0]
    zero_row, = _parallel((
        (
            "common_zero",
            tuple(zero_route["pst_branch_indices"]),
            (0, 0, 0, 0),
            None,
            solver["screen_time_limit_seconds"],
            solver["relative_gap_tolerance"],
            solver["screen_zero_threads"],
        ),
    ), workers=1)

    candidate_rows = ()
    if zero_row["physical_status"] == "PASS":
        candidate_rows = _parallel(
            tuple(
                (
                    route["id"],
                    tuple(route["pst_branch_indices"]),
                    tuple(route[key]),
                    _warm_start(zero_row),
                    solver["screen_time_limit_seconds"],
                    solver["relative_gap_tolerance"],
                    solver["screen_candidate_threads_per_worker"],
                )
                for route in routes
                for key in ("far_tap_vector", "inward_tap_vector")
            ),
            workers=solver["screen_candidate_workers"],
        )
    by_route_tap = {
        (row["profile_name"], tuple(row["tap_vector"])): row
        for row in candidate_rows
    }

    preliminary = []
    for route in routes:
        far = by_route_tap.get(
            (route["id"], tuple(route["far_tap_vector"]))
        )
        inward = by_route_tap.get(
            (route["id"], tuple(route["inward_tap_vector"]))
        )
        apparent = (
            None
            if far is None or far["physical_status"] != "PASS"
            else (
                float(zero_row["objective"]) - float(far["objective"])
            ) / abs(float(zero_row["objective"]))
        )
        preliminary.append({
            "route": route,
            "far": far,
            "inward": inward,
            "apparent_relative_improvement": apparent,
        })
    confirmation_routes = tuple(
        row
        for row in preliminary
        if row["far"] is not None
        and row["far"]["physical_status"] == "PASS"
        and row["inward"] is not None
        and row["inward"]["physical_status"] == "PASS"
        and row["apparent_relative_improvement"]
        >= float(solver["confirmation_release_minimum_improvement"])
    )

    confirmation_rows = ()
    if confirmation_routes:
        tasks = [(
            "common_zero",
            tuple(zero_route["pst_branch_indices"]),
            (0, 0, 0, 0),
            _warm_start(zero_row),
            solver["confirmation_time_limit_seconds"],
            solver["relative_gap_tolerance"],
            solver["confirmation_threads_per_worker"],
        )]
        tasks.extend(
            (
                row["route"]["id"],
                tuple(row["route"]["pst_branch_indices"]),
                tuple(row["route"]["far_tap_vector"]),
                _warm_start(row["far"]),
                solver["confirmation_time_limit_seconds"],
                solver["relative_gap_tolerance"],
                solver["confirmation_threads_per_worker"],
            )
            for row in confirmation_routes
        )
        confirmation_rows = _parallel(
            tasks,
            workers=solver["confirmation_workers"],
        )
    zero_confirmations = tuple(
        row
        for row in confirmation_rows
        if row["profile_name"] == "common_zero"
    )

    comparisons = []
    for route in routes:
        far = by_route_tap.get(
            (route["id"], tuple(route["far_tap_vector"]))
        )
        inward = by_route_tap.get(
            (route["id"], tuple(route["inward_tap_vector"]))
        )
        if far is None or inward is None:
            comparisons.append({
                "route_id": route["id"],
                "selection_priority": route["selection_priority"],
                "pst_branch_indices": route["pst_branch_indices"],
                "far_tap_vector": route["far_tap_vector"],
                "zero": zero_row,
                "far": far,
                "inward": inward,
                "gate_pass": False,
                "failure_reason": "common_zero_did_not_release_candidate_calls",
            })
            continue
        far_confirmations = tuple(
            row
            for row in confirmation_rows
            if row["profile_name"] == route["id"]
        )
        comparisons.append(_comparison(
            route=route,
            zero_rows=(zero_row, *zero_confirmations),
            far_rows=(far, *far_confirmations),
            inward_row=inward,
            network=network,
            gates=gates,
        ))

    passing = tuple(row for row in comparisons if row["gate_pass"])
    selected = min(
        passing,
        key=lambda row: (
            int(row["selection_priority"]),
            -float(row["certified_relative_advantage"]),
            row["route_id"],
        ),
        default=None,
    )
    status = (
        "GO_ORDER2_ROOT_PREREGISTRATION"
        if selected is not None
        else "NO_GO_PARTIAL_NOT_CLOSURE"
    )
    all_rows = (zero_row, *candidate_rows, *confirmation_rows)
    payload = {
        "schema_version": "case57_api_pst4_13tap_original_ac_screen_v1",
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_ORIGINAL_AC_NOT_TRUTH_NOT_KOCUK_LUO_CLOSURE"
        ),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "dc_design_evidence": dc_evidence,
        "zero_row": zero_row,
        "candidate_rows": list(candidate_rows),
        "confirmation_rows": list(confirmation_rows),
        "comparisons": comparisons,
        "selected_candidate": selected,
        "released_factor_only_root_route_id": (
            None if selected is None else selected["route_id"]
        ),
        "released_factor_only_root_placement": (
            None if selected is None else selected["pst_branch_indices"]
        ),
        "original_ac_call_count": len(all_rows),
        "worker_failure_count": sum(
            row["solver_status"] == "WORKER_FAILURE" for row in all_rows
        ),
        "cartesian_tap_vectors_evaluated": 0,
        "strict_root_call_count": 0,
        "master_call_count": 0,
        "runtime_seconds": time.perf_counter() - started,
        "next_action": (
            "Freeze the unchanged official case and selected placement only "
            "into a factor-only Clarabel order-two root. Do not copy the "
            "screened tap, objective, bound, or AC state."
            if selected is not None
            else "Freeze this official API case under the registered routes; "
            "do not run a strict root, M, B2, or finalization."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": status,
        "original_ac_call_count": len(all_rows),
        "worker_failure_count": payload["worker_failure_count"],
        "passing_route_count": len(passing),
        "selected_route_id": (
            None if selected is None else selected["route_id"]
        ),
        "runtime_seconds": payload["runtime_seconds"],
        "output": str(OUTPUT),
    }, indent=2))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
