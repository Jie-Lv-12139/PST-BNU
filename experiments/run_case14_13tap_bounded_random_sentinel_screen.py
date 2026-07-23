#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_random_pressure_profiles,
    load_case14_network,
)
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    RELATIVE_GAP_TOLERANCE,
    ZERO,
    _complete_ac_pass,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_bounded_random_sentinel_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_bounded_random_sentinel_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _summary(row: dict) -> dict:
    return {
        key: row[key]
        for key in (
            "profile_name",
            "pst_branch_indices",
            "tap_vector",
            "solver_status",
            "objective",
            "lower_bound",
            "relative_gap",
            "runtime_seconds",
            "physical_status",
            "worker_error",
            "max_power_balance_residual_mva",
            "max_limit_violation",
        )
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Bounded random case14 zero/far AC sentinel screen."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite random sentinel: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if (
        registration["status"]
        != "PREREGISTERED_TRAINING_BOUNDED_RANDOM_SENTINEL_SCREEN"
    ):
        raise ValueError("case14 bounded random registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    config = registration["profile_family"]
    generated = build_random_pressure_profiles(
        load_case14_network(),
        seed=int(config["seed"]),
        profile_count=int(config["requested_profile_count"]),
        minimum_scale=float(config["minimum_scale"]),
        maximum_scale=float(config["maximum_scale"]),
        spatial_log_sigma=float(config["spatial_log_sigma"]),
        minimum_spatial_factor=float(
            config["generator_minimum_spatial_factor"]
        ),
        maximum_spatial_factor=float(
            config["generator_maximum_spatial_factor"]
        ),
    )
    if len(generated) != int(config["generated_before_final_filter"]):
        raise ValueError("bounded random prefilter count drifted")
    profiles = tuple(
        profile
        for profile in generated
        if min(profile.bus_load_multipliers)
        >= float(config["final_minimum_bus_multiplier"])
        and max(profile.bus_load_multipliers)
        <= float(config["final_maximum_bus_multiplier"])
    )
    if len(profiles) != int(config["registered_profile_count"]):
        raise ValueError("bounded random registered profile count drifted")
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
    tasks = []
    for profile in profiles:
        tasks.append((
            profile.name,
            profile.bus_load_multipliers,
            placements[0][0],
            ZERO,
            float(screen["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        ))
        for branches, far_taps in placements:
            for far in far_taps:
                tasks.append((
                    profile.name,
                    profile.bus_load_multipliers,
                    branches,
                    far,
                    float(screen["time_limit_seconds"]),
                    RELATIVE_GAP_TOLERANCE,
                ))
    if len(tasks) != int(screen["registered_call_count"]):
        raise ValueError("bounded random sentinel call count drifted")

    started = time.perf_counter()
    rows = _parallel_ac(tuple(tasks), int(args.workers))
    by_key = {
        (
            row["profile_name"],
            tuple(row["pst_branch_indices"]),
            tuple(row["tap_vector"]),
        ): row
        for row in rows
    }
    candidates = []
    raw_eligible = []
    for profile in profiles:
        zero = by_key[(profile.name, placements[0][0], ZERO)]
        zero_pass = _complete_ac_pass(zero)
        zero_infeasible = _zero_infeasibility_certificate(zero)
        multiplier_min = min(profile.bus_load_multipliers)
        multiplier_max = max(profile.bus_load_multipliers)
        multiplier_ratio = multiplier_max / multiplier_min
        for branches, far_taps in placements:
            for far in far_taps:
                far_row = by_key[(profile.name, branches, far)]
                far_pass = _complete_ac_pass(far_row)
                advantage = (
                    (
                        float(zero["objective"]) - float(far_row["objective"])
                    ) / float(zero["objective"])
                    if zero_pass and far_pass else None
                )
                eligible = (
                    far_pass
                    and (
                        zero_infeasible
                        or (
                            advantage is not None
                            and advantage
                            >= float(
                                screen[
                                    "minimum_zero_relative_improvement_for_retention"
                                ]
                            )
                        )
                    )
                )
                record = {
                    "profile": profile.to_record(),
                    "multiplier_min": multiplier_min,
                    "multiplier_max": multiplier_max,
                    "multiplier_ratio": multiplier_ratio,
                    "pst_branch_indices": list(branches),
                    "far_tap_vector": list(far),
                    "zero_ac": _summary(zero),
                    "far_ac": _summary(far_row),
                    "zero_pass": zero_pass,
                    "zero_infeasibility_certificate": zero_infeasible,
                    "far_pass": far_pass,
                    "far_advantage_over_zero": advantage,
                    "retention_eligible": eligible,
                }
                candidates.append(record)
                if eligible:
                    raw_eligible.append(record)
    feasible = sorted(
        (row for row in raw_eligible if row["zero_pass"]),
        key=lambda row: (
            -row["far_advantage_over_zero"],
            row["multiplier_ratio"],
            row["profile"]["name"],
            row["pst_branch_indices"],
            row["far_tap_vector"],
        ),
    )[:int(screen["retained_zero_feasible_count"])]
    infeasible = sorted(
        (
            row for row in raw_eligible
            if row["zero_infeasibility_certificate"]
        ),
        key=lambda row: (
            row["multiplier_ratio"],
            float(row["far_ac"]["objective"]),
            row["profile"]["name"],
            row["pst_branch_indices"],
            row["far_tap_vector"],
        ),
    )[:int(screen["retained_zero_infeasible_count"])]
    retained = [*feasible, *infeasible]
    result = {
        "schema_version": "case14_13tap_bounded_random_sentinel_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_SENTINELS" if retained else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "profile_count": len(profiles),
        "ac_call_count": len(rows),
        "candidate_records": candidates,
        "retained_candidates": retained,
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
        "profile_count": result["profile_count"],
        "retained_candidate_count": len(retained),
        "retained_candidates": [
            {
                "profile_name": row["profile"]["name"],
                "pst_branch_indices": row["pst_branch_indices"],
                "far_tap_vector": row["far_tap_vector"],
                "multiplier_ratio": row["multiplier_ratio"],
                "zero_infeasible": row["zero_infeasibility_certificate"],
                "far_advantage_over_zero": row["far_advantage_over_zero"],
            }
            for row in retained
        ],
        "worker_failure_count": result["worker_failure_count"],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if retained else 2


if __name__ == "__main__":
    raise SystemExit(main())
