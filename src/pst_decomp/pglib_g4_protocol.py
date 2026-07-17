from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Mapping

from scipy.stats import nct, t as student_t

from .matpower_uncertainty import (
    SpatialLoadGeneratorConfig,
    build_spatial_load_scenario_batches,
    build_spatial_load_scenario_set,
)
from .pglib_small_case_matrix import build_named_publication_study


G4_PROTOCOL_VERSION = "g4_solver_certified_v4"
G4_CHECKPOINT_VERSION = "pglib_g4_checkpoint_v2"
G4_DECISION_RULE = (
    "solver_certified_nonzero_pst_dual_baseline_held_out_paired_95ci"
)
G4_PAIRED_TEST_DESIGN_EFFECT_DZ = 0.5
G4_MINIMUM_PAIRED_TEST_DESIGN_POWER = 0.8
_SUPPORTED_CASES = frozenset({"case5", "case14", "case30", "case57", "case118"})
_PROTOCOL_ID = re.compile(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?")
_ARTIFACT_SUFFIX = _PROTOCOL_ID
_SHA256 = re.compile(r"[0-9a-f]{64}")
_EXPLICIT_BACKENDS = frozenset({"sequential", "spawn_process"})


@dataclass(frozen=True)
class G4ProtocolConfig:
    protocol_id: str
    decision_rule: str
    case_name: str
    pst_count: int
    tap_values: tuple[int, ...]
    placement_baseline_policy: str
    placement_time_limit_seconds: float
    placement_reference_artifact: str
    radius_candidates: tuple[float, ...]
    maximum_mean_cost_increase_fraction: float
    cvar_level: float
    test_confidence_level: float
    training_scenario_count: int
    training_seed: int
    calibration_batch_count: int
    calibration_scenarios_per_batch: int
    calibration_seed: int
    test_batch_count: int
    test_scenarios_per_batch: int
    test_seed: int
    global_log_sigma: float
    local_log_sigma: float
    smoothing_weight: float
    smoothing_steps: int
    minimum_multiplier: float
    maximum_multiplier: float
    max_spatial_nodes: int
    luo_max_wall_seconds: float
    oracle_ac_time_limit_seconds: float
    declared_core_budget: int
    scenario_parallel_workers: int
    scenario_parallel_backend: str
    ac_solver_threads_per_worker: int
    perspective_obbt_wall_fraction: float
    spatial_continuation_wall_fraction: float
    require_branching_certificate: bool
    luo_initial_tap_policy: str
    use_leaf_parametric_cuts: bool
    leaf_parametric_wall_fraction: float
    leaf_artificial_penalty: float
    leaf_local_parametric_obbt_max_targets: int
    leaf_local_parametric_obbt_wall_fraction: float
    oos_ac_time_limit_seconds_per_solve: float
    oos_ac_relative_gap_tolerance: float
    oos_parallel_workers: int
    oos_parallel_backend: str
    oos_ac_solver_threads_per_worker: int
    artifact_suffix: str
    process_timeout_seconds: float

    def __post_init__(self) -> None:
        if (
            not isinstance(self.protocol_id, str)
            or _PROTOCOL_ID.fullmatch(self.protocol_id) is None
        ):
            raise ValueError("G4 protocol id must be lowercase alphanumeric")
        if self.decision_rule != G4_DECISION_RULE:
            raise ValueError("formal G4 decision rule is immutable")
        if self.case_name not in _SUPPORTED_CASES:
            raise ValueError("formal G4 case is unsupported")
        _positive_integer(self.pst_count, "G4 PST count")
        if (
            len(self.tap_values) < 2
            or tuple(sorted(self.tap_values)) != self.tap_values
            or len(frozenset(self.tap_values)) != len(self.tap_values)
            or 0 not in self.tap_values
            or not any(value != 0 for value in self.tap_values)
            or any(
                isinstance(value, bool) or not isinstance(value, int)
                for value in self.tap_values
            )
        ):
            raise ValueError(
                "G4 tap domain must be sorted, unique, integral, and contain "
                "zero and a nonzero tap"
            )
        if self.placement_baseline_policy != "strict_optimal":
            raise ValueError("formal G4 placement policy must be strict_optimal")
        _positive_finite(
            self.placement_time_limit_seconds,
            "G4 placement time limit",
        )
        if (
            not isinstance(self.placement_reference_artifact, str)
            or not self.placement_reference_artifact
        ):
            raise ValueError("formal G4 requires a placement reference artifact")
        if (
            not self.radius_candidates
            or tuple(sorted(self.radius_candidates)) != self.radius_candidates
            or len(frozenset(self.radius_candidates)) != len(self.radius_candidates)
            or 0.0 not in self.radius_candidates
            or not any(value > 0.0 for value in self.radius_candidates)
            or any(
                not math.isfinite(value) or value < 0.0 or value > 2.0
                for value in self.radius_candidates
            )
        ):
            raise ValueError(
                "G4 radii must be sorted, unique, in [0,2], and include zero and a positive radius"
            )
        _nonnegative_finite(
            self.maximum_mean_cost_increase_fraction,
            "G4 mean-cost increase fraction",
        )
        for value, label in (
            (self.cvar_level, "G4 CVaR level"),
            (self.test_confidence_level, "G4 test confidence level"),
        ):
            if not math.isfinite(value) or not 0.0 < value < 1.0:
                raise ValueError(f"{label} must lie strictly between zero and one")
        if not math.isclose(self.cvar_level, 0.95, abs_tol=1e-12):
            raise ValueError("formal G4 CVaR level must be 0.95")
        if not math.isclose(self.test_confidence_level, 0.95, abs_tol=1e-12):
            raise ValueError("formal G4 confidence level must be 0.95")

        for value, label in (
            (self.training_scenario_count, "G4 training scenario count"),
            (self.calibration_batch_count, "G4 calibration batch count"),
            (
                self.calibration_scenarios_per_batch,
                "G4 calibration scenarios per batch",
            ),
            (self.test_batch_count, "G4 test batch count"),
            (self.test_scenarios_per_batch, "G4 test scenarios per batch"),
        ):
            _positive_integer(value, label)
            if value < 20:
                raise ValueError(f"formal {label} must be at least 20")
        paired_power = paired_upper_ci_detection_power(
            self.test_batch_count,
            effect_size_dz=G4_PAIRED_TEST_DESIGN_EFFECT_DZ,
            confidence_level=self.test_confidence_level,
        )
        if paired_power < G4_MINIMUM_PAIRED_TEST_DESIGN_POWER:
            raise ValueError(
                "formal G4 TEST batches do not meet the paired-test "
                "design-power floor"
            )
        for value, label in (
            (self.training_seed, "G4 training seed"),
            (self.calibration_seed, "G4 calibration seed"),
            (self.test_seed, "G4 test seed"),
        ):
            _nonnegative_integer(value, label)
        if len({self.training_seed, self.calibration_seed, self.test_seed}) != 3:
            raise ValueError("G4 TRAIN/CALIBRATION/TEST seeds must be distinct")
        generator_common = {
            "global_log_sigma": self.global_log_sigma,
            "local_log_sigma": self.local_log_sigma,
            "smoothing_weight": self.smoothing_weight,
            "smoothing_steps": self.smoothing_steps,
            "minimum_multiplier": self.minimum_multiplier,
            "maximum_multiplier": self.maximum_multiplier,
        }
        for count, seed in (
            (self.training_scenario_count, self.training_seed),
            (self.calibration_scenarios_per_batch, self.calibration_seed),
            (self.test_scenarios_per_batch, self.test_seed),
        ):
            SpatialLoadGeneratorConfig(
                scenario_count=count,
                seed=seed,
                **generator_common,
            )

        _positive_integer(self.max_spatial_nodes, "G4 maximum spatial nodes")
        if self.max_spatial_nodes < 3:
            raise ValueError("formal G4 spatial tree must allow at least one split")
        for value, label in (
            (self.luo_max_wall_seconds, "G4 Luo wall limit"),
            (self.oracle_ac_time_limit_seconds, "G4 oracle AC time limit"),
            (
                self.oos_ac_time_limit_seconds_per_solve,
                "G4 OOS AC time limit",
            ),
            (self.process_timeout_seconds, "G4 process timeout"),
        ):
            _positive_finite(value, label)
        _positive_integer(self.declared_core_budget, "G4 declared core budget")
        _parallel_contract(
            self.scenario_parallel_workers,
            self.scenario_parallel_backend,
            self.ac_solver_threads_per_worker,
            label="G4 scenario",
        )
        _parallel_contract(
            self.oos_parallel_workers,
            self.oos_parallel_backend,
            self.oos_ac_solver_threads_per_worker,
            label="G4 OOS",
        )
        for workers, threads, label in (
            (
                self.scenario_parallel_workers,
                self.ac_solver_threads_per_worker,
                "scenario",
            ),
            (
                self.oos_parallel_workers,
                self.oos_ac_solver_threads_per_worker,
                "OOS",
            ),
        ):
            if workers * threads > self.declared_core_budget:
                raise ValueError(
                    f"G4 {label} resources exceed the declared core budget"
                )
        if (
            not math.isfinite(self.perspective_obbt_wall_fraction)
            or not 0.0 < self.perspective_obbt_wall_fraction < 1.0
        ):
            raise ValueError("G4 pOBBT wall fraction must lie in (0,1)")
        if (
            not math.isfinite(self.spatial_continuation_wall_fraction)
            or not 0.0 < self.spatial_continuation_wall_fraction < 1.0
        ):
            raise ValueError(
                "G4 spatial continuation wall fraction must lie in (0,1)"
            )
        if self.require_branching_certificate is not True:
            raise ValueError(
                "formal G4 training requires the integrated spatial branching certificate"
            )
        if self.luo_initial_tap_policy != "zero_tap_then_master":
            raise ValueError(
                "formal G4 training requires zero_tap_then_master initialization"
            )
        if self.use_leaf_parametric_cuts is not True:
            raise ValueError(
                "formal G4 training requires all-leaf parametric CGLP cuts"
            )
        for value, label in (
            (self.leaf_parametric_wall_fraction, "G4 leaf-parametric wall fraction"),
            (
                self.leaf_local_parametric_obbt_wall_fraction,
                "G4 leaf-local pOBBT wall fraction",
            ),
        ):
            if not math.isfinite(value) or not 0.0 < value < 1.0:
                raise ValueError(f"{label} must lie in (0,1)")
        _positive_finite(
            self.leaf_artificial_penalty,
            "G4 leaf artificial penalty",
        )
        _nonnegative_integer(
            self.leaf_local_parametric_obbt_max_targets,
            "G4 leaf-local pOBBT target limit",
        )
        if (
            not math.isfinite(self.oos_ac_relative_gap_tolerance)
            or self.oos_ac_relative_gap_tolerance < 0.0
            or self.oos_ac_relative_gap_tolerance > 1e-6
        ):
            raise ValueError("formal G4 OOS AC gap tolerance cannot exceed 1e-6")
        if (
            not isinstance(self.artifact_suffix, str)
            or _ARTIFACT_SUFFIX.fullmatch(self.artifact_suffix) is None
        ):
            raise ValueError("G4 artifact suffix must be lowercase alphanumeric")
        if self.process_timeout_seconds < self.declared_hard_wall_upper_bound_seconds + 300.0:
            raise ValueError(
                "G4 process timeout must exceed declared solver wall budgets by 300 seconds"
            )

    @property
    def training_policy_count(self) -> int:
        return 1 + len(self.radius_candidates)

    @property
    def calibration_ac_request_count(self) -> int:
        return (
            self.calibration_batch_count
            * self.calibration_scenarios_per_batch
            * len(self.radius_candidates)
        )

    @property
    def maximum_test_ac_request_count(self) -> int:
        return self.test_batch_count * self.test_scenarios_per_batch * 3

    @property
    def minimum_test_ac_request_count(self) -> int:
        return self.test_batch_count * self.test_scenarios_per_batch * 2

    @property
    def maximum_oos_ac_request_count(self) -> int:
        return self.calibration_ac_request_count + self.maximum_test_ac_request_count

    @property
    def declared_hard_wall_upper_bound_seconds(self) -> float:
        training = self.training_policy_count * self.luo_max_wall_seconds
        calibration_waves = math.ceil(
            self.calibration_ac_request_count / self.oos_parallel_workers
        )
        test_waves = math.ceil(
            self.maximum_test_ac_request_count / self.oos_parallel_workers
        )
        return training + (
            calibration_waves + test_waves
        ) * self.oos_ac_time_limit_seconds_per_solve

    def to_record(self) -> dict[str, object]:
        return asdict(self)

    @classmethod
    def from_record(cls, record: Mapping[str, object]) -> G4ProtocolConfig:
        if not isinstance(record, Mapping):
            raise ValueError("G4 protocol configuration must be an object")
        expected = {field.name for field in fields(cls)}
        missing = expected - set(record)
        unknown = set(record) - expected
        if missing or unknown:
            raise ValueError(
                f"G4 protocol keys mismatch; missing={sorted(missing)}, unknown={sorted(unknown)}"
            )
        values = dict(record)
        values["tap_values"] = _integer_tuple(values["tap_values"], "G4 tap values")
        values["radius_candidates"] = _float_tuple(
            values["radius_candidates"],
            "G4 radius candidates",
        )
        try:
            return cls(**values)
        except TypeError as exc:
            raise ValueError("G4 protocol configuration has invalid field types") from exc


@dataclass(frozen=True)
class G4ProtocolPlan:
    config: G4ProtocolConfig
    protocol_version: str
    checkpoint_version: str
    dataset_case_name: str
    dataset_version: str
    source_sha256: str
    pst_branch_indices: tuple[int, ...]
    pst_endpoints: tuple[tuple[int, int], ...]
    pst_on_cycle: bool
    tap_domains: tuple[tuple[int, ...], ...]
    tap_cost: float
    placement_reference_sha256: str
    training_scenario_set_fingerprint: str
    calibration_batch_fingerprints: tuple[str, ...]
    test_batch_fingerprints: tuple[str, ...]
    scenario_manifest_payload_sha256: str
    ordered_factor_hashes_sha256: str
    unique_factor_count: int
    training_policy_count: int
    calibration_ac_request_count: int
    minimum_test_ac_request_count: int
    maximum_test_ac_request_count: int
    maximum_oos_ac_request_count: int
    declared_hard_wall_upper_bound_seconds: float
    paired_test_design_effect_dz: float
    paired_test_design_power: float
    minimum_paired_test_design_power: float
    expected_raw_artifact_path: str
    expected_report_path: str
    expected_scenario_manifest_path: str
    command_template: tuple[str, ...]
    fingerprint: str

    def to_record(self) -> dict[str, object]:
        return {
            "config": self.config.to_record(),
            "protocol_version": self.protocol_version,
            "checkpoint_version": self.checkpoint_version,
            "dataset_case_name": self.dataset_case_name,
            "dataset_version": self.dataset_version,
            "source_sha256": self.source_sha256,
            "pst_branch_indices": list(self.pst_branch_indices),
            "pst_endpoints": [list(value) for value in self.pst_endpoints],
            "pst_on_cycle": self.pst_on_cycle,
            "tap_domains": [list(value) for value in self.tap_domains],
            "tap_cost": self.tap_cost,
            "placement_reference_sha256": self.placement_reference_sha256,
            "training_scenario_set_fingerprint": (
                self.training_scenario_set_fingerprint
            ),
            "calibration_batch_fingerprints": list(
                self.calibration_batch_fingerprints
            ),
            "test_batch_fingerprints": list(self.test_batch_fingerprints),
            "scenario_manifest_payload_sha256": (
                self.scenario_manifest_payload_sha256
            ),
            "ordered_factor_hashes_sha256": self.ordered_factor_hashes_sha256,
            "unique_factor_count": self.unique_factor_count,
            "training_policy_count": self.training_policy_count,
            "calibration_ac_request_count": self.calibration_ac_request_count,
            "minimum_test_ac_request_count": self.minimum_test_ac_request_count,
            "maximum_test_ac_request_count": self.maximum_test_ac_request_count,
            "maximum_oos_ac_request_count": self.maximum_oos_ac_request_count,
            "declared_hard_wall_upper_bound_seconds": (
                self.declared_hard_wall_upper_bound_seconds
            ),
            "paired_test_design_effect_dz": (
                self.paired_test_design_effect_dz
            ),
            "paired_test_design_power": self.paired_test_design_power,
            "minimum_paired_test_design_power": (
                self.minimum_paired_test_design_power
            ),
            "expected_raw_artifact_path": self.expected_raw_artifact_path,
            "expected_report_path": self.expected_report_path,
            "expected_scenario_manifest_path": (
                self.expected_scenario_manifest_path
            ),
            "command_template": list(self.command_template),
            "fingerprint": self.fingerprint,
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        ) + "\n"


@dataclass(frozen=True)
class G4ProtocolRegistration:
    protocol_id: str
    spec_path: str
    plan_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.protocol_id, str)
            or _PROTOCOL_ID.fullmatch(self.protocol_id) is None
        ):
            raise ValueError("G4 registration protocol id is invalid")
        if not isinstance(self.spec_path, str) or not self.spec_path:
            raise ValueError("G4 registration spec path must be nonempty")
        if (
            not isinstance(self.plan_fingerprint, str)
            or _SHA256.fullmatch(self.plan_fingerprint) is None
        ):
            raise ValueError("G4 registration plan fingerprint must be SHA-256")

    @classmethod
    def from_record(cls, record: Mapping[str, object]) -> G4ProtocolRegistration:
        if not isinstance(record, Mapping) or set(record) != {
            "protocol_id",
            "spec_path",
            "plan_fingerprint",
        }:
            raise ValueError("G4 registration must have the exact frozen schema")
        try:
            return cls(
                protocol_id=record["protocol_id"],
                spec_path=record["spec_path"],
                plan_fingerprint=record["plan_fingerprint"],
            )
        except TypeError as exc:
            raise ValueError("G4 registration field types are invalid") from exc


