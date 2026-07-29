#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_perspective import (
    build_matpower_perspective_root_floor,
)
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_api_pst2_13tap_order1_root_preregistration.json"
)
PROFILE = (
    ROOT / "experiments/case118_api_pst2_13tap_root_profile_v1.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_api_pst2_13tap_order1_root_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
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
        "solver_statuses": sorted({
            str(cut.solver_status) for cut in floor.cuts
        }),
    }


def _load_inputs() -> tuple[dict[str, object], dict[str, object]]:
    registration = json.loads(
        PREREGISTRATION.read_text(encoding="utf-8")
    )
    if registration["status"] != "FROZEN_BEFORE_ORDER1_ROOT":
        raise ValueError("case118 API order-one root registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case118 API root source drifted: {path}")
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    if profile["status"] != "FROZEN_FACTOR_ONLY_ROOT_PROFILE":
        raise ValueError("case118 API factor-only root profile is inactive")
    firewall = profile["information_firewall"]
    if not (
        firewall["training_only"]
        and firewall["only_case_identity_domain_and_placement"]
        and not firewall["contains_screened_tap_truth"]
        and not firewall["contains_screened_objective"]
        and not firewall["contains_screened_bound"]
        and not firewall["contains_ac_state"]
        and not firewall["contains_master_incumbent"]
        and not firewall["contains_formal_scenario"]
    ):
        raise ValueError("case118 API root profile firewall drifted")
    return registration, profile


def _study(profile: dict[str, object]) -> MatpowerPSTCase:
    network = load_pglib_case(ROOT / profile["source_path"])
    if (
        network.name != profile["case"]
        or network.dataset_version != profile["dataset_version"]
        or network.source_sha256 != profile["source_sha256"]
    ):
        raise ValueError("case118 API root network identity drifted")
    branches = tuple(int(value) for value in profile["pst_branch_indices"])
    domains = tuple(
        tuple(int(value) for value in domain)
        for domain in profile["tap_domains"]
    )
    steps = tuple(float(value) for value in profile["tap_step_degrees"])
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(branch, domain, step)
            for branch, domain, step in zip(branches, domains, steps)
        ),
    )
    if study.tap_vector_count != profile["cartesian_size_metadata_only"]:
        raise ValueError("case118 API root tap-domain size drifted")
    if study.tap_cost((0, 0)) != 0.0:
        raise ValueError("case118 API root requires zero direct tap cost")
    return study


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case118 API two-PST order-one Clarabel root gate."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite case118 API order-one root: {output}"
        )

    registration, profile = _load_inputs()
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
        floor_record["status"] != "SOLVER_FAILURE"
        and floor_record["anchor_count"] == structure["expected_anchor_count"]
        and floor_record["cut_count"] == structure["expected_cut_count"]
        and floor_record["selector_width"]
        == structure["expected_selector_width"]
        and floor_record["selector_block_sizes"]
        == structure["expected_selector_block_sizes"]
        and floor_record["anchor_count"]
        < profile["cartesian_size_metadata_only"]
    )
    strict_dual_pass = (
        floor_record["status"] == "PASS"
        and math.isfinite(float(floor_record["floor_value"]))
        and float(floor_record["max_dual_objective_gap"])
        <= float(algorithm["maximum_dual_objective_gap"])
    )
    passed = structural_pass and strict_dual_pass
    result = {
        "schema_version": (
            "case118_api_pst2_13tap_order1_root_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_ORDER2_ROOT_PREREGISTRATION" if passed else "NO_GO"
        ),
        "profile_path": str(PROFILE.relative_to(ROOT)),
        "profile_sha256": _sha256(PROFILE),
        "algorithm": algorithm,
        "floor": floor_record,
        "structural_pass": structural_pass,
        "strict_dual_pass": strict_dual_pass,
        "noncartesian_anchor_pass": structural_pass,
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
        "strict_dual_pass": strict_dual_pass,
        "floor": floor_record,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
