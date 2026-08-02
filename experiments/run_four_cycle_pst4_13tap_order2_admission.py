#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from four_cycle_pst13_support import build_four_cycle_study
from pst_decomp.case14_congestion_protocol import ROOT
from run_four_cycle_pst4_13tap_admission import (
    ZERO,
    _ac_row,
    _physical,
    _root_rank,
    _sha256,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "four_cycle_pst4_13tap_order2_admission_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "four_cycle_pst4_13tap_order2_admission_training_v1.json"
)


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORDER2_ADMISSION":
        raise ValueError("four-cycle order-two admission protocol is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"four-cycle order-two input drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("four-cycle order-two runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _training_rows(path: Path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = {
        tuple(int(value) for value in row["tap_vector"]): row
        for row in payload["registered_ac_rows"]
    }
    return payload, rows


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(
            f"refusing to overwrite four-cycle order-two admission: {OUTPUT}"
        )
    started = time.perf_counter()
    study = build_four_cycle_study(
        load_mw_per_loop=float(registration["network_design"]["load_mw_per_loop"])
    )
    prior_path = ROOT / registration["prior_training"]["path"]
    prior, prior_rows = _training_rows(prior_path)
    zero = prior_rows[ZERO]
    registered_target = tuple(
        int(value) for value in registration["decision_gate"]["registered_target"]
    )
    target = prior_rows[registered_target]
    if prior["screen_result"] != "NO_GO":
        raise ValueError("order-one training boundary drifted")
    if not _physical(zero) or not _physical(target):
        raise ValueError("registered training comparator is not physical")

    root = _root_rank(study, registration["root_order_stage"])
    ranked = tuple(
        tuple(int(value) for value in tap) for tap in root["ranked_taps"]
    )
    ac_config = registration["original_ac_stage"]
    rows = tuple(_ac_row(study, tap, ac_config) for tap in ranked)
    physical = tuple(
        (index + 1, tap, row)
        for index, (tap, row) in enumerate(zip(ranked, rows))
        if _physical(row)
    )
    far = tuple(
        item
        for item in physical
        if max(abs(value) for value in item[1])
        >= int(registration["decision_gate"]["minimum_far_tap_index"])
        and all(value != 0 for value in item[1])
    )
    best = min(
        physical,
        key=lambda item: (float(item[2]["objective"]), item[0]),
        default=None,
    )
    improvement = (
        None
        if best is None
        else (float(zero["objective"]) - float(best[2]["objective"]))
        / abs(float(zero["objective"]))
    )
    root_gap = (
        None
        if best is None
        else (float(best[2]["objective"]) - float(root["floor_value"]))
        / abs(float(best[2]["objective"]))
    )
    target_rank = next(
        (index + 1 for index, tap in enumerate(ranked) if tap == registered_target),
        None,
    )
    target_root_objective = next(
        (
            float(row["objective"])
            for tap, row in zip(ranked, rows)
            if tap == registered_target and _physical(row)
        ),
        None,
    )
    target_objective_deviation = (
        None
        if target_root_objective is None
        else abs(target_root_objective - float(target["objective"]))
        / abs(float(target["objective"]))
    )

    gate = registration["decision_gate"]
    checks = {
        "strict_order2_root": bool(root["strict_root_pass"]),
        "root_first_candidate_physical": bool(physical and physical[0][0] == 1),
        "root_physical_breadth": len(physical)
        >= int(gate["minimum_physical_root_candidate_count"]),
        "root_far_breadth": len(far)
        >= int(gate["minimum_physical_far_root_candidate_count"]),
        "registered_target_discovered": bool(
            target_rank is not None
            and target_rank <= int(gate["maximum_registered_target_rank"])
        ),
        "registered_target_reproduced": bool(
            target_objective_deviation is not None
            and target_objective_deviation
            <= float(gate["maximum_target_objective_relative_deviation"])
        ),
        "best_root_candidate_matches_target": bool(
            best is not None and best[1] == registered_target
        ),
        "material_far_value_discovered": bool(
            best is not None
            and improvement is not None
            and improvement >= float(gate["minimum_relative_improvement"])
            and max(abs(value) for value in best[1])
            >= int(gate["minimum_far_tap_index"])
            and all(value != 0 for value in best[1])
        ),
        "order2_root_width": bool(
            root_gap is not None
            and root_gap <= float(gate["maximum_initial_root_gap"])
        ),
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "four_cycle_pst4_13tap_order2_admission_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_SEPARATE_PURE_V4_M_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "prior_training": registration["prior_training"],
        "network_design": registration["network_design"],
        "tap_domain": registration["tap_domain"],
        "registered_zero_objective": float(zero["objective"]),
        "registered_target": list(registered_target),
        "registered_target_objective": float(target["objective"]),
        "order2_root": root,
        "root_ranked_ac_rows": list(rows),
        "physical_root_candidate_count": len(physical),
        "physical_far_root_candidate_count": len(far),
        "best_root_rank": None if best is None else best[0],
        "best_root_tap": None if best is None else list(best[1]),
        "best_root_objective": None if best is None else best[2]["objective"],
        "best_root_improvement_over_zero": improvement,
        "initial_root_gap_against_best_root_ac": root_gap,
        "registered_target_rank": target_rank,
        "registered_target_root_objective": target_root_objective,
        "registered_target_objective_relative_deviation": target_objective_deviation,
        "checks": checks,
        "fixed_tap_ac_call_count": len(rows),
        "root_call_count": 1,
        "cartesian_tap_vectors_materialized": 0,
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "screen_result": payload["screen_result"],
        "best_root_tap": payload["best_root_tap"],
        "best_root_improvement": improvement,
        "initial_root_gap": root_gap,
        "registered_target_rank": target_rank,
        "physical_root_candidates": len(physical),
        "physical_far_root_candidates": len(far),
        "checks": checks,
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