def build_g4_protocol_plan(
    config: G4ProtocolConfig,
    *,
    project_root: str | Path = ".",
) -> G4ProtocolPlan:
    root = Path(project_root).resolve()
    reference_path = _resolve_project_path(
        config.placement_reference_artifact,
        root,
    )
    if not reference_path.is_file():
        raise ValueError(
            f"G4 placement reference artifact does not exist: {reference_path}"
        )
    named = build_named_publication_study(
        config.case_name,
        pst_count=config.pst_count,
        tap_values=config.tap_values,
        placement_baseline_policy=config.placement_baseline_policy,
        placement_time_limit_seconds=config.placement_time_limit_seconds,
        placement_reference_artifact=reference_path,
    )
    study = named.study
    common = {
        "global_log_sigma": config.global_log_sigma,
        "local_log_sigma": config.local_log_sigma,
        "smoothing_weight": config.smoothing_weight,
        "smoothing_steps": config.smoothing_steps,
        "minimum_multiplier": config.minimum_multiplier,
        "maximum_multiplier": config.maximum_multiplier,
    }
    training = build_spatial_load_scenario_set(
        study,
        role="TRAIN",
        config=SpatialLoadGeneratorConfig(
            scenario_count=config.training_scenario_count,
            seed=config.training_seed,
            **common,
        ),
    )
    calibration = build_spatial_load_scenario_batches(
        study,
        role="CALIBRATION",
        config=SpatialLoadGeneratorConfig(
            scenario_count=config.calibration_scenarios_per_batch,
            seed=config.calibration_seed,
            **common,
        ),
        batch_count=config.calibration_batch_count,
    )
    tests = build_spatial_load_scenario_batches(
        study,
        role="TEST",
        config=SpatialLoadGeneratorConfig(
            scenario_count=config.test_scenarios_per_batch,
            seed=config.test_seed,
            **common,
        ),
        batch_count=config.test_batch_count,
    )
    factor_groups = tuple(
        tuple(scenario.factor_sha256 for scenario in scenario_set.scenarios)
        for scenario_set in (training, *calibration, *tests)
    )
    flattened_factor_hashes = tuple(
        value for group in factor_groups for value in group
    )
    if len(frozenset(flattened_factor_hashes)) != len(flattened_factor_hashes):
        raise ValueError("G4 generated split factor rows are not disjoint")
    manifest_payload = {
        "training": training.to_record(),
        "calibration_batches": [batch.to_record() for batch in calibration],
        "test_batches": [batch.to_record() for batch in tests],
    }
    branch_indices = tuple(device.branch_index for device in study.pst_devices)
    endpoints = tuple(
        (
            study.network.branches[index].from_bus,
            study.network.branches[index].to_bus,
        )
        for index in branch_indices
    )
    tap_domains = tuple(device.tap_values for device in study.pst_devices)
    raw_path, report_path, manifest_path = g4_result_paths(config)
    body = {
        "config": config.to_record(),
        "protocol_version": G4_PROTOCOL_VERSION,
        "checkpoint_version": G4_CHECKPOINT_VERSION,
        "dataset_case_name": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
        "pst_branch_indices": list(branch_indices),
        "pst_endpoints": [list(value) for value in endpoints],
        "pst_on_cycle": True,
        "tap_domains": [list(value) for value in tap_domains],
        "tap_cost": 0.0,
        "placement_reference_sha256": hashlib.sha256(
            reference_path.read_bytes()
        ).hexdigest(),
        "training_scenario_set_fingerprint": training.fingerprint,
        "calibration_batch_fingerprints": [
            batch.fingerprint for batch in calibration
        ],
        "test_batch_fingerprints": [batch.fingerprint for batch in tests],
        "scenario_manifest_payload_sha256": _record_fingerprint(
            manifest_payload
        ),
        "ordered_factor_hashes_sha256": _record_fingerprint(
            list(flattened_factor_hashes)
        ),
        "unique_factor_count": len(flattened_factor_hashes),
        "training_policy_count": config.training_policy_count,
        "calibration_ac_request_count": config.calibration_ac_request_count,
        "minimum_test_ac_request_count": config.minimum_test_ac_request_count,
        "maximum_test_ac_request_count": config.maximum_test_ac_request_count,
        "maximum_oos_ac_request_count": config.maximum_oos_ac_request_count,
        "declared_hard_wall_upper_bound_seconds": (
            config.declared_hard_wall_upper_bound_seconds
        ),
        "paired_test_design_effect_dz": G4_PAIRED_TEST_DESIGN_EFFECT_DZ,
        "paired_test_design_power": paired_upper_ci_detection_power(
            config.test_batch_count,
            effect_size_dz=G4_PAIRED_TEST_DESIGN_EFFECT_DZ,
            confidence_level=config.test_confidence_level,
        ),
        "minimum_paired_test_design_power": (
            G4_MINIMUM_PAIRED_TEST_DESIGN_POWER
        ),
        "expected_raw_artifact_path": str(raw_path),
        "expected_report_path": str(report_path),
        "expected_scenario_manifest_path": str(manifest_path),
        "command_template": list(_g4_command_template(config)),
    }
    fingerprint = _record_fingerprint(body)
    return G4ProtocolPlan(
        config=config,
        protocol_version=G4_PROTOCOL_VERSION,
        checkpoint_version=G4_CHECKPOINT_VERSION,
        dataset_case_name=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        pst_branch_indices=branch_indices,
        pst_endpoints=endpoints,
        pst_on_cycle=True,
        tap_domains=tap_domains,
        tap_cost=0.0,
        placement_reference_sha256=body["placement_reference_sha256"],
        training_scenario_set_fingerprint=training.fingerprint,
        calibration_batch_fingerprints=tuple(
            batch.fingerprint for batch in calibration
        ),
        test_batch_fingerprints=tuple(batch.fingerprint for batch in tests),
        scenario_manifest_payload_sha256=body[
            "scenario_manifest_payload_sha256"
        ],
        ordered_factor_hashes_sha256=body["ordered_factor_hashes_sha256"],
        unique_factor_count=len(flattened_factor_hashes),
        training_policy_count=config.training_policy_count,
        calibration_ac_request_count=config.calibration_ac_request_count,
        minimum_test_ac_request_count=config.minimum_test_ac_request_count,
        maximum_test_ac_request_count=config.maximum_test_ac_request_count,
        maximum_oos_ac_request_count=config.maximum_oos_ac_request_count,
        declared_hard_wall_upper_bound_seconds=(
            config.declared_hard_wall_upper_bound_seconds
        ),
        paired_test_design_effect_dz=body[
            "paired_test_design_effect_dz"
        ],
        paired_test_design_power=body["paired_test_design_power"],
        minimum_paired_test_design_power=body[
            "minimum_paired_test_design_power"
        ],
        expected_raw_artifact_path=str(raw_path),
        expected_report_path=str(report_path),
        expected_scenario_manifest_path=str(manifest_path),
        command_template=_g4_command_template(config),
        fingerprint=fingerprint,
    )


