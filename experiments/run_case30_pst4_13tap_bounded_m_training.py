#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case30_pst4_13tap_compatibility_screen import (
    _build_study,
    _sha256,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


PREREGISTRATION = (
    ROOT / "experiments/case30_pst4_13tap_bounded_m_training_preregistration.json"
)
AMENDMENT = (
    ROOT / "experiments/case30_pst4_13tap_bounded_m_training_execution_amendment_v2.json"
)
OUTPUT = ROOT / "results/experiments/case30_pst4_13tap_bounded_m_training_v1.json"


def _load_protocol() -> tuple[dict[str, object], tuple[int, ...], str, str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    registration_sha = hashlib.sha256(raw).hexdigest()
    if registration["status"] != "FROZEN_BEFORE_BOUNDED_M_TRAINING":
        raise ValueError("case30 bounded-M TRAIN protocol is not frozen")
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_CORRECTED_BOUNDED_M_TRAINING_EXECUTION":
        raise ValueError("case30 bounded-M execution amendment is not frozen")
    if amendment["preregistration_sha256"] != registration_sha:
        raise ValueError("case30 bounded-M preregistration drifted")
    if amendment["runner_sha256"] != _sha256(Path(__file__)):
        raise ValueError("case30 bounded-M runner drifted")
    if _sha256(ROOT / amendment["base_execution_amendment_path"]) != amendment[
        "base_execution_amendment_sha256"
    ]:
        raise ValueError("case30 bounded-M base execution amendment drifted")
    if _sha256(ROOT / amendment["incident_path"]) != amendment[
        "incident_sha256"
    ]:
        raise ValueError("case30 bounded-M execution incident drifted")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"case30 bounded-M source drifted: {source['path']}")
    selection = registration["selected_placement_source"]
    selected_payload = json.loads(
        (ROOT / selection["path"]).read_text(encoding="utf-8")
    )
    expected = tuple(selection["required_unique_advanced_placement"])
    advanced = tuple(tuple(row) for row in selected_payload["advanced_placements"])
    if (
        selected_payload["screen_result"] != selection["required_screen_result"]
        or advanced != (expected,)
        or expected != tuple(registration["pst"]["branch_indices"])
    ):
        raise ValueError("case30 bounded-M placement identity drifted")
    return registration, expected, registration_sha, hashlib.sha256(amendment_raw).hexdigest()


