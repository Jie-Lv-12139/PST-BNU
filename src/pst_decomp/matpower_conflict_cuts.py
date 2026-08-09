from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Callable, Mapping, Sequence

from .matpower_luo_master import MatpowerMasterFeasibilityCut
from .matpower_network import MatpowerPSTCase
from .matpower_spatial_bnb import (
    MatpowerFixedTapRootCertificate,
    solve_matpower_fixed_tap_root_certificate,
)


@dataclass(frozen=True)
class MatpowerHammingOneRootConflictAttempt:
    """Evidence for a selector conflict covering one full PST block.

    The cut is present only when every completion of the dropped selector block
    has an independent, strict fixed-tap root-infeasibility certificate.
    """

    status: str
    failure_reason: str | None
    scenario_name: str
    anchor_tap_vector: tuple[int, ...]
    dropped_device_index: int
    fixed_device_indices: tuple[int, ...]
    required_completion_count: int
    attempted_completion_count: int
    certified_infeasible_completion_count: int
    wall_seconds: float
    completion_certificates: tuple[MatpowerFixedTapRootCertificate, ...]
    cut: MatpowerMasterFeasibilityCut | None = None


def solve_matpower_hamming_one_root_conflict_cut(
    study: MatpowerPSTCase,
    anchor_tap_vector: Sequence[int],
    *,
    scenario_name: str,
    dropped_device_index: int,
    completion_wall_seconds: float,
    total_wall_seconds: float | None = None,
    stop_on_first_noncertificate: bool = True,
    allow_certified_subset: bool = False,
    minimum_certified_completion_count: int = 2,
    target_certified_completion_count: int | None = None,
    anchor_first: bool = False,
    certificate_solver: Callable[..., MatpowerFixedTapRootCertificate] = (
        solve_matpower_fixed_tap_root_certificate
    ),
    certificate_solver_kwargs: Mapping[str, object] | None = None,
) -> MatpowerHammingOneRootConflictAttempt:
    """Prove and build a Hamming-1 discrete conflict cut.

    If a set ``J`` of values from one selector block is certified
    root-infeasible while the remaining device taps stay fixed, the exact
    one-hot master can impose

    ``sum(y[i, anchor_i] for i != dropped) + sum(y[dropped,j] for j in J)
    <= n_devices - 1``.

    This excludes exactly the certified completions. By default the legacy
    all-completions gate is retained. ``allow_certified_subset`` permits a
    strictly stronger-than-no-good subset conflict only when the anchor itself
    is certified and at least ``minimum_certified_completion_count`` values are
    certified. The construction never uses AC solutions, objectives, an
    incumbent tap, or a Cartesian-grid optimum.
    """

    anchor = study.validate_tap_vector(anchor_tap_vector)
    layout = study.selector_layout
    layout.block_slice(dropped_device_index)
    per_completion_limit = _positive_wall_limit(
        completion_wall_seconds,
        "completion wall limit",
    )
    total_limit = (
        None
        if total_wall_seconds is None
        else _positive_wall_limit(total_wall_seconds, "total wall limit")
    )
    kwargs = dict(certificate_solver_kwargs or {})
    if "max_wall_seconds" in kwargs:
        raise ValueError(
            "certificate solver max_wall_seconds is controlled by the conflict audit"
        )
    if (
        isinstance(minimum_certified_completion_count, bool)
        or not isinstance(minimum_certified_completion_count, int)
        or minimum_certified_completion_count < 1
    ):
        raise ValueError("minimum certified completion count must be positive")

    completion_domain = layout.tap_values_by_device[dropped_device_index]
    target_count = (
        None
        if target_certified_completion_count is None
        else _positive_completion_count(
            target_certified_completion_count,
            "target certified completion count",
        )
    )
    if target_count is not None:
        if not allow_certified_subset:
            raise ValueError(
                "target certified completion count requires certified-subset mode"
            )
        if target_count < minimum_certified_completion_count:
            raise ValueError(
                "target certified completion count cannot be below the minimum"
            )
        if target_count > len(completion_domain):
            raise ValueError(
                "target certified completion count exceeds the dropped selector block"
            )
    completion_values = (
        (anchor[dropped_device_index],)
        + tuple(
            value
            for value in completion_domain
            if value != anchor[dropped_device_index]
        )
        if anchor_first
        else completion_domain
    )
    fixed_devices = tuple(
        index
        for index in range(len(layout.block_sizes))
        if index != dropped_device_index
    )
    started = time.perf_counter()
    deadline = started + total_limit if total_limit is not None else None
    certificates: list[MatpowerFixedTapRootCertificate] = []
    failure_reason = None

    for completion_value in completion_values:
        remaining = (
            None if deadline is None else deadline - time.perf_counter()
        )
        if remaining is not None and remaining <= 0.0:
            failure_reason = "total_wall_time_limit"
            break
        completion = list(anchor)
        completion[dropped_device_index] = completion_value
        certificate = certificate_solver(
            study,
            tuple(completion),
            max_wall_seconds=(
                per_completion_limit
                if remaining is None
                else min(per_completion_limit, remaining)
            ),
            **kwargs,
        )
        certificates.append(certificate)
        if tuple(certificate.tap_vector) != tuple(completion):
            failure_reason = "certificate_tap_mismatch"
        elif certificate.status != "CERTIFIED_INFEASIBLE":
            failure_reason = {
                "RELAXATION_FEASIBLE": "completion_relaxation_feasible",
                "TIME_LIMIT": "completion_time_limit",
            }.get(certificate.status, "completion_unproven")
        if failure_reason is not None and stop_on_first_noncertificate:
            break
        valid_so_far = tuple(
            candidate
            for candidate in certificates
            if candidate.status == "CERTIFIED_INFEASIBLE"
            and tuple(candidate.tap_vector)[dropped_device_index]
            in completion_domain
            and all(
                tuple(candidate.tap_vector)[device_index]
                == anchor[device_index]
                for device_index in fixed_devices
            )
        )
        if (
            target_count is not None
            and any(
                tuple(candidate.tap_vector)[dropped_device_index]
                == anchor[dropped_device_index]
                for candidate in valid_so_far
            )
            and len(valid_so_far) >= target_count
        ):
            failure_reason = None
            break

    valid_certificates = tuple(
        certificate
        for certificate in certificates
        if certificate.status == "CERTIFIED_INFEASIBLE"
        and tuple(certificate.tap_vector)[dropped_device_index]
        in completion_domain
        and all(
            tuple(certificate.tap_vector)[device_index]
            == anchor[device_index]
            for device_index in fixed_devices
        )
    )
    certified_values = tuple(
        tuple(certificate.tap_vector)[dropped_device_index]
        for certificate in valid_certificates
    )
    certified_count = len(certified_values)
    complete = len(certificates) == len(completion_domain)
    anchor_certified = anchor[dropped_device_index] in certified_values
    accepted = (
        anchor_certified
        and (
            certified_count >= minimum_certified_completion_count
            if allow_certified_subset
            else complete and certified_count == len(completion_values)
        )
    )
    cut = (
        _build_hamming_one_cut(
            study,
            anchor,
            scenario_name,
            dropped_device_index,
            certified_values,
        )
        if accepted
        else None
    )
    if accepted:
        status = "PASS"
        failure_reason = None
    elif allow_certified_subset and not anchor_certified:
        status = "REJECTED"
        failure_reason = "anchor_not_certified_infeasible"
    elif failure_reason == "total_wall_time_limit":
        status = "TIME_LIMIT"
    else:
        status = "REJECTED"
        if failure_reason is None:
            failure_reason = (
                "anchor_not_certified_infeasible"
                if not anchor_certified
                else "insufficient_certified_completion_count"
                if allow_certified_subset
                else "incomplete_infeasibility_certificate_family"
            )
    return MatpowerHammingOneRootConflictAttempt(
        status=status,
        failure_reason=failure_reason,
        scenario_name=str(scenario_name),
        anchor_tap_vector=anchor,
        dropped_device_index=dropped_device_index,
        fixed_device_indices=fixed_devices,
        required_completion_count=len(completion_domain),
        attempted_completion_count=len(certificates),
        certified_infeasible_completion_count=certified_count,
        wall_seconds=time.perf_counter() - started,
        completion_certificates=tuple(certificates),
        cut=cut,
    )


