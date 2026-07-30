#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case14_13tap_zero_infeasible_root_compatibility_atlas_v2 import (
    _production_rank_root_master_taps,
)
from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _exact_infeasible,
    _maximum_loading,
    _root_record,
)
from experiments.run_case30_13tap_alternative_placement_funnel import (
    _cycle_projection_rank,
    _mechanism,
)
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case30_pst4_13tap_compatibility_screen_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_pst4_13tap_compatibility_screen_training_v1.json"
)
TAPS = tuple(range(-6, 7))
ZERO = (0, 0, 0, 0)
STEP_DEGREES = 2.5
PHYSICAL_TOLERANCE = 1e-6


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _finite_or_none(value) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _build_study(network, branches) -> MatpowerPSTCase:
    branch_tuple = tuple(int(value) for value in branches)
    if len(branch_tuple) != 4 or len(frozenset(branch_tuple)) != 4:
        raise ValueError("case30 compatibility screen requires four distinct PSTs")
    cycle = frozenset(cycle_branch_indices(network))
    if any(branch not in cycle for branch in branch_tuple):
        raise ValueError("every case30 compatibility PST must lie on a cycle")
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(branch, TAPS, STEP_DEGREES)
            for branch in branch_tuple
        ),
    )
    if (
        study.tap_vector_count != 28561
        or study.selector_layout.width != 52
        or study.tap_cost(ZERO) != 0.0
    ):
        raise ValueError("case30 compatibility tap domain drifted")
    return study


def _solve_ac_task(task) -> dict[str, object]:
    label, factors, branches, tap, time_limit, relative_gap = task
    started = time.perf_counter()
    try:
        physical = build_preregistered_physical_bundle()
        study = apply_bus_load_multipliers(
            _build_study(physical.study.network, branches),
            factors,
        )
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(relative_gap),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "label": label,
            "pst_branch_indices": list(branches),
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "physical_status": "PARTIAL",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": time.perf_counter() - started,
            "worker_error": f"{type(exc).__name__}: {exc}",
            "pg_mw": [],
            "branch_from_mva": [],
            "branch_to_mva": [],
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
        }
    objective = _finite_or_none(result.objective)
    balance = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical_pass = (
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= PHYSICAL_TOLERANCE
        and violation <= PHYSICAL_TOLERANCE
    )
    return {
        "label": label,
        "pst_branch_indices": list(branches),
        "tap_vector": list(tap),
        "solver_status": result.status,
        "physical_status": "PASS" if physical_pass else "PARTIAL",
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "worker_error": None,
        "pg_mw": list(result.pg_mw),
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
    }


def _parallel(tasks, workers: int) -> tuple[dict[str, object], ...]:
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_ac_task, ordered))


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


def _physical_incumbent(row: dict[str, object]) -> bool:
    return (
        row["physical_status"] == "PASS"
        and row["objective"] is not None
        and row["worker_error"] is None
    )


def _finite_lower_bound(row: dict[str, object]) -> float | None:
    return _finite_or_none(row.get("lower_bound"))


def _active_device_count(tap: tuple[int, ...]) -> int:
    return sum(int(value != 0) for value in tap)


def _relative_improvement(
    reference: float | None,
    candidate: float | None,
) -> float | None:
    if (
        reference is None
        or candidate is None
        or abs(float(reference)) <= 1e-12
    ):
        return None
    return (
        float(reference) - float(candidate)
    ) / abs(float(reference))


def _best_tap(
    taps: tuple[tuple[int, ...], ...],
    by_tap: dict[tuple[int, ...], dict[str, object]],
) -> tuple[int, ...] | None:
    return min(
        taps,
        key=lambda tap: float(by_tap[tap]["objective"]),
        default=None,
    )


