#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.run_case57_13tap_continuation_training_v2 import (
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
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case39_pst3_13tap_original_ac_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case39_pst3_13tap_original_ac_screen_v1.json"
)
CASE_PATH = ROOT / "data/pglib/v23.07/pglib_opf_case39_epri.m"
DC_RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case39_pst3_13tap_dc_admission_v1.json"
)
TAPS = tuple(range(-6, 7))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORIGINAL_AC_SCREEN":
        raise ValueError("case39 original-AC screen is not frozen")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case39 frozen source drifted: {path}")
    return registration, hashlib.sha256(raw).hexdigest()


def _selected_profiles(registration) -> tuple[dict[str, object], ...]:
    dc_result = json.loads(DC_RESULT.read_text(encoding="utf-8"))
    if dc_result["status"] != "GO_PREREGISTER_ORIGINAL_AC":
        raise ValueError("case39 DC admission did not release AC screening")
    by_id = {
        row["profile_id"]: row
        for row in dc_result["retained_candidates"]
    }
    rows = []
    for frozen in registration["selected_training_rows"]:
        source = by_id[frozen["profile_id"]]
        for key in (
            "factor_sha256",
            "pst_branch_indices",
            "far_tap_vector",
        ):
            if source[key] != frozen[key]:
                raise ValueError(
                    f"case39 selected profile drifted at {key}: "
                    f"{frozen['profile_id']}"
                )
        rows.append(source)
    return tuple(rows)


def _study(branches) -> MatpowerPSTCase:
    network = load_pglib_case(CASE_PATH)
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(int(branch), TAPS, 2.5) for branch in branches
        ),
    )
    if study.tap_vector_count != 2197:
        raise ValueError("case39 screen requires three PSTs by 13 positions")
    if study.tap_cost((0, 0, 0)) != 0.0:
        raise ValueError("case39 screen requires zero direct tap cost")
    return study


