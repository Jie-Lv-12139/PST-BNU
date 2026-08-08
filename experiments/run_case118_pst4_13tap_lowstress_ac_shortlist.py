#!/usr/bin/env python3
from __future__ import annotations

import copy
import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

from run_case118_pst4_13tap_solver_aligned_pressure_screen import (
    _dc_row,
    _pressure_study,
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
    / "case118_pst4_13tap_lowstress_ac_shortlist_retry_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_lowstress_ac_shortlist_v2.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_json_safe(item) for item in value)
    return value


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_LOWSTRESS_AC_SHORTLIST":
        raise ValueError("case118 low-stress AC shortlist is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 low-stress AC source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 low-stress AC runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _profile_registration(registration, profile):
    configured = copy.deepcopy(registration)
    configured["pressure_ray"]["uniform_load_scale"] = float(
        profile["uniform_load_scale"]
    )
    return configured


def _physical(result, tolerance: float) -> bool:
    return bool(
        result is not None
        and result.status in {
            "OPTIMAL",
            "TIME_LIMIT_WITH_SOLUTION",
            "SUBOPTIMAL_WITH_SOLUTION",
        }
        and math.isfinite(result.objective)
        and result.max_power_balance_residual_mva <= tolerance
        and result.max_limit_violation <= tolerance
    )


def _solve_profile(task):
    registration, profile, dc_tap = task
    configured = _profile_registration(registration, profile)
    study, factors = _pressure_study(configured, float(profile["tau"]))
    solver = registration["original_ac"]
    try:
        zero = solve_fixed_tap_acopf(
            study,
            ZERO,
            time_limit_seconds=float(solver["wall_seconds_per_tap"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["threads_per_profile"]),
            ),
        )
        zero_warm = MatpowerACOPFWarmStart(
            pg_mw=zero.pg_mw,
            qg_mvar=zero.qg_mvar,
            vm=zero.vm,
            va_deg=zero.va_deg,
        )
        root_first = tuple(
            int(value) for value in registration["root_first_tap_vector"]
        )
        root_result = solve_fixed_tap_acopf(
            study,
            root_first,
            time_limit_seconds=float(solver["wall_seconds_per_tap"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["threads_per_profile"]),
            ),
            warm_start=zero_warm,
        )
        candidate = solve_fixed_tap_acopf(
            study,
            dc_tap,
            time_limit_seconds=float(solver["wall_seconds_per_tap"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["threads_per_profile"]),
            ),
            warm_start=zero_warm,
        )
        return {
            "name": profile["name"],
            "uniform_load_scale": float(profile["uniform_load_scale"]),
            "tau": float(profile["tau"]),
            "bus_load_multipliers": list(factors),
            "root_first_tap_vector": list(root_first),
            "dc_rounded_tap_vector": list(dc_tap),
            "zero_result": asdict(zero),
            "root_first_result": asdict(root_result),
            "dc_candidate_result": asdict(candidate),
            "worker_error": None,
        }
    except Exception as exc:  # pragma: no cover - process boundary
        return {
            "name": profile["name"],
            "uniform_load_scale": float(profile["uniform_load_scale"]),
            "tau": float(profile["tau"]),
            "bus_load_multipliers": list(factors),
            "root_first_tap_vector": list(registration["root_first_tap_vector"]),
            "dc_rounded_tap_vector": list(dc_tap),
            "zero_result": None,
            "root_first_result": None,
            "dc_candidate_result": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 low-stress AC shortlist")
    registration, registration_sha = _load_registration()
    profiles = tuple(registration["profiles"])
    started = time.perf_counter()
    dc_rows = []
    for profile in profiles:
        configured = _profile_registration(registration, profile)
        dc = _dc_row(configured, float(profile["tau"]))
        dc["name"] = profile["name"]
        dc["uniform_load_scale"] = float(profile["uniform_load_scale"])
        dc_rows.append(dc)
    dc_by_name = {row["name"]: row for row in dc_rows}
    tasks = tuple(
        (
            registration,
            profile,
            tuple(dc_by_name[profile["name"]]["rounded_tap_vector"]),
        )
        for profile in profiles
    )
    with ProcessPoolExecutor(
        max_workers=min(
            int(registration["original_ac"]["profile_workers"]),
            len(tasks),
        ),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        solved = tuple(executor.map(_solve_profile, tasks))

    tolerance = float(registration["gate"]["physical_tolerance"])
    rows = []
    for item in solved:
        zero = item["zero_result"]
        root_result = item["root_first_result"]
        candidate = item["dc_candidate_result"]
        zero_physical = _physical_record(zero, tolerance)
        root_physical = _physical_record(root_result, tolerance)
        candidate_physical = _physical_record(candidate, tolerance)
        candidate_improvement = (
            (float(zero["objective"]) - float(candidate["objective"]))
            / abs(float(zero["objective"]))
            if zero_physical and candidate_physical
            else None
        )
        root_improvement = (
            (float(zero["objective"]) - float(root_result["objective"]))
            / abs(float(zero["objective"]))
            if zero_physical and root_physical
            else None
        )
        rows.append({
            **item,
            "dc_improvement_fraction": dc_by_name[item["name"]][
                "discrete_improvement_fraction"
            ],
            "zero_original_ac_physical": zero_physical,
            "root_first_original_ac_physical": root_physical,
            "dc_candidate_original_ac_physical": candidate_physical,
            "root_first_improvement_fraction": root_improvement,
            "dc_candidate_improvement_fraction": candidate_improvement,
        })

    gate = registration["gate"]
    passing = [
        row for row in rows
        if row["worker_error"] is None
        and row["zero_original_ac_physical"]
        and row["root_first_original_ac_physical"]
        and row["dc_candidate_original_ac_physical"]
        and row["dc_candidate_improvement_fraction"]
        >= float(gate["minimum_economic_improvement_fraction"])
        and row["root_first_improvement_fraction"]
        >= float(gate["minimum_root_first_improvement_fraction"])
    ]
    frozen_order = tuple(profile["name"] for profile in profiles)
    passing.sort(key=lambda row: frozen_order.index(row["name"]))
    selected = passing[0] if passing else None
    checks = {
        "worker_failures_zero": all(row["worker_error"] is None for row in rows),
        "material_root_reachable_profile_found": selected is not None,
        "zero_direct_tap_cost": True,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_lowstress_ac_shortlist_v1",
        "status": "GO_LONG_M" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_AC_SHORTLIST_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "pressure_ray": registration["pressure_ray"],
        "dc_rows": dc_rows,
        "original_ac_rows": rows,
        "selected_factor_only_profile": (
            None if selected is None else {
                "name": selected["name"],
                "uniform_load_scale": selected["uniform_load_scale"],
                "tau": selected["tau"],
                "bus_load_multipliers": selected["bus_load_multipliers"],
                "pst_branch_indices": registration["case"]["pst_branch_indices"],
                "tap_domain": registration["case"]["tap_domain"],
                "tap_step_degrees": registration["case"]["tap_step_degrees"],
                "direct_tap_cost": 0.0,
                "analytical_cartesian_count": 28_561,
                "cartesian_domain_may_be_materialized": False,
            }
        ),
        "checks": checks,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(
            _json_safe(payload), indent=2, sort_keys=True, allow_nan=False
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(_json_safe({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": payload["status"],
        "selected_factor_only_profile": payload["selected_factor_only_profile"],
        "rows": [
            {
                "name": row["name"],
                "zero_physical": row["zero_original_ac_physical"],
                "root_first_physical": row["root_first_original_ac_physical"],
                "candidate_physical": row["dc_candidate_original_ac_physical"],
                "root_first_improvement_fraction": row["root_first_improvement_fraction"],
                "candidate_improvement_fraction": row["dc_candidate_improvement_fraction"],
            }
            for row in rows
        ],
        "failed_checks": [name for name, value in checks.items() if not value],
        "wall_seconds": payload["wall_seconds"],
    }), indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


def _physical_record(record, tolerance: float) -> bool:
    return bool(
        record is not None
        and record["status"] in {
            "OPTIMAL",
            "TIME_LIMIT_WITH_SOLUTION",
            "SUBOPTIMAL_WITH_SOLUTION",
        }
        and math.isfinite(float(record["objective"]))
        and float(record["max_power_balance_residual_mva"]) <= tolerance
        and float(record["max_limit_violation"]) <= tolerance
    )


if __name__ == "__main__":
    raise SystemExit(main())
