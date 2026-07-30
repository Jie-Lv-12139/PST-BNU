#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
)
from pst_decomp.pglib_small_case_matrix import run_named_publication_matrix


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT / "experiments/case118_full13_m_trajectory_gate_preregistration.json"
)
FULL_OUTPUT = (
    ROOT
    / "results/experiments/case118_full13_m_trajectory_benchmark_v1.json"
)
REPORT_OUTPUT = FULL_OUTPUT.with_suffix(".md")
GATE_OUTPUT = (
    ROOT / "results/experiments/case118_full13_m_trajectory_gate_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _load_registration() -> dict[str, object]:
    registration = json.loads(
        PREREGISTRATION.read_text(encoding="utf-8")
    )
    if registration["status"] != "FROZEN_BEFORE_TRAJECTORY_GATE":
        raise ValueError("case118 full-domain trajectory gate is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case118 full-domain gate source drifted: {path}"
            )
    return registration


def _run(registration: dict[str, object]):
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
        scenario_parallel_workers=1,
        scenario_parallel_backend="sequential",
        ac_solver_threads_per_worker=int(
            algorithm["ac_solver_threads_per_worker"]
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
    if FULL_OUTPUT.exists() or REPORT_OUTPUT.exists() or GATE_OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite a case118 full-domain trajectory artifact"
        )
    registration = _load_registration()
    result = _run(registration)
    FULL_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    FULL_OUTPUT.write_text(result.to_json(), encoding="utf-8")
    REPORT_OUTPUT.write_text(
        render_pglib_publication_benchmark_report(result),
        encoding="utf-8",
    )

    if len(result.rows) != 1 or result.rows[0].method != "M":
        raise ValueError("case118 trajectory gate requires exactly one M row")
    row = result.rows[0]
    cuts = row.cuts_by_family_dict
    thresholds = registration["decision_thresholds"]
    finite_interval = (
        math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.lower_bound <= row.upper_bound
    )
    checks = {
        "case_and_domain_identity": (
            result.case == "pglib_opf_case118_ieee"
            and result.pst_count == 4
            and all(domain == tuple(range(-6, 7)) for domain in result.tap_domains)
            and result.pst_on_cycle
        ),
        "zero_direct_tap_cost": result.direct_tap_cost == 0.0,
        "factorized_selector": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 52
            and not row.active_path_materialized_tap_vectors
            and row.cartesian_tap_vector_count == 28561
        ),
        "finite_ordered_interval": finite_interval,
        "trajectory_gap": (
            finite_interval
            and row.gap_percent
            <= float(thresholds["maximum_gap_percent"])
        ),
        "minimum_lower_bound": (
            finite_interval
            and row.lower_bound
            >= float(thresholds["minimum_lower_bound"])
        ),
        "nonzero_selected_tap": any(value != 0 for value in row.tap_vector),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": (
            row.integrated_kocuk_luo_status == "PASS"
        ),
        "complete_cglp_created": cuts.get("cglp", 0) >= 1,
        "complete_dual_frontier": (
            row.dual_backed_leaves + row.certified_infeasible_leaves > 0
            and row.missing_dual_leaves == 0
        ),
        "original_ac_physical": (
            row.ac_balance_residual <= 1e-6
            and row.max_limit_violation <= 1e-6
        ),
        "no_worker_failure": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "nonenumerative_access": (
            row.full_oracle_and_reference_tap_fraction
            <= float(thresholds["maximum_combined_access_fraction"])
        ),
        "master_reused": (
            row.master_model_build_count <= 1
            and row.master_logical_solve_count
            >= row.master_reoptimization_count
        ),
    }
    passed = all(checks.values())
    gate = {
        "schema_version": "case118_full13_m_trajectory_gate_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_FORMAL_M_PREREGISTRATION" if passed else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "checks": checks,
        "trajectory_summary": {
            "row_status": row.status,
            "tap_vector": list(row.tap_vector),
            "lower_bound": row.lower_bound,
            "upper_bound": row.upper_bound,
            "gap_percent": row.gap_percent,
            "strict_luo_status": row.strict_luo_status,
            "integrated_kocuk_luo_status": (
                row.integrated_kocuk_luo_status
            ),
            "termination_reason": row.termination_reason,
            "wall_seconds": row.wall_seconds,
            "master_iterations": row.master_iterations,
            "scenario_oracle_calls": row.scenario_oracle_calls,
            "unique_tap_vectors_evaluated": (
                row.unique_tap_vectors_evaluated
            ),
            "combined_tap_access": (
                row.full_oracle_and_reference_distinct_taps
            ),
            "combined_tap_access_fraction": (
                row.full_oracle_and_reference_tap_fraction
            ),
            "dual_backed_leaves": row.dual_backed_leaves,
            "certified_infeasible_leaves": (
                row.certified_infeasible_leaves
            ),
            "missing_dual_leaves": row.missing_dual_leaves,
            "cuts_by_family": cuts,
            "ac_balance_residual": row.ac_balance_residual,
            "max_limit_violation": row.max_limit_violation,
            "master_model_build_count": row.master_model_build_count,
            "master_logical_solve_count": row.master_logical_solve_count,
            "master_reoptimization_count": row.master_reoptimization_count,
        },
        "full_benchmark_path": str(FULL_OUTPUT.relative_to(ROOT)),
        "full_benchmark_sha256": _sha256(FULL_OUTPUT),
        "report_path": str(REPORT_OUTPUT.relative_to(ROOT)),
        "report_sha256": _sha256(REPORT_OUTPUT),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
    }
    _write_json(GATE_OUTPUT, gate)
    print(json.dumps({
        "gate_output": str(GATE_OUTPUT.relative_to(ROOT)),
        "screen_result": gate["screen_result"],
        "checks": checks,
        "trajectory_summary": gate["trajectory_summary"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
