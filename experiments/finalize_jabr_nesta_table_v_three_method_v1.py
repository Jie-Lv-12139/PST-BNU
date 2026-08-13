#!/usr/bin/env python3
"""Normalize frozen Jabr, Method-M MISOCP, and exact AC-MIQCP evidence.

This is deliberately an analysis-only finalizer.  Every input path and digest is
frozen in the registration; this module contains no solver calls.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/jabr_nesta_table_v_joint_miqcp_v1_analysis_registration.json"
)
BASE_COMPARISON = (
    ROOT / "results/experiments/jabr_nesta_table_v_misocp_comparison_v6.json"
)
MATRIX = (
    ROOT / "results/experiments/jabr_nesta_table_v_joint_miqcp_matrix_v1.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results/experiments/jabr_nesta_table_v_three_method_comparison_v1.json"
)
DEFAULT_AUDIT = (
    ROOT / "docs/reviews/2026-08-13-jabr-table-v-three-method-comparison-audit.md"
)
AC_SOLVED = {
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
    "BOUND_TARGET_REACHED_WITH_SOLUTION",
}


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--audit-output", default=str(DEFAULT_AUDIT))
    return parser.parse_args()


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _finite(value: Any) -> float | None:
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        return float(value)
    return None


def _relative_percent(candidate: Any, reference: Any) -> float | None:
    candidate_value = _finite(candidate)
    reference_value = _finite(reference)
    if candidate_value is None or reference_value is None:
        return None
    return 100.0 * (candidate_value - reference_value) / max(
        abs(reference_value), 1e-12
    )


def _same_objective(left: Any, right: Any, tolerance: float) -> bool | None:
    left_value = _finite(left)
    right_value = _finite(right)
    if left_value is None or right_value is None:
        return None
    return (
        abs(left_value - right_value)
        / max(1.0, abs(left_value), abs(right_value))
        <= tolerance
    )


def _artifact(path: Path) -> dict[str, str]:
    return {"path": str(path.relative_to(ROOT)), "sha256": _sha256(path)}


def _verify_frozen(registration: dict[str, Any]) -> None:
    for relative, expected in registration["frozen_artifacts"].items():
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(relative)
        actual = _sha256(path)
        if actual != expected:
            raise ValueError(
                f"frozen artifact hash mismatch: {relative}: {actual} != {expected}"
            )


def _miqcp_path(case_key: str) -> Path:
    label = case_key.removeprefix("nesta_")
    return (
        ROOT
        / "results/experiments"
        / f"jabr_nesta_table_v_{label}_joint_miqcp_v1.json"
    )


def _independent_ac_verified(
    record: dict[str, Any],
    *,
    balance_tolerance: float,
    limit_tolerance: float,
) -> bool:
    ac = record.get("independent_original_ac")
    return bool(
        isinstance(ac, dict)
        and ac.get("status") in AC_SOLVED
        and _finite(ac.get("objective")) is not None
        and float(ac.get("max_power_balance_residual_mva", math.inf))
        <= balance_tolerance
        and float(ac.get("max_limit_violation", math.inf)) <= limit_tolerance
    )


def _time_overrun(
    runtime: Any,
    limit: Any,
    *,
    absolute_tolerance: float,
    relative_tolerance: float,
) -> bool:
    runtime_value = _finite(runtime)
    limit_value = _finite(limit)
    if runtime_value is None or limit_value is None:
        return False
    threshold = max(
        limit_value + absolute_tolerance,
        (1.0 + relative_tolerance) * limit_value,
    )
    return runtime_value > threshold


def _state_metrics(record: dict[str, Any]) -> dict[str, float | None]:
    state = record.get("miqcp_state_vs_independent_original_ac") or {}
    return {
        "voltage_magnitude_max_abs_error_pu": _finite(
            state.get("voltage_magnitude_max_abs_error_pu")
        ),
        "voltage_magnitude_rmse_pu": _finite(
            state.get("voltage_magnitude_rmse_pu")
        ),
        "branch_active_flow_max_abs_error_mw": _finite(
            state.get("branch_active_flow_max_abs_error_mw")
        ),
        "branch_active_flow_rmse_mw": _finite(
            state.get("branch_active_flow_rmse_mw")
        ),
        "branch_reactive_flow_max_abs_error_mvar": _finite(
            state.get("branch_reactive_flow_max_abs_error_mvar")
        ),
        "branch_reactive_flow_rmse_mvar": _finite(
            state.get("branch_reactive_flow_rmse_mvar")
        ),
    }


def _counts_text(counts: dict[str, Any] | None) -> str:
    if not counts:
        return "NA"
    return "/".join(
        str(counts[key])
        for key in (
            "generators_off",
            "capacitors_connected",
            "inductors_connected",
        )
    )


def _format_number(value: Any, digits: int = 6) -> str:
    finite = _finite(value)
    if finite is None:
        return "--"
    return f"{finite:.{digits}f}"


def _format_integer(value: Any) -> str:
    finite = _finite(value)
    return "--" if finite is None else f"{finite:,.0f}"


def _miqcp_classification(
    case_key: str,
    record: dict[str, Any],
    *,
    verified: bool,
    objective_match: bool,
) -> tuple[str, bool]:
    miqcp = record["miqcp"]
    if miqcp["status"] == "INFEASIBLE":
        return "PASS_GLOBAL_INFEASIBLE", True
    if case_key == "nesta_case24_ieee_rts" and verified and not objective_match:
        return "PARTIAL_AC_FEASIBLE_BUT_MIQCP_STATE_NOT_FIXED_CONFIGURATION_OPTIMAL", False
    if miqcp["status"] == "OPTIMAL" and verified and objective_match:
        return "PASS_GLOBAL_GAP_TOLERANCE_WITH_INDEPENDENT_AC", True
    if verified:
        return "PARTIAL_TIME_LIMITED_WITH_INDEPENDENT_AC", False
    if miqcp.get("solver_status_code") == 9 and miqcp.get("solution_count") == 0:
        return "PARTIAL_TIME_LIMIT_NO_INCUMBENT", False
    return "PARTIAL_NO_INDEPENDENTLY_VERIFIED_INCUMBENT", False


def _build_row(
    base: dict[str, Any],
    miqcp_record: dict[str, Any],
    registration: dict[str, Any],
) -> dict[str, Any]:
    acceptance = registration["acceptance"]
    miqcp = miqcp_record["miqcp"]
    independent = miqcp_record.get("independent_original_ac") or {}
    verified = _independent_ac_verified(
        miqcp_record,
        balance_tolerance=float(
            acceptance["original_ac_max_balance_residual_mva"]
        ),
        limit_tolerance=float(
            acceptance["original_ac_max_limit_violation"]
        ),
    )
    objective_match = bool(
        verified
        and _same_objective(
            miqcp.get("objective"),
            independent.get("objective"),
            float(
                acceptance[
                    "fixed_configuration_objective_relative_tolerance"
                ]
            ),
        )
    )
    classification, certificate_is_global = _miqcp_classification(
        base["case_key"],
        miqcp_record,
        verified=verified,
        objective_match=objective_match,
    )
    ac_upper_bound = _finite(independent.get("objective")) if verified else None
    lower_bound = _finite(miqcp.get("lower_bound"))
    certified_gap = None
    if ac_upper_bound is not None and lower_bound is not None:
        certified_gap = max(
            0.0,
            100.0 * (ac_upper_bound - lower_bound) / max(abs(ac_upper_bound), 1e-12),
        )
    solver_gap = _finite(miqcp.get("relative_gap"))
    time_limit = _finite(miqcp_record.get("time_limit_seconds"))
    miqcp_overrun = _time_overrun(
        miqcp.get("runtime_seconds"),
        time_limit,
        absolute_tolerance=float(
            acceptance["runtime_overrun_absolute_tolerance_seconds"]
        ),
        relative_tolerance=float(
            acceptance["runtime_overrun_relative_tolerance"]
        ),
    )
    ac_runtime = _finite(independent.get("runtime_seconds"))
    ac_overrun = _time_overrun(
        ac_runtime,
        300.0,
        absolute_tolerance=float(
            acceptance["runtime_overrun_absolute_tolerance_seconds"]
        ),
        relative_tolerance=float(
            acceptance["runtime_overrun_relative_tolerance"]
        ),
    )
    method_m = base["method_m"]
    jabr = base["jabr_reproduction"]
    method_m_objective = _finite(method_m["original_ac"].get("objective"))
    jabr_objective = _finite(jabr["original_ac"].get("objective"))
    same_miqcp_method_m = _same_objective(
        ac_upper_bound,
        method_m_objective,
        float(acceptance["same_objective_relative_tolerance"]),
    )
    method_m_gap = _finite(method_m.get("certified_gap_percent"))
    if method_m["certificate_status"] == "PASS_GLOBAL_INFEASIBLE":
        certificate_comparison = "PASS_BOTH_GLOBAL_INFEASIBLE"
    elif ac_upper_bound is None:
        certificate_comparison = "METHOD_M_STRONGER_MIQCP_NO_INCUMBENT"
    elif method_m_gap is None or certified_gap is None:
        certificate_comparison = "PARTIAL_NOT_COMPARABLE"
    elif method_m_gap < certified_gap:
        certificate_comparison = "METHOD_M_TIGHTER"
    elif certified_gap < method_m_gap:
        certificate_comparison = "MIQCP_TIGHTER"
    else:
        certificate_comparison = "EQUAL_WITHIN_REPORTED_PRECISION"
    return {
        "case_key": base["case_key"],
        "case": base["case"],
        "buses": base["buses"],
        "branches": base["branches"],
        "cartesian_configurations": base["cartesian_configurations_metadata"],
        "jabr_reproduction": {
            "method": jabr["method"],
            "global_certificate_status": jabr["global_certificate_status"],
            "counts": jabr.get("counts"),
            "independent_original_ac_objective": jabr_objective,
            "independent_original_ac_verified": bool(
                jabr["original_ac"]["independently_verified"]
            ),
            "independent_original_ac_balance_residual_mva": _finite(
                jabr["original_ac"].get("max_power_balance_residual_mva")
            ),
            "algorithm_runtime_seconds": _finite(
                jabr.get("algorithm_runtime_seconds")
            ),
            "pipeline_runtime_seconds": _finite(jabr.get("pipeline_runtime_seconds")),
            "iterations": jabr.get("iterations"),
            "master_nodes": _finite(jabr.get("total_master_nodes")),
            "reported_oag_percent": _finite(jabr.get("reported_oag_percent")),
        },
        "method_m": {
            "method": method_m["method"],
            "certificate_status": method_m["certificate_status"],
            "certificate_is_global": bool(
                method_m["certificate_is_global_under_matched_conic_model"]
            ),
            "counts": method_m.get("counts"),
            "independent_original_ac_objective": method_m_objective,
            "independent_original_ac_verified": bool(
                method_m["original_ac"]["independently_verified"]
            ),
            "independent_original_ac_balance_residual_mva": _finite(
                method_m["original_ac"].get("max_power_balance_residual_mva")
            ),
            "certified_lower_bound": _finite(method_m.get("certified_lower_bound")),
            "certified_gap_percent": method_m_gap,
            "visited_configurations": method_m.get("visited_configurations"),
            "lineage_misocp_nodes": _finite(
                method_m.get("lineage_total_misocp_nodes")
            ),
            "lineage_spatial_nodes": _finite(
                method_m.get("lineage_total_spatial_nodes")
            ),
            "lineage_wall_seconds": _finite(
                method_m.get("lineage_total_wall_seconds")
            ),
        },
        "joint_ac_miqcp": {
            "method": "JABR_RECTANGULAR_EXACT_JOINT_AC_MIQCP_V1",
            "raw_case_status": miqcp_record["status"],
            "comparison_status": classification,
            "certificate_is_global": certificate_is_global,
            "solver_status": (
                "TIME_LIMIT_NO_SOLUTION"
                if miqcp.get("solver_status_code") == 9
                and miqcp.get("solution_count") == 0
                else miqcp["status"]
            ),
            "solver_status_code": miqcp.get("solver_status_code"),
            "counts": miqcp.get("counts"),
            "configuration": miqcp.get("configuration"),
            "raw_miqcp_objective": _finite(miqcp.get("objective")),
            "independent_original_ac_objective": ac_upper_bound,
            "independent_original_ac_verified": verified,
            "fixed_configuration_objective_match": objective_match,
            "independent_original_ac_status": independent.get("status"),
            "independent_original_ac_lower_bound": _finite(
                independent.get("lower_bound")
            ),
            "independent_original_ac_relative_gap": _finite(
                independent.get("relative_gap")
            ),
            "independent_original_ac_balance_residual_mva": _finite(
                independent.get("max_power_balance_residual_mva")
            ),
            "independent_original_ac_max_limit_violation": _finite(
                independent.get("max_limit_violation")
            ),
            "global_lower_bound": lower_bound,
            "solver_reported_gap_percent": (
                None if solver_gap is None else 100.0 * solver_gap
            ),
            "certified_ac_upper_bound_gap_percent": certified_gap,
            "node_count": _finite(miqcp.get("node_count")),
            "solution_count": miqcp.get("solution_count"),
            "work_units": _finite(miqcp.get("work_units")),
            "runtime_seconds": _finite(miqcp.get("runtime_seconds")),
            "requested_time_limit_seconds": time_limit,
            "runtime_overrun_flag": miqcp_overrun,
            "independent_original_ac_runtime_seconds": ac_runtime,
            "independent_original_ac_requested_time_limit_seconds": (
                300.0 if ac_upper_bound is not None else None
            ),
            "independent_original_ac_runtime_overrun_flag": ac_overrun,
            "miqcp_state_balance_residual_mva": _finite(
                miqcp.get("max_power_balance_residual_mva")
            ),
            "miqcp_state_max_limit_violation": _finite(
                miqcp.get("max_limit_violation")
            ),
            "state_vs_independent_original_ac": _state_metrics(miqcp_record),
            "artifact": _artifact(_miqcp_path(base["case_key"])),
        },
        "comparison": {
            "relative_economic_difference_miqcp_minus_method_m_percent": (
                _relative_percent(ac_upper_bound, method_m_objective)
            ),
            "relative_economic_difference_miqcp_minus_jabr_percent": (
                _relative_percent(ac_upper_bound, jabr_objective)
            ),
            "same_miqcp_method_m_objective_within_1e_8_relative": (
                same_miqcp_method_m
            ),
            "certificate_gap_comparison": certificate_comparison,
        },
    }


def _summary(rows: list[dict[str, Any]], matrix: dict[str, Any]) -> dict[str, Any]:
    feasible = [
        row for row in rows if row["method_m"]["independent_original_ac_objective"] is not None
    ]
    same = [
        row
        for row in feasible
        if row["comparison"][
            "same_miqcp_method_m_objective_within_1e_8_relative"
        ]
        is True
    ]
    method_m_better = [
        row
        for row in feasible
        if (
            row["comparison"][
                "relative_economic_difference_miqcp_minus_method_m_percent"
            ]
            is not None
            and row["comparison"][
                "relative_economic_difference_miqcp_minus_method_m_percent"
            ]
            > 1e-6
        )
    ]
    miqcp_better = [
        row
        for row in feasible
        if (
            row["comparison"][
                "relative_economic_difference_miqcp_minus_method_m_percent"
            ]
            is not None
            and row["comparison"][
                "relative_economic_difference_miqcp_minus_method_m_percent"
            ]
            < -1e-6
        )
    ]
    return {
        "case_count": len(rows),
        "feasible_cases": len(feasible),
        "matched_global_infeasible_cases": sum(
            row["comparison"]["certificate_gap_comparison"]
            == "PASS_BOTH_GLOBAL_INFEASIBLE"
            for row in rows
        ),
        "method_m_independent_ac_incumbents": sum(
            row["method_m"]["independent_original_ac_verified"] for row in rows
        ),
        "miqcp_independent_ac_incumbents": sum(
            row["joint_ac_miqcp"]["independent_original_ac_verified"]
            for row in rows
        ),
        "method_m_global_certificates": sum(
            row["method_m"]["certificate_is_global"] for row in rows
        ),
        "miqcp_global_certificates": sum(
            row["joint_ac_miqcp"]["certificate_is_global"] for row in rows
        ),
        "same_method_m_miqcp_economic_objective_cases": len(same),
        "method_m_strictly_better_than_miqcp_cases": len(method_m_better),
        "method_m_strictly_better_than_miqcp_case_keys": [
            row["case_key"] for row in method_m_better
        ],
        "miqcp_strictly_better_than_method_m_cases": len(miqcp_better),
        "miqcp_missing_incumbent_cases": sum(
            row["joint_ac_miqcp"]["comparison_status"]
            == "PARTIAL_TIME_LIMIT_NO_INCUMBENT"
            for row in rows
        ),
        "method_m_tighter_certificate_rows": sum(
            row["comparison"]["certificate_gap_comparison"]
            in {"METHOD_M_TIGHTER", "METHOD_M_STRONGER_MIQCP_NO_INCUMBENT"}
            for row in rows
        ),
        "miqcp_tighter_certificate_rows": sum(
            row["comparison"]["certificate_gap_comparison"] == "MIQCP_TIGHTER"
            for row in rows
        ),
        "miqcp_solver_runtime_overrun_cases": [
            row["case_key"]
            for row in rows
            if row["joint_ac_miqcp"]["runtime_overrun_flag"]
        ],
        "independent_ac_runtime_overrun_cases": [
            row["case_key"]
            for row in rows
            if row["joint_ac_miqcp"][
                "independent_original_ac_runtime_overrun_flag"
            ]
        ],
        "formal_matrix_wall_seconds": _finite(matrix.get("matrix_wall_seconds")),
        "sum_reported_miqcp_runtime_seconds": sum(
            row["joint_ac_miqcp"]["runtime_seconds"] or 0.0 for row in rows
        ),
        "sum_reported_independent_ac_runtime_seconds": sum(
            row["joint_ac_miqcp"]["independent_original_ac_runtime_seconds"] or 0.0
            for row in rows
        ),
    }


def _method_table(rows: list[dict[str, Any]]) -> list[str]:
    lines = [
        "| Case | Method | AC objective | Certified gap (%) | GO/CC/LC | Nodes/visits | Time (s) | Status |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        jabr = row["jabr_reproduction"]
        method_m = row["method_m"]
        miqcp = row["joint_ac_miqcp"]
        lines.extend(
            (
                "| {case} | Jabr MISOCP-NLP OA | {objective} | -- | {counts} | {nodes} | {runtime} | PARTIAL no global certificate |".format(
                    case=row["case"],
                    objective=_format_number(
                        jabr["independent_original_ac_objective"]
                    ),
                    counts=_counts_text(jabr["counts"]),
                    nodes=_format_integer(jabr["master_nodes"]),
                    runtime=_format_number(jabr["algorithm_runtime_seconds"], 3),
                ),
                "| {case} | Method M (MISOCP) | {objective} | {gap} | {counts} | {nodes}/{visits} | {runtime} | {status} |".format(
                    case=row["case"],
                    objective=_format_number(
                        method_m["independent_original_ac_objective"]
                    ),
                    gap=_format_number(method_m["certified_gap_percent"], 6),
                    counts=_counts_text(method_m["counts"]),
                    nodes=_format_integer(method_m["lineage_misocp_nodes"]),
                    visits=_format_integer(method_m["visited_configurations"]),
                    runtime=_format_number(method_m["lineage_wall_seconds"], 3),
                    status=method_m["certificate_status"],
                ),
                "| {case} | Exact joint AC-MIQCP | {objective} | {gap} | {counts} | {nodes} | {runtime} | {status} |".format(
                    case=row["case"],
                    objective=_format_number(
                        miqcp["independent_original_ac_objective"]
                    ),
                    gap=_format_number(
                        miqcp["certified_ac_upper_bound_gap_percent"], 6
                    ),
                    counts=_counts_text(miqcp["counts"]),
                    nodes=_format_integer(miqcp["node_count"]),
                    runtime=_format_number(miqcp["runtime_seconds"], 3),
                    status=miqcp["comparison_status"],
                ),
            )
        )
    return lines


def _case_summary_table(rows: list[dict[str, Any]]) -> list[str]:
    lines = [
        "| Case | Jabr AC obj. | Method-M AC obj. | MIQCP AC obj. | M gap (%) | MIQCP gap (%) | MIQCP-M econ. (%) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {case} | {jabr} | {method_m} | {miqcp} | {method_gap} | {miqcp_gap} | {econ} |".format(
                case=row["case"],
                jabr=_format_number(
                    row["jabr_reproduction"][
                        "independent_original_ac_objective"
                    ]
                ),
                method_m=_format_number(
                    row["method_m"]["independent_original_ac_objective"]
                ),
                miqcp=_format_number(
                    row["joint_ac_miqcp"][
                        "independent_original_ac_objective"
                    ]
                ),
                method_gap=_format_number(
                    row["method_m"]["certified_gap_percent"], 6
                ),
                miqcp_gap=_format_number(
                    row["joint_ac_miqcp"][
                        "certified_ac_upper_bound_gap_percent"
                    ],
                    6,
                ),
                econ=_format_number(
                    row["comparison"][
                        "relative_economic_difference_miqcp_minus_method_m_percent"
                    ],
                    6,
                ),
            )
        )
    return lines


def _render_markdown(record: dict[str, Any], digest: str) -> str:
    summary = record["summary"]
    lines = [
        "# Jabr Table-V scope: Jabr OA vs Method-M MISOCP vs exact AC-MIQCP",
        "",
        "## Material Passport",
        "",
        "- Origin Skill: experiment-agent",
        "- Origin Mode: validate",
        f"- Origin Date: {record['generated_at_utc']}",
        "- Verification Status: ANALYZED",
        "- Version Label: jabr_table_v_three_method_v1",
        "",
        f"Status: **{record['status']}**",
        "",
        "## Compact comparison",
        "",
        *_case_summary_table(record["rows"]),
        "",
        "Positive MIQCP-M economic difference means MIQCP is more expensive. The MIQCP gap uses the fresh independent AC objective as the upper bound and the MIQCP global bound as the lower bound.",
        "",
        "## Full factual table",
        "",
        *_method_table(record["rows"]),
        "",
        "GO/CC/LC = generators off / capacitors connected / inductors connected. Jabr time is its OA algorithm time; Method-M time is accumulated frozen lineage wall time; MIQCP time is solver-reported runtime. These are not a controlled speed benchmark.",
        "",
        "## Result",
        "",
        f"- Method M supplies {summary['method_m_global_certificates']}/13 global certificates; exact AC-MIQCP supplies {summary['miqcp_global_certificates']}/13 at the preregistered budgets.",
        f"- Across 11 feasible cases, Method M has 11 independently AC-verified incumbents and MIQCP has {summary['miqcp_independent_ac_incumbents']}. Their AC objectives agree within 1e-8 relative on {summary['same_method_m_miqcp_economic_objective_cases']} cases; Method M is strictly better on {summary['method_m_strictly_better_than_miqcp_cases']} cases and MIQCP on {summary['miqcp_strictly_better_than_method_m_cases']}.",
        f"- Method M has the tighter available certificate on {summary['method_m_tighter_certificate_rows']} rows; MIQCP is tighter on {summary['miqcp_tighter_certificate_rows']} row. Both prove the same two cases globally infeasible.",
        "- Jabr OA is much faster in its reproduced native workflow, but its OAG is a selected-configuration metric rather than a global discrete certificate; no global-speed claim is made.",
        "",
        "## PARTIAL and anomaly boundary",
        "",
        "- case24_ieee_rts: the MIQCP selector is independently original-AC feasible, but the raw MIQCP state objective does not match the reoptimized fixed-configuration objective; the row is PARTIAL and cross-method economics use the independent AC objective.",
        "- case30_fsr: MIQCP reached solver status 9 without an incumbent; objective, AC residual, state errors, and MIQCP gap are PARTIAL/unavailable.",
        f"- Solver-reported MIQCP time exceeded the preregistered limit beyond tolerance on: {', '.join(summary['miqcp_solver_runtime_overrun_cases'])}. Independent AC did so on: {', '.join(summary['independent_ac_runtime_overrun_cases'])}. Frozen outputs were neither rerun nor replaced.",
        f"- Matrix wall time is {_format_number(summary['formal_matrix_wall_seconds'], 3)} s; because some solver-reported runtimes exceed matrix wall time when summed, runtime provenance is internally anomalous and timing is descriptive only.",
        "",
        "## Paper-usable conclusion",
        "",
        record["paper_usable_conclusion"],
        "",
        f"JSON SHA-256: {digest}",
        "",
    ]
    return "\n".join(lines)


def _render_audit(record: dict[str, Any]) -> str:
    summary = record["summary"]
    return "\n".join(
        (
            "# Audit: Jabr Table-V three-method comparison",
            "",
            "## Scope",
            "",
            "This audit covers the same 13 public NESTA/Jabr Table-V cases and the same zero-direct-cost generator/shunt decisions. It does not contain PST devices and therefore does not establish strict Luo-decomposition transfer. No manuscript file was edited.",
            "",
            "## Evidence controls",
            "",
            "- The exact joint AC-MIQCP was prospectively registered before execution and used a static all-generators-on/zero-shunt start only.",
            "- Method-M/Jabr/enumeration configurations, objectives, cuts, states, and ordering were excluded from the MIQCP solve.",
            "- All 13 MIQCP cases are fresh formal executions. Every frozen input/result hash was verified before normalization.",
            "- All feasible MIQCP comparisons use a fresh, no-MIQCP-warm-start, fixed-configuration original-AC solve.",
            "- A global MIQCP claim means Gurobi status OPTIMAL at the preregistered 1e-5 relative gap tolerance, not mathematical zero gap.",
            "",
            "## Main evidence",
            "",
            f"Method M: {summary['method_m_global_certificates']}/13 global certificates and 11/11 feasible AC incumbents. MIQCP: {summary['miqcp_global_certificates']}/13 global certificates and {summary['miqcp_independent_ac_incumbents']}/11 feasible AC incumbents. Objectives agree on {summary['same_method_m_miqcp_economic_objective_cases']}/11 feasible cases; Method M is better on case14_ieee and case24_ieee_rts, while MIQCP has no incumbent on case30_fsr.",
            "",
            "## Claim boundary",
            "",
            "The defensible advantage is Method M's stronger certificate coverage and incumbent robustness under these budgets, not speed. Jabr OA is the fastest observed workflow but has no global discrete certificate. MIQCP provides a faithful exact-equation comparator; several large cases remain time-limited. Runtime-limit overruns and the inconsistent sum of solver-reported runtimes versus matrix wall time make all timing comparisons descriptive only.",
            "",
            "## PARTIAL",
            "",
            "- case24_ieee_rts raw MIQCP state is not fixed-configuration optimal, despite an independently AC-feasible selector.",
            "- case30_fsr has no MIQCP incumbent and therefore no AC/state/error metrics.",
            "- MIQCP rows 14, 24, 29, 30_as, 30_ieee, and 39 are time-limited; Method-M rows 29, 30_fsr, and 39 retain open certificate intervals.",
            "- No claim is made that these no-PST generator/shunt results prove superiority of the strict PST two-stage architecture.",
            "",
        )
    )


def main() -> int:
    args = _args()
    output = Path(args.output).resolve()
    markdown = output.with_suffix(".md")
    audit = Path(args.audit_output).resolve()
    for path in (output, markdown, audit):
        if path.exists():
            raise FileExistsError(f"refusing to overwrite final artifact: {path}")

    registration = _read(REGISTRATION)
    _verify_frozen(registration)
    base = _read(BASE_COMPARISON)
    matrix = _read(MATRIX)
    base_rows = {row["case_key"]: row for row in base["rows"]}
    matrix_rows = {row["case_key"]: row for row in matrix["case_outputs"]}
    case_order = registration["case_order"]
    if list(base_rows) != case_order or list(matrix_rows) != case_order:
        raise ValueError("case order or scope does not match the registration")
    rows = [
        _build_row(base_rows[case], _read(_miqcp_path(case)), registration)
        for case in case_order
    ]
    summary = _summary(rows, matrix)
    record = {
        "schema_version": "jabr_nesta_table_v_three_method_comparison_v1",
        "status": "PARTIAL_COMPLETE_SCOPE_WITH_EXPLICIT_OPEN_CERTIFICATES_AND_TIMING_ANOMALIES",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "material_passport": {
            "origin_skill": "experiment-agent",
            "origin_mode": "validate",
            "verification_status": "ANALYZED",
            "version_label": "jabr_table_v_three_method_v1",
        },
        "scope": {
            **base["scope"],
            "methods": [
                "Jabr 2025 MISOCP-NLP outer approximation reproduction",
                "no-PST Method-M Kocuk MISOCP selector master",
                "exact rectangular joint AC-MIQCP",
            ],
            "same_case_order": True,
            "same_original_ac_audit_definition": True,
            "manuscript_modified": False,
        },
        "analysis_registration": _artifact(REGISTRATION),
        "frozen_base_comparison": _artifact(BASE_COMPARISON),
        "frozen_miqcp_matrix": _artifact(MATRIX),
        "source_data_validation": base["source_data_validation"],
        "normalization_rules": registration["normalization_rules"],
        "summary": summary,
        "rows": rows,
        "paper_usable_conclusion": (
            "On the 13 public no-PST cases in the scope of Jabr Table V, the exact joint "
            "AC-MIQCP comparator reached the preregistered global gap tolerance or proved "
            "global infeasibility on 6 cases, whereas the Method-M MISOCP extension supplied "
            "10 global certificates. Across the 11 AC-feasible cases, Method M produced an "
            "independently verified incumbent in all 11 and exact AC-MIQCP in 10; their "
            "verified objectives coincide on 8, Method M is about 0.00564% and 0.1979% "
            "cheaper on case14_ieee and case24_ieee_rts respectively, and MIQCP returned no "
            "incumbent on case30_fsr. Jabr's reproduced MISOCP-NLP OA is much faster on its "
            "native device model, but its OAG is not a global discrete certificate. Thus the "
            "supported Method-M advantage is certificate coverage and incumbent robustness, "
            "not speed; time-limited rows, the case24 MIQCP state mismatch, and solver-time "
            "overruns remain explicitly PARTIAL."
        ),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(output)
    markdown.write_text(_render_markdown(record, digest), encoding="utf-8")
    audit.parent.mkdir(parents=True, exist_ok=True)
    audit.write_text(_render_audit(record), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": record["status"],
                "output": str(output.relative_to(ROOT)),
                "sha256": digest,
                "markdown": str(markdown.relative_to(ROOT)),
                "audit": str(audit.relative_to(ROOT)),
                "summary": summary,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
