from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, fields, replace
from typing import Callable, Mapping, Sequence

from .matpower_acopf import MatpowerACOPFResult, solve_fixed_tap_acopf
from .matpower_luo import MatpowerLuoResult, solve_matpower_luo_decomposition
from .matpower_network import MatpowerPSTCase
from .matpower_oos_evaluation import (
    DROBenefitAssessment,
    FixedTapPolicy,
    OutOfSampleEvaluationCheckpoint,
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


LUO_INITIAL_TAP_POLICIES = frozenset({
    "master_selected_only",
    "zero_tap_then_master",
})


@dataclass(frozen=True)
class DROTrainingSolverConfiguration:
    method: str
    max_spatial_nodes: int | None
    max_wall_seconds: float | None
    oracle_ac_time_limit_seconds: float
    scenario_parallel_workers: int
    scenario_parallel_backend: str
    ac_solver_threads_per_worker: int
    perspective_obbt_wall_fraction: float
    spatial_continuation_wall_fraction: float | None
    perspective_core_weight: float
    parametric_obbt_variable_names: tuple[str, ...] | None
    require_branching_certificate: bool
    branching_certificate_wall_fraction: float
    initial_tap_policy: str
    perspective_prepass_max_rounds: int
    perspective_prepass_wall_fraction: float
    partition_reference_max_rounds: int
    use_leaf_parametric_cuts: bool
    leaf_parametric_wall_fraction: float
    leaf_artificial_penalty: float
    leaf_local_parametric_obbt_max_targets: int
    leaf_local_parametric_obbt_wall_fraction: float

    def __post_init__(self) -> None:
        if self.method != "M":
            raise ValueError("DRO training solver method must be M")
        if self.initial_tap_policy not in LUO_INITIAL_TAP_POLICIES:
            raise ValueError("DRO Luo initial tap policy is invalid")
        if (
            isinstance(self.partition_reference_max_rounds, bool)
            or not isinstance(self.partition_reference_max_rounds, int)
            or self.partition_reference_max_rounds < 0
        ):
            raise ValueError(
                "DRO partition reference rounds must be a nonnegative integer"
            )
        if (
            self.partition_reference_max_rounds
            and not self.use_leaf_parametric_cuts
        ):
            raise ValueError(
                "DRO partition reference cuts require leaf-parametric cuts"
            )
        if (
            not math.isfinite(self.branching_certificate_wall_fraction)
            or not 0.0 <= self.branching_certificate_wall_fraction < 1.0
        ):
            raise ValueError(
                "DRO branching-certificate wall fraction must lie in [0,1)"
            )
        if (
            self.parametric_obbt_variable_names is not None
            and (
                not self.parametric_obbt_variable_names
                or any(
                    not isinstance(value, str) or not value
                    for value in self.parametric_obbt_variable_names
                )
            )
        ):
            raise ValueError("DRO pOBBT variable names are invalid")

    def to_record(self) -> dict[str, object]:
        record = asdict(self)
        if self.partition_reference_max_rounds == 0:
            record.pop("partition_reference_max_rounds")
        return {
            **record,
            "parametric_obbt_variable_names": (
                list(self.parametric_obbt_variable_names)
                if self.parametric_obbt_variable_names is not None else None
            ),
        }

    @classmethod
    def from_record(
        cls,
        record: Mapping[str, object],
    ) -> DROTrainingSolverConfiguration:
        expected = {field.name for field in fields(cls)}
        legacy = expected - {"partition_reference_max_rounds"}
        if (
            not isinstance(record, Mapping)
            or frozenset(record) not in {
                frozenset(expected),
                frozenset(legacy),
            }
        ):
            raise ValueError("DRO training solver configuration has an invalid schema")
        values = dict(record)
        values.setdefault("partition_reference_max_rounds", 0)
        names = values["parametric_obbt_variable_names"]
        if names is not None:
            if not isinstance(names, list):
                raise ValueError("DRO pOBBT variable names must be an array")
            values["parametric_obbt_variable_names"] = tuple(names)
        try:
            return cls(**values)
        except TypeError as exc:
            raise ValueError(
                "DRO training solver configuration has invalid field types"
            ) from exc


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
            and math.isfinite(self.lower_bound)
            and math.isfinite(self.relative_gap)
            and self.lower_bound <= self.upper_bound + 1e-9
            and self.relative_gap >= 0.0
        )

    def to_record(self) -> dict[str, object]:
        return {
            **asdict(self),
            "tap_vector": (
                list(self.tap_vector) if self.tap_vector is not None else None
            ),
        }

    @classmethod
    def from_record(cls, record: Mapping[str, object]) -> DROTrainingRun:
        if (
            not isinstance(record, Mapping)
            or set(record) != {field.name for field in fields(cls)}
        ):
            raise ValueError("DRO checkpoint training row has an invalid schema")
        tap_vector = record["tap_vector"]
        if tap_vector is not None and (
            not isinstance(tap_vector, list)
            or any(
                isinstance(value, bool) or not isinstance(value, int)
                for value in tap_vector
            )
        ):
            raise ValueError("DRO checkpoint training tap vector is invalid")
        values = dict(record)
        values["tap_vector"] = (
            tuple(tap_vector) if tap_vector is not None else None
        )
        try:
            return cls(**values)
        except TypeError as exc:
            raise ValueError(
                "DRO checkpoint training field types are invalid"
            ) from exc


