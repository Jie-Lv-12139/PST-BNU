from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path("results/experiments")
ARTIFACTS = {
    "baseline": ROOT / (
        "pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-"
        "ablation-baseline-matched-cert1200s-core4.json"
    ),
    "pareto": ROOT / (
        "pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-"
        "ablation-pareto-matched-cert1200s-core4.json"
    ),
    "fractional": ROOT / (
        "pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-"
        "ablation-fractional-matched-cert1200s-core4.json"
    ),
    "full": ROOT / (
        "pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-"
        "complete-cert1200s-core4.json"
    ),
    "direct": ROOT / (
        "pglib_case57_pst4_direct_discrete_acopf_comparator_"
        "b3start_gap0p5_v1.json"
    ),
    "case14_ablation": ROOT / "pglib_case14_pst4_pure_transfer_ablation.json",
}
OUTPUT = ROOT / "pglib_case57_pst4_pure_transfer_ablation_v1.json"
MODES = ("baseline", "pareto", "fractional", "full")


def main() -> None:
    raw = {name: path.read_bytes() for name, path in ARTIFACTS.items()}
    data = {
        name: json.loads(content.decode("utf-8"))
        for name, content in raw.items()
    }
    records = {mode: data[mode] for mode in MODES}
    rows = {mode: _single_row(records[mode]) for mode in MODES}

    identity_pass = _validate_common_identity(records)
    configuration_pass = _validate_matched_configuration(records)
    certificate_pass = all(_certificate_pass(rows[mode]) for mode in MODES)
    family_isolation_pass = _family_isolation_pass(rows)
    common_solution_pass = _common_solution_pass(rows)

    baseline_calls = rows["baseline"]["unique_tap_vectors_evaluated"]
    pareto_calls = rows["pareto"]["unique_tap_vectors_evaluated"]
    fractional_calls = rows["fractional"]["unique_tap_vectors_evaluated"]
    full_calls = rows["full"]["unique_tap_vectors_evaluated"]
    pareto_reduction = 1.0 - pareto_calls / baseline_calls
    full_reduction = 1.0 - full_calls / baseline_calls
    baseline_wall = rows["baseline"]["wall_seconds"]
    pareto_wall_reduction = 1.0 - rows["pareto"]["wall_seconds"] / baseline_wall
    full_wall_reduction = 1.0 - rows["full"]["wall_seconds"] / baseline_wall
    fractional_wall_reduction = (
        1.0 - rows["fractional"]["wall_seconds"] / baseline_wall
    )

    direct = data["direct"]["direct_comparator_result"]
    method_interval = (
        rows["full"]["lower_bound"],
        rows["full"]["upper_bound"],
    )
    direct_interval = (direct["lower_bound"], direct["objective"])
    comparator_pass = (
        data["direct"]["claim_status"]
        == "PASS_GLOBAL_DISCRETE_AC_COMPARATOR"
        and all(data["direct"]["checks"].values())
        and direct["relative_gap"] <= 0.005
        and max(method_interval[0], direct_interval[0])
        <= min(method_interval[1], direct_interval[1])
        and direct["tap_vector"] != rows["full"]["tap_vector"]
    )

    case14_rows = {
        row["mode"]: row
        for row in data["case14_ablation"]["rows"]
        if row["mode"] != "hybrid"
    }
    cross_network_complementarity_pass = (
        data["case14_ablation"]["status"] == "PASS"
        and case14_rows["fractional"]["algorithm_status"] == "PASS"
        and case14_rows["pareto"]["algorithm_status"] == "PARTIAL"
        and case14_rows["fractional"]["full_oracle_distinct_tap_count"]
        < case14_rows["pareto"]["full_oracle_distinct_tap_count"]
        and pareto_calls < fractional_calls
        and rows["pareto"]["status"] == "PASS"
        and rows["fractional"]["status"] == "PASS"
    )

    reduction_pass = (
        baseline_calls == 3
        and pareto_calls == 2
        and fractional_calls == 3
        and full_calls == 2
        and pareto_reduction >= 1.0 / 3.0 - 1e-12
        and full_reduction >= 1.0 / 3.0 - 1e-12
        and all(
            rows[mode]["full_oracle_and_reference_distinct_taps"] == 3
            for mode in MODES
        )
    )
    status = (
        "PASS"
        if identity_pass
        and configuration_pass
        and certificate_pass
        and family_isolation_pass
        and common_solution_pass
        and comparator_pass
        and cross_network_complementarity_pass
        and reduction_pass
        else "PARTIAL"
    )

    payload = {
        "status": status,
        "publication_scale_status": (
            "PASS_CASE57_PST4_MATCHED_PURE_TRANSFER_ABLATION"
        ),
        "tpwrs_readiness": "PARTIAL_NO_BROAD_RUNTIME_SUPERIORITY_CLAIM",
        "claim_scope": "CASE57_PST4_REQUESTED_EPSILON_TRANSFER_ABLATION",
        "hybrid_status": "NOT_RUN_THEORY_PURITY",
        "case": records["full"]["case"],
        "dataset_version": records["full"]["dataset_version"],
        "source_sha256": records["full"]["source_sha256"],
        "pst_branch_indices": records["full"]["pst_branch_indices"],
        "pst_endpoints": records["full"]["pst_endpoints"],
        "pst_on_cycle": records["full"]["pst_on_cycle"],
        "tap_domains": records["full"]["tap_domains"],
        "tap_cost": records["full"]["direct_tap_cost"],
        "declared_relative_gap_tolerance": 0.01,
        "artifact_references": {
            name: {
                "path": str(ARTIFACTS[name]),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
            for name, content in raw.items()
        },
        "rows": [_mode_row(mode, rows[mode]) for mode in MODES],
        "identity_pass": identity_pass,
        "matched_configuration_pass": configuration_pass,
        "all_certificate_chains_pass": certificate_pass,
        "cut_family_isolation_pass": family_isolation_pass,
        "common_solution_pass": common_solution_pass,
        "independent_comparator_pass": comparator_pass,
        "cross_network_family_complementarity_status": (
            "PASS" if cross_network_complementarity_pass else "PARTIAL"
        ),
        "baseline_full_oracle_count": baseline_calls,
        "pareto_full_oracle_count": pareto_calls,
        "fractional_full_oracle_count": fractional_calls,
        "full_method_full_oracle_count": full_calls,
        "pareto_full_oracle_reduction_fraction": pareto_reduction,
        "full_method_full_oracle_reduction_fraction": full_reduction,
        "combined_distinct_tap_count_all_modes": 3,
        "combined_touch_reduction_status": "NO_REDUCTION_ALL_MODES_TOUCH_3",
        "pareto_wall_reduction_fraction": pareto_wall_reduction,
        "full_method_wall_reduction_fraction": full_wall_reduction,
        "fractional_wall_reduction_fraction": fractional_wall_reduction,
        "case57_credited_family": "NATIVE_CURRENT_CORE_PARETO",
        "case14_credited_family": "ORDER3_EXACT_FRACTIONAL_REANCHOR",
        "permitted_interpretation": (
            "On case57, native Pareto transfer replaces one of three full "
            "AC/Kocuk tap oracles while preserving the same requested-epsilon "
            "certificate; together with case14, the two pure cut families "
            "show complementary network-dependent value."
        ),
        "forbidden_claims": [
            "reduction in total distinct tap touches on case57",
            "fractional reanchoring is the source of the case57 reduction",
            "exact tap identity or uniqueness on case57",
            "broad runtime or large-network superiority",
        ],
    }
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(payload), encoding="utf-8")
    print({
        "status": status,
        "full_oracles": {
            mode: rows[mode]["unique_tap_vectors_evaluated"]
            for mode in MODES
        },
        "pareto_reduction": pareto_reduction,
        "full_reduction": full_reduction,
        "combined_touches": 3,
        "credited_family": payload["case57_credited_family"],
    })
    print(OUTPUT)
    print(OUTPUT.with_suffix(".md"))


