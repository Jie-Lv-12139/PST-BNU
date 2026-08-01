#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _exact_infeasible,
)
from experiments.run_case30_pst4_13tap_compatibility_screen import (
    _parallel,
    _physical_incumbent,
    _relative_improvement,
    _sha256,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


PREREGISTRATION = (
    ROOT / "experiments/case30_pst4_13tap_placement_ac_gate_preregistration.json"
)
AMENDMENT = (
    ROOT / "experiments/case30_pst4_13tap_placement_ac_gate_execution_amendment.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results/experiments/case30_pst4_13tap_placement_ac_gate_training_v1.json"
)


def _load_protocol() -> tuple[dict[str, object], dict[str, object], str, str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    registration_sha = hashlib.sha256(raw).hexdigest()
    if registration["status"] != "FROZEN_BEFORE_TRAINING_AC_GATE":
        raise ValueError("case30 placement AC gate is not frozen")
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_TRAINING_AC_EXECUTION":
        raise ValueError("case30 AC-gate execution amendment is not frozen")
    if amendment["preregistration_sha256"] != registration_sha:
        raise ValueError("case30 AC-gate preregistration drifted")
    if amendment["runner_sha256"] != _sha256(Path(__file__)):
        raise ValueError("case30 AC-gate runner drifted")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"case30 AC-gate source drifted: {source['path']}")
    root_spec = registration["source_root_atlas"]
    root = json.loads((ROOT / root_spec["path"]).read_text(encoding="utf-8"))
    if (
        root["screen_result"] != root_spec["required_screen_result"]
        or root["advanced_placements"] != root_spec["required_advanced_placements"]
    ):
        raise ValueError("case30 AC-gate root-atlas identity drifted")
    return registration, root, registration_sha, hashlib.sha256(amendment_raw).hexdigest()


def _row_key(row: dict[str, object]) -> tuple[int, ...]:
    return tuple(int(value) for value in row["tap_vector"])


def _placement_record(
    registration: dict[str, object],
    root_row: dict[str, object],
    rows: tuple[dict[str, object], ...],
) -> dict[str, object]:
    taps = registration["registered_taps_per_placement"]
    zero = tuple(taps["zero"])
    sentinel = tuple(taps["far_value_sentinel"])
    pair = tuple(taps["pair_preflight_point"])
    local = tuple(tuple(row) for row in taps["local_extra_device_perturbations"])
    ranked = tuple(
        tuple(row) for row in root_row["root_ranked_taps_diagnostic_only"]
    )
    by_tap = {_row_key(row): row for row in rows}
    physical_ranked = tuple(tap for tap in ranked if _physical_incumbent(by_tap[tap]))
    physical_local = tuple(tap for tap in local if _physical_incumbent(by_tap[tap]))
    infeasible_ranked = tuple(tap for tap in ranked if _exact_infeasible(by_tap[tap]))
    unresolved = tuple(
        tap for tap, row in by_tap.items()
        if not _physical_incumbent(row) and not _exact_infeasible(row)
    )
    zero_row = by_tap[zero]
    sentinel_row = by_tap[sentinel]
    conservative = _relative_improvement(
        zero_row.get("lower_bound") if _physical_incumbent(zero_row) else None,
        sentinel_row.get("objective") if _physical_incumbent(sentinel_row) else None,
    )
    first_physical_rank = next(
        (index + 1 for index, tap in enumerate(ranked) if tap in physical_ranked),
        None,
    )
    worker_failures = sum(row.get("worker_error") is not None for row in rows)
    gate = registration["eligibility_gate"]
    checks = {
        "strict_root": bool(root_row["strict_root_pass"]),
        "zero_physical": _physical_incumbent(zero_row),
        "far_value_sentinel_physical": _physical_incumbent(sentinel_row),
        "pair_preflight_point_physical": _physical_incumbent(by_tap[pair]),
        "conservative_far_improvement": (
            conservative is not None
            and conservative >= float(gate["minimum_conservative_far_improvement"])
        ),
        "local_extra_device_breadth": (
            len(physical_local)
            >= int(gate["minimum_physical_local_extra_perturbations"])
        ),
        "root_ranked_overlap": (
            len(physical_ranked)
            >= int(gate["minimum_physical_root_ranked_points"])
        ),
        "unresolved_within_limit": len(unresolved) <= int(gate["maximum_unresolved_calls"]),
        "worker_failures_zero": worker_failures <= int(gate["maximum_worker_failures"]),
        "zero_direct_tap_cost": True,
        "cartesian_domain_not_materialized": True,
    }
    return {
        "pst_branch_indices": root_row["pst_branch_indices"],
        "root_floor": root_row["root"].get("floor_value"),
        "root_ranked_taps": [list(tap) for tap in ranked],
        "physical_root_ranked_taps": [list(tap) for tap in physical_ranked],
        "physical_local_extra_perturbations": [list(tap) for tap in physical_local],
        "exact_infeasible_root_ranked_taps": [list(tap) for tap in infeasible_ranked],
        "unresolved_taps": [list(tap) for tap in unresolved],
        "first_physical_root_rank": first_physical_rank,
        "conservative_far_improvement": conservative,
        "worker_failure_count": worker_failures,
        "checks": checks,
        "eligible": all(checks.values()),
        "ac_rows": list(rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preregistered original-AC gate for fixed case30 placements."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite AC-gate result: {output}")
    registration, root, registration_sha, amendment_sha = _load_protocol()
    physical = build_preregistered_physical_bundle()
    scope = registration["physical_scope"]
    scenario = physical.scenarios.scenarios[int(scope["training_source_index"])]
    if (
        scenario.name != scope["training_profile"]
        or scenario.factor_sha256 != scope["training_factor_sha256"]
    ):
        raise ValueError("case30 AC-gate TRAIN profile identity drifted")
    factors = tuple(float(value) for value in scenario.bus_load_multipliers)
    taps = registration["registered_taps_per_placement"]
    fixed = (
        tuple(taps["zero"]),
        tuple(taps["far_value_sentinel"]),
        tuple(taps["pair_preflight_point"]),
        *(tuple(row) for row in taps["local_extra_device_perturbations"]),
    )
    root_by_placement = {
        tuple(row["pst_branch_indices"]): row for row in root["candidate_records"]
    }
    solver = registration["solver"]
    tasks = []
    placement_taps: dict[tuple[int, ...], tuple[tuple[int, ...], ...]] = {}
    for placement_row in root["advanced_placements"]:
        placement = tuple(placement_row)
        root_row = root_by_placement[placement]
        ranked = tuple(tuple(row) for row in root_row["root_ranked_taps_diagnostic_only"])
        selected_taps = tuple(dict.fromkeys((*fixed, *ranked)))
        if len(selected_taps) > int(taps["maximum_calls_per_placement"]):
            raise ValueError("case30 AC-gate call budget drifted")
        placement_taps[placement] = selected_taps
        tasks.extend(
            (
                "case30_pst4_placement_ac_gate_training",
                factors,
                placement,
                tap,
                float(solver["time_limit_seconds"]),
                float(solver["relative_gap_tolerance"]),
            )
            for tap in selected_taps
        )
    if len(tasks) > int(taps["maximum_total_calls"]):
        raise ValueError("case30 AC-gate total call budget drifted")
    started = time.perf_counter()
    solved = _parallel(tasks, min(int(args.workers), int(solver["workers"])))
    by_placement: dict[tuple[int, ...], list[dict[str, object]]] = {
        placement: [] for placement in placement_taps
    }
    for row in solved:
        by_placement[tuple(row["pst_branch_indices"])].append(row)
    records = tuple(
        _placement_record(
            registration,
            root_by_placement[placement],
            tuple(by_placement[placement]),
        )
        for placement in placement_taps
    )
    ordered = sorted(
        records,
        key=lambda row: (
            not row["eligible"],
            -len(row["physical_root_ranked_taps"]),
            row["first_physical_root_rank"] if row["first_physical_root_rank"] is not None else math.inf,
            -len(row["physical_local_extra_perturbations"]),
            len(row["exact_infeasible_root_ranked_taps"]),
            -float(row["root_floor"]),
            tuple(row["pst_branch_indices"]),
        ),
    )
    eligible = tuple(row for row in ordered if row["eligible"])
    maximum = int(registration["selection_rule"]["maximum_placements_advanced_to_bounded_M_training"])
    advanced = eligible[:maximum]
    go = bool(advanced)
    result = {
        "schema_version": "case30_pst4_13tap_placement_ac_gate_training_v1",
        "status": "TRAINING_ONLY_NOT_FORMAL_CLOSURE",
        "screen_result": "GO_BOUNDED_M_TRAINING" if go else "NO_GO",
        "claim_scope": registration["claim_scope"],
        "physical_scope": registration["physical_scope"],
        "pst": registration["pst"],
        "placement_records": list(records),
        "selection_order": [row["pst_branch_indices"] for row in ordered],
        "advanced_placements": [row["pst_branch_indices"] for row in advanced],
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment_path": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "advanced_placements": result["advanced_placements"],
        "records": [{
            "placement": row["pst_branch_indices"],
            "eligible": row["eligible"],
            "physical_root_ranked": len(row["physical_root_ranked_taps"]),
            "physical_local": len(row["physical_local_extra_perturbations"]),
            "conservative_improvement": row["conservative_far_improvement"],
            "failed_checks": [name for name, passed in row["checks"].items() if not passed],
        } for row in records],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if go else 2


if __name__ == "__main__":
    raise SystemExit(main())
