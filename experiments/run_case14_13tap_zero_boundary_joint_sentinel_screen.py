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
    _complete_ac_pass,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_zero_boundary_joint_sentinel_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_boundary_joint_sentinel_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 zero-boundary joint far-sentinel AC screen."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite joint sentinel: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if (
        registration["status"]
        != "PREREGISTERED_TRAINING_ZERO_BOUNDARY_JOINT_SENTINEL_SCREEN"
    ):
        raise ValueError("case14 joint-sentinel registration is inactive")
    source_registration = registration["source_training_artifact"]
    source_path = ROOT / source_registration["path"]
    if _sha256(source_path) != source_registration["sha256"]:
        raise ValueError("case14 joint-sentinel source artifact drifted")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    source = json.loads(source_path.read_text(encoding="utf-8"))
    boundaries = tuple(source["boundary_records"])
    if len(boundaries) != int(source_registration["registered_boundary_count"]):
        raise ValueError("case14 joint-sentinel boundary count drifted")
    if any(
        row["physical_coordinate_count"]
        != int(source_registration["required_coordinate_physical_count"])
        for row in boundaries
    ):
        raise ValueError("case14 joint-sentinel coordinate evidence drifted")
    placements = tuple(
        (
            tuple(int(value) for value in row["pst_branch_indices"]),
            tuple(
                tuple(int(value) for value in tap)
                for tap in row["far_tap_vectors"]
            ),
        )
        for row in registration["placements_and_far_sentinels"]
    )
    screen = registration["ac_screen"]
    tasks = tuple(
        (
            boundary["profile_name"],
            tuple(boundary["bus_load_multipliers"]),
            branches,
            tap,
            float(screen["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        )
        for boundary in boundaries
        for branches, far_taps in placements
        for tap in far_taps
    )
    if len(tasks) != int(screen["registered_call_count"]):
        raise ValueError("case14 joint-sentinel AC call count drifted")

    started = time.perf_counter()
    rows = _parallel_ac(tasks, int(args.workers))
    by_key = {
        (
            row["profile_name"],
            tuple(row["pst_branch_indices"]),
            tuple(row["tap_vector"]),
        ): row
        for row in rows
    }
    boundary_results = []
    passing = []
    for boundary in boundaries:
        candidates = []
        for branches, far_taps in placements:
            for tap in far_taps:
                ac = by_key[(boundary["profile_name"], branches, tap)]
                far_angle = 2.5 * max(abs(value) for value in tap)
                gate = (
                    _zero_infeasibility_certificate(boundary["zero_ac"])
                    and boundary["physical_coordinate_count"] == 0
                    and far_angle >= float(screen["minimum_far_angle_degrees"])
                    and _complete_ac_pass(ac)
                )
                record = {
                    "pst_branch_indices": list(branches),
                    "far_tap_vector": list(tap),
                    "far_angle_degrees": far_angle,
                    "far_ac": ac,
                    "training_gate_pass": gate,
                }
                candidates.append(record)
                if gate:
                    passing.append((boundary, record))
        boundary_results.append({
            "profile": boundary["profile"],
            "profile_name": boundary["profile_name"],
            "load_ratio": boundary["load_ratio"],
            "previous_feasible_ratio": boundary["previous_feasible_ratio"],
            "bus_load_multipliers": boundary["bus_load_multipliers"],
            "multiplier_min": boundary["multiplier_min"],
            "multiplier_max": boundary["multiplier_max"],
            "multiplier_ratio": boundary["multiplier_ratio"],
            "zero_ac": boundary["zero_ac"],
            "physical_coordinate_count": boundary["physical_coordinate_count"],
            "joint_sentinel_records": candidates,
            "physical_joint_sentinel_count": sum(
                row["training_gate_pass"] for row in candidates
            ),
        })
    selected_pair = (
        min(
            passing,
            key=lambda pair: (
                -next(
                    row["physical_joint_sentinel_count"]
                    for row in boundary_results
                    if row["profile_name"] == pair[0]["profile_name"]
                ),
                pair[0]["multiplier_ratio"],
                float(pair[1]["far_ac"]["objective"]),
                pair[0]["profile_name"],
                pair[1]["pst_branch_indices"],
                pair[1]["far_tap_vector"],
            ),
        )
        if passing else None
    )
    selected = (
        {
            "profile": selected_pair[0]["profile"],
            "profile_name": selected_pair[0]["profile_name"],
            "load_ratio": selected_pair[0]["load_ratio"],
            "previous_feasible_ratio": selected_pair[0][
                "previous_feasible_ratio"
            ],
            "bus_load_multipliers": selected_pair[0]["bus_load_multipliers"],
            "multiplier_min": selected_pair[0]["multiplier_min"],
            "multiplier_max": selected_pair[0]["multiplier_max"],
            "multiplier_ratio": selected_pair[0]["multiplier_ratio"],
            "zero_ac": selected_pair[0]["zero_ac"],
            **selected_pair[1],
        }
        if selected_pair else None
    )
    result = {
        "schema_version": (
            "case14_13tap_zero_boundary_joint_sentinel_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_JOINT_RESTORATION" if selected else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "boundary_count": len(boundaries),
        "ac_call_count": len(rows),
        "boundary_results": boundary_results,
        "passing_candidate_count": len(passing),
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
        "passing_candidate_count": result["passing_candidate_count"],
        "selected_candidate": (
            {
                "profile_name": selected["profile_name"],
                "load_ratio": selected["load_ratio"],
                "pst_branch_indices": selected["pst_branch_indices"],
                "far_tap_vector": selected["far_tap_vector"],
                "far_objective": selected["far_ac"]["objective"],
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
