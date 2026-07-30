#!/usr/bin/env python3
from __future__ import annotations

import collections
import hashlib
import json
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (
    REPOSITORY_ROOT,
    REPOSITORY_ROOT / "src",
    REPOSITORY_ROOT / "experiments",
):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.case14_dc_congestion_support import solve_dc_opf
from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    _sha256,
    build_bridge_study,
)
from experiments.run_case39_pst3_13tap_dc_admission import (
    _coordinate_descent,
    _cycle_projection,
    _greedy_placement,
    _phase_bounds,
    _placement_condition,
    _relative_improvement,
    _rounded_taps,
)
from pst_decomp.case14_congestion_protocol import (
    build_structured_pressure_profiles,
)
from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_greedy_congestion_dc_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_greedy_congestion_dc_training_v1.json"
)


def _profiles(registration, network) -> tuple[dict[str, object], ...]:
    design = registration["profile_design"]
    rows = []
    for target_index, target in enumerate(design["target_bus_sets"]):
        profiles = build_structured_pressure_profiles(
            network,
            load_scales=tuple(design["load_scales"]),
            redistribution_amplitudes=tuple(
                design["redistribution_amplitudes"]
            ),
            target_bus_sets=(tuple(target),),
        )
        expected = (
            len(design["load_scales"])
            * len(design["redistribution_amplitudes"])
        )
        if len(profiles) != expected:
            raise ValueError(
                f"case14 greedy profile count drifted: target {target_index}"
            )
        for profile in profiles:
            amplitude = next(
                float(value)
                for value in design["redistribution_amplitudes"]
                if f"amp{float(value):.4f}" in profile.name
            )
            rows.append({
                "profile_id": (
                    f"target{target_index:02d}__{profile.name}"
                ),
                "target_bus_ids": list(target),
                "load_scale": float(profile.load_scale),
                "redistribution_amplitude": amplitude,
                "bus_load_multipliers": list(
                    profile.bus_load_multipliers
                ),
                "factor_sha256": profile.factor_sha256,
            })
    if len(rows) != int(design["profile_count"]):
        raise ValueError("case14 greedy total profile count drifted")
    return tuple(rows)


