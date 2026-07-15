from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from typing import Callable, Sequence

from .matpower_acopf import MatpowerACOPFResult, solve_fixed_tap_acopf
from .matpower_luo import MatpowerLuoResult, solve_matpower_luo_decomposition
from .matpower_network import MatpowerPSTCase
from .matpower_oos_evaluation import (
    DROBenefitAssessment,
    FixedTapPolicy,
    OutOfSampleEvaluationResult,
    RadiusCalibrationDecision,
    assess_dro_benefit_on_test,
    evaluate_fixed_tap_policies,
    select_total_variation_radius_on_calibration,
)
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    validate_load_scenario_set,
)


@dataclass(frozen=True)
class DROTrainingRun:
    policy_name: str
    source_total_variation_radius: float | None
    training_scenario_set_fingerprint: str | None
    solver_status: str
    strict_luo_status: str
    integrated_kocuk_luo_status: str
    tap_vector: tuple[int, ...] | None
    lower_bound: float
    upper_bound: float
    relative_gap: float
    master_iterations: int
    scenario_oracle_calls: int
    spatial_nodes: int
    wall_seconds: float
    scenario_parallel_workers_requested: int
    scenario_parallel_workers_effective: int
    scenario_parallel_backend: str
    ac_solver_threads_per_worker: int
    scenario_oracle_batch_wall_seconds: float
    scenario_oracle_work_seconds: float
    scenario_oracle_concurrency_ratio: float
    scenario_parallel_worker_failure_count: int

    @property
    def has_ac_incumbent(self) -> bool:
        return (
            self.tap_vector is not None
            and math.isfinite(self.upper_bound)
        )

    @property
    def is_solver_certified(self) -> bool:
        return (
            self.has_ac_incumbent
            and self.solver_status == "PASS"
            and self.strict_luo_status == "PASS"
            and self.integrated_kocuk_luo_status == "PASS"
        )


@dataclass(frozen=True)
class MatpowerDROExperimentResult:
    status: str
    case_name: str
    dataset_version: str
    source_sha256: str
    pst_branch_indices: tuple[int, ...]
    tap_domains: tuple[tuple[int, ...], ...]
    tap_cost: float
    training_scenario_set_fingerprint: str
    calibration_batch_fingerprints: tuple[str, ...]
    test_batch_fingerprints: tuple[str, ...]
    radius_candidates: tuple[float, ...]
    maximum_mean_cost_increase_fraction: float
    cvar_level: float
    test_confidence_level: float
    oos_ac_time_limit_seconds_per_solve: float
    oos_ac_relative_gap_tolerance: float
    oos_parallel_workers_requested: int
    oos_parallel_backend_requested: str
    oos_ac_solver_threads_per_worker: int
    training_runs: tuple[DROTrainingRun, ...]
    calibration_evaluation: OutOfSampleEvaluationResult | None
    radius_decision: RadiusCalibrationDecision | None
    test_evaluation: OutOfSampleEvaluationResult | None
    dro_vs_saa_assessment: DROBenefitAssessment | None
    dro_vs_deterministic_assessment: DROBenefitAssessment | None
    termination_reason: str

    @property
    def selected_dro_tap_vector(self) -> tuple[int, ...] | None:
        if self.radius_decision is None:
            return None
        selected = self.radius_decision.selected_policy_name
        return next(
            (
                run.tap_vector
                for run in self.training_runs
                if run.policy_name == selected
            ),
            None,
        )

    @property
    def selected_dro_tap_nonzero(self) -> bool | None:
        tap_vector = self.selected_dro_tap_vector
        if tap_vector is None:
            return None
        return any(tap != 0 for tap in tap_vector)

    def to_record(self) -> dict[str, object]:
        record = {
            "status": self.status,
            "case_name": self.case_name,
            "dataset_version": self.dataset_version,
            "source_sha256": self.source_sha256,
            "pst_branch_indices": list(self.pst_branch_indices),
            "tap_domains": [list(domain) for domain in self.tap_domains],
            "tap_cost": self.tap_cost,
            "training_scenario_set_fingerprint": (
                self.training_scenario_set_fingerprint
            ),
            "calibration_batch_fingerprints": list(
                self.calibration_batch_fingerprints
            ),
            "test_batch_fingerprints": list(self.test_batch_fingerprints),
            "radius_candidates": list(self.radius_candidates),
            "maximum_mean_cost_increase_fraction": (
                self.maximum_mean_cost_increase_fraction
            ),
            "cvar_level": self.cvar_level,
            "test_confidence_level": self.test_confidence_level,
            "oos_ac_time_limit_seconds_per_solve": (
                self.oos_ac_time_limit_seconds_per_solve
            ),
            "oos_ac_relative_gap_tolerance": (
                self.oos_ac_relative_gap_tolerance
            ),
            "oos_parallel_workers_requested": (
                self.oos_parallel_workers_requested
            ),
            "oos_parallel_backend_requested": (
                self.oos_parallel_backend_requested
            ),
            "oos_ac_solver_threads_per_worker": (
                self.oos_ac_solver_threads_per_worker
            ),
            "training_runs": [asdict(run) for run in self.training_runs],
            "calibration_evaluation": (
                self.calibration_evaluation.to_record()
                if self.calibration_evaluation is not None else None
            ),
            "radius_decision": (
                asdict(self.radius_decision)
                if self.radius_decision is not None else None
            ),
            "test_evaluation": (
                self.test_evaluation.to_record()
                if self.test_evaluation is not None else None
            ),
            "dro_vs_saa_assessment": (
                asdict(self.dro_vs_saa_assessment)
                if self.dro_vs_saa_assessment is not None else None
            ),
            "dro_vs_deterministic_assessment": (
                asdict(self.dro_vs_deterministic_assessment)
                if self.dro_vs_deterministic_assessment is not None else None
            ),
            "selected_dro_tap_vector": (
                list(self.selected_dro_tap_vector)
                if self.selected_dro_tap_vector is not None else None
            ),
            "selected_dro_tap_nonzero": self.selected_dro_tap_nonzero,
            "termination_reason": self.termination_reason,
        }
        return _json_safe(record)

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        ) + "\n"


