from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Mapping

from .matpower_congestion_stress import (
    CONGESTION_STRESS_DISTRIBUTION_GENERATOR,
    CongestionStressDistributionConfig,
    build_congestion_stress_distribution_batches,
    build_congestion_stress_distribution_scenario_set,
)
from .matpower_network import PSTDevice
from .pglib_g4_protocol import paired_upper_ci_detection_power
from .pglib_small_case_matrix import build_named_publication_study


STRESS_PROTOCOL_VERSION = "case30_stress_dro_formal_v1"
STRESS_CHECKPOINT_VERSION = "case30_stress_dro_checkpoint_v1"
STRESS_DECISION_RULE = (
    "saa_primary_held_out_paired_cvar95_upper_ci_with_mean_cap_"
    "and_deterministic_policy_identity"
)
STRESS_DESIGN_EFFECT_DZ = 0.5
STRESS_MINIMUM_TEST_POWER = 0.8
_PROTOCOL_ID = re.compile(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?")
_SHA256 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class Case30StressProtocolConfig:
    protocol_id: str
    decision_rule: str
    case_name: str
    pst_count: int
    tap_values: tuple[int, ...]
    pst_step_degrees: float
    placement_reference_artifact: str
    placement_reference_sha256: str
    physical_screen_artifact: str
    physical_screen_sha256: str
    design_screen_artifact: str
    design_screen_sha256: str
    saa_training_artifact: str
    saa_training_sha256: str
    dro_training_artifact: str
    dro_training_sha256: str
    training_scenario_count: int
    training_seed: int
    saa_radius: float
    dro_radius: float
    calibration_batch_count: int
    calibration_scenarios_per_batch: int
    calibration_seed: int
    test_batch_count: int
    test_scenarios_per_batch: int
    test_seed: int
    jitter_weight: float
    maximum_mean_cost_increase_fraction: float
    cvar_level: float
    confidence_level: float
    initial_ac_time_limit_seconds: float
    retry_ac_time_limit_seconds: float
    tail_ac_time_limit_seconds: float
    paired_objective_consistency_threshold: float
    tail_quality_max_rounds: int
    oos_parallel_workers: int
    ac_solver_threads_per_worker: int
    declared_core_budget: int
    artifact_suffix: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.protocol_id, str)
            or _PROTOCOL_ID.fullmatch(self.protocol_id) is None
        ):
            raise ValueError("stress protocol id is invalid")
        if self.decision_rule != STRESS_DECISION_RULE:
            raise ValueError("stress protocol decision rule is immutable")
        if self.case_name != "case30" or self.pst_count != 2:
            raise ValueError("stress protocol is frozen to two-PST case30")
        if self.tap_values != (-1, 0, 1):
            raise ValueError("stress protocol tap domain must be (-1,0,1)")
        if not math.isclose(self.pst_step_degrees, 1.75, abs_tol=1e-12):
            raise ValueError("stress protocol PST step must be 1.75 degrees")
        for path, digest, label in (
            (
                self.placement_reference_artifact,
                self.placement_reference_sha256,
                "placement",
            ),
            (
                self.physical_screen_artifact,
                self.physical_screen_sha256,
                "physical screen",
            ),
            (self.design_screen_artifact, self.design_screen_sha256, "design"),
            (self.saa_training_artifact, self.saa_training_sha256, "SAA"),
            (self.dro_training_artifact, self.dro_training_sha256, "DRO"),
        ):
            if not isinstance(path, str) or not path:
                raise ValueError(f"stress {label} artifact path is empty")
            if not isinstance(digest, str) or _SHA256.fullmatch(digest) is None:
                raise ValueError(f"stress {label} artifact hash is invalid")
        _positive_integer(
            self.training_scenario_count,
            "stress training scenario count",
        )
        if self.training_scenario_count % 4 != 0:
            raise ValueError("stress training count must be a multiple of four")
        for seed, label in (
            (self.training_seed, "training"),
            (self.calibration_seed, "calibration"),
            (self.test_seed, "test"),
        ):
            _nonnegative_integer(seed, f"stress {label} seed")
        if len({
            self.training_seed,
            self.calibration_seed,
            self.test_seed,
        }) != 3:
            raise ValueError("stress TRAIN/CALIBRATION/TEST seeds must differ")
        if not math.isclose(self.saa_radius, 0.0, abs_tol=1e-12):
            raise ValueError("stress SAA radius must be zero")
        if not math.isclose(self.dro_radius, 0.2, abs_tol=1e-12):
            raise ValueError("stress DRO radius must be 0.2")
        for count, label in (
            (self.calibration_batch_count, "calibration batch count"),
            (
                self.calibration_scenarios_per_batch,
                "calibration scenarios per batch",
            ),
            (self.test_batch_count, "test batch count"),
            (self.test_scenarios_per_batch, "test scenarios per batch"),
        ):
            _positive_integer(count, f"stress {label}")
        if self.calibration_batch_count < 20:
            raise ValueError("formal stress calibration requires at least 20 batches")
        if self.test_batch_count < 20:
            raise ValueError("formal stress test requires at least 20 batches")
        for count in (
            self.calibration_scenarios_per_batch,
            self.test_scenarios_per_batch,
        ):
            if count < 20 or count % 4 != 0:
                raise ValueError(
                    "formal stress batch width must be at least 20 and divisible by four"
                )
        if self.paired_test_design_power < STRESS_MINIMUM_TEST_POWER:
            raise ValueError("stress TEST design-power floor is not met")
        if not math.isclose(self.cvar_level, 0.95, abs_tol=1e-12):
            raise ValueError("formal stress CVaR level must be 0.95")
        if not math.isclose(self.confidence_level, 0.95, abs_tol=1e-12):
            raise ValueError("formal stress confidence level must be 0.95")
        if (
            not math.isfinite(self.maximum_mean_cost_increase_fraction)
            or not 0.0 <= self.maximum_mean_cost_increase_fraction <= 0.02
        ):
            raise ValueError("stress mean-cost cap must lie in [0,0.02]")
        if not math.isclose(
            self.maximum_mean_cost_increase_fraction,
            0.02,
            abs_tol=1e-12,
        ):
            raise ValueError("formal stress mean-cost cap is frozen at 2 percent")
        if not math.isclose(self.jitter_weight, 0.05, abs_tol=1e-12):
            raise ValueError("formal stress jitter weight must be 0.05")
        for value, label in (
            (self.initial_ac_time_limit_seconds, "initial AC limit"),
            (self.retry_ac_time_limit_seconds, "retry AC limit"),
            (self.tail_ac_time_limit_seconds, "tail AC limit"),
            (
                self.paired_objective_consistency_threshold,
                "paired objective threshold",
            ),
        ):
            _positive_finite(value, f"stress {label}")
        if not (
            self.initial_ac_time_limit_seconds
            < self.retry_ac_time_limit_seconds
            < self.tail_ac_time_limit_seconds
        ):
            raise ValueError("stress AC quality limits must increase strictly")
        _positive_integer(
            self.tail_quality_max_rounds,
            "stress tail-quality round count",
        )
        if self.tail_quality_max_rounds < 2:
            raise ValueError("stress tail-quality audit requires at least two rounds")
        for value, label in (
            (self.oos_parallel_workers, "OOS workers"),
            (self.ac_solver_threads_per_worker, "AC threads"),
            (self.declared_core_budget, "core budget"),
        ):
            _positive_integer(value, f"stress {label}")
        if (
            self.oos_parallel_workers * self.ac_solver_threads_per_worker
            > self.declared_core_budget
        ):
            raise ValueError("stress OOS resources exceed the core budget")
        if (
            not isinstance(self.artifact_suffix, str)
            or _PROTOCOL_ID.fullmatch(self.artifact_suffix) is None
        ):
            raise ValueError("stress artifact suffix is invalid")

    @property
    def paired_test_design_power(self) -> float:
        return paired_upper_ci_detection_power(
            self.test_batch_count,
            effect_size_dz=STRESS_DESIGN_EFFECT_DZ,
            confidence_level=self.confidence_level,
        )

    @property
    def calibration_initial_request_count(self) -> int:
        return (
            self.calibration_batch_count
            * self.calibration_scenarios_per_batch
            * 2
        )

    @property
    def test_initial_request_count(self) -> int:
        return self.test_batch_count * self.test_scenarios_per_batch * 2

    @property
    def maximum_oos_request_count(self) -> int:
        # Initial, physical retry, paired retry, and one terminal-quality solve.
        return 4 * (
            self.calibration_initial_request_count
            + self.test_initial_request_count
        )

    @property
    def declared_solver_wall_upper_bound_seconds(self) -> float:
        initial_rows = (
            self.calibration_initial_request_count
            + self.test_initial_request_count
        )
        work = initial_rows * (
            self.initial_ac_time_limit_seconds
            + self.retry_ac_time_limit_seconds
            + self.retry_ac_time_limit_seconds
            + self.tail_ac_time_limit_seconds
        )
        return work / self.oos_parallel_workers

    def to_record(self) -> dict[str, object]:
        return asdict(self)

    @classmethod
    def from_record(
        cls,
        record: Mapping[str, object],
    ) -> Case30StressProtocolConfig:
        if not isinstance(record, Mapping):
            raise ValueError("stress protocol configuration must be an object")
        expected = {field.name for field in fields(cls)}
        if set(record) != expected:
            raise ValueError(
                "stress protocol keys mismatch; "
                f"missing={sorted(expected - set(record))}, "
                f"unknown={sorted(set(record) - expected)}"
            )
        values = dict(record)
        values["tap_values"] = _integer_tuple(
            values["tap_values"],
            "stress tap values",
        )
        try:
            return cls(**values)
        except TypeError as exc:
            raise ValueError("stress protocol field types are invalid") from exc


