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

from case14_dc_congestion_support import solve_dc_opf
from run_case118_api_pst4_13tap_active_load_root_reachability import (
    _dual_acceptable,
    _rank_taps,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_typical_pst4_13tap_physical_base_screen_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_typical_pst4_13tap_physical_base_screen_v1.json"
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
    if registration["status"] != "FROZEN_BEFORE_TYPICAL_BASE_SCREEN":
        raise ValueError("case118 typical physical base screen is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 typical base source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 typical base screen runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _study(registration) -> MatpowerPSTCase:
    network = load_pglib_case(ROOT / registration["case"]["network_path"])
    taps = tuple(int(value) for value in registration["case"]["tap_domain"])
    step = float(registration["case"]["tap_step_degrees"])
    return MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(int(branch), taps, step)
            for branch in registration["case"]["pst_branch_indices"]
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
    registration, label, tap, warm = task
    try:
        result = solve_fixed_tap_acopf(
            _study(registration),
            tap,
            time_limit_seconds=float(
                registration["original_ac"]["candidate_wall_seconds"]
            ),
            relative_gap_tolerance=float(
                registration["original_ac"]["relative_gap_tolerance"]
            ),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(registration["original_ac"]["threads_per_worker"]),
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
        raise FileExistsError("refusing to overwrite case118 typical base screen")
    registration, registration_sha = _load_registration()
    started = time.perf_counter()
    study = _study(registration)
    root = registration["root"]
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
    ranked = (
        _rank_taps(
            study,
            floor,
            1.0,
            int(root["ranked_tap_count"]),
        )
        if strict
        else ()
    )

    branches = tuple(
        int(value) for value in registration["case"]["pst_branch_indices"]
    )
    unit = (1.0,) * len(study.network.buses)
    continuous = solve_dc_opf(
        study.network,
        unit,
        phase_bounds_deg={branch: (-15.0, 15.0) for branch in branches},
    )
    phase = dict(continuous.pst_shift_deg)
    taps = tuple(int(value) for value in registration["case"]["tap_domain"])
    step = float(registration["case"]["tap_step_degrees"])
    dc_tap = tuple(
        min(
            taps,
            key=lambda tap: (
                abs(step * tap - float(phase[branch])),
                abs(tap),
                tap,
            ),
        )
        for branch in branches
    )

    ac = registration["original_ac"]
    zero = solve_fixed_tap_acopf(
        study,
        ZERO,
        time_limit_seconds=float(ac["zero_wall_seconds"]),
        relative_gap_tolerance=float(ac["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(ac["zero_threads"]),
        ),
    )
    warm = MatpowerACOPFWarmStart(
        pg_mw=zero.pg_mw,
        qg_mvar=zero.qg_mvar,
        vm=zero.vm,
        va_deg=zero.va_deg,
    )
    labelled = []
    for index, tap in enumerate(ranked):
        labelled.append((f"root_rank_{index + 1}", tap))
    labelled.append(("dc_rounded", dc_tap))
    for item in registration["registered_candidate_taps"]:
        labelled.append((item["label"], tuple(int(v) for v in item["tap_vector"])))
    deduplicated = []
    seen = {ZERO}
    for label, tap in labelled:
        if tap in seen:
            continue
        seen.add(tap)
        deduplicated.append((label, tap))
    tasks = tuple(
        (registration, label, tap, warm) for label, tap in deduplicated
    )
    with ProcessPoolExecutor(
        max_workers=min(int(ac["candidate_workers"]), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        candidate_rows = tuple(executor.map(_solve_candidate, tasks))

    tolerance = float(registration["gate"]["physical_tolerance"])
    zero_record = asdict(zero)
    zero_physical = _physical(zero_record, tolerance)
    evaluated = []
    for row in candidate_rows:
        physical = _physical(row["result"], tolerance)
        improvement = (
            (float(zero.objective) - float(row["result"]["objective"]))
            / abs(float(zero.objective))
            if zero_physical and physical
            else None
        )
        evaluated.append({
            **row,
            "original_ac_physical": physical,
            "improvement_over_zero_fraction": improvement,
        })
    physical_rows = [row for row in evaluated if row["original_ac_physical"]]
    physical_rows.sort(key=lambda row: float(row["result"]["objective"]))
    best = physical_rows[0] if physical_rows else None
    root_to_best_gap = (
        (
            float(best["result"]["objective"]) - float(floor.floor_value)
        )
        / abs(float(best["result"]["objective"]))
        if best is not None
        else None
    )
    checks = {
        "strict_root_pass": strict,
        "zero_original_ac_physical": zero_physical,
        "candidate_worker_failures_zero": all(
            row["worker_error"] is None for row in evaluated
        ),
        "at_least_one_nonzero_original_ac_physical": bool(physical_rows),
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    payload = {
        "schema_version": "case118_typical_pst4_13tap_physical_base_screen_v1",
        "status": "TRAINING_SCREEN_COMPLETE" if all(checks.values()) else "PARTIAL",
        "claim_status": "TRAINING_BASE_SCREEN_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "root": {
            "status": str(floor.status),
            "strict_root_pass": strict,
            "floor_value": float(floor.floor_value),
            "anchor_count": int(floor.anchor_count),
            "cut_count": int(floor.cut_count),
            "ranked_taps": [list(tap) for tap in ranked],
            "max_anchor_dual_dominance_relative": max(
                anchor_relative, default=float("inf")
            ),
        },
        "dc_continuous_phase_shifts_deg": [
            float(phase[branch]) for branch in branches
        ],
        "dc_rounded_tap_vector": list(dc_tap),
        "zero_result": zero_record,
        "candidate_rows": evaluated,
        "best_observed_physical": best,
        "root_to_best_observed_gap_fraction": root_to_best_gap,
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
        "root_floor": floor.floor_value,
        "zero_objective": zero.objective,
        "root_to_best_gap": root_to_best_gap,
        "candidates": [
            {
                "label": row["label"],
                "tap": row["tap_vector"],
                "physical": row["original_ac_physical"],
                "objective": None if row["result"] is None else row["result"]["objective"],
                "improvement": row["improvement_over_zero_fraction"],
            }
            for row in evaluated
        ],
        "failed_checks": [name for name, value in checks.items() if not value],
        "wall_seconds": payload["wall_seconds"],
    }), indent=2, sort_keys=True, allow_nan=False))
    return 0 if all(checks.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
