#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    CASE14_TAP_VALUES,
    ROOT,
    load_case14_network,
)
from run_case14_13tap_congestion_training import (
    _candidate_mechanism,
    _parallel_ac,
)


SOURCE_CANDIDATES = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_training_far_phase_projection_screen_v1.json"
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
    / "case14_13tap_v4_training_feasibility_breadth_v1.json"
)
RANDOM_SEED = 2026072601
RANDOM_TAP_COUNT = 48
MINIMUM_IMPROVEMENT = 0.05
MINIMUM_FAR_INDEX = 4


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Original-AC feasibility-breadth screen for case14 candidates."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--time-limit-seconds", type=float, default=30.0)
    parser.add_argument("--relative-gap", type=float, default=0.02)
    return parser.parse_args()


def _sample_taps(candidate_tap: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    taps: dict[tuple[int, ...], None] = {
        (0, 0, 0, 0): None,
        candidate_tap: None,
    }
    for device in range(4):
        for value in CASE14_TAP_VALUES:
            tap = [0, 0, 0, 0]
            tap[device] = value
            taps[tuple(tap)] = None
    generator = random.Random(RANDOM_SEED)
    while len(taps) < 49 + 1 + RANDOM_TAP_COUNT:
        taps.setdefault(
            tuple(generator.choice(CASE14_TAP_VALUES) for _ in range(4)),
            None,
        )
    return tuple(taps)


def _pass(row: dict[str, object]) -> bool:
    return row["physical_status"] == "PASS" and row["objective"] is not None


def main() -> int:
    args = _parse_args()
    if args.output.exists():
        raise FileExistsError("refusing to overwrite case14 feasibility screen")
    source = json.loads(SOURCE_CANDIDATES.read_text(encoding="utf-8"))
    profile = json.loads(SOURCE_PROFILE.read_text(encoding="utf-8"))
    factors = tuple(float(value) for value in profile["anchor"]["bus_load_multipliers"])
    profile_name = str(profile["anchor"]["name"])
    if profile_name != source["profile_name"]:
        raise ValueError("case14 training profile identity mismatch")
    candidates = tuple(
        row for row in source["checked_candidates"]
        if row["training_gate_pass"]
    )
    if not candidates:
        raise ValueError("case14 training source has no positive candidates")
    network = load_case14_network()
    started = time.perf_counter()
    candidate_records = []
    worker_failures = 0
    for candidate in candidates:
        branches = tuple(int(value) for value in candidate["pst_branch_indices"])
        far_tap = tuple(int(value) for value in candidate["tap_vector"])
        taps = _sample_taps(far_tap)
        rows = _parallel_ac(
            tuple(
                (
                    profile_name,
                    factors,
                    branches,
                    tap,
                    float(args.time_limit_seconds),
                    float(args.relative_gap),
                )
                for tap in taps
            ),
            int(args.workers),
        )
        worker_failures += sum(row["worker_error"] is not None for row in rows)
        by_tap = {tuple(row["tap_vector"]): row for row in rows}
        zero = by_tap[(0, 0, 0, 0)]
        far = by_tap[far_tap]
        coordinate_taps = tuple(
            tap for tap in taps if sum(value != 0 for value in tap) <= 1
        )
        random_taps = tuple(tap for tap in taps if tap not in coordinate_taps and tap != far_tap)
        feasible = sum(_pass(row) for row in rows)
        coordinate_feasible = sum(_pass(by_tap[tap]) for tap in coordinate_taps)
        random_feasible = sum(_pass(by_tap[tap]) for tap in random_taps)
        improvement = (
            (float(zero["objective"]) - float(far["objective"]))
            / float(zero["objective"])
            if _pass(zero) and _pass(far) else None
        )
        mechanism = (
            _candidate_mechanism(zero, far, network)
            if _pass(zero) and _pass(far) else None
        )
        candidate_records.append({
            "pst_branch_indices": list(branches),
            "far_tap_vector": list(far_tap),
            "sample_count": len(rows),
            "feasible_count": feasible,
            "feasible_fraction": feasible / len(rows),
            "coordinate_sample_count": len(coordinate_taps),
            "coordinate_feasible_count": coordinate_feasible,
            "coordinate_feasible_fraction": coordinate_feasible / len(coordinate_taps),
            "random_sample_count": len(random_taps),
            "random_feasible_count": random_feasible,
            "random_feasible_fraction": (
                random_feasible / len(random_taps) if random_taps else None
            ),
            "zero_ac": zero,
            "far_ac": far,
            "relative_improvement": improvement,
            "mechanism": mechanism,
            "training_gate_pass": (
                improvement is not None
                and improvement >= MINIMUM_IMPROVEMENT
                and max(abs(value) for value in far_tap) >= MINIMUM_FAR_INDEX
                and mechanism is not None
                and mechanism["economic_redispatch"]
                and mechanism["material_loop_flow_transfer"]
            ),
            "sample_rows": list(rows),
        })
    eligible = tuple(row for row in candidate_records if row["training_gate_pass"])
    selected = (
        max(
            eligible,
            key=lambda row: (
                row["random_feasible_fraction"],
                row["coordinate_feasible_fraction"],
                row["feasible_fraction"],
                row["relative_improvement"],
                tuple(-value for value in row["pst_branch_indices"]),
            ),
        )
        if eligible else None
    )
    record = {
        "schema_version": "case14_13tap_training_feasibility_breadth_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if selected is not None else "NO_GO",
        "selection_rule": (
            "among original-AC candidates retaining >=5 percent far benefit, "
            "rank random, coordinate, and combined feasibility fractions"
        ),
        "minimum_relative_improvement": MINIMUM_IMPROVEMENT,
        "minimum_far_index": MINIMUM_FAR_INDEX,
        "random_seed": RANDOM_SEED,
        "random_tap_count": RANDOM_TAP_COUNT,
        "profile_name": profile_name,
        "bus_load_multipliers": list(factors),
        "source_candidates": str(SOURCE_CANDIDATES.relative_to(ROOT)),
        "source_profile": str(SOURCE_PROFILE.relative_to(ROOT)),
        "candidate_records": candidate_records,
        "selected_candidate": selected,
        "worker_failure_count": worker_failures,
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
        "selected_branches": (
            None if selected is None else selected["pst_branch_indices"]
        ),
        "selected_far_tap": (
            None if selected is None else selected["far_tap_vector"]
        ),
        "selected_feasible_fraction": (
            None if selected is None else selected["feasible_fraction"]
        ),
        "selected_relative_improvement": (
            None if selected is None else selected["relative_improvement"]
        ),
        "worker_failure_count": worker_failures,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None and worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
