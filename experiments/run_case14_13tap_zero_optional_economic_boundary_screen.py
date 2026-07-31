#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

from experiments.run_case14_13tap_congestion_training import (
    _cycle_projection_metrics,
    _parallel_ac,
)
from experiments.run_case14_13tap_zero_infeasible_root_compatibility_atlas_v2 import (
    _production_rank_root_master_taps,
)
from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    ZERO,
    _maximum_loading,
    _physical,
    _root_record,
)
from experiments.run_case14_13tap_zero_optional_fixed_total_corridor_screen import (
    _dc_seed_tap,
    _probe_taps,
    _strict_root,
)
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    case14_cycle_branches,
    load_case14_network,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_optional_economic_boundary_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_optional_economic_boundary_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _finite_lower_bound(row: dict[str, object]) -> float | None:
    value = row.get("lower_bound")
    if value is None:
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def _relative_improvement(
    comparator: float | None,
    candidate: float | None,
) -> float | None:
    if comparator is None or candidate is None or comparator <= 0.0:
        return None
    return (float(comparator) - float(candidate)) / float(comparator)


def _root_compatibility(
    *,
    pool,
    registration: dict[str, object],
    profile,
    branches: tuple[int, ...],
    training_far_tap: tuple[int, ...],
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
            profile.name,
            profile.bus_load_multipliers,
            branches,
            tap,
            float(ac["time_limit_seconds"]),
            float(ac["relative_gap_tolerance"]),
        )
        for tap in taps
    )
    rows = _parallel_ac(tasks, int(ac["workers"]), pool=pool)
    by_tap = {
        tuple(int(value) for value in row["tap_vector"]): row
        for row in rows
    }
    gap = float(ac["relative_gap_tolerance"])
    zero = by_tap[ZERO]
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
    zero_objective = (
        float(zero["objective"]) if _physical(zero, gap) else None
    )
    zero_lower = _finite_lower_bound(zero)
    far_objective = (
        None if best_far is None else float(by_tap[best_far]["objective"])
    )
    improvement = _relative_improvement(zero_objective, far_objective)
    conservative_margin = (
        None
        if zero_lower is None or far_objective is None
        else zero_lower - far_objective
    )
    root_width = (
        None
        if far_objective is None
        else (far_objective - float(floor.floor_value)) / far_objective
    )
    loading = (
        None
        if best_far is None
        else _maximum_loading(study.network, by_tap[best_far])
    )
    gen2_reduction = (
        None
        if best_far is None or not zero.get("pg_mw")
        else float(zero["pg_mw"][1])
        - float(by_tap[best_far]["pg_mw"][1])
    )
    decision = registration["decision_gate"]
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    checks = {
        "strict_root": True,
        "zero_original_ac": _physical(zero, gap),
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
        "far_tap_improves_zero": (
            improvement is not None
            and improvement
            >= float(decision["minimum_far_over_zero_improvement"])
        ),
        "zero_lower_exceeds_far_upper": (
            conservative_margin is not None and conservative_margin > 0.0
        ),
        "expensive_generation_reduced": (
            gen2_reduction is not None
            and gen2_reduction
            >= float(decision["minimum_expensive_generation_reduction_mw"])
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
        "profile_name": profile.name,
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
        "zero_objective": zero_objective,
        "zero_lower_bound": zero_lower,
        "best_far_objective": far_objective,
        "far_over_zero_improvement": improvement,
        "conservative_zero_lower_minus_far_upper": conservative_margin,
        "expensive_generation_reduction_mw": gen2_reduction,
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
            "Screen low-total case14 economic-congestion boundaries for a "
            "far-tap, production-root-compatible case."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite economic boundary screen: {output}"
        )
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_SCREEN":
        raise ValueError("case14 economic boundary registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(
                f"registered economic-boundary source drifted: {source['path']}"
            )

    source_spec = registration["source_training_artifact"]
    source = json.loads(
        (ROOT / source_spec["path"]).read_text(encoding="utf-8")
    )
    if (
        source["status"] != "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
        or source["screen_result"] != "NO_GO"
        or source["claim_scope"]
        != (
            "TRAINING_CASE_DESIGN_ONLY_NOT_FORMAL_TRUTH_"
            "NOT_KOCUK_LUO_CLOSURE"
        )
    ):
        raise ValueError("case14 economic-boundary source drifted")

    network = load_case14_network()
    zero_by_name = {
        row["profile_name"]: row for row in source["zero_rows"]
    }
    selection = registration["source_selection"]
    eligible_profiles = tuple(
        name
        for name, row in zero_by_name.items()
        if row["physical_status"] == "PASS"
        and row["worker_error"] is None
        and row["relative_gap"] is not None
        and float(row["relative_gap"])
        <= float(registration["original_ac_stage"]["relative_gap_tolerance"])
        and row.get("pg_mw")
        and float(row["pg_mw"][1])
        >= float(selection["minimum_expensive_generation_mw"])
    )
    selected_profile_names = tuple(
        sorted(
            eligible_profiles,
            key=lambda name: (
                float(zero_by_name[name]["objective"]),
                -float(zero_by_name[name]["pg_mw"][1]),
                name,
            ),
        )[: int(selection["maximum_profiles"])]
    )
    profiles = tuple(
        SimpleNamespace(
            name=name,
            bus_load_multipliers=tuple(
                float(value)
                for value in source["profiles"][name][
                    "bus_load_multipliers"
                ]
            ),
        )
        for name in selected_profile_names
    )
    profile_by_name = {profile.name: profile for profile in profiles}

    placements = tuple(
        tuple(int(value) for value in row["pst_branch_indices"])
        for row in registration["placement_candidates"]
    )
    eligible_branches = frozenset(case14_cycle_branches())
    for branches in placements:
        rank, _minimum_singular_value = _cycle_projection_metrics(
            branches,
            network,
        )
        if (
            len(branches) != 4
            or len(frozenset(branches)) != 4
            or not frozenset(branches).issubset(eligible_branches)
            or rank < int(registration["pst"]["minimum_cycle_projection_rank"])
        ):
            raise ValueError(f"invalid economic-boundary placement: {branches}")

    ac = registration["original_ac_stage"]
    probe_tasks = []
    probe_metadata = []
    for profile in profiles:
        for branches in placements:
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
                probe_metadata.append((profile.name, branches, tap, dc_seed))

    started = time.perf_counter()
    workers = min(int(args.workers), int(ac["workers"]))
    with ProcessPoolExecutor(
        max_workers=workers,
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        probe_rows = _parallel_ac(tuple(probe_tasks), workers, pool=pool)
        grouped: dict[
            tuple[str, tuple[int, ...]],
            list[dict[str, object]],
        ] = {}
        dc_seed_by_group = {}
        for metadata, row in zip(probe_metadata, probe_rows):
            name, branches, _tap, dc_seed = metadata
            grouped.setdefault((name, branches), []).append(row)
            dc_seed_by_group[(name, branches)] = dc_seed

        probe_records = []
        decision = registration["decision_gate"]
        for (name, branches), rows in grouped.items():
            zero = zero_by_name[name]
            physical_far = tuple(
                row
                for row in rows
                if _physical(
                    row,
                    float(ac["relative_gap_tolerance"]),
                )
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
            zero_objective = float(zero["objective"])
            zero_lower = _finite_lower_bound(zero)
            far_objective = (
                None if best is None else float(best["objective"])
            )
            improvement = _relative_improvement(
                zero_objective,
                far_objective,
            )
            margin = (
                None
                if zero_lower is None or far_objective is None
                else zero_lower - far_objective
            )
            study = apply_bus_load_multipliers(
                build_case14_study(branches),
                profile_by_name[name].bus_load_multipliers,
            )
            loading = (
                None
                if best is None
                else _maximum_loading(study.network, best)
            )
            gen2_reduction = (
                None
                if best is None
                else float(zero["pg_mw"][1]) - float(best["pg_mw"][1])
            )
            checks = {
                "physical_far_exists": best is not None,
                "far_improvement": (
                    improvement is not None
                    and improvement
                    >= float(decision["minimum_far_over_zero_improvement"])
                ),
                "conservative_value": margin is not None and margin > 0.0,
                "expensive_generation_reduced": (
                    gen2_reduction is not None
                    and gen2_reduction
                    >= float(
                        decision["minimum_expensive_generation_reduction_mw"]
                    )
                ),
                "material_loading": (
                    loading is not None
                    and loading >= float(decision["minimum_loading_ratio"])
                ),
            }
            probe_records.append({
                "profile_name": name,
                "pst_branch_indices": list(branches),
                "dc_seed_tap": (
                    None
                    if dc_seed_by_group[(name, branches)] is None
                    else list(dc_seed_by_group[(name, branches)])
                ),
                "zero_objective": zero_objective,
                "zero_lower_bound": zero_lower,
                "zero_expensive_generation_mw": float(zero["pg_mw"][1]),
                "physical_far_count": len(physical_far),
                "best_far_tap": (
                    None if best is None else list(best["tap_vector"])
                ),
                "best_far_objective": far_objective,
                "far_over_zero_improvement": improvement,
                "conservative_zero_lower_minus_far_upper": margin,
                "expensive_generation_reduction_mw": gen2_reduction,
                "best_far_maximum_loading_ratio": loading,
                "checks": checks,
                "training_probe_pass": all(checks.values()),
            })

        passing_probes = tuple(
            row for row in probe_records if row["training_probe_pass"]
        )
        selected_for_root = tuple(
            sorted(
                passing_probes,
                key=lambda row: (
                    -float(row["far_over_zero_improvement"]),
                    -float(row["conservative_zero_lower_minus_far_upper"]),
                    float(row["best_far_objective"]),
                    row["profile_name"],
                    row["pst_branch_indices"],
                ),
            )[
                : int(registration["root_order_stage"]["maximum_candidates"])
            ]
        )
        root_records = []
        for row in selected_for_root:
            root_records.append(
                _root_compatibility(
                    pool=pool,
                    registration=registration,
                    profile=profile_by_name[row["profile_name"]],
                    branches=tuple(row["pst_branch_indices"]),
                    training_far_tap=tuple(row["best_far_tap"]),
                )
            )

    passing_root = tuple(
        row for row in root_records if row["candidate_pass"]
    )
    selected = min(
        passing_root,
        key=lambda row: (
            float(row["initial_root_relative_width"]),
            -float(row["far_over_zero_improvement"]),
            int(row["first_physical_far_rank"]),
            row["profile_name"],
            row["pst_branch_indices"],
        ),
        default=None,
    )
    result = {
        "schema_version": (
            "case14_13tap_zero_optional_economic_boundary_training_v1"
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
        "source_training_artifact": source_spec,
        "source_eligible_profile_names": list(eligible_profiles),
        "selected_profile_names": list(selected_profile_names),
        "selected_profile_records": {
            name: source["profiles"][name] for name in selected_profile_names
        },
        "zero_rows": {
            name: zero_by_name[name] for name in selected_profile_names
        },
        "pst": registration["pst"],
        "probe_call_count": len(probe_tasks),
        "probe_records": probe_records,
        "root_compatibility_records": root_records,
        "selected_candidate": selected,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in probe_rows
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
            "selected_profile_names": result["selected_profile_names"],
            "probe_call_count": result["probe_call_count"],
            "passing_probe_count": len(passing_probes),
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
