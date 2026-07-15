from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, replace
from typing import Literal, Mapping, Sequence

import numpy as np

from .matpower_luo_support import (
    normalise_load_multipliers,
    normalise_probabilities,
    scale_matpower_loads,
)
from .matpower_network import MatpowerPSTCase


ScenarioRole = Literal["TRAIN", "CALIBRATION", "TEST", "INTEGRATION"]
SCENARIO_ROLES = frozenset({"TRAIN", "CALIBRATION", "TEST", "INTEGRATION"})
SPATIAL_LOAD_GENERATOR = "graph_smoothed_lognormal_v1"
ScenarioDefinitionKind = Literal["uniform_scalar", "bus_profile"]


@dataclass(frozen=True)
class SpatialLoadGeneratorConfig:
    scenario_count: int
    seed: int
    global_log_sigma: float = 0.03
    local_log_sigma: float = 0.05
    smoothing_weight: float = 0.6
    smoothing_steps: int = 2
    minimum_multiplier: float = 0.8
    maximum_multiplier: float = 1.2

    def __post_init__(self) -> None:
        if (
            isinstance(self.scenario_count, bool)
            or not isinstance(self.scenario_count, int)
            or self.scenario_count <= 0
        ):
            raise ValueError("scenario count must be a positive integer")
        if (
            isinstance(self.seed, bool)
            or not isinstance(self.seed, int)
            or self.seed < 0
        ):
            raise ValueError("scenario seed must be a nonnegative integer")
        sigmas = (self.global_log_sigma, self.local_log_sigma)
        if any(
            not math.isfinite(value) or value < 0.0
            for value in sigmas
        ) or sum(sigmas) <= 0.0:
            raise ValueError("at least one finite nonnegative sigma is required")
        if (
            not math.isfinite(self.smoothing_weight)
            or not 0.0 <= self.smoothing_weight < 1.0
        ):
            raise ValueError("smoothing weight must lie in [0, 1)")
        if (
            isinstance(self.smoothing_steps, bool)
            or not isinstance(self.smoothing_steps, int)
            or self.smoothing_steps < 0
        ):
            raise ValueError("smoothing steps must be a nonnegative integer")
        if (
            not math.isfinite(self.minimum_multiplier)
            or not math.isfinite(self.maximum_multiplier)
            or self.minimum_multiplier <= 0.0
            or self.minimum_multiplier >= self.maximum_multiplier
        ):
            raise ValueError("load multiplier bounds must be finite and ordered")

    def to_record(self) -> dict[str, object]:
        return {
            "scenario_count": self.scenario_count,
            "seed": self.seed,
            "global_log_sigma": self.global_log_sigma,
            "local_log_sigma": self.local_log_sigma,
            "smoothing_weight": self.smoothing_weight,
            "smoothing_steps": self.smoothing_steps,
            "minimum_multiplier": self.minimum_multiplier,
            "maximum_multiplier": self.maximum_multiplier,
        }


@dataclass(frozen=True)
class MatpowerLoadScenario:
    name: str
    bus_ids: tuple[int, ...]
    bus_load_multipliers: tuple[float, ...]
    aggregate_load_multiplier: float
    factor_sha256: str
    study: MatpowerPSTCase

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("load scenario name must be nonempty")
        expected_ids = tuple(bus.bus_id for bus in self.study.network.buses)
        if self.bus_ids != expected_ids:
            raise ValueError("load scenario bus ids must match the study")
        _normalise_bus_load_multipliers(
            self.bus_load_multipliers,
            len(self.bus_ids),
        )
        if (
            not math.isfinite(self.aggregate_load_multiplier)
            or self.aggregate_load_multiplier <= 0.0
        ):
            raise ValueError("aggregate load multiplier must be positive")
        if self.factor_sha256 != _factor_sha256(
            self.bus_ids,
            self.bus_load_multipliers,
        ):
            raise ValueError("load scenario factor hash is inconsistent")

    def to_record(self) -> dict[str, object]:
        return {
            "name": self.name,
            "bus_ids": list(self.bus_ids),
            "bus_load_multipliers": list(self.bus_load_multipliers),
            "aggregate_load_multiplier": self.aggregate_load_multiplier,
            "factor_sha256": self.factor_sha256,
        }


