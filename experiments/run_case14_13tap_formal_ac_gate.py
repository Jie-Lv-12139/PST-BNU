#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.case14_13tap_final import (
    DEFAULT_GO_GATE,
    ROOT,
    build_case14_final_bundle,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit


VALIDATION_REGISTRATION = ROOT / "experiments" / "case14_13tap_formal_ac_gate_preregistration.json"
OUTPUT = ROOT / "results" / "experiments" / "case14_13tap_formal_ac_gate_v1.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_validation(bundle):
    raw = VALIDATION_REGISTRATION.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    if record.get("schema_version") != "case14_13tap_formal_ac_gate_preregistration_v1":
        raise ValueError("case14 formal AC gate schema mismatch")
    if record.get("status") != "PREREGISTERED_BEFORE_FORMAL_AC_GATE":
        raise ValueError("case14 formal AC gate is not frozen")
    if record["main_preregistration_sha256"] != bundle.registration_sha256:
        raise ValueError("case14 formal AC gate main preregistration mismatch")
    if record["scenario_set_fingerprint"] != bundle.scenarios.fingerprint:
        raise ValueError("case14 formal AC gate scenario mismatch")
    for source in record["training_provenance"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"case14 training provenance drift: {source['path']}")
    return record, hashlib.sha256(raw).hexdigest()


def _complete(row, gap_tolerance, physical_tolerance):
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.lower_bound <= row.upper_bound + 1e-6
        and row.gap_percent <= 100.0 * gap_tolerance * 1.01 + 1e-9
        and row.ac_balance_residual <= physical_tolerance
        and row.max_limit_violation <= physical_tolerance
        and all(scenario.physical_status == "PASS" for scenario in row.scenario_rows)
    )


def main() -> int:
    if OUTPUT.exists() or DEFAULT_GO_GATE.exists():
        raise FileExistsError("refusing to overwrite case14 formal AC gate")
    bundle = build_case14_final_bundle(require_go=False)
    validation, validation_sha256 = _load_validation(bundle)
    controls = bundle.registration["formal_ac_validation"]
    zero = (0, 0, 0, 0)
    sentinel = tuple(validation["far_sentinel_tap_vector"])
    audit = run_pglib_robust_ac_audit(
        bundle.scenarios.studies,
        tap_vectors=(zero, sentinel),
        scenario_names=bundle.scenarios.scenario_names,
        scenario_load_multipliers=bundle.scenarios.aggregate_load_multipliers,
        nominal_probabilities=bundle.scenarios.nominal_probabilities,
        total_variation_radius=float(bundle.registration["scenarios"]["total_variation_radius"]),
        audit_kind="TRUTH",
        ac_time_limit_seconds=float(controls["time_limit_seconds_per_tap_scenario"]),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(controls["relative_gap_tolerance"]),
        physical_tolerance=float(controls["physical_tolerance"]),
        parallel_workers=int(controls["parallel_workers"]),
        parallel_backend="spawn_process",
        solver_threads_per_worker=int(controls["solver_threads_per_worker"]),
    )
    rows = {row.tap_vector: row for row in audit.tap_rows}
    zero_row = rows[zero]
    sentinel_row = rows[sentinel]
    complete_zero = _complete(zero_row, float(controls["relative_gap_tolerance"]), float(controls["physical_tolerance"]))
    complete_sentinel = _complete(sentinel_row, float(controls["relative_gap_tolerance"]), float(controls["physical_tolerance"]))
    finite_bounds = all(math.isfinite(value) for value in (
        zero_row.lower_bound,
        zero_row.upper_bound,
        sentinel_row.upper_bound,
    ))
    observed_benefit = (
        zero_row.upper_bound - sentinel_row.upper_bound if finite_bounds else None
    )
    observed_relative = (
        observed_benefit / zero_row.upper_bound if finite_bounds else None
    )
    conservative_benefit = (
        zero_row.lower_bound - sentinel_row.upper_bound if finite_bounds else None
    )
    checks = {
        "zero_tap_complete_original_ac": complete_zero,
        "far_sentinel_complete_original_ac": complete_sentinel,
        "far_sentinel_at_least_10_degrees": max(abs(value) for value in sentinel) >= 4,
        "observed_relative_improvement_at_least_registered_minimum": (
            observed_relative is not None
            and observed_relative >= float(controls["minimum_observed_relative_improvement"])
        ),
        "conservative_benefit_positive": (
            conservative_benefit is not None and conservative_benefit > 0.0
        ),
        "worker_failures_zero": all(
            scenario.solver_status != "WORKER_FAILURE"
            for row in audit.tap_rows for scenario in row.scenario_rows
        ),
        "zero_direct_tap_cost": bundle.study.tap_cost(zero) == 0.0,
    }
    passed = all(checks.values())
    record = {
        "schema_version": "case14_13tap_formal_ac_gate_v1",
        "status": "PASS_FORMAL_AC_GO" if passed else "PARTIAL_FORMAL_AC_NO_GO",
        "authorization": "GO" if passed else "NO_GO",
        "claim_scope": "CASE14_4PST_13TAP_FORMAL_EVIDENCE",
        "preregistration_sha256": bundle.registration_sha256,
        "validation_preregistration_sha256": validation_sha256,
        "scenario_set_fingerprint": bundle.scenarios.fingerprint,
        "pst_branch_indices": [device.branch_index for device in bundle.study.pst_devices],
        "far_sentinel_tap_vector": list(sentinel),
        "audit": audit.to_record(),
        "observed_benefit": observed_benefit,
        "observed_relative_improvement": observed_relative,
        "conservative_benefit": conservative_benefit,
        "checks": checks,
        "information_release_to_m": "BOOLEAN_GO_AND_HASHES_ONLY",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n"
    OUTPUT.write_text(raw, encoding="utf-8")
    gate = {
        "schema_version": "case14_13tap_final_go_gate_v1",
        "authorization": record["authorization"],
        "preregistration_sha256": bundle.registration_sha256,
        "scenario_set_fingerprint": bundle.scenarios.fingerprint,
        "formal_ac_gate_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
    }
    DEFAULT_GO_GATE.write_text(
        json.dumps(gate, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "gate_output": str(DEFAULT_GO_GATE.relative_to(ROOT)),
        "authorization": record["authorization"],
        "observed_relative_improvement": observed_relative,
        "conservative_benefit": conservative_benefit,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
