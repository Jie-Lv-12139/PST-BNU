from __future__ import annotations

from experiments.case30_baseline_only_preflight_gate import (
    evaluate_preflight_gate,
)


def evaluate_fractional_only_gate(
    summary,
    zero_ac,
    selected_ac,
    registration,
    *,
    selector_call_count,
):
    gate = evaluate_preflight_gate(
        summary,
        zero_ac,
        selected_ac,
        registration,
    )
    gates = gate["gates"]
    gates.pop("reference_strengthening_absent")
    gates.update({
        "exact_fractional_reference_rounds": (
            summary["partition_reference_round_count"]
            == int(
                registration["success_gate"][
                    "required_fractional_reference_rounds"
                ]
            )
        ),
        "fractional_rows_positive_and_pareto_rows_zero": (
            summary["partition_fractional_reanchor_master_cut_count"] > 0
            and summary["partition_baseline_master_cut_count"] > 0
            and summary["partition_pareto_master_cut_count"] == 0
        ),
        "reference_construction_and_selection_clean": (
            summary["partition_reference_failure_count"] == 0
            and summary["partition_reference_selection_failure_count"] == 0
            and summary["partition_reference_selection_fallback_count"] == 0
            and summary[
                "partition_reference_selection_recovery_attempted_count"
            ] == 0
            and summary[
                "partition_reference_selection_recovery_failure_count"
            ] == 0
        ),
        "pareto_selector_never_called": selector_call_count == 0,
        "reanchor_recovery_never_used": (
            summary["partition_reanchor_solver_recovery_attempt_count"] == 0
            and summary["partition_reanchor_solver_recovered_cut_count"] == 0
            and summary["partition_reanchor_solver_recovery_failure_count"] == 0
        ),
    })
    gate["status"] = (
        "GO_TO_UNUSED_14P70_HOLDOUT_FREEZE"
        if all(gates.values()) else "FRACTIONAL_ONLY_PREFLIGHT_NO_GO"
    )
    gate["selector_call_count"] = int(selector_call_count)
    return gate
