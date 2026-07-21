#!/usr/bin/env python3
from __future__ import annotations

import argparse
import collections
import itertools
import json
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from run_case14_13tap_congestion_training import _candidate_mechanism, _parallel_ac
from pst_decomp.case14_congestion_protocol import (
    CASE14_TAP_VALUES,
    ROOT,
    case14_cycle_branches,
    load_case14_network,
)


TARGET_BRANCHES = (0, 5, 11, 14)
TARGET_TAPS = (1, -1, 1, -1)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Find and AC-check far, cycle-equivalent case14 PST placements."
    )
    parser.add_argument("--pressure-artifact", type=Path, required=True)
    parser.add_argument("--profile-name", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--candidate-count", type=int, default=24)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--time-limit-seconds", type=float, default=10.0)
    return parser.parse_args()


def _find_profile(record: dict, name: str) -> dict:
    rows = record.get("profiles", record.get("profile_records", ()))
    matches = tuple(row for row in rows if row["name"] == name)
    if len(matches) != 1:
        raise ValueError(f"expected one pressure profile named {name!r}")
    return matches[0]


def _fundamental_cycle_matrix(network) -> np.ndarray:
    parent = {bus.bus_id: bus.bus_id for bus in network.buses}

    def find(value):
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    tree = []
    chords = []
    for index, branch in enumerate(network.branches):
        left = find(branch.from_bus)
        right = find(branch.to_bus)
        if left == right:
            chords.append(index)
        else:
            parent[left] = right
            tree.append(index)
    adjacency = collections.defaultdict(list)
    for index in tree:
        branch = network.branches[index]
        adjacency[branch.from_bus].append((branch.to_bus, index, 1))
        adjacency[branch.to_bus].append((branch.from_bus, index, -1))
    rows = []
    for chord_index in chords:
        chord = network.branches[chord_index]
        predecessor = {chord.to_bus: None}
        queue = collections.deque([chord.to_bus])
        while queue and chord.from_bus not in predecessor:
            bus = queue.popleft()
            for other, edge_index, orientation in adjacency[bus]:
                if other not in predecessor:
                    predecessor[other] = (bus, edge_index, orientation)
                    queue.append(other)
        row = np.zeros(len(network.branches), dtype=int)
        row[chord_index] = 1
        bus = chord.from_bus
        while bus != chord.to_bus:
            previous, edge_index, orientation = predecessor[bus]
            row[edge_index] = orientation
            bus = previous
        rows.append(row)
    matrix = np.asarray(rows, dtype=int)
    if matrix.shape != (len(network.branches) - len(network.buses) + 1, len(network.branches)):
        raise ValueError("invalid fundamental cycle matrix")
    positions = {bus.bus_id: index for index, bus in enumerate(network.buses)}
    incidence = np.zeros((len(network.buses), len(network.branches)), dtype=int)
    for index, branch in enumerate(network.branches):
        incidence[positions[branch.from_bus], index] = 1
        incidence[positions[branch.to_bus], index] = -1
    if np.any(incidence @ matrix.T):
        raise ValueError("fundamental cycle rows violate flow conservation")
    return matrix


def _cycle_projection(network) -> np.ndarray:
    positions = {bus.bus_id: index for index, bus in enumerate(network.buses)}
    incidence = np.zeros((len(network.buses) - 1, len(network.branches)), dtype=float)
    for index, branch in enumerate(network.branches):
        left = positions[branch.from_bus]
        right = positions[branch.to_bus]
        if left > 0:
            incidence[left - 1, index] = 1.0
        if right > 0:
            incidence[right - 1, index] = -1.0
    return np.eye(len(network.branches)) - incidence.T @ np.linalg.pinv(incidence @ incidence.T) @ incidence


