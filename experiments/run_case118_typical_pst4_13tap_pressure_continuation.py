#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

from run_case118_api_pst4_13tap_active_load_root_reachability import (
    _dual_acceptable,
)
from run_case118_pst4_13tap_active_only_tightness_atlas import (
    _active_only_study,
    _dc_row,
    _json_safe,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_typical_pst4_13tap_highscale_continuation_retry_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_typical_pst4_13tap_highscale_continuation_v2.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str, dict[str, object]]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_PRESSURE_CONTINUATION":
        raise ValueError("case118 pressure continuation is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 pressure continuation source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 pressure continuation runner drifted")
    source = ROOT / registration["training_warm_source"]["path"]
    if _sha256(source) != registration["training_warm_source"]["sha256"]:
        raise ValueError("case118 training warm source drifted")
    source_payload = json.loads(source.read_text(encoding="utf-8"))
    return registration, hashlib.sha256(raw).hexdigest(), source_payload


def _warm(record) -> MatpowerACOPFWarmStart:
    return MatpowerACOPFWarmStart(
        pg_mw=tuple(float(value) for value in record["pg_mw"]),
        qg_mvar=tuple(float(value) for value in record["qg_mvar"]),
        vm=tuple(float(value) for value in record["vm"]),
        va_deg=tuple(float(value) for value in record["va_deg"]),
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


def _solve_ac(study, tap, registration, warm):
    try:
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(registration["original_ac"]["wall_seconds"]),
            relative_gap_tolerance=float(
                registration["original_ac"]["relative_gap_tolerance"]
            ),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(registration["original_ac"]["threads_per_profile"]),
            ),
            warm_start=warm,
        )
        return asdict(result), None
    except Exception as exc:  # pragma: no cover - solver boundary
        return None, f"{type(exc).__name__}: {exc}"


