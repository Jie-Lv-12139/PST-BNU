#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from case14_dc_congestion_support import solve_dc_opf
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    load_case14_network,
)
from run_case14_13tap_zero_infeasible_partition_loadability_audit import (
    _fixed_phase_bounds,
    _loadability_threshold,
)


SOURCE = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_partition_loadability_audit_v2.json"
)
SOURCE_SHA256 = (
    "97a7f7c3e01317d69947eab9c04674238072805623b910a95c595ed047cd858f"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_sparse_path_dc_refinement_v1.json"
)
MINIMUM_FAR_OVER_BOUNDARY_LOADABILITY_GAIN = 0.005
STRESS_INTERVAL_FRACTION = 0.35


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _path_taps(
    source_tap: tuple[int, ...],
) -> tuple[tuple[int, tuple[int, ...]], ...]:
    amplitude = max(map(abs, source_tap))
    if amplitude != 6:
        raise ValueError("sparse source tap must have maximum amplitude six")
    rows = []
    for level in range(1, 7):
        tap = tuple(
            int(round(level * value / amplitude))
            for value in source_tap
        )
        if not rows or rows[-1][1] != tap:
            rows.append((level, tap))
    return tuple(rows)


def _scaled(
    factors: tuple[float, ...],
    scale: float,
) -> tuple[float, ...]:
    return tuple(scale * value for value in factors)


