#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from run_case118_api_pst4_13tap_active_load_homotopy import _study
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_api_pst4_13tap_active_load_m_training_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments"
    / "case118_api_pst4_13tap_active_load_m_training_execution_amendment_v1.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_api_pst4_13tap_active_load_m_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_protocol() -> tuple[dict[str, object], str, str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_M":
        raise ValueError("case118 active-load M protocol is not frozen")
    registration_sha = hashlib.sha256(raw).hexdigest()
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_RESOURCE_CORRECTED_EXECUTION":
        raise ValueError("case118 active-load M amendment is not frozen")
    if amendment["preregistration_sha256"] != registration_sha:
        raise ValueError("case118 active-load M preregistration drifted")
    if _sha256(ROOT / amendment["incident_path"]) != amendment["incident_sha256"]:
        raise ValueError("case118 active-load M incident record drifted")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 active-load M input drifted: {path}")
    for item in registration["selection_provenance"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 M selection provenance drifted: {path}")
    if _sha256(Path(__file__)) != amendment["corrected_runner_sha256"]:
        raise ValueError("case118 active-load M runner drifted")
    return (
        registration,
        registration_sha,
        hashlib.sha256(amendment_raw).hexdigest(),
    )


def _post_run_external_audit(registration, row):
    # These payloads are deliberately opened only after M has returned.
    ac_path = ROOT / registration["selection_provenance"][0]["path"]
    root_path = ROOT / registration["selection_provenance"][1]["path"]
    ac_payload = json.loads(ac_path.read_text(encoding="utf-8"))
    root_payload = json.loads(root_path.read_text(encoding="utf-8"))
    alpha = float(registration["factor_only_profile"]["alpha"])
    ac = next(
        item for item in ac_payload["profiles"]
        if abs(float(item["alpha"]) - alpha) <= 1e-12
    )
    root = next(
        item for item in root_payload["rows"]
        if abs(float(item["alpha"]) - alpha) <= 1e-12
    )
    if not ac["gate_pass"] or not root["strict_root_pass"]:
        raise ValueError("case118 selected alpha lost AC or strict-root admission")
    zero_objective = float(ac["zero"]["objective"])
    screened_far_objective = float(ac["far"]["objective"])
    root_floor = float(root["floor_value"])
    return {
        "loaded_after_m_returned": True,
        "alpha": alpha,
        "zero_original_ac_objective": zero_objective,
        "screened_far_original_ac_objective": screened_far_objective,
        "screened_far_tap_vector": list(ac["far_tap_vector"]),
        "strict_order1_root_floor": root_floor,
        "pre_m_root_gap_against_screened_far": (
            screened_far_objective - root_floor
        ) / abs(screened_far_objective),
        "m_apparent_improvement_over_zero": (
            zero_objective - float(row.upper_bound)
        ) / abs(zero_objective),
        "m_upper_bound_improvement_over_screened_far": (
            screened_far_objective - float(row.upper_bound)
        ) / abs(screened_far_objective),
        "m_lower_bound_lift_over_order1_root": (
            float(row.lower_bound) - root_floor
        ) / abs(root_floor),
    }


def _render(record, benchmark_report):
    row = record["benchmark"]["rows"][0]
    failed = [name for name, passed in record["checks"].items() if not passed]
    return "\n".join((
        "# Case118 API Active-Load Four-PST M Training",
        "",
        f"Status: `{record['status']}`",
        f"Alpha: `{record['factor_only_profile']['alpha']}`",
        f"Placement: `{record['factor_only_profile']['pst_branch_indices']}`",
        f"Selected tap: `{row['tap_vector']}`",
        f"Interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Branch certificate: `{row['branching_certificate_status']}`",
        f"Access: `{row['full_oracle_and_reference_distinct_taps']}/{row['cartesian_tap_vector_count']}`",
        f"Failed checks: `{failed}`",
        "",
        "This remains TRAIN evidence until an independent benefit certificate",
        "and the sealed formal holdout are completed.",
        "",
        benchmark_report,
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 active-load M result")
    registration, registration_sha, amendment_sha = _load_protocol()
    profile = registration["factor_only_profile"]
    alpha = float(profile["alpha"])
    branches = tuple(int(value) for value in profile["pst_branch_indices"])
    study = _study(alpha, branches)
    scenario_name = str(profile["scenario_name"])
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TRAIN",
        scenario_names=(scenario_name,),
        bus_load_multiplier_rows=((1.0,) * len(study.network.buses),),
        nominal_probabilities=(1.0,),
        generator_name="case118_api_active_load_homotopy_training_v1",
        generator_configuration={
            "alpha": f"{alpha:.12g}",
            "physical_screen_payload_opened_before_m": "false",
            "root_payload_opened_before_m": "false",
            "screened_tap_objective_bound_or_state_injected": "false",
            "cartesian_tap_domain_materialized": "false",
        },
    )
    config = registration["method"]
    benchmark = run_pglib_publication_benchmark(
        study,
        methods=("M",),
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        require_branching_certificate=bool(config["require_branching_certificate"]),
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        perspective_core_weight=float(config["perspective_core_weight"]),
        perspective_anchor_interaction_order=int(
            config["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=int(
            config["fractional_reanchor_interaction_order"]
        ),
        fractional_reanchor_max_rounds=int(
            config["fractional_reanchor_max_rounds"]
        ),
        comparison_core_budget=int(config["comparison_core_budget"]),
        luo_max_wall_seconds=float(config["luo_max_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["luo_relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(config["oracle_ac_time_limit_seconds"]),
        obbt_solver_name=str(config["ordinary_obbt_solver"]),
        obbt_solver_threads=int(config["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(
            config["perspective_obbt_wall_fraction"]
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
        partition_transfer_mode=str(config["partition_transfer_mode"]),
        use_leaf_parametric_cuts=bool(config["use_leaf_parametric_cuts"]),
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=float(config["leaf_artificial_penalty"]),
        leaf_local_parametric_obbt_max_targets=int(
            config["leaf_local_parametric_obbt_max_targets"]
        ),
        leaf_local_parametric_obbt_wall_fraction=float(
            config["leaf_local_parametric_obbt_wall_fraction"]
        ),
        luo_initial_tap_policy=str(config["luo_initial_tap_policy"]),
        require_nonzero_truth=False,
        run_configuration={
            "claim_scope": registration["claim_scope"],
            "preregistration_sha256": registration_sha,
            "execution_amendment_sha256": amendment_sha,
            "scenario_role": "TRAIN",
            "factor_only_alpha": f"{alpha:.12g}",
            "candidate_placement": str(list(branches)),
            "physical_screen_payload_opened_before_m": "false",
            "root_payload_opened_before_m": "false",
            "screened_tap_objective_bound_or_state_injected": "false",
            "active_path_materialized_cartesian_taps": "false",
        },
    )
    row, = benchmark.rows
    external = _post_run_external_audit(registration, row)
    gate = registration["acceptance_gate"]
    nonzero_count = sum(value != 0 for value in row.tap_vector)
    checks = {
        "finite_ordered_interval": bool(
            math.isfinite(row.lower_bound)
            and math.isfinite(row.upper_bound)
            and row.lower_bound <= row.upper_bound + 1e-6
        ),
        "gap_at_most_two_percent": (
            row.gap_percent <= float(gate["maximum_gap_percent"]) + 1e-9
        ),
        "far_nonzero_tap": (
            max(abs(value) for value in row.tap_vector)
            >= int(gate["minimum_far_tap_index"])
            and nonzero_count >= int(gate["minimum_nonzero_pst_count"])
        ),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": row.integrated_kocuk_luo_status == "PASS",
        "branching_certificate": bool(
            row.branching_certificate_status == "PASS"
            and row.branching_certificate_solved_nodes
            >= int(gate["minimum_branching_certificate_solved_nodes"])
        ),
        "complete_leaf_dual_recovery": row.missing_dual_leaves == 0,
        "selected_tap_ac_physical": bool(
            row.ac_balance_residual
            <= float(gate["maximum_selected_ac_balance_residual"])
            and row.max_limit_violation
            <= float(gate["maximum_selected_ac_limit_violation"])
        ),
        "factorized_nonenumeration": bool(
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 52
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
            and row.full_oracle_and_reference_tap_fraction
            <= float(gate["maximum_combined_access_fraction"])
        ),
        "scenario_worker_failures_zero": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "zero_direct_tap_cost": row.tap_cost == 0.0,
        "material_apparent_ac_benefit": (
            external["m_apparent_improvement_over_zero"]
            >= float(gate["minimum_apparent_improvement_over_zero"])
        ),
        "external_payloads_loaded_only_after_m": (
            external["loaded_after_m_returned"] is True
        ),
    }
    passed = all(checks.values())
    record = {
        "schema_version": (
            "case118_api_pst4_13tap_active_load_m_training_v1"
        ),
        "status": (
            "GO_BENEFIT_CERTIFICATE_AND_FORMAL_HOLDOUT"
            if passed
            else "PARTIAL_NO_GO"
        ),
        "claim_scope": registration["claim_scope"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "factor_only_profile": profile,
        "scenario_set": scenario_set.to_record(),
        "benchmark": benchmark.to_record(),
        "post_run_external_audit": external,
        "checks": checks,
        "information_firewall": registration["information_firewall"],
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(
        _render(record, render_pglib_publication_benchmark_report(benchmark)),
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": record["status"],
        "tap_vector": list(row.tap_vector),
        "lower_bound": row.lower_bound,
        "upper_bound": row.upper_bound,
        "gap_percent": row.gap_percent,
        "strict_luo_status": row.strict_luo_status,
        "integrated_kocuk_luo_status": row.integrated_kocuk_luo_status,
        "branching_certificate_status": row.branching_certificate_status,
        "branching_certificate_solved_nodes": (
            row.branching_certificate_solved_nodes
        ),
        "missing_dual_leaves": row.missing_dual_leaves,
        "combined_access_fraction": (
            row.full_oracle_and_reference_tap_fraction
        ),
        "apparent_improvement_over_zero": (
            external["m_apparent_improvement_over_zero"]
        ),
        "failed_checks": [
            name for name, value in checks.items() if not value
        ],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
