#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _build_study,
    _parallel,
)
from pst_decomp.luo_mehrotra_decomposition import (
    solve_worst_case_distribution,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_dual_recipient_spatial_"
    "preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_dual_recipient_spatial_"
    "ac_gate_v1.json"
)
RELEASE_GATE = (
    ROOT
    / "results/experiments/case30_13tap_dual_recipient_spatial_"
    "release_gate_v1.json"
)
PAIR = (0, 5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict, str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_FORMAL_AC_GATE":
        raise ValueError("case30 spatial protocol is not frozen")
    if _sha256(Path(__file__)) != registration["ac_runner"]["sha256"]:
        raise ValueError("case30 spatial AC runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                f"case30 spatial AC input drifted: {item['path']}"
            )
    return registration, hashlib.sha256(raw).hexdigest()


def _scenario_set(physical, registration):
    frozen = registration["formal_scenarios"]
    study = _build_study(physical.study.network, PAIR)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role=frozen["optimizer_role"],
        scenario_names=tuple(frozen["names"]),
        bus_load_multiplier_rows=tuple(
            tuple(float(value) for value in row)
            for row in frozen["bus_load_multiplier_rows"]
        ),
        nominal_probabilities=tuple(frozen["nominal_probabilities"]),
        generator_name=frozen["generator_name"],
        generator_configuration=frozen["generator_configuration"],
    )
    if scenario_set.fingerprint != frozen["scenario_set_fingerprint"]:
        raise ValueError("case30 spatial scenario fingerprint drifted")
    observed = tuple(row.factor_sha256 for row in scenario_set.scenarios)
    if observed != tuple(frozen["factor_sha256"]):
        raise ValueError("case30 spatial factor hash drifted")
    return study, scenario_set


def _complete(row: dict, gap_tolerance: float) -> bool:
    return (
        row["worker_error"] is None
        and row["physical_status"] == "PASS"
        and row["objective"] is not None
        and row["lower_bound"] is not None
        and row["relative_gap"] is not None
        and float(row["relative_gap"]) <= gap_tolerance * 1.01 + 1e-12
    )


def _robust_bound(values, nominal, radius):
    probabilities = solve_worst_case_distribution(
        tuple(float(value) for value in values),
        nominal=tuple(float(value) for value in nominal),
        total_variation_radius=float(radius),
    )
    return {
        "value": sum(
            probability * float(value)
            for probability, value in zip(probabilities, values)
        ),
        "probabilities": list(probabilities),
    }


def _summarize_tap(rows, tap, registration):
    selected = tuple(
        row for row in rows if tuple(row["tap_vector"]) == tuple(tap)
    )
    nominal = registration["formal_scenarios"]["nominal_probabilities"]
    radius = registration["formal_scenarios"]["total_variation_radius"]
    tolerance = float(registration["ac_gate"]["relative_gap_tolerance"])
    complete = len(selected) == len(nominal) and all(
        _complete(row, tolerance) for row in selected
    )
    if not complete:
        return {
            "tap_vector": list(tap),
            "complete": False,
            "robust_lower_bound": None,
            "robust_upper_bound": None,
            "scenario_rows": list(selected),
        }
    lower = _robust_bound(
        tuple(row["lower_bound"] for row in selected),
        nominal,
        radius,
    )
    upper = _robust_bound(
        tuple(row["objective"] for row in selected),
        nominal,
        radius,
    )
    return {
        "tap_vector": list(tap),
        "complete": True,
        "robust_lower_bound": lower["value"],
        "robust_upper_bound": upper["value"],
        "lower_worst_case_probabilities": lower["probabilities"],
        "upper_worst_case_probabilities": upper["probabilities"],
        "scenario_rows": list(selected),
    }


