#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    case14_cycle_branches,
    non_load_case_fingerprint,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_deterministic_m_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_inputs():
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_DETERMINISTIC_M":
        raise ValueError("case14 restoration M registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(
                f"registered restoration M source drifted: {source['path']}"
            )

    token_spec = registration["go_token"]
    token = json.loads(
        (ROOT / token_spec["path"]).read_text(encoding="utf-8")
    )
    if (
        token["status"] != "GO_DETERMINISTIC_M_PREREGISTRATION"
        or token["information_release"] != "BOOLEAN_GO_AND_HASHES_ONLY"
        or token["formal_scenario_sha256"]
        != registration["formal_scenario"]["sha256"]
        or token["formal_factor_sha256"]
        != registration["formal_scenario"]["factor_sha256"]
        or token["pst_branch_indices"]
        != registration["pst"]["branch_indices"]
    ):
        raise ValueError("case14 restoration M GO token drifted")

    scenario_spec = registration["formal_scenario"]
    scenario = json.loads(
        (ROOT / scenario_spec["path"]).read_text(encoding="utf-8")
    )
    if (
        scenario["status"] != "FROZEN_FACTOR_ONLY_BEFORE_FORMAL_AC"
        or scenario["factor_sha256"] != scenario_spec["factor_sha256"]
        or scenario["pst_branch_indices"]
        != registration["pst"]["branch_indices"]
        or scenario["information_firewall"]["contains_tap_truth"]
        or scenario["information_firewall"][
            "contains_objective_bound_state_cut_or_dual_truth"
        ]
    ):
        raise ValueError("case14 restoration M factor firewall drifted")

    branches = tuple(
        int(value) for value in registration["pst"]["branch_indices"]
    )
    study = build_case14_study(branches)
    network = registration["network"]
    if (
        study.network.source_sha256 != network["sha256"]
        or non_load_case_fingerprint(study.network)
        != network["non_load_fingerprint"]
        or study.selector_layout.block_sizes != (13, 13, 13, 13)
        or study.tap_vector_count != 28561
        or study.tap_cost((0, 0, 0, 0)) != 0.0
        or any(
            device.branch_index not in frozenset(case14_cycle_branches())
            for device in study.pst_devices
        )
    ):
        raise ValueError("case14 restoration M study identity drifted")

    generator_configuration = {
        "source_factor_sha256": scenario["factor_sha256"],
        "seed": int(scenario["generator"]["seed"]),
        "relative_log_sigma": float(
            scenario["generator"]["relative_log_sigma"]
        ),
        "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
        "non_load_network_data": "unchanged",
    }
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="INTEGRATION",
        scenario_names=(scenario["scenario_name"],),
        bus_load_multiplier_rows=(scenario["bus_load_multipliers"],),
        nominal_probabilities=(1.0,),
        generator_name="case14_zero_infeasible_restoration_formal_v1",
        generator_configuration=generator_configuration,
    )
    if (
        scenario_set.fingerprint
        != registration["formal_scenario"]["scenario_set_fingerprint"]
        or scenario_set.scenarios[0].factor_sha256
        != registration["formal_scenario"]["scenario_factor_sha256"]
    ):
        raise ValueError("case14 restoration M scenario set drifted")
    return registration, study, scenario_set, token


def _selected_ac_audit(scenario_set, tap, config):
    return run_pglib_robust_ac_audit(
        scenario_set.studies,
        tap_vectors=(tap,),
        scenario_names=scenario_set.scenario_names,
        scenario_load_multipliers=scenario_set.aggregate_load_multipliers,
        nominal_probabilities=scenario_set.nominal_probabilities,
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


def _complete_ac_pass(audit, tolerance: float) -> bool:
    row, = audit.tap_rows
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.gap_percent <= 100.0 * tolerance * 1.01 + 1e-9
        and all(
            scenario.physical_status == "PASS"
            for scenario in row.scenario_rows
        )
    )


def _render(record, benchmark_report: str) -> str:
    row = record["benchmark"]["rows"][0]
    checks = record["scientific_checks"]
    return "\n".join((
        "# Case14 Zero-Infeasible 13-Position Deterministic M",
        "",
        f"Status: `{record['status']}`",
        f"Tap: `{tuple(row['tap_vector'])}`",
        f"Interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Final spatial: `{row['branching_certificate_status']}`",
        f"Selected original AC: `{checks['selected_tap_original_ac']}`",
        f"Factorized nonenumeration: `{checks['factorized_nonenumeration']}`",
        "",
        "Zero is allowed to be exactly infeasible. This row claims",
        "feasibility restoration and certified optimization over feasible",
        "taps, not a percentage objective benefit relative to zero.",
        "",
        benchmark_report,
    ))


