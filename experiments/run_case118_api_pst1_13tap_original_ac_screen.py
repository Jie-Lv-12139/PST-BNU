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
    / "case118_api_pst1_13tap_original_ac_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_api_pst1_13tap_original_ac_screen_v1.json"
)
CASE_PATH = ROOT / "data/pglib/v23.07/pglib_opf_case118_ieee__api.m"
ZERO_REFERENCE = (
    ROOT
    / "results"
    / "experiments"
    / "case118_api_pst2_13tap_original_ac_screen_v1.json"
)
TAPS = tuple(range(-6, 7))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORIGINAL_AC_SCREEN":
        raise ValueError("case118 API one-PST AC screen is not frozen")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case118 API one-PST frozen source drifted: {path}")
    return registration, hashlib.sha256(raw).hexdigest()


def _study(branch: int) -> MatpowerPSTCase:
    study = MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(PSTDevice(int(branch), TAPS, 2.5),),
    )
    if study.tap_vector_count != 13:
        raise ValueError("case118 API screen requires one PST by 13 positions")
    if study.tap_cost((0,)) != 0.0:
        raise ValueError("case118 API screen requires zero direct tap cost")
    return study


def _verify_dc_design(
    registration: dict[str, object],
    network,
) -> dict[str, object]:
    factors = tuple(1.0 for _ in network.buses)
    branch = int(registration["pst"]["branch_index"])
    far_tap = int(registration["pst"]["far_tap"])
    inward_tap = int(registration["pst"]["inward_tap"])
    zero = solve_dc_opf(network, factors)
    all_cycle = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={
            index: (-15.0, 15.0)
            for index in cycle_branch_indices(network)
        },
    )
    far = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={
            branch: (2.5 * far_tap, 2.5 * far_tap),
        },
    )
    inward = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={
            branch: (2.5 * inward_tap, 2.5 * inward_tap),
        },
    )
    if any(
        row.status != "OPTIMAL"
        for row in (zero, all_cycle, far, inward)
    ):
        raise ValueError("case118 API one-PST DC evidence is not optimal")

    def improvement(row) -> float:
        return (
            float(zero.objective) - float(row.objective)
        ) / abs(float(zero.objective))

    observed = {
        "zero_dc_objective": zero.objective,
        "zero_dc_maximum_loading_ratio": zero.maximum_loading_ratio,
        "all_cycle_dc_objective": all_cycle.objective,
        "all_cycle_relative_improvement": improvement(all_cycle),
        "far_dc_objective": far.objective,
        "far_relative_improvement": improvement(far),
        "far_dc_maximum_loading_ratio": far.maximum_loading_ratio,
        "inward_dc_objective": inward.objective,
        "inward_relative_improvement": improvement(inward),
        "inward_dc_maximum_loading_ratio": inward.maximum_loading_ratio,
    }
    for key, value in observed.items():
        expected = float(registration["dc_design_evidence"][key])
        if abs(float(value) - expected) > 1e-9:
            raise ValueError(f"case118 API one-PST DC evidence drifted: {key}")
    return observed


def _load_zero_reference(registration: dict[str, object]) -> dict[str, object]:
    payload = json.loads(ZERO_REFERENCE.read_text(encoding="utf-8"))
    row = dict(payload["zero_row"])
    if (
        row["physical_status"] != "PASS"
        or row["tap_vector"] != [0, 0]
        or row["pst_branch_indices"] != [36, 50]
        or row["objective"] is None
    ):
        raise ValueError("case118 API zero-reference physical state drifted")
    row["profile_name"] = "zero_reference"
    row["pst_branch_indices"] = [registration["pst"]["branch_index"]]
    row["tap_vector"] = [0]
    row["reference_provenance"] = {
        "path": str(ZERO_REFERENCE.relative_to(ROOT)),
        "sha256": _sha256(ZERO_REFERENCE),
        "same_network_zero_phase_equivalence": True,
        "role": "physical incumbent and warm start only",
    }
    return row


def _solve(
    label: str,
    branch: int,
    tap: int,
    warm,
    time_limit: float,
    gap_tolerance: float,
    threads: int,
) -> dict[str, object]:
    try:
        result = solve_fixed_tap_acopf(
            _study(branch),
            (tap,),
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
            "pst_branch_indices": [branch],
            "tap_vector": [tap],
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
    return _row(label, (branch,), (tap,), result)


def _solve_task(task):
    return _solve(*task)


def _parallel(tasks, *, workers: int):
    ordered = tuple(tasks)
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_task, ordered))


def _loading_ratio(row, network) -> float | None:
    if not row["branch_from_mva"]:
        return None
    return max(
        magnitude / branch.rate_a_mva
        for magnitude, branch in zip(_branch_magnitudes(row), network.branches)
        if branch.rate_a_mva > 0.0
    )


