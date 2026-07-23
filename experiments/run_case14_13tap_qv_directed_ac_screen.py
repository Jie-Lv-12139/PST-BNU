#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from case14_ac_sensitivity_support import parallel_ac_diagnostics
from case14_qv_direction_support import build_qv_directed_profiles
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network
from run_case14_13tap_congestion_training import _candidate_mechanism
from run_case14_13tap_zero_infeasible_early_master_width_screen import (
    _early_master_taps,
)


PREREGISTRATION = (
    ROOT / "experiments" / "case14_13tap_qv_directed_ac_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_qv_directed_ac_training_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _physical(row: dict, gap: float) -> bool:
    return (
        row["physical_status"] == "PASS"
        and row["objective"] is not None
        and row["relative_gap"] is not None
        and float(row["relative_gap"]) <= gap + 1e-12
        and row["worker_error"] is None
    )


def _positive_load_ratio(profile, network) -> float:
    values = tuple(
        factor
        for bus, factor in zip(network.buses, profile.bus_load_multipliers)
        if bus.pd_mw > 0.0
    )
    return max(values) / min(values)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 Q/V-sensitivity-directed AC funnel."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite Q/V directed screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_QV_DIRECTED_AC_FUNNEL":
        raise ValueError("case14 Q/V directed registration is inactive")
    source_config = registration["source_sensitivity_artifact"]
    source_path = ROOT / source_config["path"]
    if _sha256(source_path) != source_config["sha256"]:
        raise ValueError("case14 Q/V directed sensitivity source drifted")
    for frozen in registration["source_freeze"]:
        if _sha256(ROOT / frozen["path"]) != frozen["sha256"]:
            raise ValueError(f"registered source drifted: {frozen['path']}")
    sensitivity = json.loads(source_path.read_text(encoding="utf-8"))
    if sensitivity["screen_result"] != source_config["required_status"]:
        raise ValueError("case14 Q/V sensitivity map is not positive")
    base = next(
        row for row in sensitivity["profile_records"]
        if row["profile_name"] == "base"
    )
    anchor = tuple(float(value) for value in base["bus_load_multipliers"])
    family = registration["profile_family"]
    network = load_case14_network()
    profiles = build_qv_directed_profiles(
        network,
        anchor,
        bus14_reductions=tuple(family["bus14_reductions"]),
        bus4_reductions=tuple(family["bus4_reductions"]),
        bus6_targets=tuple(family["bus6_targets"]),
    )
    if len(profiles) != int(family["profile_count"]):
        raise ValueError("case14 Q/V directed profile count drifted")
    scope = registration["physical_scope"]
    branches = tuple(scope["pst_branch_indices"])
    far = tuple(scope["far_tap_vector"])
    stage1 = registration["stage1"]
    gap = float(stage1["relative_gap_tolerance"])
    tasks = tuple(
        (
            profile.name,
            profile.bus_load_multipliers,
            branches,
            tap,
            float(stage1["time_limit_seconds"]),
            gap,
        )
        for profile, _controls in profiles
        for tap in (ZERO, far)
    )
    if len(tasks) != int(stage1["ac_call_count"]):
        raise ValueError("case14 Q/V directed stage1 call count drifted")
    started = time.perf_counter()
    stage1_rows = parallel_ac_diagnostics(tasks, int(args.workers))
    by_key = {
        (row["profile_name"], tuple(row["tap_vector"])): row
        for row in stage1_rows
    }
    records = []
    for profile, controls in profiles:
        zero = by_key[(profile.name, ZERO)]
        far_row = by_key[(profile.name, far)]
        both = _physical(zero, gap) and _physical(far_row, gap)
        advantage = (
            (float(zero["objective"]) - float(far_row["objective"]))
            / float(zero["objective"])
            if both else None
        )
        records.append({
            "profile": profile.to_record(),
            "controls": controls,
            "positive_load_multiplier_ratio": _positive_load_ratio(
                profile,
                network,
            ),
            "zero_ac": zero,
            "far_ac": far_row,
            "far_advantage_over_zero": advantage,
            "stage1_pass": (
                advantage is not None
                and advantage >= float(stage1["minimum_far_advantage_over_zero"])
            ),
        })
    retained = tuple(sorted(
        (row for row in records if row["stage1_pass"]),
        key=lambda row: (
            row["positive_load_multiplier_ratio"],
            -row["far_advantage_over_zero"],
            row["profile"]["name"],
        ),
    )[:int(stage1["retained_candidate_count"])])
    stage2 = registration["stage2"]
    postzero = _early_master_taps(
        int(stage2["early_master_sequence_length_including_zero"])
    )[1:]
    early_tasks = tuple(
        (
            row["profile"]["name"],
            tuple(row["profile"]["bus_load_multipliers"]),
            branches,
            tap,
            float(stage1["time_limit_seconds"]),
            gap,
        )
        for row in retained
        for tap in postzero
    )
    if len(early_tasks) > int(stage2["maximum_ac_call_count"]):
        raise ValueError("case14 Q/V directed stage2 call budget drifted")
    early_rows = parallel_ac_diagnostics(early_tasks, int(args.workers))
    early_by_key = {
        (row["profile_name"], tuple(row["tap_vector"])): row
        for row in early_rows
    }
    final = []
    for retained_row in retained:
        name = retained_row["profile"]["name"]
        feasible = tuple(
            tap for tap in postzero if _physical(early_by_key[(name, tap)], gap)
        )
        best_tap = min(
            feasible,
            key=lambda tap: float(early_by_key[(name, tap)]["objective"]),
            default=None,
        )
        best = early_by_key[(name, best_tap)] if best_tap is not None else None
        early_advantage = (
            (float(best["objective"]) - float(retained_row["far_ac"]["objective"]))
            / float(best["objective"])
            if best is not None else None
        )
        mechanism = (
            _candidate_mechanism(best, retained_row["far_ac"], network)
            if best is not None else None
        )
        first8 = sum(tap in feasible for tap in postzero[:8])
        passed = (
            first8 >= int(stage2["minimum_feasible_first8_postzero"])
            and len(feasible) >= int(stage2["minimum_feasible_first16_postzero"])
            and early_advantage is not None
            and early_advantage
            >= float(stage2["minimum_far_advantage_over_best_early"])
            and mechanism is not None
            and mechanism["economic_redispatch"]
            and mechanism["material_loop_flow_transfer"]
        )
        final.append({
            **retained_row,
            "feasible_first8_count": first8,
            "feasible_first16_count": len(feasible),
            "feasible_first16_taps": [list(tap) for tap in feasible],
            "best_early_tap": list(best_tap) if best_tap is not None else None,
            "best_early_objective": float(best["objective"]) if best else None,
            "far_advantage_over_best_early": early_advantage,
            "mechanism_against_best_early": mechanism,
            "early_ac_rows": [early_by_key[(name, tap)] for tap in postzero],
            "training_gate_pass": passed,
        })
    passing = tuple(row for row in final if row["training_gate_pass"])
    selected = (
        min(
            passing,
            key=lambda row: (
                row["positive_load_multiplier_ratio"],
                -row["far_advantage_over_best_early"],
                -row["far_advantage_over_zero"],
                row["profile"]["name"],
            ),
        )
        if passing else None
    )
    all_rows = (*stage1_rows, *early_rows)
    result = {
        "schema_version": "case14_13tap_qv_directed_ac_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if selected else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "stage1_records": records,
        "retained_candidate_count": len(retained),
        "final_records": final,
        "selected_candidate": selected,
        "stage1_ac_call_count": len(stage1_rows),
        "stage2_ac_call_count": len(early_rows),
        "worker_failure_count": sum(row["worker_error"] is not None for row in all_rows),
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
                "controls": selected["controls"],
                "positive_load_multiplier_ratio": selected[
                    "positive_load_multiplier_ratio"
                ],
                "far_advantage_over_zero": selected["far_advantage_over_zero"],
                "far_advantage_over_best_early": selected[
                    "far_advantage_over_best_early"
                ],
            }
            if selected else None
        ),
        "worker_failure_count": result["worker_failure_count"],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected else 2


if __name__ == "__main__":
    raise SystemExit(main())
