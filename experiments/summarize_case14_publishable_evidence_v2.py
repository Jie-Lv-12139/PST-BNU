#!/usr/bin/env python3
"""Synthesize the frozen case14 literature-comparison evidence.

This is a deterministic postprocessor.  It does not invoke an optimizer and it
refuses source artifacts whose SHA-256 digest differs from the reviewed runs.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results/experiments/case14_publishable_evidence_synthesis_v2.json"
REPORT = OUTPUT.with_suffix(".md")

SOURCES = {
    "literature_comparison": (
        ROOT / "results/experiments/case14_literature_comparison_v2.json",
        "1e2d0747493236fd1c868950669f1fccd6230771fcb01f50ce56345fb93bb974",
    ),
    "jabr_extended_comparison": (
        ROOT / "results/experiments/case14_jabr_extended_comparison_v1.json",
        "a4ead3601b87b09bd1064317205130725cebad41f4e8c8c4fa0f7e82a3dcbebc",
    ),
    "extended_miqcp": (
        ROOT / "results/experiments/case14_extended_miqcp_v1.json",
        "be808c12e87656e13e58bfffafdb876c2808081b4b67dd7dbb59f0f03c4e1356",
    ),
    "root_conflict_formal": (
        ROOT / "results/experiments/case14_root_conflict_10m_formal_v1.json",
        "8d0f8a9833171eff56fb25aa20631a993b3e18e4f719fb5ffc217aca3f85a6c0",
    ),
    "root_conflict_preregistration": (
        ROOT / "experiments/case14_root_conflict_10m_formal_v1_preregistration.json",
        "6680c7a3d2601de103387c6cbc217d9a8c684724e2d9796ebadfef661dc59825",
    ),
    "root_conflict_checkpoint": (
        ROOT
        / "results/experiments/case14_root_conflict_10m_formal_v1_benchmark_checkpoint.json",
        "ed5c96a3dddb5018597100c6f30408d58e53234d1329e816b908fe751dcfed76",
    ),
    "root_conflict_control": (
        ROOT
        / "results/experiments/case14_root_feasibility_cut_10m_no_root_control_v1.json",
        "809d24314b4f6bc3356eadc9b6e1f12b91fdcde987d93e26ef0a5b4c3d4279c1",
    ),
    "literature_audit": (
        ROOT / "docs/reviews/2026-08-08-case14-literature-comparison-audit.md",
        "8a848d1e6755c3be6c36c02e5c09cdb01e3415400f021dc05f28fcbb6696130c",
    ),
    "jabr_audit": (
        ROOT / "docs/reviews/2026-08-08-case14-jabr-extended-comparison-audit.md",
        "b9824654deedd02454b77e092504231a82b2834bbc817bf875be02b155b9fd22",
    ),
    "network": (
        ROOT / "data/pglib/v23.07/pglib_opf_case14_ieee.m",
        "bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106",
    ),
    "scenario": (
        ROOT
        / "experiments/case14_13tap_zero_infeasible_restoration_formal_scenario_v1.json",
        "43abe411714dea357059443c4633e41baf9f328e6458fd9b09a86261e88c71fd",
    ),
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_json(name: str) -> dict:
    path, expected = SOURCES[name]
    actual = _sha256(path)
    if actual != expected:
        raise ValueError(
            f"source drift for {path.relative_to(ROOT)}: {actual} != {expected}"
        )
    return json.loads(path.read_text(encoding="utf-8"))


def _source_manifest() -> dict[str, dict[str, str]]:
    return {
        name: {
            "path": str(path.relative_to(ROOT)),
            "sha256": expected,
        }
        for name, (path, expected) in SOURCES.items()
    }


def _row(rows: list[dict], prefix: str) -> dict:
    matches = [item for item in rows if item["method"].startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one row beginning {prefix!r}, got {len(matches)}")
    return matches[0]


def build_record() -> dict:
    literature = _read_json("literature_comparison")
    extended = _read_json("jabr_extended_comparison")
    extended_miqcp = _read_json("extended_miqcp")
    conflict = _read_json("root_conflict_formal")
    conflict_preregistration = _read_json("root_conflict_preregistration")
    _read_json("root_conflict_checkpoint")
    control = _read_json("root_conflict_control")

    group_a_m = _row(literature["paper_ready_rows"], "Strict Kocuk-Luo M")
    chowdhury = _row(
        literature["paper_ready_rows"],
        "Chowdhury cyclic-envelope",
    )
    extended_m = _row(
        extended["paper_ready_rows"],
        "Strict Kocuk--Luo M",
    )
    jabr = _row(
        extended["paper_ready_rows"],
        "Jabr 2025 MISOCP--NLP OA",
    )
    miqcp = _row(
        extended["paper_ready_rows"],
        "Exact factorized discrete AC-MIQCP",
    )
    conflict_benchmark = conflict["benchmark"]
    conflict_row = conflict_benchmark["rows"][0]
    conflict_checks = conflict["checks"]

    economic_tie = math.isclose(
        extended_m["independent_original_ac_objective"],
        miqcp["independent_original_ac_objective"],
        rel_tol=1e-10,
        abs_tol=1e-7,
    )
    root_control_identity = (
        conflict["matched_control"]["sha256"]
        == SOURCES["root_conflict_control"][1]
        and conflict["matched_control"]["tap_vector"]
        == control["benchmark"]["rows"][0]["tap_vector"]
    )
    root_source_freeze = all(
        _sha256(ROOT / item["path"]) == item["sha256"]
        for item in conflict_preregistration["source_freeze"]
    )
    checks = {
        "two_primary_solver_backed_groups_complete": (
            literature["completion_classification"] == "COMPLETE"
            and extended["completion_classification"] == "COMPLETE"
        ),
        "same_frozen_meshed_case14": (
            conflict_benchmark["case"] == "pglib_opf_case14_ieee"
            and conflict_benchmark["pst_on_cycle"]
            and conflict_benchmark["pst_branch_indices"] == [0, 2, 5, 9]
        ),
        "four_psts_thirteen_taps_zero_direct_cost": (
            conflict_benchmark["pst_count"] == 4
            and all(
                len(domain) == 13 for domain in conflict_benchmark["tap_domains"]
            )
            and conflict_benchmark["tap_steps_deg"] == [2.5, 2.5, 2.5, 2.5]
            and conflict_benchmark["direct_tap_cost"] == 0.0
            and conflict_row["cartesian_tap_vector_count"] == 28_561
        ),
        "group_a_independent_original_ac_attempted": (
            group_a_m["independent_original_ac_status"] == "OPTIMAL"
            and chowdhury["independent_original_ac_status"] == "INFEASIBLE"
        ),
        "group_b_independent_original_ac_evidence": (
            extended_m["independent_original_ac_status"] == "OPTIMAL"
            and jabr["independent_original_ac_status"] == "NA_NO_OA_INCUMBENT"
            and jabr["infeasible_ac_subproblem_count"] == 20
            and miqcp["independent_original_ac_status"] == "OPTIMAL"
        ),
        "method_m_material_ac_consistency_advantage": (
            group_a_m["independent_original_ac_status"] == "OPTIMAL"
            and chowdhury["independent_original_ac_status"] == "INFEASIBLE"
            and extended_m["independent_original_ac_status"] == "OPTIMAL"
            and jabr["feasible_ac_subproblem_count"] == 0
            and extended["checks"]["method_m_certificate_chain"]
        ),
        "extended_miqcp_supersedes_900s_economy_claim": (
            economic_tie
            and extended_miqcp["result"]["gap_percent"]
            == miqcp["global_gap_percent"]
            and extended["superseded_claims"][0]["status"]
            == "SUPERSEDED_BY_EXTENDED_BUDGET_RESULT"
        ),
        "root_conflict_selector_certificate_valid": (
            conflict["status"] == "COMPLETE_ROOT_CONFLICT_10M_COMPARISON"
            and conflict_checks["conflict_cut_entered_master"]
            and conflict_checks["strictly_stronger_than_no_good"]
            and conflict_checks["selector_geometry"] == "PASS"
            and conflict["root_conflict_effect"]["excluded_pure_selectors"] == 12
        ),
        "root_conflict_matched_control_identity": root_control_identity,
        "root_conflict_preregistration_and_source_freeze_match": (
            conflict["preregistration_sha256"]
            == SOURCES["root_conflict_preregistration"][1]
            and conflict["benchmark_checkpoint_sha256"]
            == SOURCES["root_conflict_checkpoint"][1]
            and root_source_freeze
        ),
        "all_reported_incumbents_original_ac_checked": (
            conflict_checks["independent_original_ac"] == "PASS"
            and conflict_checks["matched_control_original_ac"] == "PASS"
        ),
        "information_firewall_preserved": (
            literature["checks"]["no_cartesian_truth_entered_proposed_master"]
            and extended["checks"]["no_cartesian_truth_materialized"]
            and not conflict_checks["full_cartesian_truth_entered_active_path"]
        ),
        "root_conflict_performance_nonbenefit_disclosed": (
            not conflict_checks["material_bound_improvement"]
            and conflict["comparison"]["lower_bound_delta"] < 0.0
            and conflict["comparison"]["gap_delta_percentage_points"] > 0.0
        ),
    }

    overall_status = (
        "COMPLETE_CASE14_PUBLISHABLE_EVIDENCE"
        if all(checks.values())
        else "PARTIAL_CASE14_PUBLISHABLE_EVIDENCE"
    )
    group_a_conclusion = (
        "The strengthened Chowdhury cyclic-envelope MISOCP reported a "
        "0.0001115% solver gap and 2.29e-9 maximum SOC slack, but its selected "
        "tap was infeasible in the independent original-AC problem and had a "
        "4.17-degree recovered cycle residual. Method M returned an "
        "independently AC-feasible incumbent with cost 3259.3033072. This is "
        "evidence of an AC-consistency advantage on the frozen instance, not a "
        "speed or global-gap advantage."
    )
    group_b_conclusion = (
        "The disclosed Jabr OA PST structural adaptation completed 20 "
        "solver-backed master/AC iterations but obtained no AC-feasible "
        "subproblem, so its incumbent, OAG, and AC-state errors remain NA. "
        "Method M and the 3600-second exact AC-MIQCP both returned "
        "independently AC-feasible cost 3259.3033072 and cycle-space-equivalent "
        "taps. MIQCP retained the stronger lower bound and smaller open global "
        "interval. The defensible M advantage is reliable AC-feasible incumbent "
        "production plus its explicit certificate chain, not economy over "
        "extended MIQCP."
    )
    conflict_conclusion = conflict["paper_usable_conclusion"]

    return {
        "schema_version": "case14_publishable_evidence_synthesis_v2",
        "status": overall_status,
        "completion_classification": "COMPLETE",
        "metric_completeness": "PARTIAL",
        "evidence_date": "2026-08-09",
        "material_passport": {
            "origin_skill": "academic-research-suite/experiment-agent",
            "origin_mode": "validate",
            "verification_status": "ANALYZED",
            "version_label": "case14_publishable_evidence_synthesis_v2",
            "artifact_integrity": "SHA256_PINNED_AND_EXECUTABLE_TESTED",
            "solver_backed": True,
            "manual_edits_to_solver_results": False,
        },
        "scope": {
            "claim_population": "one preregistered meshed IEEE 14-bus PST stress instance",
            "network": "PGLib-OPF v23.07 pglib_opf_case14_ieee",
            "scenario": "case14_restoration_seed2026073001_draw0000",
            "scenario_load_multiplier": 1.1700000000000004,
            "pst_branch_indices": [0, 2, 5, 9],
            "pst_endpoints": [[1, 2], [2, 3], [3, 4], [5, 6]],
            "all_psts_on_cycles": True,
            "tap_indices_per_pst": list(range(-6, 7)),
            "tap_step_degrees": 2.5,
            "tap_range_degrees": [-15.0, 15.0],
            "direct_tap_cost": 0.0,
            "factorized_selector_binary_count": 52,
            "cartesian_size_metadata_only": 28_561,
        },
        "metric_definitions": {
            "independent_original_ac": (
                "fresh fixed-tap nonconvex original-AC optimization at each "
                "reported incumbent or selected baseline tap"
            ),
            "voltage_errors": (
                "maximum absolute error and RMSE of voltage magnitudes in p.u. "
                "against the independent original-AC state at the same tap"
            ),
            "branch_p_q_errors": (
                "maximum absolute error and RMSE after concatenating both directed "
                "ends of every branch; P in MW and Q in Mvar"
            ),
            "ac_balance_residual": (
                "maximum original-AC nodal power-balance residual in MVA"
            ),
            "reported_gap": (
                "100*(upper_bound-lower_bound)/abs(upper_bound) for methods with a "
                "valid global interval; Jabr OAG is kept separate and remains NA"
            ),
            "runtime": (
                "observed wall time only; formulations and budgets differ, so no "
                "speed ranking is inferred"
            ),
        },
        "literature_mapping": {
            "chowdhury_2024": {
                "citation": (
                    "Chowdhury, Kamalasadan, and Paudyal, IEEE Transactions on "
                    "Power Systems, DOI 10.1109/TPWRS.2023.3247891"
                ),
                "mapping": "strengthened cyclic-envelope SOCP/MISOCP adaptation",
                "boundary": (
                    "The source is continuous transmission OPF and leaves "
                    "mixed-integer OPF to future work; the PST one-hot disjunction "
                    "is a disclosed adaptation."
                ),
            },
            "jabr_2025": {
                "citation": (
                    "Jabr, IEEE Transactions on Power Systems 40(2), 1943-1954, "
                    "DOI 10.1109/TPWRS.2024.3442088"
                ),
                "mapping": "MISOCP-NLP OA structural adaptation with no-good cuts",
                "boundary": (
                    "The source discrete devices are generators and switched "
                    "banks, not PSTs; multiplier-scaled IPOPT cuts are not "
                    "solver-equivalent to the disclosed fixed-penalty transfer."
                ),
            },
            "hayward_2026": {
                "citation": (
                    "Hayward et al., IEEE Transactions on Smart Grid 17(1), "
                    "161-177, DOI 10.1109/TSG.2025.3628489"
                ),
                "experimental_status": "NOT_TRANSPLANTED_FAIRNESS_BOUNDARY",
                "boundary": (
                    "Three-phase distribution SHT placement, converter physics, "
                    "multi-period NPV, and investment decisions are not "
                    "device/network/objective-equivalent to zero-cost operational "
                    "transmission PST taps; exact AC-MIQCP is the fair Group B "
                    "operational benchmark."
                ),
            },
        },
        "primary_groups": [
            {
                "group": "A",
                "comparison": "Strict Kocuk-Luo M versus strengthened Chowdhury cyclic-envelope MISOCP",
                "rows": [group_a_m, chowdhury],
                "independent_original_ac": "ATTEMPTED_FOR_EVERY_SELECTED_TAP",
                "conclusion": group_a_conclusion,
            },
            {
                "group": "B",
                "comparison": "Strict Kocuk-Luo M versus Jabr OA PST transfer with exact AC-MIQCP operational reference",
                "rows": [extended_m, jabr, miqcp],
                "independent_original_ac": (
                    "M_AND_MIQCP_INCUMBENTS_CHECKED;_ALL_20_JABR_SELECTED_TAPS_AC_INFEASIBLE"
                ),
                "tap_cycle_space_equivalence": extended[
                    "tap_cycle_space_equivalence"
                ],
                "conclusion": group_b_conclusion,
            },
        ],
        "supplemental_root_conflict": {
            "status": "COMPLETE_VALIDITY_NEGATIVE_PERFORMANCE_EFFECT",
            "method_row": conflict_row,
            "matched_control": conflict["matched_control"],
            "comparison": conflict["comparison"],
            "certificate_effect": {
                "attempts": conflict["root_conflict_effect"]["attempted"],
                "accepted_cuts": conflict["root_conflict_effect"]["accepted"],
                "certified_completions": conflict["root_conflict_effect"]
                ["certified_completions"],
                "excluded_pure_selectors": conflict["root_conflict_effect"]
                ["excluded_pure_selectors"],
                "cartesian_vectors_checked_post_run": conflict[
                    "root_conflict_effect"
                ]["selector_coverage"]["cartesian_vectors_checked_post_run"],
                "selector_geometry_status": conflict["root_conflict_effect"]
                ["selector_coverage"]["audit_status"],
            },
            "independent_original_ac": conflict["independent_original_ac"],
            "conclusion": conflict_conclusion,
        },
        "checks": checks,
        "partial_items": [
            {
                "item": "method M global discrete optimality",
                "status": "PARTIAL_NONZERO_INTERVAL",
                "evidence": "27.0511112% reported interval in the fresh extended run",
            },
            {
                "item": "extended AC-MIQCP global discrete optimality",
                "status": "PARTIAL_NONZERO_INTERVAL",
                "evidence": "21.6321269% reported interval after 3600 seconds",
            },
            {
                "item": "Chowdhury selected-tap AC state errors",
                "status": "PARTIAL_AC_INFEASIBLE",
                "evidence": "no feasible original-AC state exists at the selected tap",
            },
            {
                "item": "Jabr OA incumbent, OAG, and AC state errors",
                "status": "PARTIAL_NO_OA_INCUMBENT",
                "evidence": "0 of 20 fixed-tap original-AC subproblems were feasible",
            },
            {
                "item": "Jabr source reproduction fidelity",
                "status": "PARTIAL_STRUCTURAL_ADAPTATION",
                "evidence": "device and multiplier/solver mappings are not verbatim",
            },
            {
                "item": "exact MIQCP distinct complete tap visits",
                "status": "PARTIAL_NOT_EXPOSED_BY_SOLVER",
                "evidence": "217232 nodes and 5 incumbents are reported without relabeling them as tap visits",
            },
            {
                "item": "root conflict finite-budget performance advantage",
                "status": "PARTIAL_NO_MATERIAL_IMPROVEMENT",
                "evidence": (
                    "LB delta -0.0093577 and gap delta +0.0002704 percentage points "
                    "against the matched 600-second no-conflict control"
                ),
            },
            {
                "item": "population-level generalization",
                "status": "PARTIAL_SINGLE_FROZEN_INSTANCE",
                "evidence": "all primary claims are limited to one preregistered stress scenario",
            },
        ],
        "claim_boundary": {
            "supported": [
                "AC-consistency advantage over the two disclosed relaxation/OA transfers on this frozen instance",
                "independently AC-feasible incumbent production by M and exact AC-MIQCP",
                "explicit strict/integrated/branching certificate chain for M",
                "exact selector coverage of the generalized root conflict cuts",
                "factual objectives, bounds, gaps, residuals, visits/nodes, and runtimes",
            ],
            "not_supported": [
                "speed superiority",
                "global discrete optimality",
                "global-gap superiority of M over MIQCP",
                "economic superiority of M over the extended MIQCP",
                "unique raw-tap optimality where cycle-space equivalence applies",
                "performance benefit from the root conflict cut",
                "population-level superiority beyond the frozen case14 stress instance",
            ],
        },
        "paper_usable_conclusions": {
            "group_a": group_a_conclusion,
            "group_b": group_b_conclusion,
            "root_conflict_supplement": conflict_conclusion,
            "overall": (
                "Across two preregistered, solver-backed comparison groups on the "
                "same meshed IEEE 14-bus four-PST instance, method M consistently "
                "produced an independently original-AC-feasible incumbent and "
                "retained its explicit certificate chain, whereas the strengthened "
                "Chowdhury adaptation selected an AC-infeasible tap and the disclosed "
                "Jabr OA transfer found no feasible AC subproblem in 20 iterations. "
                "The extended exact AC-MIQCP matched M's AC cost with a cycle-space-"
                "equivalent tap and supplied the stronger lower bound. Therefore the "
                "publishable advantage is narrow AC consistency and certificate "
                "transparency, not speed, economy over MIQCP, or closed global "
                "optimality."
            ),
        },
        "source_manifest": _source_manifest(),
        "paper_files_modified_by_this_synthesis": [],
    }


def _format_number(value: object, digits: int = 10) -> str:
    if value is None:
        return "NA"
    if isinstance(value, float):
        return f"{value:.{digits}g}"
    return str(value)


def _render(record: dict, digest: str) -> str:
    group_a, group_b = record["primary_groups"]
    rows = [
        *(("A", row) for row in group_a["rows"]),
        *(("B", row) for row in group_b["rows"]),
    ]
    table_lines = [
        "| Group | Method | Tap | Original AC | AC objective | Lower bound | Gap/OAG | Visits/nodes | Time (s) |",
        "|---|---|---:|---|---:|---:|---:|---|---:|",
    ]
    ac_table_lines = [
        "| Group | Method | V max / RMSE (p.u.) | P max / RMSE (MW) | Q max / RMSE (Mvar) | AC residual (MVA) |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for group, row in rows:
        tap = "NA" if row["tap_vector"] is None else str(tuple(row["tap_vector"]))
        gap = row.get("global_gap_percent", row.get("gap_percent"))
        if gap is None:
            gap = row.get("oag_percent")
        visits = row.get("distinct_complete_tap_vectors_visited")
        if visits is not None:
            work = f"{visits} complete taps"
        elif row.get("solver_node_count") is not None:
            work = (
                f"{int(row['solver_node_count'])} nodes / "
                f"{row.get('solver_solution_count', 'NA')} incumbents"
            )
        else:
            work = "PARTIAL_NOT_EXPOSED"
        table_lines.append(
            "| {group} | {method} | `{tap}` | {ac} | {objective} | {lower} | {gap} | {work} | {wall} |".format(
                group=group,
                method=row["method"],
                tap=tap,
                ac=row["independent_original_ac_status"],
                objective=_format_number(row["independent_original_ac_objective"]),
                lower=_format_number(row["lower_bound"]),
                gap="NA" if gap is None else f"{gap:.6g}%",
                work=work,
                wall=_format_number(row["wall_seconds"]),
            )
        )
        voltage = (
            "NA"
            if row["voltage_max_abs_error_pu"] is None
            else (
                f"{row['voltage_max_abs_error_pu']:.3g} / "
                f"{row['voltage_rmse_pu']:.3g}"
            )
        )
        branch_p = (
            "NA"
            if row["branch_p_max_abs_error_mw"] is None
            else (
                f"{row['branch_p_max_abs_error_mw']:.3g} / "
                f"{row['branch_p_rmse_mw']:.3g}"
            )
        )
        branch_q = (
            "NA"
            if row["branch_q_max_abs_error_mvar"] is None
            else (
                f"{row['branch_q_max_abs_error_mvar']:.3g} / "
                f"{row['branch_q_rmse_mvar']:.3g}"
            )
        )
        ac_table_lines.append(
            f"| {group} | {row['method']} | {voltage} | {branch_p} | "
            f"{branch_q} | {_format_number(row['independent_ac_balance_residual_mva'], 4)} |"
        )

    partial_lines = [
        f"- **{item['status']} — {item['item']}:** {item['evidence']}"
        for item in record["partial_items"]
    ]
    supported = [f"- {item}" for item in record["claim_boundary"]["supported"]]
    unsupported = [
        f"- {item}" for item in record["claim_boundary"]["not_supported"]
    ]
    sources = [
        f"- `{value['path']}` — SHA-256 `{value['sha256']}`"
        for value in record["source_manifest"].values()
    ]
    conflict = record["supplemental_root_conflict"]
    comparison = conflict["comparison"]
    effect = conflict["certificate_effect"]

    return "\n".join(
        [
            "# IEEE 14-Bus Four-PST Publishable Evidence Synthesis",
            "",
            "## Material Passport",
            "",
            "- Origin Skill: academic-research-suite/experiment-agent",
            "- Origin Mode: validate",
            "- Origin Date: 2026-08-09",
            "- Verification Status: ANALYZED",
            "- Version Label: case14_publishable_evidence_synthesis_v2",
            "",
            "## Verdict",
            "",
            f"- Overall status: **{record['status']}**",
            "- Deliverable completeness: **COMPLETE**",
            "- Metric completeness: **PARTIAL** where listed below",
            "- Scope: one preregistered meshed IEEE 14-bus stress instance; no population-level claim",
            "",
            "Both primary comparison groups are real solver runs with consistent independent original-AC checks. The result is paper-usable if the claim remains AC consistency and certificate transparency; it is not evidence of speed or global-gap superiority.",
            "",
            "## Frozen physical case",
            "",
            "PGLib IEEE 14, PST branches `(0,2,5,9)` all on cycles, four independent 13-position taps `-6,...,6`, 2.5 degrees per position, range -15 to +15 degrees, and zero direct tap cost. The factorized master uses 52 selector binaries. `13^4 = 28,561` is metadata/post-run audit size only and was never supplied as truth to method M.",
            "",
            "## Primary comparison table",
            "",
            *table_lines,
            "",
            "The Group A M row is the frozen run paired with the Chowdhury adaptation. The Group B M row is the separately preregistered fresh extended run. Runtime is factual only because formulations and budgets differ.",
            "",
            "### Uniform original-AC error metrics",
            "",
            *ac_table_lines,
            "",
            "Voltage and branch-flow errors compare each stored model state with the independent original-AC state at the same tap. P/Q concatenate both directed branch ends before max/RMSE aggregation. `NA` is never imputed as zero: Chowdhury's selected tap is AC-infeasible and Jabr OA has no feasible incumbent.",
            "",
            "## Group A conclusion",
            "",
            record["paper_usable_conclusions"]["group_a"],
            "",
            "## Group B conclusion",
            "",
            record["paper_usable_conclusions"]["group_b"],
            "",
            "Hayward 2026 was not transplanted: its three-phase distribution SHT placement, converter physics, multi-period NPV, and investment decisions are not equivalent to zero-cost operational transmission PST taps. The exact factorized AC-MIQCP is the fair operational reference instead.",
            "",
            "## Supplemental generalized root-conflict result",
            "",
            f"Two solver-backed cuts certified and excluded exactly {effect['excluded_pure_selectors']} pure selector vectors; the post-run geometry audit checked {effect['cartesian_vectors_checked_post_run']} vectors and passed. Relative to the matched 600-second no-conflict control, the objective delta was {comparison['objective_delta']:.6g}, lower-bound delta {comparison['lower_bound_delta']:.6g}, gap delta {comparison['gap_delta_percentage_points']:.6g} percentage points, master-iteration delta {comparison['master_iteration_delta']}, and unique-tap delta {comparison['unique_tap_vector_delta']}.",
            "",
            record["paper_usable_conclusions"]["root_conflict_supplement"],
            "",
            "## Supported claims",
            "",
            *supported,
            "",
            "## Claims not supported",
            "",
            *unsupported,
            "",
            "## Explicit PARTIAL items",
            "",
            *partial_lines,
            "",
            "## Overall paper-usable conclusion",
            "",
            record["paper_usable_conclusions"]["overall"],
            "",
            "## Provenance",
            "",
            *sources,
            f"- This JSON SHA-256: `{digest}`",
            "- This synthesis did not modify any paper/manuscript file.",
            "",
        ]
    )


def main() -> int:
    record = build_record()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(OUTPUT)
    REPORT.write_text(_render(record, digest), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": record["status"],
                "metric_completeness": record["metric_completeness"],
                "source_count": len(record["source_manifest"]),
                "output_sha256": digest,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
