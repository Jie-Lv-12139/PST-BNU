#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.pglib_small_case_matrix import (
    run_named_publication_matrix,
    write_named_publication_matrix,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case57_pst4_13tap_v4_spatial_closure_repair_preregistration.json"
)
ARTIFACT_SUFFIX = (
    "case57-pst4-tap13-v4-spatial-repair36000s-cert60-gap2pct-core4"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / f"pglib_case57_pst4_comparators_{ARTIFACT_SUFFIX}.json"
)
REPORT = OUTPUT.with_suffix(".md")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_SPATIAL_CLOSURE_REPAIR":
        raise ValueError("case57 spatial closure repair is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case57 spatial repair source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case57 spatial repair runner drifted")
    return registration


def main() -> int:
    registration = _load_registration()
    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError("refusing to overwrite case57 spatial repair output")
    algorithm = registration["algorithm"]
    result = run_named_publication_matrix(
        "case57",
        tap_values=tuple(range(-6, 7)),
        pst_count=4,
        methods=("M",),
        scenario_load_multipliers=(1.0,),
        total_variation_radius=0.0,
        max_spatial_nodes=int(algorithm["max_spatial_nodes"]),
        require_branching_certificate=True,
        placement_reference_artifact=(
            ROOT / registration["physical_scope"]["placement_reference_artifact"]
        ),
        comparison_core_budget=int(algorithm["comparison_core_budget"]),
        luo_max_wall_seconds=float(algorithm["total_wall_seconds"]),
        luo_relative_gap_tolerance=float(
            algorithm["relative_gap_tolerance"]
        ),
        oracle_ac_time_limit_seconds=float(
            algorithm["oracle_ac_time_limit_seconds"]
        ),
        scenario_parallel_workers=1,
        scenario_parallel_backend="sequential",
        ac_solver_threads_per_worker=int(algorithm["primary_solver_threads"]),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(algorithm["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(
            algorithm["perspective_obbt_wall_fraction"]
        ),
        perspective_anchor_interaction_order=int(
            algorithm["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=int(
            algorithm["fractional_reanchor_interaction_order"]
        ),
        fractional_reanchor_max_rounds=int(
            algorithm["fractional_reanchor_max_rounds"]
        ),
        spatial_continuation_wall_fraction=float(
            algorithm["spatial_continuation_wall_fraction"]
        ),
        branching_certificate_wall_fraction=float(
            algorithm["branching_certificate_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            algorithm["partition_reference_max_rounds"]
        ),
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            algorithm["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=float(algorithm["leaf_artificial_penalty"]),
        leaf_local_parametric_obbt_max_targets=0,
        luo_initial_tap_policy="zero_tap_then_master",
    )
    raw_path, report_path = write_named_publication_matrix(
        "case57",
        result,
        artifact_suffix=ARTIFACT_SUFFIX,
    )
    if Path(raw_path).resolve() != OUTPUT.resolve():
        raise ValueError("case57 spatial repair JSON path drifted")
    if Path(report_path).resolve() != REPORT.resolve():
        raise ValueError("case57 spatial repair report path drifted")
    print(raw_path)
    print(report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
