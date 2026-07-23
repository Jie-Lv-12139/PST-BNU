#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT, build_case14_study
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import build_matpower_perspective_root_floor
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_qv_order2_compatibility_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_qv_order2_compatibility_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _matches_controls(row: dict, expected: dict) -> bool:
    controls = row["controls"]
    return all(
        math.isclose(
            float(controls[key]),
            float(value),
            rel_tol=0.0,
            abs_tol=1e-12,
        )
        for key, value in expected.items()
    )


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
        description="Case14 Q/V endpoint order-two compatibility screen."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite compatibility screen: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_ORDER2_COMPATIBILITY":
        raise ValueError("case14 Q/V order-two registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    ac_path = ROOT / registration["ac_training_input"]["path"]
    if _sha256(ac_path) != registration["ac_training_input"]["sha256"]:
        raise ValueError("case14 Q/V AC training input drifted")
    ac_result = json.loads(ac_path.read_text(encoding="utf-8"))
    stage1 = ac_result["stage1_records"]

    started = time.perf_counter()
    records: list[dict] = []
    checkpoint = {
        "schema_version": "case14_13tap_qv_order2_compatibility_training_v1",
        "status": "PARTIAL_RUNNING_TRAINING_ONLY",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "candidate_records": records,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
    }
    for candidate in registration["candidates"]:
        matches = [
            row for row in stage1
            if _matches_controls(row, candidate["controls"])
        ]
        if len(matches) != 1:
            raise ValueError(f"candidate match count drifted: {candidate['name']}")
        source = matches[0]
        if source["profile"]["factor_sha256"] != candidate["factor_sha256"]:
            raise ValueError(f"candidate factor drifted: {candidate['name']}")
        if not source["stage1_pass"] and (
            source["zero_ac"]["physical_status"] != "PASS"
            or source["far_ac"]["physical_status"] != "PASS"
        ):
            raise ValueError(f"candidate lost AC physical status: {candidate['name']}")

        branches = tuple(int(v) for v in registration["pst_branch_indices"])
        factors = tuple(
            float(v) for v in source["profile"]["bus_load_multipliers"]
        )
        study = apply_bus_load_multipliers(build_case14_study(branches), factors)
        candidate_started = time.perf_counter()
        try:
            floor = build_matpower_perspective_root_floor(
                study,
                bounds=build_matpower_root_bounds(study),
                core_weight=float(registration["algorithm"]["core_weight"]),
                anchor_interaction_order=int(
                    registration["algorithm"]["anchor_interaction_order"]
                ),
            )
            floor_record = _floor_record(
                floor,
                time.perf_counter() - candidate_started,
            )
        except PerspectiveSolverFailure as exc:
            floor_record = _failure_record(
                exc,
                time.perf_counter() - candidate_started,
            )
        strict_pass = (
            floor_record["status"] == "PASS"
            and math.isfinite(float(floor_record["floor_value"]))
            and float(floor_record["max_dual_objective_gap"])
            <= float(registration["algorithm"]["max_dual_objective_gap"])
        )
        records.append({
            "name": candidate["name"],
            "profile_name": source["profile"]["name"],
            "factor_sha256": source["profile"]["factor_sha256"],
            "far_advantage_over_zero": source["far_advantage_over_zero"],
            "positive_load_multiplier_ratio": (
                source["positive_load_multiplier_ratio"]
            ),
            "strict_pass": strict_pass,
            "floor": floor_record,
        })
        checkpoint["wall_seconds"] = time.perf_counter() - started
        _write(output, checkpoint)

    eligible = [row for row in records if row["strict_pass"]]
    selected = (
        max(eligible, key=lambda row: row["far_advantage_over_zero"])
        if eligible else None
    )
    checkpoint.update({
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "POSITIVE_COMPATIBLE_ENDPOINT" if selected is not None else "NO_GO"
        ),
        "selected_candidate": selected,
        "wall_seconds": time.perf_counter() - started,
    })
    _write(output, checkpoint)
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": checkpoint["screen_result"],
        "selected_candidate": (
            selected["name"] if selected is not None else None
        ),
        "candidate_status": {
            row["name"]: {
                "status": row["floor"]["status"],
                "strict_pass": row["strict_pass"],
                "max_dual_objective_gap": row["floor"].get(
                    "max_dual_objective_gap"
                ),
            }
            for row in records
        },
        "wall_seconds": checkpoint["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
