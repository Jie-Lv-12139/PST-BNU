import argparse
import json
import re
from pathlib import Path

from pst_decomp.matpower_dro_experiment import (
    render_matpower_dro_experiment_report,
    run_matpower_dro_experiment,
)
from pst_decomp.matpower_publication_study import PLACEMENT_BASELINE_POLICIES
from pst_decomp.matpower_uncertainty import (
    SpatialLoadGeneratorConfig,
    build_spatial_load_scenario_batches,
    build_spatial_load_scenario_set,
)
from pst_decomp.pglib_small_case_matrix import (
    build_named_publication_study,
    parse_float_list,
    parse_integer_list,
)


_ARTIFACT_SUFFIX = re.compile(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?")
_PLAN_FINGERPRINT = re.compile(r"[0-9a-f]{64}")


def _artifact_suffix(value: str) -> str:
    if _ARTIFACT_SUFFIX.fullmatch(value) is None:
        raise argparse.ArgumentTypeError(
            "artifact suffix must be lowercase alphanumeric with internal - or _"
        )
    return value


def _plan_fingerprint(value: str) -> str:
    if _PLAN_FINGERPRINT.fullmatch(value) is None:
        raise argparse.ArgumentTypeError(
            "protocol plan fingerprint must be a lowercase SHA-256"
        )
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--case",
        choices=("case5", "case14", "case30", "case57", "case118"),
        required=True,
    )
    parser.add_argument("--taps", required=True)
    parser.add_argument("--pst-count", type=int, default=1)
    parser.add_argument(
        "--placement-baseline-policy",
        choices=PLACEMENT_BASELINE_POLICIES,
        default="strict_optimal",
    )
    parser.add_argument("--placement-time-limit-seconds", type=float, default=300.0)
    parser.add_argument("--placement-reference-artifact", type=Path)
    parser.add_argument(
        "--radius-candidates",
        type=parse_float_list,
        default=(0.0, 0.05, 0.1, 0.2),
    )
    parser.add_argument(
        "--maximum-mean-cost-increase-fraction",
        type=float,
        default=0.02,
    )
    parser.add_argument("--cvar-level", type=float, default=0.95)
    parser.add_argument("--test-confidence-level", type=float, default=0.95)
    parser.add_argument("--training-scenario-count", type=int, default=20)
    parser.add_argument("--training-seed", type=int, default=2026071101)
    parser.add_argument("--calibration-batch-count", type=int, default=20)
    parser.add_argument("--calibration-scenarios-per-batch", type=int, default=20)
    parser.add_argument("--calibration-seed", type=int, default=2026071201)
    parser.add_argument("--test-batch-count", type=int, default=20)
    parser.add_argument("--test-scenarios-per-batch", type=int, default=20)
    parser.add_argument("--test-seed", type=int, default=2026071301)
    parser.add_argument("--global-log-sigma", type=float, default=0.03)
    parser.add_argument("--local-log-sigma", type=float, default=0.05)
    parser.add_argument("--smoothing-weight", type=float, default=0.6)
    parser.add_argument("--smoothing-steps", type=int, default=2)
    parser.add_argument("--minimum-multiplier", type=float, default=0.8)
    parser.add_argument("--maximum-multiplier", type=float, default=1.2)
    parser.add_argument("--max-spatial-nodes", type=int, default=31)
    parser.add_argument("--luo-max-wall-seconds", type=float, default=1800.0)
    parser.add_argument("--oracle-ac-time-limit-seconds", type=float, default=300.0)
    parser.add_argument("--scenario-parallel-workers", type=int, default=1)
    parser.add_argument(
        "--scenario-parallel-backend",
        choices=("auto", "sequential", "spawn_process"),
        default="auto",
    )
    parser.add_argument("--ac-solver-threads-per-worker", type=int, default=1)
    parser.add_argument(
        "--perspective-obbt-wall-fraction",
        type=float,
        default=0.5,
    )
    parser.add_argument("--require-branching-certificate", action="store_true")
    parser.add_argument(
        "--oos-ac-time-limit-seconds-per-solve",
        type=float,
        default=60.0,
    )
    parser.add_argument(
        "--oos-ac-relative-gap-tolerance",
        type=float,
        default=1e-6,
    )
    parser.add_argument("--oos-parallel-workers", type=int, default=1)
    parser.add_argument(
        "--oos-parallel-backend",
        choices=("auto", "sequential", "spawn_process"),
        default="auto",
    )
    parser.add_argument(
        "--oos-ac-solver-threads-per-worker",
        type=int,
        default=1,
    )
    parser.add_argument(
        "--artifact-suffix",
        type=_artifact_suffix,
        default="spatial-tv-dro",
    )
    parser.add_argument("--protocol-id", type=_artifact_suffix)
    parser.add_argument(
        "--protocol-plan-fingerprint",
        type=_plan_fingerprint,
    )
    return parser


