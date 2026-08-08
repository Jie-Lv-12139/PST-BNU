#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

from case14_dc_congestion_support import solve_dc_opf
from run_case118_api_pst4_13tap_active_load_homotopy import _study
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_solver_aligned_pressure_screen_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_solver_aligned_pressure_screen_v1.json"
)
TAPS = tuple(range(-6, 7))
STEP_DEGREES = 2.5


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_PRESSURE_SCREEN":
        raise ValueError("case118 solver-aligned pressure screen is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 pressure source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 pressure runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _pressure_factors(registration, network, tau: float) -> tuple[float, ...]:
    pressure = registration["pressure_ray"]
    scale = float(pressure["uniform_load_scale"])
    receivers = frozenset(int(value) for value in pressure["receiver_bus_ids"])
    donors = frozenset(int(value) for value in pressure["donor_bus_ids"])
    receiver_load = sum(
        bus.pd_mw for bus in network.buses if bus.bus_id in receivers
    )
    donor_load = sum(
        bus.pd_mw for bus in network.buses if bus.bus_id in donors
    )
    shifted_mw = scale * donor_load * float(tau)
    receiver_factor = scale + shifted_mw / receiver_load
    donor_factor = scale * (1.0 - float(tau))
    return tuple(
        receiver_factor
        if bus.bus_id in receivers
        else donor_factor
        if bus.bus_id in donors
        else scale
        for bus in network.buses
    )


def _pressure_study(registration, tau: float):
    case = registration["case"]
    base = _study(
        float(case["alpha"]),
        tuple(int(value) for value in case["pst_branch_indices"]),
    )
    factors = _pressure_factors(registration, base.network, tau)
    return apply_bus_load_multipliers(base, factors), factors


def _nearest_tap(phase_degrees: float) -> int:
    return min(
        TAPS,
        key=lambda tap: (
            abs(STEP_DEGREES * tap - phase_degrees),
            abs(tap),
            tap,
        ),
    )


def _dc_row(registration, tau: float):
    study, factors = _pressure_study(registration, tau)
    network = study.network
    branches = tuple(
        int(value) for value in registration["case"]["pst_branch_indices"]
    )
    unit = (1.0,) * len(network.buses)
    zero = solve_dc_opf(network, unit)
    continuous = solve_dc_opf(
        network,
        unit,
        phase_bounds_deg={branch: (-15.0, 15.0) for branch in branches},
    )
    phase = dict(continuous.pst_shift_deg)
    tap = tuple(_nearest_tap(float(phase[branch])) for branch in branches)
    discrete = solve_dc_opf(
        network,
        unit,
        phase_bounds_deg={
            branch: (STEP_DEGREES * value, STEP_DEGREES * value)
            for branch, value in zip(branches, tap)
        },
    )
    return {
        "tau": float(tau),
        "bus_load_multipliers": list(factors),
        "total_active_load_mw": sum(bus.pd_mw for bus in network.buses),
        "total_reactive_load_mvar": sum(bus.qd_mvar for bus in network.buses),
        "minimum_multiplier": min(factors),
        "maximum_multiplier": max(factors),
        "zero_status": zero.status,
        "zero_objective": float(zero.objective),
        "continuous_status": continuous.status,
        "continuous_objective": float(continuous.objective),
        "continuous_phase_shifts_deg": [
            float(phase[branch]) for branch in branches
        ],
        "rounded_tap_vector": list(tap),
        "discrete_status": discrete.status,
        "discrete_objective": float(discrete.objective),
        "discrete_improvement_fraction": (
            float(zero.objective) - float(discrete.objective)
        ) / abs(float(zero.objective)),
    }


def _physical(result, tolerance: float) -> bool:
    return bool(
        result.status in {
            "OPTIMAL",
            "TIME_LIMIT_WITH_SOLUTION",
            "SUBOPTIMAL_WITH_SOLUTION",
        }
        and math.isfinite(result.objective)
        and result.max_power_balance_residual_mva <= tolerance
        and result.max_limit_violation <= tolerance
    )


def _solve_profile(task):
    registration, tau, tap = task
    solver = registration["original_ac"]
    study, _factors = _pressure_study(registration, float(tau))
    zero_tap = tuple(0 for _ in study.pst_devices)
    try:
        zero = solve_fixed_tap_acopf(
            study,
            zero_tap,
            time_limit_seconds=float(solver["zero_wall_seconds"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["threads_per_profile"]),
            ),
        )
        warm = MatpowerACOPFWarmStart(
            pg_mw=zero.pg_mw,
            qg_mvar=zero.qg_mvar,
            vm=zero.vm,
            va_deg=zero.va_deg,
        )
        candidate = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(solver["candidate_wall_seconds"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["threads_per_profile"]),
            ),
            warm_start=warm,
        )
        return {
            "tau": float(tau),
            "tap_vector": list(tap),
            "zero": asdict(zero),
            "candidate": asdict(candidate),
            "worker_error": None,
        }
    except Exception as exc:  # pragma: no cover - process boundary
        return {
            "tau": float(tau),
            "tap_vector": list(tap),
            "zero": None,
            "candidate": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 pressure screen")
    registration, registration_sha = _load_registration()
    taus = tuple(float(value) for value in registration["pressure_ray"]["tau_grid"])
    started = time.perf_counter()
    dc_rows = tuple(_dc_row(registration, tau) for tau in taus)
    tasks = tuple(
        (registration, row["tau"], tuple(row["rounded_tap_vector"]))
        for row in dc_rows
        if row["zero_status"] == "OPTIMAL"
        and row["continuous_status"] == "OPTIMAL"
        and row["discrete_status"] == "OPTIMAL"
    )
    with ProcessPoolExecutor(
        max_workers=min(
            int(registration["original_ac"]["profile_workers"]),
            len(tasks),
        ),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        ac_rows = tuple(executor.map(_solve_profile, tasks))

    tolerance = float(registration["gate"]["physical_tolerance"])
    evaluated = []
    dc_by_tau = {float(row["tau"]): row for row in dc_rows}
    for ac in ac_rows:
        dc = dc_by_tau[float(ac["tau"])]
        zero = ac["zero"]
        candidate = ac["candidate"]
        zero_physical = bool(
            zero is not None
            and zero["status"] in {
                "OPTIMAL",
                "TIME_LIMIT_WITH_SOLUTION",
                "SUBOPTIMAL_WITH_SOLUTION",
            }
            and float(zero["max_power_balance_residual_mva"]) <= tolerance
            and float(zero["max_limit_violation"]) <= tolerance
        )
        candidate_physical = bool(
            candidate is not None
            and candidate["status"] in {
                "OPTIMAL",
                "TIME_LIMIT_WITH_SOLUTION",
                "SUBOPTIMAL_WITH_SOLUTION",
            }
            and float(candidate["max_power_balance_residual_mva"]) <= tolerance
            and float(candidate["max_limit_violation"]) <= tolerance
        )
        improvement = (
            (float(zero["objective"]) - float(candidate["objective"]))
            / abs(float(zero["objective"]))
            if zero_physical and candidate_physical
            else None
        )
        evaluated.append({
            "tau": ac["tau"],
            "bus_load_multipliers": dc["bus_load_multipliers"],
            "total_active_load_mw": dc["total_active_load_mw"],
            "total_reactive_load_mvar": dc["total_reactive_load_mvar"],
            "minimum_multiplier": dc["minimum_multiplier"],
            "maximum_multiplier": dc["maximum_multiplier"],
            "rounded_tap_vector": ac["tap_vector"],
            "dc_improvement_fraction": dc["discrete_improvement_fraction"],
            "zero_original_ac_physical": zero_physical,
            "candidate_original_ac_physical": candidate_physical,
            "original_ac_improvement_fraction": improvement,
            "zero_original_ac_result": zero,
            "candidate_original_ac_result": candidate,
            "worker_error": ac["worker_error"],
        })

    gate = registration["gate"]
    passing = [
        row for row in evaluated
        if row["zero_original_ac_physical"]
        and row["candidate_original_ac_physical"]
        and row["original_ac_improvement_fraction"]
        >= float(gate["minimum_economic_improvement_fraction"])
        and max(abs(value) for value in row["rounded_tap_vector"])
        >= int(gate["minimum_far_tap_index"])
        and sum(value != 0 for value in row["rounded_tap_vector"])
        >= int(gate["minimum_nonzero_pst_count"])
    ]
    passing.sort(key=lambda row: float(row["tau"]))
    selected = passing[0] if passing else None
    reference_active_load = dc_rows[0]["total_active_load_mw"]
    checks = {
        "active_load_preserved_across_ray": all(
            abs(row["total_active_load_mw"] - reference_active_load) <= 1e-8
            for row in dc_rows
        ),
        "worker_failures_zero": all(row["worker_error"] is None for row in evaluated),
        "material_physical_profile_found": selected is not None,
        "selected_multiplier_bounds": bool(
            selected is not None
            and selected["minimum_multiplier"]
            >= float(gate["minimum_allowed_multiplier"])
            and selected["maximum_multiplier"]
            <= float(gate["maximum_allowed_multiplier"])
        ),
        "zero_direct_tap_cost": True,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_solver_aligned_pressure_screen_v1",
        "status": "GO_FACTOR_ONLY_ROOT" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_SCREEN_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "pressure_ray": registration["pressure_ray"],
        "dc_rows": dc_rows,
        "original_ac_rows": evaluated,
        "selected_factor_only_profile": (
            None if selected is None else {
                "tau": selected["tau"],
                "bus_load_multipliers": selected["bus_load_multipliers"],
                "pst_branch_indices": registration["case"]["pst_branch_indices"],
                "tap_domain": list(TAPS),
                "tap_step_degrees": STEP_DEGREES,
                "direct_tap_cost": 0.0,
                "analytical_cartesian_count": 28_561,
                "cartesian_domain_may_be_materialized": False,
            }
        ),
        "checks": checks,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": payload["status"],
        "selected_tau": None if selected is None else selected["tau"],
        "selected_improvement_fraction": (
            None if selected is None else selected["original_ac_improvement_fraction"]
        ),
        "rows": [
            {
                "tau": row["tau"],
                "tap_vector": row["rounded_tap_vector"],
                "zero_physical": row["zero_original_ac_physical"],
                "candidate_physical": row["candidate_original_ac_physical"],
                "dc_improvement_fraction": row["dc_improvement_fraction"],
                "original_ac_improvement_fraction": row["original_ac_improvement_fraction"],
            }
            for row in evaluated
        ],
        "failed_checks": [name for name, value in checks.items() if not value],
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