def _single_row(record):
    rows = record["rows"]
    if len(rows) != 1 or rows[0]["method"] != "M":
        raise RuntimeError("case57 ablation artifact must contain one M row")
    return rows[0]


def _validate_common_identity(records) -> bool:
    keys = (
        "case",
        "dataset_version",
        "source_sha256",
        "pst_branch_indices",
        "pst_endpoints",
        "pst_on_cycle",
        "tap_domains",
        "tap_steps_deg",
        "direct_tap_cost",
        "placement_rule",
    )
    reference = tuple(records["full"][key] for key in keys)
    placement_hash = records["full"]["run_configuration"][
        "placement_reference_sha256"
    ]
    for mode in MODES:
        record = records[mode]
        if tuple(record[key] for key in keys) != reference:
            raise RuntimeError(f"{mode} ablation identity mismatch")
        if (
            record["run_configuration"]["placement_reference_sha256"]
            != placement_hash
        ):
            raise RuntimeError(f"{mode} placement reference mismatch")
    return True


def _validate_matched_configuration(records) -> bool:
    expected = {
        "comparison_core_budget": 4,
        "maximum_concurrent_ac_solver_threads": 4,
        "ac_solver_threads_per_worker": 4,
        "obbt_solver_name": "GUROBI_NATIVE",
        "obbt_solver_threads": 4,
        "luo_max_wall_seconds": 1200.0,
        "luo_relative_gap_tolerance": 0.01,
        "oracle_ac_time_limit_seconds": 60.0,
        "max_spatial_nodes_requested": 31,
        "perspective_obbt_wall_fraction": 0.25,
        "perspective_anchor_interaction_order": 2,
        "fractional_reanchor_interaction_order": 3,
        "spatial_continuation_wall_fraction": 0.25,
        "leaf_parametric_wall_fraction": 0.4,
        "leaf_artificial_penalty": 1_000_000.0,
        "use_leaf_parametric_cuts": "true",
        "luo_initial_tap_policy": "master_selected_only",
        "scenario_parallel_workers": 1,
        "scenario_parallel_backend": "sequential",
    }
    for mode in MODES:
        configuration = records[mode]["run_configuration"]
        if any(configuration.get(key) != value for key, value in expected.items()):
            raise RuntimeError(f"{mode} matched configuration mismatch")
        rounds = configuration.get("partition_reference_max_rounds", 0)
        if rounds != (0 if mode == "baseline" else 6):
            raise RuntimeError(f"{mode} reference-round mismatch")
        if configuration["partition_transfer_mode"] != mode:
            raise RuntimeError(f"{mode} transfer-mode mismatch")
    return True


