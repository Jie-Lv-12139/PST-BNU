#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case57_13tap_continuation_training_v2 import (
    _mechanism,
    _row,
    _warm_start,
)
from pst_decomp.case14_congestion_protocol import build_structured_pressure_profiles
from pst_decomp.matpower_acopf import MatpowerACOPFSolveOptions, solve_fixed_tap_acopf
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


ROOT = REPOSITORY_ROOT
PREREGISTRATION = ROOT / "experiments/case57_api_pst4_13tap_moderate_migration_preregistration.json"
AMENDMENT = ROOT / "experiments/case57_api_pst4_13tap_moderate_migration_execution_amendment.json"
OUTPUT = ROOT / "results/experiments/case57_api_pst4_13tap_moderate_migration_training_v1.json"
TAPS = tuple(range(-6, 7))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_protocol() -> tuple[dict[str, object], str, str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    registration_sha = hashlib.sha256(raw).hexdigest()
    if registration["status"] != "FROZEN_BEFORE_TRAINING_AC_SCREEN":
        raise ValueError("case57 API migration protocol is not frozen")
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_TRAINING_AC_EXECUTION":
        raise ValueError("case57 API migration amendment is not frozen")
    if amendment["preregistration_sha256"] != registration_sha:
        raise ValueError("case57 API migration preregistration drifted")
    if amendment["runner_sha256"] != _sha256(Path(__file__)):
        raise ValueError("case57 API migration runner drifted")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"case57 API migration source drifted: {source['path']}")
    return registration, registration_sha, hashlib.sha256(amendment_raw).hexdigest()


def _study(branches: tuple[int, ...]) -> MatpowerPSTCase:
    network = load_pglib_case(ROOT / "data/pglib/v23.07/pglib_opf_case57_ieee__api.m")
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(PSTDevice(branch, TAPS, 2.5) for branch in branches),
    )
    if study.tap_vector_count != 28561 or study.selector_layout.width != 52:
        raise ValueError("case57 API migration tap domain drifted")
    if study.tap_cost((0, 0, 0, 0)) != 0.0:
        raise ValueError("case57 API migration requires zero direct tap cost")
    return study


def _profiles(registration: dict[str, object], network) -> tuple[dict[str, object], ...]:
    rows = []
    for spec in registration["pressure_ladder"]:
        profile = build_structured_pressure_profiles(
            network,
            load_scales=(float(spec["load_scale"]),),
            redistribution_amplitudes=(float(spec["redistribution_amplitude"]),),
            target_bus_sets=(tuple(spec["target_bus_set"]),),
        )[0]
        if profile.factor_sha256 != spec["factor_sha256"]:
            raise ValueError(f"case57 API migration factor drifted: {spec['profile_id']}")
        rows.append({
            **spec,
            "bus_load_multipliers": list(profile.bus_load_multipliers),
        })
    return tuple(rows)


def _solve(profile_id, factors, branches, tap, warm, time_limit, threads):
    started = time.perf_counter()
    try:
        study = apply_bus_load_multipliers(_study(tuple(branches)), factors)
        result = solve_fixed_tap_acopf(
            study,
            tuple(tap),
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=0.10,
            solve_options=MatpowerACOPFSolveOptions(feasibility_focus=True, threads=int(threads)),
            warm_start=warm,
        )
        return _row(profile_id, branches, tap, result)
    except Exception as exc:  # pragma: no cover - solver/process boundary
        return {
            "profile_name": profile_id,
            "pst_branch_indices": list(branches),
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": time.perf_counter() - started,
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


def _solve_task(task):
    return _solve(*task)


def _parallel(tasks, workers: int):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_task, ordered))