@dataclass(frozen=True)
class MatpowerLoadScenarioSet:
    role: ScenarioRole
    generator_name: str
    generator_configuration: tuple[tuple[str, object], ...]
    base_case_name: str
    dataset_version: str
    source_sha256: str
    pst_branch_indices: tuple[int, ...]
    nominal_probabilities: tuple[float, ...]
    scenarios: tuple[MatpowerLoadScenario, ...]

    def __post_init__(self) -> None:
        if self.role not in SCENARIO_ROLES:
            raise ValueError("unknown load scenario-set role")
        if not isinstance(self.generator_name, str) or not self.generator_name:
            raise ValueError("load scenario generator name must be nonempty")
        if not self.scenarios:
            raise ValueError("load scenario set must be nonempty")
        names = self.scenario_names
        if len(frozenset(names)) != len(names):
            raise ValueError("load scenario names must be unique")
        probabilities = normalise_probabilities(
            self.nominal_probabilities,
            len(self.scenarios),
        )
        if probabilities != self.nominal_probabilities:
            raise ValueError("load scenario probabilities must be normalized")
        _normalise_generator_configuration(self.generator_configuration)
        for scenario in self.scenarios:
            study = scenario.study
            if study.network.name != self.base_case_name:
                raise ValueError("load scenario case name is inconsistent")
            if study.network.dataset_version != self.dataset_version:
                raise ValueError("load scenario dataset version is inconsistent")
            if study.network.source_sha256 != self.source_sha256:
                raise ValueError("load scenario source hash is inconsistent")
            if tuple(
                device.branch_index for device in study.pst_devices
            ) != self.pst_branch_indices:
                raise ValueError("load scenario PST placement is inconsistent")

    @property
    def scenario_names(self) -> tuple[str, ...]:
        return tuple(scenario.name for scenario in self.scenarios)

    @property
    def studies(self) -> tuple[MatpowerPSTCase, ...]:
        return tuple(scenario.study for scenario in self.scenarios)

    @property
    def aggregate_load_multipliers(self) -> tuple[float, ...]:
        return tuple(
            scenario.aggregate_load_multiplier
            for scenario in self.scenarios
        )

    @property
    def fingerprint(self) -> str:
        return _sha256_json(self._manifest_payload())

    def _manifest_payload(self) -> dict[str, object]:
        return {
            "role": self.role,
            "generator_name": self.generator_name,
            "generator_configuration": dict(self.generator_configuration),
            "base_case_name": self.base_case_name,
            "dataset_version": self.dataset_version,
            "source_sha256": self.source_sha256,
            "pst_branch_indices": list(self.pst_branch_indices),
            "nominal_probabilities": list(self.nominal_probabilities),
            "scenarios": [scenario.to_record() for scenario in self.scenarios],
            "power_factor_convention": "same_bus_multiplier_for_pd_and_qd",
        }

    def to_record(self) -> dict[str, object]:
        return {
            **self._manifest_payload(),
            "scenario_set_fingerprint": self.fingerprint,
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        ) + "\n"


@dataclass(frozen=True)
class ResolvedMatpowerLoadScenarios:
    definition_kind: ScenarioDefinitionKind
    scenario_names: tuple[str, ...]
    studies: tuple[MatpowerPSTCase, ...]
    aggregate_load_multipliers: tuple[float, ...]
    nominal_probabilities: tuple[float, ...]
    scenario_set_fingerprint: str | None
    scenario_set: MatpowerLoadScenarioSet | None

    def __post_init__(self) -> None:
        count = len(self.scenario_names)
        if count == 0 or any(
            len(values) != count
            for values in (
                self.studies,
                self.aggregate_load_multipliers,
                self.nominal_probabilities,
            )
        ):
            raise ValueError("resolved load scenario fields must have equal width")
        if len(frozenset(self.scenario_names)) != count:
            raise ValueError("resolved load scenario names must be unique")


