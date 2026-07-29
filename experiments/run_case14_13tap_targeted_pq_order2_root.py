#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from experiments.case14_independent_pq_ac_support import (
    build_case14_independent_pq_study,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    build_matpower_perspective_root_floor,
)
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_targeted_pq_order2_root_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_targeted_pq_order2_root_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            payload,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )


def _failure_record(
    exc: PerspectiveSolverFailure,
    wall_seconds: float,
) -> dict[str, object]:
    cause = exc.__cause__
    return {
        "status": "SOLVER_FAILURE",
        "wall_seconds": wall_seconds,
        "failure_type": type(exc).__name__,
        "failure_message": str(exc),
        "cause_type": type(cause).__name__ if cause is not None else None,
        "cause_message": str(cause) if cause is not None else None,
    }


def _floor_record(floor, wall_seconds: float) -> dict[str, object]:
    return {
        "status": floor.status,
        "wall_seconds": wall_seconds,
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


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 targeted-P/Q order-two root compatibility gate."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite targeted P/Q root result: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORDER2_ROOT":
        raise ValueError("case14 targeted P/Q root registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    profile_spec = registration["factor_only_profile"]
    profile_path = ROOT / profile_spec["path"]
    if _sha256(profile_path) != profile_spec["sha256"]:
        raise ValueError("case14 targeted P/Q factor-only profile drifted")
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    if (
        profile["status"] != "FROZEN_TRAINING_ROOT_PROFILE"
        or profile["profile_name"] != profile_spec["profile_name"]
        or profile["pst_branch_indices"] != profile_spec["pst_branch_indices"]
    ):
        raise ValueError("case14 targeted P/Q root profile identity drifted")
    profile_firewall = profile["information_firewall"]
    if not (
        profile_firewall["training_only"]
        and not profile_firewall["contains_screened_tap_truth"]
        and not profile_firewall["contains_screened_objective"]
        and not profile_firewall["contains_ac_state"]
        and not profile_firewall["contains_master_bound"]
    ):
        raise ValueError("case14 targeted P/Q root profile firewall drifted")

    branches = tuple(int(value) for value in profile["pst_branch_indices"])
    active = tuple(
        float(value) for value in profile["active_load_multipliers"]
    )
    reactive = tuple(
        float(value) for value in profile["reactive_load_multipliers"]
    )
    study = build_case14_independent_pq_study(
        branches,
        active,
        reactive,
    )
    algorithm = registration["algorithm"]
    started = time.perf_counter()
    try:
        floor = build_matpower_perspective_root_floor(
            study,
            bounds=build_matpower_root_bounds(study),
            core_weight=float(algorithm["core_weight"]),
            anchor_interaction_order=int(
                algorithm["anchor_interaction_order"]
            ),
        )
        floor_record = _floor_record(
            floor,
            time.perf_counter() - started,
        )
    except PerspectiveSolverFailure as exc:
        floor_record = _failure_record(
            exc,
            time.perf_counter() - started,
        )

    structure = registration["structural_gate"]
    structural_pass = (
        floor_record["status"] != "SOLVER_FAILURE"
        and floor_record["anchor_count"] == structure["expected_anchor_count"]
        and floor_record["cut_count"] == structure["expected_cut_count"]
        and floor_record["selector_width"]
        == structure["expected_selector_width"]
        and floor_record["selector_block_sizes"]
        == structure["expected_selector_block_sizes"]
        and floor_record["anchor_count"]
        < registration["pst"]["cartesian_size_metadata_only"]
    )
    dual_pass = (
        floor_record["status"] == "PASS"
        and math.isfinite(float(floor_record["floor_value"]))
        and float(floor_record["max_dual_objective_gap"])
        <= float(algorithm["maximum_dual_objective_gap"])
    )
    passed = structural_pass and dual_pass
    result = {
        "schema_version": (
            "case14_13tap_targeted_pq_order2_root_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_FORMAL_SCENARIO_PREREGISTRATION" if passed else "NO_GO"
        ),
        "factor_only_profile": profile_spec,
        "algorithm": algorithm,
        "floor": floor_record,
        "structural_pass": structural_pass,
        "strict_dual_pass": dual_pass,
        "noncartesian_pass": structural_pass,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    _write(output, result)
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "structural_pass": structural_pass,
        "strict_dual_pass": dual_pass,
        "floor": floor_record,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
