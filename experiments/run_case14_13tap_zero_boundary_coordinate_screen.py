#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    RELATIVE_GAP_TOLERANCE,
    ZERO,
    _complete_ac_pass,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_zero_boundary_coordinate_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_boundary_coordinate_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _coordinate_taps(values: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    rows = []
    for device in range(4):
        for value in values:
            tap = [0, 0, 0, 0]
            tap[device] = value
            rows.append(tuple(tap))
    return tuple(rows)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 zero-feasibility-boundary coordinate screen."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite boundary coordinate screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if (
        registration["status"]
        != "PREREGISTERED_TRAINING_ZERO_BOUNDARY_COORDINATE_SCREEN"
    ):
        raise ValueError("case14 zero-boundary registration is inactive")
    source_registration = registration["source_training_artifact"]
    source_path = ROOT / source_registration["path"]
    if _sha256(source_path) != source_registration["sha256"]:
        raise ValueError("case14 zero-boundary source artifact drifted")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    source = json.loads(source_path.read_text(encoding="utf-8"))
    profiles = tuple(
        row["profile"] for row in source["profile_records"]
    )
    if len(profiles) != int(source_registration["registered_profile_count"]):
        raise ValueError("case14 zero-boundary profile count drifted")
    ratios = tuple(float(value) for value in registration["load_ratio_grid"])
    screen = registration["coordinate_screen"]
    branches = tuple(int(value) for value in screen["pst_branch_indices"])
    zero_tasks = tuple(
        (
            f"{profile['name']}_ratio{ratio:.4f}",
            tuple(
                ratio * float(value)
                for value in profile["bus_load_multipliers"]
            ),
            branches,
            ZERO,
            float(screen["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        )
        for profile in profiles
        for ratio in ratios
    )
    started = time.perf_counter()
    zero_rows = _parallel_ac(zero_tasks, int(args.workers))
    zero_by_key = {
        (row["profile_name"], tuple(row["tap_vector"])): row
        for row in zero_rows
    }
    boundaries = []
    zero_ladders = []
    for profile in profiles:
        ladder = []
        boundary = None
        for index, ratio in enumerate(ratios):
            name = f"{profile['name']}_ratio{ratio:.4f}"
            row = zero_by_key[(name, ZERO)]
            ladder.append({"load_ratio": ratio, "zero_ac": row})
            if (
                boundary is None
                and index > 0
                and _zero_infeasibility_certificate(row)
                and _complete_ac_pass(ladder[index - 1]["zero_ac"])
            ):
                boundary = {
                    "profile": profile,
                    "load_ratio": ratio,
                    "previous_feasible_ratio": ratios[index - 1],
                    "profile_name": name,
                    "bus_load_multipliers": [
                        ratio * float(value)
                        for value in profile["bus_load_multipliers"]
                    ],
                    "zero_ac": row,
                }
        zero_ladders.append({
            "profile_name": profile["name"],
            "rows": ladder,
            "boundary_found": boundary is not None,
        })
        if boundary is not None:
            boundaries.append(boundary)

    coordinate_taps = _coordinate_taps(
        tuple(int(value) for value in screen["tap_values"])
    )
    if len(coordinate_taps) != int(screen["coordinate_tap_count_per_boundary"]):
        raise ValueError("zero-boundary coordinate tap count drifted")
    coordinate_tasks = tuple(
        (
            boundary["profile_name"],
            tuple(boundary["bus_load_multipliers"]),
            branches,
            tap,
            float(screen["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        )
        for boundary in boundaries
        for tap in coordinate_taps
    )
    coordinate_rows = _parallel_ac(coordinate_tasks, int(args.workers))
    coordinate_by_key = {
        (row["profile_name"], tuple(row["tap_vector"])): row
        for row in coordinate_rows
    }
    near_limit = int(screen["near_tap_maximum_absolute_index"])
    far_minimum = int(screen["far_tap_minimum_absolute_index"])
    boundary_records = []
    for boundary in boundaries:
        name = boundary["profile_name"]
        physical = tuple(
            tap for tap in coordinate_taps
            if _complete_ac_pass(coordinate_by_key[(name, tap)])
        )
        near = tuple(
            tap for tap in physical
            if max(abs(value) for value in tap) <= near_limit
        )
        far = tuple(
            tap for tap in physical
            if max(abs(value) for value in tap) >= far_minimum
        )
        selected_tap = min(
            far,
            key=lambda tap: (
                float(coordinate_by_key[(name, tap)]["objective"]),
                max(abs(value) for value in tap),
                tap,
            ),
            default=None,
        )
        factors = boundary["bus_load_multipliers"]
        boundary_records.append({
            **boundary,
            "multiplier_min": min(factors),
            "multiplier_max": max(factors),
            "multiplier_ratio": max(factors) / min(factors),
            "physical_coordinate_count": len(physical),
            "physical_coordinate_taps": [list(tap) for tap in physical],
            "near_physical_count": len(near),
            "near_physical_taps": [list(tap) for tap in near],
            "far_physical_count": len(far),
            "far_physical_taps": [list(tap) for tap in far],
            "selected_far_tap": (
                list(selected_tap) if selected_tap is not None else None
            ),
            "selected_far_ac": (
                coordinate_by_key[(name, selected_tap)]
                if selected_tap is not None else None
            ),
            "coordinate_ac_rows": [
                coordinate_by_key[(name, tap)] for tap in coordinate_taps
            ],
            "training_gate_pass": not near and selected_tap is not None,
        })
    passing = tuple(
        row for row in boundary_records if row["training_gate_pass"]
    )
    selected = (
        min(
            passing,
            key=lambda row: (
                max(abs(value) for value in row["selected_far_tap"]),
                -row["far_physical_count"],
                row["multiplier_ratio"],
                row["profile"]["name"],
            ),
        )
        if passing else None
    )
    all_rows = (*zero_rows, *coordinate_rows)
    result = {
        "schema_version": "case14_13tap_zero_boundary_coordinate_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_RESTORATION" if selected else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "profile_count": len(profiles),
        "zero_ac_call_count": len(zero_rows),
        "boundary_count": len(boundaries),
        "coordinate_ac_call_count": len(coordinate_rows),
        "zero_ladders": zero_ladders,
        "boundary_records": boundary_records,
        "selected_candidate": selected,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in all_rows
        ),
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "boundary_count": result["boundary_count"],
        "coordinate_ac_call_count": result["coordinate_ac_call_count"],
        "passing_boundary_count": len(passing),
        "selected_candidate": (
            {
                "profile_name": selected["profile"]["name"],
                "load_ratio": selected["load_ratio"],
                "selected_far_tap": selected["selected_far_tap"],
                "far_physical_count": selected["far_physical_count"],
                "multiplier_ratio": selected["multiplier_ratio"],
            }
            if selected else None
        ),
        "worker_failure_count": result["worker_failure_count"],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected else 2


if __name__ == "__main__":
    raise SystemExit(main())
