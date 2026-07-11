from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .matpower_acopf import MatpowerACOPFResult, solve_fixed_tap_acopf
from .matpower_case import MatpowerCase, load_pglib_case
from .matpower_network import MatpowerPSTCase, PSTDevice, cycle_branch_indices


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
) -> MatpowerPublicationStudy:
    if not isinstance(pst_count, int) or isinstance(pst_count, bool) or pst_count <= 0:
        raise ValueError("PST count must be a positive integer")
    taps = _normalise_tap_values(tap_values)
    network = load_pglib_case(case_path)
    eligible = _eligible_branch_indices(network)
    if pst_count > len(eligible):
        raise ValueError("PST count exceeds eligible cycle branches")
    baseline = _solve_zero_tap_baseline(
        network,
        eligible[0],
        taps,
        step_deg,
        baseline_time_limit_seconds,
    )
    scores = _rank_loading_scores(network, eligible, baseline)
    selected = tuple(score.branch_index for score in scores[:pst_count])
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(PSTDevice(index, taps, step_deg) for index in selected),
    )
    return MatpowerPublicationStudy(
        study=study,
        placement=PSTPlacementEvidence(
            rule="zero_tap_ac_loading",
            information_scope="zero_tap_ac_only",
            eligible_branch_indices=eligible,
            selected_branch_indices=selected,
            scores=scores,
        ),
        baseline_ac=baseline,
    )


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


def _eligible_branch_indices(network: MatpowerCase) -> tuple[int, ...]:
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
    if baseline.status != "OPTIMAL":
        raise ValueError(f"zero-tap AC placement solve did not close: {baseline.status}")
    if baseline.max_power_balance_residual_mva > 1e-6 or baseline.max_limit_violation > 1e-6:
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
