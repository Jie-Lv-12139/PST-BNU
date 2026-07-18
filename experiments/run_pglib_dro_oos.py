import argparse
import hashlib
import json
import re
from pathlib import Path

from pst_decomp.matpower_dro_experiment import (
    MatpowerDROExperimentCheckpoint,
    render_matpower_dro_experiment_report,
    run_matpower_dro_experiment,
)
from pst_decomp.matpower_publication_study import PLACEMENT_BASELINE_POLICIES
from pst_decomp.matpower_uncertainty import (
    SpatialLoadGeneratorConfig,
    build_spatial_load_scenario_batches,
    build_spatial_load_scenario_set,
)
from pst_decomp.pglib_g4_protocol import G4_CHECKPOINT_VERSION
from pst_decomp.pglib_small_case_matrix import (
    build_named_publication_study,
    parse_float_list,
    parse_integer_list,
)


_ARTIFACT_SUFFIX = re.compile(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?")
_PLAN_FINGERPRINT = re.compile(r"[0-9a-f]{64}")
PGLIB_G4_CHECKPOINT_VERSION = G4_CHECKPOINT_VERSION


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
    parser.add_argument("--test-batch-count", type=int, default=36)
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
    parser.add_argument(
        "--spatial-continuation-wall-fraction",
        type=float,
        default=0.25,
    )
    parser.add_argument("--require-branching-certificate", action="store_true")
    parser.add_argument(
        "--branching-certificate-wall-fraction",
        type=float,
        default=0.0,
    )
    parser.add_argument(
        "--luo-initial-tap-policy",
        choices=("master_selected_only", "zero_tap_then_master"),
        default="master_selected_only",
    )
    parser.add_argument("--perspective-prepass-max-rounds", type=int, default=0)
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
    parser.add_argument("--use-leaf-parametric-cuts", action="store_true")
    parser.add_argument(
        "--leaf-parametric-wall-fraction",
        type=float,
        default=0.4,
    )
    parser.add_argument("--leaf-artificial-penalty", type=float, default=1e6)
    parser.add_argument(
        "--leaf-local-parametric-obbt-max-targets",
        type=int,
        default=0,
    )
    parser.add_argument(
        "--leaf-local-parametric-obbt-wall-fraction",
        type=float,
        default=0.4,
    )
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
    parser.add_argument("--checkpoint-path", type=Path)
    parser.add_argument("--resume-from-checkpoint", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    _validate_protocol_metadata(
        args.protocol_id,
        args.protocol_plan_fingerprint,
        checkpoint_path=args.checkpoint_path,
        resume_from_checkpoint=args.resume_from_checkpoint,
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
    checkpoint_path = args.checkpoint_path
    latest_checkpoint = None
    if checkpoint_path is not None:
        checkpoint_path = checkpoint_path.resolve()
        if args.resume_from_checkpoint:
            latest_checkpoint = _load_checkpoint_envelope(
                checkpoint_path,
                protocol_id=args.protocol_id,
                plan_fingerprint=args.protocol_plan_fingerprint,
            )
        else:
            if checkpoint_path.exists():
                raise RuntimeError(
                    f"fresh G4 checkpoint already exists: {checkpoint_path}"
                )
            _write_checkpoint_envelope(
                checkpoint_path,
                protocol_id=args.protocol_id,
                plan_fingerprint=args.protocol_plan_fingerprint,
                experiment_checkpoint=None,
            )

    def persist_checkpoint(
        value: MatpowerDROExperimentCheckpoint,
    ) -> None:
        nonlocal latest_checkpoint
        latest_checkpoint = value
        _write_checkpoint_envelope(
            checkpoint_path,
            protocol_id=args.protocol_id,
            plan_fingerprint=args.protocol_plan_fingerprint,
            experiment_checkpoint=value,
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
        spatial_continuation_wall_fraction=(
            args.spatial_continuation_wall_fraction
        ),
        parametric_obbt_variable_names=variable_names,
        require_branching_certificate=args.require_branching_certificate,
        branching_certificate_wall_fraction=(
            args.branching_certificate_wall_fraction
        ),
        luo_initial_tap_policy=args.luo_initial_tap_policy,
        perspective_prepass_max_rounds=args.perspective_prepass_max_rounds,
        perspective_prepass_wall_fraction=(
            args.perspective_prepass_wall_fraction
        ),
        partition_reference_max_rounds=(
            args.partition_reference_max_rounds
        ),
        use_leaf_parametric_cuts=args.use_leaf_parametric_cuts,
        leaf_parametric_wall_fraction=args.leaf_parametric_wall_fraction,
        leaf_artificial_penalty=args.leaf_artificial_penalty,
        leaf_local_parametric_obbt_max_targets=(
            args.leaf_local_parametric_obbt_max_targets
        ),
        leaf_local_parametric_obbt_wall_fraction=(
            args.leaf_local_parametric_obbt_wall_fraction
        ),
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
        checkpoint=latest_checkpoint,
        progress_callback=(
            persist_checkpoint if checkpoint_path is not None else None
        ),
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
            "checkpoint_version": PGLIB_G4_CHECKPOINT_VERSION,
            "checkpoint_plan_fingerprint": (
                args.protocol_plan_fingerprint
            ),
            "checkpoint_resume_used": args.resume_from_checkpoint,
            "checkpoint_complete": _checkpoint_is_complete(
                latest_checkpoint,
                result,
            ),
            "checkpoint_training_policy_count": (
                len(latest_checkpoint.training_runs)
                if latest_checkpoint is not None else 0
            ),
            "checkpoint_calibration_row_count": (
                len(latest_checkpoint.calibration_checkpoint.scenario_rows)
                if latest_checkpoint is not None
                and latest_checkpoint.calibration_checkpoint is not None
                else 0
            ),
            "checkpoint_test_row_count": (
                len(latest_checkpoint.test_checkpoint.scenario_rows)
                if latest_checkpoint is not None
                and latest_checkpoint.test_checkpoint is not None
                else 0
            ),
        })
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
    _write_text_atomic(
        manifest_path,
        json.dumps(
            manifest_record,
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
    )
    _write_text_atomic(
        report_path,
        render_matpower_dro_experiment_report(result),
    )
    _write_text_atomic(
        raw_path,
        json.dumps(
            raw_record,
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
    )
    print(raw_path)
    print(report_path)
    print(manifest_path)


def _validate_protocol_metadata(
    protocol_id,
    plan_fingerprint,
    *,
    checkpoint_path=None,
    resume_from_checkpoint=False,
):
    if (protocol_id is None) != (plan_fingerprint is None):
        raise ValueError(
            "protocol id and protocol plan fingerprint must be supplied together"
        )
    if resume_from_checkpoint and checkpoint_path is None:
        raise ValueError("checkpoint resume requires --checkpoint-path")
    if protocol_id is not None and checkpoint_path is None:
        raise ValueError("formal G4 execution requires --checkpoint-path")
    if checkpoint_path is not None and protocol_id is None:
        raise ValueError("G4 checkpointing requires frozen protocol metadata")


def _checkpoint_envelope(
    *,
    protocol_id,
    plan_fingerprint,
    experiment_checkpoint,
):
    payload = (
        experiment_checkpoint.to_record()
        if experiment_checkpoint is not None else None
    )
    return {
        "checkpoint_version": PGLIB_G4_CHECKPOINT_VERSION,
        "protocol_id": protocol_id,
        "protocol_plan_fingerprint": plan_fingerprint,
        "experiment_checkpoint_sha256": (
            _record_sha256(payload) if payload is not None else None
        ),
        "experiment_checkpoint": payload,
    }


def _write_checkpoint_envelope(
    path,
    *,
    protocol_id,
    plan_fingerprint,
    experiment_checkpoint,
):
    path.parent.mkdir(parents=True, exist_ok=True)
    record = _checkpoint_envelope(
        protocol_id=protocol_id,
        plan_fingerprint=plan_fingerprint,
        experiment_checkpoint=experiment_checkpoint,
    )
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(
        json.dumps(
            record,
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _load_checkpoint_envelope(path, *, protocol_id, plan_fingerprint):
    if not path.is_file():
        raise RuntimeError(f"G4 resume checkpoint is missing: {path}")
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("G4 checkpoint must be readable JSON") from exc
    expected_keys = {
        "checkpoint_version",
        "protocol_id",
        "protocol_plan_fingerprint",
        "experiment_checkpoint_sha256",
        "experiment_checkpoint",
    }
    if not isinstance(record, dict) or set(record) != expected_keys:
        raise ValueError("G4 checkpoint envelope schema is invalid")
    expected_identity = {
        "checkpoint_version": PGLIB_G4_CHECKPOINT_VERSION,
        "protocol_id": protocol_id,
        "protocol_plan_fingerprint": plan_fingerprint,
    }
    for key, value in expected_identity.items():
        if record.get(key) != value:
            raise ValueError(f"G4 checkpoint identity mismatch: {key}")
    payload = record["experiment_checkpoint"]
    if payload is None:
        if record["experiment_checkpoint_sha256"] is not None:
            raise ValueError("G4 empty checkpoint hash is invalid")
        return None
    if not isinstance(payload, dict):
        raise ValueError("G4 experiment checkpoint payload is invalid")
    if record["experiment_checkpoint_sha256"] != _record_sha256(payload):
        raise ValueError("G4 experiment checkpoint payload hash is invalid")
    return MatpowerDROExperimentCheckpoint.from_record(payload)


def _checkpoint_is_complete(checkpoint, result):
    if (
        checkpoint is None
        or result.calibration_evaluation is None
        or result.test_evaluation is None
        or checkpoint.calibration_checkpoint is None
        or checkpoint.test_checkpoint is None
    ):
        return False
    return (
        len(checkpoint.training_runs) == len(result.training_runs)
        and len(checkpoint.calibration_checkpoint.scenario_rows)
        == result.calibration_evaluation.ac_oracle_calls
        and len(checkpoint.test_checkpoint.scenario_rows)
        == result.test_evaluation.ac_oracle_calls
    )


def _record_sha256(value):
    return hashlib.sha256(
        json.dumps(
            value,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()


def _write_text_atomic(path, value):
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(value, encoding="utf-8")
    temporary.replace(path)


if __name__ == "__main__":
    main()
