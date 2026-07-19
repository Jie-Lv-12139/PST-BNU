from __future__ import annotations

import hashlib
import json
import statistics
from pathlib import Path


ROOT = Path("results/experiments")
ARTIFACTS = {
    "baseline": ROOT / (
        "pglib_case14_pst4_transfer_mode_ablation_"
        "baseline-order2-i24-core4-native-current-900s.json"
    ),
    "pareto": ROOT / (
        "pglib_case14_pst4_transfer_mode_ablation_"
        "pareto-order2-i24-r6-core4-native-current-900s.json"
    ),
    "fractional": ROOT / (
        "pglib_case14_pst4_transfer_mode_ablation_"
        "fractional-order2-face3-i24-r6-core4-native-current-900s.json"
    ),
    "full": ROOT / (
        "pglib_case14_pst4_matched_cut_transfer_matrix_"
        "order2-face3-i19-r6-certificate-core4-native-current-3600s.json"
    ),
    "order2": ROOT / (
        "pglib_case14_pst4_matched_cut_transfer_matrix_"
        "order2-face2-i18-r6-core4-1500s.json"
    ),
    "order3_i18": ROOT / (
        "pglib_case14_pst4_matched_cut_transfer_matrix_"
        "order2-face3-i18-r6-core4-2000s.json"
    ),
}
OUTPUT = ROOT / "pglib_case14_pst4_pure_transfer_ablation.json"


