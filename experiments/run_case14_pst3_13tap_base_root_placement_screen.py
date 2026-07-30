#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _exact_infeasible,
    _maximum_loading,
    _root_record,
)
from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    ZERO,
    _parallel,
    _physical,
    _rank_root_taps,
    _sha256,
    build_bridge_study,
)
from experiments.run_pst_cycle_identifiability_audit import (
    _cycle_projection,
)
from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_base_root_placement_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_base_root_placement_training_v1.json"
)


def _strict_root(record, gate) -> bool:
    return (
        record.get("status") == "PASS"
        and record.get("anchor_count")
        == gate["expected_anchor_count_per_placement"]
        and record.get("cut_count")
        == gate["expected_cut_count_per_placement"]
        and record.get("selector_width") == gate["expected_selector_width"]
        and record.get("selector_block_sizes")
        == gate["expected_selector_block_sizes"]
        and float(record["max_dual_objective_gap"])
        <= float(gate["maximum_dual_objective_gap"])
    )


def _topology_record(branches: tuple[int, ...]) -> tuple[int, float]:
    study = build_bridge_study(branches)
    projection = _cycle_projection(study.network, branches)
    singular = np.linalg.svd(projection, compute_uv=False)
    positive = tuple(float(value) for value in singular if value > 1e-9)
    return (
        int(np.linalg.matrix_rank(projection, tol=1e-9)),
        min(positive, default=0.0),
    )


