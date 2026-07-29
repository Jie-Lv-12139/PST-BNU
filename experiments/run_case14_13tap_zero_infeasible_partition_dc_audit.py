#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import itertools
import json
import math
import time
from collections import Counter
from pathlib import Path

from case14_dc_congestion_support import (
    solve_dc_opf,
    total_preserving_transfer,
)
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    case14_cycle_branches,
    load_case14_network,
)


DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_partition_dc_audit_v1.json"
)
TRANSFER_SHARES = tuple(index / 10.0 for index in range(1, 8))
MAXIMUM_POSITIVE_LOAD_MULTIPLIER_RATIO = 6.0
MINIMUM_FAR_TAP_STEPS = 4
RETAINED_CANDIDATE_LIMIT = 128


def _sha256_payload(payload: object) -> str:
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _positive_load_ratio(case, factors: tuple[float, ...]) -> float:
    positive = tuple(
        float(factors[index])
        for index, bus in enumerate(case.buses)
        if bus.pd_mw > 0.0
    )
    return max(positive) / min(positive)


def _total_active_demand(case, factors: tuple[float, ...]) -> float:
    return sum(
        bus.pd_mw * factors[index]
        for index, bus in enumerate(case.buses)
    )


def _rounded_top_four_placement(
    shifts: tuple[tuple[int, float], ...],
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    shift_by_branch = {
        int(branch): float(value)
        for branch, value in shifts
    }
    ranked = sorted(
        shift_by_branch,
        key=lambda branch: (-abs(shift_by_branch[branch]), branch),
    )
    selected = tuple(sorted(ranked[:4]))
    taps = tuple(
        max(-6, min(6, int(round(shift_by_branch[branch] / 2.5))))
        for branch in selected
    )
    return selected, taps


def _fixed_phase_bounds(
    branches: tuple[int, ...],
    taps: tuple[int, ...],
) -> dict[int, tuple[float, float]]:
    return {
        branch: (2.5 * tap, 2.5 * tap)
        for branch, tap in zip(branches, taps)
    }


def _inward(taps: tuple[int, ...], fraction: float) -> tuple[int, ...]:
    return tuple(int(round(fraction * value)) for value in taps)


def _candidate_key(row: dict[str, object]) -> tuple[object, ...]:
    inward_feasible_count = sum(
        status == "OPTIMAL"
        for status in row["inward_dc_statuses"].values()
    )
    return (
        float(row["positive_load_multiplier_ratio"]),
        inward_feasible_count,
        -float(row["fixed_far_dc_maximum_loading_ratio"]),
        tuple(row["recipient_buses"]),
        float(row["transfer_share"]),
        tuple(row["pst_branch_indices"]),
        tuple(row["far_tap_vector"]),
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Deterministic case14 partition audit for zero-infeasible "
            "four-PST DC restoration candidates."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite DC audit: {output}")

    case = load_case14_network()
    positive_bus_ids = tuple(
        bus.bus_id for bus in case.buses if bus.pd_mw > 0.0
    )
    base_active_demand = sum(bus.pd_mw for bus in case.buses)
    cycle_branches = tuple(case14_cycle_branches())
    all_cycle_bounds = {
        branch: (-15.0, 15.0) for branch in cycle_branches
    }

    started = time.perf_counter()
    profile_count = 0
    ratio_filtered_count = 0
    zero_dc_infeasible_count = 0
    all_cycle_dc_restored_count = 0
    rounded_four_pst_dc_restored_count = 0
    raw_candidates: list[dict[str, object]] = []

    for recipient_count in range(1, len(positive_bus_ids)):
        for recipients in itertools.combinations(
            positive_bus_ids,
            recipient_count,
        ):
            for transfer_share in TRANSFER_SHARES:
                profile_count += 1
                factors = tuple(
                    float(value)
                    for value in total_preserving_transfer(
                        case,
                        recipient_buses=recipients,
                        transfer_share=transfer_share,
                    )
                )
                ratio = _positive_load_ratio(case, factors)
                if ratio > MAXIMUM_POSITIVE_LOAD_MULTIPLIER_RATIO:
                    ratio_filtered_count += 1
                    continue
                total_residual = abs(
                    _total_active_demand(case, factors) - base_active_demand
                )
                if total_residual > 1e-8:
                    raise ValueError("active-demand preservation drifted")

                zero = solve_dc_opf(case, factors)
                if zero.status != "INFEASIBLE":
                    continue
                zero_dc_infeasible_count += 1

                continuous = solve_dc_opf(
                    case,
                    factors,
                    phase_bounds_deg=all_cycle_bounds,
                )
                if continuous.status != "OPTIMAL":
                    continue
                all_cycle_dc_restored_count += 1
                branches, far_taps = _rounded_top_four_placement(
                    continuous.pst_shift_deg
                )
                if (
                    len(branches) != 4
                    or len(frozenset(branches)) != 4
                    or max(map(abs, far_taps)) < MINIMUM_FAR_TAP_STEPS
                ):
                    continue

                fixed = solve_dc_opf(
                    case,
                    factors,
                    phase_bounds_deg=_fixed_phase_bounds(
                        branches,
                        far_taps,
                    ),
                )
                if fixed.status != "OPTIMAL":
                    continue
                rounded_four_pst_dc_restored_count += 1

                inward_statuses: dict[str, str] = {}
                inward_objectives: dict[str, float | None] = {}
                for label, fraction in (("half", 0.5), ("three_quarters", 0.75)):
                    inward_taps = _inward(far_taps, fraction)
                    inward = solve_dc_opf(
                        case,
                        factors,
                        phase_bounds_deg=_fixed_phase_bounds(
                            branches,
                            inward_taps,
                        ),
                    )
                    inward_statuses[label] = inward.status
                    inward_objectives[label] = inward.objective

                profile_payload = {
                    "recipient_buses": recipients,
                    "transfer_share": transfer_share,
                    "active_load_multipliers": factors,
                }
                raw_candidates.append({
                    "profile_sha256": _sha256_payload(profile_payload),
                    "recipient_buses": list(recipients),
                    "transfer_share": transfer_share,
                    "active_load_multipliers": list(factors),
                    "positive_load_multiplier_ratio": ratio,
                    "total_active_demand_mw": base_active_demand,
                    "total_active_demand_residual_mw": total_residual,
                    "pst_branch_indices": list(branches),
                    "far_tap_vector": list(far_taps),
                    "continuous_cycle_shift_degrees": [
                        [int(branch), float(value)]
                        for branch, value in continuous.pst_shift_deg
                    ],
                    "fixed_far_dc_objective": fixed.objective,
                    "fixed_far_dc_maximum_loading_ratio": (
                        fixed.maximum_loading_ratio
                    ),
                    "inward_dc_statuses": inward_statuses,
                    "inward_dc_objectives": inward_objectives,
                })

    retained = sorted(raw_candidates, key=_candidate_key)[
        :RETAINED_CANDIDATE_LIMIT
    ]
    placement_counts = Counter(
        tuple(row["pst_branch_indices"]) for row in raw_candidates
    )
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_partition_dc_audit_v1"
        ),
        "status": "TRAINING_DC_ONLY_NOT_AC_NOT_CLOSURE",
        "scientific_question": (
            "Can an exhaustive two-level partition of the unchanged case14 "
            "active demand create zero-tap thermal infeasibility that a "
            "rounded four-PST far setting restores at unchanged total MW?"
        ),
        "network": {
            "name": case.name,
            "source_path": case.source_path,
            "source_sha256": case.source_sha256,
            "base_active_demand_mw": base_active_demand,
        },
        "design": {
            "positive_load_bus_ids": list(positive_bus_ids),
            "recipient_subsets": "all nonempty proper subsets",
            "transfer_shares": list(TRANSFER_SHARES),
            "common_active_load_scale": 1.0,
            "reactive_load_used": False,
            "maximum_positive_load_multiplier_ratio": (
                MAXIMUM_POSITIVE_LOAD_MULTIPLIER_RATIO
            ),
            "placement_rule": (
                "solve one continuous DC model with phase shifts on every "
                "eligible cycle branch, retain the four largest absolute "
                "shifts, round them to the immutable 2.5-degree grid, and "
                "re-solve with only those four PSTs"
            ),
            "eligible_cycle_branches": list(cycle_branches),
            "tap_positions_per_pst": 13,
            "tap_step_degrees": 2.5,
            "tap_range_degrees": [-15.0, 15.0],
            "direct_tap_cost": 0.0,
            "cartesian_size_metadata_only": 28561,
            "cartesian_domain_expanded": False,
        },
        "counts": {
            "profile_count": profile_count,
            "ratio_filtered_count": ratio_filtered_count,
            "zero_dc_infeasible_count": zero_dc_infeasible_count,
            "all_cycle_dc_restored_count": all_cycle_dc_restored_count,
            "rounded_four_pst_dc_restored_count": (
                rounded_four_pst_dc_restored_count
            ),
            "unique_rounded_placement_count": len(placement_counts),
            "retained_candidate_count": len(retained),
        },
        "placement_counts": [
            {
                "pst_branch_indices": list(placement),
                "candidate_count": count,
            }
            for placement, count in placement_counts.most_common()
        ],
        "retained_candidates": retained,
        "next_gate": (
            "If at least one rounded candidate exists, separately "
            "preregister original-AC zero/far screening with independent "
            "reactive elasticity; no DC tap, objective, state, or bound may "
            "enter a future Luo master."
        ),
        "information_firewall": {
            "training_only": True,
            "original_ac_called": False,
            "formal_scenario_created": False,
            "master_may_run": False,
            "cartesian_tap_domain_expanded": False,
        },
        "wall_seconds": time.perf_counter() - started,
    }
    if not math.isfinite(result["wall_seconds"]):
        raise ValueError("invalid DC audit wall time")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "counts": result["counts"],
        "top_candidate": retained[0] if retained else None,
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if retained else 2


if __name__ == "__main__":
    raise SystemExit(main())
