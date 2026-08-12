#!/usr/bin/env python3
"""Build the Table-V-scope Jabr MISOCP versus Method-M evidence table."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_misocp_matrix_v1_preregistration.json"
)
RESULTS = {
    "nesta_case3_lmbd": "jabr_nesta_table_v_case3_lmbd_misocp_v2.json",
    "nesta_case4_gs": "jabr_nesta_table_v_case4_gs_misocp_v1.json",
    "nesta_case5_pjm": "jabr_nesta_table_v_case5_pjm_misocp_v1.json",
    "nesta_case6_c": "jabr_nesta_table_v_case6_c_misocp_v1.json",
    "nesta_case6_ww": "jabr_nesta_table_v_case6_ww_misocp_v2.json",
    "nesta_case9_wscc": "jabr_nesta_table_v_case9_wscc_misocp_v2.json",
    "nesta_case14_ieee": "jabr_nesta_table_v_case14_ieee_misocp_v2.json",
    "nesta_case24_ieee_rts": "jabr_nesta_table_v_case24_ieee_rts_misocp_v2.json",
    "nesta_case29_edin": "jabr_nesta_table_v_case29_edin_misocp_v3.json",
    "nesta_case30_as": "jabr_nesta_table_v_case30_as_misocp_v2.json",
    "nesta_case30_fsr": "jabr_nesta_table_v_case30_fsr_misocp_v2.json",
    "nesta_case30_ieee": "jabr_nesta_table_v_case30_ieee_misocp_v2.json",
    "nesta_case39_epri": "jabr_nesta_table_v_case39_epri_misocp_v2.json",
}


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=(
            "results/experiments/"
            "jabr_nesta_table_v_misocp_matrix_v2.json"
        ),
    )
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dig(value: dict | None, *keys):
    for key in keys:
        if value is None or not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def _finite(value):
    return value if isinstance(value, (int, float)) and math.isfinite(value) else None


def _counts_text(counts: dict | None) -> str:
    if counts is None:
        return "NA"
    return "/".join(
        str(counts.get(key, "NA"))
        for key in (
            "generators_off",
            "capacitors_connected",
            "inductors_connected",
        )
    )


def _metric(audit: dict | None, key: str):
    return _finite(_dig(audit, key))


def _row(case_key: str, path: Path, record: dict) -> dict:
    method = record["method_m"]
    incumbent = method.get("incumbent")
    jabr = record["jabr_misocp_oa"]
    execution = _dig(jabr, "execution", "raw", "oa_result")
    jabr_audit = jabr.get("independent_original_ac_audit")
    method_ac = _dig(incumbent, "original_ac")
    jabr_ac = _dig(jabr_audit, "original_ac")
    method_state = _dig(incumbent, "relaxation_vs_original_ac")
    jabr_state = _dig(jabr_audit, "fixed_nlp_vs_original_ac")
    enumeration = record["independent_small_space_enumeration"]
    return {
        "case": case_key.removeprefix("nesta_case"),
        "case_key": case_key,
        "status": record["status"],
        "buses": record["model_dimensions"]["buses"],
        "configurations": record["model_dimensions"][
            "cartesian_configurations"
        ],
        "paper_row_status": _dig(jabr, "paper_row_match", "status"),
        "paper_expected": _dig(jabr, "paper_row_match", "expected"),
        "jabr": {
            "status": _dig(execution, "status"),
            "fixed_nlp_objective": _finite(
                _dig(execution, "fixed_nlp_objective")
            ),
            "original_ac_objective": _finite(_dig(jabr_ac, "objective")),
            "counts": _dig(jabr_audit, "counts"),
            "iterations": _dig(execution, "iterations"),
            "reported_oag_percent": _finite(
                _dig(execution, "reported_oag_percent")
            ),
            "master_nodes": _finite(
                _dig(jabr_audit, "total_master_node_count")
            ),
            "algorithm_runtime_seconds": _finite(
                _dig(execution, "runtime_seconds_excluding_relaxation_audit")
            ),
            "pipeline_runtime_seconds": _finite(
                _dig(jabr, "execution", "wall_seconds_including_relaxation_audit")
            ),
            "ac_status": _dig(jabr_ac, "status"),
            "ac_balance_residual_mva": _finite(
                _dig(jabr_ac, "max_power_balance_residual_mva")
            ),
            "ac_limit_violation": _finite(
                _dig(jabr_ac, "max_limit_violation")
            ),
            "voltage_max_error_pu": _metric(
                jabr_state, "voltage_magnitude_max_abs_error_pu"
            ),
            "voltage_rmse_pu": _metric(
                jabr_state, "voltage_magnitude_rmse_pu"
            ),
            "branch_p_max_error_mw": _metric(
                jabr_state, "branch_active_flow_max_abs_error_mw"
            ),
            "branch_p_rmse_mw": _metric(
                jabr_state, "branch_active_flow_rmse_mw"
            ),
            "branch_q_max_error_mvar": _metric(
                jabr_state, "branch_reactive_flow_max_abs_error_mvar"
            ),
            "branch_q_rmse_mvar": _metric(
                jabr_state, "branch_reactive_flow_rmse_mvar"
            ),
            "certificate": "PARTIAL_HEURISTIC_OA_NO_GLOBAL_DISCRETE_GUARANTEE",
        },
        "method_m": {
            "original_ac_objective": _finite(_dig(method_ac, "objective")),
            "counts": _dig(incumbent, "counts"),
            "certified_lower_bound": _finite(method.get("global_lower_bound")),
            "certified_gap_percent": (
                None
                if _finite(method.get("relative_gap")) is None
                else 100.0 * method["relative_gap"]
            ),
            "certificate": method["certificate_status"],
            "termination": method["termination_reason"],
            "visited_configurations": method["visited_configuration_count"],
            "misocp_nodes": _finite(method["total_misocp_node_count"]),
            "pipeline_runtime_seconds": _finite(method["wall_seconds"]),
            "ac_status": _dig(method_ac, "status"),
            "ac_balance_residual_mva": _finite(
                _dig(method_ac, "max_power_balance_residual_mva")
            ),
            "ac_limit_violation": _finite(
                _dig(method_ac, "max_limit_violation")
            ),
            "voltage_max_error_pu": _metric(
                method_state, "voltage_magnitude_max_abs_error_pu"
            ),
            "voltage_rmse_pu": _metric(
                method_state, "voltage_magnitude_rmse_pu"
            ),
            "branch_p_max_error_mw": _metric(
                method_state, "branch_active_flow_max_abs_error_mw"
            ),
            "branch_p_rmse_mw": _metric(
                method_state, "branch_active_flow_rmse_mw"
            ),
            "branch_q_max_error_mvar": _metric(
                method_state, "branch_reactive_flow_max_abs_error_mvar"
            ),
            "branch_q_rmse_mvar": _metric(
                method_state, "branch_reactive_flow_rmse_mvar"
            ),
        },
        "relative_economic_difference_percent": (
            None
            if _finite(
                _dig(
                    record,
                    "comparison",
                    "relative_economic_difference_method_m_minus_jabr",
                )
            )
            is None
            else 100.0
            * record["comparison"][
                "relative_economic_difference_method_m_minus_jabr"
            ]
        ),
        "enumeration": {
            "status": enumeration["status"],
            "visited": enumeration["visited"],
            "best_objective": _finite(_dig(enumeration, "best", "objective")),
        },
        "result_artifact": {
            "path": str(path.relative_to(ROOT)),
            "sha256": _sha256(path),
        },
    }


def _fmt(value, digits: int = 6) -> str:
    if value is None:
        return "NA"
    if isinstance(value, float):
        return f"{value:.{digits}g}"
    return str(value)


def _markdown(record: dict) -> str:
    rows = record["rows"]
    lines = [
        "# Jabr Table-V-scope MISOCP comparison matrix v2",
        "",
        "This uses the 13-instance scope and row order of Jabr Table V, but "
        "compares the requested MISOCP methods: Jabr's Table-III MISOCP--NLP "
        "OA and the no-PST Method-M portability extension. The Table-V MILP "
        "comparator is deliberately not run.",
        "",
        "GO/CC/LC means generators off / capacitors connected / inductors "
        "connected. Every feasible row is independently re-solved by the same "
        "original nonconvex AC model.",
        "",
        "| Case | Configs | Jabr AC obj. | Jabr GO/CC/LC | It. | OAG % | "
        "Method M AC obj. | M GO/CC/LC | Certified LB | Gap % | M cert. | "
        "Visited | Paper row |",
        "|---|---:|---:|---|---:|---:|---:|---|---:|---:|---|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| {case} | {configs} | {jo} | {jc} | {ji} | {jg} | {mo} | "
            "{mc} | {lb} | {mg} | {cert} | {visits} | {paper} |".format(
                case=row["case"],
                configs=row["configurations"],
                jo=_fmt(row["jabr"]["original_ac_objective"]),
                jc=_counts_text(row["jabr"]["counts"]),
                ji=_fmt(row["jabr"]["iterations"]),
                jg=_fmt(row["jabr"]["reported_oag_percent"]),
                mo=_fmt(row["method_m"]["original_ac_objective"]),
                mc=_counts_text(row["method_m"]["counts"]),
                lb=_fmt(row["method_m"]["certified_lower_bound"]),
                mg=_fmt(row["method_m"]["certified_gap_percent"]),
                cert=row["method_m"]["certificate"],
                visits=row["method_m"]["visited_configurations"],
                paper=row["paper_row_status"],
            )
        )
    lines.extend(
        [
            "",
            "## Independent AC and relaxation-state audit",
            "",
            "| Case | Method | AC residual MVA | Limit violation | V max/RMSE pu | "
            "P max/RMSE MW | Q max/RMSE Mvar | Runtime s | Nodes |",
            "|---|---|---:|---:|---|---|---|---:|---:|",
        ]
    )
    for row in rows:
        for method_name, label in (("jabr", "Jabr"), ("method_m", "Method M")):
            method = row[method_name]
            nodes = method.get("master_nodes", method.get("misocp_nodes"))
            lines.append(
                "| {case} | {label} | {res} | {lim} | {vmax}/{vrmse} | "
                "{pmax}/{prmse} | {qmax}/{qrmse} | {wall} | {nodes} |".format(
                    case=row["case"],
                    label=label,
                    res=_fmt(method["ac_balance_residual_mva"], 4),
                    lim=_fmt(method["ac_limit_violation"], 4),
                    vmax=_fmt(method["voltage_max_error_pu"], 4),
                    vrmse=_fmt(method["voltage_rmse_pu"], 4),
                    pmax=_fmt(method["branch_p_max_error_mw"], 4),
                    prmse=_fmt(method["branch_p_rmse_mw"], 4),
                    qmax=_fmt(method["branch_q_max_error_mvar"], 4),
                    qrmse=_fmt(method["branch_q_rmse_mvar"], 4),
                    wall=_fmt(method["pipeline_runtime_seconds"], 5),
                    nodes=_fmt(nodes, 5),
                )
            )
    summary = record["summary"]
    lines.extend(
        [
            "",
            "## Evidence boundary",
            "",
            f"- Complete case artifacts: {summary['complete_case_artifacts']}/13.",
            f"- Independently AC-verified feasible comparisons: "
            f"{summary['ac_verified_feasible_comparisons']}.",
            f"- Both-method infeasible agreements: "
            f"{summary['both_method_infeasible_agreements']}.",
            f"- Method-M global certificates: {summary['method_m_global_certificates']}/13.",
            f"- Complete small-space enumerations: "
            f"{summary['complete_enumerations']}.",
            f"- Exact paper-row reproductions: {summary['paper_row_matches']}/13; "
            f"all mismatches remain explicitly PARTIAL.",
            "- Jabr OAG is a selected-configuration model-consistency metric, "
            "not a global discrete optimality certificate.",
            "- Method M here is a no-PST portability extension with a Kocuk "
            "MISOCP selector master; it is not the strict PST Luo two-stage "
            "certificate, so that transfer remains PARTIAL by construction.",
            "- Runtimes are factual single-thread measurements collected under "
            "concurrent case execution and are not used for speed claims.",
            "",
            "## Non-overstated conclusion",
            "",
            record["paper_ready_conclusion"],
            "",
            f"JSON SHA-256: {record['self_sha256_placeholder']}",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    args = _args()
    output = (ROOT / args.output).resolve()
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite formal matrix evidence")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    rows = []
    for case_key in registration["case_order"]:
        path = ROOT / "results/experiments" / RESULTS[case_key]
        if not path.is_file():
            raise FileNotFoundError(path)
        case = json.loads(path.read_text(encoding="utf-8"))
        if case["case_key"] != case_key:
            raise ValueError(f"case identity mismatch: {path}")
        rows.append(_row(case_key, path, case))

    feasible = [
        row for row in rows if row["status"] == "PASS_REAL_CASE_COMPARISON"
    ]
    infeasible = [
        row
        for row in rows
        if row["status"] == "PASS_BOTH_METHODS_AGREE_INFEASIBLE"
    ]
    certificates = sum(
        row["method_m"]["certificate"]
        in {"PASS_GLOBAL_OPTIMUM", "PASS_GLOBAL_INFEASIBLE"}
        for row in rows
    )
    paper_matches = sum(
        str(row["paper_row_status"]).startswith("PASS") for row in rows
    )
    enumeration_matches = sum(
        row["enumeration"]["status"]
        == "PASS_COMPLETE_GLOBAL_ENUMERATION"
        for row in rows
    )
    economic_differences = [
        abs(row["relative_economic_difference_percent"])
        for row in feasible
        if row["relative_economic_difference_percent"] is not None
    ]
    summary = {
        "complete_case_artifacts": len(rows),
        "ac_verified_feasible_comparisons": len(feasible),
        "both_method_infeasible_agreements": len(infeasible),
        "method_m_global_certificates": certificates,
        "complete_enumerations": enumeration_matches,
        "paper_row_matches": paper_matches,
        "maximum_absolute_economic_difference_percent": (
            max(economic_differences) if economic_differences else None
        ),
    }
    conclusion = (
        "Across the frozen 13-case public scope, the comparison establishes "
        f"{len(feasible)} independently AC-verified feasible comparisons and "
        f"{len(infeasible)} matched infeasibility results. Method M closes "
        f"{certificates} cases globally under its stated conic model and "
        f"{enumeration_matches} small cases additionally have exhaustive "
        "original-AC verification. Economic differences are reported rather "
        "than presumed; any unresolved certificate or paper-row discrepancy "
        "is PARTIAL. These results test portability and certificate strength "
        "on Jabr's native generator/shunt model, not superiority of the strict "
        "PST decomposition or runtime dominance."
    )
    record = {
        "schema_version": "jabr_nesta_table_v_misocp_matrix_v2",
        "status": (
            "PASS_COMPLETE_TABLE_V_SCOPE"
            if len(rows) == 13 and len(feasible) + len(infeasible) == 13
            else "PARTIAL_TABLE_V_SCOPE"
        ),
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "scope_note": (
            "Jabr Table-V case scope and order; requested MISOCP comparator "
            "from Table III, not Table-V MILP timing columns"
        ),
        "summary": summary,
        "rows": rows,
        "paper_ready_conclusion": conclusion,
        "preregistration": {
            "path": str(PREREGISTRATION.relative_to(ROOT)),
            "sha256": _sha256(PREREGISTRATION),
        },
        "self_sha256_placeholder": "SEE_MARKDOWN_FOOTER_AFTER_JSON_WRITE",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(output)
    markdown.write_text(
        _markdown({**record, "self_sha256_placeholder": digest}),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": record["status"],
                "summary": summary,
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