def run_matpower_dro_experiment(
    study: MatpowerPSTCase,
    *,
    training_scenario_set: MatpowerLoadScenarioSet,
    calibration_batches: Sequence[MatpowerLoadScenarioSet],
    test_batches: Sequence[MatpowerLoadScenarioSet],
    radius_candidates: Sequence[float] = (0.0, 0.05, 0.1, 0.2),
    maximum_mean_cost_increase_fraction: float = 0.02,
    max_spatial_nodes: int | None = 31,
    luo_max_wall_seconds: float | None = 1800.0,
    oracle_ac_time_limit_seconds: float = 300.0,
    scenario_parallel_workers: int = 1,
    scenario_parallel_backend: str = "auto",
    ac_solver_threads_per_worker: int = 1,
    perspective_obbt_wall_fraction: float = 0.5,
    perspective_core_weight: float = 0.9,
    parametric_obbt_variable_names: Sequence[str] | None = None,
    require_branching_certificate: bool = False,
    oos_ac_time_limit_seconds_per_solve: float = 60.0,
    oos_ac_relative_gap_tolerance: float = 1e-6,
    oos_parallel_workers: int = 1,
    oos_parallel_backend: str = "auto",
    oos_ac_solver_threads_per_worker: int = 1,
    cvar_level: float = 0.95,
    test_confidence_level: float = 0.95,
    minimum_calibration_batch_count: int = 20,
    minimum_test_batch_count: int = 20,
    solve_luo: Callable[..., MatpowerLuoResult] = (
        solve_matpower_luo_decomposition
    ),
    solve_ac: Callable[..., MatpowerACOPFResult] = solve_fixed_tap_acopf,
) -> MatpowerDROExperimentResult:
    radii = _normalise_radius_candidates(radius_candidates)
    validate_load_scenario_set(study, training_scenario_set)
    if training_scenario_set.role != "TRAIN":
        raise ValueError("DRO training scenario set must have role TRAIN")
    calibration = tuple(calibration_batches)
    tests = tuple(test_batches)
    if not calibration or any(batch.role != "CALIBRATION" for batch in calibration):
        raise ValueError("DRO calibration batches must have role CALIBRATION")
    if not tests or any(batch.role != "TEST" for batch in tests):
        raise ValueError("DRO test batches must have role TEST")
    for batch in calibration + tests:
        validate_load_scenario_set(study, batch)
    split_hashes = (
        frozenset(
            scenario.factor_sha256
            for scenario in training_scenario_set.scenarios
        ),
        frozenset(
            scenario.factor_sha256
            for batch in calibration
            for scenario in batch.scenarios
        ),
        frozenset(
            scenario.factor_sha256
            for batch in tests
            for scenario in batch.scenarios
        ),
    )
    if any(
        left & right
        for index, left in enumerate(split_hashes)
        for right in split_hashes[index + 1:]
    ):
        raise ValueError("DRO TRAIN/CALIBRATION/TEST factor rows must be disjoint")
    if (
        not math.isfinite(maximum_mean_cost_increase_fraction)
        or maximum_mean_cost_increase_fraction < 0.0
    ):
        raise ValueError("DRO mean-cost increase fraction must be nonnegative")
    for value, label in (
        (cvar_level, "DRO CVaR level"),
        (test_confidence_level, "DRO test confidence level"),
    ):
        if not math.isfinite(value) or not 0.0 < value < 1.0:
            raise ValueError(f"{label} must lie strictly between zero and one")
    _validate_oos_parallel_resources(
        workers=oos_parallel_workers,
        backend=oos_parallel_backend,
        solver_threads_per_worker=oos_ac_solver_threads_per_worker,
    )

    common_solver_kwargs = {
        "method": "M",
        "max_spatial_nodes": max_spatial_nodes,
        "max_wall_seconds": luo_max_wall_seconds,
        "oracle_ac_time_limit_seconds": oracle_ac_time_limit_seconds,
        "scenario_parallel_workers": scenario_parallel_workers,
        "scenario_parallel_backend": scenario_parallel_backend,
        "ac_solver_threads_per_worker": ac_solver_threads_per_worker,
        "perspective_obbt_wall_fraction": perspective_obbt_wall_fraction,
        "perspective_core_weight": perspective_core_weight,
        "parametric_obbt_variable_names": parametric_obbt_variable_names,
        "require_branching_certificate": require_branching_certificate,
    }
    deterministic_result = solve_luo(study, **common_solver_kwargs)
    raw_training = (("deterministic", None, None, deterministic_result),)
    for radius in radii:
        policy_name = _radius_policy_name(radius)
        result = solve_luo(
            study,
            load_scenario_set=training_scenario_set,
            total_variation_radius=radius,
            **common_solver_kwargs,
        )
        raw_training += ((
            policy_name,
            radius,
            training_scenario_set.fingerprint,
            result,
        ),)
    training_runs = tuple(
        _training_run(name, radius, fingerprint, result)
        for name, radius, fingerprint, result in raw_training
    )
    base_result = _base_result(
        study,
        training_scenario_set,
        calibration,
        tests,
        radii,
        maximum_mean_cost_increase_fraction,
        cvar_level,
        test_confidence_level,
        oos_ac_time_limit_seconds_per_solve,
        oos_ac_relative_gap_tolerance,
        oos_parallel_workers,
        oos_parallel_backend,
        oos_ac_solver_threads_per_worker,
        training_runs,
    )
    if any(not run.has_ac_incumbent for run in training_runs):
        return MatpowerDROExperimentResult(
            **base_result,
            status="PARTIAL",
            calibration_evaluation=None,
            radius_decision=None,
            test_evaluation=None,
            dro_vs_saa_assessment=None,
            dro_vs_deterministic_assessment=None,
            termination_reason="training_policy_without_ac_incumbent",
        )
    if any(not run.is_solver_certified for run in training_runs):
        return MatpowerDROExperimentResult(
            **base_result,
            status="PARTIAL",
            calibration_evaluation=None,
            radius_decision=None,
            test_evaluation=None,
            dro_vs_saa_assessment=None,
            dro_vs_deterministic_assessment=None,
            termination_reason="training_policy_not_solver_certified",
        )

    policies = {
        run.policy_name: FixedTapPolicy(
            name=run.policy_name,
            tap_vector=run.tap_vector,
            source_method="M",
            source_total_variation_radius=run.source_total_variation_radius,
            training_scenario_set_fingerprint=(
                run.training_scenario_set_fingerprint
            ),
        )
        for run in training_runs
    }
    radius_policy_names = tuple(_radius_policy_name(radius) for radius in radii)
    calibration_evaluation = evaluate_fixed_tap_policies(
        study,
        tuple(policies[name] for name in radius_policy_names),
        calibration,
        evaluation_role="CALIBRATION",
        ac_time_limit_seconds_per_solve=oos_ac_time_limit_seconds_per_solve,
        ac_relative_gap_tolerance=oos_ac_relative_gap_tolerance,
        cvar_level=cvar_level,
        minimum_batch_count=minimum_calibration_batch_count,
        parallel_workers=oos_parallel_workers,
        parallel_backend=oos_parallel_backend,
        ac_solver_threads_per_worker=oos_ac_solver_threads_per_worker,
        solve_ac=solve_ac,
    )
    if calibration_evaluation.status != "PASS":
        return MatpowerDROExperimentResult(
            **base_result,
            status="PARTIAL",
            calibration_evaluation=calibration_evaluation,
            radius_decision=None,
            test_evaluation=None,
            dro_vs_saa_assessment=None,
            dro_vs_deterministic_assessment=None,
            termination_reason="calibration_ac_contract_incomplete",
        )
    radius_decision = select_total_variation_radius_on_calibration(
        calibration_evaluation,
        policy_radii={
            _radius_policy_name(radius): radius for radius in radii
        },
        radius_zero_policy_name=_radius_policy_name(0.0),
        maximum_mean_cost_increase_fraction=(
            maximum_mean_cost_increase_fraction
        ),
    )
    selected_policy_name = radius_decision.selected_policy_name
    test_policy_names = ["deterministic", _radius_policy_name(0.0)]
    if selected_policy_name not in test_policy_names:
        test_policy_names.append(selected_policy_name)
    test_evaluation = evaluate_fixed_tap_policies(
        study,
        tuple(policies[name] for name in test_policy_names),
        tests,
        evaluation_role="TEST",
        ac_time_limit_seconds_per_solve=oos_ac_time_limit_seconds_per_solve,
        ac_relative_gap_tolerance=oos_ac_relative_gap_tolerance,
        cvar_level=cvar_level,
        minimum_batch_count=minimum_test_batch_count,
        parallel_workers=oos_parallel_workers,
        parallel_backend=oos_parallel_backend,
        ac_solver_threads_per_worker=oos_ac_solver_threads_per_worker,
        solve_ac=solve_ac,
    )
    dro_vs_saa = None
    dro_vs_deterministic = None
    if radius_decision.selected_total_variation_radius > 0.0:
        dro_vs_saa = assess_dro_benefit_on_test(
            test_evaluation,
            baseline_policy_name=_radius_policy_name(0.0),
            dro_policy_name=selected_policy_name,
            confidence_level=test_confidence_level,
        )
        dro_vs_deterministic = assess_dro_benefit_on_test(
            test_evaluation,
            baseline_policy_name="deterministic",
            dro_policy_name=selected_policy_name,
            confidence_level=test_confidence_level,
        )

    complete_training = all(run.is_solver_certified for run in training_runs)
    complete_evaluation = (
        calibration_evaluation.status == "PASS"
        and test_evaluation.status == "PASS"
    )
    benefit = (
        dro_vs_saa is not None
        and dro_vs_deterministic is not None
        and dro_vs_saa.status == "PASS"
        and dro_vs_deterministic.status == "PASS"
    )
    if not complete_training or not complete_evaluation:
        status = "PARTIAL"
        termination_reason = "solver_or_sampling_contract_incomplete"
    elif benefit and _selected_tap_nonzero(
        training_runs,
        radius_decision.selected_policy_name,
    ):
        status = "PASS"
        termination_reason = "held_out_dro_benefit_certified"
    elif benefit:
        status = "PARTIAL"
        termination_reason = "selected_dro_tap_is_zero"
    else:
        status = "NO_DRO_BENEFIT"
        termination_reason = "held_out_dro_benefit_not_established"
    return MatpowerDROExperimentResult(
        **base_result,
        status=status,
        calibration_evaluation=calibration_evaluation,
        radius_decision=radius_decision,
        test_evaluation=test_evaluation,
        dro_vs_saa_assessment=dro_vs_saa,
        dro_vs_deterministic_assessment=dro_vs_deterministic,
        termination_reason=termination_reason,
    )


