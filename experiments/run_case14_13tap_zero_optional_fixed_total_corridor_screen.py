#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import itertools
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from experiments.case14_dc_congestion_support import solve_dc_opf
from experiments.run_case14_13tap_congestion_training import (
    _cycle_projection_metrics,
    _parallel_ac,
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
    CASE14_TAP_VALUES,
    ROOT,
    build_case14_study,
    build_structured_pressure_profiles,
    case14_cycle_branches,
    load_case14_network,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_optional_fixed_total_corridor_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_optional_fixed_total_corridor_training_v1.json"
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


def _profile_metrics(profile, network) -> dict[str, object]:
    positive = tuple(
        float(profile.bus_load_multipliers[index])
        for index, bus in enumerate(network.buses)
        if bus.pd_mw > 0.0
    )
    base_p = sum(float(bus.pd_mw) for bus in network.buses)
    base_q = sum(float(bus.qd_mvar) for bus in network.buses)
    active = sum(
        float(bus.pd_mw) * float(profile.bus_load_multipliers[index])
        for index, bus in enumerate(network.buses)
    )
    reactive = sum(
        float(bus.qd_mvar) * float(profile.bus_load_multipliers[index])
        for index, bus in enumerate(network.buses)
    )
    return {
        **profile.to_record(),
        "minimum_positive_load_multiplier": min(positive),
        "maximum_positive_load_multiplier": max(positive),
        "positive_load_multiplier_ratio": max(positive) / min(positive),
        "active_load_ratio": active / base_p,
        "reactive_load_ratio": reactive / base_q,
        "active_load_mw": active,
        "reactive_load_mvar": reactive,
    }


def _build_profiles(registration, network):
    family = registration["profile_family"]
    profiles = {}
    for target_spec in family["target_specs"]:
        generated = build_structured_pressure_profiles(
            network,
            load_scales=family["load_scales"],
            redistribution_amplitudes=target_spec["redistribution_amplitudes"],
            target_bus_sets=(target_spec["target_buses"],),
        )
        for generated_profile in generated:
            profile = replace(
                generated_profile,
                name=f"{target_spec['name']}_{generated_profile.name}",
            )
            metrics = _profile_metrics(profile, network)
            if (
                metrics["minimum_positive_load_multiplier"]
                < float(family["minimum_positive_bus_multiplier"])
                or metrics["maximum_positive_load_multiplier"]
                > float(family["maximum_positive_bus_multiplier"])
            ):
                continue
            profiles[profile.factor_sha256] = profile
    return tuple(profiles[key] for key in sorted(profiles))


def _dc_seed_tap(network, profile, branches) -> tuple[int, ...] | None:
    solution = solve_dc_opf(
        network,
        profile.bus_load_multipliers,
        phase_bounds_deg={
            int(branch): (-15.0, 15.0) for branch in branches
        },
    )
    if solution.status != "OPTIMAL":
        return None
    shift = dict(solution.pst_shift_deg)
    return tuple(
        max(-6, min(6, int(round(float(shift[int(branch)]) / 2.5))))
        for branch in branches
    )


def _probe_taps(dc_seed: tuple[int, ...] | None) -> tuple[tuple[int, ...], ...]:
    taps: list[tuple[int, ...]] = []
    if dc_seed is not None:
        taps.extend(
            (
                dc_seed,
                tuple(-value for value in dc_seed),
                tuple(
                    0 if value == 0 else (4 if value > 0 else -4)
                    for value in dc_seed
                ),
                tuple(
                    0 if value == 0 else (6 if value > 0 else -6)
                    for value in dc_seed
                ),
            )
        )
    for device in range(4):
        for tap in (-6, -4, -2, -1, 1, 2, 4, 6):
            row = [0, 0, 0, 0]
            row[device] = tap
            taps.append(tuple(row))
    for left, right in itertools.combinations(range(4), 2):
        for left_tap in (-4, 4):
            for right_tap in (-4, 4):
                row = [0, 0, 0, 0]
                row[left] = left_tap
                row[right] = right_tap
                taps.append(tuple(row))
    return tuple(
        tap
        for tap in dict.fromkeys(taps)
        if tap != ZERO and max(abs(value) for value in tap) >= 4
    )


def _refine_far_tap(
    *,
    pool,
    workers: int,
    profile,
    branches: tuple[int, ...],
    seed: tuple[int, ...],
    time_limit: float,
    relative_gap: float,
    sweeps: int,
) -> dict[str, object]:
    current = tuple(seed)
    trace: list[dict[str, object]] = []
    for _sweep in range(sweeps):
        for device in range(4):
            taps = tuple(
                tuple(
                    value if index == device else current[index]
                    for index in range(4)
                )
                for value in CASE14_TAP_VALUES
            )
            tasks = tuple(
                (
                    profile.name,
                    profile.bus_load_multipliers,
                    branches,
                    tap,
                    time_limit,
                    relative_gap,
                )
                for tap in taps
            )
            rows = _parallel_ac(tasks, workers, pool=pool)
            trace.extend(rows)
            physical_far = tuple(
                row
                for row in rows
                if _physical(row, relative_gap)
                and max(abs(int(value)) for value in row["tap_vector"]) >= 4
            )
            if physical_far:
                current = tuple(
                    int(value)
                    for value in min(
                        physical_far,
                        key=lambda row: (
                            float(row["objective"]),
                            tuple(int(value) for value in row["tap_vector"]),
                        ),
                    )["tap_vector"]
                )
    physical_trace = tuple(
        row
        for row in trace
        if _physical(row, relative_gap)
        and max(abs(int(value)) for value in row["tap_vector"]) >= 4
    )
    best = min(
        physical_trace,
        key=lambda row: (
            float(row["objective"]),
            tuple(int(value) for value in row["tap_vector"]),
        ),
        default=None,
    )
    return {
        "pst_branch_indices": list(branches),
        "seed_tap": list(seed),
        "best_far_tap": (
            None
            if best is None
            else [int(value) for value in best["tap_vector"]]
        ),
        "best_far_objective": (
            None if best is None else float(best["objective"])
        ),
        "ac_rows": trace,
    }


def _root_compatibility(
    *,
    pool,
    workers: int,
    registration: dict[str, object],
    profile,
    branches: tuple[int, ...],
    refined_tap: tuple[int, ...],
) -> dict[str, object]:
    study = apply_bus_load_multipliers(
        build_case14_study(branches),
        profile.bus_load_multipliers,
    )
    floor, root_record = _root_record(study, registration)
    root_gate = registration["root_order_stage"]
    if floor is None or not _strict_root(root_record, root_gate):
        return {
            "profile_name": profile.name,
            "pst_branch_indices": list(branches),
            "refined_tap": list(refined_tap),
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
    taps = tuple(dict.fromkeys((ZERO, refined_tap, *ranked)))
    ac = registration["original_ac_stage"]
    tasks = tuple(
        (
            profile.name,
            profile.bus_load_multipliers,
            branches,
            tap,
            float(ac["time_limit_seconds"]),
            float(ac["relative_gap_tolerance"]),
        )
        for tap in taps
    )
    rows = _parallel_ac(tasks, workers, pool=pool)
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
        if max(abs(value) for value in tap)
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
    candidate_taps = tuple(
        tap
        for tap in dict.fromkeys((refined_tap, *physical_far))
        if _physical(by_tap[tap], gap)
    )
    best_far = min(
        candidate_taps,
        key=lambda tap: (
            float(by_tap[tap]["objective"]),
            tap,
        ),
        default=None,
    )
    best_objective = (
        None if best_far is None else float(by_tap[best_far]["objective"])
    )
    initial_width = (
        None
        if best_objective is None
        else (best_objective - float(floor.floor_value)) / best_objective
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
        "far_tap_selected": (
            best_far is not None
            and max(abs(value) for value in best_far)
            >= int(decision["far_tap_minimum_index"])
        ),
        "initial_root_width": (
            initial_width is not None
            and initial_width <= float(decision["maximum_initial_root_width"])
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
        "profile_name": profile.name,
        "pst_branch_indices": list(branches),
        "refined_tap": list(refined_tap),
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
        "best_far_tap": (
            None if best_far is None else list(best_far)
        ),
        "best_far_objective": best_objective,
        "initial_root_relative_width": initial_width,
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
            "Screen near-base-total case14 corridor transfers for a "
            "zero-infeasible, far-tap, production-root-compatible case."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite fixed-total corridor screen: {output}"
        )
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_SCREEN":
        raise ValueError("case14 fixed-total corridor registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(
                f"registered fixed-total source drifted: {source['path']}"
            )

    network = load_case14_network()
    profiles = _build_profiles(registration, network)
    if len(profiles) > int(registration["profile_family"]["maximum_profiles"]):
        raise ValueError("case14 fixed-total profile count exceeded registration")
    profile_by_name = {profile.name: profile for profile in profiles}
    if len(profile_by_name) != len(profiles):
        raise ValueError("case14 fixed-total profile names are not unique")
    ac = registration["original_ac_stage"]
    placeholder = tuple(case14_cycle_branches()[:4])
    eligible = frozenset(case14_cycle_branches())
    for placement in registration["placement_candidates"]:
        branches = tuple(int(value) for value in placement["pst_branch_indices"])
        rank, _minimum_singular_value = _cycle_projection_metrics(
            branches,
            network,
        )
        if (
            len(branches) != 4
            or len(frozenset(branches)) != 4
            or not frozenset(branches).issubset(eligible)
            or rank < 3
        ):
            raise ValueError(
                f"case14 fixed-total placement is not cycle-valid: {branches}"
            )
    zero_tasks = tuple(
        (
            profile.name,
            profile.bus_load_multipliers,
            placeholder,
            ZERO,
            float(ac["time_limit_seconds"]),
            float(ac["relative_gap_tolerance"]),
        )
        for profile in profiles
    )
    started = time.perf_counter()
    workers = min(int(args.workers), int(ac["workers"]))
    with ProcessPoolExecutor(
        max_workers=workers,
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        zero_rows = _parallel_ac(zero_tasks, workers, pool=pool)
        zero_by_name = {row["profile_name"]: row for row in zero_rows}
        exact_infeasible_profiles = tuple(
            profile
            for profile in profiles
            if _exact_infeasible(zero_by_name[profile.name])
        )
        retained = tuple(
            sorted(
                exact_infeasible_profiles,
                key=lambda profile: (
                    abs(float(profile.load_scale) - 1.0),
                    _profile_metrics(profile, network)[
                        "positive_load_multiplier_ratio"
                    ],
                    _profile_metrics(profile, network)[
                        "maximum_positive_load_multiplier"
                    ],
                    profile.name,
                ),
            )[
                : int(
                    registration["zero_screen"][
                        "maximum_retained_exact_infeasible_profiles"
                    ]
                )
            ]
        )

        placement_specs = tuple(registration["placement_candidates"])
        probe_tasks = []
        probe_metadata = []
        for profile in retained:
            for placement in placement_specs:
                branches = tuple(
                    int(value) for value in placement["pst_branch_indices"]
                )
                dc_seed = _dc_seed_tap(network, profile, branches)
                for tap in _probe_taps(dc_seed):
                    probe_tasks.append(
                        (
                            profile.name,
                            profile.bus_load_multipliers,
                            branches,
                            tap,
                            float(ac["time_limit_seconds"]),
                            float(ac["relative_gap_tolerance"]),
                        )
                    )
                    probe_metadata.append(
                        (profile.name, branches, tap, dc_seed)
                    )
        probe_rows = _parallel_ac(tuple(probe_tasks), workers, pool=pool)
        grouped: dict[
            tuple[str, tuple[int, ...]],
            list[dict[str, object]],
        ] = {}
        dc_seed_by_group = {}
        for metadata, row in zip(probe_metadata, probe_rows):
            profile_name, branches, _tap, dc_seed = metadata
            grouped.setdefault((profile_name, branches), []).append(row)
            dc_seed_by_group[(profile_name, branches)] = dc_seed
        probe_candidates = []
        for (profile_name, branches), rows in grouped.items():
            physical_far = tuple(
                row
                for row in rows
                if _physical(row, float(ac["relative_gap_tolerance"]))
                and max(abs(int(value)) for value in row["tap_vector"]) >= 4
            )
            if not physical_far:
                continue
            best = min(
                physical_far,
                key=lambda row: (
                    float(row["objective"]),
                    tuple(int(value) for value in row["tap_vector"]),
                ),
            )
            probe_candidates.append(
                {
                    "profile_name": profile_name,
                    "pst_branch_indices": list(branches),
                    "dc_seed_tap": (
                        None
                        if dc_seed_by_group[(profile_name, branches)] is None
                        else list(dc_seed_by_group[(profile_name, branches)])
                    ),
                    "best_probe_tap": list(best["tap_vector"]),
                    "best_probe_objective": float(best["objective"]),
                    "physical_far_probe_count": len(physical_far),
                }
            )
        selected_probe_candidates = tuple(
            sorted(
                probe_candidates,
                key=lambda row: (
                    float(row["best_probe_objective"]),
                    -int(row["physical_far_probe_count"]),
                    row["profile_name"],
                    row["pst_branch_indices"],
                ),
            )[
                : int(
                    registration["coordinate_refinement"][
                        "maximum_candidates"
                    ]
                )
            ]
        )
        refinements = []
        for candidate in selected_probe_candidates:
            profile = profile_by_name[candidate["profile_name"]]
            refinements.append(
                {
                    "profile_name": profile.name,
                    **_refine_far_tap(
                        pool=pool,
                        workers=workers,
                        profile=profile,
                        branches=tuple(candidate["pst_branch_indices"]),
                        seed=tuple(candidate["best_probe_tap"]),
                        time_limit=float(ac["time_limit_seconds"]),
                        relative_gap=float(ac["relative_gap_tolerance"]),
                        sweeps=int(
                            registration["coordinate_refinement"]["sweeps"]
                        ),
                    ),
                }
            )
        refined_candidates = tuple(
            row for row in refinements if row["best_far_tap"] is not None
        )
        selected_for_root = tuple(
            sorted(
                refined_candidates,
                key=lambda row: (
                    float(row["best_far_objective"]),
                    row["profile_name"],
                    row["pst_branch_indices"],
                ),
            )[
                : int(registration["root_order_stage"]["maximum_candidates"])
            ]
        )
        root_records = []
        for candidate in selected_for_root:
            profile = profile_by_name[candidate["profile_name"]]
            root_records.append(
                _root_compatibility(
                    pool=pool,
                    workers=workers,
                    registration=registration,
                    profile=profile,
                    branches=tuple(candidate["pst_branch_indices"]),
                    refined_tap=tuple(candidate["best_far_tap"]),
                )
            )

    passing = tuple(row for row in root_records if row["candidate_pass"])
    selected = min(
        passing,
        key=lambda row: (
            float(row["initial_root_relative_width"]),
            int(row["first_physical_far_rank"]),
            -len(row["physical_root_ranked_taps"]),
            row["profile_name"],
            row["pst_branch_indices"],
        ),
        default=None,
    )
    profile_records = {
        profile.name: _profile_metrics(profile, network)
        for profile in profiles
    }
    result = {
        "schema_version": (
            "case14_13tap_zero_optional_fixed_total_corridor_training_v1"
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
        "profile_count": len(profiles),
        "profiles": profile_records,
        "zero_rows": list(zero_rows),
        "exact_zero_infeasible_profile_count": len(
            exact_infeasible_profiles
        ),
        "retained_profile_names": [profile.name for profile in retained],
        "probe_call_count": len(probe_tasks),
        "probe_candidates": probe_candidates,
        "selected_probe_candidates": list(selected_probe_candidates),
        "refinements": refinements,
        "root_compatibility_records": root_records,
        "selected_candidate": selected,
        "worker_failure_count": sum(
            row["worker_error"] is not None
            for row in (*zero_rows, *probe_rows)
        )
        + sum(
            row["worker_error"] is not None
            for refinement in refinements
            for row in refinement["ac_rows"]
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
            "profile_count": result["profile_count"],
            "exact_zero_infeasible_profile_count": (
                result["exact_zero_infeasible_profile_count"]
            ),
            "retained_profile_names": result["retained_profile_names"],
            "probe_call_count": result["probe_call_count"],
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
