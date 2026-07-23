#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math

from pst_decomp.case14_congestion_protocol import ROOT, build_case14_study
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit


REGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_m_preflight_v2_preregistration.json"
)
SCENARIO_SET = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_formal_scenario_set_v2.json"
)
GO_GATE = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_formal_go_gate_v2.json"
)
OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_m_preflight_v2.json"
)
CHECKPOINT = (
    ROOT / "output"
    / "case14_13tap_zero_infeasible_m_preflight_v2_benchmark_checkpoint.json"
)


def _sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_inputs():
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_BEFORE_M_PREFLIGHT_V2":
        raise ValueError("case14 M V2 registration is not active")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"case14 M V2 source drift: {source['path']}")
    frozen = json.loads(SCENARIO_SET.read_text(encoding="utf-8"))
    gate = json.loads(GO_GATE.read_text(encoding="utf-8"))
    expected_gate_keys = {
        "schema_version",
        "authorization",
        "preregistration_sha256",
        "scenario_set_artifact_sha256",
        "scenario_set_fingerprint",
        "formal_ac_gate_sha256",
        "information_release",
    }
    if set(gate) != expected_gate_keys or gate["authorization"] != "GO":
        raise ValueError("case14 M V2 did not receive a valid firewalled GO")
    if gate["information_release"] != "BOOLEAN_GO_AND_HASHES_ONLY":
        raise ValueError("case14 M V2 GO gate leaks formal truth")
    if gate["scenario_set_artifact_sha256"] != _sha256(SCENARIO_SET):
        raise ValueError("case14 M V2 scenario artifact hash mismatch")
    return registration, frozen, gate


def _selected_ac_audit(scenarios, tap, frozen, config):
    return run_pglib_robust_ac_audit(
        scenarios.studies,
        tap_vectors=(tap,),
        scenario_names=scenarios.scenario_names,
        scenario_load_multipliers=scenarios.aggregate_load_multipliers,
        nominal_probabilities=scenarios.nominal_probabilities,
        total_variation_radius=float(frozen["total_variation_radius"]),
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(config["ac_audit_time_limit_seconds"]),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["ac_audit_relative_gap_tolerance"]),
        physical_tolerance=1e-6,
        parallel_workers=int(config["comparison_core_budget"]),
        parallel_backend="spawn_process",
        solver_threads_per_worker=1,
    )


