#!/usr/bin/env python3
from __future__ import annotations

import copy
import hashlib
import json
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from run_case118_api_pst4_13tap_active_load_root_reachability import (
    _dual_acceptable,
    _rank_taps,
)
from run_case118_pst4_13tap_solver_aligned_pressure_screen import (
    _dc_row,
    _pressure_study,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_lowstress_root_atlas_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_lowstress_root_atlas_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_LOWSTRESS_ROOT_ATLAS":
        raise ValueError("case118 low-stress root atlas is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 low-stress root source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 low-stress root runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _profile_registration(registration, profile):
    configured = copy.deepcopy(registration)
    configured["pressure_ray"]["uniform_load_scale"] = float(
        profile["uniform_load_scale"]
    )
    return configured


def _root_task(task):
    registration, profile = task
    started = time.perf_counter()
    configured = _profile_registration(registration, profile)
    tau = float(profile["tau"])
    try:
        study, factors = _pressure_study(configured, tau)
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
                float(registration["case"]["alpha"]),
                int(root["ranked_tap_count"]),
            )
            if strict
            else ()
        )
        return {
            "name": profile["name"],
            "uniform_load_scale": float(profile["uniform_load_scale"]),
            "tau": tau,
            "minimum_multiplier": min(factors),
            "maximum_multiplier": max(factors),
            "total_active_load_mw": sum(
                bus.pd_mw for bus in study.network.buses
            ),
            "status": str(floor.status),
            "strict_root_pass": strict,
            "floor_value": float(floor.floor_value),
            "anchor_count": int(floor.anchor_count),
            "cut_count": int(floor.cut_count),
            "scale_rejected_cut_count": len(accepted) - sum(accepted),
            "max_dual_objective_gap": max(
                (float(cut.dual_objective_gap) for cut in floor.cuts),
                default=float("inf"),
            ),
            "max_dual_relative_gap": max(
                (float(cut.dual_relative_gap) for cut in floor.cuts),
                default=float("inf"),
            ),
            "max_anchor_dual_dominance_relative": max(
                anchor_relative,
                default=float("inf"),
            ),
            "ranked_taps": [list(tap) for tap in ranked],
            "wall_seconds": time.perf_counter() - started,
            "failure_type": None,
            "failure_message": None,
        }
    except Exception as exc:  # pragma: no cover - solver/process boundary
        return {
            "name": profile["name"],
            "uniform_load_scale": float(profile["uniform_load_scale"]),
            "tau": tau,
            "status": "SOLVER_FAILURE",
            "strict_root_pass": False,
            "ranked_taps": [],
            "wall_seconds": time.perf_counter() - started,
            "failure_type": type(exc).__name__,
            "failure_message": str(exc),
        }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 low-stress root atlas")
    registration, registration_sha = _load_registration()
    profiles = tuple(registration["profiles"])
    started = time.perf_counter()
    dc_rows = []
    for profile in profiles:
        configured = _profile_registration(registration, profile)
        row = _dc_row(configured, float(profile["tau"]))
        row["name"] = profile["name"]
        row["uniform_load_scale"] = float(profile["uniform_load_scale"])
        dc_rows.append(row)
    with ProcessPoolExecutor(
        max_workers=min(int(registration["root"]["workers"]), len(profiles)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        root_rows = tuple(
            executor.map(
                _root_task,
                ((registration, profile) for profile in profiles),
            )
        )
    dc_by_name = {row["name"]: row for row in dc_rows}
    combined = []
    for root in root_rows:
        dc = dc_by_name[root["name"]]
        stress_metric = max(
            abs(float(root.get("minimum_multiplier", 0.0)) - 1.0),
            abs(float(root.get("maximum_multiplier", 0.0)) - 1.0),
        )
        combined.append({
            **root,
            "dc_rounded_tap_vector": dc["rounded_tap_vector"],
            "dc_improvement_fraction": dc["discrete_improvement_fraction"],
            "stress_metric": stress_metric,
        })
    gate = registration["gate"]
    admitted = [
        row for row in combined
        if row["strict_root_pass"]
        and row["dc_improvement_fraction"]
        >= float(gate["minimum_dc_improvement_fraction"])
        and row["minimum_multiplier"]
        >= float(gate["minimum_allowed_multiplier"])
        and row["maximum_multiplier"]
        <= float(gate["maximum_allowed_multiplier"])
    ]
    frozen_order = tuple(profile["name"] for profile in profiles)
    admitted.sort(key=lambda row: (
        row["stress_metric"],
        -row["dc_improvement_fraction"],
        frozen_order.index(row["name"]),
    ))
    shortlist = admitted[: int(registration["selection_rule"]["shortlist_count"])]
    checks = {
        "at_least_one_strict_economic_root": bool(admitted),
        "shortlist_nonempty": bool(shortlist),
        "admitted_rows_have_no_solver_failure": all(
            row["failure_type"] is None for row in combined
            if row["strict_root_pass"]
        ),
        "zero_direct_tap_cost": True,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_lowstress_root_atlas_v1",
        "status": "GO_ORIGINAL_AC_SHORTLIST" if passed else "PARTIAL_NO_GO",
        "claim_status": "TRAINING_ROOT_ATLAS_ONLY_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "pressure_ray": registration["pressure_ray"],
        "rows": combined,
        "shortlist_factor_only_profiles": [
            {
                "name": row["name"],
                "uniform_load_scale": row["uniform_load_scale"],
                "tau": row["tau"],
                "minimum_multiplier": row["minimum_multiplier"],
                "maximum_multiplier": row["maximum_multiplier"],
                "total_active_load_mw": row["total_active_load_mw"],
                "pst_branch_indices": registration["case"]["pst_branch_indices"],
                "tap_domain": registration["case"]["tap_domain"],
                "tap_step_degrees": registration["case"]["tap_step_degrees"],
                "direct_tap_cost": 0.0,
                "analytical_cartesian_count": 28_561,
                "cartesian_domain_may_be_materialized": False,
            }
            for row in shortlist
        ],
        "checks": checks,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": payload["status"],
        "shortlist": payload["shortlist_factor_only_profiles"],
        "rows": [
            {
                "name": row["name"],
                "scale": row["uniform_load_scale"],
                "tau": row["tau"],
                "strict_root_pass": row["strict_root_pass"],
                "dc_improvement_fraction": row["dc_improvement_fraction"],
                "root_first_tap": row["ranked_taps"][0] if row["ranked_taps"] else None,
                "failure_type": row["failure_type"],
            }
            for row in combined
        ],
        "failed_checks": [name for name, value in checks.items() if not value],
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
