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
    ROOT / "experiments" / "case14_13tap_joint_boundary_root_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_joint_boundary_root_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Selected case14 joint-boundary order-two root gate."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite root gate: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_ORDER2_ROOT_GATE":
        raise ValueError("case14 joint-boundary root registration is inactive")
    for source in (
        registration["selected_ac_input"],
        *registration["source_freeze"],
    ):
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    ac_result = json.loads(
        (ROOT / registration["selected_ac_input"]["path"]).read_text(
            encoding="utf-8"
        )
    )
    selected = ac_result["selected_candidate"]
    expected = registration["selected_ac_input"]
    if (
        float(selected["alpha"]) != float(expected["alpha"])
        or selected["pst_branch_indices"] != expected["pst_branch_indices"]
        or selected["far_tap_vector"] != expected["far_tap_vector"]
    ):
        raise ValueError("selected case14 AC candidate drifted")
    factors = tuple(
        float(value)
        for value in selected["profile"]["bus_load_multipliers"]
    )
    branches = tuple(int(value) for value in selected["pst_branch_indices"])
    study = apply_bus_load_multipliers(build_case14_study(branches), factors)
    started = time.perf_counter()
    floor_record = None
    failure_record = None
    try:
        floor = build_matpower_perspective_root_floor(
            study,
            bounds=build_matpower_root_bounds(study),
            core_weight=float(registration["algorithm"]["core_weight"]),
            anchor_interaction_order=int(
                registration["algorithm"]["anchor_interaction_order"]
            ),
        )
        floor_record = {
            "status": floor.status,
            "floor_value": float(floor.floor_value),
            "anchor_count": int(floor.anchor_count),
            "cut_count": int(floor.cut_count),
            "selector_width": int(floor.selector_width),
            "selector_block_sizes": list(floor.selector_block_sizes),
            "max_dual_objective_gap": float(floor.max_dual_objective_gap),
            "numerical_profiles": sorted({
                str(cut.numerical_profile) for cut in floor.cuts
            }),
        }
    except PerspectiveSolverFailure as exc:
        cause = exc.__cause__
        failure_record = {
            "failure_type": type(exc).__name__,
            "failure_message": str(exc),
            "cause_type": type(cause).__name__ if cause is not None else None,
            "cause_message": str(cause) if cause is not None else None,
        }
    wall_seconds = time.perf_counter() - started
    passed = (
        floor_record is not None
        and floor_record["status"] == "PASS"
        and math.isfinite(floor_record["floor_value"])
        and floor_record["max_dual_objective_gap"] <= 1e-4
    )
    result = {
        "schema_version": "case14_13tap_joint_boundary_root_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_COMPATIBLE_CANDIDATE" if passed else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "selected_ac_input": registration["selected_ac_input"],
        "floor": floor_record,
        "failure": failure_record,
        "wall_seconds": wall_seconds,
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
        "floor": floor_record,
        "failure": failure_record,
        "wall_seconds": wall_seconds,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
