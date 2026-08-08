#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, replace
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.pglib_publication_benchmark import (
    PrecomputedZeroTapAC,
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_typical_pst4_13tap_hs4_v4_closure_retry_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_typical_pst4_13tap_hs4_v4_closure_v2.json"
)
REPORT = OUTPUT.with_suffix(".md")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_SOLVER_BACKED_CLOSURE":
        raise ValueError("case118 economic closure protocol is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 economic closure source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 economic closure runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _zero_incumbent(study, config):
    result = solve_fixed_tap_acopf(
        study,
        (0, 0, 0, 0),
        time_limit_seconds=float(config["wall_seconds"]),
        relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(config["threads"]),
        ),
    )
    return result, PrecomputedZeroTapAC(
        network_name=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        ac_result=result,
    )


def _formal_study(registration) -> tuple[MatpowerPSTCase, tuple[float, ...]]:
    case = registration["case"]
    profile = registration["formal_profile"]
    pressure = registration["pressure_ray"]
    network = load_pglib_case(ROOT / case["network_path"])
    scale = float(profile["uniform_load_scale"])
    tau = float(profile["tau"])
    receivers = frozenset(int(value) for value in pressure["receiver_bus_ids"])
    donors = frozenset(int(value) for value in pressure["donor_bus_ids"])
    receiver_load = sum(
        bus.pd_mw for bus in network.buses if bus.bus_id in receivers
    )
    donor_load = sum(
        bus.pd_mw for bus in network.buses if bus.bus_id in donors
    )
    shifted_mw = scale * tau * donor_load
    receiver_factor = scale + shifted_mw / receiver_load
    donor_factor = scale * (1.0 - tau)
    factors = tuple(
        receiver_factor
        if bus.bus_id in receivers
        else donor_factor
        if bus.bus_id in donors
        else scale
        for bus in network.buses
    )
    pressured = replace(
        network,
        name=(
            f"{network.name}_formal_active_only_"
            f"s{scale:.3f}_t{tau:.3f}"
        ),
        buses=tuple(
            replace(
                bus,
                pd_mw=bus.pd_mw * factor,
                qd_mvar=bus.qd_mvar * scale,
            )
            for bus, factor in zip(network.buses, factors)
        ),
    )
    taps = tuple(int(value) for value in case["tap_domain"])
    study = MatpowerPSTCase(
        network=pressured,
        pst_devices=tuple(
            PSTDevice(
                int(branch),
                taps,
                float(case["tap_step_degrees"]),
            )
            for branch in case["pst_branch_indices"]
        ),
    )
    return study, factors


def _render(record, benchmark_report: str) -> str:
    summary = record["summary"]
    failed = [name for name, passed in record["checks"].items() if not passed]
    return "\n".join((
        "# Case118 Typical HS4 Four-PST 13-Tap V4 Closure",
        "",
        f"Status: `{record['status']}`",
        f"Selected tap: `{summary['tap_vector']}`",
        f"Interval: `[{summary['lower_bound']}, {summary['upper_bound']}]`",
        f"Certified gap: `{summary['gap_percent']}%`",
        f"Zero-to-PST AC improvement: `{100.0 * summary['economic_improvement_fraction']}%`",
        f"Strict Luo: `{summary['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{summary['integrated_kocuk_luo_status']}`",
        f"Final spatial certificate: `{summary['branching_certificate_status']}`",
        f"Combined access: `{summary['distinct_taps_accessed']}/28561`",
        f"Failed gates: `{failed}`",
        "",
        "This is a locked designed benchmark. The earlier screened tap,",
        "objective, bound, cuts, and AC state were not loaded by M.",
        "",
        benchmark_report,
    ))


