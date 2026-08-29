#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from case14_dc_congestion_support import solve_dc_opf
from run_case118_api_pst4_13tap_active_load_homotopy import _study
from pst_decomp.case14_congestion_protocol import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_h2_root_targeted_dc_pressure_screen_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_h2_root_targeted_dc_pressure_screen_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_DC_PRESSURE_SCREEN":
        raise ValueError("case118 H2 DC pressure screen is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 H2 DC pressure source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 H2 DC pressure runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _fixed_phase(branches, tap, step_degrees):
    return {
        int(branch): (
            float(step_degrees) * int(value),
            float(step_degrees) * int(value),
        )
        for branch, value in zip(branches, tap)
    }


def _nearest_tap(phase_degrees: float, taps, step_degrees: float) -> int:
    return min(
        taps,
        key=lambda tap: (
            abs(float(step_degrees) * tap - float(phase_degrees)),
            abs(tap),
            tap,
        ),
    )


def _single_bus_transfer(network, recipient_position: int, delta_mw: float):
    positive = tuple(
        index for index, bus in enumerate(network.buses) if bus.pd_mw > 0.0
    )
    recipient_load = network.buses[recipient_position].pd_mw
    donor_load = sum(
        network.buses[index].pd_mw
        for index in positive
        if index != recipient_position
    )
    if recipient_load <= 0.0 or donor_load <= delta_mw:
        raise ValueError("invalid single-bus transfer direction")
    factors = [1.0] * len(network.buses)
    factors[recipient_position] = 1.0 + delta_mw / recipient_load
    donor_factor = 1.0 - delta_mw / donor_load
    for index in positive:
        if index != recipient_position:
            factors[index] = donor_factor
    return tuple(factors)


def _group_transfer(network, recipients, donors, tau: float):
    recipient_ids = frozenset(int(value) for value in recipients)
    donor_ids = frozenset(int(value) for value in donors)
    if recipient_ids & donor_ids:
        raise ValueError("pressure recipients and donors overlap")
    recipient_load = sum(
        bus.pd_mw for bus in network.buses if bus.bus_id in recipient_ids
    )
    donor_load = sum(
        bus.pd_mw for bus in network.buses if bus.bus_id in donor_ids
    )
    if recipient_load <= 0.0 or donor_load <= 0.0:
        raise ValueError("pressure groups require positive load")
    shifted = float(tau) * donor_load
    recipient_factor = 1.0 + shifted / recipient_load
    donor_factor = 1.0 - float(tau)
    return tuple(
        recipient_factor
        if bus.bus_id in recipient_ids
        else donor_factor
        if bus.bus_id in donor_ids
        else 1.0
        for bus in network.buses
    )


def _total_active_load(network, factors) -> float:
    return sum(
        bus.pd_mw * float(factor)
        for bus, factor in zip(network.buses, factors)
    )


def _dc_pair(network, factors, branches, target_tap, step_degrees):
    zero = solve_dc_opf(network, factors)
    target = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg=_fixed_phase(
            branches,
            target_tap,
            step_degrees,
        ),
    )
    return zero, target


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 H2 DC pressure screen")
    registration, registration_sha = _load_registration()
    case = registration["case"]
    alpha = float(case["alpha"])
    branches = tuple(int(value) for value in case["pst_branch_indices"])
    taps = tuple(int(value) for value in case["tap_domain"])
    step_degrees = float(case["tap_step_degrees"])
    target_tap = tuple(int(value) for value in registration["training_target_tap"])
    study = _study(alpha, branches)
    network = study.network
    if study.tap_vector_count != 28_561 or study.tap_cost(ZERO) != 0.0:
        raise ValueError("case118 H2 DC pressure identity drifted")

    started = time.perf_counter()
    unit = (1.0,) * len(network.buses)
    base_zero, base_target = _dc_pair(
        network,
        unit,
        branches,
        target_tap,
        step_degrees,
    )
    if base_zero.status != "OPTIMAL" or base_target.status != "OPTIMAL":
        raise ValueError("case118 H2 base DC pair is not optimal")
    base_benefit = float(base_zero.objective - base_target.objective)

    sensitivity_config = registration["sensitivity"]
    delta_mw = float(sensitivity_config["single_bus_delta_mw"])
    minimum_bus_load = float(sensitivity_config["minimum_bus_load_mw"])
    sensitivity_rows = []
    for position, bus in enumerate(network.buses):
        if bus.pd_mw < minimum_bus_load:
            continue
        factors = _single_bus_transfer(network, position, delta_mw)
        zero, target = _dc_pair(
            network,
            factors,
            branches,
            target_tap,
            step_degrees,
        )
        if zero.status != "OPTIMAL" or target.status != "OPTIMAL":
            sensitivity_rows.append({
                "bus_id": int(bus.bus_id),
                "base_load_mw": float(bus.pd_mw),
                "status": "DC_FAILURE",
                "benefit_derivative_per_mw": None,
            })
            continue
        benefit = float(zero.objective - target.objective)
        sensitivity_rows.append({
            "bus_id": int(bus.bus_id),
            "base_load_mw": float(bus.pd_mw),
            "status": "OPTIMAL",
            "benefit_derivative_per_mw": (benefit - base_benefit) / delta_mw,
        })
    solved_sensitivities = tuple(
        row for row in sensitivity_rows if row["status"] == "OPTIMAL"
    )
    if len(solved_sensitivities) < 2 * max(
        int(value) for value in sensitivity_config["group_sizes"]
    ):
        raise ValueError("insufficient solved H2 load sensitivities")
    ranked = sorted(
        solved_sensitivities,
        key=lambda row: (
            -float(row["benefit_derivative_per_mw"]),
            int(row["bus_id"]),
        ),
    )

    rows = []
    base_total = _total_active_load(network, unit)
    for group_size in sensitivity_config["group_sizes"]:
        size = int(group_size)
        recipients = tuple(int(row["bus_id"]) for row in ranked[:size])
        recipient_set = frozenset(recipients)
        donors = tuple(
            int(row["bus_id"])
            for row in reversed(ranked)
            if int(row["bus_id"]) not in recipient_set
        )[:size]
        for tau in sensitivity_config["tau_grid"]:
            factors = _group_transfer(network, recipients, donors, float(tau))
            minimum_factor = min(factors)
            maximum_factor = max(factors)
            if (
                minimum_factor < float(sensitivity_config["minimum_multiplier"])
                or maximum_factor > float(sensitivity_config["maximum_multiplier"])
            ):
                continue
            zero, target = _dc_pair(
                network,
                factors,
                branches,
                target_tap,
                step_degrees,
            )
            continuous = solve_dc_opf(
                network,
                factors,
                phase_bounds_deg={
                    branch: (-15.0, 15.0) for branch in branches
                },
            )
            rounded_tap = None
            rounded = None
            if continuous.status == "OPTIMAL":
                phase = dict(continuous.pst_shift_deg)
                rounded_tap = tuple(
                    _nearest_tap(phase[branch], taps, step_degrees)
                    for branch in branches
                )
                rounded = solve_dc_opf(
                    network,
                    factors,
                    phase_bounds_deg=_fixed_phase(
                        branches,
                        rounded_tap,
                        step_degrees,
                    ),
                )
            target_improvement = (
                (float(zero.objective) - float(target.objective))
                / abs(float(zero.objective))
                if zero.status == "OPTIMAL" and target.status == "OPTIMAL"
                else None
            )
            rounded_improvement = (
                (float(zero.objective) - float(rounded.objective))
                / abs(float(zero.objective))
                if zero.status == "OPTIMAL"
                and rounded is not None
                and rounded.status == "OPTIMAL"
                else None
            )
            total_load = _total_active_load(network, factors)
            rows.append({
                "group_size": size,
                "tau": float(tau),
                "recipient_bus_ids": list(recipients),
                "donor_bus_ids": list(donors),
                "bus_load_multipliers": list(factors),
                "minimum_multiplier": float(minimum_factor),
                "maximum_multiplier": float(maximum_factor),
                "total_active_load_mw": float(total_load),
                "total_active_load_residual_mw": float(total_load - base_total),
                "zero_status": zero.status,
                "zero_objective": zero.objective,
                "target_status": target.status,
                "target_objective": target.objective,
                "target_improvement_fraction": target_improvement,
                "continuous_status": continuous.status,
                "continuous_objective": continuous.objective,
                "rounded_tap_vector": (
                    None if rounded_tap is None else list(rounded_tap)
                ),
                "rounded_status": None if rounded is None else rounded.status,
                "rounded_objective": (
                    None if rounded is None else rounded.objective
                ),
                "rounded_improvement_fraction": rounded_improvement,
                "maximum_multiplier_deviation": max(
                    abs(float(value) - 1.0) for value in factors
                ),
            })

    gate = registration["gate"]
    passing = [
        row for row in rows
        if row["zero_status"] == "OPTIMAL"
        and row["target_status"] == "OPTIMAL"
        and row["target_improvement_fraction"] is not None
        and float(row["target_improvement_fraction"])
        >= float(gate["minimum_target_dc_improvement_fraction"])
        and abs(float(row["total_active_load_residual_mw"]))
        <= float(gate["maximum_total_load_residual_mw"])
    ]
    passing.sort(key=lambda row: (
        float(row["maximum_multiplier_deviation"]),
        -float(row["target_improvement_fraction"]),
        int(row["group_size"]),
        float(row["tau"]),
    ))
    selected = passing[0] if passing else None
    checks = {
        "all_sensitivity_solves_optimal": (
            len(solved_sensitivities) == len(sensitivity_rows)
        ),
        "at_least_one_five_percent_target_profile": selected is not None,
        "selected_total_active_load_preserved": bool(
            selected is not None
            and abs(float(selected["total_active_load_residual_mw"]))
            <= float(gate["maximum_total_load_residual_mw"])
        ),
        "selected_multiplier_bounds": bool(
            selected is not None
            and float(selected["minimum_multiplier"])
            >= float(sensitivity_config["minimum_multiplier"])
            and float(selected["maximum_multiplier"])
            <= float(sensitivity_config["maximum_multiplier"])
        ),
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_h2_root_targeted_dc_pressure_screen_v1",
        "status": "GO_ORIGINAL_AC_GATE" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_DC_SCREEN_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": case,
        "training_target_tap": list(target_tap),
        "base_zero_objective": float(base_zero.objective),
        "base_target_objective": float(base_target.objective),
        "base_target_improvement_fraction": (
            float(base_zero.objective - base_target.objective)
            / abs(float(base_zero.objective))
        ),
        "sensitivity_rows": sensitivity_rows,
        "pressure_rows": rows,
        "selected_profile": selected,
        "checks": checks,
        "cartesian_tap_vectors_materialized": 0,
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
        "checks": checks,
        "base_target_improvement_fraction": payload[
            "base_target_improvement_fraction"
        ],
        "selected_profile": (
            None
            if selected is None
            else {
                "group_size": selected["group_size"],
                "tau": selected["tau"],
                "minimum_multiplier": selected["minimum_multiplier"],
                "maximum_multiplier": selected["maximum_multiplier"],
                "target_improvement_fraction": selected[
                    "target_improvement_fraction"
                ],
                "rounded_tap_vector": selected["rounded_tap_vector"],
                "rounded_improvement_fraction": selected[
                    "rounded_improvement_fraction"
                ],
            }
        ),
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