def paired_upper_ci_detection_power(
    batch_count: int,
    *,
    effect_size_dz: float,
    confidence_level: float,
) -> float:
    if (
        isinstance(batch_count, bool)
        or not isinstance(batch_count, int)
        or batch_count < 2
    ):
        raise ValueError("paired-test power requires at least two batches")
    if not math.isfinite(effect_size_dz) or effect_size_dz <= 0.0:
        raise ValueError("paired-test design effect must be positive")
    if not math.isfinite(confidence_level) or not 0.5 < confidence_level < 1.0:
        raise ValueError("paired-test confidence level must lie in (0.5,1)")
    degrees_of_freedom = batch_count - 1
    alpha = 1.0 - confidence_level
    critical = float(
        student_t.ppf(1.0 - alpha / 2.0, degrees_of_freedom)
    )
    noncentrality = -effect_size_dz * math.sqrt(batch_count)
    return float(
        nct.cdf(-critical, degrees_of_freedom, noncentrality)
    )


def validate_g4_registration(
    registration: G4ProtocolRegistration,
    plan: G4ProtocolPlan,
) -> None:
    if registration.protocol_id != plan.config.protocol_id:
        raise ValueError("G4 registration protocol id does not match the plan")
    if registration.plan_fingerprint != plan.fingerprint:
        raise ValueError("G4 registration fingerprint does not match the plan")


