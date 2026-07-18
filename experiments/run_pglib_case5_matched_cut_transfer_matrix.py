from __future__ import annotations

from pathlib import Path

from pst_decomp.matpower_acopf import solve_fixed_tap_acopf
from pst_decomp.matpower_cut_transfer import (
    build_matpower_matched_cut_family_transfer_matrix,
    render_matpower_matched_cut_family_transfer_matrix,
)
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


REFERENCE = Path("results/experiments/pglib_case5_pst2_comparators.json")
RAW_OUTPUT = Path(
    "results/experiments/pglib_case5_pst2_matched_cut_transfer_matrix.json"
)
REPORT_OUTPUT = Path(
    "results/experiments/pglib_case5_pst2_matched_cut_transfer_matrix.md"
)


def main() -> None:
    study = build_named_publication_study(
        "case5",
        pst_count=2,
        tap_values=(-1, 0, 1),
        placement_reference_artifact=REFERENCE,
    ).study
    result = solve_matpower_luo_decomposition(
        study,
        method="M",
        relative_gap_tolerance=1e-8,
        max_iterations=12,
        max_wall_seconds=420.0,
        oracle_ac_time_limit_seconds=60.0,
        max_spatial_nodes=255,
        perspective_obbt_wall_fraction=0.5,
        spatial_continuation_wall_fraction=0.25,
        parametric_obbt_variable_names=(
            "cij_5",
            "sij_5",
            "cij_2",
            "sij_2",
        ),
        require_branching_certificate=False,
        initial_tap_vector=(0, 0),
        partition_reference_max_rounds=12,
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=0.4,
        leaf_artificial_penalty=1e6,
    )
    targets = study.tap_vectors()
    expected_fractional = 1 + sum(study.selector_layout.block_sizes)
    family_diagnostics = {
        "status": result.status,
        "termination": result.termination_reason,
        "tap": result.best_tap_vector,
        "partition_failures": result.partition_reference_failure_count,
        "selection_failures": (
            result.partition_reference_selection_failure_count
        ),
        "selection_fallbacks": (
            result.partition_reference_selection_fallback_count
        ),
        "baseline_cuts": result.partition_baseline_master_cut_count,
        "dual_core_cuts": result.partition_pareto_master_cut_count,
        "fractional_cuts": (
            result.partition_fractional_reanchor_master_cut_count
        ),
        "reference_leaf_solves": (
            result.partition_reference_leaf_solve_count
        ),
    }
    print(family_diagnostics)
    if (
        result.status != "PASS"
        or result.partition_reference_failure_count != 0
        or result.partition_reference_selection_failure_count != 0
        or result.partition_reference_selection_fallback_count != 0
        or result.partition_baseline_master_cut_count < 1
        or result.partition_pareto_master_cut_count < 1
        or result.partition_fractional_reanchor_master_cut_count
        != expected_fractional
    ):
        raise RuntimeError("matched cut-transfer full family is incomplete")
    truth_results = tuple(
        solve_fixed_tap_acopf(
            study,
            target,
            time_limit_seconds=60.0,
            relative_gap_tolerance=1e-8,
        )
        for target in targets
    )
    if any(row.status != "OPTIMAL" for row in truth_results):
        raise RuntimeError("matched cut-transfer AC truth is incomplete")
    matrix = build_matpower_matched_cut_family_transfer_matrix(
        study,
        result,
        targets,
        truth_objectives=tuple(
            (row.tap_vector, row.objective) for row in truth_results
        ),
    )
    RAW_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    RAW_OUTPUT.write_text(matrix.to_json(), encoding="utf-8")
    REPORT_OUTPUT.write_text(
        render_matpower_matched_cut_family_transfer_matrix(matrix),
        encoding="utf-8",
    )
    print(RAW_OUTPUT)
    print(REPORT_OUTPUT)


if __name__ == "__main__":
    main()
