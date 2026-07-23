from __future__ import annotations

import math


def _finite(value) -> bool:
    return (
        isinstance(value, (int, float))
        and math.isfinite(float(value))
    )


def evaluate_preflight_gate(summary, zero_ac, selected_ac, registration):
    acceptance = registration["success_gate"]
    gap = (
        float(summary["relative_gap"])
        if _finite(summary["relative_gap"]) else math.inf
    )
    improvement = None
    if (
        zero_ac["physical_status"] == "PASS"
        and selected_ac["physical_status"] == "PASS"
        and _finite(zero_ac["objective"])
        and _finite(selected_ac["objective"])
    ):
        improvement = (
            float(zero_ac["objective"])
            - float(selected_ac["objective"])
        ) / max(abs(float(zero_ac["objective"])), 1.0)
    ratio = (
        improvement / gap
        if improvement is not None and 0.0 < gap < math.inf
        else None
    )
    tap = summary["best_tap_vector"]
    ac_gap_limit = float(
        registration["post_m_ac_audit"]["relative_gap_tolerance"]
    ) * 1.01
    tolerance = float(
        registration["post_m_ac_audit"]["physical_tolerance"]
    )

    def ac_pass(row):
        return (
            row["physical_status"] == "PASS"
            and _finite(row["relative_gap"])
            and float(row["relative_gap"]) <= ac_gap_limit
            and _finite(row["max_power_balance_residual_mva"])
            and float(row["max_power_balance_residual_mva"]) <= tolerance
            and _finite(row["max_limit_violation"])
            and float(row["max_limit_violation"]) <= tolerance
        )

    iterations = summary["iterations"]
    gates = {
        "strict_luo_pass": summary["strict_luo_status"] == "PASS",
        "integrated_kocuk_luo_pass": (
            summary["integrated_kocuk_luo_status"] == "PASS"
        ),
        "valid_ordered_interval": (
            _finite(summary["lower_bound"])
            and _finite(summary["upper_bound"])
            and summary["lower_bound"] <= summary["upper_bound"] + 1e-7
        ),
        "gap_at_most_preflight_limit": (
            gap <= float(acceptance["maximum_relative_gap"])
        ),
        "enough_iterations_or_one_percent_gap": (
            len(iterations) >= int(acceptance["minimum_iterations"])
            or gap <= 0.01
        ),
        "far_tap": (
            tap is not None
            and max(abs(int(value)) for value in tap)
            >= int(acceptance["far_tap_minimum_index"])
        ),
        "reference_strengthening_absent": (
            summary["partition_reference_round_count"] == 0
            and summary["partition_reference_failure_count"] == 0
            and summary["partition_reference_selection_failure_count"] == 0
            and summary["partition_reference_selection_fallback_count"] == 0
            and summary[
                "partition_reference_selection_recovery_attempted_count"
            ] == 0
        ),
        "dual_accounting_clean": (
            summary["missing_dual_leaf_count"] == 0
            and summary["cut_backing_missing_dual_leaf_count"] == 0
            and summary["missing_dual_row_count"] == 0
        ),
        "cglp_and_master_residuals_pass": (
            summary["max_cglp_certificate_residual"] <= 1e-7
            and summary["final_master_status"] == "optimal"
            and summary["final_master_max_cut_violation"] <= 1e-7
        ),
        "leaf_and_worker_defects_zero": (
            summary["leaf_parametric_solver_failure_count"] == 0
            and summary["leaf_parametric_certificate_failure_count"] == 0
            and summary["leaf_parametric_time_limit_count"] == 0
            and summary["scenario_parallel_worker_failure_count"] == 0
        ),
        "zero_and_selected_original_ac_pass": (
            ac_pass(zero_ac) and ac_pass(selected_ac)
        ),
        "original_ac_improvement_material": (
            improvement is not None
            and improvement >= float(acceptance["minimum_ac_improvement"])
        ),
        "benefit_to_gap_ratio_preflight": (
            ratio is not None
            and ratio >= float(acceptance["minimum_benefit_to_gap_ratio"])
        ),
        "access_and_nonenumeration_pass": (
            summary["full_oracle_and_reference_tap_fraction"]
            <= float(acceptance["maximum_access_fraction"])
            and not summary["active_path_materialized_tap_vectors"]
            and not summary["active_path_uses_exhaustive_truth"]
        ),
        "zero_direct_tap_cost": summary["tap_cost_total"] == 0.0,
    }
    return {
        "status": (
            "GO_TO_INDEPENDENT_HOLDOUT_FREEZE"
            if all(gates.values()) else "BASELINE_ONLY_PREFLIGHT_NO_GO"
        ),
        "gates": gates,
        "original_ac_improvement": improvement,
        "benefit_to_current_gap_ratio": ratio,
    }
