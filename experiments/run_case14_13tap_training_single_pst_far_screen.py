#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    case14_cycle_branches,
    load_case14_network,
)
from run_case14_13tap_congestion_training import (
    _candidate_mechanism,
    _parallel_ac,
)


SOURCE_PROFILE = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_training_local_probe_draw100_v1.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_v4_training_single_pst_far_v1.json"
)
FAR_TAPS = (-6, -5, -4, 4, 5, 6)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Original-AC single-PST far-tap screen for case14."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--time-limit-seconds", type=float, default=30.0)
    parser.add_argument("--relative-gap", type=float, default=0.02)
    return parser.parse_args()


def _pass(row: dict[str, object]) -> bool:
    return row["physical_status"] == "PASS" and row["objective"] is not None


def main() -> int:
    args = _parse_args()
    if args.output.exists():
        raise FileExistsError("refusing to overwrite case14 single-PST screen")
    source = json.loads(SOURCE_PROFILE.read_text(encoding="utf-8"))
    profile = source["anchor"]
    name = str(profile["name"])
    factors = tuple(float(value) for value in profile["bus_load_multipliers"])
    eligible = tuple(case14_cycle_branches())
    placeholder = eligible[:4]
    tasks = [(
        name,
        factors,
        placeholder,
        (0, 0, 0, 0),
        float(args.time_limit_seconds),
        float(args.relative_gap),
    )]
    definitions = []
    for branch in eligible:
        fillers = tuple(value for value in eligible if value != branch)[:3]
        branches = (branch, *fillers)
        for tap in FAR_TAPS:
            tasks.append((
                name,
                factors,
                branches,
                (tap, 0, 0, 0),
                float(args.time_limit_seconds),
                float(args.relative_gap),
            ))
            definitions.append((branch, branches, tap))
    started = time.perf_counter()
    rows = _parallel_ac(tuple(tasks), int(args.workers))
    zero = rows[0]
    network = load_case14_network()
    candidates = []
    for definition, row in zip(definitions, rows[1:]):
        branch, branches, tap = definition
        improvement = (
            (float(zero["objective"]) - float(row["objective"]))
            / float(zero["objective"])
            if _pass(zero) and _pass(row) else None
        )
        mechanism = (
            _candidate_mechanism(zero, row, network)
            if _pass(zero) and _pass(row) else None
        )
        candidates.append({
            "active_pst_branch_index": branch,
            "pst_branch_indices": list(branches),
            "tap_vector": [tap, 0, 0, 0],
            "relative_improvement": improvement,
            "mechanism": mechanism,
            "training_gate_pass": (
                improvement is not None
                and improvement >= 0.05
                and mechanism is not None
                and mechanism["economic_redispatch"]
                and mechanism["material_loop_flow_transfer"]
            ),
            "ac": row,
        })
    feasible = tuple(
        row for row in candidates if row["relative_improvement"] is not None
    )
    winner = max(
        feasible,
        key=lambda row: (
            row["relative_improvement"],
            -abs(row["tap_vector"][0]),
            -row["active_pst_branch_index"],
        ),
        default=None,
    )
    record = {
        "schema_version": "case14_13tap_training_single_pst_far_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "POSITIVE_CANDIDATE"
            if winner is not None and winner["training_gate_pass"] else "NO_GO"
        ),
        "profile_name": name,
        "bus_load_multipliers": list(factors),
        "far_taps": list(FAR_TAPS),
        "zero_ac": zero,
        "candidate_rows": candidates,
        "best_feasible_candidate": winner,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in rows
        ),
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": {
            "scope": "TRAINING_ONLY",
            "formal_scenarios_opened": False,
            "formal_m_or_b2_artifacts_opened": False,
            "cartesian_tap_domain_materialized": False,
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(args.output.relative_to(ROOT)),
        "screen_result": record["screen_result"],
        "best_branch": (
            None if winner is None else winner["active_pst_branch_index"]
        ),
        "best_tap": None if winner is None else winner["tap_vector"][0],
        "best_relative_improvement": (
            None if winner is None else winner["relative_improvement"]
        ),
        "feasible_candidate_count": len(feasible),
        "worker_failure_count": record["worker_failure_count"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if record["worker_failure_count"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