def main() -> int:
    if OUTPUT.exists() or OUTPUT.with_suffix(".md").exists():
        raise FileExistsError(
            "refusing to overwrite case14 restoration deterministic M"
        )
    registration, study, scenario_set, token = _load_inputs()
    config = registration["m_configuration"]
    result = run_pglib_publication_benchmark(
        study,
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
            "case14_restoration_m_preregistration_sha256": (
                _sha256(PREREGISTRATION)
            ),
            "go_token_sha256": registration["go_token"]["sha256"],
            "formal_scenario_sha256": (
                registration["formal_scenario"]["sha256"]
            ),
            "formal_factor_sha256": (
                registration["formal_scenario"]["factor_sha256"]
            ),
            "m_input_scope": (
                "factor_placement_domain_boolean_go_and_frozen_settings_only"
            ),
            "formal_gate_result_parsed_by_m_runner": "false",
            "formal_gate_tap_rank_objective_bound_state_cut_dual_opened_by_m": (
                "false"
            ),
            "training_truth_opened_by_m": "false",
            "cartesian_truth_opened_by_m": "false",
            "claim_scope": (
                "ZERO_INFEASIBLE_FEASIBILITY_RESTORATION_AND_"
                "DETERMINISTIC_KOCUK_LUO_CLOSURE"
            ),
        },
    )
    row, = result.rows
    selected_audit = _selected_ac_audit(
        scenario_set,
        row.tap_vector,
        config,
    )
    tolerance = float(config["relative_gap_tolerance"])
    acceptance = registration["scientific_acceptance"]
    far_threshold = int(acceptance["far_tap_minimum_max_abs_index"])
    access_limit = float(acceptance["maximum_combined_access_fraction"])
    families = row.cuts_by_family_dict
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
        "complete_cglp_created": families.get("cglp", 0) >= 1,
        "complete_dual_frontier": (
            row.dual_backed_leaves + row.certified_infeasible_leaves > 0
            and row.missing_dual_leaves == 0
        ),
        "selected_tap_original_ac": _complete_ac_pass(
            selected_audit,
            tolerance,
        ),
        "factorized_nonenumeration": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 52
            and row.cartesian_tap_vector_count == 28561
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
            and row.full_oracle_and_reference_tap_fraction <= access_limit
        ),
        "zero_direct_tap_cost": row.tap_cost == 0.0,
        "scenario_worker_failures_zero": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "persistent_master": row.master_model_build_count <= 1,
    }
    passed = all(scientific_checks.values())
    record = {
        "schema_version": (
            "case14_13tap_zero_infeasible_restoration_deterministic_m_v1"
        ),
        "status": (
            "PASS_CASE14_RESTORATION_M_PENDING_INDEPENDENT_B2"
            if passed
            else "PARTIAL_CASE14_RESTORATION_M_NO_GO"
        ),
        "claim_scope": (
            "ZERO_INFEASIBLE_FEASIBILITY_RESTORATION_AND_"
            "DETERMINISTIC_KOCUK_LUO_CLOSURE"
        ),
        "zero_tap_percentage_benefit_claimed": False,
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "go_token": registration["go_token"],
        "formal_scenario": registration["formal_scenario"],
        "m_input_firewall": registration["information_firewall"],
        "benchmark": result.to_record(),
        "selected_tap_original_ac_audit": selected_audit.to_record(),
        "scientific_checks": scientific_checks,
        "diagnostics": {
            "benchmark_row_status": row.status,
            "termination_reason": row.termination_reason,
            "certificate_width": row.upper_bound - row.lower_bound,
            "combined_distinct_taps": (
                row.full_oracle_and_reference_distinct_taps
            ),
            "combined_access_fraction": (
                row.full_oracle_and_reference_tap_fraction
            ),
            "oracle_distinct_taps": row.unique_tap_vectors_evaluated,
            "selected_ac_lower_bound": selected_audit.lower_bound,
            "selected_ac_upper_bound": selected_audit.upper_bound,
            "selected_ac_gap_percent": selected_audit.gap_percent,
            "dual_backed_leaves": row.dual_backed_leaves,
            "certified_infeasible_leaves": (
                row.certified_infeasible_leaves
            ),
            "missing_dual_leaves": row.missing_dual_leaves,
            "cuts_by_family": families,
            "master_model_build_count": row.master_model_build_count,
        },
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
    print(
        json.dumps(
            {
                "output": str(OUTPUT.relative_to(ROOT)),
                "status": record["status"],
                "tap_vector": list(row.tap_vector),
                "lower_bound": row.lower_bound,
                "upper_bound": row.upper_bound,
                "gap_percent": row.gap_percent,
                "strict_luo_status": row.strict_luo_status,
                "integrated_kocuk_luo_status": (
                    row.integrated_kocuk_luo_status
                ),
                "branching_certificate_status": (
                    row.branching_certificate_status
                ),
                "combined_distinct_taps": (
                    row.full_oracle_and_reference_distinct_taps
                ),
                "selected_ac_gap_percent": selected_audit.gap_percent,
                "checks": scientific_checks,
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
