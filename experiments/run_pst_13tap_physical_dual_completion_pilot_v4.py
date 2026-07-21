#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import statistics
from dataclasses import asdict

from experiments.run_pst_13tap_physical_transfer_pilot_v2 import (
    _finite_or_none,
    _json_safe,
    _transfer_lift_rows,
)
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.pst_13tap_physical import ROOT, load_physical_go_gate
from pst_decomp.pst_13tap_physical_v4 import build_physical_closure_v4_bundle


OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "pst_13tap_physical_dual_completion_pilot_v4.json"
)
GO_GATE = (
    ROOT
    / "results"
    / "experiments"
    / "pst_13tap_physical_dual_completion_pilot_v4_go_gate.json"
)


def _effective_configuration(bundle):
    registration = bundle.registration
    config = registration["transfer_activation_pilot"]
    theory = registration["theory_controls"]
    invariants = registration["frozen_invariants"]
    effective = {
        "purpose": config["purpose"],
        "initial_tap_policy": invariants["initial_tap_policy"],
        "initial_tap_vector": list(invariants["initial_tap_vector"]),
        "max_iterations": int(config["max_iterations"]),
        "max_wall_seconds": float(config["max_wall_seconds"]),
        "relative_gap_tolerance": float(config["relative_gap_tolerance"]),
        "oracle_ac_time_limit_seconds": float(
            config["oracle_ac_time_limit_seconds"]
        ),
        "max_spatial_nodes": int(config["max_spatial_nodes"]),
        "require_branching_certificate": bool(
            config["require_branching_certificate"]
        ),
        "partition_reference_max_rounds": int(
            config["partition_reference_max_rounds"]
        ),
        "comparison_core_budget": int(config["comparison_core_budget"]),
        "scenario_parallel_workers": int(config["scenario_parallel_workers"]),
        "ac_solver_threads_per_worker": int(
            config["ac_solver_threads_per_worker"]
        ),
        "ordinary_obbt_solver": str(config["ordinary_obbt_solver"]),
        "ordinary_obbt_threads": int(config["ordinary_obbt_threads"]),
        "partition_transfer_mode": str(theory["partition_transfer_mode"]),
        "perspective_anchor_interaction_order": int(
            theory["perspective_anchor_interaction_order"]
        ),
        "fractional_reanchor_interaction_order": int(
            theory["fractional_reanchor_interaction_order"]
        ),
        "perspective_obbt_wall_fraction": float(
            theory["perspective_obbt_wall_fraction"]
        ),
        "use_leaf_parametric_cuts": True,
        "leaf_parametric_wall_fraction": float(
            theory["leaf_parametric_wall_fraction"]
        ),
        "spatial_continuation_wall_fraction": 0.25,
        "scenario_parallel_backend": "spawn_process",
    }
    if tuple(effective["initial_tap_vector"]) != (0, 0):
        raise ValueError("V4 effective initial tap drift")
    if effective["partition_reference_max_rounds"] != 1:
        raise ValueError("V4 effective pilot reference-round drift")
    if effective["scenario_parallel_workers"] != 4:
        raise ValueError("V4 effective worker-count drift")
    return effective


def _render(record):
    result = record["solver_result"]
    metrics = record["transfer_metrics"]
    lines = [
        "# PST 13-Position Dual-Completion Pilot V4",
        "",
        f"Status: `{record['status']}`",
        f"Authorization: `{record['authorization']}`",
        f"Solver termination: `{result['termination_reason']}`",
        f"Strict Luo: `{result['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{result['integrated_kocuk_luo_status']}`",
        f"Pilot interval: `[{result['lower_bound']}, {result['upper_bound']}]`",
        f"Pilot gap: `{result['relative_gap_percent']}%`",
        f"Evaluated taps: `{result['evaluated_tap_vectors']}`",
        f"Reference taps: `{result['partition_reference_tap_vectors']}`",
        f"Combined touches: `{result['combined_distinct_taps']}/169`",
        f"Fractional scenario workers: "
        f"`{result['fractional_scenario_workers_effective']}`",
        f"Fractional/baseline/Pareto rows: `{result['fractional_rows']}` / "
        f"`{result['baseline_rows']}` / `{result['pareto_rows']}`",
        f"KKT fallback recovery attempted/recovered/failed: "
        f"`{result['selection_recovery_attempted']}` / "
        f"`{result['selection_recovered']}` / "
        f"`{result['selection_recovery_failures']}`",
        f"Remaining weak fallbacks: `{result['partition_selection_fallbacks']}`",
        f"Unvisited positive lift fraction: "
        f"`{metrics['positive_lift_fraction']}`",
        f"Median/maximum unvisited lift: "
        f"`{metrics['median_unvisited_lift']}` / "
        f"`{metrics['maximum_unvisited_lift']}`",
        "",
        "## Gate Checks",
        "",
    ]
    lines.extend(
        f"- {name}: `{passed}`"
        for name, passed in sorted(record["checks"].items())
    )
    lines.extend([
        "",
        "This one-shot development gate changes no physical equation or master",
        "relaxation. It parallelizes independent scenario recourse work and",
        "recovers weak valid dual fallbacks on the native source-optimal KKT face.",
    ])
    return "\n".join(lines) + "\n"


