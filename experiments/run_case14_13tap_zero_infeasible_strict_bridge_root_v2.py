#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    _zero_infeasibility_certificate,
)
from run_case14_13tap_zero_infeasible_strict_bridge_gate import _floor_task


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_strict_bridge_root_v2_preregistration.json"
)
RESULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_strict_bridge_root_v2.json"
)
GO_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_strict_bridge_root_v2_go_gate.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 corrected robust-feasibility order-two root gate."
    )
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if RESULT_OUTPUT.exists() or GO_OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case14 root V2 artifacts")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_ROOT_V2":
        raise ValueError("case14 root V2 registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    scenario_source = registration["scenario_source"]
    scenario_path = ROOT / scenario_source["path"]
    scenarios = json.loads(scenario_path.read_text(encoding="utf-8"))
    ac_source = registration["v1_ac_source"]
    ac_path = ROOT / ac_source["path"]
    ac_result = json.loads(ac_path.read_text(encoding="utf-8"))
    if (
        scenarios["scenario_set_fingerprint"]
        != scenario_source["scenario_set_fingerprint"]
        or ac_result["scenario_set_fingerprint"]
        != scenario_source["scenario_set_fingerprint"]
    ):
        raise ValueError("case14 root V2 scenario identity drifted")

    ac_checks = ac_result["ac_gate"]["checks"]
    false_checks = sorted(
        name for name, passed in ac_checks.items() if not passed
    )
    zero_rows = tuple(
        row
        for row in ac_result["ac_gate"]["rows"]
        if row["tap_vector"] == [0, 0, 0, 0]
    )
    semantic_checks = {
        "v1_remains_no_go": (
            ac_result["authorization"] == "NO_GO"
            and ac_result["status"]
            == "NO_GO_PARTIAL_CASE14_ZERO_INFEASIBLE_STRICT_BRIDGE"
        ),
        "v1_root_not_executed": (
            not ac_result["root_gate"]["executed"]
            and not ac_result["root_gate"]["pass"]
        ),
        "only_overstrong_v1_check_failed": false_checks
        == ["zero_infeasible_all_formal_scenarios"],
        "all_three_zero_rows_resolved_without_worker_failure": (
            len(zero_rows) == 3
            and all(row["worker_error"] is None for row in zero_rows)
            and all(
                row["solver_status"] == "INFEASIBLE"
                or (
                    row["physical_status"] == "PASS"
                    and row["objective"] is not None
                )
                for row in zero_rows
            )
        ),
        "zero_infeasible_in_at_least_one_enforced_scenario": any(
            _zero_infeasibility_certificate(row) for row in zero_rows
        ),
        "factor_only_scenario_artifact": all(
            scenarios["information_firewall"][key]
            for key in (
                "contains_only_case_identity_and_load_factors",
                "future_master_may_read",
            )
        )
        and not any(
            scenarios["information_firewall"][key]
            for key in (
                "contains_screened_tap_truth",
                "contains_screened_objective",
                "contains_ac_state",
                "contains_master_bound",
            )
        ),
    }
    if not all(semantic_checks.values()):
        raise ValueError("case14 corrected robust-feasibility admission failed")

    root_protocol = registration["root_gate"]
    branches = tuple(int(value) for value in scenarios["pst_branch_indices"])
    root_tasks = tuple(
        (
            name,
            tuple(factors),
            branches,
            float(root_protocol["core_weight"]),
            int(root_protocol["anchor_interaction_order"]),
        )
        for name, factors in zip(
            scenarios["scenario_names"],
            scenarios["bus_load_multiplier_rows"],
        )
    )
    started = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=min(int(args.workers), len(root_tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        records = tuple(pool.map(_floor_task, root_tasks))

    expected = root_protocol["structural_expectation"]
    root_checks = {
        "all_scenarios_pass": all(row["status"] == "PASS" for row in records),
        "all_floors_finite": all(
            math.isfinite(float(row["floor_value"]))
            for row in records
            if row["status"] != "SOLVER_FAILURE"
        )
        and all(row["status"] != "SOLVER_FAILURE" for row in records),
        "exact_anchor_counts": all(
            row.get("anchor_count") == expected["anchor_count"]
            for row in records
        ),
        "exact_cut_counts": all(
            row.get("cut_count") == expected["cut_count"] for row in records
        ),
        "exact_selector_structure": all(
            row.get("selector_width") == expected["selector_width"]
            and row.get("selector_block_sizes")
            == expected["selector_block_sizes"]
            for row in records
        ),
        "strict_dual_gap": all(
            row.get("max_dual_objective_gap", math.inf)
            <= root_protocol["maximum_dual_objective_gap"]
            for row in records
        ),
        "noncartesian": all(
            row.get("anchor_count", math.inf)
            < registration["cartesian_size_metadata_only"]
            for row in records
        ),
    }
    passed = all(root_checks.values())
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_strict_bridge_root_v2"
        ),
        "status": (
            "PASS_CASE14_ZERO_INFEASIBLE_STRICT_ROOT_V2"
            if passed
            else "NO_GO_PARTIAL_CASE14_ZERO_INFEASIBLE_STRICT_ROOT_V2"
        ),
        "authorization": "GO_M_PREREGISTRATION" if passed else "NO_GO",
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "scenario_set_artifact_sha256": _sha256(scenario_path),
        "scenario_set_fingerprint": scenarios["scenario_set_fingerprint"],
        "v1_ac_result_sha256": _sha256(ac_path),
        "semantic_correction_checks": semantic_checks,
        "root_checks": root_checks,
        "root_records": records,
        "wall_seconds": time.perf_counter() - started,
        "claim_status": (
            "ROOT_GATE_ONLY_NOT_KOCUK_LUO_CLOSURE"
            if passed
            else "PARTIAL_NOT_COMPLETE"
        ),
        "information_firewall": registration["information_firewall"],
    }
    _write(RESULT_OUTPUT, result)
    gate = {
        "schema_version": (
            "case14_13tap_zero_infeasible_strict_bridge_root_v2_go_gate"
        ),
        "authorization": result["authorization"],
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "scenario_set_artifact_sha256": _sha256(scenario_path),
        "scenario_set_fingerprint": scenarios["scenario_set_fingerprint"],
        "v1_ac_result_sha256": _sha256(ac_path),
        "root_v2_result_sha256": _sha256(RESULT_OUTPUT),
        "information_release": "BOOLEAN_GO_AND_HASHES_ONLY",
    }
    _write(GO_OUTPUT, gate)
    print(json.dumps({
        "output": str(RESULT_OUTPUT.relative_to(ROOT)),
        "authorization": result["authorization"],
        "root_checks": root_checks,
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