@dataclass(frozen=True)
class Case30StressProtocolPlan:
    config: Case30StressProtocolConfig
    protocol_version: str
    checkpoint_version: str
    dataset_case_name: str
    dataset_version: str
    source_sha256: str
    pst_branch_indices: tuple[int, ...]
    pst_endpoints: tuple[tuple[int, int], ...]
    pst_on_cycle: bool
    tap_domains: tuple[tuple[int, ...], ...]
    pst_step_degrees: tuple[float, ...]
    tap_cost: float
    training_scenario_set_fingerprint: str
    saa_tap_vector: tuple[int, ...]
    dro_tap_vector: tuple[int, ...]
    deterministic_tap_vector: tuple[int, ...]
    deterministic_dro_policy_identity: bool
    calibration_batch_fingerprints: tuple[str, ...]
    test_batch_fingerprints: tuple[str, ...]
    ordered_factor_hashes_sha256: str
    unique_formal_factor_count: int
    split_disjointness_status: str
    paired_test_design_effect_dz: float
    paired_test_design_power: float
    minimum_paired_test_design_power: float
    calibration_initial_request_count: int
    test_initial_request_count: int
    maximum_oos_request_count: int
    declared_solver_wall_upper_bound_seconds: float
    expected_raw_artifact_path: str
    expected_report_path: str
    expected_scenario_manifest_path: str
    expected_checkpoint_path: str
    fingerprint: str

    def to_record(self) -> dict[str, object]:
        record = asdict(self)
        record["config"] = self.config.to_record()
        return record

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        ) + "\n"


