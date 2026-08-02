#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from run_case118_api_pst4_13tap_active_load_homotopy import _study
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_kocuk import (
    KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE,
    KOCUK_DUAL_RELATIVE_GAP_TOLERANCE,
    build_matpower_root_bounds,
)
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_api_pst4_13tap_active_load_root_atlas_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_api_pst4_13tap_active_load_root_atlas_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case118 active-load root atlas is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 root-atlas input drifted: {path}")
    admission = registration["physical_admission_reference"]
    if _sha256(ROOT / admission["path"]) != admission["sha256"]:
        raise ValueError("case118 root-atlas admission artifact drifted")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 root-atlas runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _dual_acceptable(cut) -> bool:
    return bool(
        float(cut.dual_objective_gap)
        <= KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE
        or float(cut.dual_relative_gap)
        <= KOCUK_DUAL_RELATIVE_GAP_TOLERANCE
    )


def _solve_alpha(task):
    alpha, branches, core_weight, interaction_order = task
    started = time.perf_counter()
    try:
        study = _study(float(alpha), branches)
        floor = build_matpower_perspective_root_floor(
            study,
            bounds=build_matpower_root_bounds(study),
            core_weight=float(core_weight),
            anchor_interaction_order=int(interaction_order),
        )
    except Exception as exc:  # pragma: no cover - solver/process boundary
        return {
            "alpha": float(alpha),
            "status": "SOLVER_FAILURE",
            "wall_seconds": time.perf_counter() - started,
            "failure_type": type(exc).__name__,
            "failure_message": str(exc),
            "cause_type": (
                type(exc.__cause__).__name__
                if exc.__cause__ is not None
                else None
            ),
            "cause_message": (
                str(exc.__cause__) if exc.__cause__ is not None else None
            ),
        }
    absolute_gaps = tuple(float(cut.dual_objective_gap) for cut in floor.cuts)
    relative_gaps = tuple(float(cut.dual_relative_gap) for cut in floor.cuts)
    anchor_dominance = tuple(
        float(cut.value(cut.anchor) - cut.primal_objective)
        for cut in floor.cuts
    )
    scales = tuple(float(cut.dual_scale) for cut in floor.cuts)
    accepted = tuple(_dual_acceptable(cut) for cut in floor.cuts)
    return {
        "alpha": float(alpha),
        "status": "SOLVED",
        "legacy_floor_status": str(floor.status),
        "wall_seconds": time.perf_counter() - started,
        "floor_value": float(floor.floor_value),
        "anchor_count": int(floor.anchor_count),
        "cut_count": int(floor.cut_count),
        "selector_width": int(floor.selector_width),
        "selector_block_sizes": list(floor.selector_block_sizes),
        "max_dual_objective_gap": max(absolute_gaps, default=float("inf")),
        "max_dual_relative_gap": max(relative_gaps, default=float("inf")),
        "max_anchor_dual_dominance": max(
            anchor_dominance,
            default=float("inf"),
        ),
        "max_anchor_dual_dominance_relative": max(
            (
                dominance / scale
                for dominance, scale in zip(anchor_dominance, scales)
            ),
            default=float("inf"),
        ),
        "minimum_certification_margin": min(
            (float(cut.certification_margin) for cut in floor.cuts),
            default=float("inf"),
        ),
        "scale_acceptable_cut_count": sum(accepted),
        "scale_rejected_cut_count": len(accepted) - sum(accepted),
        "solver_statuses": sorted({str(cut.solver_status) for cut in floor.cuts}),
        "numerical_profiles": sorted({
            str(cut.numerical_profile) for cut in floor.cuts
        }),
    }


def _parallel(tasks, workers):
    ordered = tuple(tasks)
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_alpha, ordered))


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite root atlas: {OUTPUT}")
    algorithm = registration["algorithm"]
    branches = tuple(int(value) for value in registration["pst_branch_indices"])
    started = time.perf_counter()
    raw_rows = _parallel(
        (
            (
                float(alpha),
                branches,
                float(algorithm["core_weight"]),
                int(algorithm["anchor_interaction_order"]),
            )
            for alpha in registration["admitted_alphas"]
        ),
        registration["resources"]["workers"],
    )
    structure = registration["structural_gate"]
    rows = []
    for raw in raw_rows:
        structural_pass = bool(
            raw["status"] == "SOLVED"
            and raw["anchor_count"] == structure["expected_anchor_count"]
            and raw["cut_count"] == structure["expected_cut_count"]
            and raw["selector_width"] == structure["expected_selector_width"]
            and raw["selector_block_sizes"]
            == structure["expected_selector_block_sizes"]
            and raw["anchor_count"] < structure["full_tap_product_size"]
        )
        scale_dual_pass = bool(
            structural_pass
            and math.isfinite(float(raw["floor_value"]))
            and raw["scale_rejected_cut_count"] == 0
            and float(raw["max_anchor_dual_dominance_relative"])
            <= float(algorithm["maximum_anchor_dual_dominance_relative"])
            and set(raw["solver_statuses"]).issubset(SOLVED_STATUSES)
        )
        rows.append({
            **raw,
            "structural_pass": structural_pass,
            "scale_aware_dual_pass": scale_dual_pass,
            "strict_root_pass": structural_pass and scale_dual_pass,
        })
    passing = tuple(row for row in rows if row["strict_root_pass"])
    payload = {
        "schema_version": (
            "case118_api_pst4_13tap_active_load_root_atlas_training_v1"
        ),
        "status": "TRAINING_ONLY_NOT_FORMAL_CLOSURE",
        "screen_result": (
            "GO_ROOT_GEOMETRY_COMPARISON" if passing else "NO_GO"
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "algorithm": algorithm,
        "pst_branch_indices": list(branches),
        "rows": rows,
        "strict_root_alphas": [row["alpha"] for row in passing],
        "fixed_tap_oracle_calls": 0,
        "master_call_count": 0,
        "formal_scenario_count": 0,
        "cartesian_tap_vectors_materialized": 0,
        "runtime_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "screen_result": payload["screen_result"],
        "strict_root_alphas": payload["strict_root_alphas"],
        "rows": [
            {
                "alpha": row["alpha"],
                "floor_value": row.get("floor_value"),
                "strict_root_pass": row["strict_root_pass"],
                "wall_seconds": row["wall_seconds"],
            }
            for row in rows
        ],
    }, indent=2, sort_keys=True))
    return 0 if passing else 2


if __name__ == "__main__":
    raise SystemExit(main())
