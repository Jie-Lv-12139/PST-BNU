from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path

from pst_decomp.matpower_cut_transfer import (
    build_matpower_matched_cut_family_transfer_matrix,
    render_matpower_matched_cut_family_transfer_matrix,
)
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


TRUTH = Path(
    "results/experiments/"
    "pglib_case14_pst4_comparators_transfer-pst4-tap3-b1-prescreen.json"
)
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--anchor-order", type=int, default=2)
    parser.add_argument("--fractional-reanchor-order", type=int)
    parser.add_argument("--max-iterations", type=int, default=12)
    parser.add_argument("--max-wall-seconds", type=float, default=900.0)
    parser.add_argument("--reference-rounds", type=int, default=12)
    parser.add_argument("--ac-threads", type=int, default=4)
    parser.add_argument(
        "--obbt-solver-name",
        choices=("CLARABEL", "GUROBI_NATIVE"),
        default="GUROBI_NATIVE",
    )
    parser.add_argument("--obbt-solver-threads", type=int, default=1)
    parser.add_argument(
        "--require-branching-certificate",
        action=argparse.BooleanOptionalAction,
        default=False,
    )
    parser.add_argument(
        "--branching-certificate-wall-fraction",
        type=float,
        default=0.25,
    )
    parser.add_argument(
        "--artifact-suffix",
        default="order2-distributed-gate24",
    )
    args = parser.parse_args()
    raw_output = Path(
        "results/experiments/"
        "pglib_case14_pst4_matched_cut_transfer_matrix_"
        f"{args.artifact_suffix}.json"
    )
    report_output = raw_output.with_suffix(".md")
    study = build_named_publication_study(
        "case14",
        pst_count=4,
        tap_values=(-1, 0, 1),
        placement_time_limit_seconds=60.0,
    ).study
    truth_payload = json.loads(TRUTH.read_text(encoding="utf-8"))
    truth_audit = truth_payload["truth_tap_audit"]
    if (
        truth_audit["status"] != "PASS"
        or truth_audit["coverage_status"] != "COMPLETE"
        or not truth_audit["tap_identity_certified"]
    ):
        raise RuntimeError("case14 matched matrix requires complete B1 truth")
    truth_rows = tuple(
        (tuple(row["tap_vector"]), float(row["upper_bound"]))
        for row in truth_audit["tap_rows"]
    )
    if len(truth_rows) != study.tap_vector_count:
        raise RuntimeError("case14 B1 truth domain has the wrong size")

    result = solve_matpower_luo_decomposition(
        study,
        method="M",
        relative_gap_tolerance=1e-8,
        max_iterations=args.max_iterations,
        max_wall_seconds=args.max_wall_seconds,
        oracle_ac_time_limit_seconds=60.0,
        max_spatial_nodes=127,
        perspective_obbt_wall_fraction=0.5,
        perspective_anchor_interaction_order=args.anchor_order,
        fractional_reanchor_interaction_order=(
            args.fractional_reanchor_order
        ),
        spatial_continuation_wall_fraction=0.25,
        parametric_obbt_variable_names=tuple(
            name
            for device in study.pst_devices
            for name in (
                f"cij_{device.branch_index}",
                f"sij_{device.branch_index}",
            )
        ),
        require_branching_certificate=args.require_branching_certificate,
        branching_certificate_wall_fraction=(
            args.branching_certificate_wall_fraction
        ),
        initial_tap_vector=(0, 0, 0, 0),
        partition_reference_max_rounds=args.reference_rounds,
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=0.4,
        leaf_artificial_penalty=1e6,
        scenario_parallel_workers=1,
        scenario_parallel_backend="sequential",
        ac_solver_threads_per_worker=args.ac_threads,
        obbt_solver_name=args.obbt_solver_name,
        obbt_solver_threads=args.obbt_solver_threads,
    )
    fractional_order = (
        min(
            args.anchor_order,
            len(study.selector_layout.block_sizes) - 1,
        )
        if args.fractional_reanchor_order is None
        else args.fractional_reanchor_order
    )
    expected_fractional = 1 + sum(
        math.prod(
            study.selector_layout.block_sizes[index]
            for index in block_indices
        )
        for order in range(1, fractional_order + 1)
        for block_indices in itertools.combinations(
            range(len(study.selector_layout.block_sizes)),
            order,
        )
    )
    print({
        "algorithm_status": result.status,
        "termination_reason": result.termination_reason,
        "full_oracles": len(frozenset(result.evaluated_tap_vectors)),
        "reference_rounds": result.partition_reference_round_count,
        "reference_failures": result.partition_reference_failure_count,
        "selection_failures": (
            result.partition_reference_selection_failure_count
        ),
        "selection_fallbacks": (
            result.partition_reference_selection_fallback_count
        ),
        "reference_failure_reasons": (
            result.partition_reference_failure_reasons
        ),
        "selection_failure_reasons": (
            result.partition_reference_selection_failure_reasons
        ),
        "selection_fallback_reasons": (
            result.partition_reference_selection_fallback_reasons
        ),
        "baseline_cuts": result.partition_baseline_master_cut_count,
        "dual_reference_cuts": result.partition_pareto_master_cut_count,
        "fractional_cuts": (
            result.partition_fractional_reanchor_master_cut_count
        ),
        "expected_fractional_cuts": expected_fractional,
        "fractional_reanchor_interaction_order": (
            result.partition_fractional_reanchor_interaction_order
        ),
        "perspective_anchor_interaction_order": (
            result.perspective_anchor_interaction_order
        ),
        "perspective_anchor_count": result.perspective_anchor_count,
        "parametric_obbt_cut_count": result.parametric_obbt_cut_count,
        "perspective_obbt_solver_failures": (
            result.perspective_obbt_solver_failure_count
        ),
        "perspective_obbt_time_limits": (
            result.perspective_obbt_time_limit_count
        ),
        "obbt_solver_name": result.obbt_solver_name,
        "obbt_solver_threads": result.obbt_solver_threads,
        "obbt_model_build_count": result.obbt_model_build_count,
        "obbt_native_reoptimizations": (
            result.obbt_native_reoptimization_count
        ),
        "branching_certificate_status": (
            result.branching_certificate_status
        ),
        "branching_certificate_solved_nodes": (
            result.branching_certificate_solved_nodes
        ),
        "branching_certificate_runtime_seconds": (
            result.certificate_runtime_seconds
        ),
        "full_oracle_and_reference_distinct_taps": (
            result.full_oracle_and_reference_distinct_tap_count
        ),
        "full_oracle_and_reference_tap_fraction": (
            result.full_oracle_and_reference_tap_fraction
        ),
        "wall_seconds": result.wall_seconds,
    })

    matrix = build_matpower_matched_cut_family_transfer_matrix(
        study,
        result,
        tuple(tap for tap, _ in truth_rows),
        truth_objectives=truth_rows,
        max_combined_touch_fraction=0.3,
        require_nonzero_truth_best=True,
        require_branching_certificate=args.require_branching_certificate,
        require_selected_tap_ac_checks=True,
    )
    raw_output.parent.mkdir(parents=True, exist_ok=True)
    raw_output.write_text(matrix.to_json(), encoding="utf-8")
    report_output.write_text(
        render_matpower_matched_cut_family_transfer_matrix(matrix),
        encoding="utf-8",
    )
    print(raw_output)
    print(report_output)


if __name__ == "__main__":
    main()