@dataclass(frozen=True)
class Case30StressProtocolRegistration:
    protocol_id: str
    spec_path: str
    plan_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.protocol_id, str)
            or _PROTOCOL_ID.fullmatch(self.protocol_id) is None
        ):
            raise ValueError("stress registration protocol id is invalid")
        if not isinstance(self.spec_path, str) or not self.spec_path:
            raise ValueError("stress registration spec path is empty")
        if (
            not isinstance(self.plan_fingerprint, str)
            or _SHA256.fullmatch(self.plan_fingerprint) is None
        ):
            raise ValueError("stress registration fingerprint is invalid")

    @classmethod
    def from_record(
        cls,
        record: Mapping[str, object],
    ) -> Case30StressProtocolRegistration:
        if not isinstance(record, Mapping) or set(record) != {
            "protocol_id",
            "spec_path",
            "plan_fingerprint",
        }:
            raise ValueError("stress registration schema is invalid")
        try:
            return cls(**record)
        except TypeError as exc:
            raise ValueError("stress registration field types are invalid") from exc


def build_case30_stress_protocol_plan(
    config: Case30StressProtocolConfig,
    *,
    project_root: str | Path = ".",
) -> Case30StressProtocolPlan:
    root = Path(project_root).resolve()
    source_records = {
        "placement": _load_hashed_json(
            root,
            config.placement_reference_artifact,
            config.placement_reference_sha256,
        ),
        "design": _load_hashed_json(
            root,
            config.design_screen_artifact,
            config.design_screen_sha256,
        ),
        "physical": _load_hashed_json(
            root,
            config.physical_screen_artifact,
            config.physical_screen_sha256,
        ),
        "saa": _load_hashed_json(
            root,
            config.saa_training_artifact,
            config.saa_training_sha256,
        ),
        "dro": _load_hashed_json(
            root,
            config.dro_training_artifact,
            config.dro_training_sha256,
        ),
    }
    named = build_named_publication_study(
        config.case_name,
        pst_count=config.pst_count,
        tap_values=config.tap_values,
        placement_reference_artifact=(
            root / config.placement_reference_artifact
        ),
    )
    study = replace(
        named.study,
        pst_devices=tuple(
            PSTDevice(
                device.branch_index,
                device.tap_values,
                config.pst_step_degrees,
            )
            for device in named.study.pst_devices
        ),
    )
    saa_tap, dro_tap, training_fingerprint = _audit_training_sources(
        config,
        source_records["saa"],
        source_records["dro"],
    )
    deterministic_tap, excluded_factor_hashes = _audit_design_source(
        config,
        source_records["design"],
        source_records["physical"],
        saa_tap=saa_tap,
        dro_tap=dro_tap,
    )
    training = build_congestion_stress_distribution_scenario_set(
        study,
        role="TRAIN",
        config=CongestionStressDistributionConfig(
            scenario_count=config.training_scenario_count,
            seed=config.training_seed,
            jitter_weight=config.jitter_weight,
        ),
    )
    if training.fingerprint != training_fingerprint:
        raise ValueError("stress training artifact fingerprint is not reproducible")
    excluded_factor_hashes.update(
        scenario.factor_sha256 for scenario in training.scenarios
    )
    calibration = build_congestion_stress_distribution_batches(
        study,
        role="CALIBRATION",
        config=CongestionStressDistributionConfig(
            scenario_count=config.calibration_scenarios_per_batch,
            seed=config.calibration_seed,
            jitter_weight=config.jitter_weight,
        ),
        batch_count=config.calibration_batch_count,
    )
    tests = build_congestion_stress_distribution_batches(
        study,
        role="TEST",
        config=CongestionStressDistributionConfig(
            scenario_count=config.test_scenarios_per_batch,
            seed=config.test_seed,
            jitter_weight=config.jitter_weight,
        ),
        batch_count=config.test_batch_count,
    )
    factor_hashes = tuple(
        scenario.factor_sha256
        for scenario_set in (*calibration, *tests)
        for scenario in scenario_set.scenarios
    )
    if len(frozenset(factor_hashes)) != len(factor_hashes):
        raise ValueError("formal stress CALIBRATION/TEST factors overlap")
    if set(factor_hashes).intersection(excluded_factor_hashes):
        raise ValueError("formal stress factors overlap prior design or TRAIN data")
    branch_indices = tuple(
        device.branch_index for device in study.pst_devices
    )
    if branch_indices != (0, 17):
        raise ValueError("formal stress PST placement is not (0,17)")
    endpoints = tuple(
        (
            study.network.branches[index].from_bus,
            study.network.branches[index].to_bus,
        )
        for index in branch_indices
    )
    raw_path, report_path, manifest_path, checkpoint_path = (
        case30_stress_result_paths(config)
    )
    body = {
        "config": config.to_record(),
        "protocol_version": STRESS_PROTOCOL_VERSION,
        "checkpoint_version": STRESS_CHECKPOINT_VERSION,
        "dataset_case_name": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
        "pst_branch_indices": list(branch_indices),
        "pst_endpoints": [list(value) for value in endpoints],
        "pst_on_cycle": True,
        "tap_domains": [
            list(device.tap_values) for device in study.pst_devices
        ],
        "pst_step_degrees": [
            device.step_deg for device in study.pst_devices
        ],
        "tap_cost": 0.0,
        "training_scenario_set_fingerprint": training_fingerprint,
        "saa_tap_vector": list(saa_tap),
        "dro_tap_vector": list(dro_tap),
        "deterministic_tap_vector": list(deterministic_tap),
        "deterministic_dro_policy_identity": deterministic_tap == dro_tap,
        "calibration_batch_fingerprints": [
            batch.fingerprint for batch in calibration
        ],
        "test_batch_fingerprints": [batch.fingerprint for batch in tests],
        "ordered_factor_hashes_sha256": _record_sha256(list(factor_hashes)),
        "unique_formal_factor_count": len(factor_hashes),
        "split_disjointness_status": "PASS",
        "paired_test_design_effect_dz": STRESS_DESIGN_EFFECT_DZ,
        "paired_test_design_power": config.paired_test_design_power,
        "minimum_paired_test_design_power": STRESS_MINIMUM_TEST_POWER,
        "calibration_initial_request_count": (
            config.calibration_initial_request_count
        ),
        "test_initial_request_count": config.test_initial_request_count,
        "maximum_oos_request_count": config.maximum_oos_request_count,
        "declared_solver_wall_upper_bound_seconds": (
            config.declared_solver_wall_upper_bound_seconds
        ),
        "expected_raw_artifact_path": str(raw_path),
        "expected_report_path": str(report_path),
        "expected_scenario_manifest_path": str(manifest_path),
        "expected_checkpoint_path": str(checkpoint_path),
    }
    fingerprint = _record_sha256(body)
    return Case30StressProtocolPlan(
        config=config,
        protocol_version=STRESS_PROTOCOL_VERSION,
        checkpoint_version=STRESS_CHECKPOINT_VERSION,
        dataset_case_name=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        pst_branch_indices=branch_indices,
        pst_endpoints=endpoints,
        pst_on_cycle=True,
        tap_domains=tuple(
            device.tap_values for device in study.pst_devices
        ),
        pst_step_degrees=tuple(
            device.step_deg for device in study.pst_devices
        ),
        tap_cost=0.0,
        training_scenario_set_fingerprint=training_fingerprint,
        saa_tap_vector=saa_tap,
        dro_tap_vector=dro_tap,
        deterministic_tap_vector=deterministic_tap,
        deterministic_dro_policy_identity=deterministic_tap == dro_tap,
        calibration_batch_fingerprints=tuple(
            batch.fingerprint for batch in calibration
        ),
        test_batch_fingerprints=tuple(batch.fingerprint for batch in tests),
        ordered_factor_hashes_sha256=body[
            "ordered_factor_hashes_sha256"
        ],
        unique_formal_factor_count=len(factor_hashes),
        split_disjointness_status="PASS",
        paired_test_design_effect_dz=STRESS_DESIGN_EFFECT_DZ,
        paired_test_design_power=config.paired_test_design_power,
        minimum_paired_test_design_power=STRESS_MINIMUM_TEST_POWER,
        calibration_initial_request_count=(
            config.calibration_initial_request_count
        ),
        test_initial_request_count=config.test_initial_request_count,
        maximum_oos_request_count=config.maximum_oos_request_count,
        declared_solver_wall_upper_bound_seconds=(
            config.declared_solver_wall_upper_bound_seconds
        ),
        expected_raw_artifact_path=str(raw_path),
        expected_report_path=str(report_path),
        expected_scenario_manifest_path=str(manifest_path),
        expected_checkpoint_path=str(checkpoint_path),
        fingerprint=fingerprint,
    )