def g4_command(
    plan: G4ProtocolPlan,
    *,
    python_executable: str,
    checkpoint_path: str | Path,
    resume: bool = False,
) -> tuple[str, ...]:
    command = tuple(
        python_executable
        if token == "{python_executable}"
        else plan.fingerprint
        if token == "{plan_fingerprint}"
        else str(checkpoint_path)
        if token == "{checkpoint_path}"
        else token
        for token in plan.command_template
    )
    if any(token.startswith("{") and token.endswith("}") for token in command):
        raise ValueError("G4 command contains an unresolved placeholder")
    if resume:
        command += ("--resume-from-checkpoint",)
    return command


def g4_result_paths(
    config: G4ProtocolConfig,
) -> tuple[Path, Path, Path]:
    pst_suffix = "" if config.pst_count == 1 else f"_pst{config.pst_count}"
    stem = (
        f"pglib_{config.case_name}{pst_suffix}_dro_g4_"
        f"{config.artifact_suffix}"
    )
    root = Path("results/experiments")
    return (
        root / f"{stem}.json",
        root / f"{stem}.md",
        root / f"{stem}_scenario_manifest.json",
    )


@dataclass(frozen=True)
class G4ArtifactObservation:
    protocol_id: str
    plan_fingerprint: str
    artifact_path: str
    artifact_sha256: str | None
    scenario_manifest_path: str
    scenario_manifest_sha256: str | None
    eligible: bool
    audit_errors: tuple[str, ...]
    artifact_status: str
    termination_reason: str
    selected_policy_name: str | None
    selected_total_variation_radius: float | None
    selected_tap_vector: tuple[int, ...]
    selected_tap_nonzero: bool | None
    training_policy_count: int
    calibration_ac_oracle_calls: int | None
    test_ac_oracle_calls: int | None

    def to_record(self) -> dict[str, object]:
        return asdict(self)