def main() -> int:
    if OUTPUT.exists() or GO_GATE.exists():
        raise FileExistsError("refusing to overwrite physical dual pilot V4")
    bundle = build_physical_closure_v4_bundle()
    physical = bundle.physical
    original_gate, original_gate_path, original_gate_sha256 = (
        load_physical_go_gate(physical)
    )
    config = bundle.registration["transfer_activation_pilot"]
    effective = _effective_configuration(bundle)
    radius = float(
        physical.registration["scenarios"]["ambiguity_set"]["radius"]
    )
    result = solve_matpower_luo_decomposition(
        physical.study,
        method="M",
        load_scenario_set=physical.scenarios,
        total_variation_radius=radius,
        initial_tap_vector=tuple(effective["initial_tap_vector"]),
        relative_gap_tolerance=effective["relative_gap_tolerance"],
        max_iterations=effective["max_iterations"],
        max_wall_seconds=effective["max_wall_seconds"],
        oracle_ac_time_limit_seconds=(
            effective["oracle_ac_time_limit_seconds"]
        ),
        scenario_parallel_workers=effective["scenario_parallel_workers"],
        scenario_parallel_backend=effective["scenario_parallel_backend"],
        ac_solver_threads_per_worker=(
            effective["ac_solver_threads_per_worker"]
        ),
        obbt_solver_name=effective["ordinary_obbt_solver"],
        obbt_solver_threads=effective["ordinary_obbt_threads"],
        perspective_obbt_wall_fraction=(
            effective["perspective_obbt_wall_fraction"]
        ),
        spatial_continuation_wall_fraction=(
            effective["spatial_continuation_wall_fraction"]
        ),
        partition_reference_max_rounds=(
            effective["partition_reference_max_rounds"]
        ),
        partition_transfer_mode=effective["partition_transfer_mode"],
        use_leaf_parametric_cuts=effective["use_leaf_parametric_cuts"],
        leaf_parametric_wall_fraction=(
            effective["leaf_parametric_wall_fraction"]
        ),
        max_spatial_nodes=effective["max_spatial_nodes"],
        perspective_anchor_interaction_order=(
            effective["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=(
            effective["fractional_reanchor_interaction_order"]
        ),
        require_branching_certificate=(
            effective["require_branching_certificate"]
        ),
    )
    touched = frozenset(
        result.evaluated_tap_vectors + result.partition_reference_tap_vectors
    )
    target_rows = _transfer_lift_rows(
        physical.study,
        result.cuts,
        config["target_taps"],
        touched,
    )
    unvisited_lifts = tuple(
        row["transfer_lift"] for row in target_rows if not row["touched"]
    )
    positive_count = sum(value > 1e-6 for value in unvisited_lifts)
    positive_fraction = (
        positive_count / len(unvisited_lifts) if unvisited_lifts else 0.0
    )
    median_lift = statistics.median(unvisited_lifts) if unvisited_lifts else 0.0
    maximum_lift = max(unvisited_lifts, default=0.0)
    gates = config["go_gates"]
    first_tap = (
        list(result.evaluated_tap_vectors[0])
        if result.evaluated_tap_vectors else None
    )
    checks = {
        "zero_first_anchor_applied": (
            first_tap == gates["first_evaluated_tap"]
            and result.initial_tap_vector == tuple(gates["first_evaluated_tap"])
        ),
        "strict_luo_pass": (
            result.strict_luo_status == gates["strict_luo_status"]
        ),
        "integrated_kocuk_luo_pass": (
            result.integrated_kocuk_luo_status
            == gates["integrated_kocuk_luo_status"]
        ),
        "partition_reference_failures_zero": (
            result.partition_reference_failure_count
            == gates["partition_reference_failures"]
        ),
        "partition_selection_failures_zero": (
            result.partition_reference_selection_failure_count
            == gates["partition_reference_selection_failures"]
        ),
        "partition_selection_fallbacks_zero": (
            result.partition_reference_selection_fallback_count
            == gates["partition_reference_selection_fallbacks"]
        ),
        "selection_recovery_failures_zero": (
            result.partition_reference_selection_recovery_failure_count
            == gates["partition_reference_selection_recovery_failures"]
        ),
        "leaf_solver_failures_zero": (
            result.leaf_parametric_solver_failure_count
            == gates["leaf_parametric_solver_failures"]
        ),
        "leaf_certificate_failures_zero": (
            result.leaf_parametric_certificate_failure_count
            == gates["leaf_parametric_certificate_failures"]
        ),
        "leaf_time_limits_zero": (
            result.leaf_parametric_time_limit_count
            == gates["leaf_parametric_time_limits"]
        ),
        "worker_failures_zero": (
            result.scenario_parallel_worker_failure_count
            == gates["scenario_worker_failures"]
        ),
        "fractional_workers_exact": (
            result.partition_fractional_scenario_workers_effective
            == gates["fractional_scenario_workers_effective"]
        ),
        "fractional_family_exact": (
            result.partition_fractional_reanchor_master_cut_count
            == gates["fractional_reanchor_master_cuts_exact"]
        ),
        "baseline_family_present": (
            result.partition_baseline_master_cut_count
            >= gates["partition_baseline_master_cuts_minimum"]
        ),
        "pareto_family_present": (
            result.partition_pareto_master_cut_count
            >= gates["partition_pareto_master_cuts_minimum"]
        ),
        "combined_access_bounded": (
            result.full_oracle_and_reference_distinct_tap_count
            <= gates["combined_distinct_taps_maximum"]
        ),
        "pilot_gap_bounded": (
            result.relative_gap <= gates["pilot_relative_gap_maximum"]
        ),
        "pilot_lb_reaches_v1_fraction": (
            result.lower_bound
            >= gates["pilot_lower_bound_fraction_of_v1_minimum"]
            * gates["v1_lower_bound_reference"]
        ),
        "unvisited_target_count_sufficient": (
            len(unvisited_lifts) >= gates["unvisited_target_count_minimum"]
        ),
        "positive_transfer_coverage": (
            positive_fraction
            >= gates["positive_transfer_lift_fraction_minimum"]
        ),
        "median_transfer_lift": (
            median_lift >= gates["median_positive_transfer_lift_minimum"]
        ),
        "maximum_transfer_lift": (
            maximum_lift >= gates["maximum_transfer_lift_minimum"]
        ),
        "no_cartesian_materialization": (
            not result.active_path_materialized_tap_vectors
        ),
        "no_exhaustive_truth": not result.active_path_uses_exhaustive_truth,
    }
    authorization = "GO" if all(checks.values()) else "NO_GO"
    solver_result = {
        "status": result.status,
        "termination_reason": result.termination_reason,
        "oracle_policy": result.oracle_policy,
        "initial_tap_vector": (
            list(result.initial_tap_vector)
            if result.initial_tap_vector is not None else None
        ),
        "strict_luo_status": result.strict_luo_status,
        "integrated_kocuk_luo_status": result.integrated_kocuk_luo_status,
        "best_tap_vector": (
            list(result.best_tap_vector)
            if result.best_tap_vector is not None else None
        ),
        "lower_bound": _finite_or_none(result.lower_bound),
        "upper_bound": _finite_or_none(result.upper_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "relative_gap_percent": _finite_or_none(100.0 * result.relative_gap),
        "iterations": [asdict(row) for row in result.iterations],
        "evaluated_tap_vectors": [
            list(tap) for tap in result.evaluated_tap_vectors
        ],
        "partition_reference_tap_vectors": [
            list(tap) for tap in result.partition_reference_tap_vectors
        ],
        "combined_distinct_taps": (
            result.full_oracle_and_reference_distinct_tap_count
        ),
        "fractional_scenario_workers_effective": (
            result.partition_fractional_scenario_workers_effective
        ),
        "fractional_rows": result.partition_fractional_reanchor_master_cut_count,
        "baseline_rows": result.partition_baseline_master_cut_count,
        "pareto_rows": result.partition_pareto_master_cut_count,
        "partition_reference_failures": result.partition_reference_failure_count,
        "partition_selection_failures": (
            result.partition_reference_selection_failure_count
        ),
        "partition_selection_fallbacks": (
            result.partition_reference_selection_fallback_count
        ),
        "selection_recovery_attempted": (
            result.partition_reference_selection_recovery_attempted_count
        ),
        "selection_recovered": (
            result.partition_reference_selection_recovered_count
        ),
        "selection_recovery_failures": (
            result.partition_reference_selection_recovery_failure_count
        ),
        "partition_failure_reasons": list(
            result.partition_reference_failure_reasons
        ),
        "partition_selection_failure_reasons": list(
            result.partition_reference_selection_failure_reasons
        ),
        "partition_selection_fallback_reasons": list(
            result.partition_reference_selection_fallback_reasons
        ),
        "reanchor_model_builds": result.partition_reanchor_model_build_count,
        "reanchor_reoptimizations": (
            result.partition_reanchor_reoptimization_count
        ),
        "reanchor_solver_recovery_attempts": (
            result.partition_reanchor_solver_recovery_attempt_count
        ),
        "reanchor_solver_recovered_cuts": (
            result.partition_reanchor_solver_recovered_cut_count
        ),
        "reanchor_solver_recovery_failures": (
            result.partition_reanchor_solver_recovery_failure_count
        ),
        "reanchor_refinement_solves": (
            result.partition_reanchor_refinement_solve_count
        ),
        "reanchor_refined_cuts": result.partition_reanchor_refined_cut_count,
        "leaf_solver_failures": result.leaf_parametric_solver_failure_count,
        "leaf_certificate_failures": (
            result.leaf_parametric_certificate_failure_count
        ),
        "leaf_time_limits": result.leaf_parametric_time_limit_count,
        "worker_failures": result.scenario_parallel_worker_failure_count,
        "wall_seconds": result.wall_seconds,
        "active_path_materialized_tap_vectors": (
            result.active_path_materialized_tap_vectors
        ),
        "active_path_uses_exhaustive_truth": (
            result.active_path_uses_exhaustive_truth
        ),
    }
    record = {
        "schema_version": "pst_13tap_physical_dual_completion_pilot_v4",
        "status": (
            "PASS_DUAL_COMPLETION_TRANSFER_PILOT"
            if authorization == "GO"
            else "PARTIAL_DUAL_COMPLETION_TRANSFER_PILOT"
        ),
        "authorization": authorization,
        "claim_scope": "DEVELOPMENT_DUAL_COMPLETION_ONLY",
        "preregistration_path": str(bundle.registration_path.relative_to(ROOT)),
        "preregistration_sha256": bundle.registration_sha256,
        "base_physical_preregistration_sha256": physical.registration_sha256,
        "original_physical_go_gate_path": str(
            original_gate_path.relative_to(ROOT)
        ),
        "original_physical_go_gate_sha256": original_gate_sha256,
        "original_physical_go_authorization": original_gate["authorization"],
        "input_firewall": {
            "v3_aggregate_failure_evidence_opened": True,
            "v3_optimizer_information_opened": False,
            "comparator_artifact_opened": False,
            "exhaustive_truth_opened": False,
        },
        "effective_solver_configuration": effective,
        "solver_result": solver_result,
        "transfer_metrics": {
            "target_count": len(target_rows),
            "unvisited_target_count": len(unvisited_lifts),
            "positive_unvisited_count": positive_count,
            "positive_lift_fraction": positive_fraction,
            "median_unvisited_lift": median_lift,
            "maximum_unvisited_lift": maximum_lift,
            "target_rows": target_rows,
        },
        "checks": checks,
    }
    record = _json_safe(record)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    raw = (
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")
    OUTPUT.write_bytes(raw)
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    artifact_sha256 = hashlib.sha256(raw).hexdigest()
    gate = {
        "schema_version": "pst_13tap_physical_dual_completion_go_gate_v4",
        "authorization": authorization,
        "preregistration_sha256": bundle.registration_sha256,
        "base_physical_preregistration_sha256": (
            physical.registration_sha256
        ),
        "scenario_set_fingerprint": physical.scenarios.fingerprint,
        "pilot_artifact_sha256": artifact_sha256,
    }
    GO_GATE.write_text(
        json.dumps(gate, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "gate": str(GO_GATE.relative_to(ROOT)),
        "authorization": authorization,
        "checks": checks,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if authorization == "GO" else 2


if __name__ == "__main__":
    raise SystemExit(main())