def resolve_matpower_load_scenarios(
    study: MatpowerPSTCase,
    *,
    scenario_load_multipliers: Sequence[float] = (1.0,),
    nominal_probabilities: Sequence[float] | None = None,
    load_scenario_set: MatpowerLoadScenarioSet | None = None,
) -> ResolvedMatpowerLoadScenarios:
    legacy_multipliers = normalise_load_multipliers(
        scenario_load_multipliers
    )
    if load_scenario_set is None:
        nominal = normalise_probabilities(
            nominal_probabilities,
            len(legacy_multipliers),
        )
        names = tuple(
            f"load_{index}_{multiplier:.6g}"
            for index, multiplier in enumerate(legacy_multipliers)
        )
        studies = tuple(
            study if multiplier == 1.0 else scale_matpower_loads(
                study,
                multiplier,
            )
            for multiplier in legacy_multipliers
        )
        return ResolvedMatpowerLoadScenarios(
            definition_kind="uniform_scalar",
            scenario_names=names,
            studies=studies,
            aggregate_load_multipliers=legacy_multipliers,
            nominal_probabilities=nominal,
            scenario_set_fingerprint=None,
            scenario_set=None,
        )

    if legacy_multipliers != (1.0,):
        raise ValueError(
            "load_scenario_set cannot be combined with legacy load multipliers"
        )
    if load_scenario_set.role not in {"TRAIN", "INTEGRATION"}:
        raise ValueError(
            "optimization load scenario set must be TRAIN or INTEGRATION"
        )
    validate_load_scenario_set(study, load_scenario_set)
    nominal = load_scenario_set.nominal_probabilities
    if nominal_probabilities is not None:
        requested_nominal = normalise_probabilities(
            nominal_probabilities,
            len(load_scenario_set.scenarios),
        )
        if requested_nominal != nominal:
            raise ValueError(
                "nominal probabilities cannot override the scenario-set manifest"
            )
    return ResolvedMatpowerLoadScenarios(
        definition_kind="bus_profile",
        scenario_names=load_scenario_set.scenario_names,
        studies=load_scenario_set.studies,
        aggregate_load_multipliers=(
            load_scenario_set.aggregate_load_multipliers
        ),
        nominal_probabilities=nominal,
        scenario_set_fingerprint=load_scenario_set.fingerprint,
        scenario_set=load_scenario_set,
    )


def build_spatial_load_scenario_set(
    study: MatpowerPSTCase,
    *,
    role: ScenarioRole,
    config: SpatialLoadGeneratorConfig,
) -> MatpowerLoadScenarioSet:
    transform = spatial_load_correlation_factor(
        study,
        smoothing_weight=config.smoothing_weight,
        smoothing_steps=config.smoothing_steps,
    )
    rng = np.random.default_rng(config.seed)
    global_draws = rng.standard_normal((config.scenario_count, 1))
    local_iid = rng.standard_normal(
        (config.scenario_count, len(study.network.buses))
    )
    local_draws = local_iid @ transform.T
    log_variance = (
        config.global_log_sigma ** 2 + config.local_log_sigma ** 2
    )
    log_factors = (
        config.global_log_sigma * global_draws
        + config.local_log_sigma * local_draws
        - 0.5 * log_variance
    )
    factors = np.clip(
        np.exp(log_factors),
        config.minimum_multiplier,
        config.maximum_multiplier,
    )
    names = tuple(
        f"{role.lower()}_seed{config.seed}_draw{index:04d}"
        for index in range(config.scenario_count)
    )
    return build_load_scenario_set_from_bus_factors(
        study,
        role=role,
        scenario_names=names,
        bus_load_multiplier_rows=tuple(
            tuple(float(value) for value in row)
            for row in factors
        ),
        nominal_probabilities=None,
        generator_name=SPATIAL_LOAD_GENERATOR,
        generator_configuration=config.to_record(),
    )


def build_spatial_load_scenario_batches(
    study: MatpowerPSTCase,
    *,
    role: ScenarioRole,
    config: SpatialLoadGeneratorConfig,
    batch_count: int,
    seed_stride: int = 1,
) -> tuple[MatpowerLoadScenarioSet, ...]:
    if (
        isinstance(batch_count, bool)
        or not isinstance(batch_count, int)
        or batch_count <= 0
    ):
        raise ValueError("spatial load batch count must be a positive integer")
    if (
        isinstance(seed_stride, bool)
        or not isinstance(seed_stride, int)
        or seed_stride <= 0
    ):
        raise ValueError("spatial load seed stride must be a positive integer")
    return tuple(
        build_spatial_load_scenario_set(
            study,
            role=role,
            config=replace(
                config,
                seed=config.seed + batch_index * seed_stride,
            ),
        )
        for batch_index in range(batch_count)
    )