def _equivalent_candidates(network) -> tuple[dict, ...]:
    cycle = _fundamental_cycle_matrix(network)
    projection = _cycle_projection(network)
    target = np.zeros(len(network.branches), dtype=int)
    target[list(TARGET_BRANCHES)] = TARGET_TAPS
    target_signature = tuple(int(value) for value in cycle @ target)
    target_projection = projection @ target
    eligible = case14_cycle_branches()
    pair_rows = []
    pair_projections = []
    for left, right in itertools.combinations(eligible, 2):
        for left_tap in CASE14_TAP_VALUES:
            for right_tap in CASE14_TAP_VALUES:
                row = (left, right, left_tap, right_tap)
                pair_rows.append(row)
                pair_projections.append(
                    left_tap * projection[:, left] + right_tap * projection[:, right]
                )
    pair_projection_array = np.asarray(pair_projections, dtype=float)
    tree = cKDTree(pair_projection_array)
    _distance, neighbor_indices = tree.query(
        target_projection - pair_projection_array,
        k=64,
    )
    candidates = {}
    for first_index, neighbors in enumerate(neighbor_indices):
        first = pair_rows[first_index]
        for second_index in np.atleast_1d(neighbors):
            second = pair_rows[int(second_index)]
            branches = (first[0], first[1], second[0], second[1])
            if len(set(branches)) != 4:
                continue
            values = (first[2], first[3], second[2], second[3])
            branch_taps = dict(zip(branches, values))
            placement = tuple(sorted(branch_taps))
            taps = tuple(branch_taps[index] for index in placement)
            if max(abs(value) for value in taps) < 4:
                continue
            vector = np.zeros(len(network.branches), dtype=int)
            vector[list(placement)] = taps
            residual = float(np.linalg.norm(projection @ (vector - target)))
            key = (placement, taps)
            candidates[key] = {
                "pst_branch_indices": list(placement),
                "tap_vector": list(taps),
                "maximum_absolute_tap": max(abs(value) for value in taps),
                "tap_l1_norm": sum(abs(value) for value in taps),
                "target_cycle_signature": list(target_signature),
                "candidate_cycle_signature": [int(value) for value in cycle @ vector],
                "phase_projection_residual_l2": residual,
                "exact_cycle_equivalent": residual <= 1e-9,
            }
    best_by_placement = {}
    for row in candidates.values():
        key = tuple(row["pst_branch_indices"])
        incumbent = best_by_placement.get(key)
        if incumbent is None or (
            row["phase_projection_residual_l2"],
            row["maximum_absolute_tap"],
            row["tap_l1_norm"],
            row["tap_vector"],
        ) < (
            incumbent["phase_projection_residual_l2"],
            incumbent["maximum_absolute_tap"],
            incumbent["tap_l1_norm"],
            incumbent["tap_vector"],
        ):
            best_by_placement[key] = row
    return tuple(sorted(best_by_placement.values(), key=lambda row: (
        row["phase_projection_residual_l2"],
        row["maximum_absolute_tap"],
        row["tap_l1_norm"],
        row["pst_branch_indices"],
        row["tap_vector"],
    )))


def main() -> int:
    args = _parse_args()
    source = args.pressure_artifact if args.pressure_artifact.is_absolute() else ROOT / args.pressure_artifact
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite phase-equivalent screen: {output}")
    source_record = json.loads(source.read_text(encoding="utf-8"))
    profile = _find_profile(source_record, args.profile_name)
    factors = tuple(float(value) for value in profile["bus_load_multipliers"])
    network = load_case14_network()
    all_candidates = _equivalent_candidates(network)
    selected_rows = []
    seen_signatures = set()
    for row in all_candidates:
        signature = tuple(row["candidate_cycle_signature"])
        if signature in seen_signatures:
            continue
        seen_signatures.add(signature)
        selected_rows.append(row)
        if len(selected_rows) >= args.candidate_count:
            break
    selected = tuple(selected_rows)
    requests = ((
        args.profile_name,
        factors,
        tuple(row["pst_branch_indices"]),
        tuple(row["tap_vector"]),
        args.time_limit_seconds,
        0.02,
    ) for row in selected)
    zero_request = (
        args.profile_name,
        factors,
        tuple(selected[0]["pst_branch_indices"]),
        (0, 0, 0, 0),
        args.time_limit_seconds,
        0.02,
    )
    started = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=args.workers,
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        rows = _parallel_ac((zero_request, *requests), args.workers, pool=pool)
    zero = rows[0]
    checked = []
    for definition, row in zip(selected, rows[1:]):
        physical = zero["physical_status"] == row["physical_status"] == "PASS"
        relative = (
            None if not physical
            else (float(zero["objective"]) - float(row["objective"])) / float(zero["objective"])
        )
        mechanism = None if not physical else _candidate_mechanism(zero, row, network)
        checked.append({
            **definition,
            "ac": row,
            "relative_improvement": relative,
            "mechanism": mechanism,
            "training_gate_pass": bool(
                relative is not None
                and relative >= 0.05
                and mechanism["economic_redispatch"]
                and mechanism["material_loop_flow_transfer"]
            ),
        })
    passing = tuple(row for row in checked if row["training_gate_pass"])
    winner = min(passing, key=lambda row: float(row["ac"]["objective"]), default=None)
    result = {
        "schema_version": "case14_13tap_phase_equivalent_screen_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if winner else "NO_GO",
        "information_firewall": {
            "formal_m_may_read_this_artifact": False,
            "formal_m_may_read_taps_or_objectives": False,
        },
        "source_pressure_artifact": str(source),
        "profile_name": args.profile_name,
        "target": {"pst_branch_indices": list(TARGET_BRANCHES), "tap_vector": list(TARGET_TAPS)},
        "phase_projection_candidate_count": len(all_candidates),
        "exact_equivalent_candidate_count": sum(row["exact_cycle_equivalent"] for row in all_candidates),
        "zero_ac": zero,
        "checked_candidates": checked,
        "best_training_candidate": winner,
        "wall_seconds": time.perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output),
        "screen_result": result["screen_result"],
        "phase_projection_candidate_count": len(all_candidates),
        "winner": None if winner is None else {
            "pst_branch_indices": winner["pst_branch_indices"],
            "tap_vector": winner["tap_vector"],
            "relative_improvement": winner["relative_improvement"],
        },
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if winner else 2


if __name__ == "__main__":
    raise SystemExit(main())