def _candidate_key(row: dict[str, object]) -> tuple[object, ...]:
    return (
        float(row["positive_load_multiplier_ratio"]),
        -float(row["far_over_boundary_loadability_gain"]),
        tuple(row["recipient_buses"]),
        float(row["transfer_share"]),
        tuple(row["selected_far_tap_vector"]),
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Refine the frozen case14 sparse four-PST directions over their "
            "six-point amplitude paths."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite path refinement: {output}")
    if _sha256(SOURCE) != SOURCE_SHA256:
        raise ValueError("case14 sparse-loadability source drifted")

    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    if (
        source["status"]
        != "TRAINING_DC_LOADABILITY_ONLY_NOT_AC_NOT_CLOSURE"
        or source["counts"]["dc_solver_failure_count"] != 0
        or source["counts"]["sparse_projection_failure_count"] != 0
    ):
        raise ValueError("case14 sparse-loadability source is not eligible")

    case = load_case14_network()
    started = time.perf_counter()
    dc_solve_count = 0
    dc_solver_failure_count = 0
    records = []
    for candidate in source["retained_candidates"]:
        branches = tuple(int(value) for value in candidate["pst_branch_indices"])
        spatial = tuple(
            float(value)
            for value in candidate["spatial_active_load_multipliers"]
        )
        source_tap = tuple(int(value) for value in candidate["far_tap_vector"])
        path_rows = []
        for amplitude, tap in _path_taps(source_tap):
            threshold, _limit, solves, failures = _loadability_threshold(
                case,
                spatial,
                phase_bounds_deg=_fixed_phase_bounds(branches, tap),
            )
            dc_solve_count += solves
            dc_solver_failure_count += failures
            path_rows.append({
                "amplitude": amplitude,
                "tap_vector": list(tap),
                "maximum_absolute_tap": max(map(abs, tap)),
                "dc_loadability": threshold,
            })
        finite_rows = [
            row for row in path_rows
            if row["dc_loadability"] is not None
        ]
        near_rows = [
            row for row in finite_rows
            if int(row["maximum_absolute_tap"]) < 4
        ]
        far_rows = [
            row for row in finite_rows
            if int(row["maximum_absolute_tap"]) >= 4
        ]
        best_near = max(
            near_rows,
            key=lambda row: float(row["dc_loadability"]),
            default=None,
        )
        best_far = max(
            far_rows,
            key=lambda row: float(row["dc_loadability"]),
            default=None,
        )
        zero_threshold = float(candidate["zero_dc_loadability"])
        boundary = max(
            zero_threshold,
            (
                float(best_near["dc_loadability"])
                if best_near is not None
                else -math.inf
            ),
        )
        far_threshold = (
            float(best_far["dc_loadability"])
            if best_far is not None
            else None
        )
        gain = (
            (far_threshold - boundary) / boundary
            if far_threshold is not None and boundary > 0.0
            else None
        )
        passed = (
            best_far is not None
            and gain is not None
            and gain >= MINIMUM_FAR_OVER_BOUNDARY_LOADABILITY_GAIN
        )
        stress_scale = (
            boundary
            + STRESS_INTERVAL_FRACTION * (far_threshold - boundary)
            if passed and far_threshold is not None
            else None
        )
        stress_zero_status = None
        stress_far_status = None
        stress_far_loading = None
        stress_near_statuses: list[dict[str, object]] = []
        if stress_scale is not None and best_far is not None:
            active = _scaled(spatial, stress_scale)
            zero = solve_dc_opf(case, active)
            far = solve_dc_opf(
                case,
                active,
                phase_bounds_deg=_fixed_phase_bounds(
                    branches,
                    tuple(best_far["tap_vector"]),
                ),
            )
            dc_solve_count += 2
            stress_zero_status = zero.status
            stress_far_status = far.status
            stress_far_loading = far.maximum_loading_ratio
            for row in near_rows:
                near = solve_dc_opf(
                    case,
                    active,
                    phase_bounds_deg=_fixed_phase_bounds(
                        branches,
                        tuple(row["tap_vector"]),
                    ),
                )
                dc_solve_count += 1
                stress_near_statuses.append({
                    "tap_vector": row["tap_vector"],
                    "status": near.status,
                })
            passed = (
                passed
                and zero.status == "INFEASIBLE"
                and far.status == "OPTIMAL"
                and all(
                    row["status"] == "INFEASIBLE"
                    for row in stress_near_statuses
                )
            )

        records.append({
            "profile_sha256": candidate["profile_sha256"],
            "recipient_buses": candidate["recipient_buses"],
            "transfer_share": candidate["transfer_share"],
            "spatial_active_load_multipliers": list(spatial),
            "positive_load_multiplier_ratio": (
                candidate["positive_load_multiplier_ratio"]
            ),
            "pst_branch_indices": list(branches),
            "source_sparse_tap_vector": list(source_tap),
            "path_rows": path_rows,
            "zero_dc_loadability": zero_threshold,
            "best_near_row": best_near,
            "best_far_row": best_far,
            "boundary_dc_loadability": boundary,
            "far_over_boundary_loadability_gain": gain,
            "stress_active_load_scale": stress_scale,
            "stress_active_load_multipliers": (
                list(_scaled(spatial, stress_scale))
                if stress_scale is not None
                else None
            ),
            "stress_zero_dc_status": stress_zero_status,
            "stress_far_dc_status": stress_far_status,
            "stress_far_dc_maximum_loading_ratio": stress_far_loading,
            "stress_near_dc_statuses": stress_near_statuses,
            "selected_far_tap_vector": (
                best_far["tap_vector"] if best_far is not None else None
            ),
            "path_gate_pass": passed,
        })

    eligible = [row for row in records if row["path_gate_pass"]]
    selected = min(eligible, key=_candidate_key) if eligible else None
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_sparse_path_dc_refinement_v1"
        ),
        "status": "GO_ORIGINAL_AC_PREREGISTRATION" if selected else "NO_GO",
        "source": {
            "path": str(SOURCE.relative_to(ROOT)),
            "sha256": SOURCE_SHA256,
        },
        "gate": {
            "near_definition": "maximum absolute tap below four",
            "far_definition": "maximum absolute tap at least four",
            "minimum_far_over_boundary_loadability_gain": (
                MINIMUM_FAR_OVER_BOUNDARY_LOADABILITY_GAIN
            ),
            "stress_interval_fraction": STRESS_INTERVAL_FRACTION,
            "stress_zero_requirement": "exact DC INFEASIBLE",
            "stress_near_requirement": "every same-direction near tap exact DC INFEASIBLE",
            "stress_far_requirement": "fixed-tap DC OPTIMAL",
        },
        "candidate_records": records,
        "selected_candidate": selected,
        "counts": {
            "candidate_count": len(records),
            "eligible_candidate_count": len(eligible),
            "dc_solve_count": dc_solve_count,
            "dc_solver_failure_count": dc_solver_failure_count,
        },
        "information_firewall": {
            "training_dc_only": True,
            "original_ac_called": False,
            "formal_scenario_created": False,
            "master_may_run": False,
            "cartesian_tap_domain_expanded": False,
        },
        "wall_seconds": time.perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "status": result["status"],
        "counts": result["counts"],
        "selected_candidate": (
            None
            if selected is None
            else {
                "recipient_buses": selected["recipient_buses"],
                "transfer_share": selected["transfer_share"],
                "pst_branch_indices": selected["pst_branch_indices"],
                "selected_far_tap_vector": (
                    selected["selected_far_tap_vector"]
                ),
                "stress_active_load_scale": (
                    selected["stress_active_load_scale"]
                ),
                "far_over_boundary_loadability_gain": (
                    selected["far_over_boundary_loadability_gain"]
                ),
            }
        ),
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected else 2


if __name__ == "__main__":
    raise SystemExit(main())
