from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np

from .matpower_case import MatpowerCase, load_pglib_case
from .matpower_network import MatpowerPSTCase, PSTDevice, cycle_branch_indices
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    ScenarioRole,
    build_load_scenario_set_from_bus_factors,
)


ROOT = Path(__file__).resolve().parents[2]
CASE14_PATH = ROOT / "data" / "pglib" / "v23.07" / "pglib_opf_case14_ieee.m"
CASE14_TAP_VALUES = tuple(range(-6, 7))
CASE14_STEP_DEG = 2.5
CASE14_TAP_COUNT = 13 ** 4
CASE14_PRESSURE_GENERATOR = "case14_load_level_spatial_pressure_v1"


@dataclass(frozen=True)
class Case14PressureProfile:
    name: str
    load_scale: float
    bus_load_multipliers: tuple[float, ...]
    source: str

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("case14 pressure profile name must be nonempty")
        if not math.isfinite(self.load_scale) or self.load_scale <= 0.0:
            raise ValueError("case14 pressure load scale must be positive")
        if not self.bus_load_multipliers or any(
            not math.isfinite(value) or value <= 0.0
            for value in self.bus_load_multipliers
        ):
            raise ValueError("case14 pressure factors must be finite and positive")
        if not self.source:
            raise ValueError("case14 pressure profile source must be nonempty")

    @property
    def factor_sha256(self) -> str:
        return _sha256_json(list(self.bus_load_multipliers))

    def to_record(self) -> dict[str, object]:
        return {
            "name": self.name,
            "load_scale": self.load_scale,
            "bus_load_multipliers": list(self.bus_load_multipliers),
            "factor_sha256": self.factor_sha256,
            "source": self.source,
        }


def load_case14_network() -> MatpowerCase:
    return load_pglib_case(CASE14_PATH)


def build_case14_study(
    branch_indices: Sequence[int],
    *,
    tap_values: Sequence[int] = CASE14_TAP_VALUES,
    step_deg: float = CASE14_STEP_DEG,
) -> MatpowerPSTCase:
    branches = tuple(int(value) for value in branch_indices)
    if len(branches) != 4 or len(frozenset(branches)) != 4:
        raise ValueError("case14 protocol requires four distinct PST branches")
    taps = tuple(int(value) for value in tap_values)
    study = MatpowerPSTCase(
        network=load_case14_network(),
        pst_devices=tuple(
            PSTDevice(branch_index, taps, float(step_deg))
            for branch_index in branches
        ),
    )
    if study.tap_vector_count != CASE14_TAP_COUNT:
        raise ValueError("case14 protocol requires 4 PST by 13 positions")
    if study.tap_cost((0, 0, 0, 0)) != 0.0:
        raise ValueError("case14 PST direct tap cost must remain zero")
    return study


def case14_cycle_branches() -> tuple[int, ...]:
    return cycle_branch_indices(load_case14_network())


def build_structured_pressure_profiles(
    network: MatpowerCase,
    *,
    load_scales: Sequence[float],
    redistribution_amplitudes: Sequence[float],
    target_bus_sets: Sequence[Sequence[int]],
) -> tuple[Case14PressureProfile, ...]:
    profiles: list[Case14PressureProfile] = []
    for target_index, target_bus_ids in enumerate(target_bus_sets):
        target = frozenset(int(value) for value in target_bus_ids)
        for scale in load_scales:
            for amplitude in redistribution_amplitudes:
                try:
                    factors = _target_redistribution_factors(
                        network,
                        target,
                        load_scale=float(scale),
                        redistribution_amplitude=float(amplitude),
                    )
                except ValueError:
                    continue
                profiles.append(Case14PressureProfile(
                    name=(
                        f"structured_target{target_index:02d}_"
                        f"scale{float(scale):.4f}_amp{float(amplitude):.4f}"
                    ),
                    load_scale=float(scale),
                    bus_load_multipliers=factors,
                    source="structured_weighted_load_transfer",
                ))
    return tuple(profiles)


