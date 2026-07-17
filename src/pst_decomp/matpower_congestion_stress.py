from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from .matpower_network import MatpowerPSTCase
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    ScenarioRole,
    build_load_scenario_set_from_bus_factors,
)


CONGESTION_STRESS_GENERATOR = "dc_preselected_congestion_stress_v1"
CONGESTION_STRESS_DISTRIBUTION_GENERATOR = (
    "stratified_congestion_stress_jitter_v1"
)
_CONGESTION_REGIME_NAMES = (
    "nominal",
    "profile_a",
    "profile_a_interpolated",
    "profile_b",
)


@dataclass(frozen=True)
class CongestionStressGeneratorConfig:
    seed: int = 2026071710
    raw_draw_count: int = 5000
    minimum_multiplier: float = 0.8
    maximum_multiplier: float = 1.2
    accepted_profile_a_index: int = 4
    accepted_profile_b_index: int = 1466
    interpolation_weight: float = 0.95

    def __post_init__(self) -> None:
        if (
            isinstance(self.seed, bool)
            or not isinstance(self.seed, int)
            or self.seed < 0
        ):
            raise ValueError("congestion-stress seed must be a nonnegative integer")
        if (
            isinstance(self.raw_draw_count, bool)
            or not isinstance(self.raw_draw_count, int)
            or self.raw_draw_count <= 0
        ):
            raise ValueError("congestion-stress draw count must be positive")
        if (
            not math.isfinite(self.minimum_multiplier)
            or not math.isfinite(self.maximum_multiplier)
            or self.minimum_multiplier <= 0.0
            or self.minimum_multiplier >= 1.0
            or self.maximum_multiplier <= 1.0
        ):
            raise ValueError("congestion-stress multiplier bounds must straddle one")
        indices = (
            self.accepted_profile_a_index,
            self.accepted_profile_b_index,
        )
        if any(
            isinstance(index, bool) or not isinstance(index, int) or index < 0
            for index in indices
        ) or indices[0] == indices[1]:
            raise ValueError("congestion-stress profile indices must be distinct")
        if (
            not math.isfinite(self.interpolation_weight)
            or not 0.0 < self.interpolation_weight < 1.0
        ):
            raise ValueError("congestion-stress interpolation weight must lie in (0, 1)")

    def to_record(self) -> dict[str, object]:
        return {
            "seed": self.seed,
            "raw_draw_count": self.raw_draw_count,
            "minimum_multiplier": self.minimum_multiplier,
            "maximum_multiplier": self.maximum_multiplier,
            "accepted_profile_a_index": self.accepted_profile_a_index,
            "accepted_profile_b_index": self.accepted_profile_b_index,
            "interpolation_weight": self.interpolation_weight,
            "selection_scope": "pilot_dc_preselection_not_formal_test_data",
            "load_total_rule": "exact_active_load_preservation",
        }


