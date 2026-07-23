#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT, build_case14_study
from pst_decomp.luo_mehrotra_decomposition import (
    solve_worst_case_distribution,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_early_master_width_screen import (
    _early_master_taps,
)
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    ZERO,
    _zero_infeasibility_certificate,
)


SCENARIO_SET = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_formal_scenario_set_v2.json"
)
PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_formal_ac_gate_v2_preregistration.json"
)
OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_formal_ac_gate_v2.json"
)
GO_GATE = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_formal_go_gate_v2.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _complete(row, gap_tolerance: float) -> bool:
    return (
        row["solver_status"] in {
            "OPTIMAL",
            "TIME_LIMIT_WITH_SOLUTION",
            "SUBOPTIMAL_WITH_SOLUTION",
        }
        and row["physical_status"] == "PASS"
        and row["objective"] is not None
        and row["lower_bound"] is not None
        and row["relative_gap"] is not None
        and float(row["relative_gap"]) <= gap_tolerance * 1.01 + 1e-12
        and row["worker_error"] is None
    )


def _robust_bound(rows, field, nominal, radius):
    values = tuple(float(row[field]) for row in rows)
    probabilities = solve_worst_case_distribution(
        values,
        nominal=nominal,
        total_variation_radius=radius,
    )
    return sum(p * value for p, value in zip(probabilities, values))


