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
    / "case118_pst4_13tap_placement_root_direction_atlas_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_placement_root_direction_atlas_v1.json"
)


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ROOT_DIRECTION_ATLAS":
        raise ValueError("case118 placement root-direction atlas is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 placement-atlas source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 placement-atlas runner drifted")
    source_path = ROOT / registration["training_zero_source"]["path"]
    if _sha256(source_path) != registration["training_zero_source"]["sha256"]:
        raise ValueError("case118 placement-atlas zero source drifted")
    source = json.loads(source_path.read_text(encoding="utf-8"))
    return registration, hashlib.sha256(raw).hexdigest(), source


def _fixed_dc(study, tap):
    branches = tuple(device.branch_index for device in study.pst_devices)
    unit = (1.0,) * len(study.network.buses)
    return solve_dc_opf(
        study.network,
        unit,
        phase_bounds_deg={
            branch: (2.5 * value, 2.5 * value)
            for branch, value in zip(branches, tap)
        },
    )


def _root_task(task):
    registration, candidate = task
    started = time.perf_counter()
    try:
        study, recipients, active_factors = _build_study(registration, candidate)
        unit = (1.0,) * len(study.network.buses)
        zero_dc = solve_dc_opf(study.network, unit)
        frozen_tap = tuple(int(value) for value in candidate["frozen_dc_tap_vector"])
        frozen_dc = _fixed_dc(study, frozen_tap)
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
        ranked_rows = []
        for rank_index, tap in enumerate(ranked):
            fixed = _fixed_dc(study, tap)
            improvement = (
                (float(zero_dc.objective) - float(fixed.objective))
                / abs(float(zero_dc.objective))
                if zero_dc.status == "OPTIMAL" and fixed.status == "OPTIMAL"
                else None
            )
            ranked_rows.append({
                "rank": rank_index + 1,
                "tap_vector": list(tap),
                "dc_status": fixed.status,
                "dc_objective": fixed.objective,
                "dc_improvement_fraction": improvement,
            })
        return {
            "name": candidate["name"],
            "family": candidate["family"],
            "pressure": candidate["pressure"],
            "recipient_bus_ids": list(recipients),
            "minimum_active_load_multiplier": min(active_factors),
            "maximum_active_load_multiplier": max(active_factors),
            "pst_branch_indices": candidate["pst_branch_indices"],
            "frozen_dc_tap_vector": list(frozen_tap),
            "zero_dc_objective": zero_dc.objective,
            "frozen_dc_objective": frozen_dc.objective,
            "frozen_dc_improvement_fraction": (
                (float(zero_dc.objective) - float(frozen_dc.objective))
                / abs(float(zero_dc.objective))
            ),
            "root_status": str(floor.status),
            "strict_root_pass": strict,
            "root_floor_value": float(floor.floor_value),
            "anchor_count": int(floor.anchor_count),
            "cut_count": int(floor.cut_count),
            "max_anchor_dual_dominance_relative": max(
                anchor_relative,
                default=float("inf"),
            ),
            "ranked_rows": ranked_rows,
            "worker_error": None,
            "wall_seconds": time.perf_counter() - started,
        }
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "name": candidate["name"],
            "family": candidate["family"],
            "pressure": candidate["pressure"],
            "pst_branch_indices": candidate["pst_branch_indices"],
            "frozen_dc_tap_vector": candidate["frozen_dc_tap_vector"],
            "strict_root_pass": False,
            "ranked_rows": [],
            "worker_error": f"{type(exc).__name__}: {exc}",
            "wall_seconds": time.perf_counter() - started,
        }


def _warm(record):
    return MatpowerACOPFWarmStart(
        pg_mw=tuple(float(value) for value in record["pg_mw"]),
        qg_mvar=tuple(float(value) for value in record["qg_mvar"]),
        vm=tuple(float(value) for value in record["vm"]),
        va_deg=tuple(float(value) for value in record["va_deg"]),
    )


