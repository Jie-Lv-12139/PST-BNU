#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT, build_case14_study
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    build_matpower_perspective_root_floor,
)
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_perspective_compatibility_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_perspective_compatibility_training_v1.json"
)


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 order-two perspective-root-floor compatibility screen."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _failure_record(exc: PerspectiveSolverFailure, wall_seconds: float) -> dict:
    cause = exc.__cause__
    return {
        "status": "SOLVER_FAILURE",
        "wall_seconds": wall_seconds,
        "failure_type": type(exc).__name__,
        "failure_message": str(exc),
        "cause_type": type(cause).__name__ if cause is not None else None,
        "cause_message": str(cause) if cause is not None else None,
    }


def _floor_record(floor, wall_seconds: float) -> dict:
    numerical_profiles = sorted({
        str(cut.numerical_profile)
        for cut in floor.cuts
    })
    return {
        "status": floor.status,
        "wall_seconds": wall_seconds,
        "floor_value": float(floor.floor_value),
        "anchor_count": int(floor.anchor_count),
        "cut_count": int(floor.cut_count),
        "selector_width": int(floor.selector_width),
        "selector_block_sizes": list(floor.selector_block_sizes),
        "max_dual_objective_gap": float(floor.max_dual_objective_gap),
        "numerical_profiles": numerical_profiles,
    }


def _write_checkpoint(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    args = _parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite compatibility screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if (
        registration["status"]
        != "PREREGISTERED_TRAINING_NUMERICAL_COMPATIBILITY_SCREEN"
    ):
        raise ValueError("case14 perspective compatibility registration is inactive")
    for source in (
        registration["retired_scenario_input"],
        registration["physical_training_input"],
        *registration["source_freeze"],
    ):
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    retired = json.loads(
        (ROOT / registration["retired_scenario_input"]["path"]).read_text(
            encoding="utf-8"
        )
    )
    scenario_names = tuple(str(name) for name in retired["scenario_names"])
    factor_rows = tuple(
        tuple(float(value) for value in row)
        for row in retired["bus_load_multiplier_rows"]
    )
    if len(scenario_names) != len(factor_rows):
        raise ValueError("retired V2 scenario names and factor rows do not align")

    started = time.perf_counter()
    placement_records = []
    checkpoint = {
        "schema_version": (
            "case14_13tap_zero_infeasible_perspective_compatibility_training_v1"
        ),
        "status": "PARTIAL_RUNNING_TRAINING_ONLY",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "retired_v2_scenario_fingerprint": retired["scenario_set_fingerprint"],
        "placement_records": placement_records,
        "information_firewall": {
            "scope": "TRAINING_NUMERICAL_COMPATIBILITY_ONLY",
            "formal_v2_retired": True,
            "formal_v3_created": False,
            "master_received_screen_results": False,
            "formal_ac_truth_read": False,
            "cartesian_tap_domain_materialized": False,
        },
    }
    for registered_placement in registration["placements"]:
        branches = tuple(
            int(value) for value in registered_placement["pst_branch_indices"]
        )
        scenario_records = []
        placement_record = {
            "pst_branch_indices": list(branches),
            "far_tap_vector": list(registered_placement["far_tap_vector"]),
            "preregistered_physical_advantage": float(
                registered_placement["physical_advantage"]
            ),
            "scenario_records": scenario_records,
            "placement_pass": False,
        }
        placement_records.append(placement_record)
        for scenario_name, factors in zip(scenario_names, factor_rows):
            study = apply_bus_load_multipliers(
                build_case14_study(branches),
                factors,
            )
            scenario_started = time.perf_counter()
            try:
                floor = build_matpower_perspective_root_floor(
                    study,
                    bounds=build_matpower_root_bounds(study),
                    core_weight=float(registration["algorithm"]["core_weight"]),
                    anchor_interaction_order=int(
                        registration["algorithm"]["anchor_interaction_order"]
                    ),
                )
                record = _floor_record(
                    floor,
                    time.perf_counter() - scenario_started,
                )
            except PerspectiveSolverFailure as exc:
                record = _failure_record(
                    exc,
                    time.perf_counter() - scenario_started,
                )
            scenario_records.append({"scenario_name": scenario_name} | record)
            checkpoint["wall_seconds"] = time.perf_counter() - started
            _write_checkpoint(output, checkpoint)
        placement_record["placement_pass"] = all(
            row["status"] == "PASS" for row in scenario_records
        )
        checkpoint["wall_seconds"] = time.perf_counter() - started
        _write_checkpoint(output, checkpoint)

    eligible = [
        row for row in placement_records if row["placement_pass"]
    ]
    selected = (
        max(
            eligible,
            key=lambda row: row["preregistered_physical_advantage"],
        )
        if eligible else None
    )
    checkpoint.update({
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "POSITIVE_COMPATIBLE_PLACEMENT" if selected is not None else "NO_GO"
        ),
        "selected_candidate": (
            {
                "pst_branch_indices": selected["pst_branch_indices"],
                "far_tap_vector": selected["far_tap_vector"],
                "preregistered_physical_advantage": (
                    selected["preregistered_physical_advantage"]
                ),
            }
            if selected is not None else None
        ),
        "wall_seconds": time.perf_counter() - started,
        "claim_status": "PARTIAL_NOT_COMPLETE",
    })
    if not math.isfinite(float(checkpoint["wall_seconds"])):
        raise ValueError("compatibility screen produced a non-finite wall time")
    _write_checkpoint(output, checkpoint)
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": checkpoint["screen_result"],
        "selected_candidate": checkpoint["selected_candidate"],
        "placement_pass": {
            str(row["pst_branch_indices"]): row["placement_pass"]
            for row in placement_records
        },
        "wall_seconds": checkpoint["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
