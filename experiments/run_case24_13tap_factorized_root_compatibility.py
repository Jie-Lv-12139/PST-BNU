#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    build_matpower_perspective_root_floor,
)
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure
from run_case24_13tap_restoration_ac_funnel import (
    ROOT,
    _build_study,
    _reactive_factors,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case24_13tap_factorized_root_compatibility_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case24_13tap_factorized_root_compatibility_v1.json"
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
        "local_copy_count": int(floor.local_copy_count),
        "max_dual_objective_gap": float(floor.max_dual_objective_gap),
        "numerical_profiles": sorted({
            str(cut.numerical_profile) for cut in floor.cuts
        }),
        "cut_solver_statuses": sorted({
            str(cut.solver_status) for cut in floor.cuts
        }),
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Run the frozen non-Cartesian factorized perspective-root gate "
            "for the RTS-24 two-PST 13-position case."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite factorized root result: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_FACTORIZED_ROOT":
        raise ValueError("case24 factorized-root registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    ac_path = ROOT / registration["physical_ac_source"]["path"]
    if _sha256(ac_path) != registration["physical_ac_source"]["sha256"]:
        raise ValueError("case24 physical AC source drifted")
    ac_result = json.loads(ac_path.read_text(encoding="utf-8"))
    if ac_result["status"] != "GO_STRICT_ORDER2_ROOT":
        raise ValueError("case24 physical AC source lost its frozen GO label")
    selected = ac_result["selected_case"]
    expected = registration["selected_case"]
    for key in (
        "candidate_id",
        "pst_branch_indices",
        "load_scale",
        "reactive_elasticity",
        "admission_mode",
    ):
        if selected[key] != expected[key]:
            raise ValueError(f"case24 selected case drifted: {key}")

    transfer = tuple(
        float(value)
        for value in registration["transfer_only_active_factors"]
    )
    active = tuple(
        float(expected["load_scale"]) * value for value in transfer
    )
    reactive = _reactive_factors(
        active,
        float(expected["reactive_elasticity"]),
    )
    branches = tuple(int(value) for value in expected["pst_branch_indices"])
    study = _build_study(branches, active, reactive)
    layout = study.selector_layout
    algorithm = registration["algorithm"]
    interaction_order = int(algorithm["anchor_interaction_order"])
    expected_anchor_count = 1 + sum(layout.block_sizes)
    if (
        interaction_order != 1
        or tuple(layout.block_sizes) != (13, 13)
        or layout.width != 26
        or study.tap_vector_count != 169
        or study.tap_cost((0, 0)) != 0.0
    ):
        raise ValueError("case24 factorized root semantics drifted")

    started = time.perf_counter()
    try:
        floor = build_matpower_perspective_root_floor(
            study,
            bounds=build_matpower_root_bounds(study),
            core_weight=float(algorithm["core_weight"]),
            anchor_interaction_order=interaction_order,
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

    dual_pass = (
        floor_record["status"] == "PASS"
        and math.isfinite(float(floor_record["floor_value"]))
        and float(floor_record["max_dual_objective_gap"])
        <= float(algorithm["max_dual_objective_gap"])
    )
    nonenumeration_pass = (
        floor_record.get("selector_width") == 26
        and floor_record.get("selector_block_sizes") == [13, 13]
        and floor_record.get("anchor_count") == expected_anchor_count
        and floor_record.get("cut_count") == expected_anchor_count
        and expected_anchor_count < study.tap_vector_count
        and interaction_order == len(layout.block_sizes) - 1
    )
    result = {
        "schema_version": (
            "case24_13tap_factorized_root_compatibility_v1"
        ),
        "status": (
            "GO_M_PREREGISTRATION"
            if dual_pass and nonenumeration_pass
            else "NO_GO"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "physical_ac_source": registration["physical_ac_source"],
        "selected_case": expected,
        "study_profile_sha256": study.network.source_sha256,
        "tap_domain": {
            "pst_count": 2,
            "positions_per_pst": 13,
            "cartesian_size_metadata_only": study.tap_vector_count,
            "cartesian_domain_expanded": False,
            "selector_encoding": "factorized_per_pst_one_hot",
            "selector_width": layout.width,
            "selector_block_sizes": list(layout.block_sizes),
        },
        "semantic_correction": registration["semantic_correction"],
        "algorithm": algorithm,
        "expected_factorized_anchor_count": expected_anchor_count,
        "root_floor": floor_record,
        "strict_dual_pass": dual_pass,
        "nonenumeration_pass": nonenumeration_pass,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_ROOT_GATE_ONLY_NOT_CLOSURE",
        "wall_seconds": time.perf_counter() - started,
    }
    _write(output, result)
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "status": result["status"],
        "strict_dual_pass": dual_pass,
        "nonenumeration_pass": nonenumeration_pass,
        "root_floor": floor_record,
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if result["status"] == "GO_M_PREREGISTRATION" else 2


if __name__ == "__main__":
    raise SystemExit(main())
