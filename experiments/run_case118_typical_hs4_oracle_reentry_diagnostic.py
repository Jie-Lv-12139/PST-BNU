#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import MatpowerACOPFSolveOptions, solve_fixed_tap_acopf
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition

from run_case118_typical_pst4_13tap_hs4_v4_closure import _formal_study


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_typical_hs4_oracle_reentry_diagnostic_retry_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_typical_hs4_oracle_reentry_diagnostic_v2.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_DIAGNOSTIC_BEFORE_EXECUTION":
        raise ValueError("case118 oracle reentry diagnostic is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 diagnostic source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner_sha256"]:
        raise ValueError("case118 diagnostic runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _finite_or_none(value: float) -> float | None:
    return float(value) if math.isfinite(float(value)) else None


def _json_safe(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 diagnostic output")
    registration, registration_sha = _load_registration()
    formal_path = ROOT / registration["formal_scenario_preregistration"]
    formal_registration = json.loads(formal_path.read_text(encoding="utf-8"))
    study, _ = _formal_study(formal_registration)
    if study.tap_vector_count != 28_561:
        raise ValueError("case118 diagnostic domain drifted")

    zero_config = registration["zero_incumbent"]
    zero = solve_fixed_tap_acopf(
        study,
        (0, 0, 0, 0),
        time_limit_seconds=float(zero_config["wall_seconds"]),
        relative_gap_tolerance=float(zero_config["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(zero_config["threads"]),
        ),
    )
    if zero.status not in {
        "OPTIMAL",
        "TIME_LIMIT_WITH_SOLUTION",
        "SUBOPTIMAL_WITH_SOLUTION",
    }:
        raise RuntimeError(f"fresh zero incumbent failed: {zero.status}")

    method = registration["method"]
    variable_names = tuple(
        name
        for device in study.pst_devices
        for name in (
            f"cij_{device.branch_index}",
            f"sij_{device.branch_index}",
        )
    )
    result = solve_matpower_luo_decomposition(
        study,
        method="M",
        relative_gap_tolerance=float(method["relative_gap_tolerance"]),
        max_iterations=int(method["max_iterations"]),
        max_wall_seconds=float(method["main_wall_seconds"]),
        oracle_ac_time_limit_seconds=float(method["oracle_ac_time_limit_seconds"]),
        scenario_parallel_workers=1,
        scenario_parallel_backend="spawn_process",
        scenario_worker_max_tasks_per_child=1,
        ac_solver_threads_per_worker=int(method["threads"]),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(method["threads"]),
        perspective_obbt_wall_fraction=float(
            method["perspective_obbt_wall_fraction"]
        ),
        spatial_continuation_wall_fraction=float(
            method["spatial_continuation_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            method["partition_reference_max_rounds"]
        ),
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            method["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=1_000_000.0,
        leaf_local_parametric_obbt_max_targets=0,
        max_spatial_nodes=int(method["max_spatial_nodes"]),
        perspective_core_weight=float(method["perspective_core_weight"]),
        perspective_anchor_interaction_order=1,
        fractional_reanchor_interaction_order=2,
        fractional_reanchor_max_rounds=2,
        parametric_obbt_variable_names=variable_names,
        require_branching_certificate=False,
        initial_tap_vector=(0, 0, 0, 0),
        initial_ac_incumbent=zero,
    )

    iterations = [asdict(item) for item in result.iterations]
    oracles = [
        {
            "tap_vector": list(item.tap_vector),
            "ac_status": item.ac_status,
            "physical_ac_upper_bound": (
                math.isfinite(item.upper_bound)
                and item.ac_balance_residual <= 1e-6
                and item.ac_limit_violation <= 1e-6
            ),
            "lower_bound": _finite_or_none(item.lower_bound),
            "upper_bound": _finite_or_none(item.upper_bound),
            "spatial_status": item.spatial_status,
            "spatial_nodes": item.spatial_nodes,
            "frontier_leaf_count": item.frontier_leaf_count,
            "missing_dual_leaf_count": item.missing_dual_leaf_count,
            "leaf_parametric_status": item.leaf_parametric_status,
            "ac_balance_residual": _finite_or_none(item.ac_balance_residual),
            "ac_limit_violation": _finite_or_none(item.ac_limit_violation),
            "wall_seconds": item.wall_seconds,
            "worker_error": item.worker_error,
        }
        for item in result.oracles
    ]
    nonzero_physical = [
        item
        for item in oracles
        if any(item["tap_vector"]) and item["physical_ac_upper_bound"]
    ]
    record = _json_safe({
        "schema_version": "case118_typical_hs4_oracle_reentry_diagnostic_v2",
        "status": (
            "GO_LONGER_AC_ORACLE_FORMAL_RETRY"
            if nonzero_physical else "PARTIAL_NO_NONZERO_AC_REENTRY"
        ),
        "claim_scope": "TRAINING_DIAGNOSTIC_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "formal_scenario_preregistration": registration[
            "formal_scenario_preregistration"
        ],
        "information_firewall": registration["information_firewall"],
        "zero_incumbent": asdict(zero),
        "summary": {
            "best_tap_vector": (
                list(result.best_tap_vector)
                if result.best_tap_vector is not None else None
            ),
            "lower_bound": _finite_or_none(result.lower_bound),
            "upper_bound": _finite_or_none(result.upper_bound),
            "relative_gap": _finite_or_none(result.relative_gap),
            "termination_reason": result.termination_reason,
            "master_iterations": result.master_iteration_count,
            "nonzero_physical_oracle_count": len(nonzero_physical),
            "evaluated_tap_vectors": [
                list(tap) for tap in result.evaluated_tap_vectors
            ],
            "strict_luo_status": result.strict_luo_status,
            "integrated_kocuk_luo_status": (
                result.integrated_kocuk_luo_status
            ),
            "wall_seconds": result.wall_seconds,
        },
        "iterations": iterations,
        "oracles": oracles,
    })
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": record["status"],
        "summary": record["summary"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