def build_random_pressure_profiles(
    network: MatpowerCase,
    *,
    seed: int,
    profile_count: int,
    minimum_scale: float,
    maximum_scale: float,
    spatial_log_sigma: float,
    minimum_spatial_factor: float,
    maximum_spatial_factor: float,
) -> tuple[Case14PressureProfile, ...]:
    if profile_count <= 0:
        raise ValueError("case14 random pressure count must be positive")
    if not 0.0 < minimum_scale <= maximum_scale:
        raise ValueError("case14 random pressure scales must be ordered")
    if spatial_log_sigma <= 0.0:
        raise ValueError("case14 random pressure sigma must be positive")
    if not 0.0 < minimum_spatial_factor < maximum_spatial_factor:
        raise ValueError("case14 random pressure factor bounds must be ordered")
    base = np.asarray([bus.pd_mw for bus in network.buses], dtype=float)
    positive = np.flatnonzero(base > 0.0)
    total = float(base.sum())
    rng = np.random.default_rng(seed)
    profiles: list[Case14PressureProfile] = []
    for index in range(profile_count):
        scale = float(rng.uniform(minimum_scale, maximum_scale))
        spatial = np.ones(len(base), dtype=float)
        raw = np.exp(rng.normal(0.0, spatial_log_sigma, len(positive)))
        raw = np.clip(raw, minimum_spatial_factor, maximum_spatial_factor)
        raw *= total / float(base[positive] @ raw)
        if (
            float(raw.min()) < minimum_spatial_factor
            or float(raw.max()) > maximum_spatial_factor
        ):
            continue
        spatial[positive] = raw
        factors = tuple(float(scale * value) for value in spatial)
        profiles.append(Case14PressureProfile(
            name=f"random_seed{seed}_draw{index:04d}",
            load_scale=scale,
            bus_load_multipliers=factors,
            source="seeded_bounded_total_preserving_spatial_draw",
        ))
    if not profiles:
        raise ValueError("case14 random pressure generator accepted no profiles")
    return tuple(profiles)


def rescale_pressure_profile(
    profile: Case14PressureProfile,
    load_scale: float,
) -> Case14PressureProfile:
    scale = float(load_scale)
    if not math.isfinite(scale) or scale <= 0.0:
        raise ValueError("case14 rescaled pressure level must be positive")
    ratio = scale / profile.load_scale
    return Case14PressureProfile(
        name=f"{profile.name}_rescale{scale:.4f}",
        load_scale=scale,
        bus_load_multipliers=tuple(
            ratio * value for value in profile.bus_load_multipliers
        ),
        source=f"rescaled_{profile.source}",
    )


def build_anchor_jitter_pressure_profiles(
    network: MatpowerCase,
    *,
    anchor_factors: Sequence[float],
    seed: int,
    profile_count: int,
    relative_log_sigma: float,
    minimum_relative_factor: float,
    maximum_relative_factor: float,
) -> tuple[Case14PressureProfile, ...]:
    anchor = np.asarray(tuple(float(value) for value in anchor_factors))
    if anchor.shape != (len(network.buses),) or np.any(anchor <= 0.0):
        raise ValueError("case14 anchor jitter factors are invalid")
    if profile_count <= 0 or relative_log_sigma <= 0.0:
        raise ValueError("case14 anchor jitter controls must be positive")
    if not 0.0 < minimum_relative_factor < 1.0 < maximum_relative_factor:
        raise ValueError("case14 anchor jitter bounds must straddle one")
    base = np.asarray([bus.pd_mw for bus in network.buses], dtype=float)
    positive = np.flatnonzero(base > 0.0)
    anchor_total = float(base @ anchor)
    load_scale = anchor_total / float(base.sum())
    rng = np.random.default_rng(seed)
    profiles: list[Case14PressureProfile] = []
    for draw_index in range(profile_count):
        accepted = False
        for _attempt in range(1000):
            relative = np.ones(len(base), dtype=float)
            relative[positive] = np.clip(
                np.exp(rng.normal(0.0, relative_log_sigma, len(positive))),
                minimum_relative_factor,
                maximum_relative_factor,
            )
            factors = anchor * relative
            factors *= anchor_total / float(base @ factors)
            normalized_relative = factors[positive] / anchor[positive]
            if (
                float(normalized_relative.min()) >= minimum_relative_factor
                and float(normalized_relative.max()) <= maximum_relative_factor
            ):
                accepted = True
                break
        if not accepted:
            raise ValueError("case14 anchor jitter draw budget exhausted")
        profiles.append(Case14PressureProfile(
            name=f"anchor_jitter_seed{seed}_draw{draw_index:04d}",
            load_scale=load_scale,
            bus_load_multipliers=tuple(float(value) for value in factors),
            source="seeded_anchor_relative_jitter_total_preserving",
        ))
    return tuple(profiles)