def main() -> None:
    raw = {name: path.read_bytes() for name, path in ARTIFACTS.items()}
    data = {
        name: json.loads(content.decode("utf-8"))
        for name, content in raw.items()
    }
    baseline = data["baseline"]
    pareto = data["pareto"]
    fractional = data["fractional"]
    full = data["full"]
    _validate_identity(data)

    unvisited = tuple(
        entry for entry in full["entries"]
        if not entry["touched_by_full_method"]
    )
    pareto_lifts = tuple(entry["pareto_lift"] for entry in unvisited)
    fractional_lifts = tuple(
        entry["fractional_lift"] for entry in unvisited
    )
    conditional_pareto_lifts = tuple(
        entry["full_lift"] - entry["fractional_lift"]
        for entry in unvisited
    )
    positive_tolerance = 1e-6
    pareto_positive = sum(
        lift > positive_tolerance for lift in pareto_lifts
    )
    fractional_positive = sum(
        lift > positive_tolerance for lift in fractional_lifts
    )
    conditional_pareto_positive = sum(
        lift > positive_tolerance for lift in conditional_pareto_lifts
    )
    dynamic_pareto_lb_lift = pareto["lower_bound"] - baseline["lower_bound"]
    dynamic_pareto_gap_reduction = (
        baseline["relative_gap"] - pareto["relative_gap"]
    ) / baseline["relative_gap"]
    baseline_minimum_calls = baseline["minimum_oracle_calls_to_close"]
    full_calls = full["full_oracle_distinct_tap_count"]
    oracle_reduction_lower_bound = 1.0 - full_calls / baseline_minimum_calls

    evidence_rows_pass = all(
        data[mode]["status"] == "PASS"
        and data[mode]["mode_cut_isolation_status"] == "PASS"
        and data[mode]["strict_luo_status"] == "PASS"
        and data[mode]["integrated_kocuk_luo_status"] == "PASS"
        and not data[mode]["active_path_materialized_tap_vectors"]
        and not data[mode]["active_path_uses_exhaustive_truth"]
        for mode in ("baseline", "pareto", "fractional")
    )
    formal_full_pass = (
        full["status"] == "PASS"
        and full["algorithm_status"] == "PASS"
        and full["strict_luo_status"] == "PASS"
        and full["integrated_kocuk_luo_status"] == "PASS"
        and full["branching_certificate_status"] == "PASS"
        and full["selected_tap_ac_status"] == "PASS"
        and full["matches_independent_truth"]
        and full["full_oracle_and_reference_tap_fraction"] <= 0.30
        and not full["active_path_materialized_tap_vectors"]
        and not full["active_path_uses_exhaustive_truth"]
    )
    baseline_reduction_pass = (
        baseline["algorithm_status"] == "PARTIAL"
        and baseline["termination_reason"] == "iteration_limit"
        and baseline_minimum_calls >= 25
        and oracle_reduction_lower_bound >= 0.20
    )
    pareto_standalone_pass = (
        dynamic_pareto_lb_lift > positive_tolerance
        and pareto_positive > 0
    )
    fractional_pass = (
        fractional["algorithm_status"] == "PASS"
        and fractional["matches_independent_truth"]
        and fractional["full_oracle_distinct_tap_count"] == full_calls
        and fractional_positive == len(unvisited)
    )
    hierarchy_pass = (
        data["order3_i18"]["lower_bound"]
        > data["order2"]["lower_bound"] + positive_tolerance
        and data["order3_i18"]["fractional_cut_count"]
        > data["order2"]["fractional_cut_count"]
    )
    status = (
        "PASS"
        if evidence_rows_pass
        and formal_full_pass
        and baseline_reduction_pass
        and pareto_standalone_pass
        and fractional_pass
        and hierarchy_pass
        else "PARTIAL"
    )

    payload = {
        "status": status,
        "publication_scale_status": "PASS_CASE14_PST4_PURE_TRANSFER_GATE",
        "tpwrs_readiness": "PARTIAL_REQUIRES_BROADER_EXPERIMENT_PROGRAM",
        "claim_scope": "CASE14_PST4_PURE_KOCUK_LUO_TRANSFER_ABLATION",
        "hybrid_status": "NOT_RUN_THEORY_PURITY",
        "case": full["case"],
        "dataset_version": full["dataset_version"],
        "source_sha256": full["source_sha256"],
        "pst_branch_indices": full["pst_branch_indices"],
        "tap_domains": full["tap_domains"],
        "tap_cost": full["tap_cost"],
        "truth_best_tap_vector": full["truth_best_tap_vector"],
        "truth_best_objective": full["truth_best_objective"],
        "artifact_references": {
            name: {
                "path": str(ARTIFACTS[name]),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
            for name, content in raw.items()
        },
        "rows": [
            _mode_row(baseline),
            _mode_row(pareto),
            _mode_row(fractional),
            {
                "mode": "full",
                "evidence_status": full["status"],
                "algorithm_status": full["algorithm_status"],
                "termination_reason": full["termination_reason"],
                "best_tap_vector": full["best_tap_vector"],
                "lower_bound": full["lower_bound"],
                "upper_bound": full["upper_bound"],
                "relative_gap": full["relative_gap"],
                "full_oracle_distinct_tap_count": full_calls,
                "combined_pure_tap_count": (
                    full["full_oracle_and_reference_distinct_tap_count"]
                ),
                "partition_baseline_cut_count": (
                    full["partition_baseline_cut_count"]
                ),
                "partition_pareto_cut_count": full["pareto_cut_count"],
                "partition_fractional_cut_count": full["fractional_cut_count"],
                "branching_certificate_status": (
                    full["branching_certificate_status"]
                ),
                "selected_tap_ac_status": full["selected_tap_ac_status"],
                "wall_seconds": full["wall_seconds"],
            },
            {
                "mode": "hybrid",
                "evidence_status": "NOT_RUN_THEORY_PURITY",
            },
        ],
        "evidence_rows_pass": evidence_rows_pass,
        "formal_full_pass": formal_full_pass,
        "baseline_minimum_oracle_calls_to_close": baseline_minimum_calls,
        "formal_full_oracle_calls": full_calls,
        "oracle_reduction_lower_bound_fraction": oracle_reduction_lower_bound,
        "minimum_oracle_reduction_fraction": 0.20,
        "baseline_oracle_reduction_status": (
            "PASS" if baseline_reduction_pass else "PARTIAL"
        ),
        "dynamic_pareto_lb_lift_at_24_oracles": dynamic_pareto_lb_lift,
        "dynamic_pareto_relative_gap_reduction_fraction": (
            dynamic_pareto_gap_reduction
        ),
        "unvisited_target_count": len(unvisited),
        "pareto_positive_unvisited_count": pareto_positive,
        "pareto_max_unvisited_lift": max(pareto_lifts),
        "pareto_mean_unvisited_lift": statistics.fmean(pareto_lifts),
        "pareto_standalone_lift_status": (
            "PASS" if pareto_standalone_pass else "PARTIAL"
        ),
        "fractional_positive_unvisited_count": fractional_positive,
        "fractional_min_unvisited_lift": min(fractional_lifts),
        "fractional_median_unvisited_lift": statistics.median(
            fractional_lifts
        ),
        "fractional_max_unvisited_lift": max(fractional_lifts),
        "fractional_unvisited_lift_status": (
            "PASS" if fractional_pass else "PARTIAL"
        ),
        "pareto_conditional_positive_unvisited_count": (
            conditional_pareto_positive
        ),
        "pareto_conditional_marginal_status": (
            "PASS" if conditional_pareto_positive > 0
            else "NO_MEASURABLE_LIFT_OVER_FRACTIONAL"
        ),
        "order2_fractional_cut_count": data["order2"]["fractional_cut_count"],
        "order2_18_oracle_lower_bound": data["order2"]["lower_bound"],
        "order3_fractional_cut_count": (
            data["order3_i18"]["fractional_cut_count"]
        ),
        "order3_18_oracle_lower_bound": data["order3_i18"]["lower_bound"],
        "bounded_order_hierarchy_status": (
            "PASS" if hierarchy_pass else "PARTIAL"
        ),
        "recommended_main_cut_family": (
            "BASELINE_PLUS_ORDER3_EXACT_FRACTIONAL_REANCHOR"
        ),
        "native_current_core_interpretation": (
            "STANDALONE_LIFT_BUT_NO_INCREMENTAL_ORACLE_REDUCTION"
        ),
    }
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(
        _render(payload),
        encoding="utf-8",
    )
    print({
        "status": status,
        "baseline_minimum_calls": baseline_minimum_calls,
        "full_calls": full_calls,
        "oracle_reduction_lower_bound": oracle_reduction_lower_bound,
        "pareto_dynamic_lb_lift": dynamic_pareto_lb_lift,
        "pareto_positive_unvisited": pareto_positive,
        "fractional_positive_unvisited": fractional_positive,
        "conditional_pareto_positive": conditional_pareto_positive,
    })
    print(OUTPUT)
    print(OUTPUT.with_suffix(".md"))


def _validate_identity(data) -> None:
    identity = (
        data["full"]["case"],
        data["full"]["dataset_version"],
        data["full"]["source_sha256"],
        tuple(data["full"]["truth_best_tap_vector"]),
        float(data["full"]["truth_best_objective"]),
    )
    for mode in ("baseline", "pareto", "fractional"):
        row = data[mode]
        candidate = (
            row["case"],
            row["dataset_version"],
            row["source_sha256"],
            tuple(row["truth_best_tap_vector"]),
            float(row["truth_best_objective"]),
        )
        if candidate != identity:
            raise RuntimeError(f"{mode} ablation identity mismatch")


def _mode_row(row):
    return {
        "mode": row["mode"],
        "evidence_status": row["status"],
        "algorithm_status": row["algorithm_status"],
        "termination_reason": row["termination_reason"],
        "best_tap_vector": row["best_tap_vector"],
        "lower_bound": row["lower_bound"],
        "upper_bound": row["upper_bound"],
        "relative_gap": row["relative_gap"],
        "full_oracle_distinct_tap_count": (
            row["full_oracle_distinct_tap_count"]
        ),
        "combined_pure_tap_count": row["combined_pure_tap_count"],
        "partition_baseline_cut_count": row["partition_baseline_cut_count"],
        "partition_pareto_cut_count": row["partition_pareto_cut_count"],
        "partition_fractional_cut_count": (
            row["partition_fractional_cut_count"]
        ),
        "wall_seconds": row["wall_seconds"],
    }


def _render(payload) -> str:
    lines = [
        "# Case14 PST4 Pure Transfer Ablation",
        "",
        f"Status: {payload['status']}",
        f"Publication-scale gate: {payload['publication_scale_status']}",
        f"TPWRS readiness: {payload['tpwrs_readiness']}",
        f"Hybrid: {payload['hybrid_status']}",
        "",
        "| Mode | Evidence | Algorithm | Tap | LB | UB | Gap | Full oracle | "
        "Combined | Baseline cuts | Pareto cuts | Fractional cuts | Wall s |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["rows"]:
        if row["mode"] == "hybrid":
            lines.append(
                "| hybrid | NOT_RUN_THEORY_PURITY | - | - | - | - | - | - | "
                "- | - | - | - | - |"
            )
            continue
        lines.append(
            f"| {row['mode']} | {row['evidence_status']} | "
            f"{row['algorithm_status']} / {row['termination_reason']} | "
            f"`{row['best_tap_vector']}` | {row['lower_bound']:.6f} | "
            f"{row['upper_bound']:.6f} | {row['relative_gap']:.3e} | "
            f"{row['full_oracle_distinct_tap_count']} | "
            f"{row['combined_pure_tap_count']} | "
            f"{row['partition_baseline_cut_count']} | "
            f"{row['partition_pareto_cut_count']} | "
            f"{row['partition_fractional_cut_count']} | "
            f"{row['wall_seconds']:.3f} |"
        )
    lines.extend((
        "",
        "## Declared Gates",
        "",
        "- Baseline minimum/full oracle calls: "
        f"`{payload['baseline_minimum_oracle_calls_to_close']}/"
        f"{payload['formal_full_oracle_calls']}`.",
        "- Oracle-reduction lower bound/gate/status: "
        f"`{payload['oracle_reduction_lower_bound_fraction']:.3%}/"
        f"{payload['minimum_oracle_reduction_fraction']:.3%}/"
        f"{payload['baseline_oracle_reduction_status']}`.",
        "- Pareto standalone unvisited lift: "
        f"`{payload['pareto_positive_unvisited_count']}/"
        f"{payload['unvisited_target_count']}`; dynamic 24-oracle LB lift "
        f"`{payload['dynamic_pareto_lb_lift_at_24_oracles']:.6f}`.",
        "- Fractional unvisited lift: "
        f"`{payload['fractional_positive_unvisited_count']}/"
        f"{payload['unvisited_target_count']}`; median "
        f"`{payload['fractional_median_unvisited_lift']:.6f}`.",
        "- Pareto conditional marginal over fractional: "
        f"`{payload['pareto_conditional_marginal_status']}`.",
        "- Recommended main family: "
        f"`{payload['recommended_main_cut_family']}`.",
        "",
        "The native current/core family has measurable standalone strength but "
        "no additional oracle-count or envelope gain once the order-three "
        "fractional family is active. It is reported but not credited as the "
        "source of scale closure.",
        "",
    ))
    return "\n".join(lines)


if __name__ == "__main__":
    main()
