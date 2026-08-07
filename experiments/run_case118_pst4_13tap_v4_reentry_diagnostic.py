#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import MatpowerACOPFResult
from pst_decomp.pglib_publication_benchmark import (
    PrecomputedZeroTapAC,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_small_case_matrix import (
    build_named_publication_study,
    write_named_publication_matrix,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_pst4_13tap_v4_reentry_diagnostic_preregistration.json"
)
ARTIFACT_SUFFIX = (
    "case118-pst4-tap13-v4-shallow3-order2-i30-wall10800-"
    "zeroac-recycle1-core4"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / f"pglib_case118_pst4_comparators_{ARTIFACT_SUFFIX}.json"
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


def _load_registration() -> dict[str, object]:
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_V4_REENTRY_DIAGNOSTIC":
        raise ValueError("case118 V4 re-entry diagnostic is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 V4 diagnostic source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 V4 diagnostic runner drifted")
    return registration


def _ac_result(record: dict[str, object]) -> MatpowerACOPFResult:
    return MatpowerACOPFResult(
        status=str(record["status"]),
        tap_vector=tuple(int(value) for value in record["tap_vector"]),
        objective=float(record["objective"]),
        lower_bound=float(record["lower_bound"]),
        relative_gap=float(record["relative_gap"]),
        runtime_seconds=float(record["runtime_seconds"]),
        pg_mw=tuple(float(value) for value in record["pg_mw"]),
        qg_mvar=tuple(float(value) for value in record["qg_mvar"]),
        vm=tuple(float(value) for value in record["vm"]),
        va_deg=tuple(float(value) for value in record["va_deg"]),
        branch_from_mva=tuple(
            float(value) for value in record["branch_from_mva"]
        ),
        branch_to_mva=tuple(
            float(value) for value in record["branch_to_mva"]
        ),
        max_power_balance_residual_mva=float(
            record["max_power_balance_residual_mva"]
        ),
        max_limit_violation=float(record["max_limit_violation"]),
        solver_status_code=int(record["solver_status_code"]),
    )


def _load_zero_incumbent(
    study,
    registration: dict[str, object],
) -> PrecomputedZeroTapAC:
    relative_path = registration["evidence"]["zero_incumbent_artifact"]
    path = ROOT / relative_path
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload["status"] != "PASS" or not all(payload["checks"].values()):
        raise ValueError("case118 zero incumbent evidence is not PASS")
    expected_network = {
        "name": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
    }
    if payload["network"] != expected_network:
        raise ValueError("case118 zero incumbent network provenance drifted")
    result = _ac_result(payload["ac_result"])
    return PrecomputedZeroTapAC(
        network_name=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        ac_result=result,
    )


def _write_audit(registration, result, raw_path, report_path) -> bool:
    rows = {row.method: row for row in result.rows}
    baseline = rows["B0"]
    method = rows["M"]
    cuts = method.cuts_by_family_dict
    gates = registration["diagnostic_gates"]
    zero_objective = baseline.objective
    improvement_fraction = (
        (zero_objective - method.upper_bound) / zero_objective
        if math.isfinite(method.upper_bound) else None
    )
    checks = {
        "case_and_domain_identity": (
            result.case == registration["case"]["network_name"]
            and result.pst_branch_indices
            == tuple(registration["case"]["pst_branch_indices"])
            and result.pst_count == 4
            and result.tap_domains
            == tuple(tuple(range(-6, 7)) for _ in range(4))
        ),
        "all_psts_on_cycles": result.pst_on_cycle,
        "zero_direct_tap_cost": result.direct_tap_cost == 0.0,
        "audited_zero_incumbent_preserved": (
            baseline.tap_vector == (0, 0, 0, 0)
            and abs(
                baseline.objective
                - float(registration["evidence"]["zero_incumbent_objective"])
            )
            <= float(gates["objective_tolerance"])
        ),
        "finite_ordered_interval": (
            math.isfinite(method.lower_bound)
            and math.isfinite(method.upper_bound)
            and method.lower_bound <= method.upper_bound
            + float(gates["objective_tolerance"])
        ),
        "diagnostic_gap": (
            math.isfinite(method.gap_percent)
            and method.gap_percent <= float(gates["maximum_gap_percent"])
        ),
        "minimum_lower_bound": (
            math.isfinite(method.lower_bound)
            and method.lower_bound >= float(gates["minimum_lower_bound"])
        ),
        "nonzero_improving_incumbent": (
            any(tap != 0 for tap in method.tap_vector)
            and improvement_fraction is not None
            and improvement_fraction
            >= float(gates["minimum_zero_improvement_fraction"])
        ),
        "strict_luo": method.strict_luo_status == "PASS",
        "integrated_kocuk_luo": (
            method.integrated_kocuk_luo_status == "PASS"
        ),
        "complete_dual_frontier": (
            method.dual_backed_leaves > 0
            and method.missing_dual_leaves == 0
            and not method.leaf_parametric_failures
            and cuts.get("partition_reference_failure", 0) == 0
        ),
        "original_ac_physical": (
            method.ac_balance_residual <= float(gates["physical_tolerance"])
            and method.max_limit_violation
            <= float(gates["physical_tolerance"])
        ),
        "factorized_noncartesian_master": (
            method.selector_encoding == "factorized_per_pst_one_hot"
            and method.selector_binary_count == 52
            and method.cartesian_tap_vector_count == 28_561
            and not method.active_path_materialized_tap_vectors
            and not method.active_path_uses_exhaustive_truth
        ),
        "nonenumerative_access": (
            method.full_oracle_and_reference_tap_fraction
            <= float(gates["maximum_access_fraction"])
        ),
        "master_reused": method.master_model_build_count <= 1,
        "no_worker_failure": (
            method.scenario_parallel_worker_failure_count == 0
        ),
        "complete_cglp_created": (
            cuts.get("cglp", 0) >= int(gates["minimum_cglp_cut_count"])
            and method.root_first_cglp_cuts
            >= int(gates["minimum_root_first_cglp_cut_count"])
        ),
        "precomputed_incumbent_is_upper_only": (
            result.run_configuration_dict.get(
                "m_initial_ac_incumbent_reuse_scope"
            )
            == "upper_bound_only_full_luo_oracle_still_solved"
            and method.scenario_oracle_calls > 0
        ),
    }
    passed = all(bool(value) for value in checks.values())
    payload = {
        "schema_version": "case118_pst4_13tap_v4_reentry_diagnostic_v1",
        "status": "PASS_DIAGNOSTIC_GO" if passed else "PARTIAL_NO_GO",
        "claim_status": "DIAGNOSTIC_ONLY_NOT_CLOSURE",
        "formal_run_authorized": passed,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "benchmark": str(Path(raw_path).relative_to(ROOT)),
        "benchmark_sha256": _sha256(Path(raw_path)),
        "report": str(Path(report_path).relative_to(ROOT)),
        "report_sha256": _sha256(Path(report_path)),
        "checks": checks,
        "summary": {
            "tap_vector": list(method.tap_vector),
            "lower_bound": method.lower_bound,
            "upper_bound": method.upper_bound,
            "gap_percent": method.gap_percent,
            "zero_objective": zero_objective,
            "zero_improvement_fraction": improvement_fraction,
            "master_iterations": method.master_iterations,
            "scenario_oracle_calls": method.scenario_oracle_calls,
            "full_oracle_and_reference_distinct_taps": (
                method.full_oracle_and_reference_distinct_taps
            ),
            "full_oracle_and_reference_tap_fraction": (
                method.full_oracle_and_reference_tap_fraction
            ),
            "strict_luo_status": method.strict_luo_status,
            "integrated_kocuk_luo_status": (
                method.integrated_kocuk_luo_status
            ),
            "dual_backed_leaves": method.dual_backed_leaves,
            "missing_dual_leaves": method.missing_dual_leaves,
            "leaf_parametric_failure_count": len(
                method.leaf_parametric_failures
            ),
            "cuts_by_family": cuts,
            "master_model_build_count": method.master_model_build_count,
            "termination_reason": method.termination_reason,
            "wall_seconds": method.wall_seconds,
        },
        "decision_rule": registration["decision_rule"],
        "information_firewall": registration["information_firewall"],
    }
    AUDIT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return passed


def main() -> int:
    registration = _load_registration()
    if any(path.exists() for path in (OUTPUT, REPORT, AUDIT)):
        raise FileExistsError("refusing to overwrite case118 V4 diagnostic output")
    case = registration["case"]
    named = build_named_publication_study(
        "case118",
        pst_count=4,
        tap_values=tuple(range(-6, 7)),
        placement_reference_artifact=ROOT / case["placement_reference"],
    )
    actual_branches = tuple(
        device.branch_index for device in named.study.pst_devices
    )
    if actual_branches != tuple(case["pst_branch_indices"]):
        raise ValueError("case118 PST placement drifted")
    precomputed_zero = _load_zero_incumbent(named.study, registration)
    variable_names = tuple(
        name
        for device in named.study.pst_devices
        for name in (
            f"cij_{device.branch_index}",
            f"sij_{device.branch_index}",
        )
    )
    algorithm = registration["algorithm"]
    result = run_pglib_publication_benchmark(
        named.study,
        methods=("B0", "M"),
        scenario_load_multipliers=(1.0,),
        total_variation_radius=0.0,
        require_branching_certificate=False,
        max_spatial_nodes=int(algorithm["max_spatial_nodes"]),
        perspective_anchor_interaction_order=1,
        fractional_reanchor_interaction_order=2,
        fractional_reanchor_max_rounds=1,
        parametric_obbt_variable_names=variable_names,
        placement_evidence=named.placement_evidence,
        precomputed_zero_tap_ac=precomputed_zero,
        comparison_core_budget=int(algorithm["comparison_core_budget"]),
        luo_max_wall_seconds=float(algorithm["wall_seconds"]),
        luo_max_iterations=int(algorithm["max_iterations"]),
        luo_relative_gap_tolerance=float(
            algorithm["relative_gap_tolerance"]
        ),
        oracle_ac_time_limit_seconds=float(
            algorithm["oracle_ac_time_limit_seconds"]
        ),
        scenario_worker_max_tasks_per_child=int(
            algorithm["scenario_worker_max_tasks_per_child"]
        ),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(algorithm["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(
            algorithm["perspective_obbt_wall_fraction"]
        ),
        spatial_continuation_wall_fraction=float(
            algorithm["spatial_continuation_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            algorithm["partition_reference_max_rounds"]
        ),
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            algorithm["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=1_000_000.0,
        leaf_local_parametric_obbt_max_targets=0,
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
            "preregistration_sha256": _sha256(PREREGISTRATION),
            "source_commit": registration["source_commit"],
            "precomputed_zero_incumbent_artifact": (
                registration["evidence"]["zero_incumbent_artifact"]
            ),
            "precomputed_zero_incumbent_sha256": (
                registration["evidence"]["zero_incumbent_sha256"]
            ),
            "precomputed_zero_incumbent_role": (
                "audited_ac_upper_bound_only"
            ),
            "old_b2_payload_passed_to_m": "false",
            "old_m_payload_passed_to_m": "false",
            "truth_or_cartesian_tap_passed_to_m": "false",
            "diagnostic_claim_scope": "training_only_not_closure",
        },
    )
    raw_path, report_path = write_named_publication_matrix(
        "case118",
        result,
        artifact_suffix=ARTIFACT_SUFFIX,
    )
    if Path(raw_path).resolve() != OUTPUT.resolve():
        raise ValueError("case118 V4 diagnostic JSON path drifted")
    if Path(report_path).resolve() != REPORT.resolve():
        raise ValueError("case118 V4 diagnostic report path drifted")
    passed = _write_audit(registration, result, raw_path, report_path)
    print(raw_path)
    print(report_path)
    print(AUDIT)
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
