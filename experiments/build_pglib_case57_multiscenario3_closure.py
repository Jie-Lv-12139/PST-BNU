from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "experiments"
M_PATH = RESULTS / (
    "pglib_case57_pst4_comparators_"
    "case57-multiscenario3-rho0p1-eps1pct-full-ac300-"
    "cert7200s-core4-recovery-v1.json"
)
B2_PATH = RESULTS / (
    "pglib_case57_pst4_comparators_"
    "case57-multiscenario3-rho0p1-b2-oa-gap1pct-pobbt1800-"
    "misocp1800-ac300-core4-v1.json"
)
SCREEN_PATH = RESULTS / (
    "pglib_case57_pst4_multiscenario3_two_candidate_ac_screen_v1.json"
)
FIRST_M_PATH = RESULTS / (
    "pglib_case57_pst4_comparators_"
    "case57-multiscenario3-rho0p1-eps1pct-full-cert3600s-core4-v1.json"
)
OUTPUT = RESULTS / (
    "pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json"
)


def main() -> None:
    m_record = _load(M_PATH)
    b2_record = _load(B2_PATH)
    m_row, = m_record["rows"]
    b2_row, = b2_record["rows"]
    overlap_lower = max(m_row["lower_bound"], b2_row["lower_bound"])
    overlap_upper = min(m_row["upper_bound"], b2_row["upper_bound"])
    objective_difference = abs(m_row["upper_bound"] - b2_row["upper_bound"])
    relative_objective_difference = objective_difference / abs(
        b2_row["upper_bound"]
    )
    m_pass = _m_pass(m_row)
    b2_interval_pass = _b2_interval_pass(b2_row)
    interval_overlap = overlap_lower <= overlap_upper
    payload = {
        "schema_version": "case57_multiscenario3_requested_epsilon_closure_v1",
        "status": (
            "PASS_M_CLOSURE_AND_REQUESTED_EPSILON_COMPARATOR_INTERVAL__"
            "PARTIAL_STRICT_B2_AC_STATUS"
            if m_pass and b2_interval_pass and interval_overlap
            else "PARTIAL_CASE57_MULTISCENARIO3_CLOSURE"
        ),
        "claim_scope": "ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY",
        "physical_publication_status": "NOT_FAR_TAP_PHYSICAL_EVIDENCE",
        "case": m_record["case"],
        "pst_branch_indices": m_record["pst_branch_indices"],
        "pst_on_cycle": m_record["pst_on_cycle"],
        "tap_domains": m_record["tap_domains"],
        "tap_steps_deg": m_record["tap_steps_deg"],
        "tap_cost": m_record["direct_tap_cost"],
        "scenario_load_multipliers": [0.98, 1.0, 1.02],
        "nominal_probabilities": [0.25, 0.5, 0.25],
        "total_variation_radius": 0.1,
        "m": _m_summary(m_row),
        "b2": _b2_summary(b2_row),
        "comparison": {
            "certified_intervals_overlap": interval_overlap,
            "overlap_lower_bound": overlap_lower,
            "overlap_upper_bound": overlap_upper,
            "tap_vectors_match": m_row["tap_vector"] == b2_row["tap_vector"],
            "objective_absolute_difference": objective_difference,
            "objective_relative_difference": relative_objective_difference,
            "objective_difference_below_0p1_percent": (
                relative_objective_difference <= 0.001
            ),
        },
        "checks": {
            "m_algorithm_closure_pass": m_pass,
            "b2_requested_epsilon_physical_interval_pass": b2_interval_pass,
            "certified_intervals_overlap": interval_overlap,
            "both_taps_nonzero": (
                any(m_row["tap_vector"])
                and any(b2_row["tap_vector"])
            ),
            "zero_tap_cost": m_record["direct_tap_cost"] == 0.0,
            "pst_on_cycle": m_record["pst_on_cycle"],
            "no_cartesian_materialization": (
                not m_row["active_path_materialized_tap_vectors"]
                and not b2_row["active_path_materialized_tap_vectors"]
            ),
            "no_exhaustive_truth_use": (
                not m_row["active_path_uses_exhaustive_truth"]
                and not b2_row["active_path_uses_exhaustive_truth"]
            ),
            "strict_b2_row_pass": b2_row["status"] == "PASS",
            "exact_tap_match": m_row["tap_vector"] == b2_row["tap_vector"],
            "b1_truth_available": False,
        },
        "provenance": {
            "physical_screen": _reference(SCREEN_PATH),
            "first_partial_m": _reference(FIRST_M_PATH),
            "recovered_m": _reference(M_PATH),
            "independent_b2": _reference(B2_PATH),
        },
        "forbidden_claims": [
            "physical representativeness of the one-degree three-level taps",
            "far-tap economic or congestion significance",
            "exact robust global optimum or tap uniqueness",
            "strict B2 AC-recovery PASS",
            "thirteen-position 2.5-degree PST validation",
        ],
        "next_stage_boundary": (
            "A separate task must preregister a zero-feasible congestion-stress "
            "case with 13 positions, 2.5 degrees per step, range plus or minus "
            "15 degrees, and far-tap benefit larger than the certified gap."
        ),
    }
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(payload), encoding="utf-8")
    print(OUTPUT.relative_to(ROOT))
    print(OUTPUT.with_suffix(".md").relative_to(ROOT))