def render_matpower_dro_experiment_report(
    result: MatpowerDROExperimentResult,
) -> str:
    lines = [
        "# MATPOWER TV-DRO Out-of-Sample Experiment",
        "",
        f"- status: `{result.status}`",
        f"- case: `{result.case_name}`",
        f"- training fingerprint: `{result.training_scenario_set_fingerprint}`",
        f"- radius candidates: `{result.radius_candidates}`",
        f"- CVaR level: `{result.cvar_level}`",
        f"- held-out confidence level: `{result.test_confidence_level}`",
        "- OOS requested workers/backend/threads: "
        f"`{result.oos_parallel_workers_requested}/"
        f"{result.oos_parallel_backend_requested}/"
        f"{result.oos_ac_solver_threads_per_worker}`",
        f"- OOS AC relative gap tolerance: `{result.oos_ac_relative_gap_tolerance}`",
        f"- termination: `{result.termination_reason}`",
        "",
        "## Training Policies",
        "",
        "| policy | radius | status | tap | LB | UB | gap | workers | backend | oracle wall (s) | work/wall | wall (s) |",
        "| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |",
    ]
    for run in result.training_runs:
        lines.append(
            "| {name} | {radius} | {status} | `{tap}` | {lb:.6g} | "
            "{ub:.6g} | {gap:.3%} | {workers} | {backend} | "
            "{oracle_wall:.3f} | {ratio:.3f} | {wall:.3f} |".format(
                name=run.policy_name,
                radius=(
                    "det" if run.source_total_variation_radius is None
                    else f"{run.source_total_variation_radius:.6g}"
                ),
                status=run.solver_status,
                tap=run.tap_vector,
                lb=run.lower_bound,
                ub=run.upper_bound,
                gap=run.relative_gap,
                workers=run.scenario_parallel_workers_effective,
                backend=run.scenario_parallel_backend,
                oracle_wall=run.scenario_oracle_batch_wall_seconds,
                ratio=run.scenario_oracle_concurrency_ratio,
                wall=run.wall_seconds,
            )
        )
    if result.radius_decision is not None:
        lines.extend((
            "",
            "## Held-Out Decision",
            "",
            f"- selected policy: `{result.radius_decision.selected_policy_name}`",
            "- selected full-L1 radius: "
            f"`{result.radius_decision.selected_total_variation_radius}`",
            "- calibration status: "
            f"`{result.radius_decision.status}`",
            f"- selected tap: `{result.selected_dro_tap_vector}`",
            f"- selected tap nonzero: `{result.selected_dro_tap_nonzero}`",
            "- calibration AC costs certified: "
            f"`{result.calibration_evaluation.cost_certification_complete}`",
            "- test AC costs certified: "
            f"`{result.test_evaluation.cost_certification_complete}`",
            "- OOS AC workers/backend/threads: "
            f"`{result.test_evaluation.parallel_workers_effective}/"
            f"{result.test_evaluation.parallel_backend}/"
            f"{result.test_evaluation.ac_solver_threads_per_worker}`",
            "- OOS CALIBRATION wall/work/concurrency: "
            f"`{result.calibration_evaluation.evaluation_wall_seconds:.6g}/"
            f"{result.calibration_evaluation.ac_solver_work_seconds:.6g}/"
            f"{result.calibration_evaluation.ac_solver_concurrency_ratio:.6g}`",
            "- OOS TEST wall/work/concurrency: "
            f"`{result.test_evaluation.evaluation_wall_seconds:.6g}/"
            f"{result.test_evaluation.ac_solver_work_seconds:.6g}/"
            f"{result.test_evaluation.ac_solver_concurrency_ratio:.6g}`",
            "- DRO vs SAA test: "
            f"`{_assessment_status(result.dro_vs_saa_assessment)}`",
            "- DRO vs deterministic test: "
            f"`{_assessment_status(result.dro_vs_deterministic_assessment)}`",
        ))
    return "\n".join(lines) + "\n"


