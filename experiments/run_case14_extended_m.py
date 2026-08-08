#!/usr/bin/env python3
from __future__ import annotations

import json
import math
from dataclasses import asdict

from pst_decomp.case14_congestion_protocol import build_case14_study
from pst_decomp.case14_extended_comparison import (
    PREREGISTRATION,
    ROOT,
    environment_record,
    json_safe,
    load_extended_study,
    sha256,
    utc_now,
)
from pst_decomp.literature_comparison import (
    ac_result_prediction_record,
    cycle_metrics,
    independent_ac_comparison,
)
from pst_decomp.matpower_acopf import MatpowerACOPFSolveOptions, solve_fixed_tap_acopf
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)


OUTPUT = ROOT / "results/experiments/case14_extended_m_v1.json"


def main() -> int:
    report = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or report.exists():
        raise FileExistsError("refusing to overwrite the extended M experiment")
    registration, scenario_study, scenario_set = load_extended_study()
    config = registration["extended_proposed_m"]
    base_study = build_case14_study(tuple(registration["pst"]["branch_indices"]))
    benchmark = run_pglib_publication_benchmark(
        base_study,
        methods=("M",),
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        require_branching_certificate=True,
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["core_budget"]),
        luo_max_wall_seconds=float(config["luo_max_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(config["oracle_ac_time_limit_seconds"]),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(config["core_budget"]),
        perspective_obbt_wall_fraction=float(config["perspective_obbt_wall_fraction"]),
        perspective_anchor_interaction_order=1,
        fractional_reanchor_interaction_order=1,
        spatial_continuation_wall_fraction=float(
            config["spatial_continuation_wall_fraction"]
        ),
        branching_certificate_wall_fraction=float(
            config["branching_certificate_wall_fraction"]
        ),
        partition_reference_max_rounds=int(config["partition_reference_max_rounds"]),
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(config["leaf_parametric_wall_fraction"]),
        leaf_artificial_penalty=1e6,
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "extended_comparison_preregistration_sha256": sha256(PREREGISTRATION),
            "fresh_run_without_prior_m_incumbent_or_state": "true",
            "oa_or_miqcp_tap_objective_bound_state_cut_dual_opened_by_m": "false",
            "cartesian_truth_opened_by_m": "false",
        },
    )
    row, = benchmark.rows
    reproduction = solve_fixed_tap_acopf(
        scenario_study,
        row.tap_vector,
        time_limit_seconds=float(config["selected_ac_time_limit_seconds"]),
        relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(threads=int(config["core_budget"])),
    )
    independent = solve_fixed_tap_acopf(
        scenario_study,
        row.tap_vector,
        time_limit_seconds=float(config["selected_ac_time_limit_seconds"]),
        relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(config["core_budget"]),
        ),
    )
    comparison = None
    if reproduction.vm and independent.vm:
        predicted_vm, predicted_flows = ac_result_prediction_record(
            scenario_study,
            reproduction,
        )
        comparison = independent_ac_comparison(
            scenario_study,
            predicted_vm,
            predicted_flows,
            independent,
        )
    checks = {
        "fresh_run": True,
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": row.integrated_kocuk_luo_status == "PASS",
        "branching_certificate": row.branching_certificate_status == "PASS",
        "selected_tap_original_ac": (
            independent.status in {
                "OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"
            }
            and bool(independent.vm)
            and independent.max_power_balance_residual_mva <= 1e-6
            and independent.max_limit_violation <= 1e-6
        ),
        "factorized_nonenumeration": (
            row.selector_binary_count == 52
            and row.cartesian_tap_vector_count == 28561
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
        ),
        "two_percent_global_interval": row.gap_percent <= 2.0 + 1e-9,
    }
    record = {
        "schema_version": "case14_extended_m_v1",
        "status": "PASS" if all(checks.values()) else "PARTIAL",
        "finished_at_utc": utc_now(),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": sha256(PREREGISTRATION),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "configuration": config,
        "information_firewall": registration["information_firewall"][
            "proposed_m_forbidden_inputs"
        ],
        "environment": environment_record(),
        "benchmark": benchmark.to_record(),
        "result": {
            **row.to_record(),
            "fresh_reproduction_ac": asdict(reproduction),
            "fresh_independent_ac": asdict(independent),
            "independent_ac_comparison": comparison,
            "cycle_metrics": _ac_cycle_metrics(scenario_study, reproduction),
        },
        "checks": checks,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(json_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = sha256(OUTPUT)
    report.write_text(
        _render(record, digest, render_pglib_publication_benchmark_report(benchmark)),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": record["status"],
        "tap_vector": list(row.tap_vector),
        "objective": row.objective,
        "lower_bound": row.lower_bound,
        "gap_percent": row.gap_percent,
        "runtime_seconds": row.wall_seconds,
        "termination_reason": row.termination_reason,
        "checks": checks,
        "output": str(OUTPUT.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if checks["selected_tap_original_ac"] else 2


def _ac_cycle_metrics(study, result):
    if not result.vm:
        return None
    positions = {bus.bus_id: index for index, bus in enumerate(study.network.buses)}
    theta = tuple(math.radians(value) for value in result.va_deg)
    c_values = []
    s_values = []
    for branch in study.network.branches:
        left = positions[branch.from_bus]
        right = positions[branch.to_bus]
        product = result.vm[left] * result.vm[right]
        delta = theta[left] - theta[right]
        c_values.append(product * math.cos(delta))
        s_values.append(product * math.sin(delta))
    return cycle_metrics(study, c_values, s_values, theta)


def _render(record, digest, benchmark_report):
    row = record["result"]
    return "\n".join((
        "# Case14 Extended Strict Kocuk-Luo M",
        "",
        f"Status: **{record['status']}**",
        f"Tap: `{tuple(row['tap_vector'])}`",
        f"Objective: `{row['objective']}`",
        f"Lower bound: `{row['lower_bound']}`",
        f"Gap: `{row['gap_percent']}%`",
        f"Runtime: `{row['wall_seconds']} s`",
        f"Termination: `{row['termination_reason']}`",
        "",
        f"JSON SHA-256: `{digest}`",
        "",
        benchmark_report,
    ))


if __name__ == "__main__":
    raise SystemExit(main())