def _m_pass(row):
    return (
        row["status"] == "PASS"
        and any(row["tap_vector"])
        and row["gap_percent"] <= 1.0
        and row["strict_luo_status"] == "PASS"
        and row["integrated_kocuk_luo_status"] == "PASS"
        and row["certificate_spatial_nodes"] >= 9
        and row["branching_oracles"] >= 3
        and row["missing_dual_leaves"] == 0
        and not row["leaf_parametric_failures"]
        and row["ac_balance_residual"] <= 1e-6
        and row["max_limit_violation"] <= 1e-6
        and not row["active_path_materialized_tap_vectors"]
        and not row["active_path_uses_exhaustive_truth"]
    )


def _b2_interval_pass(row):
    return (
        any(row["tap_vector"])
        and row["termination_reason"] == "optimal"
        and row["lower_bound"] <= row["upper_bound"]
        and row["gap_percent"] <= 1.0
        and row["ac_balance_residual"] <= 1e-6
        and row["max_limit_violation"] <= 1e-6
        and not row["active_path_materialized_tap_vectors"]
        and not row["active_path_uses_exhaustive_truth"]
    )


def _m_summary(row):
    keys = (
        "status",
        "tap_vector",
        "lower_bound",
        "upper_bound",
        "gap_percent",
        "strict_luo_status",
        "integrated_kocuk_luo_status",
        "certificate_spatial_nodes",
        "branching_oracles",
        "missing_dual_leaves",
        "leaf_parametric_failures",
        "ac_balance_residual",
        "max_limit_violation",
        "unique_tap_vectors_evaluated",
        "full_oracle_and_reference_distinct_taps",
        "full_oracle_and_reference_tap_fraction",
        "wall_seconds",
    )
    return {key: row[key] for key in keys}


def _b2_summary(row):
    keys = (
        "status",
        "termination_reason",
        "tap_vector",
        "lower_bound",
        "upper_bound",
        "gap_percent",
        "ac_balance_residual",
        "max_limit_violation",
        "selector_binary_count",
        "cartesian_tap_vector_count",
        "active_path_materialized_tap_vectors",
        "active_path_uses_exhaustive_truth",
        "scenario_oracle_calls",
        "wall_seconds",
    )
    return {key: row[key] for key in keys}


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _reference(path):
    return {
        "path": str(path.relative_to(ROOT)),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def _render(payload):
    m = payload["m"]
    b2 = payload["b2"]
    comparison = payload["comparison"]
    return "\n".join((
        "# Case57 Three-Scenario Requested-Epsilon Closure",
        "",
        f"Status: {payload['status']}",
        f"Claim scope: {payload['claim_scope']}",
        "",
        "| Method | Row status | Tap | LB | AC UB | Gap (%) | Access |",
        "|---|---|---|---:|---:|---:|---:|",
        f"| M | {m['status']} | `{m['tap_vector']}` | "
        f"{m['lower_bound']:.6f} | {m['upper_bound']:.6f} | "
        f"{m['gap_percent']:.6f} | "
        f"{m['full_oracle_and_reference_distinct_taps']}/81 |",
        f"| B2 | {b2['status']} | `{b2['tap_vector']}` | "
        f"{b2['lower_bound']:.6f} | {b2['upper_bound']:.6f} | "
        f"{b2['gap_percent']:.6f} | one factorized MISOCP |",
        "",
        f"Certified intervals overlap: {comparison['certified_intervals_overlap']}",
        f"Tap vectors match: {comparison['tap_vectors_match']}",
        "",
        "The one-degree three-level case is theory-closure evidence only. "
        "B2 supplies a physical requested-epsilon interval but remains strict-"
        "status PARTIAL because its AC recovery did not return OPTIMAL status "
        "for every scenario. No B1 truth, tap uniqueness, or far-tap physical "
        "claim is made.",
        "",
    ))


if __name__ == "__main__":
    main()