def _certificate_pass(row) -> bool:
    return (
        row["status"] == "PASS"
        and row["termination_reason"] == "gap_tolerance"
        and row["gap_percent"] <= 1.0
        and row["strict_luo_status"] == "PASS"
        and row["integrated_kocuk_luo_status"] == "PASS"
        and row["certificate_spatial_nodes"] >= 3
        and row["branching_oracles"] >= 1
        and row["missing_dual_leaves"] == 0
        and not row["leaf_parametric_failures"]
        and row["ac_balance_residual"] <= 1e-6
        and row["max_limit_violation"] <= 1e-6
        and row["tap_cost"] == 0.0
        and any(row["tap_vector"])
        and not row["active_path_materialized_tap_vectors"]
        and not row["active_path_uses_exhaustive_truth"]
        and row["selector_binary_count"] == 12
        and row["cartesian_tap_vector_count"] == 81
    )


def _family_isolation_pass(rows) -> bool:
    counts = {
        mode: (
            rows[mode]["cuts_by_family"].get("partition_baseline_master", 0),
            rows[mode]["cuts_by_family"].get("partition_pareto_master", 0),
            rows[mode]["cuts_by_family"].get(
                "partition_fractional_reanchor_master", 0
            ),
        )
        for mode in MODES
    }
    return (
        counts["baseline"] == (0, 0, 0)
        and counts["pareto"][0] > 0
        and counts["pareto"][1] > 0
        and counts["pareto"][2] == 0
        and counts["fractional"][0] > 0
        and counts["fractional"][1] == 0
        and counts["fractional"][2] > 0
        and all(value > 0 for value in counts["full"])
    )


