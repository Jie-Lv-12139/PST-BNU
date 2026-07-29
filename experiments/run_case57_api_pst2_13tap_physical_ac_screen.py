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
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case57_api_pst2_13tap_physical_ac_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case57_api_pst2_13tap_physical_ac_screen_v1.json"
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
    if registration["status"] != "FROZEN_BEFORE_PHYSICAL_AC_SCREEN":
        raise ValueError("case57 API two-PST AC screen is not frozen")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case57 API two-PST source drifted: {path}")
    return registration, hashlib.sha256(raw).hexdigest()


def _study(branches) -> MatpowerPSTCase:
    network = load_pglib_case(CASE_PATH)
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(int(branch), TAPS, 2.5) for branch in branches
        ),
    )
    if study.tap_vector_count != 169:
        raise ValueError("case57 API screen requires two PSTs by 13 positions")
    if study.tap_cost((0, 0)) != 0.0:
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
    far = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg=_phase_bounds(
            registration["pst"]["branch_indices"],
            registration["pst"]["far_tap_vector"],
        ),
    )
    inward = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg=_phase_bounds(
            registration["pst"]["branch_indices"],
            registration["pst"]["inward_tap_vector"],
        ),
    )
    if any(row.status != "OPTIMAL" for row in (zero, far, inward)):
        raise ValueError("case57 API two-PST DC evidence is not optimal")

    def improvement(row):
        return (
            float(zero.objective) - float(row.objective)
        ) / abs(float(zero.objective))

    observed = {
        "zero_dc_objective": zero.objective,
        "zero_dc_maximum_loading_ratio": zero.maximum_loading_ratio,
        "far_dc_objective": far.objective,
        "far_relative_improvement": improvement(far),
        "far_dc_maximum_loading_ratio": far.maximum_loading_ratio,
        "inward_dc_objective": inward.objective,
        "inward_relative_improvement": improvement(inward),
        "inward_dc_maximum_loading_ratio": inward.maximum_loading_ratio,
    }
    for key, value in observed.items():
        if abs(
            float(value)
            - float(registration["dc_design_evidence"][key])
        ) > 1e-9:
            raise ValueError(f"case57 API two-PST DC drifted: {key}")
    return observed


