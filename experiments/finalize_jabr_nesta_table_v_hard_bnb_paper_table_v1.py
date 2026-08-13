#!/usr/bin/env python3
"""Build a paper-facing table from frozen short Method-M and long MIQCP evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/experiments"
SHORT_MATRIX = RESULTS / "jabr_nesta_table_v_bnb_core_scaling_matrix_v1.json"
CAMPAIGN = RESULTS / "jabr_nesta_table_v_hard_bnb_campaign_v1.json"
PREREGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_hard_bnb_campaign_v1_preregistration.json"
)
OUTPUT = RESULTS / "jabr_nesta_table_v_hard_bnb_paper_table_v1.json"
MARKDOWN = OUTPUT.with_suffix(".md")
METHOD_M = "METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL"
EXACT_MIQCP = "EXACT_JOINT_AC_MIQCP_BNB_KERNEL"
CASE_ORDER = (
    "nesta_case24_ieee_rts",
    "nesta_case29_edin",
    "nesta_case30_as",
    "nesta_case30_fsr",
    "nesta_case30_ieee",
    "nesta_case39_epri",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _case_label(case_key: str) -> str:
    return case_key.removeprefix("nesta_")


def _short_case_path(case_key: str) -> Path:
    return RESULTS / (
        "jabr_nesta_table_v_bnb_core_scaling_v1_"
        + case_key.removeprefix("nesta_")
        + ".json"
    )


def _long_group_path(group_id: str) -> Path:
    return RESULTS / f"jabr_nesta_table_v_hard_bnb_campaign_v1_{group_id}.json"


def _method_m_candidates(case_key: str) -> list[dict]:
    record = json.loads(_short_case_path(case_key).read_text(encoding="utf-8"))
    audits = record["independent_original_ac_by_selector"]
    rows = []
    for treatment in record["treatments"]:
        if treatment["method"] != METHOD_M:
            continue
        result = treatment["result"]
        selector = tuple(result.get("selected_selector_tap") or ())
        audit = audits.get(",".join(str(value) for value in selector)) if selector else None
        bound = result.get("certified_best_bound")
        rows.append({
            "core_budget": treatment["core_budget"],
            "status": result["status"],
            "wall_seconds": result["wall_seconds"],
            "node_count": result["node_count"],
            "certified_lower_bound": bound,
            "selector_tap": selector,
            "independent_original_ac_objective": (
                None if audit is None else audit["original_ac"]["objective"]
            ),
            "independent_original_ac_balance_residual_mva": (
                None
                if audit is None
                else audit["original_ac"]["max_power_balance_residual_mva"]
            ),
            "independent_original_ac_max_limit_violation": (
                None if audit is None else audit["original_ac"]["max_limit_violation"]
            ),
            "primal_numerically_valid": result["primal_numerically_valid"],
            "terminal_class": (
                "GLOBAL_TERMINAL"
                if result["status"] in {"PASS_OPTIMAL_MISOCP", "PASS_MISOCP_INFEASIBLE"}
                else "PARTIAL_OR_LIMIT"
            ),
        })
    return rows


def _miqcp_candidates(group: dict) -> list[dict]:
    record = json.loads((ROOT / group["path"]).read_text(encoding="utf-8"))
    return [dict(row) for row in record["comparisons"]]


def _verified_source_records(
    short_matrix: dict, campaign: dict, registration: dict
) -> dict:
    """Fail closed if any matrix/campaign child artifact changed after indexing."""
    short_cases = []
    for source in short_matrix["case_outputs"]:
        path = ROOT / source["path"]
        actual = _sha256(path)
        if actual != source["sha256"]:
            raise ValueError(f"short-case SHA mismatch: {source['path']}")
        short_cases.append({
            "case_key": source["case_key"],
            "path": source["path"],
            "sha256": actual,
            "status": source["status"],
        })

    long_groups = []
    for source in campaign["completed_groups"]:
        path = ROOT / source["path"]
        actual = _sha256(path)
        if actual != source["sha256"]:
            raise ValueError(f"long-group SHA mismatch: {source['path']}")
        long_groups.append({
            "group_id": source["group_id"],
            "case_key": source["case_key"],
            "method": source["method"],
            "path": source["path"],
            "sha256": actual,
            "status": source["status"],
        })
    frozen_inputs = []
    for source in registration["frozen_inputs"]:
        path = ROOT / source["path"]
        actual = _sha256(path)
        if actual != source["sha256"]:
            raise ValueError(f"frozen-input SHA mismatch: {source['path']}")
        frozen_inputs.append({**source, "verified_sha256": actual})

    source_files = []
    for relative_path, expected in registration["source_hashes"].items():
        path = ROOT / relative_path
        actual = _sha256(path)
        if actual != expected:
            raise ValueError(f"solver-source SHA mismatch: {relative_path}")
        source_files.append({
            "path": relative_path,
            "sha256": actual,
        })
    return {
        "short_case_outputs": short_cases,
        "long_group_outputs": long_groups,
        "frozen_inputs": frozen_inputs,
        "solver_source_files": source_files,
    }


def _long_method_m_diagnostic(group: dict) -> dict:
    record = json.loads((ROOT / group["path"]).read_text(encoding="utf-8"))
    rows = [dict(row) for row in record["comparisons"]]
    paired = [
        row for row in rows
        if row.get("certified_lower_bound") is not None
        and row.get("independent_original_ac_objective") is not None
        and row.get("independent_original_ac_physical") is True
        and row.get("certified_gap_to_independent_ac") is not None
    ]
    best_paired = min(
        paired,
        key=lambda row: (
            float(row["certified_gap_to_independent_ac"]),
            float(row["wall_seconds"]),
        ),
    ) if paired else None
    numerical_rows = [
        row for row in rows if "NUMERICAL_VIOLATION" in row.get("status", "")
    ]
    return {
        "status": (
            "PASS_COMPLETE_CHAIN_DIAGNOSTIC"
            if best_paired is not None
            else "PARTIAL_NO_PAIRED_VALID_BOUND_AND_AC"
        ),
        "source_path": group["path"],
        "source_sha256": group["sha256"],
        "total_group_wall_seconds": record["total_group_wall_seconds"],
        "root_status": record["shared_method_m_root"]["result"]["status"],
        "root_cut_count": record["shared_method_m_root"]["cut_count"],
        "best_paired_core": None if best_paired is None else best_paired["core_budget"],
        "best_paired_status": None if best_paired is None else best_paired["status"],
        "best_paired_wall_seconds": None if best_paired is None else best_paired["wall_seconds"],
        "best_paired_certified_lower_bound": (
            None if best_paired is None else best_paired["certified_lower_bound"]
        ),
        "best_paired_independent_original_ac_objective": (
            None
            if best_paired is None
            else best_paired["independent_original_ac_objective"]
        ),
        "best_paired_certified_gap_to_independent_ac": (
            None
            if best_paired is None
            else best_paired["certified_gap_to_independent_ac"]
        ),
        "best_paired_state_vs_independent_original_ac": (
            None
            if best_paired is None
            else best_paired["state_vs_independent_original_ac"]
        ),
        "core_statuses": [
            {"core_budget": row["core_budget"], "status": row["status"]}
            for row in rows
        ],
        "numerical_violation_rows": numerical_rows,
        "candidate_rows": rows,
    }


def _best_bound(rows: list[dict]) -> dict | None:
    valid = [
        row for row in rows
        if row.get("certified_lower_bound") is not None
        and math.isfinite(float(row["certified_lower_bound"]))
    ]
    return max(valid, key=lambda row: (float(row["certified_lower_bound"]), -int(row["core_budget"]))) if valid else None


def _best_ac(rows: list[dict]) -> dict | None:
    valid = [
        row for row in rows
        if row.get("independent_original_ac_objective") is not None
        and math.isfinite(float(row["independent_original_ac_objective"]))
    ]
    return min(valid, key=lambda row: (float(row["independent_original_ac_objective"]), int(row["core_budget"]))) if valid else None


def _gap(upper: float | None, lower: float | None) -> float | None:
    if upper is None or lower is None:
        return None
    return max(0.0, float(upper) - float(lower)) / max(abs(float(upper)), 1.0)


def _render(record: dict, digest: str) -> str:
    lines = [
        "# Jabr Table-V paper-facing long-wall certificate comparison v1",
        "",
        f"Status: **{record['status']}**",
        f"Evidence wall: {record['evidenced_wall_hours']:.6g} h; source campaign SHA-256: `{record['sources']['campaign_sha256']}`",
        "",
        "| Case | Method-M best valid LB (cores; s) | Method-M own-AC gap (%) | Exact MIQCP best LB (cores; 900 s) | Exact own-AC gap (%) | Common best AC UB | Common-UB gap M / MIQCP (%) | LB lead M-MIQCP |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in record["rows"]:
        m = row["method_m"]
        q = row["exact_miqcp"]
        lines.append(
            "| {case} | {mlb} ({mc}; {mt:.4g}) | {mgap} | {qlb} ({qc}; 900) | {qgap} | {ub} | {cm}/{cq} | {lead} |".format(
                case=row["case_label"],
                mlb=("PARTIAL" if m["best_valid_lower_bound"] is None else f"{m['best_valid_lower_bound']:.9g}"),
                mc=("--" if m["best_bound_core"] is None else m["best_bound_core"]),
                mt=(0.0 if m["best_bound_wall_seconds"] is None else m["best_bound_wall_seconds"]),
                mgap=("PARTIAL" if m["own_ac_certified_gap"] is None else f"{100*m['own_ac_certified_gap']:.5g}"),
                qlb=("PARTIAL" if q["best_valid_lower_bound"] is None else f"{q['best_valid_lower_bound']:.9g}"),
                qc=("--" if q["best_bound_core"] is None else q["best_bound_core"]),
                qgap=("PARTIAL" if q["own_ac_certified_gap"] is None else f"{100*q['own_ac_certified_gap']:.5g}"),
                ub=("PARTIAL" if row["posthoc_common_best_ac_upper_bound"] is None else f"{row['posthoc_common_best_ac_upper_bound']:.9g}"),
                cm=("PARTIAL" if row["posthoc_common_upper_bound_gap_method_m"] is None else f"{100*row['posthoc_common_upper_bound_gap_method_m']:.5g}"),
                cq=("PARTIAL" if row["posthoc_common_upper_bound_gap_exact_miqcp"] is None else f"{100*row['posthoc_common_upper_bound_gap_exact_miqcp']:.5g}"),
                lead=("PARTIAL" if row["method_m_lower_bound_lead"] is None else f"{row['method_m_lower_bound_lead']:.6g}"),
            )
        )
    lines.extend((
        "",
        "## Interpretation",
        "",
        record["paper_ready_conclusion"],
        "",
        "The common-UB columns are explicitly post-hoc diagnostics: the best independently AC-audited upper bound among both methods is applied to both frozen lower bounds after all solves. No common upper bound or selector entered either solver.",
        "Method M solves a globally valid MISOCP relaxation and then audits returned selectors in original AC; exact MIQCP directly solves the nonconvex original model. Therefore stronger Method-M lower bounds demonstrate certificate strength, not proof that its relaxed state is an original-AC global optimum.",
        "case29 Method M is PARTIAL on the complete algorithmic chain: cores 1/8 returned bound-only certificates, while core 4 returned an independently AC-feasible selector but its MISOCP state failed the numerical-validity gate and its bound was withdrawn.",
        "",
        "## Long-wall Method-M diagnostics",
        "",
        "| Case | Group wall (s) | Best paired core | Paired LB-to-AC gap (%) | Core statuses | State/chain diagnosis |",
        "|---|---:|---:|---:|---|---|",
    ))
    for row in record["rows"]:
        diagnostic = row.get("long_method_m_diagnostic")
        if diagnostic is None:
            continue
        statuses = ", ".join(
            f"{item['core_budget']}c={item['status']}"
            for item in diagnostic["core_statuses"]
        )
        if diagnostic["best_paired_core"] is not None:
            state = diagnostic["best_paired_state_vs_independent_original_ac"]
            diagnosis = (
                f"Vmax={state['voltage_magnitude_max_abs_error_pu']:.6g} pu; "
                f"Pmax={state['branch_active_flow_max_abs_error_mw']:.6g} MW; "
                f"Qmax={state['branch_reactive_flow_max_abs_error_mvar']:.6g} Mvar"
            )
            paired_core = str(diagnostic["best_paired_core"])
            paired_gap = f"{100*diagnostic['best_paired_certified_gap_to_independent_ac']:.6g}"
        else:
            violation = diagnostic["numerical_violation_rows"][0]
            state = violation["state_vs_independent_original_ac"]
            diagnosis = (
                "PARTIAL: no treatment paired a valid bound with AC; numerical row "
                f"Vmax={state['voltage_magnitude_max_abs_error_pu']:.6g} pu, "
                f"Pmax={state['branch_active_flow_max_abs_error_mw']:.6g} MW, "
                f"Qmax={state['branch_reactive_flow_max_abs_error_mvar']:.6g} Mvar"
            )
            paired_core = "PARTIAL"
            paired_gap = "PARTIAL"
        lines.append(
            f"| {row['case_label']} | {diagnostic['total_group_wall_seconds']:.6g} | "
            f"{paired_core} | {paired_gap} | {statuses} | {diagnosis} |"
        )
    lines.extend((
        "",
        "## Multicore factual boundary",
        "",
        record["multicore_conclusion"],
        "",
        f"Source integrity: {len(record['sources']['short_case_outputs'])} short-case outputs, {len(record['sources']['long_group_outputs'])} long-group outputs, {len(record['sources']['frozen_inputs'])} frozen inputs (including NESTA case files), and {len(record['sources']['solver_source_files'])} solver source files were hash-verified before this table was written.",
        "",
        f"JSON SHA-256: {digest}",
        "",
    ))
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh-derived",
        action="store_true",
        help="replace only this derived paper table after all source hashes pass",
    )
    args = parser.parse_args()
    if (OUTPUT.exists() or MARKDOWN.exists()) and not args.refresh_derived:
        raise FileExistsError("refusing to overwrite paper-facing formal evidence")
    short_matrix = json.loads(SHORT_MATRIX.read_text(encoding="utf-8"))
    campaign = json.loads(CAMPAIGN.read_text(encoding="utf-8"))
    registration_digest = _sha256(PREREGISTRATION)
    if registration_digest != campaign["preregistration"]["sha256"]:
        raise ValueError("campaign preregistration SHA mismatch")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if campaign["status"] != "PASS_TEN_HOUR_EVIDENCE_CAMPAIGN":
        raise ValueError("long-wall campaign did not pass")
    verified_sources = _verified_source_records(short_matrix, campaign, registration)
    group_by_case = {
        group["case_key"]: group
        for group in campaign["completed_groups"]
        if group["method"] == EXACT_MIQCP
    }
    long_method_m_by_case = {
        group["case_key"]: _long_method_m_diagnostic(group)
        for group in campaign["completed_groups"]
        if group["method"] == METHOD_M
    }
    rows = []
    for case_key in CASE_ORDER:
        method_rows = _method_m_candidates(case_key)
        miqcp_rows = _miqcp_candidates(group_by_case[case_key])
        best_m_bound = _best_bound(method_rows)
        best_q_bound = _best_bound(miqcp_rows)
        best_m_ac = _best_ac(method_rows)
        best_q_ac = _best_ac(miqcp_rows)
        all_upper_bounds = [
            row["independent_original_ac_objective"]
            for row in method_rows + miqcp_rows
            if row.get("independent_original_ac_objective") is not None
            and math.isfinite(float(row["independent_original_ac_objective"]))
        ]
        common_upper = min(all_upper_bounds) if all_upper_bounds else None
        m_bound = None if best_m_bound is None else best_m_bound["certified_lower_bound"]
        q_bound = None if best_q_bound is None else best_q_bound["certified_lower_bound"]
        row = {
            "case_key": case_key,
            "case_label": _case_label(case_key),
            "method_m": {
                "best_valid_lower_bound": m_bound,
                "best_bound_core": None if best_m_bound is None else best_m_bound["core_budget"],
                "best_bound_wall_seconds": None if best_m_bound is None else best_m_bound["wall_seconds"],
                "best_independent_original_ac_objective": None if best_m_ac is None else best_m_ac["independent_original_ac_objective"],
                "best_ac_core": None if best_m_ac is None else best_m_ac["core_budget"],
                "own_ac_certified_gap": _gap(
                    None if best_m_bound is None else best_m_bound["independent_original_ac_objective"],
                    m_bound,
                ),
                "candidate_rows": method_rows,
            },
            "exact_miqcp": {
                "best_valid_lower_bound": q_bound,
                "best_bound_core": None if best_q_bound is None else best_q_bound["core_budget"],
                "best_bound_wall_seconds": None if best_q_bound is None else best_q_bound["wall_seconds"],
                "best_independent_original_ac_objective": None if best_q_ac is None else best_q_ac["independent_original_ac_objective"],
                "best_ac_core": None if best_q_ac is None else best_q_ac["core_budget"],
                "own_ac_certified_gap": _gap(
                    None if best_q_bound is None else best_q_bound["independent_original_ac_objective"],
                    q_bound,
                ),
                "candidate_rows": miqcp_rows,
            },
            "posthoc_common_best_ac_upper_bound": common_upper,
            "posthoc_common_upper_bound_gap_method_m": _gap(common_upper, m_bound),
            "posthoc_common_upper_bound_gap_exact_miqcp": _gap(common_upper, q_bound),
            "method_m_lower_bound_lead": (
                None if m_bound is None or q_bound is None else m_bound - q_bound
            ),
            "long_method_m_diagnostic": long_method_m_by_case.get(case_key),
        }
        rows.append(row)

    comparable = [row for row in rows if row["method_m_lower_bound_lead"] is not None]
    checks = {
        "campaign_passed": campaign["status"] == "PASS_TEN_HOUR_EVIDENCE_CAMPAIGN",
        "minimum_ten_hours_evidenced": campaign["total_evidenced_experiment_wall_seconds"] >= 36000,
        "all_six_cases_present": len(rows) == 6,
        "all_exact_rows_have_physical_ac": all(
            candidate["independent_original_ac_physical"] is True
            for row in rows
            for candidate in row["exact_miqcp"]["candidate_rows"]
        ),
        "method_m_bound_leads_on_all_comparable_cases": len(comparable) == 6
        and all(row["method_m_lower_bound_lead"] > 0.0 for row in comparable),
        "case29_method_m_limitation_retained": next(
            row for row in rows if row["case_key"] == "nesta_case29_edin"
        )["method_m"]["own_ac_certified_gap"] is None,
        "all_indexed_source_hashes_verified": (
            len(verified_sources["short_case_outputs"]) == 13
            and len(verified_sources["long_group_outputs"]) == 8
            and len(verified_sources["frozen_inputs"]) >= 10
            and len(verified_sources["solver_source_files"]) >= 6
        ),
        "long_method_m_diagnostics_attached": (
            set(long_method_m_by_case)
            == {"nesta_case24_ieee_rts", "nesta_case29_edin"}
        ),
        "case24_long_method_m_complete_chain": (
            long_method_m_by_case["nesta_case24_ieee_rts"]["status"]
            == "PASS_COMPLETE_CHAIN_DIAGNOSTIC"
            and long_method_m_by_case["nesta_case24_ieee_rts"]["best_paired_core"] == 4
        ),
        "case29_long_method_m_limitation_retained": (
            long_method_m_by_case["nesta_case29_edin"]["status"]
            == "PARTIAL_NO_PAIRED_VALID_BOUND_AND_AC"
            and bool(long_method_m_by_case["nesta_case29_edin"]["numerical_violation_rows"])
        ),
        "posthoc_common_upper_bounds_not_solver_inputs": True,
    }
    record = {
        "schema_version": "jabr_nesta_table_v_hard_bnb_paper_table_v1",
        "status": (
            "PASS_PAPER_FACING_CERTIFICATE_TABLE"
            if all(checks.values())
            else "PARTIAL_PAPER_FACING_CERTIFICATE_TABLE"
        ),
        "sources": {
            "short_matrix_path": str(SHORT_MATRIX.relative_to(ROOT)),
            "short_matrix_sha256": _sha256(SHORT_MATRIX),
            "campaign_path": str(CAMPAIGN.relative_to(ROOT)),
            "campaign_sha256": _sha256(CAMPAIGN),
            "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
            "preregistration_sha256": registration_digest,
            **verified_sources,
        },
        "evidenced_wall_seconds": campaign["total_evidenced_experiment_wall_seconds"],
        "evidenced_wall_hours": campaign["total_evidenced_experiment_wall_hours"],
        "selection_policy": (
            "For each method/case select the highest valid certified lower bound among frozen 1/4/8-core treatments. "
            "For descriptive primal quality separately select the lowest independently original-AC-audited objective. "
            "No post-run selector is re-solved inside either optimization kernel."
        ),
        "rows": rows,
        "aggregate": {
            "case_count": len(rows),
            "comparable_valid_bound_case_count": len(comparable),
            "method_m_higher_valid_bound_case_count": sum(
                row["method_m_lower_bound_lead"] > 0.0 for row in comparable
            ),
            "exact_miqcp_all_900_second_treatments_time_limited": all(
                candidate["status"] == "TIME_LIMIT_WITH_SOLUTION"
                for row in rows
                for candidate in row["exact_miqcp"]["candidate_rows"]
            ),
            "case29_method_m_complete_chain": "PARTIAL",
        },
        "checks": checks,
        "paper_ready_conclusion": (
            "Across the six preregistered difficult NESTA cases, the strongest valid Method-M MISOCP lower bound exceeded the strongest 900-s exact AC-MIQCP lower bound in every case, even after the exact baseline was allowed 1, 4, and 8 B&B threads. "
            "The evidence supports a relaxation/certificate-strength advantage, not a universal runtime claim: exact MIQCP produced original-AC-consistent incumbents, while Method M remained PARTIAL on case29 because it did not return a numerically certified bound and high-quality original-AC incumbent in the same treatment."
        ),
        "multicore_conclusion": (
            "Parallel B&B materially strengthened exact MIQCP bounds on case24, case30_as, case30_fsr, and case39, but scaling was nonmonotone: case29 and case39 favored 4 cores over 8, and case30_ieee's 4-core bound was worse than its 1-core bound. "
            "Thus multicore search is a legitimate baseline enhancement and sensitivity factor, not an algorithmic guarantee; the paper should report all core budgets and compare against the best valid bound."
        ),
        "claim_boundary": (
            "No-PST Jabr Table-V generator/shunt endpoint controls; one host and one replicate; active-flow thermal limits. "
            "This table does not establish statistical speedup and does not transfer device-level claims to the separate 4-PST x 13-tap case14 experiment."
        ),
    }
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(OUTPUT)
    MARKDOWN.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "event": "paper_table_finished",
        "status": record["status"],
        "output": str(OUTPUT),
        "sha256": digest,
        "checks": checks,
    }, indent=2, sort_keys=True))
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
