#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import itertools
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.case14_dc_congestion_support import (
    solve_dc_opf,
    total_preserving_transfer,
)
from experiments.case14_independent_pq_ac_support import (
    build_case14_independent_pq_study,
    solve_independent_pq_ac_task,
)
from experiments.run_case14_13tap_congestion_training import (
    _cycle_projection_metrics,
)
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
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    case14_cycle_branches,
    load_case14_network,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_optional_high_pf_transfer_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_optional_high_pf_transfer_training_v1.json"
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


def _active_ratio(network, factors: tuple[float, ...]) -> float:
    positive = tuple(
        float(factors[index])
        for index, bus in enumerate(network.buses)
        if bus.pd_mw > 0.0
    )
    return max(positive) / min(positive)


def _rounded_tap(
    branches: tuple[int, ...],
    shifts,
) -> tuple[int, ...]:
    by_branch = dict(shifts)
    return tuple(
        max(
            -6,
            min(6, int(round(float(by_branch[branch]) / 2.5))),
        )
        for branch in branches
    )


def _high_pf_reactive_factors(
    network,
    *,
    recipient_buses: tuple[int, ...],
    transfer_share: float,
    load_scale: float,
    incremental_power_factor: float,
) -> tuple[float, ...]:
    recipients = frozenset(recipient_buses)
    positive = tuple(bus for bus in network.buses if bus.pd_mw > 0.0)
    recipient_p = sum(
        float(bus.pd_mw) for bus in positive if bus.bus_id in recipients
    )
    donor_p = sum(
        float(bus.pd_mw) for bus in positive if bus.bus_id not in recipients
    )
    transferred_p = donor_p * float(transfer_share)
    tangent = (
        0.0
        if incremental_power_factor >= 1.0 - 1e-12
        else math.tan(math.acos(float(incremental_power_factor)))
    )
    factors = []
    for bus in network.buses:
        if bus.pd_mw <= 0.0:
            factors.append(1.0)
            continue
        if bus.bus_id not in recipients:
            factors.append(float(load_scale) * (1.0 - transfer_share))
            continue
        if bus.qd_mvar <= 0.0:
            raise ValueError("high-PF recipient must have positive reactive load")
        added_p = transferred_p * float(bus.pd_mw) / recipient_p
        added_q = added_p * tangent
        factors.append(
            float(load_scale)
            * (float(bus.qd_mvar) + added_q)
            / float(bus.qd_mvar)
        )
    return tuple(factors)


def _power_factor_metrics(
    network,
    active: tuple[float, ...],
    reactive: tuple[float, ...],
) -> dict[str, object]:
    rows = []
    for index, bus in enumerate(network.buses):
        p = float(bus.pd_mw) * float(active[index])
        q = float(bus.qd_mvar) * float(reactive[index])
        if p <= 0.0 or q < 0.0:
            continue
        apparent = math.hypot(p, q)
        rows.append((int(bus.bus_id), p / apparent if apparent > 0.0 else 1.0))
    return {
        "minimum_nonnegative_load_power_factor": min(
            (value for _bus, value in rows),
            default=1.0,
        ),
        "bus_power_factors": [
            {"bus": bus, "power_factor": value} for bus, value in rows
        ],
    }


