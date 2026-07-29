#!/usr/bin/env python3
from __future__ import annotations

import collections
import hashlib
import json
import math
import time
from pathlib import Path

import numpy as np

from case14_dc_congestion_support import solve_dc_opf
from pst_decomp.case14_congestion_protocol import (
    build_structured_pressure_profiles,
    non_load_case_fingerprint,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import cycle_branch_indices


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case39_pst3_13tap_dc_admission_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case39_pst3_13tap_dc_admission_v1.json"
)
CASE_PATH = ROOT / "data/pglib/v23.07/pglib_opf_case39_epri.m"
TAPS = tuple(range(-6, 7))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_DC_ADMISSION":
        raise ValueError("case39 DC admission is not frozen")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case39 frozen source drifted: {path}")
    return registration, hashlib.sha256(raw).hexdigest()


def _generator_linear_costs(network) -> tuple[tuple[float, int], ...]:
    rows = []
    for generator, cost in zip(
        network.generators,
        network.generator_costs[: len(network.generators)],
    ):
        if (
            cost.model != 2
            or len(cost.coefficients) != 3
            or abs(float(cost.coefficients[0])) > 1e-12
        ):
            raise ValueError("case39 DC admission requires linear costs")
        rows.append((float(cost.coefficients[1]), int(generator.bus_id)))
    return tuple(sorted(rows, key=lambda row: (-row[0], row[1])))


def _graph_distances(network, source_bus: int) -> dict[int, int]:
    adjacency: dict[int, list[int]] = collections.defaultdict(list)
    for branch in network.branches:
        if branch.status <= 0:
            continue
        adjacency[branch.from_bus].append(branch.to_bus)
        adjacency[branch.to_bus].append(branch.from_bus)
    distances = {int(source_bus): 0}
    queue = collections.deque([int(source_bus)])
    while queue:
        current = queue.popleft()
        for neighbor in sorted(adjacency[current]):
            if neighbor not in distances:
                distances[neighbor] = distances[current] + 1
                queue.append(neighbor)
    return distances


def _target_sets(network, registration) -> tuple[dict[str, object], ...]:
    design = registration["profile_design"]
    positive_load_buses = frozenset(
        int(bus.bus_id) for bus in network.buses if bus.pd_mw > 0.0
    )
    expensive = _generator_linear_costs(network)[
        : int(design["expensive_generator_count"])
    ]
    unique: dict[tuple[int, ...], dict[str, object]] = {}
    for marginal_cost, generator_bus in expensive:
        distances = _graph_distances(network, generator_bus)
        for radius in design["hop_radii"]:
            target = tuple(sorted(
                bus_id
                for bus_id in positive_load_buses
                if distances[bus_id] <= int(radius)
            ))
            if not target or frozenset(target) == positive_load_buses:
                continue
            unique.setdefault(target, {
                "target_bus_set": list(target),
                "source_generator_bus": generator_bus,
                "source_generator_linear_cost": marginal_cost,
                "hop_radius": int(radius),
            })
    return tuple(
        unique[key]
        for key in sorted(
            unique,
            key=lambda target: (
                unique[target]["source_generator_bus"],
                unique[target]["hop_radius"],
                target,
            ),
        )
    )


def _profiles(network, registration) -> tuple[dict[str, object], ...]:
    design = registration["profile_design"]
    rows = []
    for target_index, target in enumerate(_target_sets(network, registration)):
        for scale in design["load_scales"]:
            for amplitude in design["redistribution_amplitudes"]:
                try:
                    profile = build_structured_pressure_profiles(
                        network,
                        load_scales=(float(scale),),
                        redistribution_amplitudes=(float(amplitude),),
                        target_bus_sets=(target["target_bus_set"],),
                    )[0]
                except (IndexError, ValueError):
                    continue
                rows.append({
                    "profile_id": (
                        f"g{target['source_generator_bus']}_"
                        f"r{target['hop_radius']}_"
                        f"s{float(scale):.3f}_a{float(amplitude):.3f}"
                    ),
                    **target,
                    "load_scale": float(scale),
                    "redistribution_amplitude": float(amplitude),
                    "bus_load_multipliers": list(
                        profile.bus_load_multipliers
                    ),
                    "factor_sha256": profile.factor_sha256,
                })
    return tuple(rows)


def _cycle_projection(network) -> np.ndarray:
    positions = {
        bus.bus_id: index for index, bus in enumerate(network.buses)
    }
    incidence = np.zeros(
        (len(network.buses) - 1, len(network.branches)),
        dtype=float,
    )
    for index, branch in enumerate(network.branches):
        left = positions[branch.from_bus]
        right = positions[branch.to_bus]
        if left > 0:
            incidence[left - 1, index] = 1.0
        if right > 0:
            incidence[right - 1, index] = -1.0
    return (
        np.eye(len(network.branches))
        - incidence.T
        @ np.linalg.pinv(incidence @ incidence.T)
        @ incidence
    )