def _build_hamming_one_cut(
    study: MatpowerPSTCase,
    anchor: tuple[int, ...],
    scenario_name: str,
    dropped_device_index: int,
    certified_completion_values: Sequence[int],
) -> MatpowerMasterFeasibilityCut:
    layout = study.selector_layout
    support_devices = tuple(
        index
        for index in range(len(layout.block_sizes))
        if index != dropped_device_index
    )
    coefficients = [0.0] * layout.width
    selected_indices = layout.selected_indices(anchor)
    for device_index in support_devices:
        coefficients[selected_indices[device_index]] = 1.0
    dropped_block = layout.block_slice(dropped_device_index)
    for tap in certified_completion_values:
        local_index = layout.local_index(dropped_device_index, int(tap))
        coefficients[dropped_block.start + local_index] = 1.0
    constant = -float(len(support_devices))
    excluded_count = len(tuple(certified_completion_values))
    return MatpowerMasterFeasibilityCut(
        coefficients=tuple(coefficients),
        constant=constant,
        source="luo_hamming_one_root_conflict_cut",
        selected_tap_vector=anchor,
        scenario_name=str(scenario_name),
        primal_slack=1.0,
        dual_objective=1.0,
        dual_objective_gap=0.0,
        dual_relative_gap=0.0,
        anchor_margin=1.0,
        numerical_profile="enumerated_fixed_tap_root_infeasibility",
        certificate_kind="enumerated_discrete_root_infeasibility",
        certified_completion_count=excluded_count,
        excluded_pure_selector_count=excluded_count,
        support_literal_count=len(support_devices) + excluded_count,
    )


def _positive_wall_limit(value: float, label: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0.0
    ):
        raise ValueError(f"{label} must be finite and positive")
    return float(value)


def _positive_completion_count(value: int, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a positive integer")
    return value
