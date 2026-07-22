#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    build_structured_pressure_profiles,
    non_load_case_fingerprint,
)
from pst_decomp.matpower_acopf import (
    MatpowerACOPFResult,
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = ROOT / "data/pglib/v23.07/pglib_opf_case57_ieee.m"
REGISTRATION = (
    ROOT / "experiments/case57_13tap_continuation_training_v2_preregistration.json"
)
V1_RESULT = (
    ROOT / "results/experiments/case57_pst2_13tap_congestion_training_v1.json"
)
OUTPUT = (
    ROOT / "results/experiments/case57_pst2_13tap_continuation_training_v2.json"
)
TAPS = tuple(range(-6, 7))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case57 V2 registration is not frozen")
    checks = (
        (CASE_PATH, registration["network"]["source_sha256"]),
        (V1_RESULT, registration["v1_provenance"]["result_sha256"]),
        (Path(__file__), registration["runner"]["sha256"]),
    )
    for path, expected in checks:
        if _sha256(path) != expected:
            raise ValueError(f"case57 V2 frozen input hash drifted: {path}")
    return registration, hashlib.sha256(raw).hexdigest()


def _study(branches) -> MatpowerPSTCase:
    network = load_pglib_case(CASE_PATH)
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(PSTDevice(int(branch), TAPS, 2.5) for branch in branches),
    )
    if study.tap_vector_count != 169 or study.tap_cost((0, 0)) != 0.0:
        raise ValueError("case57 V2 PST domain drifted")
    return study


def _warm_start(row) -> MatpowerACOPFWarmStart | None:
    if row is None or row["physical_status"] != "PASS":
        return None
    return MatpowerACOPFWarmStart(
        pg_mw=tuple(row["pg_mw"]),
        qg_mvar=tuple(row["qg_mvar"]),
        vm=tuple(row["vm"]),
        va_deg=tuple(row["va_deg"]),
    )


def _finite_or_none(value) -> float | None:
    number = float(value)
    return number if math.isfinite(number) else None


def _row(profile_name, branches, tap, result: MatpowerACOPFResult):
    objective = _finite_or_none(result.objective)
    balance = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical = (
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= 1e-6
        and violation <= 1e-6
    )
    return {
        "profile_name": profile_name,
        "pst_branch_indices": list(branches),
        "tap_vector": list(tap),
        "solver_status": result.status,
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "physical_status": "PASS" if physical else "PARTIAL",
        "pg_mw": list(result.pg_mw),
        "qg_mvar": list(result.qg_mvar),
        "vm": list(result.vm),
        "va_deg": list(result.va_deg),
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
        "worker_error": None,
    }


def _solve(profile_name, factors, branches, tap, warm, time_limit, threads):
    study = apply_bus_load_multipliers(_study(branches), factors)
    try:
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=0.01,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(threads),
            ),
            warm_start=warm,
        )
    except Exception as exc:  # pragma: no cover - solver/process boundary
        return {
            "profile_name": profile_name,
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
    return _row(profile_name, branches, tap, result)


def _solve_task(task):
    return _solve(*task, threads=1)


def _parallel(tasks, workers):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(workers, len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_task, ordered))


