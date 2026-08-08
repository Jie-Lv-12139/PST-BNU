#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from case14_dc_congestion_support import solve_dc_opf
from run_case118_api_pst4_13tap_active_load_homotopy import _study
from run_case118_api_pst4_13tap_active_load_root_reachability import (
    _dual_acceptable,
    _rank_taps,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_typical_pst4_13tap_pressure_tightness_atlas_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_typical_pst4_13tap_pressure_tightness_atlas_v1.json"
)
ZERO = (0, 0, 0, 0)
TAPS = tuple(range(-6, 7))
STEP_DEGREES = 2.5


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_json_safe(item) for item in value)
    return value


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ACTIVE_ONLY_ATLAS":
        raise ValueError("case118 active-only atlas is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 active-only source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 active-only atlas runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _active_factors(registration, network, profile) -> tuple[float, ...]:
    pressure = registration["pressure_ray"]
    scale = float(profile["uniform_load_scale"])
    tau = float(profile["tau"])
    receivers = frozenset(int(value) for value in pressure["receiver_bus_ids"])
    donors = frozenset(int(value) for value in pressure["donor_bus_ids"])
    receiver_load = sum(
        bus.pd_mw for bus in network.buses if bus.bus_id in receivers
    )
    donor_load = sum(
        bus.pd_mw for bus in network.buses if bus.bus_id in donors
    )
    shifted_mw = scale * tau * donor_load
    receiver_factor = scale + shifted_mw / receiver_load
    donor_factor = scale * (1.0 - tau)
    return tuple(
        receiver_factor
        if bus.bus_id in receivers
        else donor_factor
        if bus.bus_id in donors
        else scale
        for bus in network.buses
    )


def _active_only_study(registration, profile):
    case = registration["case"]
    if "network_path" in case:
        network = load_pglib_case(ROOT / case["network_path"])
        taps = tuple(int(value) for value in case["tap_domain"])
        base = MatpowerPSTCase(
            network=network,
            pst_devices=tuple(
                PSTDevice(
                    int(branch),
                    taps,
                    float(case["tap_step_degrees"]),
                )
                for branch in case["pst_branch_indices"]
            ),
        )
    else:
        base = _study(
            float(case["alpha"]),
            tuple(int(value) for value in case["pst_branch_indices"]),
        )
    active_factors = _active_factors(registration, base.network, profile)
    reactive_scale = float(profile["uniform_load_scale"])
    study = replace(
        base,
        network=replace(
            base.network,
            name=(
                f"{base.network.name}_active_only_"
                f"s{float(profile['uniform_load_scale']):.3f}_"
                f"t{float(profile['tau']):.3f}"
            ),
            buses=tuple(
                replace(
                    bus,
                    pd_mw=bus.pd_mw * active_factor,
                    qd_mvar=bus.qd_mvar * reactive_scale,
                )
                for bus, active_factor in zip(
                    base.network.buses, active_factors
                )
            ),
        ),
    )
    return study, active_factors


def _nearest_tap(phase_degrees: float) -> int:
    return min(
        TAPS,
        key=lambda tap: (
            abs(STEP_DEGREES * tap - phase_degrees),
            abs(tap),
            tap,
        ),
    )


def _dc_row(registration, profile):
    study, factors = _active_only_study(registration, profile)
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
        "name": profile["name"],
        "uniform_load_scale": float(profile["uniform_load_scale"]),
        "tau": float(profile["tau"]),
        "active_load_multipliers": list(factors),
        "reactive_load_multiplier": float(profile["uniform_load_scale"]),
        "total_active_load_mw": sum(bus.pd_mw for bus in network.buses),
        "total_reactive_load_mvar": sum(bus.qd_mvar for bus in network.buses),
        "minimum_active_multiplier": min(factors),
        "maximum_active_multiplier": max(factors),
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
        )
        / abs(float(zero.objective)),
    }


