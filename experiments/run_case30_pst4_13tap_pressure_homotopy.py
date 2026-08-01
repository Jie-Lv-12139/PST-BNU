#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _root_record,
)
from experiments.run_case30_pst4_13tap_compatibility_screen import (
    _build_study,
    _parallel,
    _physical_incumbent,
    _relative_improvement,
    _sha256,
    _strict_root,
)
from pst_decomp.matpower_uncertainty import (
    _factor_sha256,
    apply_bus_load_multipliers,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


PREREGISTRATION = ROOT / "experiments/case30_pst4_13tap_pressure_homotopy_preregistration.json"
AMENDMENT = ROOT / "experiments/case30_pst4_13tap_pressure_homotopy_execution_amendment.json"
DEFAULT_OUTPUT = ROOT / "results/experiments/case30_pst4_13tap_pressure_homotopy_training_v1.json"


def _load_protocol() -> tuple[dict[str, object], str, str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    registration_sha = hashlib.sha256(raw).hexdigest()
    if registration["status"] != "FROZEN_BEFORE_TRAINING_HOMOTOPY":
        raise ValueError("case30 pressure homotopy is not frozen")
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_TRAINING_HOMOTOPY_EXECUTION":
        raise ValueError("case30 pressure-homotopy amendment is not frozen")
    if amendment["preregistration_sha256"] != registration_sha:
        raise ValueError("case30 pressure-homotopy preregistration drifted")
    if amendment["runner_sha256"] != _sha256(Path(__file__)):
        raise ValueError("case30 pressure-homotopy runner drifted")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"case30 pressure-homotopy source drifted: {source['path']}")
    return registration, registration_sha, hashlib.sha256(amendment_raw).hexdigest()


def _alpha_label(alpha: float) -> str:
    return f"case30_pst4_pressure_alpha_{alpha:.2f}".replace(".", "p")


def main() -> int:
    if DEFAULT_OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 pressure homotopy result")
    registration, registration_sha, amendment_sha = _load_protocol()
    physical = build_preregistered_physical_bundle()
    scope = registration["physical_scope"]
    source = physical.scenarios.scenarios[int(scope["base_training_source_index"])]
    if (
        source.name != scope["base_training_profile"]
        or source.factor_sha256 != scope["base_training_factor_sha256"]
    ):
        raise ValueError("case30 pressure-homotopy source profile drifted")
    branches = tuple(scope["pst_branch_indices"])
    study = _build_study(physical.study.network, branches)
    bus_ids = tuple(bus.bus_id for bus in study.network.buses)
    alphas = tuple(float(value) for value in registration["pressure_family"]["alpha_values"])
    factor_rows = {
        alpha: tuple(1.0 + alpha * (float(value) - 1.0) for value in source.bus_load_multipliers)
        for alpha in alphas
    }
    root_records = []
    root_by_alpha = {}
    started = time.perf_counter()
    for alpha in alphas:
        factors = factor_rows[alpha]
        alpha_study = apply_bus_load_multipliers(study, factors)
        floor, root = _root_record(alpha_study, {"root_order_stage": registration["root_stage"]})
        strict = floor is not None and _strict_root(root, registration["root_stage"])
        record = {
            "alpha": alpha,
            "factor_sha256": _factor_sha256(bus_ids, factors),
            "bus_load_multipliers": list(factors),
            "root": root,
            "strict_root_pass": strict,
        }
        root_records.append(record)
        root_by_alpha[alpha] = (record, floor)
    taps = registration["registered_ac_taps"]
    ac_taps = (tuple(taps["zero"]), tuple(taps["far_value_sentinel"]), tuple(taps["pair_competitor"]))
    solver = registration["ac_stage"]
    tasks = tuple(
        (
            _alpha_label(alpha),
            factor_rows[alpha],
            branches,
            tap,
            float(solver["time_limit_seconds"]),
            float(solver["relative_gap_tolerance"]),
        )
        for alpha in alphas
        if root_by_alpha[alpha][0]["strict_root_pass"]
        for tap in ac_taps
    )
    if len(tasks) > int(taps["maximum_total_calls"]):
        raise ValueError("case30 pressure-homotopy AC call budget drifted")
    solved = _parallel(tasks, int(solver["workers"]))
    by_label: dict[str, list[dict[str, object]]] = {}
    for row in solved:
        by_label.setdefault(str(row["label"]), []).append(row)
    gate = registration["selection_gate"]
    records = []
    for alpha in alphas:
        root_record, floor = root_by_alpha[alpha]
        rows = tuple(by_label.get(_alpha_label(alpha), ()))
        by_tap = {tuple(row["tap_vector"]): row for row in rows}
        zero, far, competitor = ac_taps
        all_physical = len(by_tap) == 3 and all(_physical_incumbent(by_tap[tap]) for tap in ac_taps)
        zero_lb = by_tap[zero].get("lower_bound") if all_physical else None
        far_ub = by_tap[far].get("objective") if all_physical else None
        competitor_ub = by_tap[competitor].get("objective") if all_physical else None
        far_improvement = _relative_improvement(zero_lb, far_ub)
        degradation = (
            None if far_ub is None or competitor_ub is None
            else (float(far_ub) - float(competitor_ub)) / abs(float(competitor_ub))
        )
        best_ub = None if not all_physical else min(float(far_ub), float(competitor_ub))
        root_gap = (
            None if floor is None or best_ub is None
            else (best_ub - float(floor.floor_value)) / abs(best_ub)
        )
        worker_failures = sum(row.get("worker_error") is not None for row in rows)
        checks = {
            "strict_root": bool(root_record["strict_root_pass"]),
            "all_registered_ac_points_physical": all_physical,
            "far_sentinel_value": far_improvement is not None and far_improvement >= float(gate["minimum_far_sentinel_conservative_improvement"]),
            "far_sentinel_competitive": degradation is not None and degradation <= float(gate["maximum_far_sentinel_degradation_vs_pair_competitor"]),
            "root_gap_compatible": root_gap is not None and root_gap <= float(gate["maximum_root_relative_gap_to_best_registered_physical_point"]),
            "worker_failures_zero": worker_failures <= int(gate["maximum_worker_failures"]),
            "zero_direct_tap_cost": study.tap_cost((0, 0, 0, 0)) == 0.0,
            "cartesian_domain_not_materialized": True,
        }
        records.append({
            **root_record,
            "ac_rows": list(rows),
            "far_sentinel_conservative_improvement": far_improvement,
            "far_sentinel_degradation_vs_pair_competitor": degradation,
            "best_registered_physical_objective": best_ub,
            "root_relative_gap": root_gap,
            "worker_failure_count": worker_failures,
            "checks": checks,
            "eligible": all(checks.values()),
        })
    ordered = sorted(records, key=lambda row: (
        not row["eligible"],
        float(row["root_relative_gap"]) if row["root_relative_gap"] is not None else math.inf,
        -float(row["far_sentinel_conservative_improvement"]) if row["far_sentinel_conservative_improvement"] is not None else math.inf,
        -float(row["alpha"]),
        str(row["factor_sha256"]),
    ))
    selected = next((row for row in ordered if row["eligible"]), None)
    result = {
        "schema_version": "case30_pst4_13tap_pressure_homotopy_training_v1",
        "status": "TRAINING_ONLY_NOT_FORMAL_CLOSURE",
        "screen_result": "GO_TRAIN_M" if selected is not None else "NO_GO",
        "claim_scope": registration["claim_scope"],
        "physical_scope": registration["physical_scope"],
        "candidate_records": records,
        "selection_order": [row["alpha"] for row in ordered],
        "selected_candidate": selected,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment_path": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
    }
    DEFAULT_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUTPUT.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(DEFAULT_OUTPUT.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "selected_alpha": None if selected is None else selected["alpha"],
        "records": [{
            "alpha": row["alpha"],
            "strict_root": row["strict_root_pass"],
            "root_floor": row["root"].get("floor_value"),
            "root_gap": row["root_relative_gap"],
            "far_improvement": row["far_sentinel_conservative_improvement"],
            "eligible": row["eligible"],
            "failed_checks": [name for name, passed in row["checks"].items() if not passed],
        } for row in records],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
