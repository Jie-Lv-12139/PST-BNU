#!/usr/bin/env python3
from __future__ import annotations

import json
import math
import time
from pathlib import Path

from run_case118_api_pst2_13tap_order1_root import (
    PROFILE,
    _failure_record,
    _sha256,
    _study,
)
from run_case118_api_pst2_13tap_order1_scale_audit import (
    _floor_record,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_api_pst2_13tap_order2_root_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_api_pst2_13tap_order2_root_training_v1.json"
)


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _load_registration() -> tuple[dict[str, object], dict[str, object]]:
    registration = json.loads(
        PREREGISTRATION.read_text(encoding="utf-8")
    )
    if registration["status"] != "FROZEN_BEFORE_ORDER2_ROOT":
        raise ValueError("case118 API order-two root registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case118 API order-two source drifted: {path}")
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    firewall = profile["information_firewall"]
    if not (
        profile["status"] == "FROZEN_FACTOR_ONLY_ROOT_PROFILE"
        and firewall["only_case_identity_domain_and_placement"]
        and not firewall["contains_screened_tap_truth"]
        and not firewall["contains_screened_objective"]
        and not firewall["contains_screened_bound"]
        and not firewall["contains_ac_state"]
        and not firewall["contains_formal_scenario"]
    ):
        raise ValueError("case118 API order-two profile firewall drifted")
    return registration, profile


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case118 API two-PST order-two Clarabel root."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite case118 API order-two root: {output}"
        )

    registration, profile = _load_registration()
    study = _study(profile)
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
        "status" not in floor_record
        and floor_record["anchor_count"] == structure["expected_anchor_count"]
        and floor_record["cut_count"] == structure["expected_cut_count"]
        and floor_record["selector_width"]
        == structure["expected_selector_width"]
        and floor_record["selector_block_sizes"]
        == structure["expected_selector_block_sizes"]
    )
    scale_dual_pass = (
        "max_dual_relative_gap" in floor_record
        and math.isfinite(float(floor_record["floor_value"]))
        and floor_record["scale_rejected_cut_count"] == 0
        and float(floor_record["max_anchor_dual_dominance_relative"])
        <= float(algorithm["maximum_anchor_dual_dominance_relative"])
        and set(floor_record["solver_statuses"]).issubset(SOLVED_STATUSES)
    )
    passed = structural_pass and scale_dual_pass
    result = {
        "schema_version": "case118_api_pst2_13tap_order2_root_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_FORMAL_SCENARIO_PREREGISTRATION" if passed else "NO_GO"
        ),
        "profile_path": str(PROFILE.relative_to(ROOT)),
        "profile_sha256": _sha256(PROFILE),
        "algorithm": algorithm,
        "floor": floor_record,
        "structural_pass": structural_pass,
        "scale_aware_dual_pass": scale_dual_pass,
        "fractional_anchor_count": (
            floor_record.get("anchor_count", 0)
        ),
        "fixed_tap_oracle_calls": 0,
        "master_call_count": 0,
        "formal_scenario_count": 0,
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
        "scale_aware_dual_pass": scale_dual_pass,
        "floor": floor_record,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