def build_load_scenario_set_from_bus_factors(
    study: MatpowerPSTCase,
    *,
    role: ScenarioRole,
    scenario_names: Sequence[str],
    bus_load_multiplier_rows: Sequence[Sequence[float]],
    nominal_probabilities: Sequence[float] | None,
    generator_name: str,
    generator_configuration: Mapping[str, object] | Sequence[
        tuple[str, object]
    ] = (),
) -> MatpowerLoadScenarioSet:
    names = tuple(str(name) for name in scenario_names)
    rows = tuple(
        _normalise_bus_load_multipliers(row, len(study.network.buses))
        for row in bus_load_multiplier_rows
    )
    if not names or len(names) != len(rows):
        raise ValueError("load scenario names and factor rows must be nonempty")
    if any(not name for name in names) or len(frozenset(names)) != len(names):
        raise ValueError("load scenario names must be nonempty and unique")
    base_total = study.network.total_load_mw
    if not math.isfinite(base_total) or base_total <= 0.0:
        raise ValueError("load scenarios require positive base active demand")
    bus_ids = tuple(bus.bus_id for bus in study.network.buses)
    scenarios: tuple[MatpowerLoadScenario, ...] = ()
    for name, factors in zip(names, rows):
        scenario_study = apply_bus_load_multipliers(study, factors)
        aggregate = scenario_study.network.total_load_mw / base_total
        scenarios += (
            MatpowerLoadScenario(
                name=name,
                bus_ids=bus_ids,
                bus_load_multipliers=factors,
                aggregate_load_multiplier=float(aggregate),
                factor_sha256=_factor_sha256(bus_ids, factors),
                study=scenario_study,
            ),
        )
    probabilities = normalise_probabilities(
        nominal_probabilities,
        len(scenarios),
    )
    configuration = _normalise_generator_configuration(
        generator_configuration,
    )
    result = MatpowerLoadScenarioSet(
        role=role,
        generator_name=generator_name,
        generator_configuration=configuration,
        base_case_name=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        pst_branch_indices=tuple(
            device.branch_index for device in study.pst_devices
        ),
        nominal_probabilities=probabilities,
        scenarios=scenarios,
    )
    validate_load_scenario_set(study, result)
    return result


def apply_bus_load_multipliers(
    study: MatpowerPSTCase,
    bus_load_multipliers: Sequence[float],
) -> MatpowerPSTCase:
    factors = _normalise_bus_load_multipliers(
        bus_load_multipliers,
        len(study.network.buses),
    )
    return replace(
        study,
        network=replace(
            study.network,
            buses=tuple(
                replace(
                    bus,
                    pd_mw=bus.pd_mw * factor,
                    qd_mvar=bus.qd_mvar * factor,
                )
                for bus, factor in zip(study.network.buses, factors)
            ),
        ),
    )


def validate_load_scenario_set(
    base_study: MatpowerPSTCase,
    scenario_set: MatpowerLoadScenarioSet,
    *,
    tolerance: float = 1e-9,
) -> None:
    if scenario_set.base_case_name != base_study.network.name:
        raise ValueError("scenario set does not match the base case")
    if scenario_set.dataset_version != base_study.network.dataset_version:
        raise ValueError("scenario set dataset version does not match")
    if scenario_set.source_sha256 != base_study.network.source_sha256:
        raise ValueError("scenario set source hash does not match")
    expected_pst = tuple(
        device.branch_index for device in base_study.pst_devices
    )
    if scenario_set.pst_branch_indices != expected_pst:
        raise ValueError("scenario set PST placement does not match")
    for scenario in scenario_set.scenarios:
        if scenario.study.pst_devices != base_study.pst_devices:
            raise ValueError("scenario PST devices differ from the base study")
        if replace(
            scenario.study.network,
            buses=base_study.network.buses,
        ) != base_study.network:
            raise ValueError("scenario changes non-load network data")
        for base_bus, scenario_bus, factor in zip(
            base_study.network.buses,
            scenario.study.network.buses,
            scenario.bus_load_multipliers,
        ):
            expected_p = base_bus.pd_mw * factor
            expected_q = base_bus.qd_mvar * factor
            if (
                abs(scenario_bus.pd_mw - expected_p) > tolerance
                or abs(scenario_bus.qd_mvar - expected_q) > tolerance
            ):
                raise ValueError("scenario violates power-factor load scaling")


