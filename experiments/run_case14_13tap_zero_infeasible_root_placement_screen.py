#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from experiments.case14_ac_sensitivity_support import parallel_ac_diagnostics
from experiments.run_case14_13tap_zero_infeasible_root_compatibility_atlas_v2 import (
    _production_rank_root_master_taps,
)
from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    ZERO,
    _exact_infeasible,
    _maximum_loading,
    _physical,
    _root_record,
)
from pst_decomp.case14_congestion_protocol import ROOT, build_case14_study
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_root_placement_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_root_placement_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _strict_root(
    record: dict[str, object],
    gate: dict[str, object],
) -> bool:
    return (
        record.get("status") == "PASS"
        and record.get("anchor_count") == gate["expected_anchor_count"]
        and record.get("cut_count") == gate["expected_cut_count"]
        and record.get("selector_width") == gate["expected_selector_width"]
        and record.get("selector_block_sizes")
        == gate["expected_selector_block_sizes"]
        and float(record["max_dual_objective_gap"])
        <= float(gate["maximum_dual_objective_gap"])
    )


def _finite_lower_bound(row: dict[str, object]) -> float | None:
    value = row.get("lower_bound")
    if value is None:
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def _relative_advantage(
    comparator_objective: float | None,
    candidate_objective: float | None,
) -> float | None:
    if (
        comparator_objective is None
        or candidate_objective is None
        or comparator_objective <= 0.0
    ):
        return None
    return (
        float(comparator_objective) - float(candidate_objective)
    ) / float(comparator_objective)