@dataclass(frozen=True)
class MatpowerDROExperimentCheckpoint:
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
    training_solver_configuration: DROTrainingSolverConfiguration
    training_runs: tuple[DROTrainingRun, ...]
    calibration_checkpoint: OutOfSampleEvaluationCheckpoint | None
    test_checkpoint: OutOfSampleEvaluationCheckpoint | None

    def __post_init__(self) -> None:
        for value, label in (
            (self.case_name, "DRO checkpoint case"),
            (self.dataset_version, "DRO checkpoint dataset version"),
            (self.source_sha256, "DRO checkpoint source hash"),
            (
                self.training_scenario_set_fingerprint,
                "DRO checkpoint training fingerprint",
            ),
        ):
            if not isinstance(value, str) or not value:
                raise ValueError(f"{label} must be nonempty")
        if (
            not self.pst_branch_indices
            or len(self.pst_branch_indices) != len(self.tap_domains)
            or any(
                isinstance(value, bool) or not isinstance(value, int)
                for value in self.pst_branch_indices
            )
            or any(not domain for domain in self.tap_domains)
        ):
            raise ValueError("DRO checkpoint PST identity is invalid")
        if self.tap_cost != 0.0:
            raise ValueError("DRO checkpoint PST tap cost must be zero")
        for values, label in (
            (
                self.calibration_batch_fingerprints,
                "DRO checkpoint calibration fingerprints",
            ),
            (self.test_batch_fingerprints, "DRO checkpoint test fingerprints"),
        ):
            if (
                not values
                or len(frozenset(values)) != len(values)
                or any(not isinstance(value, str) or not value for value in values)
            ):
                raise ValueError(f"{label} are invalid")
        if (
            not self.radius_candidates
            or tuple(sorted(self.radius_candidates)) != self.radius_candidates
            or len(frozenset(self.radius_candidates))
            != len(self.radius_candidates)
        ):
            raise ValueError("DRO checkpoint radius candidates are invalid")
        for value, label in (
            (
                self.maximum_mean_cost_increase_fraction,
                "DRO checkpoint mean-cost fraction",
            ),
            (self.cvar_level, "DRO checkpoint CVaR level"),
            (self.test_confidence_level, "DRO checkpoint confidence level"),
        ):
            if not math.isfinite(value):
                raise ValueError(f"{label} must be finite")
        if self.maximum_mean_cost_increase_fraction < 0.0:
            raise ValueError("DRO checkpoint mean-cost fraction is negative")
        if not 0.0 < self.cvar_level < 1.0:
            raise ValueError("DRO checkpoint CVaR level is invalid")
        if not 0.0 < self.test_confidence_level < 1.0:
            raise ValueError("DRO checkpoint confidence level is invalid")
        names = tuple(run.policy_name for run in self.training_runs)
        if len(frozenset(names)) != len(names):
            raise ValueError("DRO checkpoint training policies are duplicated")
        if (
            self.calibration_checkpoint is not None
            and self.calibration_checkpoint.evaluation_role != "CALIBRATION"
        ):
            raise ValueError("DRO calibration checkpoint role is invalid")
        if (
            self.test_checkpoint is not None
            and (
                self.calibration_checkpoint is None
                or self.test_checkpoint.evaluation_role != "TEST"
            )
        ):
            raise ValueError("DRO test checkpoint ordering or role is invalid")

    def to_record(self) -> dict[str, object]:
        return {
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
            "training_solver_configuration": (
                self.training_solver_configuration.to_record()
            ),
            "training_runs": [
                run.to_record() for run in self.training_runs
            ],
            "calibration_checkpoint": (
                self.calibration_checkpoint.to_record()
                if self.calibration_checkpoint is not None else None
            ),
            "test_checkpoint": (
                self.test_checkpoint.to_record()
                if self.test_checkpoint is not None else None
            ),
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n"

    @classmethod
    def from_record(
        cls,
        record: Mapping[str, object],
    ) -> MatpowerDROExperimentCheckpoint:
        if (
            not isinstance(record, Mapping)
            or set(record) != {field.name for field in fields(cls)}
        ):
            raise ValueError("DRO experiment checkpoint has an invalid schema")
        list_fields = (
            "pst_branch_indices",
            "tap_domains",
            "calibration_batch_fingerprints",
            "test_batch_fingerprints",
            "radius_candidates",
            "training_runs",
        )
        if any(not isinstance(record[key], list) for key in list_fields):
            raise ValueError("DRO experiment checkpoint arrays are invalid")
        values = dict(record)
        values["pst_branch_indices"] = tuple(record["pst_branch_indices"])
        values["tap_domains"] = tuple(
            tuple(domain) for domain in record["tap_domains"]
        )
        values["calibration_batch_fingerprints"] = tuple(
            record["calibration_batch_fingerprints"]
        )
        values["test_batch_fingerprints"] = tuple(
            record["test_batch_fingerprints"]
        )
        values["radius_candidates"] = tuple(record["radius_candidates"])
        values["training_solver_configuration"] = (
            DROTrainingSolverConfiguration.from_record(
                record["training_solver_configuration"]
            )
        )
        values["training_runs"] = tuple(
            DROTrainingRun.from_record(value)
            for value in record["training_runs"]
        )
        for key in ("calibration_checkpoint", "test_checkpoint"):
            value = record[key]
            if value is not None:
                values[key] = OutOfSampleEvaluationCheckpoint.from_record(value)
        try:
            return cls(**values)
        except TypeError as exc:
            raise ValueError(
                "DRO experiment checkpoint field types are invalid"
            ) from exc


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
    training_solver_configuration: DROTrainingSolverConfiguration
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
            "training_solver_configuration": (
                self.training_solver_configuration.to_record()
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
    spatial_continuation_wall_fraction: float | None = 0.25,
    perspective_core_weight: float = 0.9,
    parametric_obbt_variable_names: Sequence[str] | None = None,
    require_branching_certificate: bool = False,
    branching_certificate_wall_fraction: float = 0.0,
    luo_initial_tap_policy: str = "master_selected_only",
    perspective_prepass_max_rounds: int = 0,
    perspective_prepass_wall_fraction: float = 0.25,
    partition_reference_max_rounds: int = 0,
    use_leaf_parametric_cuts: bool = False,
    leaf_parametric_wall_fraction: float = 0.4,
    leaf_artificial_penalty: float = 1e6,
    leaf_local_parametric_obbt_max_targets: int = 0,
    leaf_local_parametric_obbt_wall_fraction: float = 0.4,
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
    checkpoint: MatpowerDROExperimentCheckpoint | None = None,
    progress_callback: Callable[
        [MatpowerDROExperimentCheckpoint],
        None,
    ] | None = None,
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

    training_solver_configuration = DROTrainingSolverConfiguration(
        method="M",
        max_spatial_nodes=max_spatial_nodes,
        max_wall_seconds=luo_max_wall_seconds,
        oracle_ac_time_limit_seconds=oracle_ac_time_limit_seconds,
        scenario_parallel_workers=scenario_parallel_workers,
        scenario_parallel_backend=scenario_parallel_backend,
        ac_solver_threads_per_worker=ac_solver_threads_per_worker,
        perspective_obbt_wall_fraction=perspective_obbt_wall_fraction,
        spatial_continuation_wall_fraction=(
            spatial_continuation_wall_fraction
        ),
        perspective_core_weight=perspective_core_weight,
        parametric_obbt_variable_names=(
            tuple(parametric_obbt_variable_names)
            if parametric_obbt_variable_names is not None else None
        ),
        require_branching_certificate=require_branching_certificate,
        branching_certificate_wall_fraction=(
            branching_certificate_wall_fraction
        ),
        initial_tap_policy=luo_initial_tap_policy,
        perspective_prepass_max_rounds=perspective_prepass_max_rounds,
        perspective_prepass_wall_fraction=perspective_prepass_wall_fraction,
        partition_reference_max_rounds=partition_reference_max_rounds,
        use_leaf_parametric_cuts=use_leaf_parametric_cuts,
        leaf_parametric_wall_fraction=leaf_parametric_wall_fraction,
        leaf_artificial_penalty=leaf_artificial_penalty,
        leaf_local_parametric_obbt_max_targets=(
            leaf_local_parametric_obbt_max_targets
        ),
        leaf_local_parametric_obbt_wall_fraction=(
            leaf_local_parametric_obbt_wall_fraction
        ),
    )
    initial_tap_vector = (
        tuple(0 for _device in study.pst_devices)
        if luo_initial_tap_policy == "zero_tap_then_master" else None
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
        "spatial_continuation_wall_fraction": (
            spatial_continuation_wall_fraction
        ),
        "perspective_core_weight": perspective_core_weight,
        "parametric_obbt_variable_names": parametric_obbt_variable_names,
        "require_branching_certificate": require_branching_certificate,
        "branching_certificate_wall_fraction": (
            branching_certificate_wall_fraction
        ),
        "initial_tap_vector": initial_tap_vector,
        "perspective_prepass_max_rounds": perspective_prepass_max_rounds,
        "perspective_prepass_wall_fraction": perspective_prepass_wall_fraction,
        "partition_reference_max_rounds": partition_reference_max_rounds,
        "use_leaf_parametric_cuts": use_leaf_parametric_cuts,
        "leaf_parametric_wall_fraction": leaf_parametric_wall_fraction,
        "leaf_artificial_penalty": leaf_artificial_penalty,
        "leaf_local_parametric_obbt_max_targets": (
            leaf_local_parametric_obbt_max_targets
        ),
        "leaf_local_parametric_obbt_wall_fraction": (
            leaf_local_parametric_obbt_wall_fraction
        ),
    }
    expected_training = _training_policy_specs(
        radii,
        training_scenario_set.fingerprint,
    )
    checkpoint_state = _new_dro_checkpoint(
        study,
        training_scenario_set,
        calibration,
        tests,
        radii,
        maximum_mean_cost_increase_fraction,
        cvar_level,
        test_confidence_level,
        training_solver_configuration,
    )
    if checkpoint is not None:
        _validate_dro_checkpoint(
            checkpoint,
            expected=checkpoint_state,
            expected_training=expected_training,
            study=study,
            calibration_batches=calibration,
            test_batches=tests,
        )
        checkpoint_state = checkpoint

    training_runs_list = list(checkpoint_state.training_runs)
    checkpoint_prefix_open = True
    for name, radius, fingerprint in expected_training[len(training_runs_list):]:
        if radius is None:
            solve_result = solve_luo(study, **common_solver_kwargs)
        else:
            solve_result = solve_luo(
                study,
                load_scenario_set=training_scenario_set,
                total_variation_radius=radius,
                **common_solver_kwargs,
            )
        run = _training_run(name, radius, fingerprint, solve_result)
        training_runs_list.append(run)
        checkpoint_prefix_open = checkpoint_prefix_open and run.is_solver_certified
        if checkpoint_prefix_open:
            _validate_checkpoint_training_run(run, study)
            checkpoint_state = replace(
                checkpoint_state,
                training_runs=tuple(training_runs_list),
            )
            if progress_callback is not None:
                progress_callback(checkpoint_state)
    training_runs = tuple(training_runs_list)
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
        training_solver_configuration,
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

    def calibration_progress(
        evaluation_checkpoint: OutOfSampleEvaluationCheckpoint,
    ) -> None:
        nonlocal checkpoint_state
        checkpoint_state = replace(
            checkpoint_state,
            calibration_checkpoint=evaluation_checkpoint,
            test_checkpoint=None,
        )
        if progress_callback is not None:
            progress_callback(checkpoint_state)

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
        checkpoint=checkpoint_state.calibration_checkpoint,
        progress_callback=(
            calibration_progress if progress_callback is not None else None
        ),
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

    def test_progress(
        evaluation_checkpoint: OutOfSampleEvaluationCheckpoint,
    ) -> None:
        nonlocal checkpoint_state
        checkpoint_state = replace(
            checkpoint_state,
            test_checkpoint=evaluation_checkpoint,
        )
        if progress_callback is not None:
            progress_callback(checkpoint_state)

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
        checkpoint=checkpoint_state.test_checkpoint,
        progress_callback=(
            test_progress if progress_callback is not None else None
        ),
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
        "- training algorithm: "
        f"`{result.training_solver_configuration.method}/"
        f"{result.training_solver_configuration.initial_tap_policy}/"
        "leaf-parametric="
        f"{result.training_solver_configuration.use_leaf_parametric_cuts}/"
        "partition-reference-rounds="
        f"{result.training_solver_configuration.partition_reference_max_rounds}`",
        "- training spatial nodes/continuation/leaf wall: "
        f"`{result.training_solver_configuration.max_spatial_nodes}/"
        f"{result.training_solver_configuration.spatial_continuation_wall_fraction}/"
        f"{result.training_solver_configuration.leaf_parametric_wall_fraction}`",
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


def _training_policy_specs(radii, training_fingerprint):
    return (
        ("deterministic", None, None),
        *(
            (
                _radius_policy_name(radius),
                radius,
                training_fingerprint,
            )
            for radius in radii
        ),
    )


def _new_dro_checkpoint(
    study,
    training_set,
    calibration_batches,
    test_batches,
    radii,
    maximum_mean_cost_increase_fraction,
    cvar_level,
    test_confidence_level,
    training_solver_configuration,
):
    return MatpowerDROExperimentCheckpoint(
        case_name=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        pst_branch_indices=tuple(
            device.branch_index for device in study.pst_devices
        ),
        tap_domains=tuple(
            device.tap_values for device in study.pst_devices
        ),
        tap_cost=0.0,
        training_scenario_set_fingerprint=training_set.fingerprint,
        calibration_batch_fingerprints=tuple(
            batch.fingerprint for batch in calibration_batches
        ),
        test_batch_fingerprints=tuple(
            batch.fingerprint for batch in test_batches
        ),
        radius_candidates=tuple(radii),
        maximum_mean_cost_increase_fraction=(
            maximum_mean_cost_increase_fraction
        ),
        cvar_level=cvar_level,
        test_confidence_level=test_confidence_level,
        training_solver_configuration=training_solver_configuration,
        training_runs=(),
        calibration_checkpoint=None,
        test_checkpoint=None,
    )


def _validate_dro_checkpoint(
    checkpoint,
    *,
    expected,
    expected_training,
    study,
    calibration_batches,
    test_batches,
):
    if not isinstance(checkpoint, MatpowerDROExperimentCheckpoint):
        raise ValueError("DRO checkpoint has an invalid type")
    dynamic_fields = {
        "training_runs",
        "calibration_checkpoint",
        "test_checkpoint",
    }
    for field in fields(MatpowerDROExperimentCheckpoint):
        if field.name in dynamic_fields:
            continue
        if getattr(checkpoint, field.name) != getattr(expected, field.name):
            raise ValueError(
                f"DRO checkpoint identity mismatch: {field.name}"
            )
    _validate_training_checkpoint_prefix(
        checkpoint.training_runs,
        expected_training,
        study,
    )
    training_complete = (
        len(checkpoint.training_runs) == len(expected_training)
    )
    if checkpoint.calibration_checkpoint is not None and not training_complete:
        raise ValueError(
            "DRO calibration checkpoint requires complete training"
        )
    if checkpoint.test_checkpoint is not None:
        if checkpoint.calibration_checkpoint is None:
            raise ValueError(
                "DRO test checkpoint requires calibration checkpoint"
            )
        calibration_policy_count = len(expected_training) - 1
        expected_calibration_rows = (
            len(calibration_batches)
            * len(calibration_batches[0].scenarios)
            * calibration_policy_count
        )
        if (
            len(checkpoint.calibration_checkpoint.scenario_rows)
            != expected_calibration_rows
        ):
            raise ValueError(
                "DRO test checkpoint requires complete calibration"
            )
    if checkpoint.calibration_checkpoint is not None and (
        checkpoint.calibration_checkpoint.batch_fingerprints
        != tuple(batch.fingerprint for batch in calibration_batches)
    ):
        raise ValueError("DRO calibration checkpoint split mismatch")
    if checkpoint.test_checkpoint is not None and (
        checkpoint.test_checkpoint.batch_fingerprints
        != tuple(batch.fingerprint for batch in test_batches)
    ):
        raise ValueError("DRO test checkpoint split mismatch")


def _validate_training_checkpoint_prefix(runs, expected_training, study):
    if len(runs) > len(expected_training):
        raise ValueError("DRO checkpoint has excess training policies")
    for index, (run, expected_spec) in enumerate(
        zip(runs, expected_training)
    ):
        name, radius, fingerprint = expected_spec
        if (
            run.policy_name != name
            or run.source_total_variation_radius != radius
            or run.training_scenario_set_fingerprint != fingerprint
        ):
            raise ValueError(
                f"DRO checkpoint training prefix mismatch at index {index}"
            )
        try:
            solver_certified = run.is_solver_certified
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(
                "DRO checkpoint training row has invalid numeric fields"
            ) from exc
        if not solver_certified:
            raise ValueError(
                "DRO checkpoint training rows must be solver-certified"
            )
        _validate_checkpoint_training_run(run, study)


def _validate_checkpoint_training_run(run, study):
    if (
        run.tap_vector is None
        or len(run.tap_vector) != len(study.pst_devices)
        or any(
            tap not in device.tap_values
            for tap, device in zip(run.tap_vector, study.pst_devices)
        )
    ):
        raise ValueError("DRO checkpoint training tap vector is invalid")
    integer_fields = (
        (run.master_iterations, "master iterations", 0),
        (run.scenario_oracle_calls, "scenario oracle calls", 0),
        (run.spatial_nodes, "spatial nodes", 0),
        (
            run.scenario_parallel_workers_requested,
            "requested workers",
            1,
        ),
        (
            run.scenario_parallel_workers_effective,
            "effective workers",
            1,
        ),
        (run.ac_solver_threads_per_worker, "solver threads", 1),
        (
            run.scenario_parallel_worker_failure_count,
            "worker failures",
            0,
        ),
    )
    for value, label, minimum in integer_fields:
        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value < minimum
        ):
            raise ValueError(
                f"DRO checkpoint training {label} is invalid"
            )
    if (
        run.scenario_parallel_workers_effective
        > run.scenario_parallel_workers_requested
    ):
        raise ValueError(
            "DRO checkpoint training effective workers exceed requested"
        )
    if (
        not isinstance(run.scenario_parallel_backend, str)
        or run.scenario_parallel_backend not in {
            "sequential",
            "spawn_process",
        }
    ):
        raise ValueError("DRO checkpoint training backend is invalid")
    nonnegative_values = (
        (run.relative_gap, "relative gap"),
        (run.wall_seconds, "wall time"),
        (
            run.scenario_oracle_batch_wall_seconds,
            "oracle batch wall time",
        ),
        (run.scenario_oracle_work_seconds, "oracle work time"),
        (
            run.scenario_oracle_concurrency_ratio,
            "oracle concurrency ratio",
        ),
    )
    for value, label in nonnegative_values:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0.0
        ):
            raise ValueError(
                f"DRO checkpoint training {label} is invalid"
            )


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
    training_solver_configuration,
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
        "training_solver_configuration": training_solver_configuration,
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
