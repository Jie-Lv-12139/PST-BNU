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
from run_case14_13tap_training_single_pst_far_screen import (
    FAR_TAPS,
    SOURCE_PROFILE,
)


DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_v4_training_single_pst_scale_v1.json"
)
RELATIVE_LOAD_SCALES = (
    0.65,
    0.70,
    0.75,
    0.80,
    0.85,
    0.90,
    0.925,
    0.95,
    0.975,
    1.00,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Load-level screen for a single far case14 PST."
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
        raise FileExistsError("refusing to overwrite case14 load-scale screen")
    source = json.loads(SOURCE_PROFILE.read_text(encoding="utf-8"))
    base = tuple(float(value) for value in source["anchor"]["bus_load_multipliers"])
    eligible = tuple(case14_cycle_branches())
    placeholder = eligible[:4]
    definitions = []
    tasks = []
    for scale in RELATIVE_LOAD_SCALES:
        name = f"{source['anchor']['name']}_relative_load_{scale:.3f}"
        factors = tuple(scale * value for value in base)
        tasks.append((
            name,
            factors,
            placeholder,
            (0, 0, 0, 0),
            float(args.time_limit_seconds),
            float(args.relative_gap),
        ))
        definitions.append((scale, None, placeholder, 0))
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
                definitions.append((scale, branch, branches, tap))
    started = time.perf_counter()
    rows = _parallel_ac(tuple(tasks), int(args.workers))
    zero_by_scale = {
        scale: row
        for (scale, branch, _branches, _tap), row in zip(definitions, rows)
        if branch is None
    }
    network = load_case14_network()
    candidates = []
    for definition, row in zip(definitions, rows):
        scale, branch, branches, tap = definition
        if branch is None:
            continue
        zero = zero_by_scale[scale]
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
            "relative_load_scale": scale,
            "aggregate_load_scale": 1.17 * scale,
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
            row["relative_load_scale"],
            -abs(row["tap_vector"][0]),
            -row["active_pst_branch_index"],
        ),
        default=None,
    )
    gate_rows = tuple(row for row in feasible if row["training_gate_pass"])
    gate_winner = max(
        gate_rows,
        key=lambda row: (
            row["relative_improvement"],
            row["relative_load_scale"],
            -abs(row["tap_vector"][0]),
            -row["active_pst_branch_index"],
        ),
        default=None,
    )
    record = {
        "schema_version": "case14_13tap_training_single_pst_scale_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if gate_winner else "NO_GO",
        "relative_load_scales": list(RELATIVE_LOAD_SCALES),
        "base_bus_load_multipliers": list(base),
        "far_taps": list(FAR_TAPS),
        "zero_ac_rows": list(zero_by_scale.values()),
        "candidate_rows": candidates,
        "best_feasible_candidate": winner,
        "best_gate_candidate": gate_winner,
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
        "best_feasible_relative_improvement": (
            None if winner is None else winner["relative_improvement"]
        ),
        "best_gate_candidate": (
            None if gate_winner is None else {
                "relative_load_scale": gate_winner["relative_load_scale"],
                "branch": gate_winner["active_pst_branch_index"],
                "tap": gate_winner["tap_vector"][0],
                "relative_improvement": gate_winner["relative_improvement"],
            }
        ),
        "feasible_candidate_count": len(feasible),
        "worker_failure_count": record["worker_failure_count"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if record["worker_failure_count"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