def _complete_selected_ac(audit, tolerance: float) -> bool:
    row, = audit.tap_rows
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.gap_percent <= 100.0 * tolerance * 1.01 + 1e-9
        and all(item.physical_status == "PASS" for item in row.scenario_rows)
    )


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case14 M V2 preflight")
    registration, frozen, gate = _load_inputs()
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
        raise ValueError("case14 M V2 scenario-set fingerprint drifted")
    config = registration["algorithm"]
    result = run_pglib_publication_benchmark(
        study,
        methods=("M",),
        load_scenario_set=scenarios,
        total_variation_radius=float(frozen["total_variation_radius"]),
        require_branching_certificate=True,
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["comparison_core_budget"]),
        luo_max_wall_seconds=float(config["luo_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(
            config["oracle_ac_time_limit_seconds"]
        ),
        obbt_solver_name=str(config["ordinary_obbt_solver"]),
        obbt_solver_threads=int(config["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(
            config["perspective_obbt_wall_fraction"]
        ),
        perspective_anchor_interaction_order=int(
            config["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=int(
            config["fractional_reanchor_interaction_order"]
        ),
        spatial_continuation_wall_fraction=float(
            config["spatial_continuation_wall_fraction"]
        ),
        branching_certificate_wall_fraction=float(
            config["branching_certificate_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            config["partition_reference_max_rounds"]
        ),
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "claim_scope": "CASE14_ZERO_INFEASIBLE_M_PREFLIGHT_V2",
            "registration_sha256": _sha256(REGISTRATION),
            "scenario_set_artifact_sha256": _sha256(SCENARIO_SET),
            "formal_go_gate_sha256": _sha256(GO_GATE),
            "formal_ac_truth_artifact_opened": "false",
            "training_truth_artifact_opened": "false",
            "cartesian_truth_opened": "false",
        },
    )
    checkpoint = {
        "schema_version": "case14_m_v2_benchmark_checkpoint",
        "registration_sha256": _sha256(REGISTRATION),
        "scenario_set_fingerprint": scenarios.fingerprint,
        "benchmark": result.to_record(),
    }
    CHECKPOINT.parent.mkdir(parents=True, exist_ok=True)
    CHECKPOINT.write_text(
        json.dumps(checkpoint, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    row, = result.rows
    has_incumbent = len(row.tap_vector) == 4 and math.isfinite(row.upper_bound)
    selected_audit = (
        _selected_ac_audit(scenarios, row.tap_vector, frozen, config)
        if has_incumbent else None
    )
    family = row.cuts_by_family_dict
    audit_tolerance = float(config["ac_audit_relative_gap_tolerance"])
    checks = {
        "finite_incumbent": has_incumbent,
        "initial_infeasibility_no_goods_installed": (
            family.get("feasibility_no_good", 0) >= 1
        ),
        "far_tap_selection": (
            has_incumbent and max(abs(value) for value in row.tap_vector) >= 4
        ),
        "selected_original_ac": (
            selected_audit is not None
            and _complete_selected_ac(selected_audit, audit_tolerance)
        ),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": row.integrated_kocuk_luo_status == "PASS",
        "gap_at_most_2_percent": (
            math.isfinite(row.gap_percent) and row.gap_percent <= 2.0 + 1e-9
        ),
        "factorized_nonenumeration": (
            row.selector_binary_count == 52
            and row.cartesian_tap_vector_count == 28561
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
        ),
        "scenario_worker_failures_zero": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "zero_direct_tap_cost": row.tap_cost == 0.0,
    }
    passed = all(checks.values())
    record = {
        "schema_version": "case14_13tap_zero_infeasible_m_preflight_v2",
        "status": (
            "PASS_M_PREFLIGHT_V2__AUTHORIZE_B2"
            if passed else "PARTIAL_M_PREFLIGHT_V2__NO_B2"
        ),
        "registration_sha256": _sha256(REGISTRATION),
        "scenario_set_fingerprint": scenarios.fingerprint,
        "go_gate_sha256": _sha256(GO_GATE),
        "checks": checks,
        "benchmark": result.to_record(),
        "selected_tap_original_ac_audit": (
            None if selected_audit is None else selected_audit.to_record()
        ),
        "diagnostics": {
            "tap_vector": list(row.tap_vector),
            "lower_bound": row.lower_bound if math.isfinite(row.lower_bound) else None,
            "upper_bound": row.upper_bound if math.isfinite(row.upper_bound) else None,
            "gap_percent": row.gap_percent if math.isfinite(row.gap_percent) else None,
            "termination_reason": row.termination_reason,
            "combined_distinct_taps": row.full_oracle_and_reference_distinct_taps,
            "combined_access_fraction": row.full_oracle_and_reference_tap_fraction,
            "feasibility_no_good_count": family.get("feasibility_no_good", 0),
            "baseline_rows": family.get("partition_baseline_master", 0),
            "pareto_rows": family.get("partition_pareto_master", 0),
            "fractional_rows": family.get(
                "partition_fractional_reanchor_master",
                0,
            ),
            "benchmark_checkpoint": str(CHECKPOINT.relative_to(ROOT)),
        },
        "information_firewall": {
            "formal_ac_truth_artifact_opened": False,
            "training_truth_artifact_opened": False,
            "b2_artifact_opened": False,
            "cartesian_truth_opened": False,
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(
        "# Case14 Zero-Infeasible M Preflight V2\n\n"
        f"Status: `{record['status']}`\n\n"
        + render_pglib_publication_benchmark_report(result),
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": record["status"],
        **record["diagnostics"],
        "strict_luo": checks["strict_luo"],
        "integrated_kocuk_luo": checks["integrated_kocuk_luo"],
        "selected_original_ac": checks["selected_original_ac"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
