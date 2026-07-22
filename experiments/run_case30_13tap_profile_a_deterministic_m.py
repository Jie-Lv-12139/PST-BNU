#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT / "experiments/case30_13tap_profile_a_deterministic_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments/case30_13tap_profile_a_deterministic_execution_amendment_v2.json"
)
OUTPUT = (
    ROOT / "results/experiments/case30_13tap_profile_a_deterministic_m_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str, str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    registration_sha = hashlib.sha256(raw).hexdigest()
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 deterministic registration is not frozen")
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_CORRECTED_EXECUTION":
        raise ValueError("case30 deterministic amendment is not frozen")
    if amendment["base_preregistration"]["sha256"] != registration_sha:
        raise ValueError("case30 deterministic base registration drifted")
    for item in registration["frozen_inputs"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case30 deterministic input hash drifted: {path}")
    expected_runner = amendment["corrected_runner"]["sha256"]
    if _sha256(Path(__file__)) != expected_runner:
        raise ValueError("case30 deterministic runner hash drifted")
    return (
        registration,
        registration_sha,
        hashlib.sha256(amendment_raw).hexdigest(),
    )


def _single_scenario_set(physical, registration):
    scenario_config = registration["scenario"]
    index = int(scenario_config["source_index"])
    scenario = physical.scenarios.scenarios[index]
    if scenario.name != scenario_config["name"]:
        raise ValueError("case30 deterministic scenario name drifted")
    if scenario.factor_sha256 != scenario_config["factor_sha256"]:
        raise ValueError("case30 deterministic scenario factor drifted")
    result = build_load_scenario_set_from_bus_factors(
        physical.study,
        role="INTEGRATION",
        scenario_names=(scenario.name,),
        bus_load_multiplier_rows=(scenario.bus_load_multipliers,),
        nominal_probabilities=(1.0,),
        generator_name="frozen_case30_profile_a_deterministic_isolation_v1",
        generator_configuration={
            "source_scenario_set_fingerprint": physical.scenarios.fingerprint,
            "source_scenario_index": index,
            "source_factor_sha256": scenario.factor_sha256,
            "selection_scope": "post_boundary_deterministic_isolation",
            "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
            "non_load_network_data": "unchanged",
        },
    )
    if result.fingerprint != scenario_config[
        "derived_single_scenario_set_fingerprint"
    ]:
        raise ValueError("case30 deterministic single-scenario set drifted")
    return result


def _selected_ac_audit(study_set, tap, config):
    return run_pglib_robust_ac_audit(
        study_set.studies,
        tap_vectors=(tap,),
        scenario_names=study_set.scenario_names,
        scenario_load_multipliers=study_set.aggregate_load_multipliers,
        nominal_probabilities=study_set.nominal_probabilities,
        total_variation_radius=0.0,
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(
            config["selected_ac_time_limit_seconds"]
        ),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["relative_gap_tolerance"]),
        physical_tolerance=1e-6,
        parallel_workers=1,
        parallel_backend="sequential",
        solver_threads_per_worker=int(config["core_budget"]),
    )


def _complete_ac_pass(audit, tolerance):
    row, = audit.tap_rows
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.gap_percent <= 100.0 * float(tolerance) * 1.01 + 1e-9
        and all(
            scenario.physical_status == "PASS"
            for scenario in row.scenario_rows
        )
    )


