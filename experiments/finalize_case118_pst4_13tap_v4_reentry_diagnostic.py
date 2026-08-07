#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_v4_reentry_diagnostic_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_v4_reentry_diagnostic_execution_amendment_v1.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "pglib_case118_pst4_comparators_case118-pst4-tap13-v4-shallow3-"
    "order2-i30-wall10800-zeroac-recycle1-core4.json"
)
REPORT = OUTPUT.with_suffix(".md")
AUDIT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_pst4_13tap_v4_reentry_diagnostic_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_frozen_inputs():
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
    if amendment["status"] != "FROZEN_POSTSOLVE_AUDIT_ONLY":
        raise ValueError("case118 postsolve amendment is not frozen")
    expected = {
        PREREGISTRATION: amendment["preregistration_sha256"],
        OUTPUT: amendment["solver_output_sha256"],
        REPORT: amendment["solver_report_sha256"],
        Path(__file__): amendment["finalizer_sha256"],
    }
    for path, digest in expected.items():
        if _sha256(path) != digest:
            raise ValueError(f"case118 postsolve input drifted: {path}")
    return registration, json.loads(OUTPUT.read_text(encoding="utf-8"))


def main() -> int:
    registration, result = _load_frozen_inputs()
    if AUDIT.exists():
        raise FileExistsError("refusing to overwrite case118 diagnostic audit")
    rows = {row["method"]: row for row in result["rows"]}
    baseline = rows["B0"]
    method = rows["M"]
    cuts = method["cuts_by_family"]
    gates = registration["diagnostic_gates"]
    zero_objective = float(baseline["objective"])
    upper_bound = method["upper_bound"]
    improvement_fraction = (
        (zero_objective - float(upper_bound)) / zero_objective
        if upper_bound is not None and math.isfinite(float(upper_bound))
        else None
    )
    checks = {
        "case_and_domain_identity": (
            result["case"] == registration["case"]["network_name"]
            and result["pst_branch_indices"]
            == registration["case"]["pst_branch_indices"]
            and result["pst_count"] == 4
            and result["tap_domains"]
            == [list(range(-6, 7)) for _ in range(4)]
        ),
        "all_psts_on_cycles": bool(result["pst_on_cycle"]),
        "zero_direct_tap_cost": float(result["direct_tap_cost"]) == 0.0,
        "audited_zero_incumbent_preserved": (
            baseline["tap_vector"] == [0, 0, 0, 0]
            and abs(
                zero_objective
                - float(registration["evidence"]["zero_incumbent_objective"])
            )
            <= float(gates["objective_tolerance"])
        ),
        "finite_ordered_interval": (
            method["lower_bound"] is not None
            and method["upper_bound"] is not None
            and math.isfinite(float(method["lower_bound"]))
            and math.isfinite(float(method["upper_bound"]))
            and float(method["lower_bound"])
            <= float(method["upper_bound"])
            + float(gates["objective_tolerance"])
        ),
        "diagnostic_gap": (
            method["gap_percent"] is not None
            and float(method["gap_percent"])
            <= float(gates["maximum_gap_percent"])
        ),
        "minimum_lower_bound": (
            method["lower_bound"] is not None
            and float(method["lower_bound"])
            >= float(gates["minimum_lower_bound"])
        ),
        "nonzero_improving_incumbent": (
            any(int(tap) != 0 for tap in method["tap_vector"])
            and improvement_fraction is not None
            and improvement_fraction
            >= float(gates["minimum_zero_improvement_fraction"])
        ),
        "strict_luo": method["strict_luo_status"] == "PASS",
        "integrated_kocuk_luo": (
            method["integrated_kocuk_luo_status"] == "PASS"
        ),
        "complete_dual_frontier": (
            int(method["dual_backed_leaves"]) > 0
            and int(method["missing_dual_leaves"]) == 0
            and not method["leaf_parametric_failures"]
            and int(cuts.get("partition_reference_failure", 0)) == 0
        ),
        "original_ac_physical": (
            float(method["ac_balance_residual"])
            <= float(gates["physical_tolerance"])
            and float(method["max_limit_violation"])
            <= float(gates["physical_tolerance"])
        ),
        "factorized_noncartesian_master": (
            method["selector_encoding"] == "factorized_per_pst_one_hot"
            and int(method["selector_binary_count"]) == 52
            and int(method["cartesian_tap_vector_count"]) == 28_561
            and not method["active_path_materialized_tap_vectors"]
            and not method["active_path_uses_exhaustive_truth"]
        ),
        "nonenumerative_access": (
            float(method["full_oracle_and_reference_tap_fraction"])
            <= float(gates["maximum_access_fraction"])
        ),
        "master_reused": int(method["master_model_build_count"]) <= 1,
        "no_worker_failure": (
            int(method["scenario_parallel_worker_failure_count"]) == 0
        ),
        "complete_cglp_created": (
            int(cuts.get("cglp", 0))
            >= int(gates["minimum_cglp_cut_count"])
            and int(method["root_first_cglp_cuts"])
            >= int(gates["minimum_root_first_cglp_cut_count"])
        ),
        "precomputed_incumbent_is_upper_only": (
            result["run_configuration"].get(
                "m_initial_ac_incumbent_reuse_scope"
            )
            == "upper_bound_only_full_luo_oracle_still_solved"
            and int(method["scenario_oracle_calls"]) > 0
        ),
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_v4_reentry_diagnostic_v1",
        "status": "PASS_DIAGNOSTIC_GO" if passed else "PARTIAL_NO_GO",
        "claim_status": "DIAGNOSTIC_ONLY_NOT_CLOSURE",
        "formal_run_authorized": passed,
        "postsolve_finalization_amendment": str(AMENDMENT.relative_to(ROOT)),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "benchmark": str(OUTPUT.relative_to(ROOT)),
        "benchmark_sha256": _sha256(OUTPUT),
        "report": str(REPORT.relative_to(ROOT)),
        "report_sha256": _sha256(REPORT),
        "checks": checks,
        "summary": {
            "tap_vector": method["tap_vector"],
            "lower_bound": method["lower_bound"],
            "upper_bound": method["upper_bound"],
            "gap_percent": method["gap_percent"],
            "zero_objective": zero_objective,
            "zero_improvement_fraction": improvement_fraction,
            "master_iterations": method["master_iterations"],
            "scenario_oracle_calls": method["scenario_oracle_calls"],
            "full_oracle_and_reference_distinct_taps": (
                method["full_oracle_and_reference_distinct_taps"]
            ),
            "full_oracle_and_reference_tap_fraction": (
                method["full_oracle_and_reference_tap_fraction"]
            ),
            "strict_luo_status": method["strict_luo_status"],
            "integrated_kocuk_luo_status": (
                method["integrated_kocuk_luo_status"]
            ),
            "dual_backed_leaves": method["dual_backed_leaves"],
            "missing_dual_leaves": method["missing_dual_leaves"],
            "leaf_parametric_failure_count": len(
                method["leaf_parametric_failures"]
            ),
            "cuts_by_family": cuts,
            "master_model_build_count": method["master_model_build_count"],
            "termination_reason": method["termination_reason"],
            "wall_seconds": method["wall_seconds"],
        },
        "decision_rule": registration["decision_rule"],
        "information_firewall": registration["information_firewall"],
    }
    AUDIT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(AUDIT)
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