def observe_g4_artifact(
    plan: G4ProtocolPlan,
    artifact_path: str | Path,
    *,
    scenario_manifest_path: str | Path | None = None,
) -> G4ArtifactObservation:
    path = Path(artifact_path)
    manifest_path = Path(
        scenario_manifest_path or plan.expected_scenario_manifest_path
    )
    errors: list[str] = []
    raw, record = _load_json_object(path, "artifact", errors)
    manifest_raw, manifest = _load_json_object(
        manifest_path,
        "scenario_manifest",
        errors,
    )
    _audit_g4_identity(plan, record, errors)
    _audit_g4_manifest(plan, manifest, errors)
    training_runs = record.get("training_runs")
    if not isinstance(training_runs, list):
        errors.append("training_runs_missing")
        training_runs = []
    _audit_g4_training(plan, training_runs, errors)
    status = str(record.get("status", "MISSING"))
    if status not in {"PASS", "NO_DRO_BENEFIT", "PARTIAL"}:
        errors.append("artifact_status_invalid")
    complete_status = status in {"PASS", "NO_DRO_BENEFIT"}
    if complete_status:
        _audit_complete_training(training_runs, errors)
    radius_decision = record.get("radius_decision")
    selected_policy = None
    selected_radius = None
    if isinstance(radius_decision, dict):
        selected_policy = _string_or_none(radius_decision.get("selected_policy_name"))
        selected_radius = _finite_float_or_none(
            radius_decision.get("selected_total_variation_radius")
        )
        _audit_radius_decision(plan, radius_decision, errors)
    elif radius_decision is not None:
        errors.append("radius_decision_invalid")
    selected_tap = _integer_tuple_or_empty(record.get("selected_dro_tap_vector"))
    selected_nonzero = record.get("selected_dro_tap_nonzero")
    if selected_nonzero not in {True, False, None}:
        errors.append("selected_tap_nonzero_invalid")
        selected_nonzero = None
    if selected_tap:
        if not _tap_in_plan(plan, selected_tap):
            errors.append("selected_tap_outside_frozen_domain")
        if selected_nonzero is not any(value != 0 for value in selected_tap):
            errors.append("selected_tap_nonzero_inconsistent")
    elif selected_nonzero is not None:
        errors.append("selected_tap_missing")
    if selected_policy is not None:
        selected_training = next(
            (
                run for run in training_runs
                if isinstance(run, dict)
                and run.get("policy_name") == selected_policy
            ),
            None,
        )
        if not isinstance(selected_training, dict):
            errors.append("selected_policy_missing_from_training")
        elif _integer_tuple_or_empty(
            selected_training.get("tap_vector")
        ) != selected_tap:
            errors.append("selected_tap_does_not_match_training_policy")

    calibration = record.get("calibration_evaluation")
    tests = record.get("test_evaluation")
    calibration_calls = _evaluation_oracle_calls(calibration)
    test_calls = _evaluation_oracle_calls(tests)
    if complete_status:
        _audit_evaluation(
            plan,
            calibration,
            role="CALIBRATION",
            expected_fingerprints=plan.calibration_batch_fingerprints,
            expected_scenarios_per_batch=plan.config.calibration_scenarios_per_batch,
            expected_policy_names=tuple(
                _radius_policy_name(value)
                for value in plan.config.radius_candidates
            ),
            errors=errors,
        )
        expected_test_names = ["deterministic", _radius_policy_name(0.0)]
        if selected_policy not in expected_test_names and selected_policy is not None:
            expected_test_names.append(selected_policy)
        _audit_evaluation(
            plan,
            tests,
            role="TEST",
            expected_fingerprints=plan.test_batch_fingerprints,
            expected_scenarios_per_batch=plan.config.test_scenarios_per_batch,
            expected_policy_names=tuple(expected_test_names),
            errors=errors,
        )
        if record.get("checkpoint_calibration_row_count") != calibration_calls:
            errors.append("checkpoint_calibration_row_count_mismatch")
        if record.get("checkpoint_test_row_count") != test_calls:
            errors.append("checkpoint_test_row_count_mismatch")
        if not isinstance(radius_decision, dict):
            errors.append("complete_artifact_missing_radius_decision")
    if status == "PASS":
        _audit_positive_g4(
            plan,
            record,
            selected_policy=selected_policy,
            selected_radius=selected_radius,
            selected_tap=selected_tap,
            selected_nonzero=selected_nonzero,
            errors=errors,
        )
    elif status == "NO_DRO_BENEFIT":
        _audit_negative_g4(
            record,
            selected_radius=selected_radius,
            errors=errors,
        )
    elif record.get("termination_reason") == "held_out_dro_benefit_certified":
        errors.append("partial_artifact_claims_positive_termination")

    return G4ArtifactObservation(
        protocol_id=plan.config.protocol_id,
        plan_fingerprint=plan.fingerprint,
        artifact_path=str(path),
        artifact_sha256=(hashlib.sha256(raw).hexdigest() if raw else None),
        scenario_manifest_path=str(manifest_path),
        scenario_manifest_sha256=(
            hashlib.sha256(manifest_raw).hexdigest() if manifest_raw else None
        ),
        eligible=not errors,
        audit_errors=tuple(errors),
        artifact_status=status,
        termination_reason=str(record.get("termination_reason", "MISSING")),
        selected_policy_name=selected_policy,
        selected_total_variation_radius=selected_radius,
        selected_tap_vector=selected_tap,
        selected_tap_nonzero=selected_nonzero,
        training_policy_count=len(training_runs),
        calibration_ac_oracle_calls=calibration_calls,
        test_ac_oracle_calls=test_calls,
    )


