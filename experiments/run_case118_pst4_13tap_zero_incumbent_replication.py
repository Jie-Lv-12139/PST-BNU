#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_zero_incumbent_replication_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_zero_incumbent_replication_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ZERO_INCUMBENT_REPLICATION":
        raise ValueError("case118 zero-incumbent replication is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 zero-incumbent source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 zero-incumbent runner drifted")
    return registration


def main() -> int:
    registration = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 zero-incumbent output")

    case = registration["case"]
    named = build_named_publication_study(
        "case118",
        pst_count=4,
        tap_values=tuple(range(-6, 7)),
        placement_reference_artifact=ROOT / case["placement_reference"],
    )
    actual_branches = tuple(
        device.branch_index for device in named.study.pst_devices
    )
    expected_branches = tuple(case["pst_branch_indices"])
    if actual_branches != expected_branches:
        raise ValueError("case118 placement branches drifted")

    algorithm = registration["algorithm"]
    result = solve_fixed_tap_acopf(
        named.study,
        (0, 0, 0, 0),
        time_limit_seconds=float(algorithm["wall_seconds"]),
        relative_gap_tolerance=float(algorithm["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            threads=int(algorithm["threads"]),
        ),
    )
    gates = registration["hard_gates"]
    checks = {
        "feasible_status": result.status
        in {
            "OPTIMAL",
            "TIME_LIMIT_WITH_SOLUTION",
            "SUBOPTIMAL_WITH_SOLUTION",
        },
        "zero_tap": result.tap_vector == (0, 0, 0, 0),
        "objective_ceiling": math.isfinite(result.objective)
        and result.objective <= float(gates["maximum_objective"]),
        "relative_gap": math.isfinite(result.relative_gap)
        and result.relative_gap <= float(gates["maximum_relative_gap"]),
        "power_balance": math.isfinite(result.max_power_balance_residual_mva)
        and result.max_power_balance_residual_mva
        <= float(gates["physical_tolerance"]),
        "limit_violation": math.isfinite(result.max_limit_violation)
        and result.max_limit_violation <= float(gates["physical_tolerance"]),
        "complete_state": (
            len(result.pg_mw) == len(named.study.network.generators)
            and len(result.qg_mvar) == len(named.study.network.generators)
            and len(result.vm) == len(named.study.network.buses)
            and len(result.va_deg) == len(named.study.network.buses)
            and len(result.branch_from_mva) == len(named.study.network.branches)
            and len(result.branch_to_mva) == len(named.study.network.branches)
        ),
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_zero_incumbent_replication_v1",
        "status": "PASS" if passed else "PARTIAL",
        "claim_status": (
            "ZERO_INCUMBENT_REPLICATION_ONLY" if passed else "NO_GO"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "network": {
            "name": named.study.network.name,
            "dataset_version": named.study.network.dataset_version,
            "source_sha256": named.study.network.source_sha256,
        },
        "pst_branch_indices": list(actual_branches),
        "tap_domain": list(range(-6, 7)),
        "tap_step_degrees": 1.0,
        "direct_tap_cost": 0.0,
        "checks": checks,
        "ac_result": asdict(result),
        "information_scope": {
            "tap_search": False,
            "B2_or_truth_read": False,
            "master_or_SOCP_call": False,
            "role": "Reusable original-AC zero-tap incumbent only",
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