@dataclass(frozen=True)
class CongestionStressDistributionConfig:
    scenario_count: int
    seed: int
    jitter_weight: float = 0.05
    anchor_seed: int = 2026071710
    anchor_raw_draw_count: int = 5000
    minimum_multiplier: float = 0.8
    maximum_multiplier: float = 1.2
    accepted_profile_a_index: int = 4
    accepted_profile_b_index: int = 1466
    interpolation_weight: float = 0.95
    jitter_raw_draw_count: int = 5000

    def __post_init__(self) -> None:
        if (
            isinstance(self.scenario_count, bool)
            or not isinstance(self.scenario_count, int)
            or self.scenario_count <= 0
            or self.scenario_count % len(_CONGESTION_REGIME_NAMES) != 0
        ):
            raise ValueError(
                "congestion-stress distribution count must be a positive "
                "multiple of four"
            )
        if isinstance(self.seed, bool) or not isinstance(self.seed, int) or self.seed < 0:
            raise ValueError(
                "congestion-stress distribution seed must be nonnegative"
            )
        if (
            not math.isfinite(self.jitter_weight)
            or not 0.0 < self.jitter_weight < 1.0
        ):
            raise ValueError(
                "congestion-stress distribution jitter weight must lie in (0, 1)"
            )
        if (
            isinstance(self.jitter_raw_draw_count, bool)
            or not isinstance(self.jitter_raw_draw_count, int)
            or self.jitter_raw_draw_count <= 0
        ):
            raise ValueError(
                "congestion-stress jitter draw count must be positive"
            )
        _ = self.anchor_config

    @property
    def anchor_config(self) -> CongestionStressGeneratorConfig:
        return CongestionStressGeneratorConfig(
            seed=self.anchor_seed,
            raw_draw_count=self.anchor_raw_draw_count,
            minimum_multiplier=self.minimum_multiplier,
            maximum_multiplier=self.maximum_multiplier,
            accepted_profile_a_index=self.accepted_profile_a_index,
            accepted_profile_b_index=self.accepted_profile_b_index,
            interpolation_weight=self.interpolation_weight,
        )

    def to_record(self) -> dict[str, object]:
        return {
            "scenario_count": self.scenario_count,
            "seed": self.seed,
            "jitter_weight": self.jitter_weight,
            "anchor_seed": self.anchor_seed,
            "anchor_raw_draw_count": self.anchor_raw_draw_count,
            "minimum_multiplier": self.minimum_multiplier,
            "maximum_multiplier": self.maximum_multiplier,
            "accepted_profile_a_index": self.accepted_profile_a_index,
            "accepted_profile_b_index": self.accepted_profile_b_index,
            "interpolation_weight": self.interpolation_weight,
            "jitter_raw_draw_count": self.jitter_raw_draw_count,
            "regime_count": len(_CONGESTION_REGIME_NAMES),
            "regime_sampling": "exactly_balanced_stratified",
            "jitter_rule": (
                "convex_mix_with_independent_total_preserving_bounded_profile"
            ),
            "anchor_scope": (
                "fixed_post_pilot_stress_anchors_no_calibration_or_test_selection"
            ),
            "load_total_rule": "exact_active_load_preservation",
        }


def build_congestion_stress_scenario_set(
    study: MatpowerPSTCase,
    *,
    role: ScenarioRole,
    config: CongestionStressGeneratorConfig = CongestionStressGeneratorConfig(),
) -> MatpowerLoadScenarioSet:
    base_load = _base_active_load(study)
    rows = _congestion_stress_anchor_rows(base_load, config)
    _validate_factor_rows(base_load, rows, config)

    return build_load_scenario_set_from_bus_factors(
        study,
        role=role,
        scenario_names=(
            "congestion_nominal",
            "congestion_profile_a",
            "congestion_profile_a_interpolated",
            "congestion_profile_b",
        ),
        bus_load_multiplier_rows=tuple(
            tuple(float(value) for value in row) for row in rows
        ),
        nominal_probabilities=None,
        generator_name=CONGESTION_STRESS_GENERATOR,
        generator_configuration=config.to_record(),
    )


def build_congestion_stress_distribution_scenario_set(
    study: MatpowerPSTCase,
    *,
    role: ScenarioRole,
    config: CongestionStressDistributionConfig,
) -> MatpowerLoadScenarioSet:
    base_load = _base_active_load(study)
    anchors = _congestion_stress_anchor_rows(
        base_load,
        config.anchor_config,
    )
    repeats = config.scenario_count // len(anchors)
    regime_indices = np.repeat(np.arange(len(anchors)), repeats)
    rng = np.random.default_rng(config.seed)
    rng.shuffle(regime_indices)
    rows: list[np.ndarray] = []
    names: list[str] = []
    for draw_index, regime_index in enumerate(regime_indices):
        jitter = _draw_total_preserving_profile(
            base_load,
            rng,
            minimum_multiplier=config.minimum_multiplier,
            maximum_multiplier=config.maximum_multiplier,
            raw_draw_count=config.jitter_raw_draw_count,
        )
        row = (
            (1.0 - config.jitter_weight) * anchors[int(regime_index)]
            + config.jitter_weight * jitter
        )
        rows.append(row)
        names.append(
            f"{role.lower()}_stress_seed{config.seed}_draw{draw_index:04d}_"
            f"{_CONGESTION_REGIME_NAMES[int(regime_index)]}"
        )
    normalized_rows = tuple(rows)
    _validate_factor_rows(base_load, normalized_rows, config.anchor_config)
    return build_load_scenario_set_from_bus_factors(
        study,
        role=role,
        scenario_names=tuple(names),
        bus_load_multiplier_rows=tuple(
            tuple(float(value) for value in row)
            for row in normalized_rows
        ),
        nominal_probabilities=None,
        generator_name=CONGESTION_STRESS_DISTRIBUTION_GENERATOR,
        generator_configuration=config.to_record(),
    )


