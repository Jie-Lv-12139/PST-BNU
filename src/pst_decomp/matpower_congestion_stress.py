from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .matpower_network import MatpowerPSTCase
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    ScenarioRole,
    build_load_scenario_set_from_bus_factors,
)


CONGESTION_STRESS_GENERATOR = "dc_preselected_congestion_stress_v1"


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
        if isinstance(self.seed, bool) or not isinstance(self.seed, int) or self.seed < 0:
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


def build_congestion_stress_scenario_set(
    study: MatpowerPSTCase,
    *,
    role: ScenarioRole,
    config: CongestionStressGeneratorConfig = CongestionStressGeneratorConfig(),
) -> MatpowerLoadScenarioSet:
    base_load = np.asarray(
        [bus.pd_mw for bus in study.network.buses],
        dtype=float,
    )
    positive = np.flatnonzero(base_load > 0.0)
    total = float(base_load.sum())
    if not positive.size or not math.isfinite(total) or total <= 0.0:
        raise ValueError("congestion stress requires positive active demand")

    accepted: list[np.ndarray] = []
    rng = np.random.default_rng(config.seed)
    required_index = max(
        config.accepted_profile_a_index,
        config.accepted_profile_b_index,
    )
    for _ in range(config.raw_draw_count):
        factors = np.ones(len(base_load), dtype=float)
        factors[positive] = rng.uniform(
            config.minimum_multiplier,
            config.maximum_multiplier,
            len(positive),
        )
        factors[positive] *= total / float(base_load @ factors)
        if (
            float(factors[positive].min()) >= config.minimum_multiplier
            and float(factors[positive].max()) <= config.maximum_multiplier
        ):
            accepted.append(factors)
            if len(accepted) > required_index:
                break
    if len(accepted) <= required_index:
        raise ValueError("congestion-stress draw budget did not reach selected profiles")

    nominal = np.ones(len(base_load), dtype=float)
    profile_a = accepted[config.accepted_profile_a_index]
    profile_b = accepted[config.accepted_profile_b_index]
    interpolated_a = nominal + config.interpolation_weight * (profile_a - nominal)
    rows = (nominal, profile_a, interpolated_a, profile_b)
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
