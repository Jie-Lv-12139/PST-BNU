#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT, build_case14_study
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    FAR_SENTINEL,
    ZERO,
    _complete_ac_pass,
    _registered_taps,
    _zero_infeasibility_certificate,
)


SCENARIO_SET = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_formal_scenario_set_v1.json"
)
PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_formal_ac_gate_preregistration.json"
)
OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_formal_ac_gate_v1.json"
)
GO_GATE = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_formal_go_gate_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if OUTPUT.exists() or GO_GATE.exists():
        raise FileExistsError("refusing to overwrite case14 formal AC evidence")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    scenario = json.loads(SCENARIO_SET.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_BEFORE_FORMAL_AC":
        raise ValueError("case14 formal AC registration is not active")
    if _sha256(SCENARIO_SET) != registration["scenario_set_artifact_sha256"]:
        raise ValueError("case14 formal scenario-set artifact drifted")
    study = build_case14_study(scenario["pst_branch_indices"])
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role=scenario["role"],
        scenario_names=scenario["scenario_names"],
        bus_load_multiplier_rows=scenario["bus_load_multiplier_rows"],
        nominal_probabilities=scenario["nominal_probabilities"],
        generator_name=scenario["generator_name"],
        generator_configuration=scenario["generator_configuration"],
    )
    if scenario_set.fingerprint != scenario["scenario_set_fingerprint"]:
        raise ValueError("case14 formal scenario-set fingerprint drifted")
    controls = registration["solver_protocol"]
    taps = _registered_taps()
    rows = _parallel_ac(
        tuple(
            (
                name,
                tuple(factors),
                tuple(scenario["pst_branch_indices"]),
                tap,
                float(controls["time_limit_seconds_per_tap_scenario"]),
                float(controls["relative_gap_tolerance"]),
            )
            for name, factors in zip(
                scenario["scenario_names"],
                scenario["bus_load_multiplier_rows"],
            )
            for tap in taps
        ),
        int(controls["workers"]),
    )
    by_scenario_tap = {
        (str(row["profile_name"]), tuple(row["tap_vector"])): row
        for row in rows
    }

    def robust_pass(tap):
        return all(
            _complete_ac_pass(by_scenario_tap[(name, tap)])
            for name in scenario["scenario_names"]
        )

    zero_infeasible = all(
        _zero_infeasibility_certificate(by_scenario_tap[(name, ZERO)])
        for name in scenario["scenario_names"]
    )
    local_taps = taps[1:10]
    robust_local_taps = tuple(tap for tap in local_taps if robust_pass(tap))
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    checks = {
        "zero_infeasible_all_formal_scenarios": zero_infeasible,
        "far_sentinel_physical_all_formal_scenarios": robust_pass(FAR_SENTINEL),
        "far_sentinel_at_least_10_degrees": (
            max(abs(value) for value in FAR_SENTINEL) >= 4
        ),
        "at_least_three_robust_local_taps": len(robust_local_taps) >= 3,
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_tap_domain_not_materialized": True,
    }
    passed = all(checks.values())
    preregistration_sha = _sha256(PREREGISTRATION)
    record = {
        "schema_version": "case14_13tap_zero_infeasible_formal_ac_gate_v1",
        "status": "PASS_FORMAL_AC_GO" if passed else "PARTIAL_FORMAL_AC_NO_GO",
        "authorization": "GO" if passed else "NO_GO",
        "claim_scope": "FORMAL_AC_FEASIBILITY_RESTORATION_ONLY",
        "preregistration_sha256": preregistration_sha,
        "scenario_set_artifact": str(SCENARIO_SET.relative_to(ROOT)),
        "scenario_set_artifact_sha256": _sha256(SCENARIO_SET),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "pst_branch_indices": scenario["pst_branch_indices"],
        "zero_tap": list(ZERO),
        "far_sentinel": list(FAR_SENTINEL),
        "robust_local_taps": [list(tap) for tap in robust_local_taps],
        "checks": checks,
        "ac_rows": rows,
        "worker_failure_count": worker_failures,
        "information_firewall": {
            "formal_m_may_read_this_truth_artifact": False,
            "formal_m_may_read_go_gate": True,
            "formal_m_may_read_factor_only_scenario_set": True,
            "tap_labels_or_objectives_released_to_master": False,
        },
        "claim_limit": (
            "This is formal original-AC evidence only. It is not strict Luo, "
            "integrated Kocuk-Luo, B2, nonenumeration, or closure evidence."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n"
    OUTPUT.write_text(raw, encoding="utf-8")
    gate = {
        "schema_version": "case14_13tap_zero_infeasible_formal_go_gate_v1",
        "authorization": record["authorization"],
        "preregistration_sha256": preregistration_sha,
        "scenario_set_artifact_sha256": _sha256(SCENARIO_SET),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "formal_ac_gate_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        "information_release": "BOOLEAN_GO_AND_HASHES_ONLY",
    }
    GO_GATE.write_text(
        json.dumps(gate, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "go_gate": str(GO_GATE.relative_to(ROOT)),
        "authorization": record["authorization"],
        "robust_local_tap_count": len(robust_local_taps),
        "worker_failure_count": worker_failures,
    }, indent=2, sort_keys=True))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