def _audit_g4_identity(plan, record, errors):
    expected = {
        "protocol_id": plan.config.protocol_id,
        "protocol_plan_fingerprint": plan.fingerprint,
        "case_name": plan.dataset_case_name,
        "dataset_version": plan.dataset_version,
        "source_sha256": plan.source_sha256,
        "pst_branch_indices": list(plan.pst_branch_indices),
        "tap_domains": [list(value) for value in plan.tap_domains],
        "tap_cost": 0.0,
        "training_scenario_set_fingerprint": (
            plan.training_scenario_set_fingerprint
        ),
        "calibration_batch_fingerprints": list(
            plan.calibration_batch_fingerprints
        ),
        "test_batch_fingerprints": list(plan.test_batch_fingerprints),
        "radius_candidates": list(plan.config.radius_candidates),
        "maximum_mean_cost_increase_fraction": (
            plan.config.maximum_mean_cost_increase_fraction
        ),
        "cvar_level": plan.config.cvar_level,
        "test_confidence_level": plan.config.test_confidence_level,
        "oos_ac_time_limit_seconds_per_solve": (
            plan.config.oos_ac_time_limit_seconds_per_solve
        ),
        "oos_ac_relative_gap_tolerance": (
            plan.config.oos_ac_relative_gap_tolerance
        ),
        "oos_parallel_workers_requested": plan.config.oos_parallel_workers,
        "oos_parallel_backend_requested": plan.config.oos_parallel_backend,
        "oos_ac_solver_threads_per_worker": (
            plan.config.oos_ac_solver_threads_per_worker
        ),
        "training_solver_configuration": {
            "method": "M",
            "max_spatial_nodes": plan.config.max_spatial_nodes,
            "max_wall_seconds": plan.config.luo_max_wall_seconds,
            "oracle_ac_time_limit_seconds": (
                plan.config.oracle_ac_time_limit_seconds
            ),
            "scenario_parallel_workers": (
                plan.config.scenario_parallel_workers
            ),
            "scenario_parallel_backend": (
                plan.config.scenario_parallel_backend
            ),
            "ac_solver_threads_per_worker": (
                plan.config.ac_solver_threads_per_worker
            ),
            "perspective_obbt_wall_fraction": (
                plan.config.perspective_obbt_wall_fraction
            ),
            "spatial_continuation_wall_fraction": (
                plan.config.spatial_continuation_wall_fraction
            ),
            "perspective_core_weight": 0.9,
            "parametric_obbt_variable_names": [
                name
                for branch_index in plan.pst_branch_indices
                for name in (f"cij_{branch_index}", f"sij_{branch_index}")
            ],
            "require_branching_certificate": (
                plan.config.require_branching_certificate
            ),
            "branching_certificate_wall_fraction": 0.0,
            "initial_tap_policy": plan.config.luo_initial_tap_policy,
            "perspective_prepass_max_rounds": 0,
            "perspective_prepass_wall_fraction": 0.25,
            "use_leaf_parametric_cuts": (
                plan.config.use_leaf_parametric_cuts
            ),
            "leaf_parametric_wall_fraction": (
                plan.config.leaf_parametric_wall_fraction
            ),
            "leaf_artificial_penalty": (
                plan.config.leaf_artificial_penalty
            ),
            "leaf_local_parametric_obbt_max_targets": (
                plan.config.leaf_local_parametric_obbt_max_targets
            ),
            "leaf_local_parametric_obbt_wall_fraction": (
                plan.config.leaf_local_parametric_obbt_wall_fraction
            ),
        },
        "checkpoint_version": G4_CHECKPOINT_VERSION,
        "checkpoint_plan_fingerprint": plan.fingerprint,
        "checkpoint_complete": True,
        "checkpoint_training_policy_count": plan.training_policy_count,
        "checkpoint_calibration_row_count": (
            plan.calibration_ac_request_count
        ),
    }
    for key, value in expected.items():
        if not _same_json_value(record.get(key), value):
            errors.append(f"frozen_identity_mismatch:{key}")
    if not isinstance(record.get("checkpoint_resume_used"), bool):
        errors.append("checkpoint_resume_flag_invalid")


def _audit_g4_manifest(plan, manifest, errors):
    if set(manifest) != {
        "protocol_id",
        "protocol_plan_fingerprint",
        "training",
        "calibration_batches",
        "test_batches",
    }:
        errors.append("scenario_manifest_schema_mismatch")
    if manifest.get("protocol_id") != plan.config.protocol_id:
        errors.append("manifest_protocol_id_mismatch")
    if manifest.get("protocol_plan_fingerprint") != plan.fingerprint:
        errors.append("manifest_plan_fingerprint_mismatch")
    payload = {
        key: manifest.get(key)
        for key in ("training", "calibration_batches", "test_batches")
    }
    if _record_fingerprint(payload) != plan.scenario_manifest_payload_sha256:
        errors.append("scenario_manifest_payload_mismatch")


def _audit_g4_training(plan, runs, errors):
    expected = [("deterministic", None)] + [
        (_radius_policy_name(radius), radius)
        for radius in plan.config.radius_candidates
    ]
    if len(runs) != len(expected) or any(not isinstance(run, dict) for run in runs):
        errors.append("training_policy_shape_mismatch")
        return
    policy_names = tuple(run.get("policy_name") for run in runs)
    if any(not isinstance(name, str) or not name for name in policy_names):
        errors.append("training_policy_names_invalid")
        return
    by_name = dict(zip(policy_names, runs))
    if len(by_name) != len(expected):
        errors.append("training_policy_names_not_unique")
        return
    for policy_name, radius in expected:
        run = by_name.get(policy_name)
        if not isinstance(run, dict):
            errors.append(f"training_policy_missing:{policy_name}")
            continue
        if not _same_json_value(run.get("source_total_variation_radius"), radius):
            errors.append(f"training_radius_mismatch:{policy_name}")
        expected_fingerprint = (
            None if radius is None else plan.training_scenario_set_fingerprint
        )
        if run.get("training_scenario_set_fingerprint") != expected_fingerprint:
            errors.append(f"training_fingerprint_mismatch:{policy_name}")
        tap = _integer_tuple_or_empty(run.get("tap_vector"))
        if tap and not _tap_in_plan(plan, tap):
            errors.append(f"training_tap_outside_domain:{policy_name}")
        expected_resources = {
            "scenario_parallel_workers_requested": (
                plan.config.scenario_parallel_workers
            ),
            "scenario_parallel_workers_effective": (
                min(
                    plan.config.scenario_parallel_workers,
                    1 if radius is None else plan.config.training_scenario_count,
                )
            ),
            "scenario_parallel_backend": plan.config.scenario_parallel_backend,
            "ac_solver_threads_per_worker": (
                plan.config.ac_solver_threads_per_worker
            ),
            "scenario_parallel_worker_failure_count": 0,
        }
        for key, value in expected_resources.items():
            if run.get(key) != value:
                errors.append(f"training_resource_mismatch:{policy_name}:{key}")
        if run.get("solver_status") == "PASS":
            if run.get("strict_luo_status") != "PASS":
                errors.append(f"strict_luo_not_pass:{policy_name}")
            if run.get("integrated_kocuk_luo_status") != "PASS":
                errors.append(f"integrated_kocuk_luo_not_pass:{policy_name}")
            if not tap:
                errors.append(f"solver_pass_without_tap:{policy_name}")
            if plan.config.require_branching_certificate and (
                _nonnegative_int_or_none(run.get("spatial_nodes")) or 0
            ) < 3:
                errors.append(f"branching_certificate_missing:{policy_name}")


def _audit_complete_training(runs, errors):
    for run in runs:
        if not isinstance(run, dict):
            continue
        policy_name = str(run.get("policy_name", "MISSING"))
        if run.get("solver_status") != "PASS":
            errors.append(f"complete_artifact_training_not_pass:{policy_name}")
        if run.get("strict_luo_status") != "PASS":
            errors.append(f"complete_artifact_strict_luo_not_pass:{policy_name}")
        if run.get("integrated_kocuk_luo_status") != "PASS":
            errors.append(
                f"complete_artifact_integrated_kocuk_luo_not_pass:{policy_name}"
            )
        if not _integer_tuple_or_empty(run.get("tap_vector")):
            errors.append(f"complete_artifact_training_tap_missing:{policy_name}")