def build_held_out_pressure_scenario_set(
    study: MatpowerPSTCase,
    *,
    role: ScenarioRole,
    anchor_factors: Sequence[float],
    seed: int,
    scenario_count: int,
    jitter_weight: float,
    minimum_spatial_factor: float,
    maximum_spatial_factor: float,
) -> MatpowerLoadScenarioSet:
    if scenario_count < 2:
        raise ValueError("case14 formal scenario set requires at least two rows")
    if not 0.0 < jitter_weight < 1.0:
        raise ValueError("case14 held-out jitter weight must lie in (0, 1)")
    anchor = np.asarray(tuple(float(value) for value in anchor_factors))
    if anchor.shape != (len(study.network.buses),) or np.any(anchor <= 0.0):
        raise ValueError("case14 held-out anchor factors are invalid")
    base = np.asarray([bus.pd_mw for bus in study.network.buses], dtype=float)
    positive = np.flatnonzero(base > 0.0)
    anchor_total = float(base @ anchor)
    rng = np.random.default_rng(seed)
    rows: list[tuple[float, ...]] = [tuple(float(value) for value in anchor)]
    for _ in range(scenario_count - 1):
        raw = np.ones(len(base), dtype=float)
        accepted = False
        for _attempt in range(10000):
            draw = rng.uniform(
                minimum_spatial_factor,
                maximum_spatial_factor,
                len(positive),
            )
            draw *= anchor_total / float(base[positive] @ draw)
            if (
                float(draw.min()) >= minimum_spatial_factor
                and float(draw.max()) <= maximum_spatial_factor
            ):
                raw[positive] = draw
                accepted = True
                break
        if not accepted:
            raise ValueError("case14 held-out jitter draw budget exhausted")
        mixed = (1.0 - jitter_weight) * anchor + jitter_weight * raw
        mixed *= anchor_total / float(base @ mixed)
        rows.append(tuple(float(value) for value in mixed))
    names = tuple(
        "formal_anchor" if index == 0 else f"formal_seed{seed}_draw{index:02d}"
        for index in range(scenario_count)
    )
    return build_load_scenario_set_from_bus_factors(
        study,
        role=role,
        scenario_names=names,
        bus_load_multiplier_rows=rows,
        nominal_probabilities=None,
        generator_name=CASE14_PRESSURE_GENERATOR,
        generator_configuration={
            "seed": seed,
            "scenario_count": scenario_count,
            "jitter_weight": jitter_weight,
            "minimum_spatial_factor": minimum_spatial_factor,
            "maximum_spatial_factor": maximum_spatial_factor,
            "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
            "non_load_network_data": "unchanged",
        },
    )


def non_load_case_fingerprint(network: MatpowerCase) -> str:
    payload = {
        "name": network.name,
        "dataset_version": network.dataset_version,
        "source_sha256": network.source_sha256,
        "base_mva": network.base_mva,
        "buses_without_load": [
            {
                key: value
                for key, value in bus.__dict__.items()
                if key not in {"pd_mw", "qd_mvar"}
            }
            for bus in network.buses
        ],
        "generators": [generator.__dict__ for generator in network.generators],
        "generator_costs": [cost.__dict__ for cost in network.generator_costs],
        "branches": [branch.__dict__ for branch in network.branches],
    }
    return _sha256_json(payload)


def _target_redistribution_factors(
    network: MatpowerCase,
    target_bus_ids: frozenset[int],
    *,
    load_scale: float,
    redistribution_amplitude: float,
) -> tuple[float, ...]:
    if not math.isfinite(load_scale) or load_scale <= 0.0:
        raise ValueError("case14 structured load scale must be positive")
    if not math.isfinite(redistribution_amplitude) or redistribution_amplitude < 0.0:
        raise ValueError("case14 redistribution amplitude must be nonnegative")
    positive = tuple(bus for bus in network.buses if bus.pd_mw > 0.0)
    target_load = sum(
        bus.pd_mw for bus in positive if bus.bus_id in target_bus_ids
    )
    donor_load = sum(
        bus.pd_mw for bus in positive if bus.bus_id not in target_bus_ids
    )
    if target_load <= 0.0 or donor_load <= 0.0:
        raise ValueError("case14 target set must split positive-load buses")
    donor_reduction = redistribution_amplitude * target_load / donor_load
    if donor_reduction >= 1.0:
        raise ValueError("case14 structured redistribution makes donor load nonpositive")
    return tuple(
        float(load_scale)
        * (
            1.0 + redistribution_amplitude
            if bus.pd_mw > 0.0 and bus.bus_id in target_bus_ids
            else 1.0 - donor_reduction
            if bus.pd_mw > 0.0
            else 1.0
        )
        for bus in network.buses
    )


def _sha256_json(value: object) -> str:
    raw = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("ascii")
    return hashlib.sha256(raw).hexdigest()
