#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_structured_pressure_profiles,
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
    ROOT / "experiments"
    / "case14_13tap_bounded_structured_ac_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_bounded_structured_ac_training_v1.json"
)


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(
        description="Bounded structured-load case14 AC funnel."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _ac_summary(row: dict) -> dict:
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
    args = _parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite bounded screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_BOUNDED_STRUCTURED_AC_SCREEN":
        raise ValueError("case14 bounded structured registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    profile_config = registration["profile_family"]
    network = load_case14_network()
    generated = build_structured_pressure_profiles(
        network,
        load_scales=tuple(profile_config["load_scales"]),
        redistribution_amplitudes=tuple(
            profile_config["redistribution_amplitudes"]
        ),
        target_bus_sets=tuple(
            tuple(row) for row in profile_config["target_bus_sets"]
        ),
    )
    profiles = tuple(
        profile
        for profile in generated
        if min(profile.bus_load_multipliers)
        >= float(profile_config["minimum_bus_multiplier"])
        and max(profile.bus_load_multipliers)
        <= float(profile_config["maximum_bus_multiplier"])
    )
    if len(profiles) != int(profile_config["generated_profile_count"]):
        raise ValueError("bounded structured profile count drifted")

    placements = []
    for row in registration["placements_and_far_sentinels"]:
        branches = tuple(int(value) for value in row["pst_branch_indices"])
        base_far = tuple(int(value) for value in row["base_far_tap_vector"])
        far_taps = (
            (base_far, tuple(-value for value in base_far))
            if row["evaluate_both_signs"] else (base_far,)
        )
        placements.append((branches, far_taps))

    stage1 = registration["stage1_sentinel_screen"]
    first_branches = placements[0][0]
    sentinel_tasks = []
    for profile in profiles:
        sentinel_tasks.append((
            profile.name,
            profile.bus_load_multipliers,
            first_branches,
            ZERO,
            float(stage1["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        ))
        for branches, far_taps in placements:
            for far in far_taps:
                sentinel_tasks.append((
                    profile.name,
                    profile.bus_load_multipliers,
                    branches,
                    far,
                    float(stage1["time_limit_seconds"]),
                    RELATIVE_GAP_TOLERANCE,
                ))
    if len(sentinel_tasks) != int(stage1["registered_ac_call_count"]):
        raise ValueError("bounded structured sentinel call count drifted")

    started = time.perf_counter()
    sentinel_rows = _parallel_ac(tuple(sentinel_tasks), int(args.workers))
    sentinel_by_key = {
        (
            row["profile_name"],
            tuple(row["pst_branch_indices"]),
            tuple(row["tap_vector"]),
        ): row
        for row in sentinel_rows
    }
    profile_by_name = {profile.name: profile for profile in profiles}
    sentinel_records = []
    raw_candidates = []
    for profile in profiles:
        zero = sentinel_by_key[(profile.name, first_branches, ZERO)]
        zero_pass = _complete_ac_pass(zero)
        zero_infeasible = _zero_infeasibility_certificate(zero)
        multiplier_min = min(profile.bus_load_multipliers)
        multiplier_max = max(profile.bus_load_multipliers)
        multiplier_ratio = multiplier_max / multiplier_min
        for branches, far_taps in placements:
            for far in far_taps:
                far_row = sentinel_by_key[(profile.name, branches, far)]
                far_pass = _complete_ac_pass(far_row)
                zero_advantage = (
                    (
                        float(zero["objective"]) - float(far_row["objective"])
                    ) / float(zero["objective"])
                    if zero_pass and far_pass else None
                )
                retain_eligible = (
                    far_pass
                    and (
                        zero_infeasible
                        or (
                            zero_advantage is not None
                            and zero_advantage
                            >= float(
                                stage1[
                                    "minimum_zero_relative_improvement_for_retention"
                                ]
                            )
                        )
                    )
                )
                record = {
                    "profile_name": profile.name,
                    "profile_factor_sha256": profile.factor_sha256,
                    "load_scale": profile.load_scale,
                    "multiplier_min": multiplier_min,
                    "multiplier_max": multiplier_max,
                    "multiplier_ratio": multiplier_ratio,
                    "pst_branch_indices": list(branches),
                    "far_tap_vector": list(far),
                    "zero_ac": _ac_summary(zero),
                    "far_ac": _ac_summary(far_row),
                    "zero_pass": zero_pass,
                    "zero_infeasibility_certificate": zero_infeasible,
                    "far_pass": far_pass,
                    "far_advantage_over_zero": zero_advantage,
                    "retention_eligible": retain_eligible,
                }
                sentinel_records.append(record)
                if retain_eligible:
                    raw_candidates.append((record, zero, far_row))

    zero_feasible = sorted(
        (
            item for item in raw_candidates
            if item[0]["zero_pass"]
        ),
        key=lambda item: (
            -item[0]["far_advantage_over_zero"],
            item[0]["multiplier_ratio"],
            item[0]["profile_name"],
            item[0]["pst_branch_indices"],
            item[0]["far_tap_vector"],
        ),
    )[:int(stage1["retained_zero_feasible_count"])]
    zero_infeasible = sorted(
        (
            item for item in raw_candidates
            if item[0]["zero_infeasibility_certificate"]
        ),
        key=lambda item: (
            item[0]["multiplier_ratio"],
            float(item[2]["objective"]),
            item[0]["profile_name"],
            item[0]["pst_branch_indices"],
            item[0]["far_tap_vector"],
        ),
    )[:int(stage1["retained_zero_infeasible_count"])]
    retained = tuple((*zero_feasible, *zero_infeasible))

    stage2 = registration["stage2_early_master_screen"]
    postzero = _early_master_taps(
        int(stage2["sequence_length_including_zero"])
    )[1:]
    early_tasks = tuple(
        (
            record["profile_name"],
            profile_by_name[record["profile_name"]].bus_load_multipliers,
            tuple(record["pst_branch_indices"]),
            tap,
            float(stage1["time_limit_seconds"]),
            RELATIVE_GAP_TOLERANCE,
        )
        for record, _zero, _far in retained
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
    for sentinel, zero, far_row in retained:
        branches = tuple(sentinel["pst_branch_indices"])
        feasible = tuple(
            tap
            for tap in postzero
            if _complete_ac_pass(
                early_by_key[(sentinel["profile_name"], branches, tap)]
            )
        )
        best_tap = min(
            feasible,
            key=lambda tap: float(
                early_by_key[(sentinel["profile_name"], branches, tap)][
                    "objective"
                ]
            ),
            default=None,
        )
        best_early = (
            early_by_key[(sentinel["profile_name"], branches, best_tap)]
            if best_tap is not None else None
        )
        early_advantage = (
            (
                float(best_early["objective"]) - float(far_row["objective"])
            ) / float(best_early["objective"])
            if best_early is not None else None
        )
        mechanism = (
            _candidate_mechanism(best_early, far_row, network)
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
            "profile": profile_by_name[sentinel["profile_name"]].to_record(),
            "zero_ac": zero,
            "far_ac": far_row,
            "far_angle_degrees": far_angle,
            "feasible_first8_count": first8_count,
            "feasible_first16_count": len(feasible),
            "feasible_first16_taps": [list(tap) for tap in feasible],
            "early_ac_rows": [
                early_by_key[(sentinel["profile_name"], branches, tap)]
                for tap in postzero
            ],
            "best_early_tap": list(best_tap) if best_tap is not None else None,
            "best_early_objective": (
                float(best_early["objective"])
                if best_early is not None else None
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
                row["profile_name"],
                row["pst_branch_indices"],
                row["far_tap_vector"],
            ),
        )
        if passing else None
    )
    all_rows = (*sentinel_rows, *early_rows)
    result = {
        "schema_version": "case14_13tap_bounded_structured_ac_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if selected else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "profile_count": len(profiles),
        "sentinel_ac_call_count": len(sentinel_rows),
        "early_ac_call_count": len(early_rows),
        "sentinel_records": sentinel_records,
        "retained_candidate_count": len(retained),
        "final_records": final_records,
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
        "profile_count": result["profile_count"],
        "retained_candidate_count": result["retained_candidate_count"],
        "selected_candidate": (
            {
                "profile_name": selected["profile_name"],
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
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
