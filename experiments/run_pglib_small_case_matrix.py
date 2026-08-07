import argparse
from pathlib import Path

from pst_decomp.matpower_publication_study import PLACEMENT_BASELINE_POLICIES
from pst_decomp.matpower_uncertainty import SpatialLoadGeneratorConfig
from pst_decomp.pglib_publication_benchmark import (
    COMPARATOR_METHODS,
    LUO_INITIAL_TAP_POLICIES,
)
from pst_decomp.matpower_luo import PARTITION_TRANSFER_MODES
from pst_decomp.pglib_small_case_matrix import (
    parse_float_list,
    parse_integer_list,
    run_named_publication_matrix,
    write_named_publication_matrix,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--case",
        choices=("case5", "case14", "case24", "case30", "case39", "case57", "case118"),
        required=True,
    )
    parser.add_argument("--taps", required=True)
    parser.add_argument("--pst-count", type=int, default=1)
    parser.add_argument("--methods", default=",".join(COMPARATOR_METHODS))
    parser.add_argument(
        "--scenario-load-multipliers",
        type=parse_float_list,
        default=(1.0,),
    )
    parser.add_argument("--nominal-probabilities", type=parse_float_list)
    parser.add_argument("--spatial-scenario-count", type=int)
    parser.add_argument("--spatial-seed", type=int, default=2026071101)
    parser.add_argument(
        "--spatial-scenario-role",
        choices=("TRAIN", "INTEGRATION"),
        default="TRAIN",
    )
    parser.add_argument("--spatial-global-log-sigma", type=float, default=0.03)
    parser.add_argument("--spatial-local-log-sigma", type=float, default=0.05)
    parser.add_argument("--spatial-smoothing-weight", type=float, default=0.6)
    parser.add_argument("--spatial-smoothing-steps", type=int, default=2)
    parser.add_argument("--spatial-minimum-multiplier", type=float, default=0.8)
    parser.add_argument("--spatial-maximum-multiplier", type=float, default=1.2)
    parser.add_argument("--total-variation-radius", type=float, default=0.0)
    parser.add_argument("--max-spatial-nodes", type=int, default=31)
    parser.add_argument("--require-branching-certificate", action="store_true")
    parser.add_argument(
        "--placement-baseline-policy",
        choices=PLACEMENT_BASELINE_POLICIES,
        default="strict_optimal",
    )
    parser.add_argument("--placement-time-limit-seconds", type=float, default=300.0)
    parser.add_argument("--placement-reference-artifact", type=Path)
    parser.add_argument("--truth-reference-artifact", type=Path)
    parser.add_argument("--direct-time-limit-seconds", type=float, default=300.0)
    parser.add_argument(
        "--direct-ac-time-limit-seconds",
        type=float,
        default=60.0,
    )
    parser.add_argument(
        "--direct-relative-gap-tolerance",
        type=float,
        default=1e-6,
    )
    parser.add_argument("--direct-pobbt-time-limit-seconds", type=float)
    parser.add_argument(
        "--baseline-ac-time-limit-seconds",
        type=float,
        default=300.0,
    )
    parser.add_argument("--truth-ac-time-limit-seconds", type=float, default=300.0)
    parser.add_argument("--truth-ac-parallel-workers", type=int, default=1)
    parser.add_argument(
        "--truth-ac-parallel-backend",
        choices=("auto", "sequential", "spawn_process"),
        default="auto",
    )
    parser.add_argument(
        "--truth-ac-solver-threads-per-worker",
        type=int,
        default=1,
    )
    parser.add_argument("--truth-global-gap-tolerance", type=float, default=1e-6)
    parser.add_argument("--record-truth-tap-audit", action="store_true")
    parser.add_argument("--comparison-core-budget", type=int)
    parser.add_argument("--luo-max-wall-seconds", type=float, default=1800.0)
    parser.add_argument("--luo-max-iterations", type=int)
    parser.add_argument(
        "--luo-relative-gap-tolerance",
        type=float,
        default=1e-6,
    )
    parser.add_argument("--oracle-ac-time-limit-seconds", type=float, default=300.0)
    parser.add_argument("--scenario-parallel-workers", type=int, default=1)
    parser.add_argument(
        "--scenario-parallel-backend",
        choices=("auto", "sequential", "spawn_process"),
        default="auto",
    )
    parser.add_argument("--ac-solver-threads-per-worker", type=int, default=1)
    parser.add_argument(
        "--obbt-solver-name",
        choices=("CLARABEL", "GUROBI_NATIVE"),
        default="GUROBI_NATIVE",
    )
    parser.add_argument("--obbt-solver-threads", type=int, default=1)
    parser.add_argument(
        "--perspective-obbt-wall-fraction",
        type=float,
        default=0.5,
    )
    parser.add_argument(
        "--perspective-anchor-interaction-order",
        type=int,
        default=1,
    )
    parser.add_argument(
        "--fractional-reanchor-interaction-order",
        type=int,
    )
    parser.add_argument(
        "--fractional-reanchor-max-rounds",
        type=int,
        default=1,
    )
    parser.add_argument(
        "--spatial-continuation-wall-fraction",
        type=float,
        default=0.25,
    )
    parser.add_argument(
        "--branching-certificate-wall-fraction",
        type=float,
        default=0.0,
    )
    parser.add_argument(
        "--perspective-prepass-max-rounds",
        type=int,
        default=0,
    )
    parser.add_argument(
        "--perspective-prepass-wall-fraction",
        type=float,
        default=0.25,
    )
    parser.add_argument(
        "--partition-reference-max-rounds",
        type=int,
        default=0,
    )
    parser.add_argument(
        "--partition-transfer-mode",
        choices=PARTITION_TRANSFER_MODES,
        default="full",
    )
    parser.add_argument("--use-leaf-parametric-cuts", action="store_true")
    parser.add_argument(
        "--leaf-parametric-wall-fraction",
        type=float,
        default=0.4,
    )
    parser.add_argument(
        "--leaf-artificial-penalty",
        type=float,
        default=1e6,
    )
    parser.add_argument(
        "--leaf-local-pobbt-max-targets",
        type=int,
        default=0,
    )
    parser.add_argument(
        "--leaf-local-pobbt-wall-fraction",
        type=float,
        default=0.4,
    )
    parser.add_argument(
        "--luo-initial-tap-policy",
        choices=LUO_INITIAL_TAP_POLICIES,
        default="master_selected_only",
    )
    parser.add_argument("--artifact-suffix")
    parser.add_argument("--warm-up", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    methods = tuple(value.strip() for value in args.methods.split(",") if value.strip())
    spatial_config = (
        SpatialLoadGeneratorConfig(
            scenario_count=args.spatial_scenario_count,
            seed=args.spatial_seed,
            global_log_sigma=args.spatial_global_log_sigma,
            local_log_sigma=args.spatial_local_log_sigma,
            smoothing_weight=args.spatial_smoothing_weight,
            smoothing_steps=args.spatial_smoothing_steps,
            minimum_multiplier=args.spatial_minimum_multiplier,
            maximum_multiplier=args.spatial_maximum_multiplier,
        )
        if args.spatial_scenario_count is not None
        else None
    )
    result = run_named_publication_matrix(
        args.case,
        tap_values=parse_integer_list(args.taps),
        pst_count=args.pst_count,
        methods=methods,
        scenario_load_multipliers=args.scenario_load_multipliers,
        nominal_probabilities=args.nominal_probabilities,
        spatial_load_generator_config=spatial_config,
        spatial_scenario_role=args.spatial_scenario_role,
        total_variation_radius=args.total_variation_radius,
        max_spatial_nodes=args.max_spatial_nodes,
        require_branching_certificate=args.require_branching_certificate,
        placement_baseline_policy=args.placement_baseline_policy,
        placement_time_limit_seconds=args.placement_time_limit_seconds,
        placement_reference_artifact=args.placement_reference_artifact,
        truth_reference_artifact=args.truth_reference_artifact,
        direct_time_limit_seconds=args.direct_time_limit_seconds,
        direct_ac_time_limit_seconds=args.direct_ac_time_limit_seconds,
        direct_relative_gap_tolerance=args.direct_relative_gap_tolerance,
        direct_pobbt_time_limit_seconds=args.direct_pobbt_time_limit_seconds,
        baseline_ac_time_limit_seconds=args.baseline_ac_time_limit_seconds,
        truth_ac_time_limit_seconds=args.truth_ac_time_limit_seconds,
        truth_ac_parallel_workers=args.truth_ac_parallel_workers,
        truth_ac_parallel_backend=args.truth_ac_parallel_backend,
        truth_ac_solver_threads_per_worker=(
            args.truth_ac_solver_threads_per_worker
        ),
        truth_global_gap_tolerance=args.truth_global_gap_tolerance,
        record_truth_tap_audit=args.record_truth_tap_audit,
        comparison_core_budget=args.comparison_core_budget,
        luo_max_wall_seconds=args.luo_max_wall_seconds,
        luo_max_iterations=args.luo_max_iterations,
        luo_relative_gap_tolerance=args.luo_relative_gap_tolerance,
        oracle_ac_time_limit_seconds=args.oracle_ac_time_limit_seconds,
        scenario_parallel_workers=args.scenario_parallel_workers,
        scenario_parallel_backend=args.scenario_parallel_backend,
        ac_solver_threads_per_worker=args.ac_solver_threads_per_worker,
        obbt_solver_name=args.obbt_solver_name,
        obbt_solver_threads=args.obbt_solver_threads,
        perspective_obbt_wall_fraction=args.perspective_obbt_wall_fraction,
        perspective_anchor_interaction_order=(
            args.perspective_anchor_interaction_order
        ),
        fractional_reanchor_interaction_order=(
            args.fractional_reanchor_interaction_order
        ),
        fractional_reanchor_max_rounds=(
            args.fractional_reanchor_max_rounds
        ),
        spatial_continuation_wall_fraction=(
            args.spatial_continuation_wall_fraction
        ),
        branching_certificate_wall_fraction=(
            args.branching_certificate_wall_fraction
        ),
        perspective_prepass_max_rounds=(
            args.perspective_prepass_max_rounds
        ),
        perspective_prepass_wall_fraction=(
            args.perspective_prepass_wall_fraction
        ),
        partition_reference_max_rounds=(
            args.partition_reference_max_rounds
        ),
        partition_transfer_mode=args.partition_transfer_mode,
        use_leaf_parametric_cuts=args.use_leaf_parametric_cuts,
        leaf_parametric_wall_fraction=(
            args.leaf_parametric_wall_fraction
        ),
        leaf_artificial_penalty=args.leaf_artificial_penalty,
        leaf_local_parametric_obbt_max_targets=(
            args.leaf_local_pobbt_max_targets
        ),
        leaf_local_parametric_obbt_wall_fraction=(
            args.leaf_local_pobbt_wall_fraction
        ),
        luo_initial_tap_policy=args.luo_initial_tap_policy,
    )
    if args.warm_up:
        print(f"{result.case}: {result.status}")
        return
    raw_path, report_path = write_named_publication_matrix(
        args.case,
        result,
        artifact_suffix=args.artifact_suffix,
    )
    print(raw_path)
    print(report_path)


if __name__ == "__main__":
    main()
