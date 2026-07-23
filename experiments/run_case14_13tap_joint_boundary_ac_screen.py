#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_early_master_width_screen import (
    _early_master_taps,
)
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    EXPECTED_ANCHOR_FACTOR_SHA256,
    EXPECTED_SOURCE_SHA256,
    RELATIVE_GAP_TOLERANCE,
    SOURCE_PROFILE,
    ZERO,
    _complete_ac_pass,
    _continued_profile,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT / "experiments" / "case14_13tap_joint_boundary_ac_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_joint_boundary_ac_training_v1.json"
)


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(
        description="Joint physical and early-master boundary screen for case14."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    args = _parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite boundary screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_BOUNDARY_AC_SCREEN":
        raise ValueError("case14 joint boundary registration is inactive")
    for source in (
        registration["source_anchor"],
        *registration["source_freeze"],
    ):
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    if _sha256(SOURCE_PROFILE) != EXPECTED_SOURCE_SHA256:
        raise ValueError("case14 source profile artifact drifted")
    source = json.loads(SOURCE_PROFILE.read_text(encoding="utf-8"))
    anchor_record = source["anchor"]
    if anchor_record["factor_sha256"] != EXPECTED_ANCHOR_FACTOR_SHA256:
        raise ValueError("case14 source anchor factor hash drifted")
    anchor = tuple(
        float(value) for value in anchor_record["bus_load_multipliers"]
    )

    config = registration["ac_screen"]
    alphas = tuple(float(value) for value in registration["training_alpha_grid"])
    profiles = tuple(
        _continued_profile(anchor, alpha, role="joint_boundary_training")
        for alpha in alphas
    )
    placements = tuple(
        (
            tuple(int(value) for value in row["pst_branch_indices"]),
            tuple(int(value) for value in row["far_tap_vector"]),
        )
        for row in registration["placements"]
    )
    postzero = _early_master_taps(
        int(config["early_master_sequence_length_including_zero"])
    )[1:]
    tasks = []
    for profile in profiles:
        tasks.append((
            profile.name,
            profile.bus_load_multipliers,
            placements[0][0],
            ZERO,
            float(config["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        ))
        for branches, far in placements:
            for tap in tuple(dict.fromkeys((*postzero, far))):
                tasks.append((
                    profile.name,
                    profile.bus_load_multipliers,
                    branches,
                    tap,
                    float(config["time_limit_seconds"]),
                    RELATIVE_GAP_TOLERANCE,
                ))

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
    records = []
    for alpha, profile in zip(alphas, profiles):
        zero = by_key[(profile.name, placements[0][0], ZERO)]
        zero_pass = _complete_ac_pass(zero)
        zero_infeasible = _zero_infeasibility_certificate(zero)
        for branches, far in placements:
            tap_rows = {
                tap: by_key[(profile.name, branches, tap)]
                for tap in tuple(dict.fromkeys((*postzero, far)))
            }
            feasible = tuple(
                tap for tap in postzero if _complete_ac_pass(tap_rows[tap])
            )
            far_row = tap_rows[far]
            far_pass = _complete_ac_pass(far_row)
            best_early = min(
                (float(tap_rows[tap]["objective"]) for tap in feasible),
                default=math.inf,
            )
            far_objective = (
                float(far_row["objective"]) if far_pass else math.inf
            )
            early_advantage = (
                (best_early - far_objective) / best_early
                if math.isfinite(best_early) and math.isfinite(far_objective)
                else None
            )
            zero_advantage = (
                (float(zero["objective"]) - far_objective)
                / float(zero["objective"])
                if zero_pass and math.isfinite(far_objective)
                else None
            )
            first8_count = sum(tap in feasible for tap in postzero[:8])
            far_angle = 2.5 * max(abs(value) for value in far)
            gate = (
                far_pass
                and far_angle >= float(config["minimum_far_angle_degrees"])
                and first8_count
                >= int(config["minimum_feasible_first8_postzero"])
                and len(feasible)
                >= int(config["minimum_feasible_first16_postzero"])
                and early_advantage is not None
                and early_advantage
                >= float(config["minimum_far_advantage_over_best_early"])
                and (
                    zero_infeasible
                    or (
                        zero_advantage is not None
                        and zero_advantage
                        >= float(
                            config[
                                "minimum_far_advantage_over_zero_when_zero_feasible"
                            ]
                        )
                    )
                )
            )
            records.append({
                "alpha": alpha,
                "profile": profile.to_record(),
                "pst_branch_indices": list(branches),
                "far_tap_vector": list(far),
                "far_angle_degrees": far_angle,
                "zero_ac": zero,
                "far_ac": far_row,
                "zero_pass": zero_pass,
                "zero_infeasibility_certificate": zero_infeasible,
                "feasible_first8_count": first8_count,
                "feasible_first16_count": len(feasible),
                "feasible_first16_taps": [list(tap) for tap in feasible],
                "best_early_objective": (
                    best_early if math.isfinite(best_early) else None
                ),
                "far_advantage_over_best_early": early_advantage,
                "far_advantage_over_zero": zero_advantage,
                "training_gate_pass": gate,
            })
    eligible = tuple(row for row in records if row["training_gate_pass"])
    selected = (
        min(
            eligible,
            key=lambda row: (
                row["alpha"],
                -row["far_advantage_over_best_early"],
                row["pst_branch_indices"],
            ),
        )
        if eligible else None
    )
    result = {
        "schema_version": "case14_13tap_joint_boundary_ac_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if selected else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "candidate_records": records,
        "selected_candidate": selected,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in rows
        ),
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": {
            "scope": "TRAINING_AC_ONLY",
            "formal_v3_created": False,
            "formal_truth_opened": False,
            "master_received_training_truth": False,
            "cartesian_tap_domain_materialized": False,
        },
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
        "selected_candidate": (
            {
                "alpha": selected["alpha"],
                "pst_branch_indices": selected["pst_branch_indices"],
                "far_tap_vector": selected["far_tap_vector"],
                "far_advantage_over_best_early": (
                    selected["far_advantage_over_best_early"]
                ),
                "far_advantage_over_zero": selected["far_advantage_over_zero"],
            }
            if selected else None
        ),
        "worker_failure_count": result["worker_failure_count"],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
