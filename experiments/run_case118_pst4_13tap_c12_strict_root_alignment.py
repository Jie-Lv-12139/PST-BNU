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
    _rank_taps,
)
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
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_c12_strict_root_alignment_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_c12_strict_root_alignment_v1.json"
)
ZERO = (0, 0, 0, 0)


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_STRICT_ROOT_ALIGNMENT":
        raise ValueError("case118 C12 strict-root run is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 C12 strict-root source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 C12 strict-root runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _solve_ranked(task):
    registration, label, tap, warm = task
    try:
        study, _recipients, _factors = _build_study(
            registration,
            registration["scenario"],
        )
        solver = registration["original_ac"]
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(solver["candidate_wall_seconds"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["threads_per_candidate"]),
            ),
            warm_start=warm,
        )
        return {
            "label": label,
            "tap_vector": list(tap),
            "result": asdict(result),
            "worker_error": None,
        }
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "label": label,
            "tap_vector": list(tap),
            "result": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 C12 strict-root result")
    registration, registration_sha = _load_registration()
    started = time.perf_counter()
    study, recipients, active_factors = _build_study(
        registration,
        registration["scenario"],
    )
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

    solver = registration["original_ac"]
    zero = solve_fixed_tap_acopf(
        study,
        ZERO,
        time_limit_seconds=float(solver["zero_wall_seconds"]),
        relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(solver["zero_threads"]),
        ),
    )
    zero_record = asdict(zero)
    tolerance = float(registration["gate"]["physical_tolerance"])
    zero_ok = _physical(zero_record, tolerance)
    candidate_rows = ()
    if strict and zero_ok:
        warm = MatpowerACOPFWarmStart(
            pg_mw=zero.pg_mw,
            qg_mvar=zero.qg_mvar,
            vm=zero.vm,
            va_deg=zero.va_deg,
        )
        tasks = tuple(
            (registration, f"root_rank_{index + 1}", tap, warm)
            for index, tap in enumerate(ranked)
        )
        with ProcessPoolExecutor(
            max_workers=min(int(solver["candidate_workers"]), len(tasks)),
            mp_context=multiprocessing.get_context("spawn"),
        ) as executor:
            candidate_rows = tuple(executor.map(_solve_ranked, tasks))

    evaluated = []
    for row in candidate_rows:
        physical = _physical(row["result"], tolerance)
        improvement = (
            (float(zero.objective) - float(row["result"]["objective"]))
            / abs(float(zero.objective))
            if zero_ok and physical
            else None
        )
        evaluated.append({
            **row,
            "original_ac_physical": physical,
            "improvement_over_zero_fraction": improvement,
        })
    physical_rows = [row for row in evaluated if row["original_ac_physical"]]
    best = min(
        physical_rows,
        key=lambda row: float(row["result"]["objective"]),
        default=None,
    )
    root_to_zero_gap = (
        (float(zero.objective) - float(floor.floor_value))
        / abs(float(zero.objective))
        if zero_ok
        else None
    )
    gate = registration["gate"]
    checks = {
        "strict_root_pass": strict,
        "zero_original_ac_physical": zero_ok,
        "root_to_zero_gap_within_gate": bool(
            root_to_zero_gap is not None
            and root_to_zero_gap <= float(gate["maximum_root_to_zero_gap_fraction"])
        ),
        "at_least_one_root_rank_original_ac_physical": best is not None,
        "root_rank_economic_alignment": bool(
            best is not None
            and best["improvement_over_zero_fraction"]
            >= float(gate["minimum_root_rank_improvement_fraction"])
        ),
        "candidate_worker_failures_zero": all(
            row["worker_error"] is None for row in evaluated
        ),
        "cartesian_domain_not_materialized": True,
        "zero_direct_tap_cost": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_c12_strict_root_alignment_v1",
        "status": "GO_FREEZE_PURE_V4_M" if passed else "PARTIAL_NO_GO",
        "claim_status": "INDEPENDENT_ROOT_ALIGNMENT_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "scenario": registration["scenario"],
        "recipient_bus_ids": list(recipients),
        "minimum_active_load_multiplier": min(active_factors),
        "maximum_active_load_multiplier": max(active_factors),
        "root": {
            "status": str(floor.status),
            "strict_root_pass": strict,
            "floor_value": float(floor.floor_value),
            "anchor_count": int(floor.anchor_count),
            "cut_count": int(floor.cut_count),
            "selector_width": int(floor.selector_width),
            "selector_block_sizes": list(floor.selector_block_sizes),
            "max_anchor_dual_dominance_relative": max(
                anchor_relative,
                default=float("inf"),
            ),
            "ranked_taps": [list(tap) for tap in ranked],
        },
        "zero_result": zero_record,
        "root_to_zero_gap_fraction": root_to_zero_gap,
        "candidate_rows": evaluated,
        "best_root_rank_physical": best,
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
        "root_floor": floor.floor_value,
        "root_to_zero_gap": root_to_zero_gap,
        "ranked_taps": payload["root"]["ranked_taps"],
        "rows": [
            {
                "tap": row["tap_vector"],
                "physical": row["original_ac_physical"],
                "improvement": row["improvement_over_zero_fraction"],
                "status": None if row["result"] is None else row["result"]["status"],
                "error": row["worker_error"],
            }
            for row in evaluated
        ],
        "checks": checks,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
