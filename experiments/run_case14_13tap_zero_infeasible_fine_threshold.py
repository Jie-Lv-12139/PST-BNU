#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    BRANCHES,
    EXPECTED_SOURCE_SHA256,
    FAR_SENTINEL,
    RELATIVE_GAP_TOLERANCE,
    SOURCE_PROFILE,
    ZERO,
    _complete_ac_pass,
    _continued_profile,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_fine_threshold_preregistration.json"
)
PARENT_RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_pressure_continuation_training_v1.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_fine_threshold_training_v2.json"
)
EXPECTED_PARENT_SHA256 = (
    "a025ca9e9889a8b53576418617d0639cc504bbfcf870c3a7e5e720e2827cf5db"
)
ALPHAS = (
    1.0000,
    1.0025,
    1.0050,
    1.0075,
    1.0100,
    1.0125,
    1.0150,
    1.0175,
    1.0200,
    1.0225,
    1.0250,
    1.0275,
    1.0300,
    1.0325,
    1.0350,
    1.0375,
    1.0400,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fine paired zero/far AC threshold audit for case14."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--time-limit-seconds", type=float, default=60.0)
    return parser.parse_args()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    args = _parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite threshold artifact: {output}")
    if _sha256_file(PARENT_RESULT) != EXPECTED_PARENT_SHA256:
        raise ValueError("case14 parent pressure screen drifted")
    if _sha256_file(SOURCE_PROFILE) != EXPECTED_SOURCE_SHA256:
        raise ValueError("case14 source anchor artifact drifted")
    preregistration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if preregistration["status"] != (
        "PREREGISTERED_TRAINING_THRESHOLD_AUDIT_ONLY"
    ):
        raise ValueError("case14 fine-threshold preregistration is not active")
    source = json.loads(SOURCE_PROFILE.read_text(encoding="utf-8"))
    anchor = tuple(
        float(value)
        for value in source["anchor"]["bus_load_multipliers"]
    )
    profiles = tuple(
        _continued_profile(anchor, alpha, role="fine_training")
        for alpha in ALPHAS
    )
    if len({profile.name for profile in profiles}) != len(profiles):
        raise ValueError("case14 fine-threshold profile names must be unique")
    started = time.perf_counter()
    rows = _parallel_ac(
        tuple(
            (
                profile.name,
                profile.bus_load_multipliers,
                BRANCHES,
                tap,
                float(args.time_limit_seconds),
                RELATIVE_GAP_TOLERANCE,
            )
            for profile in profiles
            for tap in (ZERO, FAR_SENTINEL)
        ),
        int(args.workers),
    )
    by_profile_tap = {
        (str(row["profile_name"]), tuple(row["tap_vector"])): row
        for row in rows
    }
    grid_rows = []
    positive_rows = []
    wrong_direction_rows = []
    for alpha, profile in zip(ALPHAS, profiles):
        zero = by_profile_tap[(profile.name, ZERO)]
        far = by_profile_tap[(profile.name, FAR_SENTINEL)]
        positive = (
            _zero_infeasibility_certificate(zero)
            and _complete_ac_pass(far)
        )
        wrong_direction = (
            _complete_ac_pass(zero)
            and _zero_infeasibility_certificate(far)
        )
        row = {
            **profile.to_record(),
            "alpha": alpha,
            "zero_ac": zero,
            "far_sentinel_ac": far,
            "positive_restoration_window": positive,
            "wrong_direction_window": wrong_direction,
        }
        grid_rows.append(row)
        if positive:
            positive_rows.append(row)
        if wrong_direction:
            wrong_direction_rows.append(row)
    if positive_rows:
        screen_result = "POSITIVE_PAIRED_RESTORATION_WINDOW"
        selected = positive_rows[0]
    elif wrong_direction_rows:
        screen_result = "WRONG_DIRECTION_FAR_FAILS_FIRST"
        selected = None
    else:
        screen_result = "NO_SEPARATION_ON_REGISTERED_GRID"
        selected = None
    record = {
        "schema_version": (
            "case14_13tap_zero_infeasible_fine_threshold_training_v2"
        ),
        "supersedes_invalid_attempt": (
            "case14_13tap_zero_infeasible_fine_threshold_training_v1; "
            "invalid because two-decimal profile names collided"
        ),
        "status": "PARTIAL_TRAINING_THRESHOLD_ONLY_NOT_CLOSURE",
        "screen_result": screen_result,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256_file(PREREGISTRATION),
        "parent_result": str(PARENT_RESULT.relative_to(ROOT)),
        "parent_result_sha256": EXPECTED_PARENT_SHA256,
        "alpha_grid": list(ALPHAS),
        "grid_rows": grid_rows,
        "selected_positive_row": selected,
        "first_zero_infeasible_alpha": next(
            (
                row["alpha"] for row in grid_rows
                if _zero_infeasibility_certificate(row["zero_ac"])
            ),
            None,
        ),
        "first_far_infeasible_alpha": next(
            (
                row["alpha"] for row in grid_rows
                if _zero_infeasibility_certificate(row["far_sentinel_ac"])
            ),
            None,
        ),
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in rows
        ),
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": {
            "scope": "TRAINING_ONLY",
            "formal_scenarios_opened": False,
            "master_opened": False,
            "cartesian_tap_domain_materialized": False,
        },
        "claim_limit": (
            "This paired audit can authorize only a local-neighborhood AC "
            "screen. It is not formal M, B2, Luo, Kocuk-Luo, or closure "
            "evidence."
        ),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": screen_result,
        "selected_alpha": None if selected is None else selected["alpha"],
        "first_zero_infeasible_alpha": record["first_zero_infeasible_alpha"],
        "first_far_infeasible_alpha": record["first_far_infeasible_alpha"],
        "worker_failure_count": record["worker_failure_count"],
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return (
        0
        if screen_result == "POSITIVE_PAIRED_RESTORATION_WINDOW"
        and record["worker_failure_count"] == 0
        else 2
    )


if __name__ == "__main__":
    raise SystemExit(main())
