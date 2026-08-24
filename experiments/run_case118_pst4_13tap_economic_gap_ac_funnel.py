#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from case14_dc_congestion_support import solve_dc_opf, total_preserving_transfer
from run_case57_13tap_congestion_training import _cycle_projection_rank
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_economic_gap_ac_funnel_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_economic_gap_ac_funnel_v1.json"
)
ZERO = (0, 0, 0, 0)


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
    if registration["status"] != "FROZEN_BEFORE_ORIGINAL_AC_FUNNEL":
        raise ValueError("case118 economic-gap AC funnel is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 AC-funnel source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 AC-funnel runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _positive_load_neighborhood(network, centers, radius):
    adjacency = {bus.bus_id: set() for bus in network.buses}
    for branch in network.branches:
        if branch.status <= 0:
            continue
        adjacency[branch.from_bus].add(branch.to_bus)
        adjacency[branch.to_bus].add(branch.from_bus)
    reached = set(int(value) for value in centers)
    queue = deque((int(value), 0) for value in centers)
    while queue:
        bus_id, depth = queue.popleft()
        if depth >= int(radius):
            continue
        for neighbor in sorted(adjacency[bus_id]):
            if neighbor in reached:
                continue
            reached.add(neighbor)
            queue.append((neighbor, depth + 1))
    return tuple(
        bus.bus_id
        for bus in network.buses
        if bus.bus_id in reached and bus.pd_mw > 0.0
    )


def _build_study(registration, candidate):
    case = registration["case"]
    network = load_pglib_case(ROOT / case["network_path"])
    pressure = candidate["pressure"]
    recipients = _positive_load_neighborhood(
        network,
        tuple(pressure["center_bus_ids"]),
        int(pressure["graph_radius"]),
    )
    transfer = total_preserving_transfer(
        network,
        recipient_buses=recipients,
        transfer_share=float(pressure["transfer_share"]),
    )
    scale = float(pressure["uniform_load_scale"])
    active_factors = tuple(scale * value for value in transfer)
    stressed = replace(
        network,
        name=f"{network.name}_{candidate['name']}",
        buses=tuple(
            replace(
                bus,
                pd_mw=bus.pd_mw * active_factor,
                qd_mvar=bus.qd_mvar * scale,
            )
            for bus, active_factor in zip(network.buses, active_factors)
        ),
    )
    taps = tuple(int(value) for value in case["tap_domain"])
    study = MatpowerPSTCase(
        network=stressed,
        pst_devices=tuple(
            PSTDevice(
                int(branch),
                taps,
                float(case["tap_step_degrees"]),
            )
            for branch in candidate["pst_branch_indices"]
        ),
    )
    return study, recipients, active_factors


def _nearest_tap(phase_degrees: float, taps, step: float) -> int:
    return min(
        taps,
        key=lambda tap: (
            abs(step * tap - phase_degrees),
            abs(tap),
            tap,
        ),
    )


def _physical(record, tolerance: float) -> bool:
    return bool(
        record is not None
        and record["status"]
        in {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"}
        and math.isfinite(float(record["objective"]))
        and float(record["max_power_balance_residual_mva"]) <= tolerance
        and float(record["max_limit_violation"]) <= tolerance
    )


def _solve_candidate(task):
    registration, candidate = task
    started = time.perf_counter()
    try:
        study, recipients, active_factors = _build_study(registration, candidate)
        branches = tuple(int(value) for value in candidate["pst_branch_indices"])
        taps = tuple(int(value) for value in registration["case"]["tap_domain"])
        step = float(registration["case"]["tap_step_degrees"])
        unit = (1.0,) * len(study.network.buses)
        zero_dc = solve_dc_opf(study.network, unit)
        continuous = solve_dc_opf(
            study.network,
            unit,
            phase_bounds_deg={branch: (-15.0, 15.0) for branch in branches},
        )
        phase = dict(continuous.pst_shift_deg)
        rounded = tuple(
            _nearest_tap(float(phase[branch]), taps, step)
            for branch in branches
        )
        if list(rounded) != list(candidate["frozen_dc_tap_vector"]):
            raise ValueError(
                f"frozen DC tap drifted: expected {candidate['frozen_dc_tap_vector']}, "
                f"got {rounded}"
            )
        discrete = solve_dc_opf(
            study.network,
            unit,
            phase_bounds_deg={
                branch: (step * tap, step * tap)
                for branch, tap in zip(branches, rounded)
            },
        )
        rank, sigma = _cycle_projection_rank(branches, study.network)
        solver = registration["original_ac"]
        options = MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(solver["threads_per_worker"]),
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
        candidate_result = solve_fixed_tap_acopf(
            study,
            rounded,
            time_limit_seconds=float(solver["wall_seconds_per_tap"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=options,
            warm_start=warm,
        )
        return {
            "name": candidate["name"],
            "pressure": candidate["pressure"],
            "recipient_bus_ids": list(recipients),
            "minimum_active_load_multiplier": min(active_factors),
            "maximum_active_load_multiplier": max(active_factors),
            "pst_branch_indices": list(branches),
            "cycle_projection_rank": int(rank),
            "cycle_projection_minimum_singular_value": float(sigma),
            "dc_continuous_phase_shifts_deg": [
                float(phase[branch]) for branch in branches
            ],
            "dc_rounded_tap_vector": list(rounded),
            "zero_dc_objective": float(zero_dc.objective),
            "discrete_dc_objective": float(discrete.objective),
            "dc_improvement_fraction": (
                float(zero_dc.objective) - float(discrete.objective)
            )
            / abs(float(zero_dc.objective)),
            "zero_result": asdict(zero),
            "candidate_result": asdict(candidate_result),
            "worker_error": None,
            "wall_seconds": time.perf_counter() - started,
        }
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "name": candidate["name"],
            "pressure": candidate["pressure"],
            "pst_branch_indices": candidate["pst_branch_indices"],
            "dc_rounded_tap_vector": candidate["frozen_dc_tap_vector"],
            "zero_result": None,
            "candidate_result": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
            "wall_seconds": time.perf_counter() - started,
        }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 AC-funnel result")
    registration, registration_sha = _load_registration()
    candidates = tuple(registration["candidates"])
    started = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=min(int(registration["original_ac"]["workers"]), len(candidates)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        solved = tuple(
            executor.map(
                _solve_candidate,
                ((registration, candidate) for candidate in candidates),
            )
        )

    gate = registration["gate"]
    tolerance = float(gate["physical_tolerance"])
    rows = []
    for row in solved:
        zero_ok = _physical(row["zero_result"], tolerance)
        candidate_ok = _physical(row["candidate_result"], tolerance)
        improvement = (
            (
                float(row["zero_result"]["objective"])
                - float(row["candidate_result"]["objective"])
            )
            / abs(float(row["zero_result"]["objective"]))
            if zero_ok and candidate_ok
            else None
        )
        rows.append(
            {
                **row,
                "zero_original_ac_physical": zero_ok,
                "candidate_original_ac_physical": candidate_ok,
                "original_ac_improvement_fraction": improvement,
            }
        )
    passing = [
        row
        for row in rows
        if row["worker_error"] is None
        and row["cycle_projection_rank"] == 4
        and row["zero_original_ac_physical"]
        and row["candidate_original_ac_physical"]
        and row["dc_improvement_fraction"]
        >= float(gate["minimum_dc_improvement_fraction"])
        and row["original_ac_improvement_fraction"]
        >= float(gate["minimum_original_ac_improvement_fraction"])
        and max(abs(value) for value in row["dc_rounded_tap_vector"])
        >= int(gate["minimum_far_tap_index"])
    ]
    passing.sort(
        key=lambda row: (
            -row["original_ac_improvement_fraction"],
            -row["dc_improvement_fraction"],
            -row["cycle_projection_minimum_singular_value"],
            row["name"],
        )
    )
    selected = passing[0] if passing else None
    checks = {
        "worker_failures_zero": all(row["worker_error"] is None for row in rows),
        "at_least_one_five_percent_original_ac_candidate": selected is not None,
        "all_candidates_full_cycle_rank": all(
            row.get("cycle_projection_rank") == 4
            for row in rows
            if row["worker_error"] is None
        ),
        "cartesian_domain_not_materialized": True,
        "zero_direct_tap_cost": True,
    }
    payload = {
        "schema_version": "case118_pst4_13tap_economic_gap_ac_funnel_v1",
        "status": "GO_STRICT_ROOT_ALIGNMENT"
        if selected is not None
        else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_ORIGINAL_AC_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "rows": rows,
        "selected_for_independent_root": (
            None
            if selected is None
            else {
                "name": selected["name"],
                "pressure": selected["pressure"],
                "pst_branch_indices": selected["pst_branch_indices"],
                "original_ac_improvement_fraction": selected[
                    "original_ac_improvement_fraction"
                ],
            }
        ),
        "checks": checks,
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(_json_safe(payload), indent=2, sort_keys=True, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": payload["status"],
        "selected": payload["selected_for_independent_root"],
        "rows": [
            {
                "name": row["name"],
                "dc_gain": row.get("dc_improvement_fraction"),
                "ac_gain": row["original_ac_improvement_fraction"],
                "zero_status": None if row["zero_result"] is None else row["zero_result"]["status"],
                "candidate_status": None if row["candidate_result"] is None else row["candidate_result"]["status"],
                "error": row["worker_error"],
            }
            for row in rows
        ],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
