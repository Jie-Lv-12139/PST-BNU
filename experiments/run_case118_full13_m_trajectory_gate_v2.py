#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import run_case118_full13_m_trajectory_gate as v1
from pst_decomp.pglib_small_case_matrix import run_named_publication_matrix


ROOT = Path(__file__).resolve().parents[1]
AMENDMENT = (
    ROOT
    / "experiments/case118_full13_m_trajectory_gate_execution_amendment_v2.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_amendment() -> dict[str, object]:
    amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
    if amendment["status"] != "FROZEN_EXECUTION_AMENDMENT_V2":
        raise ValueError("case118 trajectory execution amendment is inactive")
    for source in amendment["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case118 trajectory amendment source drifted: {path}"
            )
    return amendment


def _run_amended(registration: dict[str, object]):
    algorithm = registration["algorithm"]
    return run_named_publication_matrix(
        "case118",
        tap_values=tuple(range(-6, 7)),
        pst_count=4,
        methods=("M",),
        scenario_load_multipliers=(1.0,),
        total_variation_radius=0.0,
        max_spatial_nodes=int(algorithm["max_spatial_nodes"]),
        require_branching_certificate=False,
        placement_reference_artifact=(
            ROOT / registration["case"]["placement_reference_path"]
        ),
        comparison_core_budget=int(algorithm["comparison_core_budget"]),
        luo_max_wall_seconds=float(algorithm["luo_wall_seconds"]),
        luo_relative_gap_tolerance=float(
            algorithm["relative_gap_tolerance"]
        ),
        oracle_ac_time_limit_seconds=float(
            algorithm["oracle_ac_time_limit_seconds"]
        ),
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
        spatial_continuation_wall_fraction=float(
            algorithm["spatial_continuation_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            algorithm["partition_reference_max_rounds"]
        ),
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            algorithm["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=float(
            algorithm["leaf_artificial_penalty"]
        ),
        leaf_local_parametric_obbt_max_targets=0,
        leaf_local_parametric_obbt_wall_fraction=0.4,
        luo_initial_tap_policy="zero_tap_then_master",
    )


def main() -> int:
    amendment = _load_amendment()
    if amendment["resource_equivalence"] != {
        "active_scenario_count": 1,
        "comparison_core_budget": 4,
        "derived_workers": 1,
        "derived_backend": "sequential",
        "derived_ac_threads_per_worker": 4,
    }:
        raise ValueError("case118 trajectory resource equivalence drifted")
    v1._run = _run_amended
    return v1.main()


if __name__ == "__main__":
    raise SystemExit(main())