def _solve(
    label,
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
            "profile_name": label,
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
    return _row(label, branches, tap, result)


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


def _loading_ratio(row, network) -> float | None:
    if row is None or not row["branch_from_mva"]:
        return None
    return max(
        magnitude / branch.rate_a_mva
        for magnitude, branch in zip(_branch_magnitudes(row), network.branches)
        if branch.rate_a_mva > 0.0
    )


def _mechanism(zero, far, network):
    bus12_indices = tuple(
        index
        for index, generator in enumerate(network.generators)
        if generator.bus_id == 12
    )
    if len(bus12_indices) != 1:
        raise ValueError("case57 API requires one bus-12 generator")
    expensive_index = bus12_indices[0]
    changes = tuple(
        float(candidate) - float(baseline)
        for baseline, candidate in zip(zero["pg_mw"], far["pg_mw"])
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
        "bus12_generator_index": expensive_index,
        "generation_changes_mw": list(changes),
        "expensive_bus12_generation_decrease_mw": max(
            0.0,
            -changes[expensive_index],
        ),
        "replacement_generation_increase_mw": sum(
            max(0.0, change)
            for index, change in enumerate(changes)
            if index != expensive_index
        ),
        "top_loaded_branch_indices": list(top),
        "top_loaded_branch_flow_changes_mva": list(flow_changes),
        "maximum_top_branch_flow_change_mva": max(
            (abs(value) for value in flow_changes),
            default=0.0,
        ),
    }


def _comparison(zero_rows, far_rows, inward, network, registration):
    zero = _best_physical(zero_rows)
    far = _best_physical(far_rows)
    gates = registration["physical_go_gate"]
    if zero is None or far is None or inward["physical_status"] != "PASS":
        return {
            "zero": zero,
            "far": far,
            "inward": inward,
            "gate_pass": False,
            "failure_reason": "missing_physical_zero_far_or_inward",
        }
    apparent = (
        float(zero["objective"]) - float(far["objective"])
    ) / abs(float(zero["objective"]))
    mechanism = _mechanism(zero, far, network)
    far_loading = _loading_ratio(far, network)
    gate_pass = (
        apparent >= float(gates["minimum_apparent_relative_improvement"])
        and math.isfinite(float(zero["relative_gap"]))
        and float(zero["relative_gap"])
        <= float(gates["maximum_admission_relative_gap"])
        and math.isfinite(float(far["relative_gap"]))
        and float(far["relative_gap"])
        <= float(gates["maximum_admission_relative_gap"])
        and far_loading is not None
        and far_loading >= float(gates["minimum_far_loading_ratio"])
        and mechanism["expensive_bus12_generation_decrease_mw"]
        >= float(gates["minimum_expensive_bus12_decrease_mw"])
        and mechanism["replacement_generation_increase_mw"]
        >= float(gates["minimum_replacement_generation_increase_mw"])
        and mechanism["maximum_top_branch_flow_change_mva"]
        >= float(gates["minimum_top_branch_flow_change_mva"])
    )
    return {
        "pst_branch_indices": registration["pst"]["branch_indices"],
        "far_tap_vector": registration["pst"]["far_tap_vector"],
        "zero": zero,
        "far": far,
        "inward": inward,
        "apparent_relative_improvement": apparent,
        "far_maximum_loading_ratio": far_loading,
        "mechanism": mechanism,
        "gate_pass": gate_pass,
        "failure_reason": None if gate_pass else "one_or_more_go_gates_failed",
        "certification_deferred_to_kocuk_luo": True,
    }


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(
            f"refusing to overwrite case57 API two-PST result: {OUTPUT}"
        )
    network = load_pglib_case(CASE_PATH)
    dc_evidence = _verify_dc_design(registration, network)
    solver = registration["solver"]
    branches = tuple(registration["pst"]["branch_indices"])
    far_tap = tuple(registration["pst"]["far_tap_vector"])
    inward_tap = tuple(registration["pst"]["inward_tap_vector"])
    started = time.perf_counter()

    zero, = _parallel((
        (
            "zero",
            branches,
            (0, 0),
            None,
            solver["screen_time_limit_seconds"],
            solver["relative_gap_tolerance"],
            solver["screen_zero_threads"],
        ),
    ), workers=1)
    candidates = ()
    if zero["physical_status"] == "PASS":
        candidates = _parallel((
            (
                "far",
                branches,
                far_tap,
                _warm_start(zero),
                solver["screen_time_limit_seconds"],
                solver["relative_gap_tolerance"],
                solver["screen_candidate_threads_per_worker"],
            ),
            (
                "inward",
                branches,
                inward_tap,
                _warm_start(zero),
                solver["screen_time_limit_seconds"],
                solver["relative_gap_tolerance"],
                solver["screen_candidate_threads_per_worker"],
            ),
        ), workers=solver["screen_candidate_workers"])
    far = next(
        (row for row in candidates if row["profile_name"] == "far"),
        None,
    )
    inward = next(
        (row for row in candidates if row["profile_name"] == "inward"),
        None,
    )
    preliminary = (
        None
        if far is None or far["physical_status"] != "PASS"
        else (
            float(zero["objective"]) - float(far["objective"])
        ) / abs(float(zero["objective"]))
    )
    confirmations = ()
    if (
        far is not None
        and inward is not None
        and far["physical_status"] == "PASS"
        and inward["physical_status"] == "PASS"
        and preliminary
        >= float(solver["confirmation_release_minimum_improvement"])
    ):
        confirmations = _parallel((
            (
                "zero_confirmation",
                branches,
                (0, 0),
                _warm_start(zero),
                solver["confirmation_time_limit_seconds"],
                solver["relative_gap_tolerance"],
                solver["confirmation_threads_per_worker"],
            ),
            (
                "far_confirmation",
                branches,
                far_tap,
                _warm_start(far),
                solver["confirmation_time_limit_seconds"],
                solver["relative_gap_tolerance"],
                solver["confirmation_threads_per_worker"],
            ),
        ), workers=solver["confirmation_workers"])

    if far is None or inward is None:
        comparison = {
            "zero": zero,
            "far": far,
            "inward": inward,
            "gate_pass": False,
            "failure_reason": "zero_screen_did_not_release_candidate_calls",
        }
    else:
        comparison = _comparison(
            (
                zero,
                *(
                    row
                    for row in confirmations
                    if row["profile_name"] == "zero_confirmation"
                ),
            ),
            (
                far,
                *(
                    row
                    for row in confirmations
                    if row["profile_name"] == "far_confirmation"
                ),
            ),
            inward,
            network,
            registration,
        )
    status = (
        "GO_ORDER2_ROOT_PREREGISTRATION"
        if comparison["gate_pass"]
        else "NO_GO_PARTIAL_NOT_CLOSURE"
    )
    rows = (zero, *candidates, *confirmations)
    payload = {
        "schema_version": "case57_api_pst2_13tap_physical_ac_screen_v1",
        "status": status,
        "scientific_scope": (
            "TRAINING_PHYSICAL_AC_UPPER_BOUND_ONLY_NOT_CERTIFIED_CLOSURE"
        ),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "dc_design_evidence": dc_evidence,
        "zero_row": zero,
        "candidate_rows": list(candidates),
        "confirmation_rows": list(confirmations),
        "comparison": comparison,
        "released_factor_only_root_placement": (
            registration["pst"]["branch_indices"]
            if comparison["gate_pass"]
            else None
        ),
        "original_ac_call_count": len(rows),
        "worker_failure_count": sum(
            row["solver_status"] == "WORKER_FAILURE" for row in rows
        ),
        "cartesian_tap_vectors_evaluated": 0,
        "strict_root_call_count": 0,
        "master_call_count": 0,
        "runtime_seconds": time.perf_counter() - started,
        "next_action": (
            "Freeze unchanged case identity and placement into the registered "
            "Clarabel order-two root. The root and M, not this AC screen, "
            "must certify the final two-percent interval."
            if comparison["gate_pass"]
            else "Freeze this reduced case57 API attempt; do not run root or M."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": status,
        "original_ac_call_count": len(rows),
        "worker_failure_count": payload["worker_failure_count"],
        "gate_pass": comparison["gate_pass"],
        "runtime_seconds": payload["runtime_seconds"],
        "output": str(OUTPUT),
    }, indent=2))
    return 0 if comparison["gate_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