def _mechanism(zero, far, network) -> dict[str, object]:
    bus12_indices = tuple(
        index
        for index, generator in enumerate(network.generators)
        if generator.bus_id == 12
    )
    if len(bus12_indices) != 1:
        raise ValueError("case118 API requires one bus-12 generator")
    expensive_index = bus12_indices[0]
    generation_changes = tuple(
        float(candidate) - float(baseline)
        for baseline, candidate in zip(zero["pg_mw"], far["pg_mw"])
    )
    zero_flows = _branch_magnitudes(zero)
    far_flows = _branch_magnitudes(far)
    loading = tuple(
        flow / branch.rate_a_mva
        for flow, branch in zip(zero_flows, network.branches)
        if branch.rate_a_mva > 0.0
    )
    rated_indices = tuple(
        index
        for index, branch in enumerate(network.branches)
        if branch.rate_a_mva > 0.0
    )
    top = tuple(
        index
        for _, index in sorted(
            zip(loading, rated_indices),
            key=lambda pair: (-pair[0], pair[1]),
        )[:10]
    )
    flow_changes = tuple(far_flows[index] - zero_flows[index] for index in top)
    return {
        "bus12_generator_index": expensive_index,
        "generation_changes_mw": list(generation_changes),
        "expensive_bus12_generation_decrease_mw": max(
            0.0,
            -generation_changes[expensive_index],
        ),
        "replacement_generation_increase_mw": sum(
            max(0.0, change)
            for index, change in enumerate(generation_changes)
            if index != expensive_index
        ),
        "top_loaded_branch_indices": list(top),
        "top_loaded_branch_flow_changes_mva": list(flow_changes),
        "maximum_top_branch_flow_change_mva": max(
            (abs(value) for value in flow_changes),
            default=0.0,
        ),
    }


def _comparison(
    zero,
    far,
    inward,
    network,
    registration: dict[str, object],
) -> dict[str, object]:
    gates = registration["go_gate"]
    if (
        zero["physical_status"] != "PASS"
        or far["physical_status"] != "PASS"
        or inward["physical_status"] != "PASS"
    ):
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
    zero_loading = _loading_ratio(zero, network)
    far_loading = _loading_ratio(far, network)
    mechanism = _mechanism(zero, far, network)
    gate_pass = (
        apparent >= float(gates["minimum_apparent_relative_improvement"])
        and zero_loading is not None
        and zero_loading >= float(gates["minimum_zero_loading_ratio"])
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
        "zero": zero,
        "far": far,
        "inward": inward,
        "apparent_relative_improvement": apparent,
        "benefit_certification_deferred_to_kocuk_luo": True,
        "zero_maximum_loading_ratio": zero_loading,
        "far_maximum_loading_ratio": far_loading,
        "mechanism": mechanism,
        "gate_pass": gate_pass,
        "failure_reason": None if gate_pass else "one_or_more_go_gates_failed",
    }


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(
            f"refusing to overwrite case118 API one-PST AC result: {OUTPUT}"
        )
    network = load_pglib_case(CASE_PATH)
    if network.source_sha256 != registration["network"]["source_sha256"]:
        raise ValueError("case118 API one-PST network identity drifted")
    dc_evidence = _verify_dc_design(registration, network)
    zero = _load_zero_reference(registration)
    solver = registration["solver"]
    branch = int(registration["pst"]["branch_index"])
    started = time.perf_counter()
    far, inward = _parallel(
        (
            (
                "far",
                branch,
                int(registration["pst"]["far_tap"]),
                _warm_start(zero),
                solver["time_limit_seconds"],
                solver["relative_gap_tolerance"],
                solver["threads_per_worker"],
            ),
            (
                "inward",
                branch,
                int(registration["pst"]["inward_tap"]),
                _warm_start(zero),
                solver["time_limit_seconds"],
                solver["relative_gap_tolerance"],
                solver["threads_per_worker"],
            ),
        ),
        workers=int(solver["parallel_workers"]),
    )
    comparison = _comparison(zero, far, inward, network, registration)
    worker_failures = sum(
        row["solver_status"] == "WORKER_FAILURE" for row in (far, inward)
    )
    gate_pass = comparison["gate_pass"] and worker_failures == 0
    status = (
        "GO_ORDER1_ROOT_PREREGISTRATION"
        if gate_pass
        else "NO_GO_PARTIAL_NOT_CLOSURE"
    )
    payload = {
        "schema_version": "case118_api_pst1_13tap_original_ac_screen_v1",
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_ORIGINAL_AC_PHYSICAL_UPPER_BOUND_NOT_TRUTH_"
            "NOT_KOCUK_LUO_CLOSURE"
        ),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "dc_design_evidence": dc_evidence,
        "zero_reference_row": zero,
        "candidate_rows": [far, inward],
        "comparison": comparison,
        "released_factor_only_root_placement": [branch] if gate_pass else None,
        "reused_zero_reference_call_count": 1,
        "original_ac_call_count": 2,
        "worker_failure_count": worker_failures,
        "cartesian_tap_vectors_evaluated": 0,
        "strict_root_call_count": 0,
        "master_call_count": 0,
        "runtime_seconds": time.perf_counter() - started,
        "next_action": (
            "Freeze only the official case identity and branch 36 into a "
            "separate unchanged-Clarabel order-one root. Do not copy the "
            "screened tap, objective, bound, or AC state."
            if gate_pass
            else "Freeze this one-PST case118 API attempt; do not run a "
            "strict root, M, B2, or finalizer."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": status,
        "gate_pass": gate_pass,
        "original_ac_call_count": payload["original_ac_call_count"],
        "worker_failure_count": worker_failures,
        "runtime_seconds": payload["runtime_seconds"],
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2, sort_keys=True))
    return 0 if gate_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
