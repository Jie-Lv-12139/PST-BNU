#!/usr/bin/env python3
"""Build the paper-facing case14 Jabr/extended-budget comparison artifact."""

from __future__ import annotations

import datetime as dt
import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np

from pst_decomp.matpower_case import load_pglib_case


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT / "experiments/case14_jabr_extended_comparison_preregistration_v1.json"
)
PRIOR = ROOT / "results/experiments/case14_literature_comparison_v2.json"
JABR = ROOT / "results/experiments/case14_jabr_oa_extended_v1.json"
MIQCP = ROOT / "results/experiments/case14_extended_miqcp_v1.json"
METHOD_M = ROOT / "results/experiments/case14_extended_m_v1.json"
OUTPUT = ROOT / "results/experiments/case14_jabr_extended_comparison_v1.json"
REPORT = OUTPUT.with_suffix(".md")

EXPECTED_PRIOR_SHA256 = (
    "1e2d0747493236fd1c868950669f1fccd6230771fcb01f50ce56345fb93bb974"
)
EXPECTED_JABR_SHA256 = (
    "3f524052cb32757f3f2fdd6bbf5a13bae4c02cde03637465a7d1f1d668c940a7"
)
EXPECTED_MIQCP_SHA256 = (
    "be808c12e87656e13e58bfffafdb876c2808081b4b67dd7dbb59f0f03c4e1356"
)


