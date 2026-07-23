#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_early_master_width_screen import (
    _early_master_taps,
)
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    EXPECTED_SOURCE_SHA256,
    RELATIVE_GAP_TOLERANCE,
    SOURCE_PROFILE,
    ZERO,
    _complete_ac_pass,
    _continued_profile,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_alternative_placement_width_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_alternative_placement_width_training_v1.json"
)
TRAINING_ALPHA = 1.008


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(
        description="Alternative-placement case14 early-master AC-width screen."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--time-limit-seconds", type=float, default=60.0)
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    args = _parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite placement screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_PLACEMENT_WIDTH_SCREEN":
        raise ValueError("case14 alternative-placement registration is inactive")
    if _sha256(SOURCE_PROFILE) != EXPECTED_SOURCE_SHA256:
        raise ValueError("case14 alternative-placement source anchor drifted")
    source_candidates = ROOT / registration["candidate_source"]["path"]
    if _sha256(source_candidates) != registration["candidate_source"]["sha256"]:
        raise ValueError("case14 alternative-placement candidate source drifted")
    source = json.loads(SOURCE_PROFILE.read_text(encoding="utf-8"))
    anchor = tuple(float(x) for x in source["anchor"]["bus_load_multipliers"])
    profile = _continued_profile(
        anchor,
        TRAINING_ALPHA,
        role="alternative_placement_training",
    )
    early_taps = _early_master_taps(17)
    postzero = early_taps[1:]
    placements = tuple(
        (
            tuple(int(x) for x in row["pst_branch_indices"]),
            tuple(int(x) for x in row["far_tap_vector"]),
        )
        for row in registration["placements"]
    )
    tasks = [
        (
            profile.name,
            profile.bus_load_multipliers,
            placements[0][0],
            ZERO,
            float(args.time_limit_seconds),
            RELATIVE_GAP_TOLERANCE,
        )
    ]
    for branches, far in placements:
        for tap in tuple(dict.fromkeys((*postzero, far))):
            tasks.append((
                profile.name,
                profile.bus_load_multipliers,
                branches,
                tap,
                float(args.time_limit_seconds),
                RELATIVE_GAP_TOLERANCE,
            ))
    started = time.perf_counter()
    rows = _parallel_ac(tuple(tasks), int(args.workers))
    zero = rows[0]
    by_placement_tap = {
        (tuple(row["pst_branch_indices"]), tuple(row["tap_vector"])): row
        for row in rows[1:]
    }
    records = []
    for branches, far in placements:
        feasible = tuple(
            tap
            for tap in postzero
            if _complete_ac_pass(by_placement_tap[(branches, tap)])
        )
        far_row = by_placement_tap[(branches, far)]
        best_early = min(
            (
                float(by_placement_tap[(branches, tap)]["objective"])
                for tap in feasible
            ),
            default=math.inf,
        )
        advantage = (
            (best_early - float(far_row["objective"])) / best_early
            if _complete_ac_pass(far_row) and math.isfinite(best_early)
            else None
        )
        first8_count = sum(tap in feasible for tap in postzero[:8])
        gate = (
            _zero_infeasibility_certificate(zero)
            and _complete_ac_pass(far_row)
            and first8_count >= 2
            and len(feasible) >= 4
            and advantage is not None
            and advantage >= 0.02
        )
        records.append({
            "pst_branch_indices": list(branches),
            "far_tap_vector": list(far),
            "far_ac": far_row,
            "feasible_first8_count": first8_count,
            "feasible_first16_count": len(feasible),
            "feasible_first16_taps": [list(tap) for tap in feasible],
            "best_early_objective": (
                best_early if math.isfinite(best_early) else None
            ),
            "far_relative_advantage_over_best_early": advantage,
            "training_gate_pass": gate,
        })
    eligible = tuple(row for row in records if row["training_gate_pass"])
    selected = (
        max(
            eligible,
            key=lambda row: (
                row["far_relative_advantage_over_best_early"],
                row["feasible_first8_count"],
                row["feasible_first16_count"],
            ),
        )
        if eligible else None
    )
    formal = (
        _continued_profile(
            anchor,
            TRAINING_ALPHA + 0.0001,
            role="formal_unopened",
        ).to_record()
        | {
            "alpha": TRAINING_ALPHA + 0.0001,
            "pst_branch_indices": selected["pst_branch_indices"],
            "opened_or_solved": False,
        }
        if selected is not None else None
    )
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_alternative_placement_width_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "POSITIVE_ALTERNATIVE_PLACEMENT"
            if selected is not None and worker_failures == 0 else "NO_GO"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "training_profile": profile.to_record() | {"alpha": TRAINING_ALPHA},
        "zero_ac": zero,
        "placement_records": records,
        "selected_candidate": selected,
        "derived_unopened_formal_profile": formal,
        "worker_failure_count": worker_failures,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": {
            "scope": "TRAINING_ONLY",
            "formal_scenarios_opened": False,
            "master_received_training_truth": False,
            "cartesian_tap_domain_materialized": False,
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "selected_candidate": selected,
        "formal_profile": formal,
        "worker_failure_count": worker_failures,
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if result["screen_result"].startswith("POSITIVE") else 2


if __name__ == "__main__":
    raise SystemExit(main())