def _evaluate_placement(
    registration: dict[str, object],
    factors: tuple[float, ...],
    candidate: dict[str, object],
    workers: int,
) -> dict[str, object]:
    branches = tuple(int(value) for value in candidate["pst_branch_indices"])
    sentinel = tuple(int(value) for value in candidate["far_tap_vector"])
    study = apply_bus_load_multipliers(
        build_case14_study(branches),
        factors,
    )
    floor, root_record = _root_record(study, registration)
    root_gate = registration["root_order_stage"]
    strict_root = floor is not None and _strict_root(root_record, root_gate)
    if not strict_root:
        return {
            "pst_branch_indices": list(branches),
            "registered_far_tap": list(sentinel),
            "root": root_record,
            "strict_root_pass": False,
            "root_ranked_taps": [],
            "ac_rows": [],
            "checks": {
                "strict_root": False,
            },
            "placement_pass": False,
        }

    ranked_taps = _production_rank_root_master_taps(
        study,
        floor,
        int(root_gate["ranked_tap_count"]),
    )
    taps = tuple(dict.fromkeys((ZERO, sentinel, *ranked_taps)))
    solver = registration["original_ac_stage"]
    tasks = tuple(
        (
            "case14_zero_infeasible_root_placement_training",
            factors,
            branches,
            tap,
            float(solver["time_limit_seconds"]),
            float(solver["relative_gap_tolerance"]),
        )
        for tap in taps
    )
    ac_rows = parallel_ac_diagnostics(
        tasks,
        min(int(workers), int(solver["workers"])),
    )
    by_tap = {
        tuple(int(value) for value in row["tap_vector"]): row
        for row in ac_rows
    }
    gap_tolerance = float(solver["relative_gap_tolerance"])
    physical_ranked = tuple(
        tap
        for tap in ranked_taps
        if _physical(by_tap[tap], gap_tolerance)
    )
    physical_ranked_near = tuple(
        tap
        for tap in physical_ranked
        if max(abs(value) for value in tap)
        < int(registration["decision_gate"]["far_tap_minimum_index"])
    )
    physical_ranked_far = tuple(
        tap
        for tap in physical_ranked
        if max(abs(value) for value in tap)
        >= int(registration["decision_gate"]["far_tap_minimum_index"])
    )
    first_physical_rank = next(
        (
            index + 1
            for index, tap in enumerate(ranked_taps)
            if tap in physical_ranked
        ),
        None,
    )
    first_physical_far_rank = next(
        (
            index + 1
            for index, tap in enumerate(ranked_taps)
            if tap in physical_ranked_far
        ),
        None,
    )
    best_near = (
        min(
            physical_ranked_near,
            key=lambda tap: float(by_tap[tap]["objective"]),
        )
        if physical_ranked_near
        else None
    )
    best_far = (
        min(
            physical_ranked_far,
            key=lambda tap: float(by_tap[tap]["objective"]),
        )
        if physical_ranked_far
        else None
    )
    best_near_objective = (
        None if best_near is None else float(by_tap[best_near]["objective"])
    )
    best_far_objective = (
        None if best_far is None else float(by_tap[best_far]["objective"])
    )
    near_advantage = _relative_advantage(
        best_near_objective,
        best_far_objective,
    )
    near_lower_bounds = tuple(
        _finite_lower_bound(by_tap[tap])
        for tap in physical_ranked_near
    )
    conservative_near_margin = (
        min(float(value) for value in near_lower_bounds)
        - float(best_far_objective)
        if (
            physical_ranked_near
            and best_far_objective is not None
            and all(value is not None for value in near_lower_bounds)
        )
        else None
    )

    zero_row = by_tap[ZERO]
    zero_feasible = _physical(zero_row, gap_tolerance)
    zero_exact_infeasible = _exact_infeasible(zero_row)
    zero_advantage = _relative_advantage(
        (
            float(zero_row["objective"])
            if zero_feasible
            else None
        ),
        best_far_objective,
    )
    zero_lower_bound = _finite_lower_bound(zero_row)
    conservative_zero_margin = (
        float(zero_lower_bound) - float(best_far_objective)
        if zero_lower_bound is not None and best_far_objective is not None
        else None
    )
    decision = registration["decision_gate"]
    zero_feasible_value_mode = (
        zero_feasible
        and zero_advantage is not None
        and zero_advantage >= float(decision["minimum_far_over_zero_advantage"])
        and conservative_zero_margin is not None
        and conservative_zero_margin > 0.0
    )
    zero_infeasible_restoration_mode = (
        zero_exact_infeasible
        and best_near is not None
        and near_advantage is not None
        and near_advantage >= float(decision["minimum_far_over_near_advantage"])
        and conservative_near_margin is not None
        and conservative_near_margin > 0.0
    )
    claim_mode = (
        "ZERO_FEASIBLE_VALUE"
        if zero_feasible_value_mode
        else (
            "ZERO_INFEASIBLE_RESTORATION_AND_FEASIBLE_TAP_VALUE"
            if zero_infeasible_restoration_mode
            else "NONE"
        )
    )
    sentinel_physical = _physical(by_tap[sentinel], gap_tolerance)
    best_far_loading = (
        _maximum_loading(study.network, by_tap[best_far])
        if best_far is not None
        else None
    )
    worker_failures = sum(
        row["worker_error"] is not None for row in ac_rows
    )
    checks = {
        "strict_root": True,
        "zero_resolved_as_feasible_or_exact_infeasible": (
            zero_feasible or zero_exact_infeasible
        ),
        "registered_far_tap_physical": sentinel_physical,
        "first_physical_rank_within_limit": (
            first_physical_rank is not None
            and first_physical_rank
            <= int(decision["maximum_first_physical_rank"])
        ),
        "first_physical_far_rank_within_limit": (
            first_physical_far_rank is not None
            and first_physical_far_rank
            <= int(decision["maximum_first_physical_far_rank"])
        ),
        "physical_ranked_breadth": (
            len(physical_ranked)
            >= int(decision["minimum_physical_ranked_taps"])
        ),
        "physical_ranked_far_exists": bool(physical_ranked_far),
        "physical_ranked_near_comparator_exists": best_near is not None,
        "admissible_physical_claim_mode": claim_mode != "NONE",
        "far_loading_material": (
            best_far_loading is not None
            and best_far_loading
            >= float(decision["minimum_far_loading_ratio"])
        ),
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": registration["pst"]["direct_tap_cost"] == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    return {
        "pst_branch_indices": list(branches),
        "registered_far_tap": list(sentinel),
        "root": root_record,
        "strict_root_pass": True,
        "root_ranked_taps": [list(tap) for tap in ranked_taps],
        "ac_rows": list(ac_rows),
        "physical_root_ranked_taps": [
            list(tap) for tap in physical_ranked
        ],
        "physical_root_ranked_near_taps": [
            list(tap) for tap in physical_ranked_near
        ],
        "physical_root_ranked_far_taps": [
            list(tap) for tap in physical_ranked_far
        ],
        "first_physical_rank": first_physical_rank,
        "first_physical_far_rank": first_physical_far_rank,
        "best_near_tap": None if best_near is None else list(best_near),
        "best_far_tap": None if best_far is None else list(best_far),
        "registered_far_tap_physical": sentinel_physical,
        "zero_status": (
            "PHYSICAL"
            if zero_feasible
            else ("EXACT_INFEASIBLE" if zero_exact_infeasible else "UNRESOLVED")
        ),
        "claim_mode": claim_mode,
        "far_over_zero_observed_advantage": zero_advantage,
        "far_over_near_observed_advantage": near_advantage,
        "conservative_zero_lower_minus_far_upper": conservative_zero_margin,
        "conservative_near_lower_minus_far_upper": conservative_near_margin,
        "best_far_maximum_loading_ratio": best_far_loading,
        "worker_failure_count": worker_failures,
        "checks": checks,
        "placement_pass": all(checks.values()),
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Screen two AC-positive case14 cycle placements for overlap "
            "between the production order-one root ordering and the physical "
            "far-tap feasible island."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite root-placement screen: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_SCREEN":
        raise ValueError("case14 root-placement registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(
                f"registered root-placement source drifted: {source['path']}"
            )

    source_spec = registration["training_source"]
    source = json.loads(
        (ROOT / source_spec["path"]).read_text(encoding="utf-8")
    )
    if (
        source["status"] != "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
        or source["screen_result"] != "POSITIVE_ALTERNATIVE_PLACEMENT"
        or source["training_profile"]["factor_sha256"]
        != source_spec["factor_sha256"]
        or source["zero_ac"]["solver_status"] != "INFEASIBLE"
        or source["zero_ac"]["objective"] is not None
    ):
        raise ValueError("case14 root-placement training source drifted")
    factors = tuple(
        float(value)
        for value in source["training_profile"]["bus_load_multipliers"]
    )
    candidates = tuple(registration["placement_candidates"])
    started = time.perf_counter()
    records = tuple(
        _evaluate_placement(
            registration,
            factors,
            candidate,
            int(args.workers),
        )
        for candidate in candidates
    )
    eligible = tuple(row for row in records if row["placement_pass"])
    selected = (
        max(
            eligible,
            key=lambda row: (
                float(
                    row["conservative_near_lower_minus_far_upper"]
                    if row["conservative_near_lower_minus_far_upper"]
                    is not None
                    else -math.inf
                ),
                -int(row["first_physical_far_rank"]),
                len(row["physical_root_ranked_taps"]),
                tuple(-int(value) for value in row["pst_branch_indices"]),
            ),
        )
        if eligible
        else None
    )
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_root_placement_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_INDEPENDENT_FORMAL_SCENARIO_PREREGISTRATION"
            if selected is not None
            else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "physical_scope": registration["physical_scope"],
        "pst": registration["pst"],
        "training_source": source_spec,
        "selected_bus_load_multipliers": list(factors),
        "placement_records": list(records),
        "selected_candidate": selected,
        "information_firewall": registration["information_firewall"],
        "authorization": (
            "A GO authorizes only a separately preregistered independent "
            "factor-only formal scenario and its original-AC plus unchanged "
            "order-one root gate. No training tap, rank, objective, bound, "
            "state, or cut may enter M."
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    _write(output, result)
    print(
        json.dumps(
            {
                "output": str(output.relative_to(ROOT)),
                "screen_result": result["screen_result"],
                "selected_candidate": (
                    None
                    if selected is None
                    else {
                        "pst_branch_indices": selected["pst_branch_indices"],
                        "best_far_tap": selected["best_far_tap"],
                        "claim_mode": selected["claim_mode"],
                        "first_physical_far_rank": (
                            selected["first_physical_far_rank"]
                        ),
                        "conservative_near_margin": (
                            selected[
                                "conservative_near_lower_minus_far_upper"
                            ]
                        ),
                    }
                ),
                "wall_seconds": result["wall_seconds"],
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
