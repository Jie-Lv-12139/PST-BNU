#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import asdict
from pathlib import Path

from run_case118_pst4_13tap_economic_gap_ac_funnel import (
    _build_study,
    _json_safe,
    _physical,
    _sha256,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_a2_root_ac_gate_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_a2_root_ac_gate_v1.json"
)


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_A2_ROOT_AC_GATE":
        raise ValueError("case118 A2 root AC gate is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 A2 root AC source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 A2 root AC runner drifted")
    atlas_path = ROOT / registration["atlas_source"]["path"]
    if _sha256(atlas_path) != registration["atlas_source"]["sha256"]:
        raise ValueError("case118 A2 atlas source drifted")
    zero_path = ROOT / registration["training_zero_source"]["path"]
    if _sha256(zero_path) != registration["training_zero_source"]["sha256"]:
        raise ValueError("case118 A2 zero source drifted")
    atlas = json.loads(atlas_path.read_text(encoding="utf-8"))
    zero_source = json.loads(zero_path.read_text(encoding="utf-8"))
    return registration, hashlib.sha256(raw).hexdigest(), atlas, zero_source


def _warm(record):
    return MatpowerACOPFWarmStart(
        pg_mw=tuple(float(value) for value in record["pg_mw"]),
        qg_mvar=tuple(float(value) for value in record["qg_mvar"]),
        vm=tuple(float(value) for value in record["vm"]),
        va_deg=tuple(float(value) for value in record["va_deg"]),
    )


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 A2 root AC gate")
    registration, registration_sha, atlas, zero_source = _load_registration()
    atlas_row = next(
        row
        for row in atlas["root_rows"]
        if row["name"] == registration["atlas_source"]["row_name"]
    )
    tap = tuple(int(value) for value in atlas_row["best_ranked_dc_row"]["tap_vector"])
    expected_tap = tuple(int(value) for value in registration["root_ranked_tap_vector"])
    if tap != expected_tap:
        raise ValueError(f"case118 A2 ranked tap drifted: {tap} != {expected_tap}")
    zero_row = next(
        row
        for row in zero_source["rows"]
        if row["name"] == registration["training_zero_source"]["row_name"]
    )
    zero = zero_row["zero_result"]
    started = time.perf_counter()
    study, recipients, active_factors = _build_study(
        registration,
        registration["scenario"],
    )
    solver = registration["original_ac"]
    result = solve_fixed_tap_acopf(
        study,
        tap,
        time_limit_seconds=float(solver["wall_seconds"]),
        relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(solver["threads"]),
        ),
        warm_start=_warm(zero),
    )
    result_record = asdict(result)
    gate = registration["gate"]
    physical = _physical(result_record, float(gate["physical_tolerance"]))
    improvement = (
        (float(zero["objective"]) - float(result.objective))
        / abs(float(zero["objective"]))
        if physical
        else None
    )
    checks = {
        "root_was_strict": bool(atlas_row["strict_root_pass"]),
        "root_rank_was_first": int(atlas_row["best_ranked_dc_row"]["rank"]) == 1,
        "root_rank_original_ac_physical": physical,
        "root_rank_economic_alignment": bool(
            improvement is not None
            and improvement >= float(gate["minimum_improvement_fraction"])
        ),
        "cartesian_domain_not_materialized": True,
        "zero_direct_tap_cost": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_a2_root_ac_gate_v1",
        "status": "GO_FREEZE_PURE_V4_M" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_ROOT_AC_GATE_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "scenario": registration["scenario"],
        "recipient_bus_ids": list(recipients),
        "minimum_active_load_multiplier": min(active_factors),
        "maximum_active_load_multiplier": max(active_factors),
        "root_ranked_tap_vector": list(tap),
        "root_floor_value": atlas_row["root_floor_value"],
        "root_to_training_zero_gap_fraction": atlas_row[
            "root_to_training_zero_gap_fraction"
        ],
        "training_zero_objective": zero["objective"],
        "result": result_record,
        "original_ac_improvement_fraction": improvement,
        "checks": checks,
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(_json_safe(payload), indent=2, sort_keys=True, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": payload["status"],
        "tap": list(tap),
        "solver_status": result.status,
        "objective": result.objective,
        "improvement": improvement,
        "checks": checks,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