def _placement_condition(
    projection: np.ndarray,
    branches: tuple[int, ...],
) -> tuple[int, float]:
    columns = projection[:, branches]
    singular = np.linalg.svd(columns, compute_uv=False)
    positive = tuple(float(value) for value in singular if value > 1e-9)
    return int(np.linalg.matrix_rank(columns, tol=1e-9)), min(
        positive,
        default=0.0,
    )


def _phase_bounds(
    branches: tuple[int, ...],
    taps: tuple[int, ...] | None = None,
) -> dict[int, tuple[float, float]]:
    if taps is None:
        return {branch: (-15.0, 15.0) for branch in branches}
    return {
        branch: (2.5 * tap, 2.5 * tap)
        for branch, tap in zip(branches, taps)
    }


def _relative_improvement(
    baseline_objective: float,
    candidate_objective: float,
) -> float:
    return (
        float(baseline_objective) - float(candidate_objective)
    ) / abs(float(baseline_objective))


def _greedy_placement(
    network,
    factors,
    eligible: tuple[int, ...],
    projection: np.ndarray,
    pst_count: int,
) -> tuple[tuple[int, ...], object, int]:
    selected: tuple[int, ...] = ()
    solve_count = 0
    final_solution = None
    for stage in range(pst_count):
        candidates = []
        for branch in eligible:
            if branch in selected:
                continue
            trial = tuple(sorted((*selected, branch)))
            rank, sigma = _placement_condition(projection, trial)
            if rank != stage + 1 or sigma <= 1e-9:
                continue
            solution = solve_dc_opf(
                network,
                factors,
                phase_bounds_deg=_phase_bounds(trial),
            )
            solve_count += 1
            if solution.status == "OPTIMAL":
                candidates.append((
                    float(solution.objective),
                    -sigma,
                    trial,
                    solution,
                ))
        if not candidates:
            return (), None, solve_count
        _objective, _condition, selected, final_solution = min(candidates)
    return selected, final_solution, solve_count


def _rounded_taps(solution, branches: tuple[int, ...]) -> tuple[int, ...]:
    shifts = dict(solution.pst_shift_deg)
    return tuple(
        max(-6, min(6, int(round(float(shifts[branch]) / 2.5))))
        for branch in branches
    )


def _coordinate_descent(
    network,
    factors,
    branches: tuple[int, ...],
    initial_taps: tuple[int, ...],
    sweeps: int,
) -> tuple[tuple[int, ...], object, int]:
    taps = initial_taps
    incumbent = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg=_phase_bounds(branches, taps),
    )
    solve_count = 1
    if incumbent.status != "OPTIMAL":
        return taps, incumbent, solve_count
    for _sweep in range(sweeps):
        changed = False
        for coordinate in range(len(taps)):
            rows = []
            for value in TAPS:
                trial = list(taps)
                trial[coordinate] = value
                trial_tuple = tuple(trial)
                solution = solve_dc_opf(
                    network,
                    factors,
                    phase_bounds_deg=_phase_bounds(
                        branches,
                        trial_tuple,
                    ),
                )
                solve_count += 1
                if solution.status == "OPTIMAL":
                    rows.append((
                        float(solution.objective),
                        trial_tuple,
                        solution,
                    ))
            if not rows:
                continue
            _objective, trial_taps, trial_solution = min(rows)
            if float(trial_solution.objective) + 1e-9 < float(
                incumbent.objective
            ):
                taps = trial_taps
                incumbent = trial_solution
                changed = True
        if not changed:
            break
    return taps, incumbent, solve_count