def _candidate_key(row: dict[str, object]) -> tuple[object, ...]:
    return (
        -float(row["fixed_dc_relative_improvement"] or 0.0),
        -float(row["fixed_cheap_generation_gain_mw"] or 0.0),
        -float(row["fixed_dc_maximum_loading_ratio"]),
        -float(row["cycle_projection_minimum_singular_value"]),
        float(row["load_scale"]),
        float(row["redistribution_amplitude"]),
        row["profile_id"],
        tuple(row["pst_branch_indices"]),
        tuple(row["far_tap_vector"]),
    )


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            f"refusing to overwrite case14 greedy DC result: {OUTPUT}"
        )
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_GREEDY_DC_ADMISSION":
        raise ValueError("case14 greedy DC registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 greedy DC source drifted: {source['path']}"
            )

    network = build_bridge_study((4, 8, 12)).network
    physical = registration["physical_scope"]
    eligible = tuple(physical["eligible_cycle_branch_indices"])
    if eligible != tuple(
        index
        for index in eligible
        if index < len(network.branches)
        and network.branches[index].status > 0
    ):
        raise ValueError("case14 greedy eligible branches drifted")
    projection = _cycle_projection(network)
    all_cycle_bounds = _phase_bounds(eligible)
    gate = registration["dc_stage"]
    forbidden = {
        tuple(int(value) for value in row)
        for row in gate["forbidden_exact_placements"]
    }
    generator_position = {
        generator.bus_id: index
        for index, generator in enumerate(network.generators)
    }
    cheap_index = generator_position[1]
    expensive_index = generator_position[2]
    cheap_maximum = float(network.generators[cheap_index].pmax_mw)

    counters = collections.Counter()
    diagnostics = []
    passing = []
    started = time.perf_counter()
    for profile in _profiles(registration, network):
        factors = tuple(profile["bus_load_multipliers"])
        counters["profile_count"] += 1
        zero = solve_dc_opf(network, factors)
        counters["dc_solve_count"] += 1
        all_cycle = solve_dc_opf(
            network,
            factors,
            phase_bounds_deg=all_cycle_bounds,
        )
        counters["dc_solve_count"] += 1
        zero_feasible = zero.status == "OPTIMAL"
        zero_infeasible = zero.status == "INFEASIBLE"
        all_cycle_feasible = all_cycle.status == "OPTIMAL"
        zero_cheap = (
            float(zero.generation_mw[cheap_index])
            if zero_feasible
            else None
        )
        zero_expensive = (
            float(zero.generation_mw[expensive_index])
            if zero_feasible
            else None
        )
        all_cycle_cheap = (
            float(all_cycle.generation_mw[cheap_index])
            if all_cycle_feasible
            else None
        )
        all_cycle_improvement = (
            _relative_improvement(zero.objective, all_cycle.objective)
            if zero_feasible and all_cycle_feasible
            else None
        )
        all_cycle_cheap_gain = (
            all_cycle_cheap - zero_cheap
            if zero_cheap is not None and all_cycle_cheap is not None
            else None
        )
        preliminary_mode = (
            "ZERO_INFEASIBLE_CONTINUOUS_RESTORATION"
            if zero_infeasible and all_cycle_feasible
            else "ZERO_FEASIBLE_CONTINUOUS_VALUE"
            if (
                zero_feasible
                and all_cycle_feasible
                and all_cycle_improvement is not None
                and all_cycle_improvement
                >= float(
                    gate[
                        "minimum_preliminary_all_cycle_relative_improvement"
                    ]
                )
                and zero_expensive is not None
                and zero_expensive
                >= float(
                    gate[
                        "minimum_preliminary_expensive_generation_mw"
                    ]
                )
                and zero_cheap is not None
                and cheap_maximum - zero_cheap
                >= float(
                    gate[
                        "minimum_preliminary_cheap_generation_headroom_mw"
                    ]
                )
                and all_cycle_cheap_gain is not None
                and all_cycle_cheap_gain
                >= float(
                    gate[
                        "minimum_preliminary_cheap_generation_gain_mw"
                    ]
                )
            )
            else "NO_PRELIMINARY_SIGNAL"
        )
        diagnostic = {
            **profile,
            "zero_dc_status": zero.status,
            "all_cycle_dc_status": all_cycle.status,
            "zero_dc_objective": (
                float(zero.objective) if zero_feasible else None
            ),
            "zero_cheap_generation_mw": zero_cheap,
            "zero_expensive_generation_mw": zero_expensive,
            "all_cycle_dc_objective": (
                float(all_cycle.objective)
                if all_cycle_feasible
                else None
            ),
            "all_cycle_relative_improvement": all_cycle_improvement,
            "all_cycle_cheap_generation_gain_mw": all_cycle_cheap_gain,
            "preliminary_mode": preliminary_mode,
            "greedy_evaluated": False,
            "candidate_pass": False,
        }
        if preliminary_mode == "NO_PRELIMINARY_SIGNAL":
            diagnostics.append(diagnostic)
            continue
        counters["preliminary_signal_count"] += 1

        branches, continuous_three, greedy_solves = _greedy_placement(
            network,
            factors,
            eligible,
            projection,
            int(gate["greedy_pst_count"]),
        )
        counters["dc_solve_count"] += greedy_solves
        if continuous_three is None or len(branches) != 3:
            diagnostics.append({
                **diagnostic,
                "greedy_evaluated": True,
                "greedy_status": "NO_FULL_RANK_PLACEMENT",
            })
            continue
        initial_taps = _rounded_taps(continuous_three, branches)
        taps, fixed, local_solves = _coordinate_descent(
            network,
            factors,
            branches,
            initial_taps,
            int(gate["coordinate_descent_sweeps"]),
        )
        counters["dc_solve_count"] += local_solves
        rank, sigma = _placement_condition(projection, branches)
        fixed_feasible = fixed.status == "OPTIMAL"
        fixed_improvement = (
            _relative_improvement(zero.objective, fixed.objective)
            if zero_feasible and fixed_feasible
            else None
        )
        fixed_cheap_gain = (
            float(fixed.generation_mw[cheap_index]) - zero_cheap
            if zero_cheap is not None and fixed_feasible
            else None
        )
        mode = (
            "ZERO_INFEASIBLE_FIXED_RESTORATION"
            if zero_infeasible and fixed_feasible
            else "ZERO_FEASIBLE_FIXED_VALUE"
            if (
                zero_feasible
                and fixed_feasible
                and fixed_improvement is not None
                and fixed_improvement
                >= float(gate["minimum_fixed_relative_improvement"])
                and fixed_cheap_gain is not None
                and fixed_cheap_gain
                >= float(gate["minimum_fixed_cheap_generation_gain_mw"])
            )
            else "NO_FIXED_SIGNAL"
        )
        placement_forbidden = tuple(branches) in forbidden
        candidate_pass = (
            mode != "NO_FIXED_SIGNAL"
            and rank == int(physical["required_cycle_projection_rank"])
            and sigma
            >= float(gate["minimum_cycle_projection_singular_value"])
            and not placement_forbidden
            and max(abs(value) for value in taps)
            >= int(gate["far_tap_minimum_index"])
            and sum(int(value != 0) for value in taps)
            >= int(gate["minimum_active_devices"])
            and float(fixed.maximum_loading_ratio)
            >= float(gate["minimum_fixed_loading_ratio"])
        )
        row = {
            **diagnostic,
            "greedy_evaluated": True,
            "greedy_status": "OPTIMAL" if fixed_feasible else fixed.status,
            "pst_branch_indices": list(branches),
            "pst_branch_endpoints": [
                [
                    network.branches[index].from_bus,
                    network.branches[index].to_bus,
                ]
                for index in branches
            ],
            "cycle_projection_rank": rank,
            "cycle_projection_minimum_singular_value": sigma,
            "continuous_three_pst_shifts_degrees": [
                [int(branch), float(shift)]
                for branch, shift in continuous_three.pst_shift_deg
            ],
            "initial_rounded_tap_vector": list(initial_taps),
            "far_tap_vector": list(taps),
            "fixed_dc_status": fixed.status,
            "fixed_dc_objective": (
                float(fixed.objective) if fixed_feasible else None
            ),
            "fixed_dc_relative_improvement": fixed_improvement,
            "fixed_cheap_generation_gain_mw": fixed_cheap_gain,
            "fixed_dc_maximum_loading_ratio": (
                float(fixed.maximum_loading_ratio)
                if fixed_feasible
                else None
            ),
            "fixed_mode": mode,
            "placement_forbidden": placement_forbidden,
            "candidate_pass": candidate_pass,
        }
        diagnostics.append(row)
        if candidate_pass:
            counters["passing_candidate_count"] += 1
            passing.append(row)

    if counters["dc_solve_count"] > int(gate["maximum_dc_solve_count"]):
        raise ValueError("case14 greedy DC solve budget drifted")
    retained = sorted(passing, key=_candidate_key)[
        : int(gate["retained_candidate_limit"])
    ]
    status = (
        "GO_PREREGISTER_ORIGINAL_AC_ROOT_GATE"
        if retained
        else "NO_GO_PARTIAL_NOT_CLOSURE"
    )
    result = {
        "schema_version": (
            "case14_pst3_13tap_greedy_congestion_dc_training_v1"
        ),
        "status": status,
        "claim_scope": (
            "TRAINING_ONLY_DC_CASE_DESIGN_NOT_AC_NOT_KOCUK_LUO_CLOSURE"
        ),
        "research_question": registration["research_question"],
        "physical_scope": physical,
        "pst": registration["pst"],
        "profile_design": registration["profile_design"],
        "counters": dict(sorted(counters.items())),
        "profile_diagnostics": diagnostics,
        "retained_candidates": retained,
        "strict_root_call_count": 0,
        "original_ac_call_count": 0,
        "master_call_count": 0,
        "b2_call_count": 0,
        "cartesian_domain_materialized": False,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "runtime_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": hashlib.sha256(raw).hexdigest(),
        "next_action": (
            registration["decision_gate"]["go"]
            if retained
            else registration["decision_gate"]["no_go"]
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": status,
        "profile_count": counters["profile_count"],
        "dc_solve_count": counters["dc_solve_count"],
        "preliminary_signal_count": counters["preliminary_signal_count"],
        "passing_candidate_count": counters["passing_candidate_count"],
        "retained_candidates": [
            {
                "profile_id": row["profile_id"],
                "pst_branch_indices": row["pst_branch_indices"],
                "far_tap_vector": row["far_tap_vector"],
                "fixed_mode": row["fixed_mode"],
                "fixed_dc_relative_improvement": row[
                    "fixed_dc_relative_improvement"
                ],
                "fixed_cheap_generation_gain_mw": row[
                    "fixed_cheap_generation_gain_mw"
                ],
                "fixed_dc_maximum_loading_ratio": row[
                    "fixed_dc_maximum_loading_ratio"
                ],
            }
            for row in retained
        ],
        "runtime_seconds": result["runtime_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if retained else 2


if __name__ == "__main__":
    raise SystemExit(main())