def _normalise_radius_candidates(values):
    try:
        radii = tuple(float(value) for value in values)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("TV radius candidates must be finite") from exc
    if (
        not radii
        or any(not math.isfinite(radius) or radius < 0.0 for radius in radii)
        or len(frozenset(radii)) != len(radii)
        or 0.0 not in radii
    ):
        raise ValueError(
            "TV radius candidates must be unique, nonnegative, and include zero"
        )
    return tuple(sorted(radii))


def _radius_policy_name(radius):
    if radius == 0.0:
        return "saa_rho0"
    token = f"{radius:.6g}".replace(".", "p")
    return f"dro_rho{token}"


def _training_run(name, radius, fingerprint, result):
    return DROTrainingRun(
        policy_name=name,
        source_total_variation_radius=radius,
        training_scenario_set_fingerprint=fingerprint,
        solver_status=str(result.status),
        strict_luo_status=str(result.strict_luo_status),
        integrated_kocuk_luo_status=str(
            result.integrated_kocuk_luo_status
        ),
        tap_vector=(
            tuple(result.best_tap_vector)
            if result.best_tap_vector is not None else None
        ),
        lower_bound=float(result.lower_bound),
        upper_bound=float(result.upper_bound),
        relative_gap=float(result.relative_gap),
        master_iterations=int(result.master_iteration_count),
        scenario_oracle_calls=len(result.oracles),
        spatial_nodes=int(result.spatial_node_count),
        wall_seconds=float(result.wall_seconds),
        scenario_parallel_workers_requested=int(getattr(
            result,
            "scenario_parallel_workers_requested",
            1,
        )),
        scenario_parallel_workers_effective=int(getattr(
            result,
            "scenario_parallel_workers_effective",
            1,
        )),
        scenario_parallel_backend=str(getattr(
            result,
            "scenario_parallel_backend",
            "sequential",
        )),
        ac_solver_threads_per_worker=int(getattr(
            result,
            "ac_solver_threads_per_worker",
            1,
        )),
        scenario_oracle_batch_wall_seconds=float(getattr(
            result,
            "scenario_oracle_batch_wall_seconds",
            0.0,
        )),
        scenario_oracle_work_seconds=float(getattr(
            result,
            "scenario_oracle_work_seconds",
            0.0,
        )),
        scenario_oracle_concurrency_ratio=float(getattr(
            result,
            "scenario_oracle_concurrency_ratio",
            1.0,
        )),
        scenario_parallel_worker_failure_count=int(getattr(
            result,
            "scenario_parallel_worker_failure_count",
            0,
        )),
    )


