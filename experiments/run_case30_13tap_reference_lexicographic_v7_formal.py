#!/usr/bin/env python3
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import threading
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _build_study,
    _solve_ac_task,
)
from experiments.run_case30_13tap_single_recipient_formal_backup import (
    _atomic_write,
    _checkpoint_from_luo_locals,
    _find_luo_frame,
    _json_safe,
    _sha256,
)
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/"
    "case30_13tap_reference_lexicographic_v7_formal_preregistration.json"
)
RELEASE_GATE = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_formal_release_gate.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_formal_v1.json"
)
CHECKPOINT = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_formal_v1.checkpoint.json"
)
TRAJECTORY = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_formal_v1.trajectory.csv"
)
PAIR = (0, 5)


def _load_registration() -> tuple[dict, str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_FORMAL_EXECUTION":
        raise ValueError("V7 FORMAL protocol is not frozen")
    registration_sha = hashlib.sha256(raw).hexdigest()
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("V7 FORMAL runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"V7 FORMAL input drifted: {item['path']}")

    release_raw = RELEASE_GATE.read_bytes()
    release = json.loads(release_raw.decode("utf-8"))
    release_sha = hashlib.sha256(release_raw).hexdigest()
    expected_release = registration["information_firewall"][
        "boolean_release_gate"
    ]
    if release_sha != expected_release["sha256"]:
        raise ValueError("V7 FORMAL Boolean release gate drifted")
    if release["status"] != "FORMAL_PROTOCOL_FREEZE_AUTHORIZED":
        raise ValueError("V7 FORMAL Boolean release gate is not PASS")
    if not release["authority"]["formal_protocol_freeze_authorized"]:
        raise ValueError("V7 FORMAL protocol freeze was not authorized")
    if release["authority"]["unfrozen_formal_run_authorized"]:
        raise ValueError("V7 Boolean gate authority is malformed")
    if release["information_firewall"][
        "gate_contains_regression_taps_bounds_cuts_or_state"
    ]:
        raise ValueError("V7 Boolean gate leaks regression optimizer state")

    return registration, registration_sha


def _formal_scenario_set(physical, registration):
    config = registration["formal_source"]
    factors = tuple(
        float(value) for value in config["bus_load_multipliers"]
    )
    study = _build_study(physical.study.network, PAIR)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role=config["optimizer_role_encoding"],
        scenario_names=(config["scenario_name"],),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name=config["generator_name"],
        generator_configuration={
            "recipient_bus_id": int(config["recipient_bus_id"]),
            "formal_total_load_share": float(
                config["formal_total_load_share"]
            ),
            "formal_shift_mw": float(config["formal_shift_mw"]),
            "selection_scope": config["selection_scope"],
        },
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != config["factor_sha256"]:
        raise ValueError("V7 FORMAL factor drifted")
    if scenario_set.fingerprint != config[
        "optimizer_scenario_set_fingerprint"
    ]:
        raise ValueError("V7 FORMAL optimizer scenario set drifted")
    return study, scenario_set, factors


def _checkpoint_from_frame() -> dict:
    frame = _find_luo_frame()
    if frame is None:
        return {
            "schema_version": "case30_v7_formal_checkpoint_v1",
            "status": "WAITING_FOR_LUO_FRAME",
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        }
    local_state = dict(frame.f_locals)
    record = _checkpoint_from_luo_locals(local_state)
    record["schema_version"] = "case30_v7_formal_checkpoint_v1"
    oracles = tuple(local_state.get("oracles", ()))
    reference_taps = tuple(
        local_state.get("partition_reference_taps", ())
    )
    record.update({
        "partition_reference_round_count": len(reference_taps),
        "partition_reference_failure_reasons": list(
            local_state.get("partition_reference_failure_reasons", ())
        ),
        "partition_reference_selection_failure_reasons": list(
            local_state.get(
                "partition_reference_selection_failure_reasons",
                (),
            )
        ),
        "partition_reference_selection_fallback_reasons": list(
            local_state.get(
                "partition_reference_selection_fallback_reasons",
                (),
            )
        ),
        "partition_reference_selection_recovery_failure_count": int(
            local_state.get(
                "partition_reference_selection_recovery_failures",
                0,
            )
        ),
        "missing_dual_row_count": sum(
            int(getattr(oracle, "missing_dual_row_count", 0))
            for oracle in oracles
        ),
        "raw_dual_row_count": sum(
            int(getattr(oracle, "raw_dual_row_count", 0))
            for oracle in oracles
        ),
    })
    return record


def _monitor(stop_event: threading.Event, interval_seconds: float) -> None:
    while not stop_event.is_set():
        _atomic_write(CHECKPOINT, _checkpoint_from_frame())
        stop_event.wait(interval_seconds)


def _run_m(study, scenario_set, registration):
    config = registration["m_configuration"]
    return solve_matpower_luo_decomposition(
        study,
        method="M",
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        max_iterations=None,
        max_wall_seconds=float(config["wall_seconds"]),
        oracle_ac_time_limit_seconds=float(
            config["oracle_ac_time_limit_seconds"]
        ),
        scenario_parallel_workers=1,
        scenario_parallel_backend="sequential",
        ac_solver_threads_per_worker=int(config["core_budget"]),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(config["core_budget"]),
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
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=1e6,
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        perspective_anchor_interaction_order=1,
        fractional_reanchor_interaction_order=1,
        require_branching_certificate=True,
        initial_tap_vector=(0, 0),
    )


def _result_summary(result) -> dict:
    return {
        "status": result.status,
        "method": result.method,
        "strict_luo_status": result.strict_luo_status,
        "integrated_kocuk_luo_status": (
            result.integrated_kocuk_luo_status
        ),
        "termination_reason": result.termination_reason,
        "best_tap_vector": result.best_tap_vector,
        "tap_cost_total": result.tap_cost_total,
        "lower_bound": result.lower_bound,
        "upper_bound": result.upper_bound,
        "absolute_gap": result.absolute_gap,
        "relative_gap": result.relative_gap,
        "master_iteration_count": result.master_iteration_count,
        "iterations": [asdict(item) for item in result.iterations],
        "final_master_status": result.final_master.status,
        "final_master_max_cut_violation": (
            result.final_master.max_cut_violation
        ),
        "branching_certificate_status": (
            result.branching_certificate_status
        ),
        "branching_certificate_solved_nodes": (
            result.branching_certificate_solved_nodes
        ),
        "certificate_runtime_seconds": result.certificate_runtime_seconds,
        "main_loop_spatial_nodes": result.main_loop_spatial_nodes,
        "certificate_spatial_nodes": result.certificate_spatial_nodes,
        "spatial_node_count": result.spatial_node_count,
        "root_only_oracle_count": result.root_only_oracle_count,
        "branching_oracle_count": result.branching_oracle_count,
        "obbt_problem_count": result.obbt_problem_count,
        "obbt_solver_failure_count": result.obbt_solver_failure_count,
        "perspective_obbt_workers_requested": (
            result.perspective_obbt_workers_requested
        ),
        "perspective_obbt_workers_effective": (
            result.perspective_obbt_workers_effective
        ),
        "perspective_obbt_solver_failure_count": (
            result.perspective_obbt_solver_failure_count
        ),
        "perspective_obbt_time_limit_count": (
            result.perspective_obbt_time_limit_count
        ),
        "scenario_parallel_worker_failure_count": (
            result.scenario_parallel_worker_failure_count
        ),
        "frontier_leaf_count": result.frontier_leaf_count,
        "dual_backed_leaf_count": result.dual_backed_leaf_count,
        "certified_infeasible_leaf_count": (
            result.certified_infeasible_leaf_count
        ),
        "missing_dual_leaf_count": result.missing_dual_leaf_count,
        "cut_backing_missing_dual_leaf_count": (
            result.cut_backing_missing_dual_leaf_count
        ),
        "raw_dual_row_count": result.raw_dual_row_count,
        "missing_dual_row_count": result.missing_dual_row_count,
        "max_cglp_certificate_residual": (
            result.max_cglp_certificate_residual
        ),
        "partition_reference_round_count": (
            result.partition_reference_round_count
        ),
        "partition_reference_master_cut_count": (
            result.partition_reference_master_cut_count
        ),
        "partition_baseline_master_cut_count": (
            result.partition_baseline_master_cut_count
        ),
        "partition_pareto_master_cut_count": (
            result.partition_pareto_master_cut_count
        ),
        "partition_fractional_reanchor_master_cut_count": (
            result.partition_fractional_reanchor_master_cut_count
        ),
        "partition_reference_failure_count": (
            result.partition_reference_failure_count
        ),
        "partition_reference_selection_failure_count": (
            result.partition_reference_selection_failure_count
        ),
        "partition_reference_selection_fallback_count": (
            result.partition_reference_selection_fallback_count
        ),
        "partition_reference_selection_recovery_attempted_count": (
            result.partition_reference_selection_recovery_attempted_count
        ),
        "partition_reference_selection_recovered_count": (
            result.partition_reference_selection_recovered_count
        ),
        "partition_reference_selection_recovery_failure_count": (
            result.partition_reference_selection_recovery_failure_count
        ),
        "partition_reference_failure_reasons": (
            result.partition_reference_failure_reasons
        ),
        "partition_reference_selection_failure_reasons": (
            result.partition_reference_selection_failure_reasons
        ),
        "partition_reference_selection_fallback_reasons": (
            result.partition_reference_selection_fallback_reasons
        ),
        "partition_reference_tap_vectors": (
            result.partition_reference_tap_vectors
        ),
        "leaf_parametric_solver_failure_count": (
            result.leaf_parametric_solver_failure_count
        ),
        "leaf_parametric_certificate_failure_count": (
            result.leaf_parametric_certificate_failure_count
        ),
        "leaf_parametric_time_limit_count": (
            result.leaf_parametric_time_limit_count
        ),
        "leaf_parametric_max_dual_objective_gap": (
            result.leaf_parametric_max_dual_objective_gap
        ),
        "leaf_parametric_max_dual_relative_gap": (
            result.leaf_parametric_max_dual_relative_gap
        ),
        "evaluated_tap_vectors": result.evaluated_tap_vectors,
        "full_oracle_and_reference_distinct_tap_count": (
            result.full_oracle_and_reference_distinct_tap_count
        ),
        "full_oracle_and_reference_tap_fraction": (
            result.full_oracle_and_reference_tap_fraction
        ),
        "master_model_build_count": result.master_model_build_count,
        "master_logical_solve_count": result.master_logical_solve_count,
        "master_reoptimization_count": result.master_reoptimization_count,
        "selector_encoding": result.selector_encoding,
        "selector_binary_count": result.selector_binary_count,
        "cartesian_tap_vector_count": result.cartesian_tap_vector_count,
        "active_path_materialized_tap_vectors": (
            result.active_path_materialized_tap_vectors
        ),
        "active_path_uses_exhaustive_truth": (
            result.active_path_uses_exhaustive_truth
        ),
        "wall_seconds": result.wall_seconds,
    }


def _write_trajectory(result) -> None:
    TRAJECTORY.parent.mkdir(parents=True, exist_ok=True)
    with TRAJECTORY.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=(
                "iteration",
                "selected_tap_vector",
                "master_lower_bound",
                "incumbent_upper_bound",
                "relative_gap",
                "scenario_lower_bounds",
                "scenario_upper_bounds",
                "generated_cut_source",
                "scenario_oracle_batch_wall_seconds",
                "scenario_oracle_work_seconds",
            ),
        )
        writer.writeheader()
        for item in result.iterations:
            writer.writerow({
                "iteration": item.iteration,
                "selected_tap_vector": json.dumps(
                    list(item.selected_tap_vector)
                ),
                "master_lower_bound": item.master_lower_bound,
                "incumbent_upper_bound": item.incumbent_upper_bound,
                "relative_gap": item.relative_gap,
                "scenario_lower_bounds": json.dumps(
                    list(item.scenario_lower_bounds)
                ),
                "scenario_upper_bounds": json.dumps(
                    list(item.scenario_upper_bounds)
                ),
                "generated_cut_source": item.generated_cut_source,
                "scenario_oracle_batch_wall_seconds": (
                    item.scenario_oracle_batch_wall_seconds
                ),
                "scenario_oracle_work_seconds": (
                    item.scenario_oracle_work_seconds
                ),
            })


def _ac_audit(factors, tap, registration, label):
    config = registration["post_m_ac_audit"]
    return _solve_ac_task((
        label,
        factors,
        PAIR,
        tuple(tap),
        float(config["time_limit_seconds"]),
        float(config["relative_gap_tolerance"]),
        None,
    ))


def _scientific_gate(summary, zero_ac, selected_ac, registration):
    acceptance = registration["scientific_acceptance"]
    tolerance = float(
        registration["post_m_ac_audit"]["physical_tolerance"]
    )
    relative_gap_limit = float(
        registration["m_configuration"]["relative_gap_tolerance"]
    )
    ac_gap_limit = float(
        registration["post_m_ac_audit"]["relative_gap_tolerance"]
    ) * 1.01
    lower = summary["lower_bound"]
    upper = summary["upper_bound"]
    interval_valid = (
        isinstance(lower, (int, float))
        and isinstance(upper, (int, float))
        and math.isfinite(float(lower))
        and math.isfinite(float(upper))
        and float(lower) <= float(upper) + 1e-7
    )
    tap = summary["best_tap_vector"]
    far_tap = (
        tap is not None
        and max(abs(int(value)) for value in tap)
        >= int(acceptance["far_tap_minimum_index"])
    )
    improvement = None
    if (
        zero_ac["physical_status"] == "PASS"
        and selected_ac["physical_status"] == "PASS"
        and zero_ac["objective"] is not None
        and selected_ac["objective"] is not None
    ):
        improvement = (
            float(zero_ac["objective"])
            - float(selected_ac["objective"])
        ) / max(abs(float(zero_ac["objective"])), 1.0)
    gap = (
        float(summary["relative_gap"])
        if isinstance(summary["relative_gap"], (int, float))
        and math.isfinite(float(summary["relative_gap"]))
        else math.inf
    )
    benefit_to_gap_ratio = (
        None
        if improvement is None or gap <= 0.0
        else improvement / gap
    )
    gates = {
        "method_status_pass": summary["status"] == "PASS",
        "strict_luo_pass": summary["strict_luo_status"] == "PASS",
        "integrated_kocuk_luo_pass": (
            summary["integrated_kocuk_luo_status"] == "PASS"
        ),
        "final_spatial_certificate_pass": (
            summary["branching_certificate_status"] == "PASS"
            and summary["branching_certificate_solved_nodes"] > 0
        ),
        "valid_ordered_interval": interval_valid,
        "relative_gap_at_most_one_percent": (
            gap <= relative_gap_limit + 1e-8
        ),
        "far_tap_at_least_four_indices": far_tap,
        "six_reference_rounds": (
            summary["partition_reference_round_count"] == 6
        ),
        "zero_reference_construction_failures": (
            summary["partition_reference_failure_count"] == 0
        ),
        "zero_reference_selection_failures": (
            summary["partition_reference_selection_failure_count"] == 0
        ),
        "zero_reference_fallbacks": (
            summary["partition_reference_selection_fallback_count"] == 0
        ),
        "zero_reference_recovery_attempts": (
            summary[
                "partition_reference_selection_recovery_attempted_count"
            ] == 0
        ),
        "zero_reference_recovery_failures": (
            summary[
                "partition_reference_selection_recovery_failure_count"
            ] == 0
        ),
        "missing_dual_leaves_zero": (
            summary["missing_dual_leaf_count"] == 0
            and summary["cut_backing_missing_dual_leaf_count"] == 0
        ),
        "missing_dual_rows_zero": (
            summary["missing_dual_row_count"] == 0
        ),
        "cglp_certificate_residual_pass": (
            summary["max_cglp_certificate_residual"] <= 1e-7
        ),
        "final_master_cut_residual_pass": (
            summary["final_master_status"] == "optimal"
            and summary["final_master_max_cut_violation"] <= 1e-7
        ),
        "leaf_parametric_zero_defects": (
            summary["leaf_parametric_solver_failure_count"] == 0
            and summary["leaf_parametric_certificate_failure_count"] == 0
            and summary["leaf_parametric_time_limit_count"] == 0
        ),
        "positive_fractional_transfer_rows": (
            summary["partition_fractional_reanchor_master_cut_count"] > 0
        ),
        "scenario_workers_clean": (
            summary["scenario_parallel_worker_failure_count"] == 0
        ),
        "perspective_obbt_workers_match_budget": (
            summary["perspective_obbt_workers_effective"]
            == int(registration["m_configuration"]["core_budget"])
        ),
        "single_persistent_master": (
            summary["master_model_build_count"] == 1
        ),
        "combined_access_at_most_half": (
            summary["full_oracle_and_reference_tap_fraction"]
            <= float(acceptance["maximum_combined_access_fraction"])
        ),
        "nonenumeration_pass": (
            not summary["active_path_materialized_tap_vectors"]
            and not summary["active_path_uses_exhaustive_truth"]
        ),
        "zero_tap_original_ac_pass": (
            zero_ac["physical_status"] == "PASS"
            and zero_ac["relative_gap"] is not None
            and float(zero_ac["relative_gap"]) <= ac_gap_limit
            and zero_ac["max_power_balance_residual_mva"] is not None
            and float(zero_ac["max_power_balance_residual_mva"])
            <= tolerance
            and zero_ac["max_limit_violation"] is not None
            and float(zero_ac["max_limit_violation"]) <= tolerance
        ),
        "selected_tap_original_ac_pass": (
            selected_ac["physical_status"] == "PASS"
            and selected_ac["relative_gap"] is not None
            and float(selected_ac["relative_gap"]) <= ac_gap_limit
            and selected_ac["max_power_balance_residual_mva"] is not None
            and float(selected_ac["max_power_balance_residual_mva"])
            <= tolerance
            and selected_ac["max_limit_violation"] is not None
            and float(selected_ac["max_limit_violation"]) <= tolerance
        ),
        "original_ac_improvement_at_least_five_percent": (
            improvement is not None
            and improvement
            >= float(acceptance["minimum_relative_improvement"])
        ),
        "benefit_at_least_five_times_certified_gap": (
            improvement is not None
            and improvement
            >= float(acceptance["minimum_benefit_to_gap_ratio"]) * gap
        ),
        "zero_direct_tap_cost": summary["tap_cost_total"] == 0.0,
    }
    return {
        "status": (
            "PASS" if all(gates.values()) else "PARTIAL_NO_GO"
        ),
        "gates": gates,
        "zero_to_selected_original_ac_improvement": improvement,
        "benefit_to_certified_gap_ratio": benefit_to_gap_ratio,
    }


def _render(record: dict) -> str:
    summary = record.get("m_result")
    if summary is None:
        return "\n".join((
            "# Case30 V7 FORMAL",
            "",
            f"Status: `{record['status']}`",
            "",
            "No complete M result was returned; this is not closure.",
            "",
        ))
    return "\n".join((
        "# Case30 V7 FORMAL",
        "",
        f"Status: `{record['status']}`",
        f"Tap: `{summary['best_tap_vector']}`",
        (
            "LB/UB: "
            f"`[{summary['lower_bound']}, {summary['upper_bound']}]`"
        ),
        f"Gap: `{100.0 * summary['relative_gap']}%`",
        f"Strict Luo: `{summary['strict_luo_status']}`",
        (
            "Integrated Kocuk-Luo: "
            f"`{summary['integrated_kocuk_luo_status']}`"
        ),
        (
            "Final spatial certificate: "
            f"`{summary['branching_certificate_status']}`"
        ),
        (
            "Scientific gate: "
            f"`{record['scientific_gate']['status']}`"
        ),
        "",
        "Only every registered gate passing permits a FORMAL closure claim.",
        "",
    ))


def _write_final_output(record: dict) -> None:
    _atomic_write(OUTPUT, record)
    OUTPUT.with_suffix(".md").write_text(
        _render(record),
        encoding="utf-8",
    )


def _last_checkpoint_or_waiting() -> dict:
    if CHECKPOINT.exists():
        try:
            return json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return {
        "schema_version": "case30_v7_formal_checkpoint_v1",
        "status": "NO_COMPLETED_CHECKPOINT_AVAILABLE",
    }


def main() -> int:
    if OUTPUT.exists() or TRAJECTORY.exists():
        raise FileExistsError("refusing to overwrite V7 FORMAL artifacts")
    registration, registration_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    study, scenario_set, factors = _formal_scenario_set(
        physical,
        registration,
    )
    if scenario_set.fingerprint != registration["formal_source"][
        "optimizer_scenario_set_fingerprint"
    ]:
        raise ValueError("V7 FORMAL optimizer scenario fingerprint drifted")

    started = time.perf_counter()
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor,
        args=(
            stop_event,
            float(registration["checkpoint"]["interval_seconds"]),
        ),
        daemon=True,
        name="case30-v7-formal-checkpoint-monitor",
    )
    monitor.start()
    try:
        result = _run_m(study, scenario_set, registration)
    except KeyboardInterrupt:
        stop_event.set()
        monitor.join(timeout=5.0)
        terminal = _last_checkpoint_or_waiting()
        terminal.update({
            "status": "FORMAL_INTERRUPTED_PARTIAL_NO_GO",
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": time.perf_counter() - started,
        })
        _atomic_write(CHECKPOINT, terminal)
        record = {
            "schema_version": (
                "case30_13tap_reference_lexicographic_v7_formal_v1"
            ),
            "status": "FORMAL_INTERRUPTED_PARTIAL_NO_GO",
            "claim_scope": "FIREWALLED_FORMAL_TEST",
            "preregistration_sha256": registration_sha,
            "m_result": None,
            "scientific_gate": {
                "status": "PARTIAL_NO_GO",
                "gates": {},
            },
            "checkpoint": {
                "path": str(CHECKPOINT.relative_to(ROOT)),
                "sha256": _sha256(CHECKPOINT),
            },
            "information_firewall": registration["information_firewall"],
            "wall_seconds": time.perf_counter() - started,
            "case_closed": False,
            "project_complete": False,
        }
        _write_final_output(record)
        return 130
    except BaseException as exc:
        stop_event.set()
        monitor.join(timeout=5.0)
        _atomic_write(CHECKPOINT, {
            "schema_version": "case30_v7_formal_checkpoint_v1",
            "status": "PROCESS_EXITED_BEFORE_M_RESULT",
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            "error_type": type(exc).__name__,
            "error": str(exc),
            "elapsed_seconds": time.perf_counter() - started,
        })
        raise
    stop_event.set()
    monitor.join(timeout=5.0)

    summary = _result_summary(result)
    _write_trajectory(result)
    _atomic_write(CHECKPOINT, {
        "schema_version": "case30_v7_formal_checkpoint_v1",
        "status": "M_RETURNED_ZERO_AC_AUDIT_PENDING",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.perf_counter() - started,
        "m_result": summary,
        "trajectory_sha256": _sha256(TRAJECTORY),
    })
    zero_ac = _ac_audit(
        factors,
        (0, 0),
        registration,
        "v7_formal_zero",
    )
    _atomic_write(CHECKPOINT, {
        "schema_version": "case30_v7_formal_checkpoint_v1",
        "status": "M_RETURNED_SELECTED_AC_AUDIT_PENDING",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.perf_counter() - started,
        "m_result": summary,
        "zero_tap_original_ac": zero_ac,
        "trajectory_sha256": _sha256(TRAJECTORY),
    })
    if summary["best_tap_vector"] is None:
        selected_ac = {
            "label": "v7_formal_selected",
            "tap_vector": None,
            "solver_status": "NOT_RUN_NO_INCUMBENT",
            "physical_status": "PARTIAL",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
        }
    else:
        selected_ac = _ac_audit(
            factors,
            summary["best_tap_vector"],
            registration,
            "v7_formal_selected",
        )
    scientific_gate = _scientific_gate(
        summary,
        zero_ac,
        selected_ac,
        registration,
    )
    passed = scientific_gate["status"] == "PASS"
    final_checkpoint = {
        "schema_version": "case30_v7_formal_checkpoint_v1",
        "status": "FORMAL_PASS" if passed else "FORMAL_PARTIAL_NO_GO",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.perf_counter() - started,
        "m_result": summary,
        "original_ac": {
            "zero_tap": zero_ac,
            "selected_tap": selected_ac,
        },
        "scientific_gate": scientific_gate,
        "trajectory_sha256": _sha256(TRAJECTORY),
    }
    _atomic_write(CHECKPOINT, final_checkpoint)
    record = {
        "schema_version": (
            "case30_13tap_reference_lexicographic_v7_formal_v1"
        ),
        "status": (
            "FORMAL_M_CLOSURE_PASS"
            if passed else "PARTIAL_FORMAL_M_NO_GO"
        ),
        "claim_scope": "FIREWALLED_FORMAL_TEST",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "formal_source_provenance": (
            registration["formal_source_provenance"]
        ),
        "boolean_release_gate": {
            "path": str(RELEASE_GATE.relative_to(ROOT)),
            "sha256": _sha256(RELEASE_GATE),
        },
        "formal_factor": registration["formal_source"],
        "optimizer_scenario_set_fingerprint": scenario_set.fingerprint,
        "m_result": summary,
        "post_m_original_ac_audit": {
            "zero_tap": zero_ac,
            "selected_tap": selected_ac,
        },
        "scientific_gate": scientific_gate,
        "trajectory": {
            "path": str(TRAJECTORY.relative_to(ROOT)),
            "sha256": _sha256(TRAJECTORY),
        },
        "checkpoint": {
            "path": str(CHECKPOINT.relative_to(ROOT)),
            "sha256": _sha256(CHECKPOINT),
            "scope": "read-only progress snapshot; not resumable solver state",
        },
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
        "case_closed": passed,
        "project_complete": False,
    }
    _write_final_output(record)
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "checkpoint": str(CHECKPOINT.relative_to(ROOT)),
        "trajectory": str(TRAJECTORY.relative_to(ROOT)),
        "status": record["status"],
        "tap_vector": summary["best_tap_vector"],
        "gap_percent": 100.0 * summary["relative_gap"],
        "strict_luo_status": summary["strict_luo_status"],
        "integrated_kocuk_luo_status": (
            summary["integrated_kocuk_luo_status"]
        ),
        "branching_certificate_status": (
            summary["branching_certificate_status"]
        ),
        "missing_dual_leaf_count": summary["missing_dual_leaf_count"],
        "missing_dual_row_count": summary["missing_dual_row_count"],
        "combined_access_fraction": (
            summary["full_oracle_and_reference_tap_fraction"]
        ),
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
