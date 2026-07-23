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
    _registered_taps,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_local_window_preregistration.json"
)
PARENT_RESULT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_fine_threshold_training_v2.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_local_window_training_v1.json"
)
EXPECTED_PARENT_SHA256 = (
    "d98a1a728794e8a0235eb7a867746edb84c8c9b37a3581e38ff852d94d06d16b"
)
TRAINING_ALPHA = 1.0125
FORMAL_ALPHA = 1.01375
MINIMUM_LOCAL_FEASIBLE_COUNT = 3


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Local AC breadth audit inside the case14 restoration window."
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
        raise FileExistsError(f"refusing to overwrite local-window artifact: {output}")
    if _sha256_file(PARENT_RESULT) != EXPECTED_PARENT_SHA256:
        raise ValueError("case14 fine-threshold parent artifact drifted")
    if _sha256_file(SOURCE_PROFILE) != EXPECTED_SOURCE_SHA256:
        raise ValueError("case14 source anchor artifact drifted")
    prereg = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if prereg["status"] != "PREREGISTERED_TRAINING_LOCAL_WINDOW_ONLY":
        raise ValueError("case14 local-window preregistration is not active")
    source = json.loads(SOURCE_PROFILE.read_text(encoding="utf-8"))
    anchor = tuple(float(x) for x in source["anchor"]["bus_load_multipliers"])
    profile = _continued_profile(anchor, TRAINING_ALPHA, role="local_training")
    taps = _registered_taps()
    local_taps = taps[1:10]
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
            for tap in taps
        ),
        int(args.workers),
    )
    by_tap = {tuple(row["tap_vector"]): row for row in rows}
    local_feasible = sum(_complete_ac_pass(by_tap[tap]) for tap in local_taps)
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    gate_pass = (
        _zero_infeasibility_certificate(by_tap[ZERO])
        and _complete_ac_pass(by_tap[FAR_SENTINEL])
        and local_feasible >= MINIMUM_LOCAL_FEASIBLE_COUNT
        and worker_failures == 0
    )
    formal = (
        _continued_profile(anchor, FORMAL_ALPHA, role="formal_unopened").to_record()
        | {"alpha": FORMAL_ALPHA, "opened_or_solved": False}
        if gate_pass else None
    )
    record = {
        "schema_version": "case14_13tap_zero_infeasible_local_window_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_LOCAL_WINDOW" if gate_pass else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256_file(PREREGISTRATION),
        "parent_result": str(PARENT_RESULT.relative_to(ROOT)),
        "parent_result_sha256": EXPECTED_PARENT_SHA256,
        "training_profile": profile.to_record() | {"alpha": TRAINING_ALPHA},
        "registered_taps": [list(tap) for tap in taps],
        "zero_ac": by_tap[ZERO],
        "far_sentinel_ac": by_tap[FAR_SENTINEL],
        "local_neighborhood_count": len(local_taps),
        "local_neighborhood_feasible_count": local_feasible,
        "registered_tap_feasible_count": sum(_complete_ac_pass(row) for row in rows),
        "ac_rows": list(rows),
        "derived_unopened_formal_profile": formal,
        "worker_failure_count": worker_failures,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": {
            "scope": "TRAINING_ONLY",
            "formal_profile_opened_or_solved": False,
            "master_opened": False,
            "training_truth_authorized_for_master": False,
            "cartesian_tap_domain_materialized": False
        },
        "claim_limit": "A pass authorizes only a separate formal AC gate."
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": record["screen_result"],
        "local_feasible_count": local_feasible,
        "registered_feasible_count": record["registered_tap_feasible_count"],
        "formal_profile": formal,
        "worker_failure_count": worker_failures,
        "wall_seconds": record["wall_seconds"]
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if gate_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