def _render(record: dict[str, object], benchmark_report: str) -> str:
    row = record["benchmark"]["rows"][0]
    failed = [name for name, passed in record["checks"].items() if not passed]
    return "\n".join((
        "# Case30 Four-PST 13-Position Bounded-M TRAIN Preflight",
        "",
        f"Status: `{record['status']}`",
        f"Placement: `{record['pst_branch_indices']}`",
        f"Tap: `{row['tap_vector']}`",
        f"Interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Spatial certificate: `{row['branching_certificate_status']}`",
        f"Missing dual leaves: `{row['missing_dual_leaves']}`",
        f"Combined access: `{row['full_oracle_and_reference_distinct_taps']}/{row['cartesian_tap_vector_count']}`",
        f"Failed checks: `{failed}`",
        "",
        "This is TRAIN-only placement reliability evidence. It cannot be",
        "reported as the independent formal four-PST closure row.",
        "",
        benchmark_report,
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 bounded-M TRAIN result")
    registration, branches, registration_sha, amendment_sha = _load_protocol()
    physical = build_preregistered_physical_bundle()
    scope = registration["physical_scope"]
    source = physical.scenarios.scenarios[int(scope["training_source_index"])]
    if (
        source.name != scope["training_profile"]
        or source.factor_sha256 != scope["training_factor_sha256"]
    ):
        raise ValueError("case30 bounded-M TRAIN scenario identity drifted")
    study = _build_study(physical.study.network, branches)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TRAIN",
        scenario_names=(source.name,),
        bus_load_multiplier_rows=(source.bus_load_multipliers,),
        nominal_probabilities=(1.0,),
        generator_name="case30_pst4_profile_a_bounded_m_training_v1",
        generator_configuration={
            "placement_source": registration["selected_placement_source"]["path"],
            "formal_holdout_truth_opened": "false",
            "screened_tap_or_bound_injected": "false",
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
        perspective_anchor_interaction_order=int(config["perspective_anchor_interaction_order"]),
        fractional_reanchor_interaction_order=int(config["fractional_reanchor_interaction_order"]),
        fractional_reanchor_max_rounds=int(config["fractional_reanchor_max_rounds"]),
        comparison_core_budget=int(config["comparison_core_budget"]),
        luo_max_wall_seconds=float(config["luo_max_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["luo_relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(config["oracle_ac_time_limit_seconds"]),
        scenario_parallel_workers=int(config["scenario_parallel_workers"]),
        scenario_parallel_backend=str(config["scenario_parallel_backend"]),
        ac_solver_threads_per_worker=int(config["ac_solver_threads_per_worker"]),
        obbt_solver_name=str(config["ordinary_obbt_solver"]),
        obbt_solver_threads=int(config["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(config["perspective_obbt_wall_fraction"]),
        spatial_continuation_wall_fraction=float(config["spatial_continuation_wall_fraction"]),
        branching_certificate_wall_fraction=float(config["branching_certificate_wall_fraction"]),
        partition_reference_max_rounds=int(config["partition_reference_max_rounds"]),
        partition_transfer_mode=str(config["partition_transfer_mode"]),
        use_leaf_parametric_cuts=bool(config["use_leaf_parametric_cuts"]),
        leaf_parametric_wall_fraction=float(config["leaf_parametric_wall_fraction"]),
        leaf_artificial_penalty=float(config["leaf_artificial_penalty"]),
        leaf_local_parametric_obbt_max_targets=int(config["leaf_local_parametric_obbt_max_targets"]),
        leaf_local_parametric_obbt_wall_fraction=float(config["leaf_local_parametric_obbt_wall_fraction"]),
        luo_initial_tap_policy=str(config["luo_initial_tap_policy"]),
        require_nonzero_truth=False,
        run_configuration={
            "claim_scope": registration["claim_scope"],
            "preregistration_sha256": registration_sha,
            "execution_amendment_sha256": amendment_sha,
            "scenario_role": "TRAIN",
            "candidate_placement": str(list(branches)),
            "formal_holdout_truth_opened": "false",
            "training_ac_tap_or_bound_injected": "false",
            "active_path_materialized_cartesian_taps": "false",
        },
    )
    row, = benchmark.rows
    gate = registration["formal_authorization_gate"]
    conservative_improvement = (
        float(gate["registered_zero_ac_lower_bound_for_post_run_check_only"])
        - float(row.upper_bound)
    ) / abs(float(gate["registered_zero_ac_lower_bound_for_post_run_check_only"]))
    checks = {
        "finite_ordered_interval": (
            math.isfinite(row.lower_bound)
            and math.isfinite(row.upper_bound)
            and row.lower_bound <= row.upper_bound + 1e-6
        ),
        "gap_at_most_two_percent": row.gap_percent <= float(gate["maximum_gap_percent"]) + 1e-9,
        "far_nonzero_tap": max(abs(value) for value in row.tap_vector) >= int(gate["far_tap_minimum_max_abs_index"]),
        "strict_luo": row.strict_luo_status == gate["strict_luo_status"],
        "integrated_kocuk_luo": row.integrated_kocuk_luo_status == gate["integrated_kocuk_luo_status"],
        "branching_certificate": (
            row.branching_certificate_status == gate["branching_certificate_status"]
            and row.branching_certificate_solved_nodes >= int(gate["minimum_branching_certificate_solved_nodes"])
        ),
        "complete_leaf_dual_recovery": row.missing_dual_leaves == int(gate["missing_dual_leaves"]),
        "selected_tap_ac_physical": (
            row.ac_balance_residual <= float(gate["maximum_selected_ac_balance_residual"])
            and row.max_limit_violation <= float(gate["maximum_selected_ac_limit_violation"])
        ),
        "factorized_nonenumeration": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == int(gate["selector_binary_count"])
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
            and row.full_oracle_and_reference_tap_fraction <= float(gate["maximum_combined_access_fraction"])
        ),
        "scenario_worker_failures_zero": row.scenario_parallel_worker_failure_count == int(gate["scenario_worker_failures"]),
        "zero_direct_tap_cost": row.tap_cost == float(gate["zero_direct_tap_cost"]),
        "material_conservative_benefit": conservative_improvement >= float(gate["minimum_post_run_conservative_improvement_over_zero"]),
    }
    passed = all(checks.values())
    record = {
        "schema_version": "case30_pst4_13tap_bounded_m_training_v1",
        "status": "GO_FORMAL_HOLDOUT" if passed else "PARTIAL_NO_GO_FORMAL_HOLDOUT",
        "claim_scope": registration["claim_scope"],
        "pst_branch_indices": list(branches),
        "scenario_set": scenario_set.to_record(),
        "benchmark": benchmark.to_record(),
        "post_run_conservative_improvement": conservative_improvement,
        "checks": checks,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment_path": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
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
        "branching_certificate_solved_nodes": row.branching_certificate_solved_nodes,
        "missing_dual_leaves": row.missing_dual_leaves,
        "combined_access_fraction": row.full_oracle_and_reference_tap_fraction,
        "failed_checks": [name for name, value in checks.items() if not value],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