def _base_result(
    study,
    training_set,
    calibration_batches,
    test_batches,
    radii,
    maximum_mean_cost_increase_fraction,
    cvar_level,
    test_confidence_level,
    oos_ac_time_limit_seconds_per_solve,
    oos_ac_relative_gap_tolerance,
    oos_parallel_workers,
    oos_parallel_backend,
    oos_ac_solver_threads_per_worker,
    training_runs,
):
    return {
        "case_name": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
        "pst_branch_indices": tuple(
            device.branch_index for device in study.pst_devices
        ),
        "tap_domains": tuple(
            device.tap_values for device in study.pst_devices
        ),
        "tap_cost": 0.0,
        "training_scenario_set_fingerprint": training_set.fingerprint,
        "calibration_batch_fingerprints": tuple(
            batch.fingerprint for batch in calibration_batches
        ),
        "test_batch_fingerprints": tuple(
            batch.fingerprint for batch in test_batches
        ),
        "radius_candidates": radii,
        "maximum_mean_cost_increase_fraction": (
            maximum_mean_cost_increase_fraction
        ),
        "cvar_level": cvar_level,
        "test_confidence_level": test_confidence_level,
        "oos_ac_time_limit_seconds_per_solve": (
            oos_ac_time_limit_seconds_per_solve
        ),
        "oos_ac_relative_gap_tolerance": oos_ac_relative_gap_tolerance,
        "oos_parallel_workers_requested": oos_parallel_workers,
        "oos_parallel_backend_requested": oos_parallel_backend,
        "oos_ac_solver_threads_per_worker": (
            oos_ac_solver_threads_per_worker
        ),
        "training_runs": training_runs,
    }


def _assessment_status(assessment):
    return assessment.status if assessment is not None else "NOT_APPLICABLE"


def _selected_tap_nonzero(training_runs, selected_policy_name):
    selected_tap = next(
        (
            run.tap_vector
            for run in training_runs
            if run.policy_name == selected_policy_name
        ),
        None,
    )
    return selected_tap is not None and any(tap != 0 for tap in selected_tap)


def _validate_oos_parallel_resources(*, workers, backend, solver_threads_per_worker):
    for value, label in (
        (workers, "OOS parallel workers"),
        (solver_threads_per_worker, "OOS AC solver threads per worker"),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{label} must be a positive integer")
    if backend not in {"auto", "sequential", "spawn_process"}:
        raise ValueError(
            "OOS parallel backend must be auto, sequential, or spawn_process"
        )
    if workers > 1 and backend == "sequential":
        raise ValueError("sequential OOS backend requires exactly one worker")


def _json_safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_json_safe(item) for item in value)
    return value
