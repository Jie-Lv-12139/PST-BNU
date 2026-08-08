#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import asdict
from pathlib import Path

from run_case118_api_pst4_13tap_active_load_homotopy import _study
from run_case118_api_pst4_13tap_active_load_root_reachability import (
    _parallel,
    _physical,
    _polish_selection,
    _root_and_rank,
)
from run_case57_13tap_continuation_training_v2 import _row, _warm_start
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_h3_root_reachability_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_h3_root_reachability_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_FACTOR_ONLY_ROOT":
        raise ValueError("case118 H3 root reachability is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 H3 root source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 H3 root runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 H3 root result")
    registration, registration_sha = _load_registration()
    profile = registration["factor_only_profile"]
    alpha = float(profile["alpha"])
    branches = tuple(int(value) for value in profile["pst_branch_indices"])
    study = _study(alpha, branches)
    if study.tap_vector_count != 28_561 or study.tap_cost(ZERO) != 0.0:
        raise ValueError("case118 H3 factor-only profile drifted")

    started = time.perf_counter()
    root = _root_and_rank(alpha, branches, registration["root"])
    solver = registration["original_ac_probe"]
    zero_result = solve_fixed_tap_acopf(
        study,
        ZERO,
        time_limit_seconds=float(solver["zero_wall_seconds"]),
        relative_gap_tolerance=float(solver["polish_relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(solver["zero_threads"]),
        ),
    )
    zero = _row("case118_h3_zero", branches, ZERO, zero_result)
    if not _physical(zero):
        raise ValueError("case118 H3 zero AC point is not physical")

    ranked = tuple(tuple(int(value) for value in tap) for tap in root["ranked_taps"])
    feasibility_tasks = tuple(
        (
            "feasibility",
            alpha,
            branches,
            tap,
            _warm_start(zero),
            float(solver["feasibility_wall_seconds"]),
            float(solver["feasibility_relative_gap_tolerance"]),
            1,
        )
        for tap in ranked
    )
    feasibility_rows = _parallel(feasibility_tasks, int(solver["workers"]))
    rows_by_tap = {
        tuple(int(value) for value in row["tap_vector"]): row
        for row in feasibility_rows
    }
    physical = tuple(tap for tap in ranked if _physical(rows_by_tap[tap]))
    far = tuple(
        tap for tap in physical
        if max(abs(value) for value in tap) >= int(
            registration["gate"]["minimum_far_tap_index"]
        )
    )
    first_physical_rank = next(
        (index + 1 for index, tap in enumerate(ranked) if tap in physical),
        None,
    )
    polish_taps = _polish_selection(
        ranked,
        rows_by_tap,
        int(solver["maximum_polish_taps"]),
    )
    polish_tasks = tuple(
        (
            "polish",
            alpha,
            branches,
            tap,
            _warm_start(rows_by_tap[tap]),
            float(solver["polish_wall_seconds"]),
            float(solver["polish_relative_gap_tolerance"]),
            None,
        )
        for tap in polish_taps
    )
    polish_rows = _parallel(polish_tasks, int(solver["workers"]))
    physical_polished = tuple(row for row in polish_rows if _physical(row))
    best = min(
        physical_polished,
        key=lambda row: float(row["objective"]),
        default=None,
    )
    improvement = (
        None
        if best is None
        else (float(zero["objective"]) - float(best["objective"]))
        / abs(float(zero["objective"]))
    )
    root_gap = (
        None
        if best is None
        else (float(best["objective"]) - float(root["floor_value"]))
        / abs(float(best["objective"]))
    )
    worker_failures = sum(
        row["worker_error"] is not None
        for row in (*feasibility_rows, *polish_rows)
    )
    gate = registration["gate"]
    checks = {
        "strict_order1_root": bool(root["strict_root_pass"]),
        "first_physical_candidate_early": (
            first_physical_rank is not None
            and first_physical_rank <= int(gate["maximum_first_physical_rank"])
        ),
        "physical_candidate_breadth": (
            len(physical) >= int(gate["minimum_physical_candidate_count"])
        ),
        "far_physical_candidate": (
            len(far) >= int(gate["minimum_far_physical_candidate_count"])
        ),
        "material_polished_economic_value": (
            improvement is not None
            and improvement >= float(gate["minimum_economic_improvement_fraction"])
        ),
        "root_interval_plausibly_closable": (
            root_gap is not None
            and root_gap <= float(gate["maximum_root_gap_fraction"])
        ),
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "factorized_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_h3_root_reachability_v1",
        "status": "GO_LONG_M" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_DIAGNOSTIC_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "factor_only_profile": profile,
        "root": root,
        "zero_original_ac_result": asdict(zero_result),
        "ranked_candidate_count": len(ranked),
        "physical_candidate_count": len(physical),
        "physical_far_candidate_count": len(far),
        "first_physical_rank": first_physical_rank,
        "physical_ranked_taps": [list(tap) for tap in physical],
        "physical_far_ranked_taps": [list(tap) for tap in far],
        "feasibility_rows": list(feasibility_rows),
        "polish_selection": [list(tap) for tap in polish_taps],
        "polish_rows": list(polish_rows),
        "best_polished_tap": None if best is None else best["tap_vector"],
        "best_polished_objective": None if best is None else best["objective"],
        "best_polished_improvement_over_zero": improvement,
        "root_gap_against_best_polished": root_gap,
        "checks": checks,
        "worker_failure_count": worker_failures,
        "cartesian_tap_vectors_materialized": 0,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": payload["status"],
        "checks": checks,
        "root_floor": root["floor_value"],
        "first_physical_rank": first_physical_rank,
        "physical_candidate_count": len(physical),
        "physical_far_candidate_count": len(far),
        "best_polished_tap": payload["best_polished_tap"],
        "best_polished_improvement_over_zero": improvement,
        "root_gap_against_best_polished": root_gap,
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