def spatial_load_correlation_matrix(
    study: MatpowerPSTCase,
    *,
    smoothing_weight: float,
    smoothing_steps: int,
) -> np.ndarray:
    transform = spatial_load_correlation_factor(
        study,
        smoothing_weight=smoothing_weight,
        smoothing_steps=smoothing_steps,
    )
    correlation = transform @ transform.T
    return 0.5 * (correlation + correlation.T)


def spatial_load_correlation_factor(
    study: MatpowerPSTCase,
    *,
    smoothing_weight: float,
    smoothing_steps: int,
) -> np.ndarray:
    if (
        not math.isfinite(smoothing_weight)
        or not 0.0 <= smoothing_weight < 1.0
    ):
        raise ValueError("smoothing weight must lie in [0, 1)")
    if (
        isinstance(smoothing_steps, bool)
        or not isinstance(smoothing_steps, int)
        or smoothing_steps < 0
    ):
        raise ValueError("smoothing steps must be a nonnegative integer")
    bus_ids = tuple(bus.bus_id for bus in study.network.buses)
    positions = {bus_id: index for index, bus_id in enumerate(bus_ids)}
    size = len(bus_ids)
    adjacency = np.zeros((size, size), dtype=float)
    for branch in study.network.branches:
        if branch.status <= 0:
            continue
        left = positions[branch.from_bus]
        right = positions[branch.to_bus]
        adjacency[left, right] = 1.0
        adjacency[right, left] = 1.0
    degrees = adjacency.sum(axis=1)
    inverse_sqrt = np.zeros(size, dtype=float)
    positive = degrees > 0.0
    inverse_sqrt[positive] = 1.0 / np.sqrt(degrees[positive])
    normalized_adjacency = (
        inverse_sqrt[:, None] * adjacency * inverse_sqrt[None, :]
    )
    smoother = (
        (1.0 - smoothing_weight) * np.eye(size)
        + smoothing_weight * normalized_adjacency
    )
    transform = np.linalg.matrix_power(smoother, smoothing_steps)
    row_norms = np.linalg.norm(transform, axis=1)
    if np.any(row_norms <= 1e-12):
        raise ValueError("spatial load smoother is numerically singular")
    return transform / row_norms[:, None]


def _normalise_bus_load_multipliers(
    values: Sequence[float],
    count: int,
) -> tuple[float, ...]:
    try:
        factors = tuple(float(value) for value in values)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("bus load multipliers must be finite and positive") from exc
    if len(factors) != count or any(
        not math.isfinite(value) or value <= 0.0
        for value in factors
    ):
        raise ValueError("bus load multipliers must be finite and positive")
    return factors


def _normalise_generator_configuration(
    configuration: Mapping[str, object] | Sequence[tuple[str, object]],
) -> tuple[tuple[str, object], ...]:
    items = (
        tuple(configuration.items())
        if isinstance(configuration, Mapping)
        else tuple(configuration)
    )
    normalized: tuple[tuple[str, object], ...] = ()
    for key, value in items:
        if not isinstance(key, str) or not key:
            raise ValueError("generator configuration keys must be nonempty")
        if isinstance(value, bool) or not isinstance(
            value,
            (str, int, float, type(None)),
        ):
            raise ValueError("generator configuration values must be JSON scalars")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("generator configuration values must be finite")
        normalized += ((key, value),)
    if len(frozenset(key for key, _ in normalized)) != len(normalized):
        raise ValueError("generator configuration keys must be unique")
    return tuple(sorted(normalized))


def _factor_sha256(bus_ids, factors) -> str:
    return _sha256_json({
        "bus_ids": list(bus_ids),
        "bus_load_multipliers": list(factors),
    })


def _sha256_json(value) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("ascii")
    return hashlib.sha256(payload).hexdigest()