def _evaluate(
    registration: dict[str, object],
    factors: tuple[float, ...],
    branches: tuple[int, ...],
    sentinel: tuple[int, ...],
    workers: int,
) -> dict[str, object]:
    physical = build_preregistered_physical_bundle()
    network = physical.study.network
    rank, minimum_singular_value = _cycle_projection_rank(branches, network)
    study = apply_bus_load_multipliers(
        _build_study(network, branches),
        factors,
    )
    floor, root = _root_record(study, registration)
    root_gate = registration["root_order_stage"]
    strict_root = floor is not None and _strict_root(root, root_gate)
    if not strict_root:
        return {
            "pst_branch_indices": list(branches),
            "cycle_projection_rank": rank,
            "cycle_projection_minimum_singular_value": minimum_singular_value,
            "registered_sentinel_tap": list(sentinel),
            "root": root,
            "root_ranked_taps": [],
            "ac_rows": [],
            "checks": {"strict_root": False},
            "candidate_pass": False,
        }

    ranked = _production_rank_root_master_taps(
        study,
        floor,
        int(root_gate["ranked_tap_count"]),
    )
    taps = tuple(dict.fromkeys((ZERO, sentinel, *ranked)))
    ac = registration["original_ac_stage"]
    tasks = tuple(
        (
            "case30_pst4_13tap_compatibility_training",
            factors,
            branches,
            tap,
            float(ac["time_limit_seconds"]),
            float(ac["relative_gap_tolerance"]),
        )
        for tap in taps
    )
    rows = _parallel(tasks, min(int(workers), int(ac["workers"])))
    by_tap = {
        tuple(int(value) for value in row["tap_vector"]): row
        for row in rows
    }
    decision = registration["decision_gate"]
    far_index = int(decision["far_tap_minimum_index"])
    physical_ranked = tuple(
        tap for tap in ranked if _physical_incumbent(by_tap[tap])
    )
    physical_far = tuple(
        tap
        for tap in physical_ranked
        if max(abs(value) for value in tap) >= far_index
    )
    physical_multi_far = tuple(
        tap
        for tap in physical_far
        if _active_device_count(tap)
        >= int(decision["minimum_active_devices"])
    )
    physical_near = tuple(
        tap
        for tap in physical_ranked
        if max(abs(value) for value in tap) < far_index
    )
    exact_infeasible = tuple(
        tap for tap in ranked if _exact_infeasible(by_tap[tap])
    )
    unresolved = tuple(
        tap
        for tap in ranked
        if (
            not _physical_incumbent(by_tap[tap])
            and not _exact_infeasible(by_tap[tap])
        )
    )
    first_physical_rank = next(
        (
            index + 1
            for index, tap in enumerate(ranked)
            if tap in physical_ranked
        ),
        None,
    )
    first_multi_far_rank = next(
        (
            index + 1
            for index, tap in enumerate(ranked)
            if tap in physical_multi_far
        ),
        None,
    )
    best_multi_far = _best_tap(physical_multi_far, by_tap)
    best_near = _best_tap(physical_near, by_tap)
    zero_row = by_tap[ZERO]
    sentinel_row = by_tap[sentinel]
    zero_physical = _physical_incumbent(zero_row)
    zero_exact_infeasible = _exact_infeasible(zero_row)
    best_multi_objective = (
        None
        if best_multi_far is None
        else float(by_tap[best_multi_far]["objective"])
    )
    sentinel_objective = (
        float(sentinel_row["objective"])
        if _physical_incumbent(sentinel_row)
        else None
    )

    comparator_row = zero_row if zero_physical else (
        None if best_near is None else by_tap[best_near]
    )
    comparator_lower_bound = (
        None
        if comparator_row is None
        else _finite_lower_bound(comparator_row)
    )
    if zero_exact_infeasible and physical_near:
        near_lower_bounds = tuple(
            _finite_lower_bound(by_tap[tap]) for tap in physical_near
        )
        if all(value is not None for value in near_lower_bounds):
            comparator_lower_bound = min(
                float(value) for value in near_lower_bounds
            )
    observed_improvement = (
        None
        if comparator_row is None
        else _relative_improvement(
            _finite_or_none(comparator_row["objective"]),
            best_multi_objective,
        )
    )
    conservative_improvement = _relative_improvement(
        comparator_lower_bound,
        best_multi_objective,
    )
    sentinel_conservative_improvement = _relative_improvement(
        _finite_lower_bound(zero_row) if zero_physical else None,
        sentinel_objective,
    )
    claim_mode = (
        "ZERO_FEASIBLE_CONGESTION_VALUE"
        if zero_physical
        else (
            "ZERO_INFEASIBLE_RESTORATION_VALUE"
            if zero_exact_infeasible and best_near is not None
            else "NONE"
        )
    )
    root_relative_gap = _relative_improvement(
        best_multi_objective,
        float(floor.floor_value),
    )
    best_loading = (
        None
        if best_multi_far is None
        else _maximum_loading(network, by_tap[best_multi_far])
    )
    mechanism = (
        None
        if comparator_row is None or best_multi_far is None
        else _mechanism(
            comparator_row,
            by_tap[best_multi_far],
            network,
        )
    )
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    candidate_vs_sentinel_degradation = (
        None
        if sentinel_objective is None or best_multi_objective is None
        else (
            best_multi_objective - sentinel_objective
        ) / abs(sentinel_objective)
    )
    checks = {
        "strict_root": strict_root,
        "cycle_projection_full_rank": rank == 4,
        "zero_resolved_as_physical_or_exact_infeasible": (
            zero_physical or zero_exact_infeasible
        ),
        "registered_sentinel_physical": _physical_incumbent(sentinel_row),
        "registered_sentinel_value": (
            zero_exact_infeasible
            or (
                sentinel_conservative_improvement is not None
                and sentinel_conservative_improvement
                >= float(decision["minimum_conservative_improvement"])
            )
        ),
        "first_physical_rank_within_limit": (
            first_physical_rank is not None
            and first_physical_rank
            <= int(decision["maximum_first_physical_rank"])
        ),
        "first_multi_far_rank_within_limit": (
            first_multi_far_rank is not None
            and first_multi_far_rank
            <= int(decision["maximum_first_multi_far_rank"])
        ),
        "physical_ranked_breadth": (
            len(physical_ranked)
            >= int(decision["minimum_physical_ranked_taps"])
        ),
        "physical_far_breadth": (
            len(physical_far)
            >= int(decision["minimum_physical_far_taps"])
        ),
        "physical_multi_far_breadth": (
            len(physical_multi_far)
            >= int(decision["minimum_physical_multi_far_taps"])
        ),
        "exact_infeasible_within_limit": (
            len(exact_infeasible)
            <= int(decision["maximum_exact_infeasible_ranked_taps"])
        ),
        "unresolved_within_limit": (
            len(unresolved)
            <= int(decision["maximum_unresolved_ranked_taps"])
        ),
        "admissible_value_claim": (
            claim_mode != "NONE"
            and conservative_improvement is not None
            and conservative_improvement
            >= float(decision["minimum_conservative_improvement"])
        ),
        "multi_active_candidate_near_sentinel": (
            candidate_vs_sentinel_degradation is not None
            and candidate_vs_sentinel_degradation
            <= float(decision["maximum_candidate_vs_sentinel_degradation"])
        ),
        "root_floor_compatible_with_candidate": (
            root_relative_gap is not None
            and root_relative_gap
            <= float(decision["maximum_root_relative_gap"])
        ),
        "candidate_loading_material": (
            best_loading is not None
            and best_loading
            >= float(decision["minimum_candidate_loading_ratio"])
        ),
        "congestion_transfer_mechanism": (
            mechanism is not None
            and mechanism["cheap_bus1_generation_change_mw"]
            >= float(decision["minimum_cheap_generation_increase_mw"])
            and mechanism["expensive_bus2_generation_change_mw"]
            <= -float(decision["minimum_expensive_generation_decrease_mw"])
            and mechanism["maximum_top_branch_flow_change_mva"]
            >= float(decision["minimum_top_branch_flow_change_mva"])
        ),
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    finite_gaps = tuple(
        float(row["relative_gap"])
        for row in rows
        if row["relative_gap"] is not None
    )
    return {
        "pst_branch_indices": list(branches),
        "cycle_projection_rank": rank,
        "cycle_projection_minimum_singular_value": minimum_singular_value,
        "registered_sentinel_tap": list(sentinel),
        "root": root,
        "root_ranked_taps": [list(tap) for tap in ranked],
        "ac_rows": list(rows),
        "physical_root_ranked_taps": [
            list(tap) for tap in physical_ranked
        ],
        "physical_root_ranked_far_taps": [
            list(tap) for tap in physical_far
        ],
        "physical_root_ranked_multi_far_taps": [
            list(tap) for tap in physical_multi_far
        ],
        "exact_infeasible_root_ranked_taps": [
            list(tap) for tap in exact_infeasible
        ],
        "unresolved_root_ranked_taps": [
            list(tap) for tap in unresolved
        ],
        "first_physical_rank": first_physical_rank,
        "first_multi_far_rank": first_multi_far_rank,
        "best_multi_far_tap": (
            None if best_multi_far is None else list(best_multi_far)
        ),
        "best_near_tap": None if best_near is None else list(best_near),
        "zero_status": (
            "PHYSICAL"
            if zero_physical
            else (
                "EXACT_INFEASIBLE"
                if zero_exact_infeasible
                else "UNRESOLVED"
            )
        ),
        "claim_mode": claim_mode,
        "best_multi_far_objective": best_multi_objective,
        "comparator_lower_bound": comparator_lower_bound,
        "observed_improvement": observed_improvement,
        "conservative_improvement": conservative_improvement,
        "sentinel_conservative_improvement": (
            sentinel_conservative_improvement
        ),
        "candidate_vs_sentinel_degradation": (
            candidate_vs_sentinel_degradation
        ),
        "root_relative_gap": root_relative_gap,
        "best_multi_far_maximum_loading_ratio": best_loading,
        "mechanism": mechanism,
        "worker_failure_count": worker_failures,
        "maximum_ac_relative_gap_diagnostic": max(
            finite_gaps,
            default=None,
        ),
        "checks": checks,
        "candidate_pass": all(checks.values()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Bounded case30 four-PST 13-position AC/root compatibility "
            "screen; never materializes the Cartesian tap domain."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite compatibility result: {output}"
        )

    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_SCREEN":
        raise ValueError("case30 compatibility preregistration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(
                f"registered compatibility source drifted: {source['path']}"
            )

    physical = build_preregistered_physical_bundle()
    source = physical.scenarios.scenarios[
        int(registration["training_scenario"]["source_index"])
    ]
    if (
        source.name != registration["training_scenario"]["name"]
        or source.factor_sha256
        != registration["training_scenario"]["factor_sha256"]
    ):
        raise ValueError("case30 compatibility profile-A identity drifted")
    factors = tuple(float(value) for value in source.bus_load_multipliers)
    candidate = registration["candidate_placement"]
    branches = tuple(int(value) for value in candidate["pst_branch_indices"])
    sentinel = tuple(int(value) for value in candidate["sentinel_tap_vector"])
    started = time.perf_counter()
    record = _evaluate(
        registration,
        factors,
        branches,
        sentinel,
        int(args.workers),
    )
    selected = record if record["candidate_pass"] else None
    result = {
        "schema_version": (
            "case30_pst4_13tap_compatibility_screen_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_INDEPENDENT_FORMAL_PREREGISTRATION"
            if selected is not None
            else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "physical_scope": registration["physical_scope"],
        "pst": registration["pst"],
        "training_scenario": {
            "name": source.name,
            "factor_sha256": source.factor_sha256,
            "role": "TRAIN_ONLY",
        },
        "candidate_record": record,
        "selected_candidate": selected,
        "information_firewall": registration["information_firewall"],
        "authorization": (
            "GO authorizes only an independently generated factor-only "
            "formal scenario, a separately frozen formal AC/root gate, and "
            "then unchanged M. No training tap, rank, objective, bound, "
            "state, cut, or dual row may enter the formal master."
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": hashlib.sha256(raw).hexdigest(),
    }
    _write(output, result)
    print(
        json.dumps(
            {
                "output": str(output.relative_to(ROOT)),
                "screen_result": result["screen_result"],
                "root_status": record["root"]["status"],
                "physical_ranked_count": len(
                    record.get("physical_root_ranked_taps", ())
                ),
                "best_multi_far_tap": record.get("best_multi_far_tap"),
                "conservative_improvement": record.get(
                    "conservative_improvement"
                ),
                "root_relative_gap": record.get("root_relative_gap"),
                "failed_checks": [
                    name
                    for name, passed in record["checks"].items()
                    if not passed
                ],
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
