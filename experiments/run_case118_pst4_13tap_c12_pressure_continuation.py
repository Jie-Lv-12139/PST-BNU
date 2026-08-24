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
from run_case118_pst4_13tap_economic_gap_ac_funnel import (
    _build_study,
    _json_safe,
    _physical,
    _sha256,
)
from run_case57_13tap_congestion_training import _cycle_projection_rank
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_c12_pressure_continuation_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_c12_pressure_continuation_v1.json"
)
ZERO = (0, 0, 0, 0)


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_C12_CONTINUATION":
        raise ValueError("case118 C12 continuation is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 C12 continuation source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 C12 continuation runner drifted")
    source_path = ROOT / registration["warm_source"]["path"]
    if _sha256(source_path) != registration["warm_source"]["sha256"]:
        raise ValueError("case118 C12 continuation warm source drifted")
    source = json.loads(source_path.read_text(encoding="utf-8"))
    source_row = next(
        row
        for row in source["rows"]
        if row["name"] == registration["warm_source"]["row_name"]
    )
    return registration, hashlib.sha256(raw).hexdigest(), source_row


def _warm(record) -> MatpowerACOPFWarmStart:
    return MatpowerACOPFWarmStart(
        pg_mw=tuple(float(value) for value in record["pg_mw"]),
        qg_mvar=tuple(float(value) for value in record["qg_mvar"]),
        vm=tuple(float(value) for value in record["vm"]),
        va_deg=tuple(float(value) for value in record["va_deg"]),
    )


def _solve_profile(task):
    registration, candidate, zero_warm, candidate_warm = task
    started = time.perf_counter()
    try:
        study, recipients, active_factors = _build_study(registration, candidate)
        branches = tuple(int(value) for value in candidate["pst_branch_indices"])
        tap = tuple(int(value) for value in candidate["frozen_dc_tap_vector"])
        unit = (1.0,) * len(study.network.buses)
        zero_dc = solve_dc_opf(study.network, unit)
        discrete = solve_dc_opf(
            study.network,
            unit,
            phase_bounds_deg={
                branch: (2.5 * value, 2.5 * value)
                for branch, value in zip(branches, tap)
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
            warm_start=zero_warm,
        )
        zero_record = asdict(zero)
        tolerance = float(registration["gate"]["physical_tolerance"])
        if not _physical(zero_record, tolerance):
            return {
                "name": candidate["name"],
                "pressure": candidate["pressure"],
                "recipient_bus_ids": list(recipients),
                "minimum_active_load_multiplier": min(active_factors),
                "maximum_active_load_multiplier": max(active_factors),
                "pst_branch_indices": list(branches),
                "cycle_projection_rank": int(rank),
                "cycle_projection_minimum_singular_value": float(sigma),
                "dc_rounded_tap_vector": list(tap),
                "zero_dc_objective": zero_dc.objective,
                "discrete_dc_objective": discrete.objective,
                "zero_result": zero_record,
                "candidate_result": None,
                "candidate_skipped_due_to_nonphysical_zero": True,
                "worker_error": None,
                "wall_seconds": time.perf_counter() - started,
            }
        candidate_result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(solver["wall_seconds_per_tap"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=options,
            warm_start=candidate_warm,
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
            "dc_rounded_tap_vector": list(tap),
            "zero_dc_objective": float(zero_dc.objective),
            "discrete_dc_objective": float(discrete.objective),
            "zero_result": zero_record,
            "candidate_result": asdict(candidate_result),
            "candidate_skipped_due_to_nonphysical_zero": False,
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
            "candidate_skipped_due_to_nonphysical_zero": False,
            "worker_error": f"{type(exc).__name__}: {exc}",
            "wall_seconds": time.perf_counter() - started,
        }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 C12 continuation")
    registration, registration_sha, source_row = _load_registration()
    zero_warm = _warm(source_row["zero_result"])
    candidate_warm = _warm(source_row["candidate_result"])
    candidates = tuple(registration["candidates"])
    started = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=min(int(registration["original_ac"]["workers"]), len(candidates)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        solved = tuple(
            executor.map(
                _solve_profile,
                (
                    (registration, candidate, zero_warm, candidate_warm)
                    for candidate in candidates
                ),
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
        dc_improvement = (
            (
                float(row["zero_dc_objective"])
                - float(row["discrete_dc_objective"])
            )
            / abs(float(row["zero_dc_objective"]))
            if row.get("zero_dc_objective") is not None
            and row.get("discrete_dc_objective") is not None
            else None
        )
        expensive_reduction = (
            float(row["zero_result"]["pg_mw"][5])
            - float(row["candidate_result"]["pg_mw"][5])
            if zero_ok and candidate_ok
            else None
        )
        rows.append({
            **row,
            "zero_original_ac_physical": zero_ok,
            "candidate_original_ac_physical": candidate_ok,
            "dc_improvement_fraction": dc_improvement,
            "original_ac_improvement_fraction": improvement,
            "expensive_bus12_generation_reduction_mw": expensive_reduction,
        })
    passing = [
        row
        for row in rows
        if row["worker_error"] is None
        and row["cycle_projection_rank"] == 4
        and row["zero_original_ac_physical"]
        and row["candidate_original_ac_physical"]
        and row["original_ac_improvement_fraction"]
        >= float(gate["minimum_original_ac_improvement_fraction"])
        and row["expensive_bus12_generation_reduction_mw"]
        >= float(gate["minimum_expensive_generation_reduction_mw"])
    ]
    passing.sort(
        key=lambda row: (
            -row["original_ac_improvement_fraction"],
            -row["expensive_bus12_generation_reduction_mw"],
            row["pressure"]["transfer_share"],
        )
    )
    selected = passing[0] if passing else None
    payload = {
        "schema_version": "case118_pst4_13tap_c12_pressure_continuation_v1",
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
                "expensive_bus12_generation_reduction_mw": selected[
                    "expensive_bus12_generation_reduction_mw"
                ],
            }
        ),
        "checks": {
            "worker_failures_zero": all(row["worker_error"] is None for row in rows),
            "at_least_one_five_percent_original_ac_candidate": selected is not None,
            "cartesian_domain_not_materialized": True,
            "zero_direct_tap_cost": True,
        },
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
                "ac_gain": row["original_ac_improvement_fraction"],
                "bus12_reduction_mw": row[
                    "expensive_bus12_generation_reduction_mw"
                ],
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