def _tap_neighborhood(tap: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    candidates = [
        tap,
        tuple(int(round(0.75 * value)) for value in tap),
        tuple(int(round(0.50 * value)) for value in tap),
    ]
    for device in range(4):
        for delta in (-2, -1, 1, 2):
            row = list(tap)
            row[device] = max(-6, min(6, row[device] + delta))
            candidates.append(tuple(row))
    for left, right in itertools.combinations(range(4), 2):
        row = list(tap)
        row[left] = max(-6, min(6, row[left] - (1 if row[left] > 0 else -1)))
        row[right] = max(
            -6,
            min(6, row[right] - (1 if row[right] > 0 else -1)),
        )
        candidates.append(tuple(row))
    return tuple(
        candidate
        for candidate in dict.fromkeys(candidates)
        if candidate != ZERO and max(map(abs, candidate)) >= 4
    )


def _parallel_pq(pool, tasks):
    if not tasks:
        return ()
    return tuple(pool.map(solve_independent_pq_ac_task, tasks))


def _root_compatibility(
    *,
    pool,
    registration: dict[str, object],
    active: tuple[float, ...],
    reactive: tuple[float, ...],
    branches: tuple[int, ...],
    training_far_tap: tuple[int, ...],
) -> dict[str, object]:
    study = build_case14_independent_pq_study(
        branches,
        active,
        reactive,
    )
    floor, root_record = _root_record(study, registration)
    root_gate = registration["root_order_stage"]
    if floor is None or not _strict_root(root_record, root_gate):
        return {
            "pst_branch_indices": list(branches),
            "training_far_tap": list(training_far_tap),
            "root": root_record,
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
    taps = tuple(dict.fromkeys((ZERO, training_far_tap, *ranked)))
    ac = registration["original_ac_stage"]
    tasks = tuple(
        (
            "case14_high_pf_root_compatibility",
            active,
            reactive,
            branches,
            tap,
            float(ac["time_limit_seconds"]),
            float(ac["relative_gap_tolerance"]),
        )
        for tap in taps
    )
    rows = _parallel_pq(pool, tasks)
    by_tap = {
        tuple(int(value) for value in row["tap_vector"]): row
        for row in rows
    }
    gap = float(ac["relative_gap_tolerance"])
    physical_ranked = tuple(
        tap for tap in ranked if _physical(by_tap[tap], gap)
    )
    physical_far = tuple(
        tap
        for tap in physical_ranked
        if max(map(abs, tap))
        >= int(registration["decision_gate"]["far_tap_minimum_index"])
    )
    first_physical = next(
        (
            index + 1
            for index, tap in enumerate(ranked)
            if tap in physical_ranked
        ),
        None,
    )
    first_far = next(
        (
            index + 1
            for index, tap in enumerate(ranked)
            if tap in physical_far
        ),
        None,
    )
    feasible_far = tuple(
        tap
        for tap in dict.fromkeys((training_far_tap, *physical_far))
        if _physical(by_tap[tap], gap)
    )
    best_far = min(
        feasible_far,
        key=lambda tap: (
            float(by_tap[tap]["objective"]),
            tap,
        ),
        default=None,
    )
    objective = (
        None if best_far is None else float(by_tap[best_far]["objective"])
    )
    root_width = (
        None
        if objective is None
        else (objective - float(floor.floor_value)) / objective
    )
    loading = (
        None
        if best_far is None
        else _maximum_loading(study.network, by_tap[best_far])
    )
    decision = registration["decision_gate"]
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    checks = {
        "strict_root": True,
        "zero_exact_infeasible": _exact_infeasible(by_tap[ZERO]),
        "physical_root_breadth": (
            len(physical_ranked)
            >= int(decision["minimum_physical_root_ranked_taps"])
        ),
        "first_physical_rank": (
            first_physical is not None
            and first_physical <= int(decision["maximum_first_physical_rank"])
        ),
        "physical_far_root_tap_exists": bool(physical_far),
        "first_physical_far_rank": (
            first_far is not None
            and first_far
            <= int(decision["maximum_first_physical_far_rank"])
        ),
        "initial_root_width": (
            root_width is not None
            and root_width <= float(decision["maximum_initial_root_width"])
        ),
        "material_loading": (
            loading is not None
            and loading >= float(decision["minimum_loading_ratio"])
        ),
        "worker_failures_zero": worker_failures == 0,
        "cartesian_domain_not_materialized": True,
        "zero_direct_tap_cost": registration["pst"]["direct_tap_cost"] == 0.0,
    }
    return {
        "pst_branch_indices": list(branches),
        "training_far_tap": list(training_far_tap),
        "root": root_record,
        "root_ranked_taps": [list(tap) for tap in ranked],
        "physical_root_ranked_taps": [
            list(tap) for tap in physical_ranked
        ],
        "physical_far_root_ranked_taps": [
            list(tap) for tap in physical_far
        ],
        "first_physical_rank": first_physical,
        "first_physical_far_rank": first_far,
        "best_far_tap": None if best_far is None else list(best_far),
        "best_far_objective": objective,
        "initial_root_relative_width": root_width,
        "best_far_maximum_loading_ratio": loading,
        "worker_failure_count": worker_failures,
        "ac_rows": list(rows),
        "checks": checks,
        "candidate_pass": all(checks.values()),
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Screen total-preserving high-power-factor load relocations for "
            "a zero-infeasible, PST-restorable case14 thermal mechanism."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite high-PF transfer screen: {output}"
        )
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_SCREEN":
        raise ValueError("case14 high-PF transfer registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(
                f"registered high-PF source drifted: {source['path']}"
            )

    network = load_case14_network()
    eligible = frozenset(case14_cycle_branches())
    placements = tuple(
        tuple(int(value) for value in row["pst_branch_indices"])
        for row in registration["placement_candidates"]
    )
    for branches in placements:
        rank, _minimum_singular_value = _cycle_projection_metrics(
            branches,
            network,
        )
        if (
            len(branches) != 4
            or len(frozenset(branches)) != 4
            or not frozenset(branches).issubset(eligible)
            or rank < int(registration["pst"]["minimum_cycle_projection_rank"])
        ):
            raise ValueError(f"invalid high-PF placement: {branches}")

    grid = registration["dc_grid"]
    dc_profiles = []
    raw_candidates = []
    started = time.perf_counter()
    for recipients_raw in grid["recipient_bus_sets"]:
        recipients = tuple(int(value) for value in recipients_raw)
        for share in grid["transfer_shares"]:
            base_active = total_preserving_transfer(
                network,
                recipient_buses=recipients,
                transfer_share=float(share),
            )
            for scale in grid["load_scales"]:
                active = tuple(float(scale) * value for value in base_active)
                ratio = _active_ratio(network, active)
                if ratio > float(grid["maximum_active_multiplier_ratio"]):
                    continue
                zero = solve_dc_opf(network, active)
                profile = {
                    "recipient_buses": list(recipients),
                    "transfer_share": float(share),
                    "load_scale": float(scale),
                    "active_load_multipliers": list(active),
                    "positive_active_multiplier_ratio": ratio,
                    "zero_dc_status": zero.status,
                }
                dc_profiles.append(profile)
                if zero.status != "INFEASIBLE":
                    continue
                for branches in placements:
                    continuous = solve_dc_opf(
                        network,
                        active,
                        phase_bounds_deg={
                            branch: (-15.0, 15.0) for branch in branches
                        },
                    )
                    if continuous.status != "OPTIMAL":
                        continue
                    tap = _rounded_tap(
                        branches,
                        continuous.pst_shift_deg,
                    )
                    if max(map(abs, tap)) < int(grid["minimum_far_tap_steps"]):
                        continue
                    fixed = solve_dc_opf(
                        network,
                        active,
                        phase_bounds_deg={
                            branch: (2.5 * value, 2.5 * value)
                            for branch, value in zip(branches, tap)
                        },
                    )
                    if fixed.status != "OPTIMAL":
                        continue
                    raw_candidates.append({
                        **profile,
                        "pst_branch_indices": list(branches),
                        "far_tap_vector": list(tap),
                        "fixed_dc_maximum_loading_ratio": (
                            fixed.maximum_loading_ratio
                        ),
                    })

    retained = []
    per_placement = int(grid["retained_candidates_per_placement"])
    for branches in placements:
        rows = tuple(
            row
            for row in raw_candidates
            if tuple(row["pst_branch_indices"]) == branches
        )
        retained.extend(
            sorted(
                rows,
                key=lambda row: (
                    abs(float(row["load_scale"]) - 1.0),
                    float(row["positive_active_multiplier_ratio"]),
                    float(row["fixed_dc_maximum_loading_ratio"]),
                    float(row["transfer_share"]),
                    tuple(row["recipient_buses"]),
                    tuple(row["far_tap_vector"]),
                ),
            )[:per_placement]
        )

    ac = registration["original_ac_stage"]
    tasks = []
    task_keys = []
    profile_records = []
    for candidate_index, candidate in enumerate(retained):
        active = tuple(candidate["active_load_multipliers"])
        far = tuple(int(value) for value in candidate["far_tap_vector"])
        for power_factor in registration["high_pf_load_model"][
            "incremental_power_factors"
        ]:
            reactive = _high_pf_reactive_factors(
                network,
                recipient_buses=tuple(candidate["recipient_buses"]),
                transfer_share=float(candidate["transfer_share"]),
                load_scale=float(candidate["load_scale"]),
                incremental_power_factor=float(power_factor),
            )
            pf_metrics = _power_factor_metrics(network, active, reactive)
            if (
                pf_metrics["minimum_nonnegative_load_power_factor"]
                < float(
                    registration["high_pf_load_model"][
                        "minimum_bus_power_factor"
                    ]
                )
            ):
                continue
            profile_records.append({
                "candidate_index": candidate_index,
                "incremental_power_factor": float(power_factor),
                "active_load_multipliers": list(active),
                "reactive_load_multipliers": list(reactive),
                **pf_metrics,
            })
            taps = (ZERO, *_tap_neighborhood(far))
            for tap in taps:
                task_keys.append(
                    (candidate_index, float(power_factor), tap)
                )
                tasks.append(
                    (
                        (
                            f"high_pf_c{candidate_index}_"
                            f"pf{float(power_factor):.2f}"
                        ),
                        active,
                        reactive,
                        tuple(candidate["pst_branch_indices"]),
                        tap,
                        float(ac["time_limit_seconds"]),
                        float(ac["relative_gap_tolerance"]),
                    )
                )

    workers = min(int(args.workers), int(ac["workers"]))
    with ProcessPoolExecutor(
        max_workers=workers,
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        ac_rows = _parallel_pq(pool, tuple(tasks))
        grouped: dict[
            tuple[int, float],
            list[dict[str, object]],
        ] = {}
        for key, row in zip(task_keys, ac_rows):
            candidate_index, power_factor, _tap = key
            grouped.setdefault((candidate_index, power_factor), []).append(row)
        ac_records = []
        for (candidate_index, power_factor), rows in grouped.items():
            candidate = retained[candidate_index]
            zero_row = next(
                row
                for row in rows
                if tuple(int(value) for value in row["tap_vector"]) == ZERO
            )
            physical_far = tuple(
                row
                for row in rows
                if _physical(row, float(ac["relative_gap_tolerance"]))
                and max(abs(int(value)) for value in row["tap_vector"]) >= 4
            )
            best = min(
                physical_far,
                key=lambda row: (
                    float(row["objective"]),
                    tuple(int(value) for value in row["tap_vector"]),
                ),
                default=None,
            )
            study = build_case14_independent_pq_study(
                tuple(candidate["pst_branch_indices"]),
                tuple(candidate["active_load_multipliers"]),
                _high_pf_reactive_factors(
                    network,
                    recipient_buses=tuple(candidate["recipient_buses"]),
                    transfer_share=float(candidate["transfer_share"]),
                    load_scale=float(candidate["load_scale"]),
                    incremental_power_factor=float(power_factor),
                ),
            )
            loading = (
                None
                if best is None
                else _maximum_loading(study.network, best)
            )
            ac_records.append({
                "candidate_index": candidate_index,
                "incremental_power_factor": power_factor,
                **candidate,
                "zero_status": zero_row["solver_status"],
                "best_far_tap": (
                    None if best is None else list(best["tap_vector"])
                ),
                "best_far_objective": (
                    None if best is None else float(best["objective"])
                ),
                "best_far_maximum_loading_ratio": loading,
                "physical_far_count": len(physical_far),
                "ac_rows": rows,
                "training_restoration_pass": (
                    _exact_infeasible(zero_row)
                    and best is not None
                    and loading is not None
                    and loading
                    >= float(registration["decision_gate"][
                        "minimum_loading_ratio"
                    ])
                ),
            })

        restoration = tuple(
            row for row in ac_records if row["training_restoration_pass"]
        )
        selected_for_root = tuple(
            sorted(
                restoration,
                key=lambda row: (
                    abs(float(row["load_scale"]) - 1.0),
                    float(row["positive_active_multiplier_ratio"]),
                    float(row["best_far_objective"]),
                    -int(row["physical_far_count"]),
                    tuple(row["pst_branch_indices"]),
                ),
            )[
                : int(registration["root_order_stage"]["maximum_candidates"])
            ]
        )
        root_records = []
        for row in selected_for_root:
            active = tuple(row["active_load_multipliers"])
            reactive = _high_pf_reactive_factors(
                network,
                recipient_buses=tuple(row["recipient_buses"]),
                transfer_share=float(row["transfer_share"]),
                load_scale=float(row["load_scale"]),
                incremental_power_factor=float(
                    row["incremental_power_factor"]
                ),
            )
            root_records.append({
                "candidate_index": row["candidate_index"],
                "incremental_power_factor": row[
                    "incremental_power_factor"
                ],
                "recipient_buses": row["recipient_buses"],
                "transfer_share": row["transfer_share"],
                "load_scale": row["load_scale"],
                "active_load_multipliers": list(active),
                "reactive_load_multipliers": list(reactive),
                **_root_compatibility(
                    pool=pool,
                    registration=registration,
                    active=active,
                    reactive=reactive,
                    branches=tuple(row["pst_branch_indices"]),
                    training_far_tap=tuple(row["best_far_tap"]),
                ),
            })

    passing = tuple(row for row in root_records if row["candidate_pass"])
    selected = min(
        passing,
        key=lambda row: (
            float(row["initial_root_relative_width"]),
            int(row["first_physical_far_rank"]),
            -len(row["physical_root_ranked_taps"]),
            tuple(row["pst_branch_indices"]),
        ),
        default=None,
    )
    result = {
        "schema_version": (
            "case14_13tap_zero_optional_high_pf_transfer_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_INDEPENDENT_FORMAL_SCENARIO_PREREGISTRATION"
            if selected is not None
            else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "claim_scope": (
            "TRAINING_CASE_DESIGN_ONLY_NOT_FORMAL_TRUTH_"
            "NOT_KOCUK_LUO_CLOSURE"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "physical_scope": registration["physical_scope"],
        "pst": registration["pst"],
        "dc_profile_count": len(dc_profiles),
        "dc_zero_infeasible_count": sum(
            row["zero_dc_status"] == "INFEASIBLE" for row in dc_profiles
        ),
        "raw_dc_restoration_candidate_count": len(raw_candidates),
        "retained_dc_candidates": retained,
        "high_pf_profile_records": profile_records,
        "ac_call_count": len(tasks),
        "ac_records": ac_records,
        "root_compatibility_records": root_records,
        "selected_candidate": selected,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in ac_rows
        )
        + sum(
            int(row.get("worker_failure_count", 0))
            for row in root_records
        ),
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    }
    _write(output, result)
    print(json.dumps(
        {
            "output": str(output),
            "screen_result": result["screen_result"],
            "dc_profile_count": result["dc_profile_count"],
            "dc_zero_infeasible_count": result["dc_zero_infeasible_count"],
            "raw_dc_restoration_candidate_count": (
                result["raw_dc_restoration_candidate_count"]
            ),
            "retained_dc_candidate_count": len(retained),
            "ac_call_count": result["ac_call_count"],
            "ac_restoration_candidate_count": len(restoration),
            "root_candidate_count": len(root_records),
            "selected_candidate": selected,
            "worker_failure_count": result["worker_failure_count"],
            "wall_seconds": result["wall_seconds"],
        },
        indent=2,
        sort_keys=True,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
