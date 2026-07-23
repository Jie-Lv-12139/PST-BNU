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
    / "case14_13tap_bounded_zero_infeasible_coordinate_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_bounded_zero_infeasible_coordinate_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _coordinate_taps(values: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    taps = []
    for device in range(4):
        for value in values:
            row = [0, 0, 0, 0]
            row[device] = value
            taps.append(tuple(row))
    return tuple(taps)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Bounded case14 zero-infeasible coordinate restoration screen."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite coordinate screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if (
        registration["status"]
        != "PREREGISTERED_TRAINING_ZERO_INFEASIBLE_COORDINATE_SCREEN"
    ):
        raise ValueError("case14 coordinate restoration registration is inactive")
    source_registration = registration["source_training_artifact"]
    source_path = ROOT / source_registration["path"]
    if _sha256(source_path) != source_registration["sha256"]:
        raise ValueError("case14 coordinate source artifact drifted")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    source = json.loads(source_path.read_text(encoding="utf-8"))
    profiles_by_name = {}
    for row in source["candidate_records"]:
        if row["zero_infeasibility_certificate"]:
            profiles_by_name[row["profile"]["name"]] = row["profile"]
    profiles = tuple(
        profiles_by_name[name] for name in sorted(profiles_by_name)
    )
    if len(profiles) != int(source_registration["registered_profile_count"]):
        raise ValueError("zero-infeasible profile count drifted")
    screen = registration["coordinate_screen"]
    coordinate_taps = _coordinate_taps(
        tuple(int(value) for value in screen["tap_values"])
    )
    if len(coordinate_taps) != int(screen["coordinate_tap_count_per_profile"]):
        raise ValueError("coordinate tap count drifted")
    branches = tuple(
        int(value) for value in registration["physical_scope"]["pst_branch_indices"]
    )
    taps = (ZERO, *coordinate_taps)
    tasks = tuple(
        (
            profile["name"],
            tuple(profile["bus_load_multipliers"]),
            branches,
            tap,
            float(screen["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        )
        for profile in profiles
        for tap in taps
    )
    if len(tasks) != int(screen["registered_ac_call_count"]):
        raise ValueError("coordinate AC call count drifted")

    started = time.perf_counter()
    rows = _parallel_ac(tasks, int(args.workers))
    by_key = {
        (row["profile_name"], tuple(row["tap_vector"])): row
        for row in rows
    }
    profile_records = []
    near_limit = int(screen["near_tap_maximum_absolute_index"])
    far_minimum = int(screen["far_tap_minimum_absolute_index"])
    for profile in profiles:
        name = profile["name"]
        zero = by_key[(name, ZERO)]
        physical = tuple(
            tap for tap in coordinate_taps
            if _complete_ac_pass(by_key[(name, tap)])
        )
        near_physical = tuple(
            tap for tap in physical if max(abs(value) for value in tap) <= near_limit
        )
        far_physical = tuple(
            tap for tap in physical if max(abs(value) for value in tap) >= far_minimum
        )
        selected_tap = min(
            far_physical,
            key=lambda tap: (
                float(by_key[(name, tap)]["objective"]),
                max(abs(value) for value in tap),
                tap,
            ),
            default=None,
        )
        multiplier_min = min(profile["bus_load_multipliers"])
        multiplier_max = max(profile["bus_load_multipliers"])
        gate = (
            _zero_infeasibility_certificate(zero)
            and not near_physical
            and selected_tap is not None
        )
        profile_records.append({
            "profile": profile,
            "multiplier_min": multiplier_min,
            "multiplier_max": multiplier_max,
            "multiplier_ratio": multiplier_max / multiplier_min,
            "zero_ac": zero,
            "physical_coordinate_count": len(physical),
            "physical_coordinate_taps": [list(tap) for tap in physical],
            "near_physical_count": len(near_physical),
            "near_physical_taps": [list(tap) for tap in near_physical],
            "far_physical_count": len(far_physical),
            "far_physical_taps": [list(tap) for tap in far_physical],
            "selected_far_tap": (
                list(selected_tap) if selected_tap is not None else None
            ),
            "selected_far_ac": (
                by_key[(name, selected_tap)]
                if selected_tap is not None else None
            ),
            "coordinate_ac_rows": [
                by_key[(name, tap)] for tap in coordinate_taps
            ],
            "training_gate_pass": gate,
        })
    passing = tuple(row for row in profile_records if row["training_gate_pass"])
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
    result = {
        "schema_version": (
            "case14_13tap_bounded_zero_infeasible_coordinate_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_RESTORATION" if selected else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "profile_count": len(profiles),
        "ac_call_count": len(rows),
        "pst_branch_indices": list(branches),
        "profile_records": profile_records,
        "selected_candidate": selected,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in rows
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
        "passing_profile_count": len(passing),
        "selected_candidate": (
            {
                "profile_name": selected["profile"]["name"],
                "selected_far_tap": selected["selected_far_tap"],
                "selected_far_objective": (
                    selected["selected_far_ac"]["objective"]
                ),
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