def main() -> None:
    args = _parser().parse_args()
    _validate_protocol_metadata(
        args.protocol_id,
        args.protocol_plan_fingerprint,
    )
    named = build_named_publication_study(
        args.case,
        pst_count=args.pst_count,
        tap_values=parse_integer_list(args.taps),
        placement_baseline_policy=args.placement_baseline_policy,
        placement_time_limit_seconds=args.placement_time_limit_seconds,
        placement_reference_artifact=args.placement_reference_artifact,
    )
    common = {
        "global_log_sigma": args.global_log_sigma,
        "local_log_sigma": args.local_log_sigma,
        "smoothing_weight": args.smoothing_weight,
        "smoothing_steps": args.smoothing_steps,
        "minimum_multiplier": args.minimum_multiplier,
        "maximum_multiplier": args.maximum_multiplier,
    }
    training = build_spatial_load_scenario_set(
        named.study,
        role="TRAIN",
        config=SpatialLoadGeneratorConfig(
            scenario_count=args.training_scenario_count,
            seed=args.training_seed,
            **common,
        ),
    )
    calibration = build_spatial_load_scenario_batches(
        named.study,
        role="CALIBRATION",
        config=SpatialLoadGeneratorConfig(
            scenario_count=args.calibration_scenarios_per_batch,
            seed=args.calibration_seed,
            **common,
        ),
        batch_count=args.calibration_batch_count,
    )
    tests = build_spatial_load_scenario_batches(
        named.study,
        role="TEST",
        config=SpatialLoadGeneratorConfig(
            scenario_count=args.test_scenarios_per_batch,
            seed=args.test_seed,
            **common,
        ),
        batch_count=args.test_batch_count,
    )
    variable_names = tuple(
        name
        for device in named.study.pst_devices
        for name in (f"cij_{device.branch_index}", f"sij_{device.branch_index}")
    )
    result = run_matpower_dro_experiment(
        named.study,
        training_scenario_set=training,
        calibration_batches=calibration,
        test_batches=tests,
        radius_candidates=args.radius_candidates,
        maximum_mean_cost_increase_fraction=(
            args.maximum_mean_cost_increase_fraction
        ),
        cvar_level=args.cvar_level,
        test_confidence_level=args.test_confidence_level,
        max_spatial_nodes=args.max_spatial_nodes,
        luo_max_wall_seconds=args.luo_max_wall_seconds,
        oracle_ac_time_limit_seconds=args.oracle_ac_time_limit_seconds,
        scenario_parallel_workers=args.scenario_parallel_workers,
        scenario_parallel_backend=args.scenario_parallel_backend,
        ac_solver_threads_per_worker=args.ac_solver_threads_per_worker,
        perspective_obbt_wall_fraction=args.perspective_obbt_wall_fraction,
        parametric_obbt_variable_names=variable_names,
        require_branching_certificate=args.require_branching_certificate,
        oos_ac_time_limit_seconds_per_solve=(
            args.oos_ac_time_limit_seconds_per_solve
        ),
        oos_ac_relative_gap_tolerance=args.oos_ac_relative_gap_tolerance,
        oos_parallel_workers=args.oos_parallel_workers,
        oos_parallel_backend=args.oos_parallel_backend,
        oos_ac_solver_threads_per_worker=(
            args.oos_ac_solver_threads_per_worker
        ),
        minimum_calibration_batch_count=args.calibration_batch_count,
        minimum_test_batch_count=args.test_batch_count,
    )
    output_dir = Path("results/experiments")
    output_dir.mkdir(parents=True, exist_ok=True)
    pst_suffix = "" if args.pst_count == 1 else f"_pst{args.pst_count}"
    stem = f"pglib_{args.case}{pst_suffix}_dro_g4_{args.artifact_suffix}"
    raw_path = output_dir / f"{stem}.json"
    report_path = output_dir / f"{stem}.md"
    manifest_path = output_dir / f"{stem}_scenario_manifest.json"
    raw_record = result.to_record()
    if args.protocol_id is not None:
        raw_record.update({
            "protocol_id": args.protocol_id,
            "protocol_plan_fingerprint": args.protocol_plan_fingerprint,
        })
    raw_path.write_text(
        json.dumps(
            raw_record,
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )
    report_path.write_text(
        render_matpower_dro_experiment_report(result),
        encoding="utf-8",
    )
    manifest_record = {
        "training": training.to_record(),
        "calibration_batches": [
            batch.to_record() for batch in calibration
        ],
        "test_batches": [batch.to_record() for batch in tests],
    }
    if args.protocol_id is not None:
        manifest_record.update({
            "protocol_id": args.protocol_id,
            "protocol_plan_fingerprint": args.protocol_plan_fingerprint,
        })
    manifest_path.write_text(
        json.dumps(
            manifest_record,
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )
    print(raw_path)
    print(report_path)
    print(manifest_path)


def _validate_protocol_metadata(protocol_id, plan_fingerprint):
    if (protocol_id is None) != (plan_fingerprint is None):
        raise ValueError(
            "protocol id and protocol plan fingerprint must be supplied together"
        )


if __name__ == "__main__":
    main()