def main() -> int:
    if OUTPUT.exists() or GO_GATE.exists():
        raise FileExistsError("refusing to overwrite case14 formal AC V2")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    frozen = json.loads(SCENARIO_SET.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_BEFORE_FORMAL_AC_V2":
        raise ValueError("case14 formal AC V2 registration is not active")
    if _sha256(SCENARIO_SET) != registration["scenario_set_artifact_sha256"]:
        raise ValueError("case14 formal scenario-set V2 artifact drifted")
    study = build_case14_study(frozen["pst_branch_indices"])
    scenarios = build_load_scenario_set_from_bus_factors(
        study,
        role=frozen["role"],
        scenario_names=frozen["scenario_names"],
        bus_load_multiplier_rows=frozen["bus_load_multiplier_rows"],
        nominal_probabilities=frozen["nominal_probabilities"],
        generator_name=frozen["generator_name"],
        generator_configuration=frozen["generator_configuration"],
    )
    if scenarios.fingerprint != frozen["scenario_set_fingerprint"]:
        raise ValueError("case14 formal scenario-set V2 fingerprint drifted")
    controls = registration["solver_protocol"]
    far = tuple(registration["far_tap_vector"])
    early = _early_master_taps(17)[1:]
    taps = tuple(dict.fromkeys((ZERO, *early, far)))
    rows = _parallel_ac(
        tuple(
            (
                name,
                tuple(factors),
                tuple(frozen["pst_branch_indices"]),
                tap,
                float(controls["time_limit_seconds_per_tap_scenario"]),
                float(controls["relative_gap_tolerance"]),
            )
            for name, factors in zip(
                frozen["scenario_names"],
                frozen["bus_load_multiplier_rows"],
            )
            for tap in taps
        ),
        int(controls["workers"]),
    )
    by_scenario_tap = {
        (str(row["profile_name"]), tuple(row["tap_vector"])): row
        for row in rows
    }
    names = tuple(frozen["scenario_names"])
    tolerance = float(controls["relative_gap_tolerance"])

    def tap_rows(tap):
        return tuple(by_scenario_tap[(name, tap)] for name in names)

    def robust_pass(tap):
        return all(_complete(row, tolerance) for row in tap_rows(tap))

    robust_early = tuple(tap for tap in early if robust_pass(tap))
    nominal = tuple(float(x) for x in frozen["nominal_probabilities"])
    radius = float(frozen["total_variation_radius"])
    far_rows = tap_rows(far)
    far_upper = (
        _robust_bound(far_rows, "objective", nominal, radius)
        if robust_pass(far) else math.inf
    )
    early_bounds = []
    for tap in robust_early:
        candidate_rows = tap_rows(tap)
        early_bounds.append({
            "tap_vector": list(tap),
            "robust_lower_bound": _robust_bound(
                candidate_rows,
                "lower_bound",
                nominal,
                radius,
            ),
            "robust_upper_bound": _robust_bound(
                candidate_rows,
                "objective",
                nominal,
                radius,
            ),
        })
    best_early_upper = min(
        (row["robust_upper_bound"] for row in early_bounds),
        default=math.inf,
    )
    best_early_lower = min(
        (row["robust_lower_bound"] for row in early_bounds),
        default=math.inf,
    )
    observed_advantage = (
        (best_early_upper - far_upper) / best_early_upper
        if math.isfinite(best_early_upper) and math.isfinite(far_upper)
        else None
    )
    conservative_margin = (
        best_early_lower - far_upper
        if math.isfinite(best_early_lower) and math.isfinite(far_upper)
        else None
    )
    zero_infeasible = all(
        _zero_infeasibility_certificate(row) for row in tap_rows(ZERO)
    )
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    checks = {
        "zero_infeasible_all_formal_scenarios": zero_infeasible,
        "far_physical_all_formal_scenarios": robust_pass(far),
        "far_at_least_10_degrees": max(abs(x) for x in far) >= 4,
        "at_least_two_robust_first8": sum(
            tap in robust_early for tap in early[:8]
        ) >= 2,
        "at_least_four_robust_first16": len(robust_early) >= 4,
        "observed_far_advantage_at_least_2_percent": (
            observed_advantage is not None and observed_advantage >= 0.02
        ),
        "conservative_far_dominance_positive": (
            conservative_margin is not None and conservative_margin > 0.0
        ),
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
    }
    passed = all(checks.values())
    preregistration_sha = _sha256(PREREGISTRATION)
    record = {
        "schema_version": "case14_13tap_zero_infeasible_formal_ac_gate_v2",
        "status": "PASS_FORMAL_AC_V2_GO" if passed else "PARTIAL_FORMAL_AC_V2_NO_GO",
        "authorization": "GO" if passed else "NO_GO",
        "preregistration_sha256": preregistration_sha,
        "scenario_set_artifact_sha256": _sha256(SCENARIO_SET),
        "scenario_set_fingerprint": scenarios.fingerprint,
        "pst_branch_indices": frozen["pst_branch_indices"],
        "far_tap_vector": list(far),
        "robust_early_taps": [list(tap) for tap in robust_early],
        "far_robust_upper_bound": far_upper if math.isfinite(far_upper) else None,
        "early_robust_bounds": early_bounds,
        "best_early_robust_upper_bound": (
            best_early_upper if math.isfinite(best_early_upper) else None
        ),
        "best_early_robust_lower_bound": (
            best_early_lower if math.isfinite(best_early_lower) else None
        ),
        "observed_far_advantage": observed_advantage,
        "conservative_far_dominance_margin": conservative_margin,
        "checks": checks,
        "ac_rows": rows,
        "worker_failure_count": worker_failures,
        "information_firewall": {
            "formal_m_may_read_truth_artifact": False,
            "formal_m_may_read_factor_only_scenario_set": True,
            "formal_m_may_read_boolean_go": True,
            "tap_or_objective_fields_released_to_master": False,
        },
        "claim_limit": "Formal AC V2 gate only; not algorithmic closure.",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n"
    OUTPUT.write_text(raw, encoding="utf-8")
    gate = {
        "schema_version": "case14_13tap_zero_infeasible_formal_go_gate_v2",
        "authorization": record["authorization"],
        "preregistration_sha256": preregistration_sha,
        "scenario_set_artifact_sha256": _sha256(SCENARIO_SET),
        "scenario_set_fingerprint": scenarios.fingerprint,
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
        "robust_early_tap_count": len(robust_early),
        "observed_far_advantage": observed_advantage,
        "conservative_far_dominance_margin": conservative_margin,
        "worker_failure_count": worker_failures,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