def _best_physical(rows):
    feasible = tuple(
        row for row in rows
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
    bus1_change = candidate["pg_mw"][0] - zero["pg_mw"][0]
    bus8_change = candidate["pg_mw"][4] - zero["pg_mw"][4]
    bus12_change = candidate["pg_mw"][6] - zero["pg_mw"][6]
    return {
        "bus1_generation_change_mw": bus1_change,
        "bus8_generation_change_mw": bus8_change,
        "bus12_generation_change_mw": bus12_change,
        "positive_cheap_bus1_bus8_increase_mw": (
            max(0.0, bus1_change) + max(0.0, bus8_change)
        ),
        "expensive_bus12_decrease_mw": max(0.0, -bus12_change),
        "zero_maximum_branch_loading_ratio": max(ratios),
        "zero_top_loaded_branch_indices": list(top),
        "top_loaded_branch_flow_changes_mva": list(changes),
        "maximum_top_branch_flow_change_mva": max(abs(value) for value in changes),
    }


def _render(record):
    candidate = record["confirmed_candidate"]
    return "\n".join((
        "# Case57 Two-PST 13-Position Continuation Training V2",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Profile: `{candidate['profile_name'] if candidate else None}`",
        f"Tap: `{candidate['tap_vector'] if candidate else None}`",
        f"Confirmed improvement: `{record['confirmed_relative_improvement']}`",
        "",
        "V2 is a training-only continuation and matched warm-start screen. It",
        "does not authorize formal M unless every frozen GO gate passes.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case57 V2 training result")
    registration, registration_sha = _load_registration()
    config = registration["training_screen"]
    branches = tuple(config["pst_branch_indices"])
    network = load_pglib_case(CASE_PATH)
    profiles = build_structured_pressure_profiles(
        network,
        load_scales=(float(config["load_scale"]),),
        redistribution_amplitudes=tuple(config["redistribution_amplitudes"]),
        target_bus_sets=(tuple(config["target_bus_set"]),),
    )
    started = time.perf_counter()
    zero_rows = []
    previous_zero = None
    for index, profile in enumerate(profiles):
        row = _solve(
            profile.name,
            profile.bus_load_multipliers,
            branches,
            (0, 0),
            _warm_start(previous_zero),
            (
                config["first_zero_time_limit_seconds"]
                if index == 0
                else config["continuation_zero_time_limit_seconds"]
            ),
            int(config["confirmation_threads"]),
        )
        zero_rows.append(row)
        if row["physical_status"] == "PASS":
            previous_zero = row

    scans = []
    for profile, zero in zip(profiles, zero_rows):
        if zero["physical_status"] != "PASS":
            scans.append({
                "profile_name": profile.name,
                "zero_row": zero,
                "first_pst_rows": [],
                "second_pst_rows": [],
                "best_far_row": None,
            })
            continue
        zero_warm = _warm_start(zero)
        first_tasks = tuple(
            (
                profile.name,
                profile.bus_load_multipliers,
                branches,
                (int(tap), 0),
                zero_warm,
                config["candidate_time_limit_seconds"],
            )
            for tap in config["first_pst_far_taps"]
        )
        first_rows = _parallel(first_tasks, int(config["workers"]))
        first_best = _best_physical(first_rows)
        second_rows = ()
        if first_best is not None:
            first_tap = int(first_best["tap_vector"][0])
            second_tasks = tuple(
                (
                    profile.name,
                    profile.bus_load_multipliers,
                    branches,
                    (first_tap, int(tap)),
                    _warm_start(first_best),
                    config["candidate_time_limit_seconds"],
                )
                for tap in TAPS
            )
            second_rows = _parallel(second_tasks, int(config["workers"]))
        best_far = _best_physical((*first_rows, *second_rows))
        scans.append({
            "profile_name": profile.name,
            "zero_row": zero,
            "first_pst_rows": list(first_rows),
            "second_pst_rows": list(second_rows),
            "best_far_row": best_far,
        })

    apparent = []
    for scan in scans:
        zero = scan["zero_row"]
        candidate = scan["best_far_row"]
        if candidate is None or zero["physical_status"] != "PASS":
            continue
        improvement = zero["objective"] - candidate["objective"]
        apparent.append({
            "profile_name": scan["profile_name"],
            "zero_row": zero,
            "candidate_row": candidate,
            "absolute_improvement": improvement,
            "relative_improvement": improvement / abs(zero["objective"]),
        })
    selected = max(
        apparent,
        key=lambda row: (row["relative_improvement"], row["profile_name"]),
        default=None,
    )
    zero_confirmation = None
    candidate_confirmation = None
    best_zero = None
    best_candidate = None
    confirmed_relative = None
    mechanism = None
    if selected is not None:
        profile = next(
            item for item in profiles if item.name == selected["profile_name"]
        )
        zero_confirmation = _solve(
            profile.name,
            profile.bus_load_multipliers,
            branches,
            (0, 0),
            _warm_start(selected["candidate_row"]),
            config["matched_confirmation_time_limit_seconds"],
            int(config["confirmation_threads"]),
        )
        candidate_confirmation = _solve(
            profile.name,
            profile.bus_load_multipliers,
            branches,
            tuple(selected["candidate_row"]["tap_vector"]),
            _warm_start(selected["zero_row"]),
            config["matched_confirmation_time_limit_seconds"],
            int(config["confirmation_threads"]),
        )
        best_zero = _best_physical((selected["zero_row"], zero_confirmation))
        best_candidate = _best_physical((
            selected["candidate_row"],
            candidate_confirmation,
        ))
        if best_zero is not None and best_candidate is not None:
            confirmed_relative = (
                best_zero["objective"] - best_candidate["objective"]
            ) / abs(best_zero["objective"])
            mechanism = _mechanism(best_zero, best_candidate, network)

    gates = registration["go_gate"]
    worker_failures = sum(
        row["worker_error"] is not None
        for row in (
            *zero_rows,
            *(row for scan in scans for row in scan["first_pst_rows"]),
            *(row for scan in scans for row in scan["second_pst_rows"]),
            *((zero_confirmation,) if zero_confirmation is not None else ()),
            *((candidate_confirmation,) if candidate_confirmation is not None else ()),
        )
    )
    go = (
        best_zero is not None
        and best_candidate is not None
        and confirmed_relative is not None
        and confirmed_relative >= float(gates["minimum_relative_improvement"])
        and max(abs(value) for value in best_candidate["tap_vector"])
        >= int(gates["far_tap_minimum_index"])
        and mechanism["positive_cheap_bus1_bus8_increase_mw"]
        >= float(gates["minimum_positive_cheap_generation_increase_mw"])
        and mechanism["expensive_bus12_decrease_mw"]
        >= float(gates["minimum_expensive_generation_decrease_mw"])
        and mechanism["maximum_top_branch_flow_change_mva"]
        >= float(gates["minimum_top_branch_flow_change_mva"])
        and worker_failures == int(gates["worker_failures"])
    )
    record = {
        "schema_version": "case57_pst2_13tap_continuation_training_v2",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if go else "NO_GO",
        "claim_scope": "MATCHED_WARM_START_ORIGINAL_AC_TRAINING_NOT_FORMAL_TRUTH",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "v1_result_sha256": _sha256(V1_RESULT),
        "network": {
            "name": network.name,
            "dataset_version": network.dataset_version,
            "source_sha256": network.source_sha256,
            "non_load_case_fingerprint": non_load_case_fingerprint(network),
        },
        "pst_branch_indices": list(branches),
        "tap_values": list(TAPS),
        "tap_step_degrees": 2.5,
        "direct_tap_cost": 0.0,
        "profile_records": [profile.to_record() for profile in profiles],
        "continuation_zero_rows": zero_rows,
        "tap_scans": scans,
        "apparent_comparisons": apparent,
        "selected_apparent_comparison": selected,
        "matched_zero_confirmation": zero_confirmation,
        "matched_candidate_confirmation": candidate_confirmation,
        "confirmed_zero": best_zero,
        "confirmed_candidate": best_candidate,
        "confirmed_relative_improvement": confirmed_relative,
        "confirmed_mechanism": mechanism,
        "worker_failure_count": worker_failures,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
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
        "selected_profile": None if best_candidate is None else best_candidate["profile_name"],
        "selected_tap": None if best_candidate is None else best_candidate["tap_vector"],
        "confirmed_relative_improvement": confirmed_relative,
        "worker_failure_count": worker_failures,
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if go else 2


if __name__ == "__main__":
    raise SystemExit(main())