def _profile_task(task):
    registration, profile, zero_warm, candidate_warm = task
    started = time.perf_counter()
    study, factors = _active_only_study(registration, profile)
    dc = _dc_row(registration, profile)
    dc_tap = tuple(int(value) for value in dc["rounded_tap_vector"])
    root = registration["root"]
    try:
        floor = build_matpower_perspective_root_floor(
            study,
            bounds=build_matpower_root_bounds(study),
            core_weight=float(root["core_weight"]),
            anchor_interaction_order=int(root["anchor_interaction_order"]),
        )
        accepted = tuple(_dual_acceptable(cut) for cut in floor.cuts)
        anchor_relative = tuple(
            float(cut.value(cut.anchor) - cut.primal_objective)
            / float(cut.dual_scale)
            for cut in floor.cuts
        )
        strict = bool(
            floor.anchor_count == int(root["expected_anchor_count"])
            and floor.cut_count == int(root["expected_cut_count"])
            and floor.selector_width == int(root["expected_selector_width"])
            and list(floor.selector_block_sizes)
            == list(root["expected_selector_block_sizes"])
            and all(accepted)
            and max(anchor_relative, default=float("inf"))
            <= float(root["maximum_anchor_dual_dominance_relative"])
            and {str(cut.solver_status) for cut in floor.cuts}.issubset(
                SOLVED_STATUSES
            )
        )
        root_record = {
            "status": str(floor.status),
            "strict_root_pass": strict,
            "floor_value": float(floor.floor_value),
            "anchor_count": int(floor.anchor_count),
            "cut_count": int(floor.cut_count),
            "max_anchor_dual_dominance_relative": max(
                anchor_relative, default=float("inf")
            ),
        }
    except Exception as exc:  # pragma: no cover - solver boundary
        return {
            "name": profile["name"],
            "uniform_load_scale": float(profile["uniform_load_scale"]),
            "tau": float(profile["tau"]),
            "active_load_multipliers": list(factors),
            "dc_rounded_tap_vector": list(dc_tap),
            "dc_improvement_fraction": dc["discrete_improvement_fraction"],
            "root": None,
            "zero_result": None,
            "candidate_result": None,
            "zero_error": None,
            "candidate_error": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
            "wall_seconds": time.perf_counter() - started,
        }
    zero, zero_error = _solve_ac(
        study, (0, 0, 0, 0), registration, zero_warm
    )
    candidate, candidate_error = _solve_ac(
        study, dc_tap, registration, candidate_warm
    )
    return {
        "name": profile["name"],
        "uniform_load_scale": float(profile["uniform_load_scale"]),
        "tau": float(profile["tau"]),
        "active_load_multipliers": list(factors),
        "dc_rounded_tap_vector": list(dc_tap),
        "dc_improvement_fraction": dc["discrete_improvement_fraction"],
        "root": root_record,
        "zero_result": zero,
        "candidate_result": candidate,
        "zero_error": zero_error,
        "candidate_error": candidate_error,
        "worker_error": None,
        "wall_seconds": time.perf_counter() - started,
    }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 continuation")
    registration, registration_sha, source = _load_registration()
    source_row = next(
        row
        for row in source["rows"]
        if row["name"] == registration["training_warm_source"]["profile"]
    )
    zero_warm = _warm(source_row["zero_result"])
    candidate_warm = _warm(
        source_row.get("candidate_result")
        or source_row["dc_candidate_result"]
    )
    profiles = tuple(registration["profiles"])
    started = time.perf_counter()
    tasks = tuple(
        (registration, profile, zero_warm, candidate_warm)
        for profile in profiles
    )
    with ProcessPoolExecutor(
        max_workers=min(int(registration["workers"]), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        solved = tuple(executor.map(_profile_task, tasks))

    tolerance = float(registration["gate"]["physical_tolerance"])
    rows = []
    for row in solved:
        zero_ok = _physical(row["zero_result"], tolerance)
        candidate_ok = _physical(row["candidate_result"], tolerance)
        improvement = (
            (
                float(row["zero_result"]["objective"])
                - float(row["candidate_result"]["objective"])
            )
            / abs(float(row["zero_result"]["objective"]))
            if zero_ok and candidate_ok
            else None
        )
        root_gap = (
            (
                float(row["candidate_result"]["objective"])
                - float(row["root"]["floor_value"])
            )
            / abs(float(row["candidate_result"]["objective"]))
            if candidate_ok and row["root"] is not None
            else None
        )
        rows.append({
            **row,
            "zero_original_ac_physical": zero_ok,
            "candidate_original_ac_physical": candidate_ok,
            "candidate_improvement_fraction": improvement,
            "root_to_candidate_gap_fraction": root_gap,
        })
    gate = registration["gate"]
    passing = [
        row
        for row in rows
        if row["worker_error"] is None
        and row["zero_error"] is None
        and row["candidate_error"] is None
        and row["root"] is not None
        and row["root"]["strict_root_pass"]
        and row["zero_original_ac_physical"]
        and row["candidate_original_ac_physical"]
        and row["candidate_improvement_fraction"]
        >= float(gate["minimum_economic_improvement_fraction"])
        and row["root_to_candidate_gap_fraction"]
        <= float(gate["maximum_root_to_candidate_gap_fraction"])
    ]
    passing.sort(key=lambda row: (
        row["root_to_candidate_gap_fraction"],
        -row["candidate_improvement_fraction"],
        tuple(profile["name"] for profile in profiles).index(row["name"]),
    ))
    selected = passing[0] if passing else None
    checks = {
        "worker_failures_zero": all(row["worker_error"] is None for row in rows),
        "continuation_errors_zero": all(
            row["zero_error"] is None and row["candidate_error"] is None
            for row in rows
        ),
        "tight_economic_profile_found": selected is not None,
        "zero_direct_tap_cost": True,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_typical_pst4_13tap_highscale_continuation_v2",
        "status": "GO_FREEZE_LONG_M" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_CONTINUATION_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "pressure_ray": registration["pressure_ray"],
        "rows": rows,
        "selected_factor_only_profile": (
            None
            if selected is None
            else {
                "name": selected["name"],
                "uniform_load_scale": selected["uniform_load_scale"],
                "tau": selected["tau"],
                "active_load_multipliers": selected[
                    "active_load_multipliers"
                ],
                "reactive_load_multiplier": selected["uniform_load_scale"],
                "pst_branch_indices": registration["case"][
                    "pst_branch_indices"
                ],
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
                "strict_root": None if row["root"] is None else row["root"]["strict_root_pass"],
                "tap": row["dc_rounded_tap_vector"],
                "zero_physical": row["zero_original_ac_physical"],
                "candidate_physical": row["candidate_original_ac_physical"],
                "candidate_gain": row["candidate_improvement_fraction"],
                "root_gap": row["root_to_candidate_gap_fraction"],
                "zero_error": row["zero_error"],
                "candidate_error": row["candidate_error"],
                "worker_error": row["worker_error"],
            }
            for row in rows
        ],
        "failed_checks": [name for name, value in checks.items() if not value],
        "wall_seconds": payload["wall_seconds"],
    }), indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
