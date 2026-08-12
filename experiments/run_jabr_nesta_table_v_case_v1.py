#!/usr/bin/env python3
"""Run one preregistered Jabr Table-V-scope MISOCP comparison case."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import itertools
import json
import math
import platform
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict
from pathlib import Path

from pst_decomp.jabr_joint_root import (
    solve_jabr_joint_misocp,
    solve_jabr_joint_root,
    solve_jabr_joint_root_cycle_sdp_loop,
)
from pst_decomp.jabr_public_case import (
    JABR_ACTIVE_FLOW_VARIANT,
    apply_jabr_configuration,
    audit_oa_state_against_original_ac,
    audit_relaxation_state_against_original_ac,
    build_jabr_selector_study,
    build_zero_pst_study,
    configuration_from_oa_record,
    configuration_from_selector_tap,
    configuration_record,
    load_jabr_inputs,
    solve_jabr_configuration_original_ac,
)
from pst_decomp.matpower_bounds import build_matpower_root_bounds
from pst_decomp.matpower_kocuk import solve_matpower_kocuk_node
from pst_decomp.matpower_kocuk import solve_matpower_kocuk_root_cut_loop


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_misocp_matrix_v1_preregistration.json"
)
CONTROLS = ROOT / "data/jabr/2024/table_v_discrete_controls.json"
JABR_MANIFEST = ROOT / "data/jabr/2024/manifest.json"
JABR_RUNNER = ROOT / "third_party/jabr_oa_reference/run_json.py"
SYSTEM_PYTHON = Path(
    "/Library/Frameworks/Python.framework/Versions/3.12/bin/python3"
)
AC_SOLVED = {
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
    "BOUND_TARGET_REACHED_WITH_SOLUTION",
}


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case-key", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--preregistration",
        default=str(PREREGISTRATION),
    )
    parser.add_argument("--method-m-only", action="store_true")
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration(path: Path) -> tuple[dict, dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if "extends" not in raw:
        return raw, {
            "path": str(path.relative_to(ROOT)),
            "sha256": _sha256(path),
            "base": None,
        }
    extension = raw["extends"]
    base_path = ROOT / extension["path"]
    if _sha256(base_path) != extension["sha256"]:
        raise ValueError("extended preregistration base drifted")
    merged = json.loads(base_path.read_text(encoding="utf-8"))
    def deep_merge(target: dict, updates: dict) -> None:
        for key, value in updates.items():
            if isinstance(value, dict) and isinstance(target.get(key), dict):
                deep_merge(target[key], value)
            else:
                target[key] = value

    deep_merge(merged, raw["overrides"])
    return merged, {
        "path": str(path.relative_to(ROOT)),
        "sha256": _sha256(path),
        "base": {
            "path": extension["path"],
            "sha256": extension["sha256"],
        },
    }


def _safe(value):
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def _counts(configuration) -> dict:
    return {
        "generators_off": sum(
            1 - int(value) for value in configuration.generator_on
        ),
        "capacitors_connected": sum(
            abs(float(value)) > 1e-9
            for value in configuration.capacitor_mvar_at_1pu
        ),
        "inductors_connected": sum(
            abs(float(value)) > 1e-9
            for value in configuration.inductor_mvar_at_1pu
        ),
    }


def _ac_feasible(result, limits: dict) -> bool:
    return (
        result.status in AC_SOLVED
        and math.isfinite(result.objective)
        and result.max_power_balance_residual_mva
        <= float(limits["original_ac_max_balance_residual_mva"])
        and result.max_limit_violation
        <= float(limits["original_ac_max_limit_violation"])
    )


def _ac_globally_classified(result, limits: dict) -> bool:
    return result.status == "INFEASIBLE" or (
        result.status == "OPTIMAL" and _ac_feasible(result, limits)
    )


def _ac_record_feasible(result: dict | None, limits: dict) -> bool:
    if result is None:
        return False
    return (
        result.get("status") in AC_SOLVED
        and isinstance(result.get("objective"), (int, float))
        and math.isfinite(float(result["objective"]))
        and float(result.get("max_power_balance_residual_mva", float("inf")))
        <= float(limits["original_ac_max_balance_residual_mva"])
        and float(result.get("max_limit_violation", float("inf")))
        <= float(limits["original_ac_max_limit_violation"])
    )


def _kocuk_record(node, wall_seconds: float) -> dict:
    return {
        "solver_status": node.solver_status,
        "certified_lower_bound": node.lower_bound,
        "primal_objective": node.primal_objective_value,
        "lower_bound_source": node.lower_bound_source,
        "dual_available": node.dual_available,
        "dual_objective_gap": node.dual_objective_gap,
        "maximum_constraint_violation": node.max_constraint_violation,
        "maximum_angle_residual_rad": node.max_angle_residual,
        "maximum_rank_residual": node.max_rank_residual,
        "edge_minor_cut_count": node.edge_minor_cut_count,
        "angle_envelope_count": node.angle_envelope_count,
        "wall_seconds": wall_seconds,
    }


def _method_m(network, controls, registration: dict) -> dict:
    limits = registration["budgets"]
    method_config = registration["methods"]["method_m_misocp"]
    use_cycle_sdp = bool(method_config.get("use_root_cycle_sdp", False))
    use_partition_exclusion = bool(
        method_config.get("use_certified_fixed_partition_exclusion", False)
    )
    certificate_gap_tolerance = float(
        method_config.get("certificate_relative_gap_tolerance", 0.0)
    )
    selector_study = build_jabr_selector_study(network, controls)
    started = time.perf_counter()
    deadline = (
        started + float(limits["overall_seconds_per_method_per_case"])
    )
    cycle_sdp_cuts = ()
    if use_cycle_sdp:
        root, cycle_sdp_cuts = solve_jabr_joint_root_cycle_sdp_loop(
            network,
            controls,
            time_limit_seconds=min(
                float(limits["method_m_joint_root_seconds"]),
                max(0.01, deadline - time.perf_counter()),
            ),
            max_cut_rounds=int(method_config["root_cycle_sdp_rounds"]),
            cut_tolerance=float(method_config["root_cycle_sdp_tolerance"]),
        )
    else:
        root = solve_jabr_joint_root(
            network,
            controls,
            time_limit_seconds=min(
                float(limits["method_m_joint_root_seconds"]),
                max(0.01, deadline - time.perf_counter()),
            ),
        )
    root_certified = root.status == "PASS_CERTIFIED_JOINT_ROOT"
    candidate_limit = (
        int(limits["maximum_method_m_candidates_small"])
        if selector_study.tap_vector_count
        <= int(limits["small_full_enumeration_cartesian_threshold"])
        else int(limits["maximum_method_m_candidates_large"])
    )
    excluded: list[tuple[int, ...]] = []
    visits = []
    evaluated_partition_lower_bounds = []
    incumbent = None
    final_remaining_bound = root.certified_lower_bound
    termination = "MAXIMUM_CANDIDATES"
    certificate_status = "PARTIAL_OPEN_INTERVAL"

    def combined_partition_lower_bound(remaining_bound: float) -> float:
        if not use_partition_exclusion:
            return remaining_bound
        evaluated_floor = min(
            (
                row["certified_lower_bound"]
                for row in evaluated_partition_lower_bounds
            ),
            default=float("inf"),
        )
        return min(evaluated_floor, remaining_bound)

    def gap_from_bounds(upper_bound: float, lower_bound: float) -> float:
        if not (
            math.isfinite(upper_bound) and math.isfinite(lower_bound)
        ):
            return float("inf")
        return max(0.0, upper_bound - lower_bound) / max(
            abs(upper_bound), 1.0
        )

    for iteration in range(1, candidate_limit + 1):
        remaining = deadline - time.perf_counter()
        if remaining <= 0.01:
            termination = "METHOD_WALL_TIME_LIMIT"
            break
        master = solve_jabr_joint_misocp(
            network,
            controls,
            time_limit_seconds=min(
                float(limits["method_m_misocp_seconds_per_iteration"]),
                remaining,
            ),
            relative_gap_tolerance=float(
                registration["shared_model_mapping"][
                    "gurobi_relative_gap"
                ]
            ),
            threads=int(registration["shared_model_mapping"]["threads"]),
            excluded_selector_taps=excluded,
            cycle_sdp_cuts=cycle_sdp_cuts,
        )
        final_remaining_bound = master.certified_best_bound
        visit = {
            "iteration": iteration,
            "misocp": asdict(master),
            "selector_tap": master.selected_selector_tap or None,
            "configuration": None,
            "kocuk": None,
            "original_ac": None,
            "relaxation_vs_original_ac": None,
            "exclusion_status": "NOT_EXCLUDED",
        }
        upper = (
            float("inf")
            if incumbent is None
            else float(incumbent["original_ac"]["objective"])
        )
        if master.status == "PASS_MISOCP_INFEASIBLE":
            termination = (
                "ALL_REMAINING_CONFIGURATIONS_RELAXATION_INFEASIBLE"
            )
            final_remaining_bound = float("inf")
            if not use_partition_exclusion:
                certificate_status = (
                    "PASS_GLOBAL_INFEASIBLE"
                    if incumbent is None
                    else "PASS_GLOBAL_OPTIMUM"
                )
            elif incumbent is None:
                certificate_status = (
                    "PASS_GLOBAL_INFEASIBLE"
                    if not evaluated_partition_lower_bounds
                    else "PARTIAL_NO_FEASIBLE_AC_INCUMBENT"
                )
            else:
                combined_lower = combined_partition_lower_bound(
                    final_remaining_bound
                )
                if combined_lower >= upper:
                    certificate_status = "PASS_GLOBAL_OPTIMUM"
                elif gap_from_bounds(upper, combined_lower) <= (
                    certificate_gap_tolerance
                ):
                    certificate_status = "PASS_GLOBAL_GAP_TOLERANCE"
                else:
                    certificate_status = "PARTIAL_OPEN_INTERVAL"
            visits.append(visit)
            break
        if (
            math.isfinite(upper)
            and math.isfinite(master.certified_best_bound)
            and master.certified_best_bound >= upper
        ):
            combined_lower = combined_partition_lower_bound(
                master.certified_best_bound
            )
            if combined_lower >= upper:
                termination = "GLOBAL_PARTITION_BOUND_MEETS_AC_INCUMBENT"
                certificate_status = "PASS_GLOBAL_OPTIMUM"
            elif gap_from_bounds(upper, combined_lower) <= (
                certificate_gap_tolerance
            ):
                termination = "CERTIFIED_PARTITION_GAP_TOLERANCE"
                certificate_status = "PASS_GLOBAL_GAP_TOLERANCE"
            else:
                termination = (
                    "EVALUATED_PARTITION_BOUND_LIMITS_CERTIFICATE"
                )
            visits.append(visit)
            break
        if not master.selected_selector_tap:
            termination = "MISOCP_NO_INTEGER_CANDIDATE"
            visits.append(visit)
            break

        tap = tuple(master.selected_selector_tap)
        configuration = configuration_from_selector_tap(
            tap, network, controls
        )
        visit["configuration"] = configuration_record(configuration)
        fixed_study = build_zero_pst_study(
            apply_jabr_configuration(network, controls, configuration)
        )
        node_started = time.perf_counter()
        fixed_loop = None
        if use_cycle_sdp:
            fixed_loop = solve_matpower_kocuk_root_cut_loop(
                fixed_study,
                (0,),
                build_matpower_root_bounds(fixed_study),
                use_edge_minor_cuts=True,
                use_angle_envelopes=True,
                use_cycle_mccormick=False,
                use_cycle_discretized_mccormick=False,
                use_cycle_sdp=True,
                initial_cycle_sdp_cuts=cycle_sdp_cuts,
                max_cut_rounds=int(method_config["fixed_cycle_sdp_rounds"]),
                cut_tolerance=float(method_config["root_cycle_sdp_tolerance"]),
                solver_name="CLARABEL",
                max_wall_seconds=min(
                    float(
                        limits[
                            "method_m_fixed_kocuk_seconds_per_candidate"
                        ]
                    ),
                    max(0.01, deadline - time.perf_counter()),
                ),
                thermal_limit_model="active_power",
            )
            node = fixed_loop.node
        else:
            node = solve_matpower_kocuk_node(
                fixed_study,
                (0,),
                build_matpower_root_bounds(fixed_study),
                use_edge_minor_cuts=True,
                use_angle_envelopes=True,
                solver_name="CLARABEL",
                time_limit_seconds=min(
                    float(
                        limits[
                            "method_m_fixed_kocuk_seconds_per_candidate"
                        ]
                    ),
                    max(0.01, deadline - time.perf_counter()),
                ),
                thermal_limit_model="active_power",
            )
        visit["kocuk"] = _kocuk_record(
            node, time.perf_counter() - node_started
        )
        visit["kocuk_cycle_sdp"] = (
            None
            if fixed_loop is None
            else {
                "solve_count": fixed_loop.solve_count,
                "cycle_sdp_cut_count": fixed_loop.cycle_sdp_cut_count,
                "cycle_sdp_solver_error_count": (
                    fixed_loop.cycle_sdp_solver_error_count
                ),
                "cycle_sdp_skipped_cycle_count": (
                    fixed_loop.cycle_sdp_skipped_cycle_count
                ),
                "time_limit_reached": fixed_loop.time_limit_reached,
            }
        )
        if node.solver_status == "infeasible":
            excluded.append(tap)
            visit["exclusion_status"] = (
                "EXCLUDED_BY_CERTIFIED_KOCUK_INFEASIBILITY"
            )
            visits.append(visit)
            continue
        if not math.isfinite(node.lower_bound):
            termination = "FIXED_KOCUK_NO_CERTIFIED_BOUND"
            visits.append(visit)
            break

        _, ac = solve_jabr_configuration_original_ac(
            network,
            controls,
            configuration,
            time_limit_seconds=min(
                float(
                    limits[
                        "method_m_original_ac_seconds_per_candidate"
                    ]
                ),
                max(0.01, deadline - time.perf_counter()),
            ),
            relative_gap_tolerance=1e-8,
            threads=int(registration["shared_model_mapping"]["threads"]),
            model_variant=JABR_ACTIVE_FLOW_VARIANT,
        )
        visit["original_ac"] = asdict(ac)
        if _ac_feasible(ac, limits):
            visit["relaxation_vs_original_ac"] = (
                audit_relaxation_state_against_original_ac(
                    fixed_study,
                    master.voltage_magnitude_pu,
                    master.branch_flows_mw_mvar,
                    ac,
                )
            )
            candidate = {
                "selector_tap": tap,
                "configuration": configuration_record(configuration),
                "counts": _counts(configuration),
                "original_ac": asdict(ac),
                "misocp_relaxation_objective": master.objective,
                "fixed_kocuk_lower_bound": node.lower_bound,
                "relaxation_vs_original_ac": visit[
                    "relaxation_vs_original_ac"
                ],
            }
            if (
                incumbent is None
                or ac.objective
                < incumbent["original_ac"]["objective"]
            ):
                incumbent = candidate
        if use_partition_exclusion and math.isfinite(node.lower_bound):
            evaluated_partition_lower_bounds.append({
                "selector_tap": tap,
                "certified_lower_bound": node.lower_bound,
                "source": node.lower_bound_source,
            })
            excluded.append(tap)
            visit["exclusion_status"] = (
                "EXCLUDED_WITH_RETAINED_CERTIFIED_FIXED_PARTITION_BOUND"
            )
            visits.append(visit)
            global_lower = combined_partition_lower_bound(
                final_remaining_bound
            )
            upper_now = (
                float("inf")
                if incumbent is None
                else float(incumbent["original_ac"]["objective"])
            )
            gap_now = gap_from_bounds(upper_now, global_lower)
            if gap_now <= certificate_gap_tolerance:
                termination = "CERTIFIED_PARTITION_GAP_TOLERANCE"
                certificate_status = "PASS_GLOBAL_GAP_TOLERANCE"
                break
            continue
        if _ac_globally_classified(ac, limits):
            excluded.append(tap)
            visit["exclusion_status"] = (
                "EXCLUDED_BY_GLOBAL_ORIGINAL_AC_"
                + (
                    "INFEASIBILITY"
                    if ac.status == "INFEASIBLE"
                    else "OPTIMUM"
                )
            )
            visits.append(visit)
            continue
        termination = "ORIGINAL_AC_NOT_GLOBALLY_CLASSIFIED"
        visits.append(visit)
        break

    upper = (
        float("inf")
        if incumbent is None
        else float(incumbent["original_ac"]["objective"])
    )
    combined_lower = combined_partition_lower_bound(final_remaining_bound)
    lower = (
        upper
        if certificate_status == "PASS_GLOBAL_OPTIMUM"
        else float("inf")
        if certificate_status == "PASS_GLOBAL_INFEASIBLE"
        else min(upper, combined_lower)
    )
    relative_gap = gap_from_bounds(upper, lower)
    if (
        certificate_status.startswith("PARTIAL")
        and relative_gap <= certificate_gap_tolerance
    ):
        certificate_status = "PASS_GLOBAL_GAP_TOLERANCE"
        termination = "CERTIFIED_PARTITION_GAP_TOLERANCE"
    return {
        "method": (
            "METHOD_M_KOCUK_MISOCP_WITH_CYCLE_SDP_AND_CERTIFIED_"
            "FIXED_PARTITION_BOUNDS"
            if use_cycle_sdp and use_partition_exclusion
            else "METHOD_M_KOCUK_MISOCP_MASTER_WITH_ORIGINAL_AC_NOGOODS"
        ),
        "strict_luo_status": "PARTIAL_DEVICE_SEMANTICS_NOT_PST",
        "cross_configuration_cglp_obbt_status": (
            "PARTIAL_NOT_TRANSFERRED_TO_GENERATOR_SHUNT_SELECTORS"
        ),
        "joint_root": asdict(root),
        "root_cycle_sdp_cut_count": len(cycle_sdp_cuts),
        "certificate_relative_gap_tolerance": certificate_gap_tolerance,
        "certified_fixed_partition_exclusion_enabled": (
            use_partition_exclusion
        ),
        "evaluated_partition_lower_bounds": (
            evaluated_partition_lower_bounds
        ),
        "joint_root_certified": root_certified,
        "incumbent": incumbent,
        "global_lower_bound": lower,
        "relative_gap": relative_gap,
        "certificate_status": certificate_status,
        "termination_reason": termination,
        "visited_configuration_count": len(
            [
                row
                for row in visits
                if row["configuration"] is not None
            ]
        ),
        "excluded_configuration_count": len(excluded),
        "cartesian_configuration_count_metadata": (
            selector_study.tap_vector_count
        ),
        "cartesian_configurations_materialized_by_master": False,
        "total_misocp_node_count": sum(
            float(row["misocp"]["node_count"])
            for row in visits
            if math.isfinite(float(row["misocp"]["node_count"]))
        ),
        "visits": visits,
        "wall_seconds": time.perf_counter() - started,
    }


def _run_jabr(
    case_key: str, network_path: Path, registration: dict
) -> dict:
    limits = registration["budgets"]
    with tempfile.TemporaryDirectory(
        prefix=f"jabr_{case_key}_"
    ) as temporary:
        raw_path = Path(temporary) / "jabr_raw.json"
        command = [
            str(SYSTEM_PYTHON),
            str(JABR_RUNNER),
            "--network",
            str(network_path),
            "--supplement",
            str(CONTROLS),
            "--case-key",
            case_key,
            "--output",
            str(raw_path),
            "--max-iter",
            str(
                registration["methods"]["jabr_misocp_oa"][
                    "maximum_oa_iterations"
                ]
            ),
            "--perspective-points",
            str(
                registration["methods"]["jabr_misocp_oa"][
                    "perspective_points"
                ]
            ),
            "--gurobi-mipgap",
            str(
                registration["shared_model_mapping"][
                    "gurobi_relative_gap"
                ]
            ),
            "--gurobi-timelimit",
            str(limits["jabr_gurobi_seconds_per_master"]),
            "--threads",
            str(registration["shared_model_mapping"]["threads"]),
            "--ipopt-tol",
            str(
                registration["methods"]["jabr_misocp_oa"][
                    "ipopt_tolerance"
                ]
            ),
        ]
        started = time.perf_counter()
        completed = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=float(
                limits["overall_seconds_per_method_per_case"]
            ),
            check=False,
        )
        wall = time.perf_counter() - started
        raw = (
            json.loads(raw_path.read_text(encoding="utf-8"))
            if raw_path.is_file()
            else None
        )
    return {
        "command": command,
        "process_exit_code": completed.returncode,
        "stdout_tail": completed.stdout[-4000:],
        "stderr_tail": completed.stderr[-4000:],
        "wall_seconds_including_relaxation_audit": wall,
        "raw": raw,
    }


def _audit_jabr(
    execution: dict,
    network,
    controls,
    registration: dict,
) -> dict | None:
    raw = execution["raw"]
    if (
        raw is None
        or raw["oa_result"]["status"] not in {"optimal", "feasible"}
    ):
        return None
    configuration = configuration_from_oa_record(
        raw, network, controls
    )
    study, ac = solve_jabr_configuration_original_ac(
        network,
        controls,
        configuration,
        time_limit_seconds=float(
            registration["budgets"][
                "method_m_original_ac_seconds_per_candidate"
            ]
        ),
        relative_gap_tolerance=1e-8,
        threads=int(registration["shared_model_mapping"]["threads"]),
        warm_start_state=raw["oa_result"]["fixed_nlp_state"],
        model_variant=JABR_ACTIVE_FLOW_VARIANT,
    )
    comparison = (
        audit_oa_state_against_original_ac(study, raw, ac)
        if _ac_feasible(ac, registration["budgets"])
        else None
    )
    return {
        "configuration": configuration_record(configuration),
        "counts": _counts(configuration),
        "original_ac": asdict(ac),
        "fixed_nlp_vs_original_ac": comparison,
        "independent_original_ac_feasible": _ac_feasible(
            ac, registration["budgets"]
        ),
        "total_master_node_count": sum(
            float(row.get("master_node_count", 0.0))
            for row in raw["oa_result"]["history"]
        ),
    }


def _enumerate_small(network, controls, registration: dict) -> dict:
    limits = registration["budgets"]
    study = build_jabr_selector_study(network, controls)
    if (
        study.tap_vector_count
        > int(limits["small_full_enumeration_cartesian_threshold"])
    ):
        return {
            "status": "NOT_RUN_ABOVE_PREREGISTERED_THRESHOLD",
            "configuration_count": study.tap_vector_count,
            "visited": 0,
        }
    started = time.perf_counter()
    deadline = (
        started
        + float(
            limits[
                "independent_enumeration_seconds_per_small_case"
            ]
        )
    )
    rows = []
    best = None
    complete = True
    domains = study.selector_layout.tap_values_by_device
    for tap in itertools.product(*domains):
        if time.perf_counter() >= deadline:
            complete = False
            break
        configuration = configuration_from_selector_tap(
            tap, network, controls
        )
        _, ac = solve_jabr_configuration_original_ac(
            network,
            controls,
            configuration,
            time_limit_seconds=min(
                float(
                    limits[
                        "method_m_original_ac_seconds_per_candidate"
                    ]
                ),
                max(0.01, deadline - time.perf_counter()),
            ),
            relative_gap_tolerance=1e-8,
            threads=int(registration["shared_model_mapping"]["threads"]),
            model_variant=JABR_ACTIVE_FLOW_VARIANT,
        )
        classified = _ac_globally_classified(ac, limits)
        complete = complete and classified
        row = {
            "selector_tap": tap,
            "configuration": configuration_record(configuration),
            "status": ac.status,
            "objective": ac.objective,
            "lower_bound": ac.lower_bound,
            "relative_gap": ac.relative_gap,
            "runtime_seconds": ac.runtime_seconds,
            "max_power_balance_residual_mva": (
                ac.max_power_balance_residual_mva
            ),
            "max_limit_violation": ac.max_limit_violation,
            "globally_classified": classified,
        }
        rows.append(row)
        if (
            ac.status == "OPTIMAL"
            and _ac_feasible(ac, limits)
            and (best is None or ac.objective < best["objective"])
        ):
            best = row
    status = (
        "PASS_COMPLETE_GLOBAL_ENUMERATION"
        if complete and len(rows) == study.tap_vector_count
        else "PARTIAL_ENUMERATION"
    )
    return {
        "status": status,
        "configuration_count": study.tap_vector_count,
        "visited": len(rows),
        "best": best,
        "rows": rows,
        "wall_seconds": time.perf_counter() - started,
    }


def _paper_match(
    case_key: str,
    execution: dict,
    audit: dict | None,
    registration: dict,
) -> dict:
    expected = registration["paper_reference_rows"][case_key]
    raw = execution["raw"]
    if raw is None:
        return {"status": "PARTIAL_NO_JABR_OUTPUT"}
    actual_status = raw["oa_result"]["status"]
    if expected.get("status") == "infeasible":
        return {
            "status": (
                "PASS_MATCHED_PAPER_INFEASIBLE"
                if actual_status == "infeasible"
                else "PARTIAL_PAPER_STATUS_MISMATCH"
            ),
            "expected": expected,
            "actual_status": actual_status,
        }
    actual = {
        "iterations": raw["oa_result"]["iterations"],
        "objective": raw["oa_result"]["fixed_nlp_objective"],
        **({} if audit is None else audit["counts"]),
    }
    checks = {
        "iterations": actual["iterations"] == expected["iterations"],
        "objective_rounds_to_printed": (
            actual["objective"] is not None
            and round(float(actual["objective"]) + 1e-10, 2)
            == float(expected["objective"])
        ),
        "go": actual.get("generators_off") == expected["go"],
        "cc": actual.get("capacitors_connected") == expected["cc"],
        "lc": actual.get("inductors_connected") == expected["lc"],
    }
    return {
        "status": (
            "PASS_MATCHED_PAPER_ROW"
            if all(checks.values())
            else "PARTIAL_PAPER_ROW_MISMATCH"
        ),
        "checks": checks,
        "expected": expected,
        "actual": actual,
    }


def main() -> int:
    args = _args()
    preregistration_path = Path(args.preregistration).resolve()
    output = Path(args.output).resolve()
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        raise FileExistsError(
            "refusing to overwrite formal case evidence"
        )
    registration, registration_provenance = _load_registration(
        preregistration_path
    )
    if args.case_key not in registration["case_order"]:
        raise ValueError(
            "case is outside the preregistered Table-V scope"
        )
    for label in ("nesta_manifest", "jabr_manifest", "controls"):
        path = ROOT / registration["frozen_inputs"][label]
        if (
            _sha256(path)
            != registration["frozen_inputs"][f"{label}_sha256"]
        ):
            raise ValueError(f"preregistered {label} drifted")
    source_manifest = (
        ROOT
        / registration["frozen_inputs"][
            "jabr_reproduction_source_manifest"
        ]
    )
    if (
        _sha256(source_manifest)
        != registration["frozen_inputs"][
            "jabr_reproduction_source_manifest_sha256"
        ]
    ):
        raise ValueError(
            "Jabr reproduction source manifest drifted"
        )
    method_source_manifest_name = registration["frozen_inputs"].get(
        "method_m_source_manifest"
    )
    if method_source_manifest_name is not None:
        method_source_manifest = ROOT / method_source_manifest_name
        if _sha256(method_source_manifest) != registration["frozen_inputs"][
            "method_m_source_manifest_sha256"
        ]:
            raise ValueError("Method-M source manifest drifted")
        method_sources = json.loads(
            method_source_manifest.read_text(encoding="utf-8")
        )
        for source in method_sources["files"]:
            source_path = ROOT / source["path"]
            if _sha256(source_path) != source["sha256"]:
                raise ValueError(
                    f"frozen Method-M source drifted: {source['path']}"
                )

    network_path = (
        ROOT / f"data/nesta/v0.7.0/{args.case_key}.m"
    )
    network, controls = load_jabr_inputs(
        network_path,
        CONTROLS,
        JABR_MANIFEST,
        case_key=args.case_key,
    )
    overall_started = time.perf_counter()

    if args.method_m_only:
        method_m = _method_m(network, controls, registration)
        method_m_ac_verified = (
            method_m["incumbent"] is not None
            and _ac_record_feasible(
                method_m["incumbent"]["original_ac"],
                registration["budgets"],
            )
        )
        record = {
            "schema_version": "jabr_nesta_method_m_cycle_sdp_v4",
            "status": (
                "PASS_METHOD_M_AC_VERIFIED"
                if method_m_ac_verified
                else "PASS_METHOD_M_GLOBAL_INFEASIBLE"
                if method_m["certificate_status"]
                == "PASS_GLOBAL_INFEASIBLE"
                else "PARTIAL_METHOD_M_NO_AC_INCUMBENT"
            ),
            "case_key": args.case_key,
            "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "input_hashes": {
                "network": _sha256(network_path),
                "companion": controls.source_sha256,
                "controls": _sha256(CONTROLS),
                "preregistration": _sha256(preregistration_path),
            },
            "preregistration_provenance": registration_provenance,
            "information_firewall": {
                "jabr_result_read": False,
                "enumeration_result_read": False,
                "method_uses_only_frozen_inputs_and_own_solver_states": True,
            },
            "model_dimensions": {
                "buses": len(network.buses),
                "branches": len(network.branches),
                "generators": len(network.generators),
                "cartesian_configurations": build_jabr_selector_study(
                    network, controls
                ).tap_vector_count,
            },
            "method_m": method_m,
            "wall_seconds": time.perf_counter() - overall_started,
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False)
            + "\n",
            encoding="utf-8",
        )
        digest = _sha256(output)
        markdown.write_text(
            "\n".join((
                f"# {args.case_key} Method M cycle-SDP v4",
                "",
                f"Status: **{record['status']}**",
                f"Certificate: {method_m['certificate_status']}",
                f"Gap: {100.0 * method_m['relative_gap']}%",
                f"Visited: {method_m['visited_configuration_count']}",
                f"Root cycle-SDP cuts: {method_m['root_cycle_sdp_cut_count']}",
                f"JSON SHA-256: {digest}",
                "",
            )),
            encoding="utf-8",
        )
        print(json.dumps({
            "case": args.case_key,
            "status": record["status"],
            "certificate": method_m["certificate_status"],
            "gap_percent": _safe(100.0 * method_m["relative_gap"]),
            "objective": (
                None if method_m["incumbent"] is None
                else method_m["incumbent"]["original_ac"]["objective"]
            ),
            "output": str(output),
            "sha256": digest,
        }, indent=2, sort_keys=True))
        return 0 if record["status"].startswith("PASS") else 2

    # Information firewall: Method M completes before any Jabr output exists.
    method_m = _method_m(network, controls, registration)
    jabr_execution = _run_jabr(
        args.case_key, network_path, registration
    )
    jabr_audit = _audit_jabr(
        jabr_execution, network, controls, registration
    )
    enumeration = _enumerate_small(
        network, controls, registration
    )
    paper_match = _paper_match(
        args.case_key, jabr_execution, jabr_audit, registration
    )
    method_m_incumbent = method_m["incumbent"]
    jabr_objective = (
        None
        if jabr_audit is None
        else jabr_audit["original_ac"]["objective"]
    )
    method_m_objective = (
        None
        if method_m_incumbent is None
        else method_m_incumbent["original_ac"]["objective"]
    )
    relative_economic_difference = (
        None
        if jabr_objective is None or method_m_objective is None
        else (method_m_objective - jabr_objective)
        / max(abs(jabr_objective), 1.0)
    )
    record = {
        "schema_version": "jabr_nesta_table_v_case_misocp_v1",
        "status": (
            "PASS_REAL_CASE_COMPARISON"
            if method_m_incumbent is not None
            and jabr_audit is not None
            and jabr_audit["independent_original_ac_feasible"]
            else "PASS_BOTH_METHODS_AGREE_INFEASIBLE"
            if method_m["certificate_status"]
            == "PASS_GLOBAL_INFEASIBLE"
            and jabr_execution["raw"] is not None
            and jabr_execution["raw"]["oa_result"]["status"]
            == "infeasible"
            else "PARTIAL_CASE_COMPARISON"
        ),
        "case_key": args.case_key,
        "finished_at_utc": dt.datetime.now(
            dt.timezone.utc
        ).isoformat(),
        "model_dimensions": {
            "buses": len(network.buses),
            "branches": len(network.branches),
            "generators": len(network.generators),
            "capacitor_banks": len(controls.capacitor_bus_ids),
            "inductor_banks": len(controls.inductor_bus_ids),
            "cartesian_configurations": (
                build_jabr_selector_study(
                    network, controls
                ).tap_vector_count
            ),
        },
        "input_hashes": {
            "network": _sha256(network_path),
            "companion": controls.source_sha256,
            "controls": _sha256(CONTROLS),
            "preregistration": _sha256(preregistration_path),
        },
        "preregistration_provenance": registration_provenance,
        "information_firewall": {
            "method_m_completed_before_jabr_subprocess": True,
            "enumeration_started_after_both_methods": True,
        },
        "method_m": method_m,
        "jabr_misocp_oa": {
            "execution": jabr_execution,
            "independent_original_ac_audit": jabr_audit,
            "paper_row_match": paper_match,
            "global_certificate_boundary": (
                "PARTIAL_HEURISTIC_OA_NO_GLOBAL_DISCRETE_GUARANTEE"
            ),
        },
        "independent_small_space_enumeration": enumeration,
        "comparison": {
            "method_m_original_ac_objective": method_m_objective,
            "jabr_original_ac_objective": jabr_objective,
            "relative_economic_difference_method_m_minus_jabr": (
                relative_economic_difference
            ),
        },
        "wall_seconds": time.perf_counter() - overall_started,
        "environment": {
            "method_m_python": sys.version,
            "method_m_python_executable": sys.executable,
            "jabr_python_executable": str(SYSTEM_PYTHON),
            "platform": platform.platform(),
            "threads": registration["shared_model_mapping"][
                "threads"
            ],
            "git_commit": subprocess.run(
                ("git", "rev-parse", "HEAD"),
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip(),
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            _safe(record),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
    digest = _sha256(output)
    markdown.write_text(
        "\n".join(
            (
                f"# {args.case_key} MISOCP comparison v1",
                "",
                f"Status: **{record['status']}**",
                f"Method M AC objective: {method_m_objective}",
                (
                    "Method M certificate: "
                    f"{method_m['certificate_status']}"
                ),
                (
                    "Method M gap: "
                    f"{100.0 * method_m['relative_gap']}%"
                ),
                f"Jabr AC objective: {jabr_objective}",
                (
                    "Jabr paper-row match: "
                    f"{paper_match['status']}"
                ),
                (
                    "Relative economic difference: "
                    f"{relative_economic_difference}"
                ),
                f"Enumeration: {enumeration['status']}",
                f"Wall time: {record['wall_seconds']} s",
                "",
                (
                    "Both reported configurations are checked by the "
                    "same independent original nonconvex AC implementation "
                    "under Jabr's active-flow thermal-limit semantics."
                ),
                (
                    "Jabr OAG is not treated as a global discrete "
                    "certificate."
                ),
                "",
                f"JSON SHA-256: {digest}",
                "",
            )
        ),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "case": args.case_key,
                "status": record["status"],
                "method_m_objective": method_m_objective,
                "method_m_certificate": method_m[
                    "certificate_status"
                ],
                "method_m_gap_percent": _safe(
                    100.0 * method_m["relative_gap"]
                ),
                "jabr_objective": jabr_objective,
                "paper_match": paper_match["status"],
                "enumeration": enumeration["status"],
                "output": str(output),
                "sha256": digest,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