def _physical(row) -> bool:
    return (
        row is not None
        and row["physical_status"] == "PASS"
        and row["objective"] is not None
        and math.isfinite(float(row["objective"]))
        and row.get("worker_error") is None
    )


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case57 API migration result")
    registration, registration_sha, amendment_sha = _load_protocol()
    branches = tuple(registration["pst"]["branch_indices"])
    study = _study(branches)
    profiles = _profiles(registration, study.network)
    solver = registration["solver"]
    taps = registration["registered_taps"]
    zero_tap = tuple(taps["zero"])
    candidate_taps = (
        tuple(taps["physical_interior_reference"]),
        *(tuple(row) for row in taps["far_coordinate_candidates"]),
    )
    started = time.perf_counter()
    zero_rows = []
    previous_zero = None
    for profile in profiles:
        zero = _solve(
            profile["profile_id"],
            profile["bus_load_multipliers"],
            branches,
            zero_tap,
            _warm_start(previous_zero),
            solver["screen_zero_time_limit_seconds"],
            solver["screen_zero_threads"],
        )
        zero_rows.append(zero)
        if _physical(zero):
            previous_zero = zero
    tasks = tuple(
        (
            profile["profile_id"],
            profile["bus_load_multipliers"],
            branches,
            tap,
            _warm_start(zero),
            solver["screen_candidate_time_limit_seconds"],
            solver["screen_candidate_threads_per_worker"],
        )
        for profile, zero in zip(profiles, zero_rows)
        if _physical(zero)
        for tap in candidate_taps
    )
    if len(zero_rows) + len(tasks) > int(taps["maximum_original_ac_calls"]):
        raise ValueError("case57 API migration call budget drifted")
    candidate_rows = _parallel(tasks, int(solver["screen_candidate_workers"]))
    by_profile: dict[str, list[dict[str, object]]] = {}
    for row in candidate_rows:
        by_profile.setdefault(str(row["profile_name"]), []).append(row)
    gate = registration["go_gate"]
    comparisons = []
    for profile, zero in zip(profiles, zero_rows):
        rows = tuple(by_profile.get(profile["profile_id"], ()))
        far_rows = tuple(
            row for row in rows
            if max(abs(int(value)) for value in row["tap_vector"]) >= int(taps["far_tap_minimum_index"])
            and _physical(row)
        )
        candidate = min(far_rows, key=lambda row: float(row["objective"]), default=None)
        apparent = (
            None if not _physical(zero) or candidate is None
            else (float(zero["objective"]) - float(candidate["objective"])) / abs(float(zero["objective"]))
        )
        conservative = (
            None if not _physical(zero) or candidate is None or zero["lower_bound"] is None
            else (float(zero["lower_bound"]) - float(candidate["objective"])) / abs(float(zero["objective"]))
        )
        mechanism = None if candidate is None or not _physical(zero) else _mechanism(zero, candidate, study.network)
        worker_failures = sum(row.get("worker_error") is not None for row in rows)
        checks = {
            "zero_physical": _physical(zero),
            "far_candidate_physical": candidate is not None,
            "material_apparent_value": apparent is not None and apparent >= float(gate["minimum_apparent_relative_improvement"]),
            "candidate_gap_within_screen_limit": candidate is not None and candidate["relative_gap"] is not None and float(candidate["relative_gap"]) <= float(gate["maximum_candidate_relative_gap"]),
            "far_and_multi_active": candidate is not None and max(abs(int(value)) for value in candidate["tap_vector"]) >= int(taps["far_tap_minimum_index"]) and sum(int(value != 0) for value in candidate["tap_vector"]) >= int(taps["minimum_nonzero_tap_count"]),
            "congestion_transfer_mechanism": mechanism is not None and mechanism["positive_cheap_bus1_bus8_increase_mw"] >= float(gate["minimum_positive_cheap_generation_increase_mw"]) and mechanism["expensive_bus12_decrease_mw"] >= float(gate["minimum_expensive_bus12_generation_decrease_mw"]) and mechanism["maximum_top_branch_flow_change_mva"] >= float(gate["minimum_top_loaded_branch_flow_change_mva"]),
            "worker_failures_zero": worker_failures <= int(gate["maximum_worker_failures"]),
            "zero_direct_tap_cost": study.tap_cost(zero_tap) == 0.0,
            "cartesian_domain_not_materialized": True,
        }
        comparisons.append({
            "profile": profile,
            "zero": zero,
            "candidate_rows": list(rows),
            "best_far_candidate": candidate,
            "apparent_relative_improvement": apparent,
            "conservative_relative_advantage_diagnostic": conservative,
            "mechanism": mechanism,
            "worker_failure_count": worker_failures,
            "checks": checks,
            "gate_pass": all(checks.values()),
        })
    ordered = sorted(comparisons, key=lambda row: (
        not row["gate_pass"],
        float(row["profile"]["redistribution_amplitude"]),
        -float(row["apparent_relative_improvement"]) if row["apparent_relative_improvement"] is not None else math.inf,
        float(row["best_far_candidate"]["relative_gap"]) if row["best_far_candidate"] is not None and row["best_far_candidate"]["relative_gap"] is not None else math.inf,
        tuple(row["best_far_candidate"]["tap_vector"]) if row["best_far_candidate"] is not None else (),
    ))
    selected = next((row for row in ordered if row["gate_pass"]), None)
    result = {
        "schema_version": "case57_api_pst4_13tap_moderate_migration_training_v1",
        "status": "TRAINING_ONLY_NOT_FORMAL_CLOSURE",
        "screen_result": "GO_STRICT_ROOT" if selected is not None else "NO_GO",
        "claim_scope": registration["claim_scope"],
        "network": registration["network"],
        "pst": registration["pst"],
        "comparisons": comparisons,
        "selection_order": [row["profile"]["profile_id"] for row in ordered],
        "selected_candidate": selected,
        "information_firewall": registration["information_firewall"],
        "original_ac_call_count": len(zero_rows) + len(tasks),
        "cartesian_tap_vectors_evaluated": 0,
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment_path": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "selected_profile": None if selected is None else selected["profile"]["profile_id"],
        "selected_tap": None if selected is None else selected["best_far_candidate"]["tap_vector"],
        "records": [{
            "profile": row["profile"]["profile_id"],
            "best_tap": None if row["best_far_candidate"] is None else row["best_far_candidate"]["tap_vector"],
            "apparent_improvement": row["apparent_relative_improvement"],
            "conservative_advantage": row["conservative_relative_advantage_diagnostic"],
            "gate_pass": row["gate_pass"],
            "failed_checks": [name for name, passed in row["checks"].items() if not passed],
        } for row in comparisons],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