def _render(record, benchmark_report):
    row = record["benchmark"]["rows"][0]
    checks = record["scientific_checks"]
    denominator = row["cartesian_tap_vector_count"]
    return "\n".join((
        "# Case30 13-Position Profile-A Deterministic M",
        "",
        f"Status: `{record['status']}`",
        f"Tap: `{tuple(row['tap_vector'])}`",
        f"Interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Final spatial: `{row['branching_certificate_status']}`",
        f"Original AC: `{checks['selected_tap_original_ac']}`",
        f"Combined access: `{record['diagnostics']['combined_distinct_taps']}/{denominator}`",
        "",
        "Benefit and an independent discrete-AC comparator remain firewalled",
        "post-M stages and are not credited by this artifact.",
        "",
        benchmark_report,
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 deterministic M")
    registration, registration_sha, amendment_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    if physical.scenarios.fingerprint != registration["scenario"][
        "source_scenario_set_fingerprint"
    ]:
        raise ValueError("case30 deterministic source scenario set drifted")
    scenario_set = _single_scenario_set(physical, registration)
    config = registration["m_configuration"]
    result = run_pglib_publication_benchmark(
        physical.study,
        methods=("M",),
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        require_branching_certificate=True,
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["core_budget"]),
        luo_max_wall_seconds=float(config["luo_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(
            config["oracle_ac_time_limit_seconds"]
        ),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(config["core_budget"]),
        perspective_obbt_wall_fraction=float(
            config["perspective_obbt_wall_fraction"]
        ),
        perspective_anchor_interaction_order=1,
        fractional_reanchor_interaction_order=1,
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
        leaf_artificial_penalty=1e6,
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "case30_deterministic_preregistration_sha256": registration_sha,
            "case30_execution_amendment_sha256": amendment_sha,
            "source_full_scenario_set_fingerprint": physical.scenarios.fingerprint,
            "single_scenario_set_fingerprint": scenario_set.fingerprint,
            "scenario_selection_scope": "post_boundary_deterministic_isolation",
            "m_reads_prior_robust_m_artifact": "false",
            "m_reads_benefit_or_comparator_artifact": "false",
            "cartesian_tap_vectors_materialized": "false",
        },
    )
    row, = result.rows
    selected_audit = _selected_ac_audit(scenario_set, row.tap_vector, config)
    tolerance = float(config["relative_gap_tolerance"])
    far_threshold = int(registration["scientific_acceptance"][
        "far_tap_minimum_max_abs_index"
    ])
    expected_selector_binaries = int(registration["frozen_invariants"][
        "selector_binary_count"
    ])
    access_limit = float(registration["scientific_acceptance"][
        "maximum_combined_access_fraction"
    ])
    scientific_checks = {
        "certified_gap": (
            math.isfinite(row.lower_bound)
            and math.isfinite(row.upper_bound)
            and row.lower_bound <= row.upper_bound + 1e-6
            and row.gap_percent <= 100.0 * tolerance * 1.01 + 1e-9
        ),
        "benchmark_method_status": row.status == "PASS",
        "far_tap_selection": (
            bool(row.tap_vector)
            and max(abs(value) for value in row.tap_vector) >= far_threshold
        ),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": row.integrated_kocuk_luo_status == "PASS",
        "final_spatial_certificate": row.branching_certificate_status == "PASS",
        "selected_tap_original_ac": _complete_ac_pass(
            selected_audit,
            tolerance,
        ),
        "factorized_nonenumeration": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == expected_selector_binaries
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
            and row.full_oracle_and_reference_tap_fraction <= access_limit
        ),
        "zero_direct_tap_cost": row.tap_cost == 0.0,
        "scenario_worker_failures_zero": (
            row.scenario_parallel_worker_failure_count == 0
        ),
    }
    pass_m = all(scientific_checks.values())
    families = row.cuts_by_family_dict
    diagnostics = {
        "benchmark_row_status": row.status,
        "termination_reason": row.termination_reason,
        "certificate_width": row.upper_bound - row.lower_bound,
        "combined_distinct_taps": row.full_oracle_and_reference_distinct_taps,
        "combined_access_fraction": row.full_oracle_and_reference_tap_fraction,
        "oracle_distinct_taps": row.unique_tap_vectors_evaluated,
        "selected_ac_lower_bound": selected_audit.lower_bound,
        "selected_ac_upper_bound": selected_audit.upper_bound,
        "selected_ac_gap_percent": selected_audit.gap_percent,
        "partition_reference_failures": families.get(
            "partition_reference_failure", 0
        ),
        "leaf_parametric_time_limits": families.get(
            "leaf_parametric_time_limit", 0
        ),
        "pareto_rows": families.get("partition_pareto_master", 0),
        "fractional_rows": families.get(
            "partition_fractional_reanchor_master", 0
        ),
        "baseline_rows": families.get("partition_baseline_master", 0),
    }
    record = {
        "schema_version": "case30_13tap_profile_a_deterministic_m_v1",
        "status": (
            "PASS_M_PENDING_BENEFIT_AND_INDEPENDENT_COMPARATOR"
            if pass_m else "PARTIAL_DETERMINISTIC_M_NO_GO"
        ),
        "claim_scope": "DETERMINISTIC_REALISTIC_RANGE_STRICT_CLOSURE_ISOLATION",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment_path": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
        "source_full_scenario_set_fingerprint": physical.scenarios.fingerprint,
        "single_scenario_set": scenario_set.to_record(),
        "m_input_firewall": registration["information_firewall"],
        "benchmark": result.to_record(),
        "selected_tap_original_ac_audit": selected_audit.to_record(),
        "scientific_checks": scientific_checks,
        "diagnostics": diagnostics,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(
        _render(record, render_pglib_publication_benchmark_report(result)),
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
        "combined_distinct_taps": row.full_oracle_and_reference_distinct_taps,
        "selected_ac_gap_percent": selected_audit.gap_percent,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if pass_m else 2


if __name__ == "__main__":
    raise SystemExit(main())