def main() -> int:
    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError("refusing to overwrite the extended comparison artifact")
    registration = _read(PREREGISTRATION)
    prior = _read_checked(PRIOR, EXPECTED_PRIOR_SHA256)
    jabr_record = _read_checked(JABR, EXPECTED_JABR_SHA256)
    miqcp_record = _read_checked(MIQCP, EXPECTED_MIQCP_SHA256)
    method_m_record = _read(METHOD_M)

    fingerprints = {
        jabr_record["scenario_set_fingerprint"],
        miqcp_record["scenario_set_fingerprint"],
        method_m_record["scenario_set_fingerprint"],
    }
    if len(fingerprints) != 1:
        raise ValueError("extended comparison scenario fingerprints disagree")
    preregistration_sha = _sha256(PREREGISTRATION)
    if any(
        record["preregistration_sha256"] != preregistration_sha
        for record in (jabr_record, miqcp_record, method_m_record)
    ):
        raise ValueError("an extended run does not match the frozen preregistration")

    chow = prior["group_a"]["baseline"]
    jabr = jabr_record["result"]
    miqcp = miqcp_record["result"]
    method_m = method_m_record["result"]
    _assert_core_evidence(chow, jabr, miqcp, method_m, method_m_record)

    equivalence = _tap_equivalence(
        registration["pst"]["branch_indices"],
        tuple(method_m["tap_vector"]),
        tuple(miqcp["tap_vector"]),
        tuple(registration["pst"]["tap_indices"]),
        float(registration["pst"]["step_degrees"]),
    )
    m_cost = method_m["independent_ac_comparison"]["independent_ac_objective"]
    q_cost = miqcp["independent_ac_comparison"]["independent_ac_objective"]
    reference_cost = min(m_cost, q_cost)
    rows = [
        _method_m_row(method_m, reference_cost, equivalence["left_canonical_tap"]),
        _chow_row(chow),
        _jabr_row(jabr),
        _miqcp_row(miqcp, reference_cost, equivalence["right_canonical_tap"]),
    ]
    conclusion = _conclusion(rows, jabr, equivalence)
    checks = {
        "same_frozen_scenario": len(fingerprints) == 1,
        "four_psts_thirteen_zero_cost_taps": (
            registration["pst"]["selector_binary_count"] == 52
            and registration["pst"]["cartesian_size_metadata_only"] == 28561
            and registration["pst"]["direct_tap_cost"] == 0.0
        ),
        "jabr_twenty_solver_backed_master_and_ac_attempts": (
            jabr["outer_iterations"] == 20
            and jabr["distinct_complete_tap_vectors_visited"] == 20
            and jabr["infeasible_ac_subproblem_count"] == 20
        ),
        "miqcp_independent_original_ac": (
            miqcp["fresh_independent_ac"]["status"] == "OPTIMAL"
        ),
        "method_m_independent_original_ac": (
            method_m["fresh_independent_ac"]["status"] == "OPTIMAL"
        ),
        "method_m_certificate_chain": (
            method_m["strict_luo_status"] == "PASS"
            and method_m["integrated_kocuk_luo_status"] == "PASS"
            and method_m["branching_certificate_status"] == "PASS"
        ),
        "no_cartesian_truth_materialized": (
            not jabr["cartesian_taps_materialized"]
            and not miqcp["cartesian_vectors_materialized"]
            and not method_m["active_path_materialized_tap_vectors"]
            and not method_m["active_path_uses_exhaustive_truth"]
        ),
    }
    record = {
        "schema_version": "case14_jabr_extended_comparison_v1",
        "status": "COMPLETE" if all(checks.values()) else "PARTIAL",
        "completion_classification": "COMPLETE",
        "metric_completeness": "PARTIAL",
        "finalized_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": preregistration_sha,
        "scenario_set_fingerprint": next(iter(fingerprints)),
        "source_artifacts": {
            "prior_comparison": _source_record(PRIOR),
            "jabr_oa": _source_record(JABR),
            "extended_miqcp": _source_record(MIQCP),
            "extended_method_m": _source_record(METHOD_M),
        },
        "source_paper": registration["source_paper"],
        "jabr_adaptation_boundary": registration["jabr_pst_adaptation"],
        "jabr_adaptation_reporting_clarification": {
            "fixed_penalty_weight": registration["jabr_pst_adaptation"][
                "fixed_penalty_weight"
            ],
            "finite_penalty_mathematical_exactness_claimed": False,
            "valid_original_problem_global_lower_bound_from_penalized_master_claimed": False,
        },
        "information_firewall": registration["information_firewall"],
        "checks": checks,
        "observations": {
            "extended_miqcp_and_extended_method_m_cost_tie": math.isclose(
                m_cost, q_cost, rel_tol=1e-10, abs_tol=1e-7
            ),
            "extended_miqcp_and_extended_method_m_cycle_space_equivalent": (
                equivalence["equivalent"]
            ),
            "extended_miqcp_matches_prior_method_m_cost": math.isclose(
                q_cost,
                prior["group_a"]["proposed_method"][
                    "independent_ac_comparison"
                ]["independent_ac_objective"],
                rel_tol=1e-10,
                abs_tol=1e-7,
            ),
        },
        "tap_cycle_space_equivalence": equivalence,
        "paper_ready_rows": rows,
        "paper_ready_conclusion": conclusion,
        "partial_items": [
            {
                "item": "Jabr OA incumbent, OAG, and AC-state errors",
                "status": "PARTIAL_NO_OA_INCUMBENT",
                "reason": "All 20 master-selected tap vectors were fixed-tap original-AC infeasible.",
            },
            {
                "item": "Jabr source reproduction fidelity",
                "status": "PARTIAL_STRUCTURAL_ADAPTATION",
                "reason": (
                    "The source generator/bank variables and multiplier-scaled IPOPT "
                    "cuts are not device- or solver-equivalent to the PST adaptation."
                ),
            },
            {
                "item": "global discrete optimality",
                "status": "PARTIAL_NONZERO_INTERVAL_OR_HEURISTIC",
                "reason": (
                    "Jabr OA has no intrinsic global guarantee; extended MIQCP and "
                    "method M retain their reported nonzero intervals unless closed."
                ),
            },
            {
                "item": "baseline complete tap visits",
                "status": "PARTIAL_NOT_EXPOSED_BY_SOLVER",
                "reason": (
                    "The exact MIQCP node and incumbent counts are reported, but are not "
                    "relabeled as distinct complete tap assignments."
                ),
            },
        ],
        "superseded_claims": [
            {
                "claim": "Method M is 0.829% cheaper than exact discrete AC-MIQCP.",
                "status": "SUPERSEDED_BY_EXTENDED_BUDGET_RESULT",
                "replacement": (
                    "At 3,600 seconds, MIQCP matches method M's AC cost and returns a "
                    "cycle-space-equivalent tap representative."
                ),
            }
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(OUTPUT)
    REPORT.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "status": record["status"],
        "metric_completeness": record["metric_completeness"],
        "method_m_tap": method_m["tap_vector"],
        "method_m_objective": m_cost,
        "method_m_lower_bound": method_m["lower_bound"],
        "method_m_gap_percent": method_m["gap_percent"],
        "miqcp_objective": q_cost,
        "tap_equivalence_residual_degrees": equivalence[
            "maximum_projection_residual_degrees"
        ],
        "output": str(OUTPUT.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if all(checks.values()) else 2


def _assert_core_evidence(chow, jabr, miqcp, method_m, method_m_record) -> None:
    assert chow["fresh_independent_ac"]["status"] == "INFEASIBLE"
    assert jabr["status"] == "PARTIAL_NO_OA_INCUMBENT"
    assert jabr["feasible_ac_subproblem_count"] == 0
    assert jabr["oa_anchor_count"] == 0
    assert jabr["oag_percent"] is None
    assert tuple(miqcp["tap_vector"]) == (2, 4, -5, 1)
    assert miqcp["status"] == "TIME_LIMIT_WITH_SOLUTION"
    assert miqcp["fresh_independent_ac"]["status"] == "OPTIMAL"
    assert method_m["fresh_independent_ac"]["status"] == "OPTIMAL"
    assert method_m_record["checks"]["fresh_run"]
    assert method_m_record["checks"]["factorized_nonenumeration"]


def _method_m_row(row, reference_cost, canonical):
    return _physical_row(
        "Strict Kocuk--Luo M (extended fresh run)",
        row,
        reference_cost,
        canonical,
        wall_key="wall_seconds",
    )


def _miqcp_row(row, reference_cost, canonical):
    result = _physical_row(
        "Exact factorized discrete AC-MIQCP (3600 s)",
        row,
        reference_cost,
        canonical,
        wall_key="runtime_seconds",
    )
    result["solver_node_count"] = row["node_count"]
    result["solver_solution_count"] = row["solution_count"]
    result["tap_visit_metric_status"] = row["tap_visit_metric_status"]
    return result


def _physical_row(label, row, reference_cost, canonical, *, wall_key):
    metrics = row["independent_ac_comparison"]
    ac = row["fresh_independent_ac"]
    cost = metrics["independent_ac_objective"]
    return {
        "method": label,
        "tap_vector": row["tap_vector"],
        "canonical_tap_vector": list(canonical),
        "tap_phase_degrees": [2.5 * value for value in row["tap_vector"]],
        "independent_original_ac_status": ac["status"],
        "independent_original_ac_objective": cost,
        "model_objective": row["objective"],
        "lower_bound": row["lower_bound"],
        "global_gap_percent": row["gap_percent"],
        "oag_percent": None,
        "relative_ac_cost_percent": 100.0 * (cost - reference_cost) / reference_cost,
        "voltage_max_abs_error_pu": metrics["voltage_magnitude_max_abs_error_pu"],
        "voltage_rmse_pu": metrics["voltage_magnitude_rmse_pu"],
        "branch_p_max_abs_error_mw": metrics["branch_active_flow_max_abs_error_mw"],
        "branch_p_rmse_mw": metrics["branch_active_flow_rmse_mw"],
        "branch_q_max_abs_error_mvar": metrics["branch_reactive_flow_max_abs_error_mvar"],
        "branch_q_rmse_mvar": metrics["branch_reactive_flow_rmse_mvar"],
        "independent_ac_balance_residual_mva": metrics[
            "independent_ac_balance_residual_mva"
        ],
        "independent_ac_max_limit_violation": metrics[
            "independent_ac_max_limit_violation"
        ],
        "maximum_soc_slack": None,
        "maximum_recovered_cycle_residual_deg": (
            (row.get("cycle_metrics") or {}).get(
                "maximum_recovered_atan_cycle_residual_deg", 0.0
            )
        ),
        "distinct_complete_tap_vectors_visited": row.get(
            "distinct_complete_tap_vectors_visited",
            row.get("unique_tap_vectors_evaluated"),
        ),
        "tap_visit_metric_status": row.get("tap_visit_metric_status", "MEASURED"),
        "solver_node_count": row.get("node_count"),
        "solver_solution_count": row.get("solution_count"),
        "wall_seconds": row[wall_key],
        "status": row["status"],
    }


def _chow_row(row):
    return {
        "method": "Strengthened Chowdhury cyclic-envelope MISOCP adaptation",
        "tap_vector": row["tap_vector"],
        "canonical_tap_vector": None,
        "tap_phase_degrees": [2.5 * value for value in row["tap_vector"]],
        "independent_original_ac_status": "INFEASIBLE",
        "independent_original_ac_objective": None,
        "model_objective": row["objective"],
        "lower_bound": row["lower_bound"],
        "global_gap_percent": row["gap_percent"],
        "oag_percent": None,
        "relative_ac_cost_percent": None,
        "voltage_max_abs_error_pu": None,
        "voltage_rmse_pu": None,
        "branch_p_max_abs_error_mw": None,
        "branch_p_rmse_mw": None,
        "branch_q_max_abs_error_mvar": None,
        "branch_q_rmse_mvar": None,
        "independent_ac_balance_residual_mva": None,
        "independent_ac_max_limit_violation": None,
        "maximum_soc_slack": row["soc_metrics"]["maximum_slack"],
        "maximum_recovered_cycle_residual_deg": row["cycle_metrics"][
            "maximum_recovered_atan_cycle_residual_deg"
        ],
        "distinct_complete_tap_vectors_visited": None,
        "tap_visit_metric_status": "PARTIAL_NOT_EXPOSED_BY_SOLVER",
        "solver_node_count": None,
        "solver_solution_count": None,
        "wall_seconds": row["wall_seconds"],
        "status": "PARTIAL_AC_INFEASIBLE",
    }


def _jabr_row(row):
    masters = [item["master"] for item in row["trace"] if item["master"].get("tap_vector")]
    return {
        "method": "Jabr 2025 MISOCP--NLP OA PST structural adaptation",
        "tap_vector": None,
        "canonical_tap_vector": None,
        "tap_phase_degrees": None,
        "independent_original_ac_status": "NA_NO_OA_INCUMBENT",
        "independent_original_ac_objective": None,
        "model_objective": None,
        "lower_bound": None,
        "global_gap_percent": None,
        "oag_percent": None,
        "relative_ac_cost_percent": None,
        "voltage_max_abs_error_pu": None,
        "voltage_rmse_pu": None,
        "branch_p_max_abs_error_mw": None,
        "branch_p_rmse_mw": None,
        "branch_q_max_abs_error_mvar": None,
        "branch_q_rmse_mvar": None,
        "independent_ac_balance_residual_mva": None,
        "independent_ac_max_limit_violation": None,
        "maximum_soc_slack": max(
            master["soc_metrics"]["maximum_slack"] for master in masters
        ),
        "minimum_recovered_cycle_residual_deg": min(
            master["cycle_metrics"]["maximum_recovered_atan_cycle_residual_deg"]
            for master in masters
        ),
        "maximum_recovered_cycle_residual_deg": max(
            master["cycle_metrics"]["maximum_recovered_atan_cycle_residual_deg"]
            for master in masters
        ),
        "distinct_complete_tap_vectors_visited": row[
            "distinct_complete_tap_vectors_visited"
        ],
        "tap_visit_metric_status": row["tap_visit_metric_status"],
        "solver_node_count": None,
        "solver_solution_count": None,
        "wall_seconds": row["wall_seconds"],
        "status": row["status"],
        "outer_iterations": row["outer_iterations"],
        "feasible_ac_subproblem_count": row["feasible_ac_subproblem_count"],
        "infeasible_ac_subproblem_count": row["infeasible_ac_subproblem_count"],
        "oa_anchor_count": row["oa_anchor_count"],
        "adaptation_status": row["adaptation_status"],
        "global_optimality_status": row["global_optimality_status"],
    }


def _conclusion(rows, jabr, equivalence):
    m, chow, _, miqcp = rows
    cost_difference = miqcp["independent_original_ac_objective"] - m[
        "independent_original_ac_objective"
    ]
    stronger = "MIQCP" if miqcp["lower_bound"] > m["lower_bound"] else "method M"
    tied = math.isclose(
        miqcp["independent_original_ac_objective"],
        m["independent_original_ac_objective"],
        rel_tol=1e-10,
        abs_tol=1e-7,
    )
    cost_statement = (
        f"both returned independently AC-feasible cost {m['independent_original_ac_objective']:.7f}; "
        f"their stored cost difference is {cost_difference:.3g}"
        if tied
        else (
            f"returned independently AC-feasible costs "
            f"{m['independent_original_ac_objective']:.7f} and "
            f"{miqcp['independent_original_ac_objective']:.7f}, respectively; "
            f"the MIQCP-minus-M difference is {cost_difference:.7g}"
        )
    )
    equivalence_statement = (
        f"their raw taps are cycle-space equivalent with projection residual "
        f"{equivalence['maximum_projection_residual_degrees']:.3g} degrees"
        if equivalence["equivalent"]
        else (
            f"their raw taps are not cycle-space equivalent under the registered "
            f"tolerance (projection residual "
            f"{equivalence['maximum_projection_residual_degrees']:.3g} degrees)"
        )
    )
    return (
        "On the same preregistered meshed IEEE 14-bus four-PST stress instance, "
        "the strengthened Chowdhury cyclic-envelope adaptation selected an original-AC-"
        "infeasible tap, while the disclosed Jabr OA structural adaptation visited 20 "
        "distinct master tap vectors but obtained no AC-feasible subproblem and hence no "
        "OA incumbent or OAG. The fresh strict Kocuk--Luo run and the 3,600-second exact "
        f"AC-MIQCP {cost_statement}, and {equivalence_statement}. Thus the earlier "
        "0.829% incumbent-economy advantage over the 900-second "
        f"MIQCP is superseded. {stronger} retains the stronger reported lower bound on this "
        "run. The defensible advantage of method M in this controlled comparison is AC-"
        "consistent incumbent production and its explicit strict/integrated/branching "
        "certificate chain relative to the two relaxation/OA transfers, not speed, unique "
        "raw-tap optimality, economy over extended MIQCP, or a closed global interval."
    )


def _tap_equivalence(branches, left_tap, right_tap, domain, step_degrees):
    network = load_pglib_case(
        ROOT / "data/pglib/v23.07/pglib_opf_case14_ieee.m"
    )
    projection = _cycle_projection(network, tuple(branches))
    left_effect = projection @ (np.asarray(left_tap, dtype=float) * step_degrees)
    right_effect = projection @ (np.asarray(right_tap, dtype=float) * step_degrees)
    residual = float(np.max(np.abs(left_effect - right_effect)))
    left_canonical, left_count = _canonical(
        projection, left_effect, domain, step_degrees
    )
    right_canonical, right_count = _canonical(
        projection, right_effect, domain, step_degrees
    )
    return {
        "cycle_projection_rank": int(np.linalg.matrix_rank(projection, tol=1e-9)),
        "selector_count": len(branches),
        "rank_deficiency": len(branches) - int(
            np.linalg.matrix_rank(projection, tol=1e-9)
        ),
        "left_raw_tap": list(left_tap),
        "right_raw_tap": list(right_tap),
        "left_canonical_tap": list(left_canonical),
        "right_canonical_tap": list(right_canonical),
        "left_equivalent_discrete_tap_count": left_count,
        "right_equivalent_discrete_tap_count": right_count,
        "maximum_projection_residual_degrees": residual,
        "equivalent": residual <= 1e-9,
    }


def _cycle_projection(network, branches):
    active = tuple(
        index for index, branch in enumerate(network.branches) if branch.status > 0
    )
    active_position = {branch: index for index, branch in enumerate(active)}
    bus_ids = tuple(bus.bus_id for bus in network.buses)
    bus_position = {bus_id: index for index, bus_id in enumerate(bus_ids)}
    incidence = np.zeros((len(bus_ids), len(active)), dtype=float)
    for column, branch_index in enumerate(active):
        branch = network.branches[branch_index]
        incidence[bus_position[branch.from_bus], column] = 1.0
        incidence[bus_position[branch.to_bus], column] = -1.0
    projection = (
        np.eye(len(active))
        - incidence.T
        @ np.linalg.pinv(incidence @ incidence.T)
        @ incidence
    )
    return projection[:, tuple(active_position[branch] for branch in branches)]


def _canonical(projection, effect, domain, step_degrees):
    equivalent = []
    for candidate in itertools.product(domain, repeat=projection.shape[1]):
        candidate_effect = projection @ (
            np.asarray(candidate, dtype=float) * step_degrees
        )
        if float(np.max(np.abs(candidate_effect - effect))) <= 1e-9:
            equivalent.append(tuple(int(value) for value in candidate))
    if not equivalent:
        raise ValueError("tap has no equivalent representative in its own domain")

    def key(tap):
        degrees = tuple(abs(value * step_degrees) for value in tap)
        return max(degrees), sum(degrees), sum(value != 0 for value in tap), tap

    return min(equivalent, key=key), len(equivalent)


def _render(record, digest):
    rows = record["paper_ready_rows"]
    lines = [
        "# IEEE 14-Bus Jabr OA and Extended-Budget Comparison",
        "",
        f"Deliverable classification: **{record['completion_classification']}**",
        "",
        "Metric completeness: **PARTIAL**. Jabr OA produced no AC-feasible incumbent; "
        "the exact MIQCP complete-tap visit count is not exposed; and the methods retain "
        "nonzero or heuristic global-optimality status as documented below.",
        "",
        "## Paper-ready main table",
        "",
        "| Method | Raw tap | Canonical tap | Original AC | AC cost | LB | Global gap (%) | OA OAG (%) | Recovered cycle residual (deg) | Visits/nodes | Time (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        visits = row["distinct_complete_tap_vectors_visited"]
        if visits is None and row["solver_node_count"] is not None:
            visits = f"NA / {int(row['solver_node_count'])} nodes"
        lines.append(
            f"| {row['method']} | {_tap(row['tap_vector'])} | "
            f"{_tap(row['canonical_tap_vector'])} | "
            f"{row['independent_original_ac_status']} | "
            f"{_fmt(row['independent_original_ac_objective'])} | "
            f"{_fmt(row['lower_bound'])} | {_fmt(row['global_gap_percent'])} | "
            f"{_fmt(row['oag_percent'])} | "
            f"{_fmt(row['maximum_recovered_cycle_residual_deg'])} | "
            f"{visits if visits is not None else 'NA'} | {_fmt(row['wall_seconds'])} |"
        )
    lines.extend([
        "",
        "Jabr's row has no returned tap because every one of its 20 master-selected "
        "vectors was independently classified `INFEASIBLE` by the fixed-tap original-AC "
        "subproblem. Its OAG and AC-state errors are therefore `NA`, not zero.",
        "",
        "## Uniform original-AC error metrics",
        "",
        "| Method | V max/RMSE (p.u.) | P max/RMSE (MW) | Q max/RMSE (Mvar) | AC residual (MVA) | Max limit violation |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        lines.append(
            f"| {row['method']} | "
            f"{_pair(row, 'voltage_max_abs_error_pu', 'voltage_rmse_pu')} | "
            f"{_pair(row, 'branch_p_max_abs_error_mw', 'branch_p_rmse_mw')} | "
            f"{_pair(row, 'branch_q_max_abs_error_mvar', 'branch_q_rmse_mvar')} | "
            f"{_fmt(row['independent_ac_balance_residual_mva'])} | "
            f"{_fmt(row['independent_ac_max_limit_violation'])} |"
        )
    equivalence = record["tap_cycle_space_equivalence"]
    lines.extend([
        "",
        "## Interpretation and boundaries",
        "",
        f"- The extended M and MIQCP raw taps project to the same cycle-space effect: "
        f"maximum residual `{equivalence['maximum_projection_residual_degrees']:.12g}` "
        f"degrees, canonical tap `{tuple(equivalence['left_canonical_tap'])}`.",
        "- The earlier claim that M was 0.829% cheaper than the 900-second MIQCP is "
        "superseded: the 3,600-second MIQCP ties the AC objective at stored precision.",
        "- Jabr switches generator and capacitor/inductor decisions. This PST result is a "
        "structural OA adaptation with a fixed disclosed penalty, not a verbatim source-"
        "case reproduction and not evidence against the source paper's own cases.",
        "- Solver wall times use different formulations and budgets and are descriptive "
        "only. No speed ranking is claimed.",
        "- No globally optimal discrete tap is claimed unless a stored interval is closed.",
        "",
        "## Paper-ready conclusion",
        "",
        record["paper_ready_conclusion"],
        "",
        "## Provenance",
        "",
    ])
    for label, source in record["source_artifacts"].items():
        lines.append(f"- {label}: `{source['path']}`, SHA-256 `{source['sha256']}`")
    lines.extend([f"- Final JSON SHA-256: `{digest}`", ""])
    return "\n".join(lines)


def _source_record(path):
    return {"path": str(path.relative_to(ROOT)), "sha256": _sha256(path)}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _read_checked(path, expected_sha):
    if _sha256(path) != expected_sha:
        raise ValueError(f"immutable source artifact drifted: {path.relative_to(ROOT)}")
    return _read(path)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tap(value):
    return "NA" if value is None else f"`{tuple(value)}`"


def _pair(row, left, right):
    return f"{_fmt(row[left])}/{_fmt(row[right])}"


def _fmt(value):
    return "NA" if value is None else f"{float(value):.6g}"


if __name__ == "__main__":
    raise SystemExit(main())