def main() -> int:
    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError("refusing to overwrite case118 economic closure output")
    registration, registration_sha = _load_registration()
    case = registration["case"]
    branches = tuple(int(value) for value in case["pst_branch_indices"])
    study, factors = _formal_study(registration)
    if study.tap_vector_count != 28_561:
        raise ValueError("case118 economic closure domain drifted")
    if study.tap_cost((0, 0, 0, 0)) != 0.0:
        raise ValueError("case118 economic closure requires zero tap cost")

    zero, precomputed_zero = _zero_incumbent(
        study,
        registration["zero_incumbent"],
    )
    variable_names = tuple(
        name
        for device in study.pst_devices
        for name in (
            f"cij_{device.branch_index}",
            f"sij_{device.branch_index}",
        )
    )
    method = registration["method"]
    benchmark = run_pglib_publication_benchmark(
        study,
        methods=("B0", "M"),
        scenario_load_multipliers=(1.0,),
        total_variation_radius=0.0,
        require_branching_certificate=True,
        max_spatial_nodes=int(method["max_spatial_nodes"]),
        perspective_core_weight=float(method["perspective_core_weight"]),
        perspective_anchor_interaction_order=int(
            method["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=int(
            method["fractional_reanchor_interaction_order"]
        ),
        fractional_reanchor_max_rounds=int(
            method["fractional_reanchor_max_rounds"]
        ),
        parametric_obbt_variable_names=variable_names,
        precomputed_zero_tap_ac=precomputed_zero,
        comparison_core_budget=int(method["comparison_core_budget"]),
        luo_max_wall_seconds=float(method["wall_seconds"]),
        luo_max_iterations=int(method["max_iterations"]),
        luo_relative_gap_tolerance=float(method["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(
            method["oracle_ac_time_limit_seconds"]
        ),
        scenario_worker_max_tasks_per_child=int(
            method["scenario_worker_max_tasks_per_child"]
        ),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(method["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(
            method["perspective_obbt_wall_fraction"]
        ),
        spatial_continuation_wall_fraction=float(
            method["spatial_continuation_wall_fraction"]
        ),
        branching_certificate_wall_fraction=float(
            method["branching_certificate_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            method["partition_reference_max_rounds"]
        ),
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            method["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=1_000_000.0,
        leaf_local_parametric_obbt_max_targets=0,
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
            "preregistration_sha256": registration_sha,
            "scenario_role": "DESIGNED_FORMAL_CASE_LOCKED_BEFORE_M",
            "uniform_load_scale": registration["formal_profile"][
                "uniform_load_scale"
            ],
            "active_transfer_tau": registration["formal_profile"]["tau"],
            "active_multiplier_minimum": min(factors),
            "active_multiplier_maximum": max(factors),
            "pst_placement": str(list(branches)),
            "screened_far_payload_loaded_by_m": "false",
            "screened_tap_objective_bound_cut_or_state_injected": "false",
            "truth_or_cartesian_tap_payload_injected": "false",
            "pobbt_target_scope": "pst_edge_cij_sij_only",
            "m_initial_ac_incumbent_role": "zero_tap_upper_only",
        },
    )
    rows = {row.method: row for row in benchmark.rows}
    baseline = rows["B0"]
    result = rows["M"]
    gate = registration["acceptance_gate"]
    economic_improvement = (
        (float(baseline.objective) - float(result.upper_bound))
        / abs(float(baseline.objective))
    )
    certified_gap_fraction = float(result.gap_percent) / 100.0
    nonzero_count = sum(tap != 0 for tap in result.tap_vector)
    cuts = result.cuts_by_family_dict
    checks = {
        "zero_incumbent_physical": (
            zero.status in {
                "OPTIMAL",
                "TIME_LIMIT_WITH_SOLUTION",
                "SUBOPTIMAL_WITH_SOLUTION",
            }
            and zero.tap_vector == (0, 0, 0, 0)
            and zero.max_power_balance_residual_mva
            <= float(gate["physical_tolerance"])
            and zero.max_limit_violation <= float(gate["physical_tolerance"])
        ),
        "finite_ordered_interval": (
            math.isfinite(result.lower_bound)
            and math.isfinite(result.upper_bound)
            and result.lower_bound <= result.upper_bound + 1e-6
        ),
        "gap_at_most_two_percent": (
            result.gap_percent <= float(gate["maximum_gap_percent"])
        ),
        "material_economic_improvement": (
            economic_improvement
            >= float(gate["minimum_economic_improvement_fraction"])
        ),
        "benefit_exceeds_certified_gap": (
            economic_improvement - certified_gap_fraction
            >= float(gate["minimum_benefit_minus_gap_fraction"])
        ),
        "far_nonzero_tap": (
            max(abs(tap) for tap in result.tap_vector)
            >= int(gate["minimum_far_tap_index"])
            and nonzero_count >= int(gate["minimum_nonzero_pst_count"])
        ),
        "strict_luo": result.strict_luo_status == "PASS",
        "integrated_kocuk_luo": (
            result.integrated_kocuk_luo_status == "PASS"
        ),
        "complete_leaf_dual_frontier": (
            result.dual_backed_leaves > 0
            and result.missing_dual_leaves == 0
            and not result.leaf_parametric_failures
        ),
        "final_spatial_certificate": (
            result.branching_certificate_status == "PASS"
            and result.branching_certificate_solved_nodes
            >= int(gate["minimum_branching_certificate_solved_nodes"])
        ),
        "selected_tap_original_ac_physical": (
            result.ac_balance_residual <= float(gate["physical_tolerance"])
            and result.max_limit_violation <= float(gate["physical_tolerance"])
        ),
        "factorized_nonenumeration": (
            result.selector_encoding == "factorized_per_pst_one_hot"
            and result.selector_binary_count == 52
            and result.cartesian_tap_vector_count == 28_561
            and not result.active_path_materialized_tap_vectors
            and not result.active_path_uses_exhaustive_truth
            and result.full_oracle_and_reference_tap_fraction
            <= float(gate["maximum_access_fraction"])
        ),
        "persistent_master": result.master_model_build_count <= 1,
        "worker_failures_zero": (
            result.scenario_parallel_worker_failure_count == 0
        ),
        "zero_direct_tap_cost": result.tap_cost == 0.0,
        "solver_backed_cut_chain": (
            cuts.get("cglp", 0) > 0
            and cuts.get("parametric_obbt", 0) > 0
            and cuts.get("partition_fractional_reanchor_master", 0) > 0
        ),
    }
    passed = all(checks.values())
    summary = {
        "tap_vector": list(result.tap_vector),
        "tap_degrees": [2.5 * tap for tap in result.tap_vector],
        "zero_objective": float(baseline.objective),
        "lower_bound": float(result.lower_bound),
        "upper_bound": float(result.upper_bound),
        "gap_percent": float(result.gap_percent),
        "economic_improvement_fraction": economic_improvement,
        "benefit_minus_gap_fraction": (
            economic_improvement - certified_gap_fraction
        ),
        "strict_luo_status": result.strict_luo_status,
        "integrated_kocuk_luo_status": result.integrated_kocuk_luo_status,
        "branching_certificate_status": result.branching_certificate_status,
        "branching_certificate_solved_nodes": (
            result.branching_certificate_solved_nodes
        ),
        "dual_backed_leaves": result.dual_backed_leaves,
        "missing_dual_leaves": result.missing_dual_leaves,
        "distinct_taps_accessed": (
            result.full_oracle_and_reference_distinct_taps
        ),
        "access_fraction": result.full_oracle_and_reference_tap_fraction,
        "master_iterations": result.master_iterations,
        "scenario_oracle_calls": result.scenario_oracle_calls,
        "master_model_build_count": result.master_model_build_count,
        "termination_reason": result.termination_reason,
        "wall_seconds": result.wall_seconds,
        "pareto_cut_count_diagnostic_only": cuts.get(
            "partition_pareto_master", 0
        ),
        "partition_reference_failure_count_diagnostic_only": cuts.get(
            "partition_reference_failure", 0
        ),
        "cuts_by_family": cuts,
    }
    record = {
        "schema_version": "case118_typical_pst4_13tap_hs4_v4_closure_v2",
        "status": (
            "PASS_CASE118_TYPICAL_HS4_V4_CLOSURE"
            if passed else "PARTIAL_NOT_COMPLETE"
        ),
        "claim_scope": (
            "DESIGNED_FORMAL_CASE_SOLVER_BACKED_CLOSURE"
            if passed else "PARTIAL_DESIGNED_FORMAL_CASE"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": case,
        "zero_incumbent": asdict(zero),
        "benchmark": benchmark.to_record(),
        "checks": checks,
        "summary": summary,
        "information_firewall": registration["information_firewall"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    REPORT.write_text(
        _render(record, render_pglib_publication_benchmark_report(benchmark)),
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "report": str(REPORT.relative_to(ROOT)),
        "status": record["status"],
        "summary": summary,
        "failed_checks": [
            name for name, value in checks.items() if not value
        ],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