def _audit_radius_decision(plan, decision, errors):
    if decision.get("calibration_scenario_fingerprints") != list(
        plan.calibration_batch_fingerprints
    ):
        errors.append("radius_decision_fingerprint_mismatch")
    if decision.get("baseline_policy_name") != _radius_policy_name(0.0):
        errors.append("radius_decision_baseline_mismatch")
    if not _same_json_value(
        decision.get("maximum_mean_cost_increase_fraction"),
        plan.config.maximum_mean_cost_increase_fraction,
    ):
        errors.append("radius_decision_cost_cap_mismatch")
    expected_metric = (
        "lexicographic_ac_failure_rate_then_conditional_cvar_"
        f"{plan.config.cvar_level:.6g}"
    )
    if decision.get("declared_risk_metric") != expected_metric:
        errors.append("radius_decision_metric_mismatch")
    selected_radius = _finite_float_or_none(
        decision.get("selected_total_variation_radius")
    )
    if selected_radius not in plan.config.radius_candidates:
        errors.append("selected_radius_outside_frozen_candidates")
    selected_name = decision.get("selected_policy_name")
    if selected_radius is not None and selected_name != _radius_policy_name(selected_radius):
        errors.append("selected_policy_radius_inconsistent")
    candidates = decision.get("candidates")
    expected = tuple(
        (_radius_policy_name(radius), radius)
        for radius in plan.config.radius_candidates
    )
    if (
        not isinstance(candidates, list)
        or len(candidates) != len(expected)
        or any(not isinstance(candidate, dict) for candidate in candidates)
    ):
        errors.append("radius_candidate_ledger_invalid")
    else:
        observed = tuple(
            (
                candidate.get("policy_name"),
                _finite_float_or_none(candidate.get("total_variation_radius")),
            )
            for candidate in candidates
        )
        if observed != expected:
            errors.append("radius_candidate_ledger_mismatch")


def _audit_evaluation(
    plan,
    evaluation,
    *,
    role,
    expected_fingerprints,
    expected_scenarios_per_batch,
    expected_policy_names,
    errors,
):
    if not isinstance(evaluation, dict):
        errors.append(f"{role.lower()}_evaluation_missing")
        return
    expected = {
        "status": "PASS",
        "evaluation_role": role,
        "common_random_numbers": True,
        "minimum_batch_count": len(expected_fingerprints),
        "batch_requirement_met": True,
        "cost_certification_complete": True,
        "uncertified_cost_row_count": 0,
        "batch_fingerprints": list(expected_fingerprints),
        "scenarios_per_batch": expected_scenarios_per_batch,
        "cvar_level": plan.config.cvar_level,
        "ac_time_limit_seconds_per_solve": (
            plan.config.oos_ac_time_limit_seconds_per_solve
        ),
        "ac_relative_gap_tolerance": plan.config.oos_ac_relative_gap_tolerance,
        "power_balance_tolerance_mva": 1e-6,
        "limit_violation_tolerance": 1e-6,
        "parallel_workers_requested": plan.config.oos_parallel_workers,
        "parallel_workers_effective": plan.config.oos_parallel_workers,
        "parallel_backend": plan.config.oos_parallel_backend,
        "ac_solver_threads_per_worker": (
            plan.config.oos_ac_solver_threads_per_worker
        ),
        "parallel_worker_failure_count": 0,
    }
    for key, value in expected.items():
        if not _same_json_value(evaluation.get(key), value):
            errors.append(f"{role.lower()}_contract_mismatch:{key}")
    policies = evaluation.get("policies")
    if not isinstance(policies, list) or any(not isinstance(item, dict) for item in policies):
        errors.append(f"{role.lower()}_policies_invalid")
        return
    policy_names = tuple(item.get("name") for item in policies)
    if policy_names != expected_policy_names:
        errors.append(f"{role.lower()}_policy_order_mismatch")
    expected_calls = (
        len(expected_fingerprints)
        * expected_scenarios_per_batch
        * len(expected_policy_names)
    )
    if evaluation.get("ac_oracle_calls") != expected_calls:
        errors.append(f"{role.lower()}_oracle_count_mismatch")


def _audit_positive_g4(
    plan,
    record,
    *,
    selected_policy,
    selected_radius,
    selected_tap,
    selected_nonzero,
    errors,
):
    if record.get("termination_reason") != "held_out_dro_benefit_certified":
        errors.append("positive_g4_termination_mismatch")
    if selected_radius is None or selected_radius <= 0.0:
        errors.append("positive_g4_requires_positive_radius")
    if not selected_tap or selected_nonzero is not True:
        errors.append("positive_g4_requires_nonzero_pst")
    decision = record.get("radius_decision")
    if not isinstance(decision, dict) or (
        decision.get("status") != "SELECTED_NONZERO_RISK_IMPROVING"
        or decision.get("selected_risk_improves_over_radius_zero") is not True
    ):
        errors.append("positive_g4_calibration_decision_failed")
    for key, baseline in (
        ("dro_vs_saa_assessment", _radius_policy_name(0.0)),
        ("dro_vs_deterministic_assessment", "deterministic"),
    ):
        assessment = record.get(key)
        if not isinstance(assessment, dict):
            errors.append(f"positive_g4_assessment_missing:{key}")
            continue
        if (
            assessment.get("status") != "PASS"
            or assessment.get("baseline_policy_name") != baseline
            or assessment.get("dro_policy_name") != selected_policy
        ):
            errors.append(f"positive_g4_assessment_failed:{key}")
        comparison = assessment.get("paired_comparison")
        if (
            not isinstance(comparison, dict)
            or comparison.get("batch_count") != plan.config.test_batch_count
            or comparison.get("baseline_policy_name") != baseline
            or comparison.get("candidate_policy_name") != selected_policy
            or not _same_json_value(
                comparison.get("confidence_level"),
                plan.config.test_confidence_level,
            )
            or (_finite_float_or_none(
                comparison.get("mean_candidate_minus_baseline")
            ) or 0.0) >= 0.0
            or (_finite_float_or_none(comparison.get("confidence_interval_upper")) or 0.0) >= 0.0
        ):
            errors.append(f"positive_g4_confidence_rule_failed:{key}")


def _audit_negative_g4(record, *, selected_radius, errors):
    if record.get("termination_reason") != "held_out_dro_benefit_not_established":
        errors.append("negative_g4_termination_mismatch")
    assessments = (
        record.get("dro_vs_saa_assessment"),
        record.get("dro_vs_deterministic_assessment"),
    )
    if selected_radius is not None and selected_radius > 0.0:
        if not all(isinstance(value, dict) for value in assessments):
            errors.append("negative_g4_positive_radius_assessments_missing")
        elif all(value.get("status") == "PASS" for value in assessments):
            errors.append("negative_g4_contradicts_passing_assessments")
    elif any(value is not None for value in assessments):
        errors.append("zero_radius_negative_g4_has_test_assessment")


