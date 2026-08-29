#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from run_case118_api_pst4_13tap_active_load_homotopy import _study
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_h2_root_targeted_ac_gate_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_h2_root_targeted_ac_gate_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORIGINAL_AC_GATE":
        raise ValueError("case118 H2 targeted AC gate is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 H2 targeted AC source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 H2 targeted AC runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _json_safe(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _warm(record) -> MatpowerACOPFWarmStart:
    return MatpowerACOPFWarmStart(
        pg_mw=tuple(float(value) for value in record["pg_mw"]),
        qg_mvar=tuple(float(value) for value in record["qg_mvar"]),
        vm=tuple(float(value) for value in record["vm"]),
        va_deg=tuple(float(value) for value in record["va_deg"]),
    )


def _pressure_study(registration, factors):
    case = registration["case"]
    base = _study(
        float(case["alpha"]),
        tuple(int(value) for value in case["pst_branch_indices"]),
    )
    if len(factors) != len(base.network.buses):
        raise ValueError("case118 H2 pressure factor width drifted")
    return replace(
        base,
        network=replace(
            base.network,
            name=f"{base.network.name}_h2_root_targeted_ac_gate",
            buses=tuple(
                replace(bus, pd_mw=bus.pd_mw * float(factor))
                for bus, factor in zip(base.network.buses, factors)
            ),
        ),
    )


def _physical(record, tolerance: float) -> bool:
    return bool(
        record is not None
        and record["status"]
        in {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"}
        and math.isfinite(float(record["objective"]))
        and float(record["max_power_balance_residual_mva"]) <= tolerance
        and float(record["max_limit_violation"]) <= tolerance
    )


def _solve_candidate(task):
    registration, factors, label, tap, warm = task
    solver = registration["original_ac"]
    try:
        result = solve_fixed_tap_acopf(
            _pressure_study(registration, factors),
            tap,
            time_limit_seconds=float(solver["candidate_wall_seconds"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["candidate_threads"]),
            ),
            warm_start=warm,
        )
        return {
            "label": label,
            "tap_vector": list(tap),
            "result": asdict(result),
            "worker_error": None,
        }
    except Exception as exc:  # pragma: no cover - process boundary
        return {
            "label": label,
            "tap_vector": list(tap),
            "result": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 H2 targeted AC gate")
    registration, registration_sha = _load_registration()
    dc_path = ROOT / registration["dc_screen"]["path"]
    dc_payload = json.loads(dc_path.read_text(encoding="utf-8"))
    if dc_payload["status"] != "GO_ORIGINAL_AC_GATE":
        raise ValueError("case118 H2 DC screen did not admit AC")
    selected = dc_payload["selected_profile"]
    factors = tuple(float(value) for value in selected["bus_load_multipliers"])
    target_tap = tuple(int(value) for value in registration["target_tap"])
    rounded_tap = tuple(int(value) for value in registration["rounded_dc_tap"])

    h2_path = ROOT / registration["warm_start_source"]["path"]
    h2_payload = json.loads(h2_path.read_text(encoding="utf-8"))
    target_source = next(
        row
        for row in h2_payload["polish_rows"]
        if tuple(int(value) for value in row["tap_vector"]) == target_tap
    )
    base_zero_source = h2_payload["zero_original_ac_result"]
    study = _pressure_study(registration, factors)
    if study.tap_vector_count != 28_561 or study.tap_cost(ZERO) != 0.0:
        raise ValueError("case118 H2 targeted AC identity drifted")
    base_total = sum(
        bus.pd_mw
        for bus in _study(
            float(registration["case"]["alpha"]),
            tuple(registration["case"]["pst_branch_indices"]),
        ).network.buses
    )
    pressure_total = sum(bus.pd_mw for bus in study.network.buses)

    solver = registration["original_ac"]
    started = time.perf_counter()
    zero_result = solve_fixed_tap_acopf(
        study,
        ZERO,
        time_limit_seconds=float(solver["zero_wall_seconds"]),
        relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(solver["zero_threads"]),
        ),
        warm_start=_warm(base_zero_source),
    )
    zero_record = asdict(zero_result)
    zero_warm = _warm(zero_record) if _physical(
        zero_record,
        float(registration["gate"]["physical_tolerance"]),
    ) else _warm(base_zero_source)
    tasks = (
        (
            registration,
            factors,
            "root_target",
            target_tap,
            _warm(target_source),
        ),
        (
            registration,
            factors,
            "independent_dc_rounded",
            rounded_tap,
            zero_warm,
        ),
    )
    with ProcessPoolExecutor(
        max_workers=2,
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        candidate_rows = tuple(executor.map(_solve_candidate, tasks))

    tolerance = float(registration["gate"]["physical_tolerance"])
    zero_physical = _physical(zero_record, tolerance)
    evaluated = []
    for row in candidate_rows:
        physical = _physical(row["result"], tolerance)
        improvement = (
            (float(zero_record["objective"]) - float(row["result"]["objective"]))
            / abs(float(zero_record["objective"]))
            if zero_physical and physical
            else None
        )
        evaluated.append({
            **row,
            "original_ac_physical": physical,
            "improvement_over_zero_fraction": improvement,
        })
    by_label = {row["label"]: row for row in evaluated}
    target = by_label["root_target"]
    rounded = by_label["independent_dc_rounded"]
    gate = registration["gate"]
    checks = {
        "zero_original_ac_physical": zero_physical,
        "root_target_original_ac_physical": target["original_ac_physical"],
        "root_target_material_improvement": (
            target["improvement_over_zero_fraction"] is not None
            and target["improvement_over_zero_fraction"]
            >= float(gate["minimum_target_ac_improvement_fraction"])
        ),
        "root_target_far": max(abs(value) for value in target_tap)
        >= int(gate["minimum_far_tap_index"]),
        "independent_dc_candidate_physical_diagnostic": rounded[
            "original_ac_physical"
        ],
        "total_active_load_preserved": abs(pressure_total - base_total)
        <= float(gate["maximum_total_load_residual_mw"]),
        "worker_failures_zero": all(
            row["worker_error"] is None for row in evaluated
        ),
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = _json_safe({
        "schema_version": "case118_h2_root_targeted_ac_gate_v1",
        "status": "GO_STRICT_ROOT" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_ORIGINAL_AC_GATE_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "pressure_profile": {
            "group_size": selected["group_size"],
            "tau": selected["tau"],
            "recipient_bus_ids": selected["recipient_bus_ids"],
            "donor_bus_ids": selected["donor_bus_ids"],
            "bus_load_multipliers": list(factors),
            "minimum_multiplier": min(factors),
            "maximum_multiplier": max(factors),
            "total_active_load_mw": pressure_total,
            "total_active_load_residual_mw": pressure_total - base_total,
        },
        "zero_result": zero_record,
        "candidate_rows": evaluated,
        "checks": checks,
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
        "zero_objective": zero_record.get("objective"),
        "target_objective": (
            None if target["result"] is None else target["result"]["objective"]
        ),
        "target_improvement_fraction": target[
            "improvement_over_zero_fraction"
        ],
        "rounded_objective": (
            None if rounded["result"] is None else rounded["result"]["objective"]
        ),
        "rounded_improvement_fraction": rounded[
            "improvement_over_zero_fraction"
        ],
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