def validate_case30_stress_registration(
    registration: Case30StressProtocolRegistration,
    plan: Case30StressProtocolPlan,
) -> None:
    if registration.protocol_id != plan.config.protocol_id:
        raise ValueError("stress registration protocol id does not match")
    if registration.plan_fingerprint != plan.fingerprint:
        raise ValueError("stress registration fingerprint does not match")


def case30_stress_result_paths(
    config: Case30StressProtocolConfig,
) -> tuple[Path, Path, Path, Path]:
    stem = f"pglib_case30_pst2_dro_stress_{config.artifact_suffix}"
    root = Path("results/experiments")
    return (
        root / f"{stem}.json",
        root / f"{stem}.md",
        root / f"{stem}_scenario_manifest.json",
        root / f"{stem}_checkpoint.json",
    )


def build_case30_stress_study(
    config: Case30StressProtocolConfig,
    *,
    project_root: str | Path = ".",
):
    root = Path(project_root).resolve()
    named = build_named_publication_study(
        config.case_name,
        pst_count=config.pst_count,
        tap_values=config.tap_values,
        placement_reference_artifact=(
            root / config.placement_reference_artifact
        ),
    )
    return replace(
        named.study,
        pst_devices=tuple(
            PSTDevice(
                device.branch_index,
                device.tap_values,
                config.pst_step_degrees,
            )
            for device in named.study.pst_devices
        ),
    )