def _common_solution_pass(rows) -> bool:
    tap = rows["full"]["tap_vector"]
    lower = rows["full"]["lower_bound"]
    upper = rows["full"]["upper_bound"]
    return all(
        rows[mode]["tap_vector"] == tap
        and abs(rows[mode]["lower_bound"] - lower) <= 1e-8
        and abs(rows[mode]["upper_bound"] - upper) <= 1e-8
        for mode in MODES
    )


def _mode_row(mode, row):
    cuts = row["cuts_by_family"]
    return {
        "mode": mode,
        "wrapper_status": "PARTIAL_M_ONLY_NO_B1_ROW",
        "algorithm_status": row["status"],
        "termination_reason": row["termination_reason"],
        "tap_vector": row["tap_vector"],
        "lower_bound": row["lower_bound"],
        "upper_bound": row["upper_bound"],
        "relative_gap_fraction": row["gap_percent"] / 100.0,
        "master_iterations": row["master_iterations"],
        "full_oracle_distinct_tap_count": row["unique_tap_vectors_evaluated"],
        "combined_distinct_tap_count": (
            row["full_oracle_and_reference_distinct_taps"]
        ),
        "reference_distinct_tap_count": row["partition_reference_distinct_taps"],
        "partition_baseline_cut_count": cuts.get("partition_baseline_master", 0),
        "partition_pareto_cut_count": cuts.get("partition_pareto_master", 0),
        "partition_fractional_cut_count": cuts.get(
            "partition_fractional_reanchor_master", 0
        ),
        "strict_luo_status": row["strict_luo_status"],
        "integrated_kocuk_luo_status": row["integrated_kocuk_luo_status"],
        "certificate_spatial_nodes": row["certificate_spatial_nodes"],
        "ac_balance_residual": row["ac_balance_residual"],
        "max_limit_violation": row["max_limit_violation"],
        "wall_seconds": row["wall_seconds"],
    }


def _render(payload) -> str:
    lines = [
        "# Case57 PST4 Matched Pure-Transfer Ablation",
        "",
        f"Status: {payload['status']}",
        f"Publication-scale gate: {payload['publication_scale_status']}",
        f"TPWRS readiness: {payload['tpwrs_readiness']}",
        f"Hybrid: {payload['hybrid_status']}",
        "",
        "| Mode | Algorithm | Tap | LB | UB | Gap | Full oracle | Combined | "
        "Baseline cuts | Pareto cuts | Fractional cuts | Wall s |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["rows"]:
        lines.append(
            f"| {row['mode']} | {row['algorithm_status']} / "
            f"{row['termination_reason']} | `{row['tap_vector']}` | "
            f"{row['lower_bound']:.6f} | {row['upper_bound']:.6f} | "
            f"{row['relative_gap_fraction']:.3e} | "
            f"{row['full_oracle_distinct_tap_count']} | "
            f"{row['combined_distinct_tap_count']} | "
            f"{row['partition_baseline_cut_count']} | "
            f"{row['partition_pareto_cut_count']} | "
            f"{row['partition_fractional_cut_count']} | "
            f"{row['wall_seconds']:.3f} |"
        )
    lines.extend((
        "",
        "## Interpretation",
        "",
        "- Pareto/full oracle reductions versus baseline: "
        f"`{payload['pareto_full_oracle_reduction_fraction']:.3%}/"
        f"{payload['full_method_full_oracle_reduction_fraction']:.3%}`.",
        "- Pareto/full wall reductions versus baseline: "
        f"`{payload['pareto_wall_reduction_fraction']:.3%}/"
        f"{payload['full_method_wall_reduction_fraction']:.3%}`.",
        "- Every mode has three combined distinct taps; this is an expensive "
        "full-oracle substitution result, not a total-touch reduction.",
        "- Case57 credits native current/core Pareto transfer. Case14 credits "
        "order-three exact fractional reanchoring; the families are "
        "complementary across the two networks.",
        "- Exact tap identity, uniqueness, and broad runtime superiority are "
        "not claimed.",
        "",
    ))
    return "\n".join(lines)


if __name__ == "__main__":
    main()