def _ac_task(task):
    registration, candidate, tap, warm = task
    try:
        study, _recipients, _factors = _build_study(registration, candidate)
        solver = registration["original_ac"]
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(solver["wall_seconds_per_tap"]),
            relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(solver["threads_per_worker"]),
            ),
            warm_start=warm,
        )
        return {
            "name": candidate["name"],
            "tap_vector": list(tap),
            "result": asdict(result),
            "worker_error": None,
        }
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "name": candidate["name"],
            "tap_vector": list(tap),
            "result": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 placement atlas")
    registration, registration_sha, source = _load_registration()
    candidates = tuple(registration["candidates"])
    candidate_by_name = {candidate["name"]: candidate for candidate in candidates}
    zero_by_family = {}
    for family, row_name in registration["training_zero_source"]["row_by_family"].items():
        row = next(item for item in source["rows"] if item["name"] == row_name)
        zero_by_family[family] = row["zero_result"]

    started = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=min(int(registration["root"]["workers"]), len(candidates)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        root_rows = tuple(
            executor.map(
                _root_task,
                ((registration, candidate) for candidate in candidates),
            )
        )

    gate = registration["shortlist_gate"]
    eligible = []
    for row in root_rows:
        source_zero = zero_by_family[row["family"]]
        root_gap = (
            (float(source_zero["objective"]) - float(row["root_floor_value"]))
            / abs(float(source_zero["objective"]))
            if row["strict_root_pass"]
            else None
        )
        best_ranked = max(
            (
                ranked
                for ranked in row["ranked_rows"]
                if ranked["dc_improvement_fraction"] is not None
            ),
            key=lambda ranked: ranked["dc_improvement_fraction"],
            default=None,
        )
        row["root_to_training_zero_gap_fraction"] = root_gap
        row["best_ranked_dc_row"] = best_ranked
        if (
            row["worker_error"] is None
            and row["strict_root_pass"]
            and root_gap <= float(gate["maximum_root_to_training_zero_gap_fraction"])
            and best_ranked is not None
            and best_ranked["dc_improvement_fraction"]
            >= float(gate["minimum_ranked_dc_improvement_fraction"])
        ):
            eligible.append(row)
    eligible.sort(
        key=lambda row: (
            -row["best_ranked_dc_row"]["dc_improvement_fraction"],
            row["root_to_training_zero_gap_fraction"],
            -row["frozen_dc_improvement_fraction"],
            row["name"],
        )
    )
    shortlist = eligible[: int(gate["maximum_original_ac_shortlist_count"])]
    ac_tasks = []
    for row in shortlist:
        candidate = candidate_by_name[row["name"]]
        tap = tuple(int(value) for value in row["best_ranked_dc_row"]["tap_vector"])
        ac_tasks.append(
            (
                registration,
                candidate,
                tap,
                _warm(zero_by_family[row["family"]]),
            )
        )
    if ac_tasks:
        with ProcessPoolExecutor(
            max_workers=min(
                int(registration["original_ac"]["workers"]),
                len(ac_tasks),
            ),
            mp_context=multiprocessing.get_context("spawn"),
        ) as executor:
            ac_rows = tuple(executor.map(_ac_task, ac_tasks))
    else:
        ac_rows = ()

    tolerance = float(registration["final_gate"]["physical_tolerance"])
    evaluated_ac = []
    for row in ac_rows:
        root_row = next(item for item in root_rows if item["name"] == row["name"])
        source_zero = zero_by_family[root_row["family"]]
        physical = _physical(row["result"], tolerance)
        improvement = (
            (float(source_zero["objective"]) - float(row["result"]["objective"]))
            / abs(float(source_zero["objective"]))
            if physical
            else None
        )
        evaluated_ac.append({
            **row,
            "family": root_row["family"],
            "original_ac_physical": physical,
            "improvement_over_training_zero_fraction": improvement,
        })
    passing = [
        row
        for row in evaluated_ac
        if row["worker_error"] is None
        and row["original_ac_physical"]
        and row["improvement_over_training_zero_fraction"]
        >= float(registration["final_gate"]["minimum_root_rank_improvement_fraction"])
    ]
    passing.sort(
        key=lambda row: (
            -row["improvement_over_training_zero_fraction"],
            next(
                item["root_to_training_zero_gap_fraction"]
                for item in root_rows
                if item["name"] == row["name"]
            ),
            row["name"],
        )
    )
    selected = passing[0] if passing else None
    selected_root = (
        None
        if selected is None
        else next(item for item in root_rows if item["name"] == selected["name"])
    )
    payload = {
        "schema_version": "case118_pst4_13tap_placement_root_direction_atlas_v1",
        "status": "GO_FREEZE_PURE_V4_M"
        if selected is not None
        else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_PLACEMENT_ATLAS_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "root_rows": root_rows,
        "shortlisted_names": [row["name"] for row in shortlist],
        "ac_rows": evaluated_ac,
        "selected_for_independent_formal_M": (
            None
            if selected is None
            else {
                "name": selected["name"],
                "family": selected["family"],
                "pressure": selected_root["pressure"],
                "pst_branch_indices": selected_root["pst_branch_indices"],
                "root_to_training_zero_gap_fraction": selected_root[
                    "root_to_training_zero_gap_fraction"
                ],
                "root_rank_original_ac_improvement_fraction": selected[
                    "improvement_over_training_zero_fraction"
                ],
            }
        ),
        "checks": {
            "root_worker_failures_zero": all(
                row["worker_error"] is None for row in root_rows
            ),
            "at_least_one_root_direction_original_ac_aligned": selected is not None,
            "cartesian_domain_not_materialized": True,
            "zero_direct_tap_cost": True,
        },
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
        "shortlist": payload["shortlisted_names"],
        "selected": payload["selected_for_independent_formal_M"],
        "roots": [
            {
                "name": row["name"],
                "strict": row["strict_root_pass"],
                "gap": row.get("root_to_training_zero_gap_fraction"),
                "best_ranked_dc": None
                if row.get("best_ranked_dc_row") is None
                else row["best_ranked_dc_row"]["dc_improvement_fraction"],
                "error": row["worker_error"],
            }
            for row in root_rows
        ],
        "ac": [
            {
                "name": row["name"],
                "tap": row["tap_vector"],
                "physical": row["original_ac_physical"],
                "improvement": row["improvement_over_training_zero_fraction"],
                "status": None if row["result"] is None else row["result"]["status"],
                "error": row["worker_error"],
            }
            for row in evaluated_ac
        ],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
