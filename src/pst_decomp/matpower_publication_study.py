from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .matpower_acopf import MatpowerACOPFResult, solve_fixed_tap_acopf
from .matpower_case import MatpowerCase, load_pglib_case
from .matpower_network import MatpowerPSTCase, PSTDevice, cycle_branch_indices


STRICT_OPTIMAL_PLACEMENT = "strict_optimal"
FEASIBLE_INCUMBENT_PILOT_PLACEMENT = "feasible_incumbent_pilot"
PLACEMENT_BASELINE_POLICIES = (
    STRICT_OPTIMAL_PLACEMENT,
    FEASIBLE_INCUMBENT_PILOT_PLACEMENT,
)
_PILOT_INCUMBENT_STATUSES = frozenset({
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
})
_PHYSICAL_AUDIT_TOLERANCE_TEXT = "1e-6"
_PHYSICAL_AUDIT_TOLERANCE = float(_PHYSICAL_AUDIT_TOLERANCE_TEXT)


@dataclass(frozen=True)
class PSTPlacementScore:
    branch_index: int
    from_bus: int
    to_bus: int
    rate_a_mva: float
    from_end_mva: float
    to_end_mva: float
    loading_ratio: float


@dataclass(frozen=True)
class PSTPlacementEvidence:
    rule: str
    information_scope: str
    eligible_branch_indices: tuple[int, ...]
    selected_branch_indices: tuple[int, ...]
    scores: tuple[PSTPlacementScore, ...]


@dataclass(frozen=True)
class MatpowerPublicationStudy:
    study: MatpowerPSTCase
    placement: PSTPlacementEvidence
    baseline_ac: MatpowerACOPFResult


def build_publication_study(
    case_path: str | Path,
    *,
    pst_count: int,
    tap_values: Sequence[int],
    step_deg: float = 1.0,
    baseline_time_limit_seconds: float = 300.0,
    placement_baseline_policy: str = STRICT_OPTIMAL_PLACEMENT,
) -> MatpowerPublicationStudy:
    if not isinstance(pst_count, int) or isinstance(pst_count, bool) or pst_count <= 0:
        raise ValueError("PST count must be a positive integer")
    taps = _normalise_tap_values(tap_values)
    policy = _normalise_placement_baseline_policy(placement_baseline_policy)
    placement_time_limit = _normalise_placement_time_limit(
        baseline_time_limit_seconds
    )
    network = load_pglib_case(case_path)
    eligible = eligible_pst_branch_indices(network)
    if pst_count > len(eligible):
        raise ValueError("PST count exceeds eligible cycle branches")
    baseline = _solve_zero_tap_baseline(
        network,
        eligible[0],
        taps,
        step_deg,
        placement_time_limit,
        policy,
    )
    scores = _rank_loading_scores(network, eligible, baseline)
    selected = tuple(score.branch_index for score in scores[:pst_count])
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(PSTDevice(index, taps, step_deg) for index in selected),
    )
    placement_rule, information_scope = _placement_metadata(
        policy,
        baseline,
        placement_time_limit,
    )
    return MatpowerPublicationStudy(
        study=study,
        placement=PSTPlacementEvidence(
            rule=placement_rule,
            information_scope=information_scope,
            eligible_branch_indices=eligible,
            selected_branch_indices=selected,
            scores=scores,
        ),
        baseline_ac=baseline,
    )


def _normalise_placement_baseline_policy(value: str) -> str:
    policy = str(value)
    if policy not in PLACEMENT_BASELINE_POLICIES:
        raise ValueError(
            "placement baseline policy must be strict_optimal or "
            "feasible_incumbent_pilot"
        )
    return policy


def _placement_metadata(
    policy: str,
    baseline: MatpowerACOPFResult,
    configured_time_limit_seconds: float,
) -> tuple[str, str]:
    if policy == STRICT_OPTIMAL_PLACEMENT:
        return "zero_tap_ac_loading", "zero_tap_ac_only"
    return (
        "zero_tap_ac_loading_feasible_incumbent_pilot",
        ";".join((
            "placement_baseline_policy=feasible_incumbent_pilot",
            "zero_tap_ac_feasible_incumbent_not_global_truth",
            f"baseline_status={baseline.status}",
            f"baseline_relative_gap={baseline.relative_gap!r}",
            f"baseline_runtime_seconds={baseline.runtime_seconds!r}",
            "configured_placement_time_limit_seconds="
            f"{configured_time_limit_seconds!r}",
            "physical_audit=PASS",
            "max_power_balance_residual_mva="
            f"{baseline.max_power_balance_residual_mva!r}",
            f"max_limit_violation={baseline.max_limit_violation!r}",
            f"physical_audit_tolerance={_PHYSICAL_AUDIT_TOLERANCE_TEXT}",
        )),
    )