def _resolved(row, gap_tolerance: float) -> bool:
    return _physical(row, gap_tolerance) or _exact_infeasible(row)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Base-load strict-root/original-AC admission for new full-rank "
            "case14 three-PST placements."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite case14 base placement screen: {output}"
        )

    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_BASE_ADMISSION":
        raise ValueError("case14 base placement registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 base placement source drifted: {source['path']}"
            )

    candidates = registration["candidate_placements"]
    root_gate = registration["root_order_stage"]
    ac_gate = registration["original_ac_stage"]
    decision = registration["decision_gate"]
    if len(candidates) > int(root_gate["maximum_root_count"]):
        raise ValueError("case14 base placement root budget drifted")

    started = time.perf_counter()
    working = []
    tasks = []
    for index, candidate in enumerate(candidates, start=1):
        branches = tuple(candidate["pst_branch_indices"])
        rank, sigma = _topology_record(branches)
        if (
            rank != int(candidate["cycle_projection_rank"])
            or abs(
                sigma
                - float(
                    candidate[
                        "cycle_projection_minimum_singular_value"
                    ]
                )
            )
            > 1e-12
        ):
            raise ValueError(
                f"case14 base placement topology drifted: {branches}"
            )
        study = build_bridge_study(branches)
        floor, root = _root_record(study, registration)
        strict = floor is not None and _strict_root(root, root_gate)
        ranked = (
            _rank_root_taps(
                study,
                floor,
                int(root_gate["ranked_tap_count_per_strict_placement"]),
            )
            if strict
            else ()
        )
        label = f"case14_base_placement_{index:02d}"
        factors = tuple(1.0 for _ in study.network.buses)
        for tap in (ZERO, *ranked):
            tasks.append((
                label,
                factors,
                branches,
                tap,
                float(ac_gate["time_limit_seconds"]),
                float(ac_gate["relative_gap_tolerance"]),
            ))
        working.append({
            "candidate": candidate,
            "label": label,
            "rank": rank,
            "sigma": sigma,
            "floor": floor,
            "root": root,
            "strict_root": strict,
            "ranked": ranked,
            "study": study,
        })

    if len(tasks) > int(ac_gate["maximum_total_calls"]):
        raise ValueError("case14 base placement AC budget drifted")
    ac_rows = _parallel(
        tuple(tasks),
        min(int(args.workers), int(ac_gate["workers"])),
    )
    by_label_tap = {
        (
            str(row["label"]),
            tuple(int(value) for value in row["tap_vector"]),
        ): row
        for row in ac_rows
    }

    gap_tolerance = float(ac_gate["relative_gap_tolerance"])
    placement_records = []
    for item in working:
        label = item["label"]
        ranked = item["ranked"]
        zero = by_label_tap.get((label, ZERO))
        ranked_rows = tuple(
            by_label_tap[(label, tap)] for tap in ranked
        )
        physical_ranked = tuple(
            tap
            for tap, row in zip(ranked, ranked_rows)
            if _physical(row, gap_tolerance)
        )
        physical_multi_far = tuple(
            tap
            for tap in physical_ranked
            if (
                max(abs(value) for value in tap)
                >= int(decision["far_tap_minimum_index"])
                and sum(int(value != 0) for value in tap)
                >= int(decision["minimum_active_devices_for_far_breadth"])
            )
        )
        unresolved = tuple(
            tuple(int(value) for value in row["tap_vector"])
            for row in ((zero,) if zero is not None else ())
            + ranked_rows
            if not _resolved(row, gap_tolerance)
        )
        zero_physical = (
            zero is not None and _physical(zero, gap_tolerance)
        )
        best_tap = min(
            physical_ranked,
            key=lambda tap: float(by_label_tap[(label, tap)]["objective"]),
            default=None,
        )
        best_objective = (
            None
            if best_tap is None
            else float(by_label_tap[(label, best_tap)]["objective"])
        )
        zero_objective = (
            float(zero["objective"]) if zero_physical else None
        )
        degradation = (
            None
            if best_objective is None or zero_objective is None
            else (best_objective - zero_objective) / abs(zero_objective)
        )
        root_gap = (
            None
            if item["floor"] is None or best_objective is None
            else max(
                0.0,
                (
                    best_objective
                    - float(item["floor"].floor_value)
                )
                / abs(best_objective),
            )
        )
        best_loading = (
            None
            if best_tap is None
            else _maximum_loading(
                item["study"].network,
                by_label_tap[(label, best_tap)],
            )
        )
        checks = {
            "strict_root": item["strict_root"],
            "physical_zero": zero_physical,
            "physical_ranked_breadth": (
                len(physical_ranked)
                >= int(decision["minimum_physical_root_ranked_taps"])
            ),
            "physical_multi_active_far_breadth": (
                len(physical_multi_far)
                >= int(
                    decision["minimum_physical_multi_active_far_taps"]
                )
            ),
            "best_ranked_not_materially_worse_than_zero": (
                degradation is not None
                and degradation
                <= float(
                    decision[
                        "maximum_best_ranked_vs_zero_degradation"
                    ]
                )
            ),
            "root_floor_not_catastrophic": (
                root_gap is not None
                and root_gap
                <= float(decision["maximum_root_relative_gap"])
            ),
            "all_ac_outcomes_resolved": len(unresolved) == 0,
            "zero_direct_tap_cost": (
                item["study"].tap_cost(ZERO) == 0.0
            ),
            "cartesian_domain_not_materialized": True,
        }
        placement_records.append({
            "candidate_id": item["candidate"]["candidate_id"],
            "pst_branch_indices": item["candidate"]["pst_branch_indices"],
            "pst_branch_endpoints": item["candidate"][
                "pst_branch_endpoints"
            ],
            "cycle_projection_rank": item["rank"],
            "cycle_projection_minimum_singular_value": item["sigma"],
            "root": item["root"],
            "root_ranked_taps": [list(tap) for tap in ranked],
            "original_ac_rows": [zero, *ranked_rows] if zero else [],
            "physical_root_ranked_taps": [
                list(tap) for tap in physical_ranked
            ],
            "physical_multi_active_far_taps": [
                list(tap) for tap in physical_multi_far
            ],
            "unresolved_taps": [list(tap) for tap in unresolved],
            "best_physical_root_ranked_tap": (
                None if best_tap is None else list(best_tap)
            ),
            "base_zero_objective": zero_objective,
            "best_physical_root_ranked_objective": best_objective,
            "best_ranked_vs_zero_degradation": degradation,
            "root_relative_gap": root_gap,
            "best_ranked_maximum_loading_ratio": best_loading,
            "checks": checks,
            "placement_pass": all(checks.values()),
        })

    passing = tuple(
        row for row in placement_records if row["placement_pass"]
    )
    selected = min(
        passing,
        key=lambda row: (
            -len(row["physical_root_ranked_taps"]),
            -len(row["physical_multi_active_far_taps"]),
            float(row["best_ranked_vs_zero_degradation"]),
            float(row["root_relative_gap"]),
            -float(row["cycle_projection_minimum_singular_value"]),
            tuple(row["pst_branch_indices"]),
        ),
        default=None,
    )
    worker_failures = sum(
        row["worker_error"] is not None for row in ac_rows
    )
    result = {
        "schema_version": (
            "case14_pst3_13tap_base_root_placement_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_PRESSURE_DESIGN_PREREGISTRATION"
            if selected is not None and worker_failures == 0
            else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "physical_scope": registration["physical_scope"],
        "topology_prefilter": registration["topology_prefilter"],
        "pst": registration["pst"],
        "placement_records": placement_records,
        "selected_placement": (
            None
            if selected is None
            else {
                "candidate_id": selected["candidate_id"],
                "pst_branch_indices": selected["pst_branch_indices"],
                "pst_branch_endpoints": selected["pst_branch_endpoints"],
                "cycle_projection_minimum_singular_value": selected[
                    "cycle_projection_minimum_singular_value"
                ],
                "training_direction_tap": selected[
                    "best_physical_root_ranked_tap"
                ],
                "training_direction_role": (
                    "PRESSURE_DESIGN_ONLY_FORBIDDEN_FROM_FUTURE_MASTER"
                ),
            }
        ),
        "strict_root_count": sum(
            row["root"]["status"] == "PASS"
            and row["checks"]["strict_root"]
            for row in placement_records
        ),
        "original_ac_call_count": len(ac_rows),
        "worker_failure_count": worker_failures,
        "cartesian_domain_materialized": False,
        "master_called": False,
        "b2_called": False,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": hashlib.sha256(raw).hexdigest(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "strict_root_count": result["strict_root_count"],
        "original_ac_call_count": result["original_ac_call_count"],
        "worker_failure_count": worker_failures,
        "selected_placement": result["selected_placement"],
        "placement_summary": [
            {
                "candidate_id": row["candidate_id"],
                "root_status": row["root"]["status"],
                "physical_ranked_count": len(
                    row["physical_root_ranked_taps"]
                ),
                "physical_multi_far_count": len(
                    row["physical_multi_active_far_taps"]
                ),
                "best_degradation": row[
                    "best_ranked_vs_zero_degradation"
                ],
                "root_gap": row["root_relative_gap"],
                "pass": row["placement_pass"],
            }
            for row in placement_records
        ],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if result["screen_result"].startswith("GO_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