def build_case30_stress_formal_batches(
    config: Case30StressProtocolConfig,
    *,
    role: str,
    project_root: str | Path = ".",
):
    study = build_case30_stress_study(config, project_root=project_root)
    if role == "CALIBRATION":
        count = config.calibration_scenarios_per_batch
        seed = config.calibration_seed
        batch_count = config.calibration_batch_count
    elif role == "TEST":
        count = config.test_scenarios_per_batch
        seed = config.test_seed
        batch_count = config.test_batch_count
    else:
        raise ValueError("formal stress role must be CALIBRATION or TEST")
    return study, build_congestion_stress_distribution_batches(
        study,
        role=role,
        config=CongestionStressDistributionConfig(
            scenario_count=count,
            seed=seed,
            jitter_weight=config.jitter_weight,
        ),
        batch_count=batch_count,
    )


def build_case30_stress_manifest(
    plan: Case30StressProtocolPlan,
    *,
    project_root: str | Path = ".",
) -> dict[str, object]:
    _, calibration = build_case30_stress_formal_batches(
        plan.config,
        role="CALIBRATION",
        project_root=project_root,
    )
    _, tests = build_case30_stress_formal_batches(
        plan.config,
        role="TEST",
        project_root=project_root,
    )
    return {
        "protocol_version": plan.protocol_version,
        "plan_fingerprint": plan.fingerprint,
        "generator_name": CONGESTION_STRESS_DISTRIBUTION_GENERATOR,
        "training_scenario_set_fingerprint": (
            plan.training_scenario_set_fingerprint
        ),
        "calibration_batches": [batch.to_record() for batch in calibration],
        "test_batches": [batch.to_record() for batch in tests],
    }


