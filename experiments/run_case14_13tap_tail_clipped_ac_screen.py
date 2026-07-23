#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    Case14PressureProfile,
    ROOT,
    load_case14_network,
)
from run_case14_13tap_congestion_training import (
    _candidate_mechanism,
    _parallel_ac,
)
from run_case14_13tap_zero_infeasible_early_master_width_screen import (
    _early_master_taps,
)
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    RELATIVE_GAP_TOLERANCE,
    ZERO,
    _complete_ac_pass,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT / "experiments" / "case14_13tap_tail_clipped_ac_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_tail_clipped_ac_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build_profiles(registration: dict) -> tuple[Case14PressureProfile, ...]:
    source = json.loads(
        (ROOT / registration["source_anchor"]["path"]).read_text(
            encoding="utf-8"
        )
    )
    anchor_record = source["anchor"]
    if (
        anchor_record["factor_sha256"]
        != registration["source_anchor"]["anchor_factor_sha256"]
    ):
        raise ValueError("tail-clipped anchor factor hash drifted")
    anchor = tuple(
        float(value) for value in anchor_record["bus_load_multipliers"]
    )
    loads = tuple(float(bus.pd_mw) for bus in load_case14_network().buses)
    target_total = sum(load * factor for load, factor in zip(loads, anchor))
    profiles = []
    family = registration["profile_family"]
    for lower in family["lower_clip_grid"]:
        for upper in family["upper_clip_grid"]:
            clipped = tuple(
                min(float(upper), max(float(lower), factor))
                for factor in anchor
            )
            scale = target_total / sum(
                load * factor for load, factor in zip(loads, clipped)
            )
            factors = tuple(scale * factor for factor in clipped)
            profiles.append(Case14PressureProfile(
                name=(
                    f"tail_clipped_lower{float(lower):.2f}_"
                    f"upper{float(upper):.2f}"
                ),
                load_scale=target_total / sum(loads),
                bus_load_multipliers=factors,
                source="tail_clipped_mechanism_preserving_pressure",
            ))
    if len(profiles) != int(family["profile_count"]):
        raise ValueError("tail-clipped profile count drifted")
    return tuple(profiles)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Tail-clipped case14 physical and early-master AC funnel."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite tail-clipped screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_TAIL_CLIPPED_AC_FUNNEL":
        raise ValueError("case14 tail-clipped registration is inactive")
    if (
        _sha256(ROOT / registration["source_anchor"]["path"])
        != registration["source_anchor"]["sha256"]
    ):
        raise ValueError("tail-clipped source anchor artifact drifted")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    profiles = _build_profiles(registration)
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
    stage1 = registration["stage1_sentinel_screen"]
    tasks = []
    for profile in profiles:
        tasks.append((
            profile.name,
            profile.bus_load_multipliers,
            placements[0][0],
            ZERO,
            float(stage1["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        ))
        for branches, far_taps in placements:
            for far in far_taps:
                tasks.append((
                    profile.name,
                    profile.bus_load_multipliers,
                    branches,
                    far,
                    float(stage1["time_limit_seconds"]),
                    RELATIVE_GAP_TOLERANCE,
                ))
    if len(tasks) != int(stage1["registered_call_count"]):
        raise ValueError("tail-clipped sentinel call count drifted")

    started = time.perf_counter()
    sentinel_rows = _parallel_ac(tuple(tasks), int(args.workers))
    by_key = {
        (
            row["profile_name"],
            tuple(row["pst_branch_indices"]),
            tuple(row["tap_vector"]),
        ): row
        for row in sentinel_rows
    }
    profile_by_name = {profile.name: profile for profile in profiles}
    eligible = []
    sentinel_records = []
    for profile in profiles:
        zero = by_key[(profile.name, placements[0][0], ZERO)]
        zero_pass = _complete_ac_pass(zero)
        zero_infeasible = _zero_infeasibility_certificate(zero)
        multiplier_min = min(profile.bus_load_multipliers)
        multiplier_max = max(profile.bus_load_multipliers)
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
                retain = (
                    far_pass
                    and (
                        zero_infeasible
                        or (
                            advantage is not None
                            and advantage
                            >= float(
                                stage1[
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
                    "multiplier_ratio": multiplier_max / multiplier_min,
                    "pst_branch_indices": list(branches),
                    "far_tap_vector": list(far),
                    "zero_ac": zero,
                    "far_ac": far_row,
                    "zero_pass": zero_pass,
                    "zero_infeasibility_certificate": zero_infeasible,
                    "far_pass": far_pass,
                    "far_advantage_over_zero": advantage,
                    "retention_eligible": retain,
                }
                sentinel_records.append(record)
                if retain:
                    eligible.append(record)
    retained = tuple(sorted(
        eligible,
        key=lambda row: (
            0 if row["zero_pass"] else 1,
            -(
                row["far_advantage_over_zero"]
                if row["far_advantage_over_zero"] is not None else 0.0
            ),
            row["multiplier_ratio"],
            row["profile"]["name"],
            row["pst_branch_indices"],
            row["far_tap_vector"],
        ),
    )[:int(stage1["retained_candidate_count"])])

    stage2 = registration["stage2_early_master_screen"]
    postzero = _early_master_taps(
        int(stage2["sequence_length_including_zero"])
    )[1:]
    early_tasks = tuple(
        (
            row["profile"]["name"],
            row["profile"]["bus_load_multipliers"],
            tuple(row["pst_branch_indices"]),
            tap,
            float(stage1["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        )
        for row in retained
        for tap in postzero
    )
    early_rows = _parallel_ac(early_tasks, int(args.workers))
    early_by_key = {
        (
            row["profile_name"],
            tuple(row["pst_branch_indices"]),
            tuple(row["tap_vector"]),
        ): row
        for row in early_rows
    }
    final_records = []
    network = load_case14_network()
    for sentinel in retained:
        name = sentinel["profile"]["name"]
        branches = tuple(sentinel["pst_branch_indices"])
        feasible = tuple(
            tap for tap in postzero
            if _complete_ac_pass(early_by_key[(name, branches, tap)])
        )
        best_tap = min(
            feasible,
            key=lambda tap: float(
                early_by_key[(name, branches, tap)]["objective"]
            ),
            default=None,
        )
        best_early = (
            early_by_key[(name, branches, best_tap)]
            if best_tap is not None else None
        )
        early_advantage = (
            (
                float(best_early["objective"])
                - float(sentinel["far_ac"]["objective"])
            ) / float(best_early["objective"])
            if best_early is not None else None
        )
        mechanism = (
            _candidate_mechanism(
                best_early,
                sentinel["far_ac"],
                network,
            )
            if best_early is not None else None
        )
        first8_count = sum(tap in feasible for tap in postzero[:8])
        far_angle = 2.5 * max(abs(value) for value in sentinel["far_tap_vector"])
        gate = (
            far_angle >= float(stage2["minimum_far_angle_degrees"])
            and first8_count >= int(stage2["minimum_feasible_first8_postzero"])
            and len(feasible) >= int(stage2["minimum_feasible_first16_postzero"])
            and early_advantage is not None
            and early_advantage
            >= float(stage2["minimum_far_advantage_over_best_early"])
            and (
                sentinel["zero_infeasibility_certificate"]
                or (
                    sentinel["far_advantage_over_zero"] is not None
                    and sentinel["far_advantage_over_zero"]
                    >= float(
                        stage2[
                            "minimum_far_advantage_over_zero_when_zero_feasible"
                        ]
                    )
                )
            )
            and mechanism is not None
            and mechanism["economic_redispatch"]
            and mechanism["material_loop_flow_transfer"]
        )
        final_records.append({
            **sentinel,
            "far_angle_degrees": far_angle,
            "feasible_first8_count": first8_count,
            "feasible_first16_count": len(feasible),
            "feasible_first16_taps": [list(tap) for tap in feasible],
            "early_ac_rows": [
                early_by_key[(name, branches, tap)] for tap in postzero
            ],
            "best_early_tap": list(best_tap) if best_tap else None,
            "best_early_objective": (
                float(best_early["objective"]) if best_early else None
            ),
            "far_advantage_over_best_early": early_advantage,
            "mechanism_against_best_early": mechanism,
            "training_gate_pass": gate,
        })
    passing = tuple(row for row in final_records if row["training_gate_pass"])
    selected = (
        min(
            passing,
            key=lambda row: (
                row["multiplier_ratio"],
                -row["far_advantage_over_best_early"],
                row["profile"]["name"],
                row["pst_branch_indices"],
                row["far_tap_vector"],
            ),
        )
        if passing else None
    )
    all_rows = (*sentinel_rows, *early_rows)
    result = {
        "schema_version": "case14_13tap_tail_clipped_ac_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if selected else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "profiles": [profile.to_record() for profile in profiles],
        "sentinel_records": sentinel_records,
        "retained_candidate_count": len(retained),
        "final_records": final_records,
        "selected_candidate": selected,
        "sentinel_ac_call_count": len(sentinel_rows),
        "early_ac_call_count": len(early_rows),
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
        "retained_candidate_count": len(retained),
        "selected_candidate": (
            {
                "profile_name": selected["profile"]["name"],
                "pst_branch_indices": selected["pst_branch_indices"],
                "far_tap_vector": selected["far_tap_vector"],
                "multiplier_min": selected["multiplier_min"],
                "multiplier_max": selected["multiplier_max"],
                "multiplier_ratio": selected["multiplier_ratio"],
                "far_advantage_over_zero": selected["far_advantage_over_zero"],
                "far_advantage_over_best_early": (
                    selected["far_advantage_over_best_early"]
                ),
            }
            if selected else None
        ),
        "worker_failure_count": result["worker_failure_count"],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected else 2


if __name__ == "__main__":
    raise SystemExit(main())