def _physical(record, tolerance: float) -> bool:
    return bool(
        record is not None
        and record["status"]
        in {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"}
        and math.isfinite(float(record["objective"]))
        and float(record["max_power_balance_residual_mva"]) <= tolerance
        and float(record["max_limit_violation"]) <= tolerance
    )


def _profile_task(task):
    registration, profile, dc_tap = task
    started = time.perf_counter()
    study, factors = _active_only_study(registration, profile)
    root = registration["root"]
    try:
        floor = build_matpower_perspective_root_floor(
            study,
            bounds=build_matpower_root_bounds(study),
            core_weight=float(root["core_weight"]),
            anchor_interaction_order=int(root["anchor_interaction_order"]),
        )
        accepted = tuple(_dual_acceptable(cut) for cut in floor.cuts)
        anchor_relative = tuple(
            float(cut.value(cut.anchor) - cut.primal_objective)
            / float(cut.dual_scale)
            for cut in floor.cuts
        )
        strict = bool(
            floor.anchor_count == int(root["expected_anchor_count"])
            and floor.cut_count == int(root["expected_cut_count"])
            and floor.selector_width == int(root["expected_selector_width"])
            and list(floor.selector_block_sizes)
            == list(root["expected_selector_block_sizes"])
            and all(accepted)
            and max(anchor_relative, default=float("inf"))
            <= float(root["maximum_anchor_dual_dominance_relative"])
            and {str(cut.solver_status) for cut in floor.cuts}.issubset(
                SOLVED_STATUSES
            )
        )
        ranked = (
            _rank_taps(
                study,
                floor,
                float(registration["case"].get("alpha", 1.0)),
                1,
            )
            if strict
            else ()
        )
        row = {
            "name": profile["name"],
            "uniform_load_scale": float(profile["uniform_load_scale"]),
            "tau": float(profile["tau"]),
            "active_load_multipliers": list(factors),
            "root_status": str(floor.status),
            "strict_root_pass": strict,
            "root_floor_value": float(floor.floor_value),
            "anchor_count": int(floor.anchor_count),
            "cut_count": int(floor.cut_count),
            "max_dual_objective_gap": max(
                (float(cut.dual_objective_gap) for cut in floor.cuts),
                default=float("inf"),
            ),
            "max_dual_relative_gap": max(
                (float(cut.dual_relative_gap) for cut in floor.cuts),
                default=float("inf"),
            ),
            "max_anchor_dual_dominance_relative": max(
                anchor_relative,
                default=float("inf"),
            ),
            "root_first_tap_vector": list(ranked[0]) if ranked else None,
            "dc_rounded_tap_vector": list(dc_tap),
            "zero_result": None,
            "root_first_result": None,
            "dc_candidate_result": None,
            "worker_error": None,
        }
        if not strict:
            row["wall_seconds"] = time.perf_counter() - started
            return row
        solver = registration["original_ac"]
        options = MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(solver["threads_per_profile"]),
        )
        zero = solve_fixed_tap_acopf(
            study,
            ZERO,
            time_limit_seconds=float(solver["wall_seconds_per_tap"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=options,
        )
        warm = MatpowerACOPFWarmStart(
            pg_mw=zero.pg_mw,
            qg_mvar=zero.qg_mvar,
            vm=zero.vm,
            va_deg=zero.va_deg,
        )
        root_first = solve_fixed_tap_acopf(
            study,
            ranked[0],
            time_limit_seconds=float(solver["wall_seconds_per_tap"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=options,
            warm_start=warm,
        )
        candidate = solve_fixed_tap_acopf(
            study,
            dc_tap,
            time_limit_seconds=float(solver["wall_seconds_per_tap"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=options,
            warm_start=warm,
        )
        row["zero_result"] = asdict(zero)
        row["root_first_result"] = asdict(root_first)
        row["dc_candidate_result"] = asdict(candidate)
        row["wall_seconds"] = time.perf_counter() - started
        return row
    except Exception as exc:  # pragma: no cover - solver/process boundary
        return {
            "name": profile["name"],
            "uniform_load_scale": float(profile["uniform_load_scale"]),
            "tau": float(profile["tau"]),
            "active_load_multipliers": list(factors),
            "strict_root_pass": False,
            "root_first_tap_vector": None,
            "dc_rounded_tap_vector": list(dc_tap),
            "zero_result": None,
            "root_first_result": None,
            "dc_candidate_result": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
            "wall_seconds": time.perf_counter() - started,
        }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 active-only atlas")
    registration, registration_sha = _load_registration()
    profiles = tuple(registration["profiles"])
    started = time.perf_counter()
    dc_rows = tuple(_dc_row(registration, profile) for profile in profiles)
    dc_by_name = {row["name"]: row for row in dc_rows}
    tasks = tuple(
        (
            registration,
            profile,
            tuple(dc_by_name[profile["name"]]["rounded_tap_vector"]),
        )
        for profile in profiles
    )
    with ProcessPoolExecutor(
        max_workers=min(int(registration["workers"]), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        solved = tuple(executor.map(_profile_task, tasks))

    tolerance = float(registration["gate"]["physical_tolerance"])
    rows = []
    for row in solved:
        zero_ok = _physical(row["zero_result"], tolerance)
        root_ok = _physical(row["root_first_result"], tolerance)
        candidate_ok = _physical(row["dc_candidate_result"], tolerance)
        zero_objective = (
            float(row["zero_result"]["objective"]) if zero_ok else None
        )
        root_objective = (
            float(row["root_first_result"]["objective"]) if root_ok else None
        )
        candidate_objective = (
            float(row["dc_candidate_result"]["objective"])
            if candidate_ok
            else None
        )
        root_gain = (
            (zero_objective - root_objective) / abs(zero_objective)
            if zero_objective is not None and root_objective is not None
            else None
        )
        candidate_gain = (
            (zero_objective - candidate_objective) / abs(zero_objective)
            if zero_objective is not None and candidate_objective is not None
            else None
        )
        feasible_objectives = tuple(
            value
            for value in (zero_objective, root_objective, candidate_objective)
            if value is not None
        )
        best_feasible = min(feasible_objectives) if feasible_objectives else None
        initial_gap = (
            (best_feasible - float(row["root_floor_value"]))
            / abs(best_feasible)
            if best_feasible is not None and "root_floor_value" in row
            else None
        )
        rows.append({
            **row,
            "dc_improvement_fraction": dc_by_name[row["name"]][
                "discrete_improvement_fraction"
            ],
            "zero_original_ac_physical": zero_ok,
            "root_first_original_ac_physical": root_ok,
            "dc_candidate_original_ac_physical": candidate_ok,
            "root_first_improvement_fraction": root_gain,
            "dc_candidate_improvement_fraction": candidate_gain,
            "best_observed_feasible_objective": best_feasible,
            "root_to_best_feasible_gap_fraction": initial_gap,
        })

    gate = registration["gate"]
    passing = [
        row
        for row in rows
        if row["worker_error"] is None
        and row["strict_root_pass"]
        and row["zero_original_ac_physical"]
        and row["root_first_original_ac_physical"]
        and row["dc_candidate_original_ac_physical"]
        and row["dc_candidate_improvement_fraction"]
        >= float(gate["minimum_economic_improvement_fraction"])
        and row["root_to_best_feasible_gap_fraction"]
        <= float(gate["maximum_root_to_best_feasible_gap_fraction"])
    ]
    frozen_order = tuple(profile["name"] for profile in profiles)
    passing.sort(key=lambda row: (
        row["root_to_best_feasible_gap_fraction"],
        -row["dc_candidate_improvement_fraction"],
        frozen_order.index(row["name"]),
    ))
    selected = passing[0] if passing else None
    checks = {
        "worker_failures_zero": all(row["worker_error"] is None for row in rows),
        "tight_economic_solver_reachable_profile_found": selected is not None,
        "active_load_preserved_within_each_scale": all(
            abs(
                dc_by_name[row["name"]]["total_active_load_mw"]
                - float(row["uniform_load_scale"])
                * float(registration["pressure_ray"]["base_active_load_mw"])
            )
            <= 1e-6
            for row in rows
        ),
        "zero_direct_tap_cost": True,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_typical_pst4_13tap_pressure_tightness_atlas_v1",
        "status": "GO_FREEZE_LONG_M" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_TIGHTNESS_ATLAS_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "pressure_ray": registration["pressure_ray"],
        "dc_rows": dc_rows,
        "rows": rows,
        "selected_factor_only_profile": (
            None
            if selected is None
            else {
                "name": selected["name"],
                "uniform_load_scale": selected["uniform_load_scale"],
                "tau": selected["tau"],
                "active_load_multipliers": selected[
                    "active_load_multipliers"
                ],
                "reactive_load_multiplier": selected["uniform_load_scale"],
                "pst_branch_indices": registration["case"][
                    "pst_branch_indices"
                ],
                "tap_domain": registration["case"]["tap_domain"],
                "tap_step_degrees": registration["case"]["tap_step_degrees"],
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
        json.dumps(
            _json_safe(payload), indent=2, sort_keys=True, allow_nan=False
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(_json_safe({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": payload["status"],
        "selected_factor_only_profile": payload["selected_factor_only_profile"],
        "rows": [
            {
                "name": row["name"],
                "strict_root_pass": row["strict_root_pass"],
                "root_first_tap": row["root_first_tap_vector"],
                "dc_candidate_tap": row["dc_rounded_tap_vector"],
                "root_first_gain": row["root_first_improvement_fraction"],
                "candidate_gain": row["dc_candidate_improvement_fraction"],
                "root_to_best_gap": row[
                    "root_to_best_feasible_gap_fraction"
                ],
                "worker_error": row["worker_error"],
            }
            for row in rows
        ],
        "failed_checks": [name for name, value in checks.items() if not value],
        "wall_seconds": payload["wall_seconds"],
    }), indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