def _audit_training_sources(config, saa, dro):
    taps = []
    fingerprint = None
    for record, radius, label in (
        (saa, config.saa_radius, "SAA"),
        (dro, config.dro_radius, "DRO"),
    ):
        required = {
            "status": "PARTIAL",
            "publication_status": "PARTIAL_NOT_FORMAL_G4",
            "pilot_closure_gate": "PASS",
            "formal_g4_authorized": False,
            "case_name": "pglib_opf_case30_ieee",
            "pst_branch_indices": [0, 17],
            "pst_step_degrees": [1.75, 1.75],
            "tap_cost": 0.0,
            "pst_on_cycle": True,
            "total_variation_radius": radius,
            "distribution_training_preflight": True,
            "distribution_training_preflight_gate": "PASS",
            "selected_tap_physical_status": "PASS",
        }
        for key, expected in required.items():
            if record.get(key) != expected:
                raise ValueError(f"stress {label} training {key} mismatch")
        result = record.get("result")
        if not isinstance(result, dict):
            raise ValueError(f"stress {label} training result is missing")
        for key in (
            "status",
            "strict_luo_status",
            "integrated_kocuk_luo_status",
            "branching_certificate_status",
        ):
            if result.get(key) != "PASS":
                raise ValueError(f"stress {label} training {key} is not PASS")
        required_failures = record.get("required_failure_counts")
        if (
            not isinstance(required_failures, dict)
            or any(value != 0 for value in required_failures.values())
        ):
            raise ValueError(f"stress {label} training has hard failures")
        scenario_set = record.get("training_scenario_set")
        if not isinstance(scenario_set, dict):
            raise ValueError(f"stress {label} scenario set is missing")
        generator = scenario_set.get("generator_configuration")
        if (
            scenario_set.get("generator_name")
            != CONGESTION_STRESS_DISTRIBUTION_GENERATOR
            or not isinstance(generator, dict)
            or generator.get("scenario_count")
            != config.training_scenario_count
            or generator.get("seed") != config.training_seed
            or not math.isclose(
                float(generator.get("jitter_weight", float("nan"))),
                config.jitter_weight,
                abs_tol=1e-12,
            )
        ):
            raise ValueError(f"stress {label} training distribution mismatch")
        current_fingerprint = record.get(
            "training_scenario_set_fingerprint"
        )
        if not isinstance(current_fingerprint, str):
            raise ValueError(f"stress {label} training fingerprint is missing")
        if fingerprint is None:
            fingerprint = current_fingerprint
        elif current_fingerprint != fingerprint:
            raise ValueError("stress SAA and DRO TRAIN sets differ")
        tap = tuple(result.get("best_tap_vector", ()))
        if len(tap) != config.pst_count or not any(tap):
            raise ValueError(f"stress {label} training tap is invalid")
        taps.append(tap)
    if taps[0] == taps[1]:
        raise ValueError("stress SAA and DRO policies do not separate")
    assert fingerprint is not None
    return taps[0], taps[1], fingerprint


