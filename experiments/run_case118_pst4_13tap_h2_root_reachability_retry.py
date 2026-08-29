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
    _rank_taps,
)
from run_case118_typical_hs4_order2_root_admission import (
    _parallel_order2_root,
)
from run_case57_13tap_continuation_training_v2 import _row, _warm_start
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_perspective import (
    PERSPECTIVE_SOLVER_RECOVERY_PROFILES,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_h2_root_reachability_retry_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_h2_root_reachability_v2.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_NUMERICAL_RECOVERY_RETRY_AUTHORIZED":
        raise ValueError("case118 H2 recovery retry is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 H2 recovery source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 H2 recovery runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _json_safe(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _recovered_root(study, alpha: float, config):
    if tuple(config["numerical_recovery_profiles"]) != (
        PERSPECTIVE_SOLVER_RECOVERY_PROFILES
    ):
        raise ValueError("case118 H2 numerical recovery profile order drifted")
    floor, root = _parallel_order2_root(study, config)
    root = dict(root)
    root["alpha"] = float(alpha)
    root["numerical_recovery_profiles"] = list(
        config["numerical_recovery_profiles"]
    )
    ranked = ()
    if floor is not None and root["strict_root_pass"]:
        ranked = _rank_taps(
            study,
            floor,
            float(alpha),
            int(config["ranked_tap_count"]),
        )
    root["ranked_taps"] = [list(tap) for tap in ranked]
    return root, ranked


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 H2 recovery result")
    registration, registration_sha = _load_registration()
    profile = registration["factor_only_profile"]
    alpha = float(profile["alpha"])
    branches = tuple(int(value) for value in profile["pst_branch_indices"])
    study = _study(alpha, branches)
    if study.tap_vector_count != 28_561 or study.tap_cost(ZERO) != 0.0:
        raise ValueError("case118 H2 recovery profile drifted")

    started = time.perf_counter()
    root, ranked = _recovered_root(study, alpha, registration["root"])
    zero_result = None
    zero = None
    feasibility_rows = ()
    polish_rows = ()
    physical = ()
    far = ()
    first_physical_rank = None
    polish_taps = ()
    best = None

    if root["strict_root_pass"]:
        solver = registration["original_ac_probe"]
        zero_result = solve_fixed_tap_acopf(
            study,
            ZERO,
            time_limit_seconds=float(solver["zero_wall_seconds"]),
            relative_gap_tolerance=float(
                solver["polish_relative_gap_tolerance"]
            ),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["zero_threads"]),
            ),
        )
        zero = _row("case118_h2_recovery_zero", branches, ZERO, zero_result)
        if _physical(zero):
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
            feasibility_rows = _parallel(
                feasibility_tasks,
                int(solver["workers"]),
            )
            rows_by_tap = {
                tuple(int(value) for value in row["tap_vector"]): row
                for row in feasibility_rows
            }
            physical = tuple(
                tap for tap in ranked if _physical(rows_by_tap[tap])
            )
            far = tuple(
                tap
                for tap in physical
                if max(abs(value) for value in tap)
                >= int(registration["gate"]["minimum_far_tap_index"])
            )
            first_physical_rank = next(
                (
                    index + 1
                    for index, tap in enumerate(ranked)
                    if tap in physical
                ),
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
            best = min(
                (row for row in polish_rows if _physical(row)),
                key=lambda row: float(row["objective"]),
                default=None,
            )

    improvement = (
        None
        if best is None or zero is None
        else (float(zero["objective"]) - float(best["objective"]))
        / abs(float(zero["objective"]))
    )
    root_gap = (
        None
        if best is None or root.get("floor_value") is None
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
        "all_53_cuts_present": (
            root.get("anchor_count") == 53 and root.get("cut_count") == 53
        ),
        "numerical_recovery_complete": not root.get("recovery_failures", []),
        "zero_original_ac_physical": bool(
            zero is not None and _physical(zero)
        ),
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
    payload = _json_safe({
        "schema_version": "case118_pst4_13tap_h2_root_reachability_v2",
        "status": "GO_LONG_M" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_DIAGNOSTIC_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "parent_execution_incident": registration["parent_execution_incident"],
        "authorized_change": registration["authorized_change"],
        "factor_only_profile": profile,
        "root": root,
        "zero_original_ac_result": (
            None if zero_result is None else asdict(zero_result)
        ),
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
    })
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": payload["status"],
        "checks": checks,
        "root_floor": root.get("floor_value"),
        "recovered_anchor_count": root.get("recovered_anchor_count"),
        "first_physical_rank": first_physical_rank,
        "physical_candidate_count": len(physical),
        "best_polished_tap": payload["best_polished_tap"],
        "best_polished_improvement_over_zero": improvement,
        "root_gap_against_best_polished": root_gap,
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