def build_congestion_stress_distribution_batches(
    study: MatpowerPSTCase,
    *,
    role: ScenarioRole,
    config: CongestionStressDistributionConfig,
    batch_count: int,
    seed_stride: int = 1,
) -> tuple[MatpowerLoadScenarioSet, ...]:
    if (
        isinstance(batch_count, bool)
        or not isinstance(batch_count, int)
        or batch_count <= 0
    ):
        raise ValueError("congestion-stress batch count must be positive")
    if (
        isinstance(seed_stride, bool)
        or not isinstance(seed_stride, int)
        or seed_stride <= 0
    ):
        raise ValueError("congestion-stress seed stride must be positive")
    return tuple(
        build_congestion_stress_distribution_scenario_set(
            study,
            role=role,
            config=replace(
                config,
                seed=config.seed + batch_index * seed_stride,
            ),
        )
        for batch_index in range(batch_count)
    )


def _base_active_load(study: MatpowerPSTCase) -> np.ndarray:
    base_load = np.asarray(
        [bus.pd_mw for bus in study.network.buses],
        dtype=float,
    )
    if (
        not np.any(base_load > 0.0)
        or not math.isfinite(float(base_load.sum()))
        or float(base_load.sum()) <= 0.0
    ):
        raise ValueError("congestion stress requires positive active demand")
    return base_load


def _congestion_stress_anchor_rows(base_load, config):
    required_index = max(
        config.accepted_profile_a_index,
        config.accepted_profile_b_index,
    )
    accepted: list[np.ndarray] = []
    rng = np.random.default_rng(config.seed)
    for _ in range(config.raw_draw_count):
        factors = _draw_total_preserving_profile(
            base_load,
            rng,
            minimum_multiplier=config.minimum_multiplier,
            maximum_multiplier=config.maximum_multiplier,
            raw_draw_count=1,
            raise_on_failure=False,
        )
        if factors is not None:
            accepted.append(factors)
            if len(accepted) > required_index:
                break
    if len(accepted) <= required_index:
        raise ValueError(
            "congestion-stress draw budget did not reach selected profiles"
        )
    nominal = np.ones(len(base_load), dtype=float)
    profile_a = accepted[config.accepted_profile_a_index]
    profile_b = accepted[config.accepted_profile_b_index]
    interpolated_a = nominal + config.interpolation_weight * (
        profile_a - nominal
    )
    return nominal, profile_a, interpolated_a, profile_b


def _draw_total_preserving_profile(
    base_load,
    rng,
    *,
    minimum_multiplier,
    maximum_multiplier,
    raw_draw_count,
    raise_on_failure=True,
):
    positive = np.flatnonzero(base_load > 0.0)
    total = float(base_load.sum())
    for _ in range(raw_draw_count):
        factors = np.ones(len(base_load), dtype=float)
        factors[positive] = rng.uniform(
            minimum_multiplier,
            maximum_multiplier,
            len(positive),
        )
        factors[positive] *= total / float(base_load @ factors)
        if (
            float(factors[positive].min()) >= minimum_multiplier
            and float(factors[positive].max()) <= maximum_multiplier
        ):
            return factors
    if raise_on_failure:
        raise ValueError(
            "congestion-stress jitter draw budget produced no valid profile"
        )
    return None


def _validate_factor_rows(base_load, rows, config) -> None:
    positive = np.flatnonzero(base_load > 0.0)
    zero = np.flatnonzero(base_load <= 0.0)
    total = float(base_load.sum())
    fingerprints = set()
    for row in rows:
        if row.shape != base_load.shape or not np.all(np.isfinite(row)):
            raise ValueError("congestion-stress factor rows must be finite")
        if (
            float(row[positive].min()) < config.minimum_multiplier - 1e-12
            or float(row[positive].max()) > config.maximum_multiplier + 1e-12
            or (zero.size and not np.allclose(row[zero], 1.0, atol=0.0, rtol=0.0))
        ):
            raise ValueError("congestion-stress factor row violates its load box")
        if abs(float(base_load @ row) - total) > 1e-9:
            raise ValueError("congestion-stress factor row changes total active load")
        fingerprints.add(tuple(float(value) for value in row))
    if len(fingerprints) != len(rows):
        raise ValueError("congestion-stress factor rows must be distinct")