def _audit_design_source(config, record, physical, *, saa_tap, dro_tap):
    required = {
        "status": "PARTIAL",
        "go_gate": "PASS_FOR_FORMAL_PROTOCOL_REDESIGN",
        "formal_g4_authorized": False,
        "physical_complete": True,
        "global_cost_certification_complete": False,
        "case_name": "pglib_opf_case30_ieee",
        "pst_branch_indices": [0, 17],
        "pst_step_degrees": [1.75, 1.75],
        "tap_cost": 0.0,
        "pst_on_cycle": True,
    }
    for key, expected in required.items():
        if record.get(key) != expected:
            raise ValueError(f"stress design screen {key} mismatch")
    baseline = record.get("baseline_policy", {})
    candidate = record.get("candidate_policy", {})
    if (
        tuple(baseline.get("tap_vector", ())) != saa_tap
        or tuple(candidate.get("tap_vector", ())) != dro_tap
    ):
        raise ValueError("stress design policies do not match TRAIN policies")
    if record.get("paired_quality_flagged_scenario_count_after_retry") != 0:
        raise ValueError("stress design screen has unresolved paired quality")
    cvar = record.get("paired_conditional_cvar_0p95_comparison")
    if (
        not isinstance(cvar, dict)
        or not float(cvar.get("confidence_interval_upper", 0.0)) < 0.0
    ):
        raise ValueError("stress design screen is not positively signed")
    factor_hashes = record.get("ordered_factor_hashes")
    if not isinstance(factor_hashes, list) or not factor_hashes:
        raise ValueError("stress design factor hashes are missing")
    source_hashes = record.get("source_artifact_sha256")
    if (
        not isinstance(source_hashes, dict)
        or source_hashes.get(config.physical_screen_artifact)
        != config.physical_screen_sha256
    ):
        raise ValueError("stress design screen does not bind the physical screen")
    physical_required = {
        "status": "PARTIAL",
        "screen_result": "POSITIVE_CANDIDATE",
        "go_gate": "PASS_FOR_SOLVER_HEAVY_PILOT",
        "physical_complete": True,
        "formal_g4_authorized": False,
        "pst_branch_indices": [0, 17],
        "pst_step_degrees": [1.75, 1.75],
        "tap_cost": 0.0,
        "pst_on_cycle": True,
    }
    for key, expected in physical_required.items():
        if physical.get(key) != expected:
            raise ValueError(f"stress physical screen {key} mismatch")
    nominal_rows = tuple(
        row
        for row in physical.get("scenario_winners", ())
        if row.get("scenario_name") == "congestion_nominal"
    )
    if len(nominal_rows) != 1:
        raise ValueError("stress nominal deterministic winner is missing")
    nominal_winner = tuple(nominal_rows[0].get("tap_vector", ()))
    if nominal_winner != dro_tap:
        raise ValueError("stress deterministic and DRO policy identity is absent")
    return nominal_winner, set(factor_hashes)


def _load_hashed_json(root, relative_path, expected_sha256):
    path = root / relative_path
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"stress source artifact is unreadable: {path}") from exc
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError(f"stress source artifact hash mismatch: {path}")
    try:
        record = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"stress source artifact is invalid JSON: {path}") from exc
    if not isinstance(record, dict):
        raise ValueError(f"stress source artifact must be an object: {path}")
    return record


def _record_sha256(record) -> str:
    payload = json.dumps(
        record,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _integer_tuple(value, label):
    if (
        not isinstance(value, (list, tuple))
        or any(isinstance(item, bool) or not isinstance(item, int) for item in value)
    ):
        raise ValueError(f"{label} must contain integers")
    return tuple(value)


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
        or not math.isfinite(value)
        or value <= 0.0
    ):
        raise ValueError(f"{label} must be positive and finite")