def _g4_command_template(config):
    command = (
        "{python_executable}",
        "experiments/run_pglib_dro_oos.py",
        "--case",
        config.case_name,
        f"--taps={','.join(str(value) for value in config.tap_values)}",
        "--pst-count",
        str(config.pst_count),
        "--placement-baseline-policy",
        config.placement_baseline_policy,
        "--placement-time-limit-seconds",
        _float_token(config.placement_time_limit_seconds),
        "--placement-reference-artifact",
        config.placement_reference_artifact,
        "--radius-candidates",
        ",".join(_float_token(value) for value in config.radius_candidates),
        "--maximum-mean-cost-increase-fraction",
        _float_token(config.maximum_mean_cost_increase_fraction),
        "--cvar-level",
        _float_token(config.cvar_level),
        "--test-confidence-level",
        _float_token(config.test_confidence_level),
        "--training-scenario-count",
        str(config.training_scenario_count),
        "--training-seed",
        str(config.training_seed),
        "--calibration-batch-count",
        str(config.calibration_batch_count),
        "--calibration-scenarios-per-batch",
        str(config.calibration_scenarios_per_batch),
        "--calibration-seed",
        str(config.calibration_seed),
        "--test-batch-count",
        str(config.test_batch_count),
        "--test-scenarios-per-batch",
        str(config.test_scenarios_per_batch),
        "--test-seed",
        str(config.test_seed),
        "--global-log-sigma",
        _float_token(config.global_log_sigma),
        "--local-log-sigma",
        _float_token(config.local_log_sigma),
        "--smoothing-weight",
        _float_token(config.smoothing_weight),
        "--smoothing-steps",
        str(config.smoothing_steps),
        "--minimum-multiplier",
        _float_token(config.minimum_multiplier),
        "--maximum-multiplier",
        _float_token(config.maximum_multiplier),
        "--max-spatial-nodes",
        str(config.max_spatial_nodes),
        "--luo-max-wall-seconds",
        _float_token(config.luo_max_wall_seconds),
        "--oracle-ac-time-limit-seconds",
        _float_token(config.oracle_ac_time_limit_seconds),
        "--scenario-parallel-workers",
        str(config.scenario_parallel_workers),
        "--scenario-parallel-backend",
        config.scenario_parallel_backend,
        "--ac-solver-threads-per-worker",
        str(config.ac_solver_threads_per_worker),
        "--perspective-obbt-wall-fraction",
        _float_token(config.perspective_obbt_wall_fraction),
        "--spatial-continuation-wall-fraction",
        _float_token(config.spatial_continuation_wall_fraction),
        "--luo-initial-tap-policy",
        config.luo_initial_tap_policy,
        "--leaf-parametric-wall-fraction",
        _float_token(config.leaf_parametric_wall_fraction),
        "--leaf-artificial-penalty",
        _float_token(config.leaf_artificial_penalty),
        "--leaf-local-parametric-obbt-max-targets",
        str(config.leaf_local_parametric_obbt_max_targets),
        "--leaf-local-parametric-obbt-wall-fraction",
        _float_token(config.leaf_local_parametric_obbt_wall_fraction),
        "--oos-ac-time-limit-seconds-per-solve",
        _float_token(config.oos_ac_time_limit_seconds_per_solve),
        "--oos-ac-relative-gap-tolerance",
        _float_token(config.oos_ac_relative_gap_tolerance),
        "--oos-parallel-workers",
        str(config.oos_parallel_workers),
        "--oos-parallel-backend",
        config.oos_parallel_backend,
        "--oos-ac-solver-threads-per-worker",
        str(config.oos_ac_solver_threads_per_worker),
        "--artifact-suffix",
        config.artifact_suffix,
        "--protocol-id",
        config.protocol_id,
        "--protocol-plan-fingerprint",
        "{plan_fingerprint}",
        "--checkpoint-path",
        "{checkpoint_path}",
    )
    if config.require_branching_certificate:
        command += ("--require-branching-certificate",)
    if config.use_leaf_parametric_cuts:
        command += ("--use-leaf-parametric-cuts",)
    return command


def _radius_policy_name(radius):
    if radius == 0.0:
        return "saa_rho0"
    return f"dro_rho{radius:.6g}".replace(".", "p")


def _tap_in_plan(plan, tap):
    return len(tap) == len(plan.tap_domains) and all(
        value in domain for value, domain in zip(tap, plan.tap_domains)
    )


def _evaluation_oracle_calls(value):
    if not isinstance(value, dict):
        return None
    return _nonnegative_int_or_none(value.get("ac_oracle_calls"))


def _load_json_object(path, label, errors):
    if not path.is_file():
        errors.append(f"{label}_missing")
        return b"", {}
    raw = path.read_bytes()
    try:
        value = json.loads(
            raw.decode("utf-8"),
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
        errors.append(f"{label}_invalid_json")
        return raw, {}
    if not isinstance(value, dict):
        errors.append(f"{label}_requires_object")
        return raw, {}
    return raw, value


def _resolve_project_path(value, root):
    path = Path(value)
    return path if path.is_absolute() else root / path


def _reject_json_constant(value):
    raise ValueError(f"non-finite JSON constant is forbidden: {value}")


def _record_fingerprint(record):
    payload = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _same_json_value(actual, expected):
    if isinstance(expected, float):
        return _same_float(actual, expected)
    return actual == expected


def _same_float(actual, expected):
    return (
        isinstance(actual, (int, float))
        and not isinstance(actual, bool)
        and math.isfinite(float(actual))
        and math.isclose(float(actual), float(expected), rel_tol=1e-12, abs_tol=1e-12)
    )


def _finite_float_or_none(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def _nonnegative_int_or_none(value):
    return (
        value
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0
        else None
    )


def _string_or_none(value):
    return value if isinstance(value, str) and value else None


def _integer_tuple_or_empty(value):
    if not isinstance(value, (list, tuple)) or any(
        isinstance(item, bool) or not isinstance(item, int) for item in value
    ):
        return ()
    return tuple(value)


def _integer_tuple(value, label):
    result = _integer_tuple_or_empty(value)
    if not result:
        raise ValueError(f"{label} must be a nonempty integer array")
    return result


def _float_tuple(value, label):
    if not isinstance(value, (list, tuple)) or not value:
        raise ValueError(f"{label} must be a nonempty numeric array")
    if any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in value):
        raise ValueError(f"{label} must be a nonempty numeric array")
    result = tuple(float(item) for item in value)
    if any(not math.isfinite(item) for item in result):
        raise ValueError(f"{label} must contain finite values")
    return result


def _float_token(value):
    return repr(float(value))


def _positive_integer(value, label):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")


def _nonnegative_integer(value, label):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer")


def _positive_finite(value, label):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or float(value) <= 0.0
    ):
        raise ValueError(f"{label} must be finite and positive")


def _nonnegative_finite(value, label):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or float(value) < 0.0
    ):
        raise ValueError(f"{label} must be finite and nonnegative")


def _parallel_contract(workers, backend, threads, *, label):
    _positive_integer(workers, f"{label} workers")
    _positive_integer(threads, f"{label} solver threads")
    if backend not in _EXPLICIT_BACKENDS:
        raise ValueError(f"formal {label} backend must be explicit")
    expected = "spawn_process" if workers > 1 else "sequential"
    if backend != expected:
        raise ValueError(f"{label} backend is inconsistent with worker count")