def _solve(
    profile_id,
    factors,
    branches,
    tap,
    warm,
    time_limit,
    gap_tolerance,
    threads,
):
    study = apply_bus_load_multipliers(_study(branches), factors)
    try:
        result = solve_fixed_tap_acopf(
            study,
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
            "profile_name": profile_id,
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
    return _row(profile_id, branches, tap, result)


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


def _generation_transfer(zero, candidate, network):
    costs = tuple(
        float(cost.coefficients[1])
        for cost in network.generator_costs[: len(network.generators)]
    )
    median = sorted(costs)[len(costs) // 2]
    changes = tuple(
        float(candidate_value) - float(zero_value)
        for zero_value, candidate_value in zip(
            zero["pg_mw"],
            candidate["pg_mw"],
        )
    )
    cheap_increase = sum(
        max(0.0, change)
        for change, cost in zip(changes, costs)
        if cost < median
    )
    expensive_decrease = sum(
        max(0.0, -change)
        for change, cost in zip(changes, costs)
        if cost >= median
    )
    zero_flow = _branch_magnitudes(zero)
    candidate_flow = _branch_magnitudes(candidate)
    zero_ratios = tuple(
        flow / branch.rate_a_mva
        for flow, branch in zip(zero_flow, network.branches)
    )
    top = tuple(
        sorted(range(len(zero_ratios)), key=lambda index: -zero_ratios[index])[
            :10
        ]
    )
    changes_on_top = tuple(
        candidate_flow[index] - zero_flow[index] for index in top
    )
    return {
        "median_linear_generation_cost": median,
        "generation_changes_mw": list(changes),
        "cheap_generation_increase_mw": cheap_increase,
        "expensive_generation_decrease_mw": expensive_decrease,
        "top_loaded_branch_indices": list(top),
        "top_loaded_branch_flow_changes_mva": list(changes_on_top),
        "maximum_top_branch_flow_change_mva": max(
            (abs(value) for value in changes_on_top),
            default=0.0,
        ),
    }


def _comparison(
    *,
    profile,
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
            "profile_id": profile["profile_id"],
            "pst_branch_indices": profile["pst_branch_indices"],
            "far_tap_vector": profile["far_tap_vector"],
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
        and max(abs(int(value)) for value in far["tap_vector"])
        >= int(gates["far_tap_minimum_index"])
        and sum(int(value != 0) for value in far["tap_vector"])
        >= int(gates["minimum_nonzero_tap_count"])
        and far_loading is not None
        and far_loading >= float(gates["minimum_far_loading_ratio"])
        and transfer["cheap_generation_increase_mw"]
        >= float(gates["minimum_cheap_generation_increase_mw"])
        and transfer["expensive_generation_decrease_mw"]
        >= float(gates["minimum_expensive_generation_decrease_mw"])
        and transfer["maximum_top_branch_flow_change_mva"]
        >= float(gates["minimum_top_branch_flow_change_mva"])
    )
    return {
        "profile_id": profile["profile_id"],
        "factor_sha256": profile["factor_sha256"],
        "pst_branch_indices": profile["pst_branch_indices"],
        "far_tap_vector": profile["far_tap_vector"],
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
        raise FileExistsError(f"refusing to overwrite case39 AC result: {OUTPUT}")
    profiles = _selected_profiles(registration)
    network = load_pglib_case(CASE_PATH)
    solver = registration["solver"]
    gates = registration["go_gate"]
    started = time.perf_counter()

    zero_tasks = tuple(
        (
            profile["profile_id"],
            tuple(profile["bus_load_multipliers"]),
            tuple(profile["pst_branch_indices"]),
            (0, 0, 0),
            None,
            solver["screen_time_limit_seconds"],
            solver["relative_gap_tolerance"],
            solver["screen_threads_per_worker"],
        )
        for profile in profiles
    )
    zero_rows = _parallel(
        zero_tasks,
        workers=solver["screen_workers"],
    )
    zero_by_profile = {
        row["profile_name"]: row for row in zero_rows
    }

    released = tuple(
        profile
        for profile in profiles
        if zero_by_profile[profile["profile_id"]]["physical_status"] == "PASS"
    )
    candidate_tasks = []
    for profile in released:
        zero = zero_by_profile[profile["profile_id"]]
        for key in ("far_tap_vector", "inward_tap_vector"):
            candidate_tasks.append((
                profile["profile_id"],
                tuple(profile["bus_load_multipliers"]),
                tuple(profile["pst_branch_indices"]),
                tuple(
                    registration["selected_training_rows"][
                        tuple(row["profile_id"] for row in profiles).index(
                            profile["profile_id"]
                        )
                    ][key]
                ),
                _warm_start(zero),
                solver["screen_time_limit_seconds"],
                solver["relative_gap_tolerance"],
                solver["screen_threads_per_worker"],
            ))
    candidate_rows = _parallel(
        candidate_tasks,
        workers=solver["screen_workers"],
    )
    by_profile_tap = {
        (row["profile_name"], tuple(row["tap_vector"])): row
        for row in candidate_rows
    }

    preliminary = []
    for profile in released:
        frozen = next(
            row
            for row in registration["selected_training_rows"]
            if row["profile_id"] == profile["profile_id"]
        )
        far = by_profile_tap[
            (profile["profile_id"], tuple(frozen["far_tap_vector"]))
        ]
        inward = by_profile_tap[
            (profile["profile_id"], tuple(frozen["inward_tap_vector"]))
        ]
        zero = zero_by_profile[profile["profile_id"]]
        apparent = (
            None
            if far["physical_status"] != "PASS"
            else (
                float(zero["objective"]) - float(far["objective"])
            ) / abs(float(zero["objective"]))
        )
        preliminary.append({
            "profile": profile,
            "zero": zero,
            "far": far,
            "inward": inward,
            "apparent_relative_improvement": apparent,
        })
    confirmation_candidates = tuple(
        row
        for row in sorted(
            preliminary,
            key=lambda row: (
                -(
                    row["apparent_relative_improvement"]
                    if row["apparent_relative_improvement"] is not None
                    else -math.inf
                ),
                row["profile"]["profile_id"],
            ),
        )
        if row["far"]["physical_status"] == "PASS"
        and row["inward"]["physical_status"] == "PASS"
        and row["apparent_relative_improvement"]
        >= float(solver["confirmation_release_minimum_improvement"])
    )[: int(solver["maximum_confirmation_profiles"])]

    confirmation_tasks = []
    for row in confirmation_candidates:
        profile = row["profile"]
        for tap, warm in (
            ((0, 0, 0), _warm_start(row["zero"])),
            (
                tuple(profile["far_tap_vector"]),
                _warm_start(row["far"]),
            ),
        ):
            confirmation_tasks.append((
                profile["profile_id"],
                tuple(profile["bus_load_multipliers"]),
                tuple(profile["pst_branch_indices"]),
                tap,
                warm,
                solver["confirmation_time_limit_seconds"],
                solver["relative_gap_tolerance"],
                solver["confirmation_threads_per_worker"],
            ))
    confirmation_rows = _parallel(
        confirmation_tasks,
        workers=solver["confirmation_workers"],
    )
    confirmation_by_profile = {
        profile["profile_id"]: tuple(
            row
            for row in confirmation_rows
            if row["profile_name"] == profile["profile_id"]
        )
        for profile in profiles
    }

    comparisons = []
    for profile in profiles:
        frozen = next(
            row
            for row in registration["selected_training_rows"]
            if row["profile_id"] == profile["profile_id"]
        )
        zero = zero_by_profile[profile["profile_id"]]
        far = by_profile_tap.get(
            (profile["profile_id"], tuple(frozen["far_tap_vector"]))
        )
        inward = by_profile_tap.get(
            (profile["profile_id"], tuple(frozen["inward_tap_vector"]))
        )
        if far is None or inward is None:
            comparisons.append({
                "profile_id": profile["profile_id"],
                "pst_branch_indices": profile["pst_branch_indices"],
                "far_tap_vector": profile["far_tap_vector"],
                "zero": zero,
                "far": far,
                "inward": inward,
                "gate_pass": False,
                "failure_reason": "zero_screen_did_not_release_candidate_calls",
            })
            continue
        confirmed = confirmation_by_profile[profile["profile_id"]]
        comparisons.append(_comparison(
            profile=profile,
            zero_rows=(
                zero,
                *(
                    row
                    for row in confirmed
                    if tuple(row["tap_vector"]) == (0, 0, 0)
                ),
            ),
            far_rows=(
                far,
                *(
                    row
                    for row in confirmed
                    if tuple(row["tap_vector"])
                    == tuple(profile["far_tap_vector"])
                ),
            ),
            inward_row=inward,
            network=network,
            gates=gates,
        ))

    passing = tuple(
        row for row in comparisons if row["gate_pass"]
    )
    selected = min(
        passing,
        key=lambda row: (
            -float(row["certified_relative_advantage"]),
            -float(row["apparent_relative_improvement"]),
            row["profile_id"],
        ),
        default=None,
    )
    status = (
        "GO_ORDER2_ROOT_PREREGISTRATION"
        if selected is not None
        else "NO_GO_PARTIAL_NOT_CLOSURE"
    )
    all_rows = (*zero_rows, *candidate_rows, *confirmation_rows)
    payload = {
        "schema_version": "case39_pst3_13tap_original_ac_screen_v1",
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_ORIGINAL_AC_NOT_TRUTH_NOT_KOCUK_LUO_CLOSURE"
        ),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "selected_training_profile_ids": [
            profile["profile_id"] for profile in profiles
        ],
        "zero_rows": list(zero_rows),
        "candidate_rows": list(candidate_rows),
        "confirmation_rows": list(confirmation_rows),
        "comparisons": comparisons,
        "selected_candidate": selected,
        "released_factor_only_root_profile_id": (
            None if selected is None else selected["profile_id"]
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
            "Freeze a factor-and-placement-only unchanged Clarabel order-two "
            "root. Do not copy the screened tap, objective, bound, or AC state."
            if selected is not None
            else "Freeze case39 under this AC gate; do not run a strict root, "
            "M, B2, or finalization."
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
        "passing_candidate_count": len(passing),
        "selected_profile_id": (
            None if selected is None else selected["profile_id"]
        ),
        "runtime_seconds": payload["runtime_seconds"],
        "output": str(OUTPUT),
    }, indent=2))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