def _evaluate_gate(summaries, registration, worker_failure_count):
    zero, far, inner = summaries
    complete = all(row["complete"] for row in summaries)
    zero_to_far = (
        (
            float(zero["robust_lower_bound"])
            - float(far["robust_upper_bound"])
        )
        / abs(float(zero["robust_upper_bound"]))
        if complete and float(zero["robust_upper_bound"]) != 0.0
        else None
    )
    far_over_inner = (
        (
            float(inner["robust_lower_bound"])
            - float(far["robust_upper_bound"])
        )
        / abs(float(inner["robust_upper_bound"]))
        if complete and float(inner["robust_upper_bound"]) != 0.0
        else None
    )
    gates = registration["ac_acceptance"]
    checks = {
        "all_original_ac_rows_complete": complete,
        "zero_worker_failures": worker_failure_count == 0,
        "conservative_zero_to_far_improvement": (
            zero_to_far is not None
            and zero_to_far
            >= float(gates["minimum_zero_to_far_relative_improvement"])
        ),
        "conservative_far_over_inner_margin": (
            far_over_inner is not None
            and far_over_inner
            >= float(gates["minimum_far_over_inner_relative_margin"])
        ),
    }
    return {
        "status": "PASS" if all(checks.values()) else "NO_GO",
        "checks": checks,
        "conservative_zero_to_far_relative_improvement": zero_to_far,
        "conservative_far_over_inner_relative_margin": far_over_inner,
    }


def _write_json(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    if OUTPUT.exists() or RELEASE_GATE.exists():
        raise FileExistsError("refusing to overwrite case30 spatial AC gate")
    registration, registration_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    _, scenario_set = _scenario_set(physical, registration)
    config = registration["ac_gate"]
    taps = tuple(
        tuple(registration["fixed_tap_screen"][name])
        for name in ("zero", "far", "inner")
    )
    tasks = tuple(
        (
            scenario.name,
            scenario.bus_load_multipliers,
            PAIR,
            tap,
            float(config["time_limit_seconds_per_tap_scenario"]),
            float(config["relative_gap_tolerance"]),
            None,
        )
        for tap in taps
        for scenario in scenario_set.scenarios
    )
    started = time.perf_counter()
    rows = _parallel(tasks, int(config["workers"]))
    summaries = tuple(
        _summarize_tap(rows, tap, registration) for tap in taps
    )
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    gate = _evaluate_gate(summaries, registration, worker_failures)
    record = {
        "schema_version": "case30_13tap_dual_recipient_spatial_ac_gate_v1",
        "status": gate["status"],
        "claim_scope": "FORMAL_SCENARIO_COMPATIBILITY_ONLY_NOT_M_CLOSURE",
        "preregistration_sha256": registration_sha,
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "tap_summaries": list(summaries),
        "worker_failure_count": worker_failures,
        "gate": gate,
        "elapsed_wall_seconds": time.perf_counter() - started,
        "formal_case_closed": False,
        "project_complete": False,
    }
    _write_json(OUTPUT, record)
    output_sha = _sha256(OUTPUT)
    release = {
        "schema_version": (
            "case30_13tap_dual_recipient_spatial_release_gate_v1"
        ),
        "status": (
            "FORMAL_M_FREEZE_AUTHORIZED"
            if gate["status"] == "PASS"
            else "NO_GO_FORMAL_M_FORBIDDEN"
        ),
        "formal_m_freeze_authorized": gate["status"] == "PASS",
        "preregistration_sha256": registration_sha,
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "ac_gate_result_sha256": output_sha,
        "contains_ac_taps_objectives_states_or_rankings": False,
        "contains_train_m_taps_bounds_cuts_or_state": False,
    }
    _write_json(RELEASE_GATE, release)
    print(json.dumps({
        "status": record["status"],
        "zero_to_far": gate[
            "conservative_zero_to_far_relative_improvement"
        ],
        "far_over_inner": gate[
            "conservative_far_over_inner_relative_margin"
        ],
        "worker_failure_count": worker_failures,
        "elapsed_wall_seconds": record["elapsed_wall_seconds"],
        "output": str(OUTPUT.relative_to(ROOT)),
        "release_gate": str(RELEASE_GATE.relative_to(ROOT)),
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if gate["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