def _candidate_key(row: dict[str, object]) -> tuple[object, ...]:
    return (
        -float(row["fixed_dc_relative_improvement"]),
        -float(row["fixed_dc_maximum_loading_ratio"]),
        -float(row["cycle_projection_minimum_singular_value"]),
        float(row["load_scale"]),
        float(row["redistribution_amplitude"]),
        row["profile_id"],
        tuple(row["pst_branch_indices"]),
        tuple(row["far_tap_vector"]),
    )


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite case39 result: {OUTPUT}")
    network = load_pglib_case(CASE_PATH)
    if (
        network.source_sha256 != registration["network"]["source_sha256"]
        or non_load_case_fingerprint(network)
        != registration["network"]["non_load_case_fingerprint"]
    ):
        raise ValueError("case39 network identity drifted")

    profiles = _profiles(network, registration)
    design = registration["dc_screen"]
    eligible = tuple(cycle_branch_indices(network))
    projection = _cycle_projection(network)
    all_cycle_bounds = _phase_bounds(eligible)
    counters = collections.Counter()
    retained = []
    started = time.perf_counter()

    for profile in profiles:
        counters["profile_count"] += 1
        factors = tuple(profile["bus_load_multipliers"])
        zero = solve_dc_opf(network, factors)
        counters["dc_solve_count"] += 1
        if zero.status != "OPTIMAL":
            counters["zero_dc_infeasible_count"] += 1
            continue
        counters["zero_dc_feasible_count"] += 1
        continuous_all = solve_dc_opf(
            network,
            factors,
            phase_bounds_deg=all_cycle_bounds,
        )
        counters["dc_solve_count"] += 1
        if continuous_all.status != "OPTIMAL":
            continue
        continuous_all_improvement = _relative_improvement(
            zero.objective,
            continuous_all.objective,
        )
        if continuous_all_improvement < float(
            design["minimum_all_cycle_relative_improvement"]
        ):
            continue
        counters["all_cycle_gate_count"] += 1

        branches, continuous_three, greedy_solves = _greedy_placement(
            network,
            factors,
            eligible,
            projection,
            int(registration["pst"]["count"]),
        )
        counters["dc_solve_count"] += greedy_solves
        if continuous_three is None:
            continue
        continuous_three_improvement = _relative_improvement(
            zero.objective,
            continuous_three.objective,
        )
        if continuous_three_improvement < float(
            design["minimum_three_pst_continuous_relative_improvement"]
        ):
            continue
        counters["three_pst_continuous_gate_count"] += 1

        taps, fixed, local_solves = _coordinate_descent(
            network,
            factors,
            branches,
            _rounded_taps(continuous_three, branches),
            int(design["coordinate_descent_sweeps"]),
        )
        counters["dc_solve_count"] += local_solves
        counters["coordinate_tap_vectors_evaluated"] += local_solves
        if fixed.status != "OPTIMAL":
            continue
        rank, sigma = _placement_condition(projection, branches)
        fixed_improvement = _relative_improvement(
            zero.objective,
            fixed.objective,
        )
        if (
            rank != int(registration["pst"]["count"])
            or sigma
            < float(design["minimum_cycle_projection_singular_value"])
            or max(abs(value) for value in taps)
            < int(design["far_tap_minimum_index"])
            or fixed_improvement
            < float(design["minimum_fixed_dc_relative_improvement"])
            or float(fixed.maximum_loading_ratio)
            < float(design["minimum_fixed_dc_loading_ratio"])
        ):
            continue
        counters["passing_candidate_count"] += 1
        retained.append({
            **profile,
            "pst_branch_indices": list(branches),
            "pst_endpoints": [
                [
                    network.branches[index].from_bus,
                    network.branches[index].to_bus,
                ]
                for index in branches
            ],
            "cycle_projection_rank": rank,
            "cycle_projection_minimum_singular_value": sigma,
            "far_tap_vector": list(taps),
            "far_shift_degrees": [2.5 * value for value in taps],
            "zero_dc_objective": zero.objective,
            "zero_dc_maximum_loading_ratio": zero.maximum_loading_ratio,
            "all_cycle_continuous_dc_objective": continuous_all.objective,
            "all_cycle_continuous_relative_improvement": (
                continuous_all_improvement
            ),
            "three_pst_continuous_dc_objective": (
                continuous_three.objective
            ),
            "three_pst_continuous_relative_improvement": (
                continuous_three_improvement
            ),
            "three_pst_continuous_shifts_degrees": [
                [int(branch), float(shift)]
                for branch, shift in continuous_three.pst_shift_deg
            ],
            "fixed_dc_objective": fixed.objective,
            "fixed_dc_relative_improvement": fixed_improvement,
            "fixed_dc_maximum_loading_ratio": fixed.maximum_loading_ratio,
            "generation_change_mw": [
                float(candidate - baseline)
                for baseline, candidate in zip(
                    zero.generation_mw,
                    fixed.generation_mw,
                )
            ],
        })

    retained_limit = int(design["retained_candidate_limit"])
    retained = sorted(retained, key=_candidate_key)[:retained_limit]
    status = (
        "GO_PREREGISTER_ORIGINAL_AC"
        if retained
        else "NO_GO_PARTIAL_NOT_CLOSURE"
    )
    payload = {
        "schema_version": "case39_pst3_13tap_dc_admission_v1",
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_DC_CASE_DESIGN_NOT_AC_NOT_OPTIMIZATION_TRUTH"
        ),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "network": {
            "case": network.name,
            "dataset_version": network.dataset_version,
            "source_sha256": network.source_sha256,
            "bus_count": len(network.buses),
            "branch_count": len(network.branches),
            "cycle_rank": network.cycle_rank,
            "eligible_cycle_branch_count": len(eligible),
        },
        "pst": registration["pst"],
        "target_set_count": len(_target_sets(network, registration)),
        "generated_profile_count": len(profiles),
        "counters": dict(sorted(counters.items())),
        "retained_candidates": retained,
        "cartesian_tap_domain_expanded": False,
        "original_ac_call_count": 0,
        "strict_root_call_count": 0,
        "master_call_count": 0,
        "runtime_seconds": time.perf_counter() - started,
        "next_action": (
            "Freeze at most the registered number of retained rows into a "
            "separate original-AC training preregistration. Screened DC taps, "
            "objectives, bounds, and states may never enter a future root or "
            "master."
            if retained
            else "Freeze case39 under this pressure family; do not run AC, "
            "strict root, M, B2, or finalization."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": status,
        "profile_count": len(profiles),
        "dc_solve_count": counters["dc_solve_count"],
        "passing_candidate_count": counters["passing_candidate_count"],
        "retained_candidate_count": len(retained),
        "runtime_seconds": payload["runtime_seconds"],
        "output": str(OUTPUT),
    }, indent=2))
    return 0 if retained else 2


if __name__ == "__main__":
    raise SystemExit(main())