def _normalise_placement_time_limit(value: float) -> float:
    if isinstance(value, bool):
        raise ValueError("placement time limit must be finite and positive")
    try:
        time_limit = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "placement time limit must be finite and positive"
        ) from exc
    if not math.isfinite(time_limit) or time_limit <= 0.0:
        raise ValueError("placement time limit must be finite and positive")
    return time_limit


def _normalise_tap_values(tap_values: Sequence[int]) -> tuple[int, ...]:
    taps = tuple(int(value) for value in tap_values)
    if (
        not taps
        or 0 not in taps
        or tuple(sorted(taps)) != taps
        or len(frozenset(taps)) != len(taps)
        or frozenset(taps) != frozenset(-tap for tap in taps)
    ):
        raise ValueError("tap domain must be ordered, unique, symmetric, and include zero")
    return taps


def eligible_pst_branch_indices(network: MatpowerCase) -> tuple[int, ...]:
    cycle_indices = frozenset(cycle_branch_indices(network))
    eligible = tuple(
        index
        for index, branch in enumerate(network.branches)
        if index in cycle_indices
        and branch.status > 0
        and branch.rate_a_mva > 0.0
        and abs(branch.effective_ratio - 1.0) <= 1e-12
        and abs(branch.angle_deg) <= 1e-12
    )
    if not eligible:
        raise ValueError("no rated nontransformer cycle branch is eligible for PST placement")
    return eligible


def _solve_zero_tap_baseline(
    network: MatpowerCase,
    provisional_branch_index: int,
    tap_values: tuple[int, ...],
    step_deg: float,
    time_limit_seconds: float,
    placement_baseline_policy: str,
) -> MatpowerACOPFResult:
    provisional = MatpowerPSTCase(
        network=network,
        pst_devices=(PSTDevice(provisional_branch_index, tap_values, step_deg),),
    )
    baseline = solve_fixed_tap_acopf(
        provisional,
        (0,),
        time_limit_seconds=time_limit_seconds,
    )
    if placement_baseline_policy == STRICT_OPTIMAL_PLACEMENT:
        if baseline.status != "OPTIMAL":
            raise ValueError(
                f"zero-tap AC placement solve did not close: {baseline.status}"
            )
    elif baseline.status not in _PILOT_INCUMBENT_STATUSES:
        raise ValueError(
            "zero-tap AC pilot placement solve has no physically auditable "
            f"incumbent: {baseline.status}"
        )
    evidence_values = (
        baseline.max_power_balance_residual_mva,
        baseline.max_limit_violation,
        baseline.relative_gap,
        baseline.runtime_seconds,
    )
    if any(not math.isfinite(value) for value in evidence_values):
        raise ValueError("zero-tap AC placement evidence must be finite")
    if baseline.relative_gap < 0.0 or baseline.runtime_seconds < 0.0:
        raise ValueError("zero-tap AC placement gap and runtime must be nonnegative")
    if (
        baseline.max_power_balance_residual_mva < 0.0
        or baseline.max_limit_violation < 0.0
        or baseline.max_power_balance_residual_mva > _PHYSICAL_AUDIT_TOLERANCE
        or baseline.max_limit_violation > _PHYSICAL_AUDIT_TOLERANCE
    ):
        raise ValueError("zero-tap AC placement solve failed its physical audit")
    return baseline


def _rank_loading_scores(
    network: MatpowerCase,
    eligible: tuple[int, ...],
    baseline: MatpowerACOPFResult,
) -> tuple[PSTPlacementScore, ...]:
    scores = tuple(
        PSTPlacementScore(
            branch_index=index,
            from_bus=network.branches[index].from_bus,
            to_bus=network.branches[index].to_bus,
            rate_a_mva=network.branches[index].rate_a_mva,
            from_end_mva=baseline.branch_from_mva[index],
            to_end_mva=baseline.branch_to_mva[index],
            loading_ratio=max(
                baseline.branch_from_mva[index],
                baseline.branch_to_mva[index],
            )
            / network.branches[index].rate_a_mva,
        )
        for index in eligible
    )
    return tuple(sorted(scores, key=lambda score: (-score.loading_ratio, score.branch_index)))
